from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("inventory/", views.products, name="products"),
    path("inventory/<int:pk>/receive/", views.receive, name="receive"),
    path("orders/", views.orders, name="orders"),
    path("orders/new/", views.order_create, name="order_create"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/reserve/", views.order_action, {"action": "reserve"}, name="order_reserve"),
    path("orders/<int:pk>/ship/", views.order_action, {"action": "ship"}, name="order_ship"),
    path("orders/<int:pk>/cancel/", views.order_action, {"action": "cancel"}, name="order_cancel"),
    path("activity/", views.activity, name="activity"),
]
