"""E2E tests for CRUD operations."""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.django_db(transaction=True)
class TestItemCRUD:
    """Tests for Item CRUD operations using Playwright."""

    @pytest.fixture
    def authenticated_page(self, page: Page, server_url: str, user_factory):
        """Get a page with authenticated user."""
        user = user_factory(username="cruduser")

        page.goto(f"{server_url}/accounts/login/")
        page.fill('input[name="login"]', "cruduser")
        page.fill('input[name="password"]', "testpass123")
        page.click('button[type="submit"]')

        return page, user, server_url

    def test_view_item_list(self, page: Page, server_url: str, item_factory):
        """Test viewing item list."""
        items = [item_factory(title=f"List Item {i}") for i in range(5)]

        page.goto(f"{server_url}/items/")

        expect(page).to_have_title("Items")
        for item in items:
            expect(page.locator(f"text={item.title}")).to_be_visible()

    def test_view_item_detail(self, page: Page, server_url: str, item_factory):
        """Test viewing item detail."""
        item = item_factory(title="Detail Test Item", content="This is the content.")

        page.goto(f"{server_url}/items/{item.slug}/")

        expect(page.locator("h1")).to_contain_text("Detail Test Item")
        expect(page.locator("text=This is the content.")).to_be_visible()

    def test_create_item(self, authenticated_page, category_factory):
        """Test creating an item."""
        page, user, server_url = authenticated_page
        category = category_factory()

        page.goto(f"{server_url}/items/new/")

        # Fill form
        page.fill('input[name="title"]', "New E2E Item")
        page.fill(
            'textarea[name="content"]',
            "This is content for the new E2E test item. It needs to be long enough to pass validation.",
        )
        page.select_option('select[name="category"]', str(category.pk))

        # Submit
        page.click('button[type="submit"]')

        # Should redirect to item detail
        expect(page.locator("h1")).to_contain_text("New E2E Item")

    def test_update_item(self, authenticated_page, item_factory):
        """Test updating an item."""
        page, user, server_url = authenticated_page
        item = item_factory(title="Original Title", author=user)

        page.goto(f"{server_url}/items/{item.slug}/edit/")

        # Update title
        page.fill('input[name="title"]', "Updated E2E Title")
        page.click('button[type="submit"]')

        # Should redirect to detail with updated title
        expect(page.locator("h1")).to_contain_text("Updated E2E Title")

    def test_delete_item(self, authenticated_page, item_factory):
        """Test deleting an item."""
        page, user, server_url = authenticated_page
        item = item_factory(title="To Be Deleted", author=user)

        page.goto(f"{server_url}/items/{item.slug}/delete/")

        # Confirm deletion
        page.click('button[type="submit"]')

        # Should redirect to home
        expect(page).to_have_url(server_url + "/")


@pytest.mark.django_db(transaction=True)
class TestFiltering:
    """Tests for filtering functionality."""

    def test_filter_by_status(self, page: Page, server_url: str, item_factory):
        """Test filtering items by status."""
        from core.models import Item

        draft = item_factory(title="Draft Item", status=Item.Status.DRAFT)
        published = item_factory(title="Published Item", status=Item.Status.PUBLISHED)

        # View all items
        page.goto(f"{server_url}/items/")
        expect(page.locator(f"text={draft.title}")).to_be_visible()
        expect(page.locator(f"text={published.title}")).to_be_visible()

        # Filter by published
        page.goto(f"{server_url}/items/?status=published")
        expect(page.locator(f"text={published.title}")).to_be_visible()
        expect(page.locator(f"text={draft.title}")).not_to_be_visible()

        # Filter by draft
        page.goto(f"{server_url}/items/?status=draft")
        expect(page.locator(f"text={draft.title}")).to_be_visible()
        expect(page.locator(f"text={published.title}")).not_to_be_visible()
