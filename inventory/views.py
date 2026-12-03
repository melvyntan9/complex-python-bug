from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import selectors, services
from .forms import OrderForm, QuantityForm, ReceiptForm
from .models import Order, Product


@require_GET
def dashboard(request):
    return render(request, "inventory/dashboard.html", {
        "summary": selectors.dashboard_summary(),
        "products": selectors.catalog(),
        "orders": selectors.order_list()[:5],
        "activities": selectors.activity_feed(6),
        "section": "dashboard",
    })


@require_GET
def products(request):
    return render(request, "inventory/products.html", {"products": selectors.catalog(), "section": "products"})


@require_GET
def orders(request):
    status = request.GET.get("status", "")
    query = selectors.order_list()
    if status in Order.Status.values:
        query = query.filter(status=status)
    return render(request, "inventory/orders.html", {
        "orders": query, "statuses": Order.Status.choices, "selected_status": status, "section": "orders",
    })


@require_http_methods(["GET", "POST"])
def order_create(request):
    form = OrderForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            order = services.create_order(customer=data["customer"], product_id=data["product"].pk, quantity=data["quantity"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"{order.reference} created. Reserve stock when you're ready.")
            return redirect("order_detail", pk=order.pk)
    return render(request, "inventory/order_create.html", {"form": form, "section": "orders"})


@require_GET
def order_detail(request, pk):
    order = get_object_or_404(selectors.order_list(), pk=pk)
    return render(request, "inventory/order_detail.html", {
        "order": order, "ship_form": QuantityForm(initial={"quantity": order.remaining}),
        "activities": selectors.activity_feed().filter(order=order), "section": "orders",
    })


@require_POST
def order_action(request, pk, action):
    get_object_or_404(Order, pk=pk)
    try:
        if action == "reserve":
            services.reserve_order(pk)
            message = "Stock reserved. This order is ready to ship."
        elif action == "cancel":
            services.cancel_order(pk)
            message = "Order closed. Unshipped units have been cancelled."
        else:
            form = QuantityForm(request.POST)
            if not form.is_valid():
                messages.error(request, " ".join(str(e) for errors in form.errors.values() for e in errors))
                return redirect("order_detail", pk=pk)
            services.ship_order(pk, form.cleaned_data["quantity"])
            message = f"Shipment dispatched: {form.cleaned_data['quantity']} units."
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, message)
    return redirect("order_detail", pk=pk)


@require_http_methods(["GET", "POST"])
def receive(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ReceiptForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            services.receive_stock(pk, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Received {form.cleaned_data['quantity']} units of {product.name}. Inventory updated.")
            return redirect("products")
    return render(request, "inventory/receive.html", {"product": product, "form": form, "section": "products"})


@require_GET
def activity(request):
    return render(request, "inventory/activity.html", {"activities": selectors.activity_feed()[:200], "section": "activity"})
