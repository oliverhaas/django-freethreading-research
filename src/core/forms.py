"""Forms for testing Django form validation."""
from django import forms
from django.core.exceptions import ValidationError
from django.utils.text import slugify

from core.models import Category, Item, ItemAttachment


class ItemForm(forms.ModelForm):
    """Item creation/update form."""

    tags = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "tag1, tag2, tag3"}),
        help_text="Comma-separated list of tags",
    )

    class Meta:
        model = Item
        fields = ["title", "content", "status", "category", "is_featured"]
        widgets = {
            "content": forms.Textarea(attrs={"rows": 10}),
        }

    def clean_title(self):
        title = self.cleaned_data["title"]
        if len(title) < 5:
            raise ValidationError("Title must be at least 5 characters long.")
        return title

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get("status")
        content = cleaned_data.get("content")

        if status == Item.Status.PUBLISHED and len(content or "") < 50:
            raise ValidationError("Published items must have content with at least 50 characters.")
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.slug:
            instance.slug = slugify(instance.title)
        if commit:
            instance.save()
            self._save_tags(instance)
        return instance

    def _save_tags(self, instance):
        from core.models import Tag

        tags_str = self.cleaned_data.get("tags", "")
        if tags_str:
            tag_names = [t.strip() for t in tags_str.split(",") if t.strip()]
            for name in tag_names:
                tag, _ = Tag.objects.get_or_create(name=name)
                tag.items.add(instance)


class CategoryForm(forms.ModelForm):
    """Category form."""

    class Meta:
        model = Category
        fields = ["name", "description"]

    def clean_name(self):
        name = self.cleaned_data["name"]
        slug = slugify(name)
        if Category.objects.filter(slug=slug).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise ValidationError("A category with this name already exists.")
        return name


class ItemAttachmentForm(forms.ModelForm):
    """File attachment form."""

    class Meta:
        model = ItemAttachment
        fields = ["file"]

    def clean_file(self):
        file = self.cleaned_data["file"]
        if file.size > 10 * 1024 * 1024:  # 10 MB
            raise ValidationError("File size must be under 10 MB.")
        return file
