from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from tasks.models import Note, Task

HTMX_HEADERS = {"HX-Request": "true"}


class TaskTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.yesterday = cls.today - timedelta(days=1)
        cls.tomorrow = cls.today + timedelta(days=1)
        cls.owner = get_user_model().objects.create_user("owner", password="test-password")
        cls.stranger = get_user_model().objects.create_user("stranger", password="test-password")

    def setUp(self):
        self.client.force_login(self.owner)

    def make_task(self, title="Read", **fields):
        fields.setdefault("owner", self.owner)
        fields.setdefault("scheduled_date", self.today)
        return Task.objects.create(title=title, **fields)

    def make_note(self, task, body="First note"):
        return Note.objects.create(task=task, body=body)
