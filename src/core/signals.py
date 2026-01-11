"""Signal handlers for testing Django signals."""
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from core.models import AuditLog, Item


@receiver(pre_save, sender=Item)
def item_pre_save(sender, instance, **kwargs):
    """Log item changes before save."""
    if instance.pk:
        try:
            old = Item.objects.get(pk=instance.pk)
            if old.status != instance.status:
                instance._status_changed = True
                instance._old_status = old.status
        except Item.DoesNotExist:
            pass


@receiver(post_save, sender=Item)
def item_post_save(sender, instance, created, **kwargs):
    """Create audit log entry after item save."""
    action = "created" if created else "updated"
    AuditLog.objects.create(
        action=action,
        model_name="Item",
        object_id=instance.pk,
        data={
            "title": instance.title,
            "status": instance.status,
            "status_changed": getattr(instance, "_status_changed", False),
        },
    )


@receiver(post_delete, sender=Item)
def item_post_delete(sender, instance, **kwargs):
    """Create audit log entry after item delete."""
    AuditLog.objects.create(
        action="deleted",
        model_name="Item",
        object_id=instance.pk,
        data={"title": instance.title},
    )
