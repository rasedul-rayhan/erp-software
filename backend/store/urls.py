from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health_check),
    path("products", views.list_products),
    path("offers", views.list_offers),
    path("homepage-content", views.homepage_content),
    path("pages/<slug:slug>", views.site_page),
    path("orders", views.create_order),
    path("orders/<str:reference>", views.lookup_order),
]
