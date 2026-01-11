"""Unit tests for views."""
import pytest
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
class TestIndexView:
    """Tests for index view."""

    def test_index_view_returns_200(self, client: Client):
        """Test index view returns 200."""
        response = client.get(reverse("core:index"))
        assert response.status_code == 200

    def test_index_view_shows_published_items(self, client: Client, item_factory):
        """Test index view shows only published items."""
        from core.models import Item

        draft = item_factory(title="Draft Item", status=Item.Status.DRAFT)
        published = item_factory(title="Published Item", status=Item.Status.PUBLISHED)

        response = client.get(reverse("core:index"))
        content = response.content.decode()

        assert "Published Item" in content
        assert "Draft Item" not in content


@pytest.mark.django_db
class TestItemListView:
    """Tests for item list view."""

    def test_item_list_view_returns_200(self, client: Client):
        """Test item list view returns 200."""
        response = client.get(reverse("core:item_list"))
        assert response.status_code == 200

    def test_item_list_view_filters_by_status(self, client: Client, item_factory):
        """Test item list view filters by status."""
        from core.models import Item

        item_factory(title="Draft Item", status=Item.Status.DRAFT)
        item_factory(title="Published Item", status=Item.Status.PUBLISHED)

        response = client.get(reverse("core:item_list") + "?status=published")
        content = response.content.decode()

        assert "Published Item" in content
        assert "Draft Item" not in content


@pytest.mark.django_db
class TestItemDetailView:
    """Tests for item detail view."""

    def test_item_detail_view_returns_200(self, client: Client, item_factory):
        """Test item detail view returns 200."""
        item = item_factory(slug="test-item")
        response = client.get(reverse("core:item_detail", kwargs={"slug": "test-item"}))
        assert response.status_code == 200

    def test_item_detail_increments_view_count(self, client: Client, item_factory):
        """Test item detail view increments view count."""
        item = item_factory(slug="test-item", view_count=0)

        client.get(reverse("core:item_detail", kwargs={"slug": "test-item"}))

        item.refresh_from_db()
        assert item.view_count == 1


@pytest.mark.django_db
class TestHealthCheckView:
    """Tests for health check view."""

    def test_health_check_returns_200(self, client: Client):
        """Test health check returns 200."""
        response = client.get(reverse("core:health_check"))
        assert response.status_code == 200

    def test_health_check_returns_json(self, client: Client):
        """Test health check returns JSON."""
        response = client.get(reverse("core:health_check"))
        data = response.json()

        assert data["status"] == "healthy"
        assert "python_version" in data
        assert "gil_enabled" in data


@pytest.mark.django_db
class TestCounterViews:
    """Tests for counter API views."""

    def test_counter_increment(self, client: Client, counter_factory):
        """Test counter increment endpoint."""
        counter = counter_factory(value=0)
        response = client.post(reverse("core:counter_increment", kwargs={"pk": counter.pk}))

        assert response.status_code == 200
        data = response.json()
        assert data["value"] == 1

    def test_counter_atomic_increment(self, client: Client, counter_factory):
        """Test atomic counter increment endpoint."""
        counter = counter_factory(value=0)
        response = client.post(reverse("core:counter_atomic_increment", kwargs={"pk": counter.pk}))

        assert response.status_code == 200
        data = response.json()
        assert data["value"] == 1
