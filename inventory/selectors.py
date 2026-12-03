from django.db.models import Count, F, Sum

from .models import Activity, Order, Product


def catalog():
    return Product.objects.annotate(available_units=F("on_hand") - F("reserved"))


def order_list():
    return Order.objects.select_related("product")


def activity_feed(limit=None):
    query = Activity.objects.select_related("product", "order")
    return query[:limit] if limit else query


def dashboard_summary():
    stock = Product.objects.aggregate(on_hand=Sum("on_hand"), reserved=Sum("reserved"), products=Count("id"))
    stock["on_hand"] = stock["on_hand"] or 0
    stock["reserved"] = stock["reserved"] or 0
    stock["available"] = stock["on_hand"] - stock["reserved"]
    stock["open_orders"] = Order.objects.exclude(status__in=[Order.Status.SHIPPED, Order.Status.CANCELLED]).count()
    return stock
