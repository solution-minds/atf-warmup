from django.test import Client
from django.urls import reverse

from tasks.models import Note, Task

from .base import HTMX_HEADERS, TaskTestCase


class TaskListTests(TaskTestCase):
    url = reverse("tasks:task_list")

    def test_shows_only_own_tasks_for_today_in_their_groups(self):
        morning_task = self.make_task("Stretch", start_time="08:00")
        evening_task = self.make_task("Journal", start_time="19:00")
        self.make_task("Future", scheduled_date=self.tomorrow)
        self.make_task("Private", owner=self.stranger)
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "tasks/task_list.html")
        groups = response.context["day_part_groups"]
        self.assertEqual([group["name"] for group in groups], ["Morning", "Afternoon", "Evening", "Anytime"])
        self.assertEqual([group["tasks"] for group in groups], [[morning_task], [], [evening_task], []])
        self.assertNotContains(response, "Private")
        self.assertNotContains(response, "Future")

    def test_progress(self):
        self.assertEqual(self.client.get(self.url).context["progress_percent"], 0)
        self.make_task(is_completed=True)
        self.make_task()
        self.make_task()
        response = self.client.get(self.url)
        self.assertEqual(response.context["progress_percent"], 33)
        self.assertContains(response, "1 of 3 done")

    def test_overdue_appears_on_today_only(self):
        overdue_task = self.make_task("Old", scheduled_date=self.yesterday)
        self.make_task("Finished", scheduled_date=self.yesterday, is_completed=True)
        self.assertEqual(list(self.client.get(self.url).context["overdue_tasks"]), [overdue_task])
        response = self.client.get(self.url, {"date": self.tomorrow.isoformat()})
        self.assertEqual(list(response.context["overdue_tasks"]), [])

    def test_date_filter(self):
        self.make_task("Future", scheduled_date=self.tomorrow)
        self.assertContains(self.client.get(self.url, {"date": self.tomorrow.isoformat()}), "Future")

    def test_bad_date_falls_back_to_today(self):
        for bad_date in ["abc", "2026-02-31", ""]:
            with self.subTest(date=bad_date):
                response = self.client.get(self.url, {"date": bad_date})
                self.assertEqual(response.context["selected_date"], self.today)


class TaskPageTests(TaskTestCase):
    def form_data(self, **changes):
        return {"title": "Read", "scheduled_date": self.today.isoformat(), "start_time": "", **changes}

    def test_new_task_form_uses_selected_date(self):
        response = self.client.get(reverse("tasks:task_create"), {"date": self.tomorrow.isoformat()})
        self.assertContains(response, f'value="{self.tomorrow.isoformat()}"')
        self.assertEqual(Task.objects.count(), 0)

    def test_create_assigns_logged_in_owner(self):
        response = self.client.post(reverse("tasks:task_create"), self.form_data(owner=self.stranger.pk))
        task = Task.objects.get()
        self.assertEqual(task.owner, self.owner)
        self.assertRedirects(response, task.get_absolute_url())

    def test_invalid_create_saves_nothing(self):
        response = self.client.post(reverse("tasks:task_create"), self.form_data(title=""))
        self.assertContains(response, "This field is required.")
        self.assertEqual(Task.objects.count(), 0)

    def test_view_then_edit(self):
        task = self.make_task()
        view_response = self.client.get(task.get_absolute_url())
        self.assertFalse(view_response.context["is_editing"])
        self.assertNotContains(view_response, 'name="title"')
        edit_response = self.client.get(task.get_absolute_url() + "?edit=1")
        self.assertContains(edit_response, 'name="title"')

    def test_edit_saves(self):
        task = self.make_task()
        response = self.client.post(task.get_absolute_url(), self.form_data(title="Write", start_time="08:30"))
        self.assertRedirects(response, task.get_absolute_url())
        task.refresh_from_db()
        self.assertEqual((task.title, task.start_time.strftime("%H:%M")), ("Write", "08:30"))

    def test_invalid_edit_keeps_old_values(self):
        task = self.make_task()
        response = self.client.post(task.get_absolute_url(), self.form_data(title=""))
        self.assertTrue(response.context["is_editing"])
        self.assertEqual(response.context["task"].title, "Read")

    def test_delete(self):
        task = self.make_task(scheduled_date=self.tomorrow)
        response = self.client.post(reverse("tasks:task_delete", args=[task.pk]))
        self.assertRedirects(response, f"{reverse('tasks:task_list')}?date={self.tomorrow.isoformat()}")
        self.assertFalse(Task.objects.exists())

    def test_delete_controls_ask_for_confirmation(self):
        task = self.make_task()
        self.make_note(task)
        response = self.client.get(task.get_absolute_url())
        self.assertContains(response, "return confirm(")
        self.assertContains(response, 'hx-confirm="Delete this note?"')

    def test_user_text_is_escaped(self):
        task = self.make_task("<script>alert(1)</script>")
        self.make_note(task, "<img src=x onerror=alert(1)>")
        response = self.client.get(task.get_absolute_url())
        self.assertNotContains(response, "<script>alert(1)")
        self.assertNotContains(response, "<img src=x")


class ToggleTests(TaskTestCase):
    def toggle_url(self, task):
        return reverse("tasks:task_toggle", args=[task.pk])

    def test_htmx_toggle_returns_board_and_flips_both_ways(self):
        task = self.make_task()
        for expected_state in [True, False]:
            response = self.client.post(self.toggle_url(task), headers=HTMX_HEADERS)
            self.assertTemplateUsed(response, "tasks/partials/task_board.html")
            self.assertNotContains(response, "<html")
            task.refresh_from_db()
            self.assertEqual(task.is_completed, expected_state)

    def test_toggle_keeps_the_selected_date(self):
        task = self.make_task(scheduled_date=self.tomorrow)
        response = self.client.post(f"{self.toggle_url(task)}?date={self.tomorrow.isoformat()}", headers=HTMX_HEADERS)
        self.assertEqual(response.context["selected_date"], self.tomorrow)

    def test_toggle_from_task_page(self):
        task = self.make_task()
        response = self.client.post(self.toggle_url(task) + "?source=detail", headers=HTMX_HEADERS)
        self.assertTemplateUsed(response, "tasks/partials/completion.html")
        self.assertTemplateNotUsed(response, "tasks/partials/task_board.html")

    def test_toggle_without_htmx_redirects(self):
        response = self.client.post(self.toggle_url(self.make_task()))
        self.assertRedirects(response, reverse("tasks:task_list"))


class NoteTests(TaskTestCase):
    def setUp(self):
        super().setUp()
        self.task = self.make_task()
        self.create_url = reverse("tasks:note_create", args=[self.task.pk])

    def test_add_edit_delete_with_htmx(self):
        response = self.client.post(self.create_url, {"body": "Draft"}, headers=HTMX_HEADERS)
        self.assertTemplateUsed(response, "tasks/partials/notes.html")
        self.assertContains(response, "Draft")
        note = Note.objects.get()
        response = self.client.post(reverse("tasks:note_update", args=[note.pk]), {"body": "Final"}, headers=HTMX_HEADERS)
        self.assertContains(response, "Final")
        self.client.post(reverse("tasks:note_delete", args=[note.pk]), headers=HTMX_HEADERS)
        self.assertFalse(Note.objects.exists())

    def test_blank_note_is_ignored(self):
        self.client.post(self.create_url, {"body": "  "}, headers=HTMX_HEADERS)
        self.assertFalse(Note.objects.exists())
        note = self.make_note(self.task)
        self.client.post(reverse("tasks:note_update", args=[note.pk]), {"body": ""}, headers=HTMX_HEADERS)
        note.refresh_from_db()
        self.assertEqual(note.body, "First note")

    def test_without_htmx_redirects_to_task(self):
        response = self.client.post(self.create_url, {"body": "Draft"})
        self.assertRedirects(response, self.task.get_absolute_url())


class SecurityTests(TaskTestCase):
    def setUp(self):
        super().setUp()
        self.task = self.make_task()
        self.note = self.make_note(self.task)
        self.post_urls = [
            reverse("tasks:task_toggle", args=[self.task.pk]),
            reverse("tasks:task_delete", args=[self.task.pk]),
            reverse("tasks:note_create", args=[self.task.pk]),
            reverse("tasks:note_update", args=[self.note.pk]),
            reverse("tasks:note_delete", args=[self.note.pk]),
        ]
        self.page_urls = [reverse("tasks:task_list"), reverse("tasks:task_create"), self.task.get_absolute_url()]

    def assert_data_unchanged(self):
        self.task.refresh_from_db()
        self.note.refresh_from_db()
        self.assertEqual((self.task.title, self.task.is_completed, self.note.body), ("Read", False, "First note"))
        self.assertEqual(Note.objects.count(), 1)

    def test_login_is_required_everywhere(self):
        self.client.logout()
        for url in self.page_urls + self.post_urls:
            with self.subTest(url=url):
                response = self.client.post(url, {"body": "x"})
                self.assertEqual(response.status_code, 302)
                self.assertIn("/auth/login/", response.url)
        self.assert_data_unchanged()

    def test_other_users_get_404(self):
        self.client.force_login(self.stranger)
        for url in [self.task.get_absolute_url()] + self.post_urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, {"body": "x", "title": "x"}).status_code, 404)
        self.assert_data_unchanged()

    def test_actions_reject_get(self):
        for url in self.post_urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.assert_data_unchanged()

    def test_posts_without_csrf_token_are_refused(self):
        strict_client = Client(enforce_csrf_checks=True)
        strict_client.force_login(self.owner)
        for url in self.post_urls:
            with self.subTest(url=url):
                self.assertEqual(strict_client.post(url).status_code, 403)
        self.assert_data_unchanged()
