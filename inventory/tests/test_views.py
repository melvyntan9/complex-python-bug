from django.test import Client, TestCase
from django.urls import reverse

from inventory.models import Activity, Order, Product


class WorkspaceTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            sku="MUG-1", name="Desk mug", category="Workspace", price="18.50", on_hand=40,
        )

    def create(self, client=None, quantity=6):
        return (client or self.client).post(reverse("order_create"), {
            "customer": "Workshop team", "product": self.product.pk, "quantity": quantity,
        })

    def test_dashboard_and_catalog_render_visible_counts(self):
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Good things, in stock.")
        self.assertContains(response, "Desk mug")
        self.assertEqual(response.context["summary"]["available"], 40)
        self.assertContains(self.client.get(reverse("products")), "+ Receive")

    def test_empty_workspace_renders_zero_counts(self):
        self.product.delete()
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["summary"], {
            "on_hand": 0, "reserved": 0, "products": 0, "available": 0, "open_orders": 0,
        })
        self.assertContains(response, "Your catalog is empty.")
        self.assertContains(response, "No orders yet.")

    def test_create_reserve_ship_and_receive_flow_persists(self):
        response = self.create()
        order = Order.objects.get()
        self.assertRedirects(response, reverse("order_detail", args=[order.pk]))
        self.client.post(reverse("order_reserve", args=[order.pk]))
        response = self.client.post(reverse("order_ship", args=[order.pk]), {"quantity": 6}, follow=True)
        self.assertContains(response, "Shipment dispatched: 6 units.")
        self.assertContains(response, "This order is closed.")
        self.product.refresh_from_db()
        self.assertEqual((self.product.on_hand, self.product.reserved), (34, 0))
        response = self.client.post(reverse("receive", args=[self.product.pk]), {"quantity": 10, "note": "Box 7"}, follow=True)
        self.assertContains(response, "Received 10 units of Desk mug.")
        self.product.refresh_from_db()
        self.assertEqual(self.product.on_hand, 44)
        fresh_client = Client()
        self.assertContains(fresh_client.get(reverse("orders")), order.reference)
        self.assertContains(fresh_client.get(reverse("activity")), "Box 7")

    def test_cancel_action_closes_draft(self):
        self.create()
        order = Order.objects.get()
        response = self.client.post(reverse("order_cancel", args=[order.pk]), follow=True)
        self.assertContains(response, "Unshipped units have been cancelled.")
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)

    def test_get_cannot_mutate_orders(self):
        self.create()
        order = Order.objects.get()
        before = Activity.objects.count()
        for name in ["order_reserve", "order_ship", "order_cancel"]:
            self.assertEqual(self.client.get(reverse(name, args=[order.pk])).status_code, 405)
        self.assertEqual(Activity.objects.count(), before)

    def test_csrf_required_for_all_mutations(self):
        self.create()
        order = Order.objects.get()
        client = Client(enforce_csrf_checks=True)
        targets = [
            ("order_create", []), ("order_reserve", [order.pk]),
            ("order_ship", [order.pk]), ("order_cancel", [order.pk]),
            ("receive", [self.product.pk]),
        ]
        before = Activity.objects.count()
        for name, args in targets:
            self.assertEqual(client.post(reverse(name, args=args), {"quantity": 1}).status_code, 403)
        self.assertEqual(Activity.objects.count(), before)

    def test_csrf_session_allows_form_submission(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("order_create"))
        response = client.post(reverse("order_create"), {
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            "customer": "Client", "product": self.product.pk, "quantity": 2,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.get().quantity, 2)

    def test_invalid_create_and_receive_inputs_show_errors(self):
        for quantity in ["0", "-4", "1.5", "1000001", "999999999999999999999999999999"]:
            response = self.create(quantity=quantity)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
            response = self.client.post(reverse("receive", args=[self.product.pk]), {"quantity": quantity})
            self.assertTrue(response.context["form"].errors)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Activity.objects.count(), 0)

    def test_reservation_and_shipping_errors_are_friendly(self):
        self.create(quantity=50)
        order = Order.objects.get()
        response = self.client.post(reverse("order_reserve", args=[order.pk]), follow=True)
        self.assertContains(response, "Only 40 units are available.")
        response = self.client.post(reverse("order_ship", args=[order.pk]), {"quantity": "0"}, follow=True)
        self.assertContains(response, "greater than or equal to 1")
        response = self.client.post(reverse("order_ship", args=[order.pk]), {"quantity": "2"}, follow=True)
        self.assertContains(response, "Reserve this order before shipping.")

    def test_unknown_resources_return_404(self):
        self.assertEqual(self.client.get(reverse("order_detail", args=[999])).status_code, 404)
        self.assertEqual(self.client.post(reverse("order_reserve", args=[999])).status_code, 404)
        self.assertEqual(self.client.get(reverse("receive", args=[999])).status_code, 404)

    def test_customer_text_is_escaped_and_orders_can_be_filtered(self):
        self.client.post(reverse("order_create"), {
            "customer": "<script>alert(1)</script>", "product": self.product.pk, "quantity": 1,
        })
        response = self.client.get(reverse("orders"))
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>")
        response = self.client.get(reverse("orders"), {"status": "shipped"})
        self.assertContains(response, "No orders match this view.")
