from django.db import models
from django.db.models import F, Q


class Product(models.Model):
    sku = models.CharField(max_length=24, unique=True)
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    on_hand = models.PositiveIntegerField(default=0)
    reserved = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(reserved__lte=F("on_hand")), name="stock_covers_reservations"),
            models.CheckConstraint(condition=Q(price__gte=0), name="nonnegative_price"),
        ]

    @property
    def available(self):
        return self.on_hand - self.reserved

    def __str__(self):
        return f"{self.name} · {self.sku}"


class Order(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        RESERVED = "reserved", "Reserved"
        PARTIAL = "partial", "Partially shipped"
        SHIPPED = "shipped", "Shipped"
        CANCELLED = "cancelled", "Cancelled"

    customer = models.CharField(max_length=100)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="orders")
    quantity = models.PositiveIntegerField()
    shipped = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="positive_order_quantity"),
            models.CheckConstraint(condition=Q(shipped__lte=F("quantity")), name="shipment_within_order"),
            models.CheckConstraint(condition=Q(unit_price__gte=0), name="nonnegative_order_price"),
        ]

    @property
    def reference(self):
        return f"ORD-{self.pk:04d}"

    @property
    def remaining(self):
        return self.quantity - self.shipped

    @property
    def total(self):
        return self.unit_price * self.quantity

    @property
    def can_ship(self):
        return self.status in {self.Status.RESERVED, self.Status.PARTIAL}

    @property
    def can_cancel(self):
        return self.status in {self.Status.DRAFT, self.Status.RESERVED, self.Status.PARTIAL}


class Activity(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.PROTECT)
    action = models.CharField(max_length=40)
    description = models.CharField(max_length=240)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
