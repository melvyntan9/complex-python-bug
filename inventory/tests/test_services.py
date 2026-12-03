from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from inventory import selectors, services
from inventory.models import Activity, Order, Product


class FulfillmentTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            sku="TEST-1", name="Notebook", category="Stationery", price=Decimal("12.50"), on_hand=30,
        )

    def create(self, quantity=10):
        return services.create_order(customer="Studio", product_id=self.product.pk, quantity=quantity)

    def test_draft_preserves_stock_and_captures_price(self):
        order = self.create()
        self.product.price = Decimal("15.00")
        self.product.save()
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.DRAFT)
        self.assertEqual(order.total, Decimal("125.00"))
        self.assertEqual(self.product.reserved, 0)
        self.assertEqual(Activity.objects.count(), 1)

    def test_reservation_allocates_available_stock(self):
        order = self.create()
        services.reserve_order(order.pk)
        self.product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved, self.product.available), (30, 10, 20))
        self.assertEqual(order.status, Order.Status.RESERVED)
        self.assertEqual(selectors.catalog().get().available_units, 20)

    def test_full_shipment_closes_order(self):
        order = self.create()
        services.reserve_order(order.pk)
        services.ship_order(order.pk, 10)
        self.product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (20, 0))
        self.assertEqual((order.shipped, order.remaining, order.status), (10, 0, Order.Status.SHIPPED))

    def test_partial_shipment_can_be_completed(self):
        order = self.create()
        services.reserve_order(order.pk)
        services.ship_order(order.pk, 4)
        self.product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (26, 6))
        self.assertEqual((order.shipped, order.remaining, order.status), (4, 6, Order.Status.PARTIAL))
        services.ship_order(order.pk, 6)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.SHIPPED)

    def test_cancel_reserved_order_preserves_other_reservations(self):
        first, second = self.create(10), self.create(8)
        services.reserve_order(first.pk)
        services.reserve_order(second.pk)
        services.cancel_order(first.pk)
        self.product.refresh_from_db()
        first.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (30, 8))
        self.assertEqual(first.status, Order.Status.CANCELLED)

    def test_cancel_draft_does_not_change_stock(self):
        order = self.create()
        services.cancel_order(order.pk)
        self.product.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (30, 0))

    def test_receipt_adds_stock_without_changing_allocations(self):
        order = self.create()
        services.reserve_order(order.pk)
        services.receive_stock(self.product.pk, 15, "Delivery 42")
        self.product.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (45, 10))
        self.assertIn("Delivery 42", Activity.objects.first().description)

    def test_oversell_is_rejected_without_partial_changes(self):
        first, second = self.create(25), self.create(10)
        services.reserve_order(first.pk)
        before = Activity.objects.count()
        with self.assertRaises(ValidationError):
            services.reserve_order(second.pk)
        self.product.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(self.product.reserved, 25)
        self.assertEqual(second.status, Order.Status.DRAFT)
        self.assertEqual(Activity.objects.count(), before)

    def test_invalid_quantity_inputs_are_rejected(self):
        for quantity in [0, -1, True, 1.5, "2", 1_000_001, 10**30]:
            with self.subTest(quantity=quantity):
                with self.assertRaises(ValidationError):
                    self.create(quantity)
                with self.assertRaises(ValidationError):
                    services.receive_stock(self.product.pk, quantity)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Activity.objects.count(), 0)

    def test_inventory_capacity_is_validated(self):
        self.product.on_hand = 2_147_483_647
        self.product.save()
        with self.assertRaises(ValidationError):
            services.receive_stock(self.product.pk, 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.on_hand, 2_147_483_647)

    def test_customer_and_receipt_reference_validation(self):
        for customer in [" ", "x" * 101]:
            with self.assertRaises(ValidationError):
                services.create_order(customer=customer, product_id=self.product.pk, quantity=1)
        with self.assertRaises(ValidationError):
            services.receive_stock(self.product.pk, 1, "x" * 121)
        self.assertEqual(Activity.objects.count(), 0)

    def test_ship_draft_and_excess_quantity_are_rejected(self):
        order = self.create()
        with self.assertRaises(ValidationError):
            services.ship_order(order.pk, 1)
        services.reserve_order(order.pk)
        with self.assertRaises(ValidationError):
            services.ship_order(order.pk, 11)
        self.product.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (30, 10))

    def test_repeat_reservation_and_closed_transitions_are_rejected(self):
        order = self.create()
        services.reserve_order(order.pk)
        with self.assertRaises(ValidationError):
            services.reserve_order(order.pk)
        services.ship_order(order.pk, 10)
        before = Activity.objects.count()
        for operation in [services.reserve_order, services.cancel_order]:
            with self.assertRaises(ValidationError):
                operation(order.pk)
        with self.assertRaises(ValidationError):
            services.ship_order(order.pk, 1)
        self.assertEqual(Activity.objects.count(), before)

    def test_cancelled_order_cannot_be_mutated(self):
        order = self.create()
        services.cancel_order(order.pk)
        for operation in [services.reserve_order, services.cancel_order]:
            with self.assertRaises(ValidationError):
                operation(order.pk)
        with self.assertRaises(ValidationError):
            services.ship_order(order.pk, 1)

    def test_summary_counts_open_orders(self):
        first, second = self.create(10), self.create(5)
        services.reserve_order(first.pk)
        services.cancel_order(second.pk)
        summary = selectors.dashboard_summary()
        self.assertEqual(summary, {"on_hand": 30, "reserved": 10, "products": 1, "available": 20, "open_orders": 1})


class SeedTests(TestCase):
    def test_seed_is_repeatable_and_preserves_existing_stock(self):
        call_command("seed_demo", verbosity=0)
        product = Product.objects.get(sku="DSK-101")
        services.receive_stock(product.pk, 3)
        before = (Product.objects.count(), Order.objects.count(), Activity.objects.count())
        call_command("seed_demo", verbosity=0)
        product.refresh_from_db()
        self.assertEqual(product.on_hand, 83)
        self.assertEqual(before, (Product.objects.count(), Order.objects.count(), Activity.objects.count()))
