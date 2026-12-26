"""Show / Hide password, tested in a real browser. Skipped if Playwright is not installed."""
import os
from unittest import SkipTest

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None


class ShowPasswordTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise SkipTest("Playwright is not installed")
        # Playwright's event loop makes Django think this is async code.
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
        super().setUpClass()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        super().tearDownClass()

    def check_toggles(self, page_name, input_ids):
        page = self.browser.new_page()
        page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
        page.goto(self.live_server_url + reverse(f"accounts:{page_name}"))
        for input_id in input_ids:
            password_input = page.locator(f"#{input_id}")
            toggle_button = page.locator(f'[data-show-password="{input_id}"]')
            password_input.fill("secret-words")
            expect(password_input).to_have_attribute("type", "password")
            toggle_button.click()
            expect(password_input).to_have_attribute("type", "text")
            expect(toggle_button).to_have_text("Hide")
            expect(toggle_button).to_have_attribute("aria-pressed", "true")
            toggle_button.click()
            expect(password_input).to_have_attribute("type", "password")
            expect(password_input).to_have_value("secret-words")
        page.close()

    def test_signup_toggles(self):
        self.check_toggles("signup", ["id_password1", "id_password2"])

    def test_login_toggle(self):
        self.check_toggles("login", ["id_password"])
