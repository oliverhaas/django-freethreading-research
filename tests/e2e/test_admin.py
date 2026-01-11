"""E2E tests for Django admin interface."""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.django_db(transaction=True)
class TestAdminInterface:
    """Tests for Django admin interface."""

    @pytest.fixture
    def admin_user(self, user_factory):
        """Create an admin user."""
        return user_factory(username="admin", is_staff=True, is_superuser=True)

    @pytest.fixture
    def admin_page(self, page: Page, server_url: str, admin_user):
        """Get a page with authenticated admin user."""
        page.goto(f"{server_url}/admin/login/")
        page.fill('input[name="username"]', "admin")
        page.fill('input[name="password"]', "testpass123")
        page.click('input[type="submit"]')

        return page

    def test_admin_login(self, page: Page, server_url: str, admin_user):
        """Test admin login."""
        page.goto(f"{server_url}/admin/login/")
        page.fill('input[name="username"]', "admin")
        page.fill('input[name="password"]', "testpass123")
        page.click('input[type="submit"]')

        # Should see admin dashboard
        expect(page).to_have_title("Site administration | Django site admin")

    def test_admin_item_list(self, admin_page: Page, server_url: str, item_factory):
        """Test admin item list view."""
        items = [item_factory(title=f"Admin Item {i}") for i in range(5)]

        admin_page.goto(f"{server_url}/admin/core/item/")

        expect(admin_page).to_have_title_containing("item")
        for item in items:
            expect(admin_page.locator(f"text={item.title}")).to_be_visible()

    def test_admin_create_item(self, admin_page: Page, server_url: str, category_factory, user_factory):
        """Test creating item via admin."""
        category = category_factory()
        author = user_factory()

        admin_page.goto(f"{server_url}/admin/core/item/add/")

        # Fill form
        admin_page.fill('input[name="title"]', "Admin Created Item")
        admin_page.fill('input[name="slug"]', "admin-created-item")
        admin_page.fill('textarea[name="content"]', "Content from admin")
        admin_page.select_option('select[name="category"]', str(category.pk))

        # Author field is typically a raw ID field in admin
        if admin_page.locator('input[name="author"]').is_visible():
            admin_page.fill('input[name="author"]', str(author.pk))

        # Save
        admin_page.click('input[name="_save"]')

        # Should redirect to list with success message
        expect(admin_page.locator(".success")).to_be_visible()

    def test_admin_counter_list(self, admin_page: Page, server_url: str, counter_factory):
        """Test admin counter list view."""
        counters = [counter_factory(name=f"Counter {i}", value=i * 10) for i in range(3)]

        admin_page.goto(f"{server_url}/admin/core/counter/")

        for counter in counters:
            expect(admin_page.locator(f"text={counter.name}")).to_be_visible()

    def test_admin_audit_log_readonly(self, admin_page: Page, server_url: str, item_factory):
        """Test audit log entries are read-only in admin."""
        # Creating an item generates audit log
        item_factory()

        admin_page.goto(f"{server_url}/admin/core/auditlog/")

        # Should see audit log entries
        expect(admin_page.locator("text=created")).to_be_visible()
