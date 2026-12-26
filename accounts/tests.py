from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Profile

User = get_user_model()
PASSWORD = "plan-my-day-42"

SIGNUP_DATA = {
    "full_name": "Ada Obi",
    "username": "ada",
    "email": "ada@example.com",
    "password1": PASSWORD,
    "password2": PASSWORD,
    "accept_privacy_policy": "on",
}


class SignupTests(TestCase):
    def submit(self, **changes):
        return self.client.post(reverse("accounts:signup"), {**SIGNUP_DATA, **changes})

    def assert_rejected(self, field_name, **changes):
        response = self.submit(**changes)
        self.assertEqual(response.status_code, 200)
        self.assertIn(field_name, response.context["form"].errors)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertFalse(Profile.objects.exists())

    def test_valid_signup_creates_account_and_logs_in(self):
        response = self.submit(email="Ada@Example.com")
        self.assertRedirects(response, settings.LOGIN_REDIRECT_URL, fetch_redirect_response=False)
        new_user = User.objects.get(username="ada")
        self.assertEqual(new_user.email, "ada@example.com")
        self.assertEqual(new_user.profile.full_name, "Ada Obi")
        self.assertEqual(str(new_user.profile), "Ada Obi")
        self.assertIsNotNone(new_user.profile.privacy_policy_accepted_at)
        self.assertTrue(new_user.check_password(PASSWORD))
        self.assertIn("_auth_user_id", self.client.session)

    def test_every_field_is_required(self):
        for field_name in SIGNUP_DATA:
            with self.subTest(field_name):
                self.assert_rejected(field_name, **{field_name: ""})

    def test_bad_values_are_rejected(self):
        self.assert_rejected("email", email="not-an-email")
        self.assert_rejected("full_name", full_name="a" * 151)
        self.assert_rejected("password2", password2="something-else-42")
        self.assert_rejected("password2", password1="abc", password2="abc")

    def test_taken_username_and_email_are_rejected_in_any_case(self):
        User.objects.create_user("ada", "ada@example.com", PASSWORD)
        response = self.submit(username="ADA", email="ADA@example.com")
        self.assertIn("username", response.context["form"].errors)
        self.assertIn("email", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_passwords_are_not_sent_back_after_an_error(self):
        response = self.submit(accept_privacy_policy="")
        self.assertContains(response, "Tick the box")
        self.assertContains(response, 'value="Ada Obi"')
        self.assertNotContains(response, PASSWORD)

    def test_logged_in_user_is_redirected_away(self):
        self.client.force_login(User.objects.create_user("ada", password=PASSWORD))
        for page_name in ["signup", "login"]:
            response = self.client.get(reverse(f"accounts:{page_name}"))
            self.assertRedirects(response, settings.LOGIN_REDIRECT_URL, fetch_redirect_response=False)


class LoginLogoutTests(TestCase):
    def setUp(self):
        User.objects.create_user("ada", password=PASSWORD)

    def log_in(self, password=PASSWORD, **extra):
        return self.client.post(reverse("accounts:login"), {"username": "ada", "password": password, **extra})

    def test_correct_password_logs_in(self):
        response = self.log_in()
        self.assertRedirects(response, settings.LOGIN_REDIRECT_URL, fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)

    def test_wrong_password_is_rejected(self):
        response = self.log_in("wrong-password")
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_next_stays_on_this_site(self):
        self.assertEqual(self.log_in(next="/tasks/7/").url, "/tasks/7/")
        self.client.logout()
        self.assertEqual(self.log_in(next="https://evil.example/").url, settings.LOGIN_REDIRECT_URL)

    def test_logout_needs_post(self):
        self.log_in()
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("accounts:logout"), follow=True)
        self.assertContains(response, "logged out")
        self.assertNotIn("_auth_user_id", self.client.session)


class PageTests(TestCase):
    def test_pages_load(self):
        for page_name in ["signup", "login"]:
            with self.subTest(page_name):
                self.assertEqual(self.client.get(reverse(f"accounts:{page_name}")).status_code, 200)

    def test_signup_links_to_privacy_policy(self):
        response = self.client.get(reverse("accounts:signup"))
        self.assertContains(response, reverse("core:privacy_policy"))

    def test_forms_reject_posts_without_csrf_token(self):
        strict_client = Client(enforce_csrf_checks=True)
        for page_name in ["signup", "login", "logout"]:
            with self.subTest(page_name):
                self.assertEqual(strict_client.post(reverse(f"accounts:{page_name}")).status_code, 403)
