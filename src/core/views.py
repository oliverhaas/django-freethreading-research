"""Views for testing Django view patterns with free-threading."""
import asyncio
import json
import time

from asgiref.sync import sync_to_async
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import models, transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.forms import ItemForm
from core.models import Counter, Item


# Function-Based Views (FBV)
def index(request: HttpRequest) -> HttpResponse:
    """Homepage view."""
    items = Item.objects.filter(status=Item.Status.PUBLISHED).select_related("author", "category")[:10]
    return render(request, "core/index.html", {"items": items})


@login_required
def item_create(request: HttpRequest) -> HttpResponse:
    """Create item view (FBV)."""
    if request.method == "POST":
        form = ItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.author = request.user
            item.save()
            form._save_tags(item)
            return redirect("core:item_detail", slug=item.slug)
    else:
        form = ItemForm()
    return render(request, "core/item_form.html", {"form": form, "action": "Create"})


# Class-Based Views (CBV)
class ItemListView(ListView):
    """List items with pagination."""

    model = Item
    template_name = "core/item_list.html"
    context_object_name = "items"
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related("author", "category")
        if status := self.request.GET.get("status"):
            qs = qs.filter(status=status)
        return qs


class ItemDetailView(DetailView):
    """Item detail view with view count increment."""

    model = Item
    template_name = "core/item_detail.html"
    context_object_name = "item"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Increment view count atomically
        Item.objects.filter(pk=obj.pk).update(view_count=models.F("view_count") + 1)
        obj.refresh_from_db()
        return obj


class ItemCreateView(LoginRequiredMixin, CreateView):
    """Create item CBV."""

    model = Item
    form_class = ItemForm
    template_name = "core/item_form.html"

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["action"] = "Create"
        return context


class ItemUpdateView(LoginRequiredMixin, UpdateView):
    """Update item CBV."""

    model = Item
    form_class = ItemForm
    template_name = "core/item_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["action"] = "Update"
        return context


class ItemDeleteView(LoginRequiredMixin, DeleteView):
    """Delete item CBV."""

    model = Item
    template_name = "core/item_confirm_delete.html"
    success_url = "/"


# API-style views for concurrent testing
@csrf_exempt
@require_http_methods(["POST"])
def counter_increment(request: HttpRequest, pk: int) -> JsonResponse:
    """Non-atomic counter increment (race condition prone)."""
    counter = get_object_or_404(Counter, pk=pk)
    counter.increment()
    return JsonResponse({"value": counter.value})


@csrf_exempt
@require_http_methods(["POST"])
def counter_atomic_increment(request: HttpRequest, pk: int) -> JsonResponse:
    """Atomic counter increment."""
    counter = get_object_or_404(Counter, pk=pk)
    counter.atomic_increment()
    return JsonResponse({"value": counter.value})


@csrf_exempt
@require_http_methods(["POST"])
@transaction.atomic
def bulk_create_items(request: HttpRequest) -> JsonResponse:
    """Bulk create items in transaction."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    items_data = data.get("items", [])
    if not items_data:
        return JsonResponse({"error": "No items provided"}, status=400)

    items = [Item(**item_data) for item_data in items_data]
    Item.objects.bulk_create(items)
    return JsonResponse({"created": len(items)})


# Async views
async def async_index(request: HttpRequest) -> JsonResponse:
    """Async view that demonstrates concurrent operations."""
    start = time.perf_counter()

    # Run multiple async operations concurrently
    results = await asyncio.gather(
        get_items_count(),
        get_published_count(),
        simulate_io_operation(),
    )

    elapsed = time.perf_counter() - start
    return JsonResponse({
        "total_items": results[0],
        "published_items": results[1],
        "io_result": results[2],
        "elapsed_ms": round(elapsed * 1000, 2),
    })


@sync_to_async
def get_items_count() -> int:
    """Get total item count (sync ORM wrapped for async)."""
    return Item.objects.count()


@sync_to_async
def get_published_count() -> int:
    """Get published item count."""
    return Item.objects.filter(status=Item.Status.PUBLISHED).count()


async def simulate_io_operation() -> str:
    """Simulate I/O operation."""
    await asyncio.sleep(0.1)
    return "completed"


async def async_parallel_db(request: HttpRequest) -> JsonResponse:
    """Test parallel database operations in async view."""
    start = time.perf_counter()

    # Run multiple DB queries in parallel
    tasks = [
        sync_to_async(lambda: list(Item.objects.all()[:10]))(),
        sync_to_async(lambda: Item.objects.count())(),
        sync_to_async(lambda: Item.objects.filter(is_featured=True).count())(),
    ]

    results = await asyncio.gather(*tasks)
    elapsed = time.perf_counter() - start

    return JsonResponse({
        "items_count": len(results[0]),
        "total": results[1],
        "featured": results[2],
        "elapsed_ms": round(elapsed * 1000, 2),
    })


async def cpu_bound_async(request: HttpRequest) -> JsonResponse:
    """CPU-bound task in async context (for free-threading testing)."""
    n = int(request.GET.get("n", 30))

    start = time.perf_counter()
    result = await asyncio.to_thread(fibonacci, n)
    elapsed = time.perf_counter() - start

    return JsonResponse({
        "n": n,
        "result": result,
        "elapsed_ms": round(elapsed * 1000, 2),
    })


def fibonacci(n: int) -> int:
    """Recursive Fibonacci (CPU-bound for testing)."""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


# Health check endpoint
def health_check(request: HttpRequest) -> JsonResponse:
    """Health check endpoint."""
    import sys

    gil_enabled = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else "N/A"
    return JsonResponse({
        "status": "healthy",
        "python_version": sys.version,
        "gil_enabled": gil_enabled,
    })
