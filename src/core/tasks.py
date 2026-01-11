"""Celery tasks for testing task queue with free-threading."""
import time

from celery import shared_task


@shared_task
def add(x: int, y: int) -> int:
    """Simple addition task for testing."""
    return x + y


@shared_task
def cpu_intensive_task(n: int = 35) -> int:
    """CPU-intensive Fibonacci task."""

    def fib(n):
        if n <= 1:
            return n
        return fib(n - 1) + fib(n - 2)

    return fib(n)


@shared_task
def increment_counter(counter_id: int, times: int = 1) -> int:
    """Increment counter multiple times (for concurrency testing)."""
    from core.models import Counter

    counter = Counter.objects.get(pk=counter_id)
    for _ in range(times):
        counter.atomic_increment()
    return counter.value


@shared_task
def bulk_update_items(status: str, new_status: str) -> int:
    """Bulk update item statuses."""
    from core.models import Item

    updated = Item.objects.filter(status=status).update(status=new_status)
    return updated


@shared_task
def send_notification_email(user_id: int, subject: str, message: str) -> bool:
    """Send notification email task."""
    from django.contrib.auth.models import User
    from django.core.mail import send_mail

    try:
        user = User.objects.get(pk=user_id)
        send_mail(
            subject=subject,
            message=message,
            from_email="noreply@example.com",
            recipient_list=[user.email],
            fail_silently=False,
        )
    except User.DoesNotExist:
        return False
    else:
        return True


@shared_task
def simulate_long_task(duration: float = 5.0) -> str:
    """Simulate a long-running task."""
    time.sleep(duration)
    return f"Completed after {duration} seconds"
