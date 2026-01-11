"""URL patterns for core app."""
from django.urls import path

from core import views

app_name = "core"

urlpatterns = [
    # Homepage
    path("", views.index, name="index"),
    # Health check
    path("health/", views.health_check, name="health_check"),
    # Item CRUD - FBV
    path("items/create/", views.item_create, name="item_create_fbv"),
    # Item CRUD - CBV
    path("items/", views.ItemListView.as_view(), name="item_list"),
    path("items/<slug:slug>/", views.ItemDetailView.as_view(), name="item_detail"),
    path("items/<slug:slug>/edit/", views.ItemUpdateView.as_view(), name="item_update"),
    path("items/<slug:slug>/delete/", views.ItemDeleteView.as_view(), name="item_delete"),
    path("items/new/", views.ItemCreateView.as_view(), name="item_create"),
    # Counter API (for concurrency testing)
    path("api/counter/<int:pk>/increment/", views.counter_increment, name="counter_increment"),
    path("api/counter/<int:pk>/atomic-increment/", views.counter_atomic_increment, name="counter_atomic_increment"),
    # Bulk operations
    path("api/items/bulk/", views.bulk_create_items, name="bulk_create_items"),
    # Async views
    path("api/async/", views.async_index, name="async_index"),
    path("api/async/parallel-db/", views.async_parallel_db, name="async_parallel_db"),
    path("api/async/cpu-bound/", views.cpu_bound_async, name="cpu_bound_async"),
]
