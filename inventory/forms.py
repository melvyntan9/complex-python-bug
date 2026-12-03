from django import forms

from .models import Product


class OrderForm(forms.Form):
    customer = forms.CharField(max_length=100, label="Customer or team")
    product = forms.ModelChoiceField(queryset=Product.objects.all(), empty_label="Choose a product")
    quantity = forms.IntegerField(min_value=1, max_value=1_000_000, initial=1)


class QuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=1_000_000, label="Units")


class ReceiptForm(QuantityForm):
    note = forms.CharField(max_length=120, required=False, label="Delivery reference")
