"""Unit tests for signals."""
import pytest

from core.models import AuditLog, Item


@pytest.mark.django_db
class TestItemSignals:
    """Tests for Item signals."""

    def test_item_create_creates_audit_log(self, item_factory):
        """Test creating an item creates an audit log entry."""
        initial_count = AuditLog.objects.count()
        item = item_factory()

        assert AuditLog.objects.count() == initial_count + 1
        log = AuditLog.objects.latest("timestamp")
        assert log.action == "created"
        assert log.model_name == "Item"
        assert log.object_id == item.pk

    def test_item_update_creates_audit_log(self, item_factory):
        """Test updating an item creates an audit log entry."""
        item = item_factory()
        initial_count = AuditLog.objects.count()

        item.title = "Updated Title"
        item.save()

        assert AuditLog.objects.count() == initial_count + 1
        log = AuditLog.objects.latest("timestamp")
        assert log.action == "updated"
        assert log.model_name == "Item"
        assert log.object_id == item.pk

    def test_item_delete_creates_audit_log(self, item_factory):
        """Test deleting an item creates an audit log entry."""
        item = item_factory()
        item_pk = item.pk
        initial_count = AuditLog.objects.count()

        item.delete()

        assert AuditLog.objects.count() == initial_count + 1
        log = AuditLog.objects.latest("timestamp")
        assert log.action == "deleted"
        assert log.model_name == "Item"
        assert log.object_id == item_pk

    def test_status_change_tracked(self, item_factory):
        """Test status change is tracked in audit log."""
        item = item_factory(status=Item.Status.DRAFT)
        item.status = Item.Status.PUBLISHED
        item.save()

        log = AuditLog.objects.latest("timestamp")
        assert log.data.get("status_changed") is True
