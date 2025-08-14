import os
from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse, HttpResponseBadRequest
from django.conf import settings
import stripe

from .models import Item, Order, Discount, Tax

stripe.api_key = settings.STRIPE_SECRET_KEY


def item_view(request, item_id):
    """
    Возвращает простую HTML страницу с информацией о товаре и кнопкой Buy.
    """
    item = get_object_or_404(Item, id=item_id)
    context = {
        "item": item,
        "stripe_publishable_key": settings.STRIPE_PUBLISHABLE_KEY,
    }
    return render(request, "products/item_detail.html", context)


def buy_view(request, item_id):
    print(item_id)
    """
    Создаёт Stripe Checkout Session и возвращает session.id в JSON.
    Метод: GET.
    """
    item = get_object_or_404(Item, id=item_id)

    # Формируем success и cancel URL
    origin = request.build_absolute_uri("/")[:-1]
    print(origin)
    success_url = origin + "/success?session_id={CHECKOUT_SESSION_ID}"
    cancel_url = origin + f"/item/{item.id}/"
    # создаем сессию и возвращаем id сессии
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": item.currency,
                        "product_data": {
                            "name": item.name,
                            "description": item.description[:200],
                        },
                        "unit_amount": int(item.price * 100),  # в центах
                    },
                    "quantity": 1,
                }
            ],
            mode="payment",
            success_url=success_url,
            cancel_url=cancel_url,
        )
    except Exception as e:
        print(e)
        return HttpResponseBadRequest(f"Stripe error: {str(e)}")

    return JsonResponse({"session_id": session.id})


def order_view(request, order_id):
    """
        Возвращает простую HTML страницу с информацией о корзине и кнопкой Buy.
    """
    order = get_object_or_404(Order, id=order_id)
    context = {
        "order": order,
        "stripe_publishable_key": settings.STRIPE_PUBLISHABLE_KEY,
    }
    return render(request, "products/order_detail.html", context)


def buy_order_view(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    # Формируем success и cancel URL
    origin = request.build_absolute_uri("/")[:-1]
    success_url = origin + "/success?session_id={CHECKOUT_SESSION_ID}"
    cancel_url = origin + f"/order/{order.id}/"

    # проверяем, есть ли купон
    if order.discount:
        discount = order.discount
        # создаем купон, если не создано
        if not discount.stripe_coupon_id:
            if discount.amount_off:
                coupon_id = stripe.Coupon.create(duration="once", amount_off=discount.amount_off, currency=order.items.first().currency)
            else:
                coupon_id = stripe.Coupon.create(duration="once", amount_off=discount.percent_off)
            discount.stripe_coupon_id = coupon_id['id']
            discount.save()
    else:
        discount = None
    # проверяем, есть ли налог
    if order.tax:
        tax = order.tax
        # создаем налог, если не создано
        if not tax.stripe_tax_rate_id:
            tax_id = stripe.TaxRate.create(display_name=tax.name, percentage=tax.percentage, inclusive=tax.inclusive)
            tax.stripe_tax_rate_id = tax_id['id']
            tax.save()
    else:
        tax = None
    # создаем список товаров
    line_items = []
    for item in order.items.all():
        item_data = {
            "price_data": {
                "currency": item.currency,
                "product_data": {
                    "name": item.name,
                    "description": item.description,
                },
                "unit_amount": int(item.price * 100),  # в центах
            },
            "quantity": 1,
        }
        # добавляем налог
        if order.tax and order.tax.stripe_tax_rate_id:
            item_data["tax_rates"] = [order.tax.stripe_tax_rate_id]

        line_items.append(item_data)
    # создаем сессию и возвращаем id сессии
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=line_items,
            mode="payment",
            success_url=success_url,
            cancel_url=cancel_url,
        )
    except Exception as e:
        print(e)
        return HttpResponseBadRequest(f"Stripe error: {str(e)}")

    return JsonResponse({"session_id": session.id})