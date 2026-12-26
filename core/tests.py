from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from tasks.models import Note, Task

HTMX_HEADERS = {"HX-Request": "true"}


class TaskTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.yesterday = cls.today - timedelta(days=1)
        cls.tomorrow = cls.today + timedelta(days=1)

        # No password: tests use force_login, so skip the slow hashing
        User = get_user_model()
        cls.owner = User.objects.create_user("owner")
        cls.stranger = User.objects.create_user("stranger")

    def setUp(self):
        self.client.force_login(self.owner)

    def make_task(self, title="Read", **fields):
        fields = {"owner": self.owner, "scheduled_date": self.today, **fields}
        return Task.objects.create(title=title, **fields)

    def make_note(self, task, body="First note"):
        return Note.objects.create(task=task, body=body)


class LandingTests(TaskTestCase):
    def test_visitors_see_the_landing_page(self):
        self.client.logout()
        response = self.client.get(reverse("core:landing"))
        self.assertTemplateUsed(response, "core/landing.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "TodoApp")

    def test_logged_in_users_go_to_today(self):
        response = self.client.get(reverse("core:landing"))
        self.assertRedirects(
            response, reverse("tasks:task_list"), fetch_redirect_response=False
        )


class PageTests(SimpleTestCase):
    def test_privacy_policy_loads(self):
        response = self.client.get(reverse("core:privacy_policy"))
        self.assertEqual(response.status_code, 200)