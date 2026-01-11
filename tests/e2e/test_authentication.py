"""E2E tests for authentication flows."""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.django_db(transaction=True)
class TestAuthentication:
    """Tests for authentication flows using Playwright."""

    def test_signup_page_loads(self, page: Page, server_url: str):
        """Test signup page loads correctly."""
        page.goto(f"{server_url}/accounts/signup/")
        expect(page).to_have_title("Signup")

    def test_login_page_loads(self, page: Page, server_url: str):
        """Test login page loads correctly."""
        page.goto(f"{server_url}/accounts/login/")
        expect(page).to_have_title("Sign In")

    def test_user_signup(self, page: Page, server_url: str):
        """Test user can sign up."""
        page.goto(f"{server_url}/accounts/signup/")

        # Fill signup form
        page.fill('input[name="username"]', "testuser")
        page.fill('input[name="email"]', "test@example.com")
        page.fill('input[name="password1"]', "TestPass123!")
        page.fill('input[name="password2"]', "TestPass123!")

        # Submit form
        page.click('button[type="submit"]')

        # Should redirect to home or verification page
        expect(page).not_to_have_url(f"{server_url}/accounts/signup/")

    def test_user_login_logout(self, page: Page, server_url: str, user_factory):
        """Test user can login and logout."""
        user = user_factory(username="logintest", password="testpass123")

        # Login
        page.goto(f"{server_url}/accounts/login/")
        page.fill('input[name="login"]', "logintest")
        page.fill('input[name="password"]', "testpass123")
        page.click('button[type="submit"]')

        # Should be logged in and redirected
        expect(page).not_to_have_url(f"{server_url}/accounts/login/")

        # Navigate to homepage and verify logged in state
        page.goto(server_url)
        expect(page.locator("text=logintest")).to_be_visible()

        # Logout
        page.click("a[href*='logout']")

        # Confirm logout
        if page.url.endswith("/logout/"):
            page.click('button[type="submit"]')

        # Should be logged out
        page.goto(server_url)
        expect(page.locator("text=Login")).to_be_visible()


@pytest.mark.django_db(transaction=True)
class TestProtectedPages:
    """Tests for protected page access."""

    def test_item_create_requires_login(self, page: Page, server_url: str):
        """Test item creation requires authentication."""
        page.goto(f"{server_url}/items/new/")

        # Should redirect to login
        expect(page).to_have_url_containing("login")

    def test_authenticated_user_can_create_item(self, page: Page, server_url: str, user_factory, category_factory):
        """Test authenticated user can access item creation."""
        user = user_factory(username="creator")
        category = category_factory()

        # Login
        page.goto(f"{server_url}/accounts/login/")
        page.fill('input[name="login"]', "creator")
        page.fill('input[name="password"]', "testpass123")
        page.click('button[type="submit"]')

        # Navigate to create item
        page.goto(f"{server_url}/items/new/")

        # Should be able to see the form
        expect(page.locator("form")).to_be_visible()
        expect(page.locator('input[name="title"]')).to_be_visible()
