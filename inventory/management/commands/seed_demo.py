from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from inventory.models import Product
from inventory.services import create_order, receive_stock, reserve_order


class Command(BaseCommand):
    help = "Add the demo catalog and example orders without replacing existing inventory."

    @transaction.atomic
    def handle(self, *args, **options):
        items = [
            ("DSK-101", "Everyday notebook", "Stationery", "12.00", 80),
            ("DSK-102", "Brass pen set", "Stationery", "24.00", 45),
            ("LIV-201", "Ceramic desk mug", "Workspace", "18.50", 60),
            ("LIV-202", "Linen storage tray", "Workspace", "32.00", 25),
            ("TEC-301", "Braided USB-C cable", "Accessories", "16.00", 100),
            ("TEC-302", "Portable desk light", "Accessories", "48.00", 18),
        ]
        added = 0
        for sku, name, category, price, quantity in items:
            product, created = Product.objects.get_or_create(
                sku=sku, defaults={"name": name, "category": category, "price": Decimal(price)},
            )
            if created:
                receive_stock(product.pk, quantity, "Opening inventory")
                added += 1
                if sku == "DSK-101":
                    order = create_order(customer="North Studio", product_id=product.pk, quantity=12)
                    reserve_order(order.pk)
                elif sku == "LIV-201":
                    create_order(customer="Fieldwork Co.", product_id=product.pk, quantity=6)
        self.stdout.write(self.style.SUCCESS(f"Demo ready: added {added} products. Existing stock and orders retained."))
