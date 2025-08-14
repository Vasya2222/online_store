from django.db import models


# Create your models here.


class Item(models.Model):

    name = models.CharField(max_length=20)
    description = models.TextField()
    price = models.PositiveIntegerField()
    currency = models.CharField(max_length=20, choices=[('USD', 'usd'), ('EUR', 'eur')], blank=True)

    def __str__(self):
        return f"{self.name} — {self.price}"


class Discount(models.Model):
    name = models.CharField(max_length=20)
    amount_off = models.PositiveIntegerField(blank=True, null=True)
    percent_off = models.PositiveIntegerField(blank=True, null=True)
    stripe_coupon_id = models.CharField(max_length=30, blank=True, null=True)

    def __str__(self):
        if self.percent_off:
            return f"{self.name} — {self.percent_off}% off"
        elif self.amount_off:
            return f"{self.name} — {self.amount_off} off"
        return self.name



class Tax(models.Model):
    name = models.CharField(max_length=20)
    percentage = models.PositiveIntegerField()
    inclusive = models.BooleanField()
    stripe_tax_rate_id = models.CharField(max_length=30, blank=True, null=True)

    def __str__(self):
        return f"{self.name} — {self.percentage}%"


class Order(models.Model):
    items = models.ManyToManyField(Item)
    discount = models.ForeignKey(Discount, on_delete=models.CASCADE, blank=True, null=True)
    tax = models.ForeignKey(Tax, on_delete=models.CASCADE, blank=True, null=True)
    paid = models.BooleanField(blank=True)

    def __str__(self):
        return f"Order #{self.id} — {self.items.count()} items — {'Paid' if self.paid else 'Not Paid'}"

