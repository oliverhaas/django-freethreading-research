"""Factory Boy factories for model creation."""
from __future__ import annotations

import factory
from django.contrib.auth.models import User
from factory.django import DjangoModelFactory

from core.models import Category, Counter, Item, Tag


class UserFactory(DjangoModelFactory):
    """Factory for User model."""

    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    is_active = True


class CategoryFactory(DjangoModelFactory):
    """Factory for Category model."""

    class Meta:
        model = Category

    name = factory.Sequence(lambda n: f"Category {n}")
    slug = factory.LazyAttribute(lambda obj: obj.name.lower().replace(" ", "-"))
    description = factory.Faker("paragraph")


class ItemFactory(DjangoModelFactory):
    """Factory for Item model."""

    class Meta:
        model = Item

    title = factory.Sequence(lambda n: f"Test Item {n}")
    slug = factory.LazyAttribute(lambda obj: obj.title.lower().replace(" ", "-"))
    content = factory.Faker("paragraphs", nb=3, ext_word_list=None)
    status = Item.Status.DRAFT
    category = factory.SubFactory(CategoryFactory)
    author = factory.SubFactory(UserFactory)
    is_featured = False

    @factory.lazy_attribute
    def content(self):
        """Generate content as a string."""
        from faker import Faker

        fake = Faker()
        return "\n\n".join(fake.paragraphs(nb=3))


class TagFactory(DjangoModelFactory):
    """Factory for Tag model."""

    class Meta:
        model = Tag

    name = factory.Sequence(lambda n: f"tag{n}")


class CounterFactory(DjangoModelFactory):
    """Factory for Counter model."""

    class Meta:
        model = Counter

    name = factory.Sequence(lambda n: f"counter{n}")
    value = 0
