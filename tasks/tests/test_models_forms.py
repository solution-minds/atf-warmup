from datetime import time

from tasks.forms import NoteForm, TaskForm
from tasks.models import Note, Task

from .base import TaskTestCase


class ModelTests(TaskTestCase):
    def test_defaults(self):
        task = Task.objects.create(owner=self.owner, title="Read")
        self.assertEqual(task.scheduled_date, self.today)
        self.assertEqual(task.day_part, "anytime")
        self.assertIsNone(task.start_time)
        self.assertFalse(task.is_completed)
        self.assertEqual(str(task), "Read")

    def test_overdue_only_when_past_and_unfinished(self):
        self.assertTrue(self.make_task(scheduled_date=self.yesterday).is_overdue)
        self.assertFalse(self.make_task(scheduled_date=self.yesterday, is_completed=True).is_overdue)
        self.assertFalse(self.make_task().is_overdue)
        self.assertFalse(self.make_task(scheduled_date=self.tomorrow).is_overdue)

    def test_tasks_without_a_time_come_last(self):
        untimed_task = self.make_task("Untimed")
        late_task = self.make_task("Late", start_time=time(15, 0))
        early_task = self.make_task("Early", start_time=time(7, 0))
        self.assertEqual(list(Task.objects.all()), [early_task, late_task, untimed_task])

    def test_deleting_a_task_deletes_its_notes(self):
        task = self.make_task()
        self.make_note(task)
        task.delete()
        self.assertEqual(Note.objects.count(), 0)


class FormTests(TaskTestCase):
    valid_data = {"title": "Read", "scheduled_date": "2026-12-25", "duration_minutes": "30", "start_time": ""}

    def test_start_time_is_optional(self):
        self.assertTrue(TaskForm(self.valid_data, user=self.owner).is_valid())

    def test_invalid_values_are_rejected(self):
        invalid_values = {"title": "   ", "scheduled_date": "2026-02-31", "duration_minutes": "7", "start_time": "25:00"}
        for field_name, value in invalid_values.items():
            with self.subTest(field=field_name):
                task_form = TaskForm({**self.valid_data, field_name: value}, user=self.owner)
                self.assertFalse(task_form.is_valid())
                self.assertIn(field_name, task_form.errors)

    def test_length_limits(self):
        self.assertFalse(TaskForm({**self.valid_data, "title": "a" * 201}, user=self.owner).is_valid())
        self.assertFalse(NoteForm({"body": "a" * 5001}).is_valid())
        self.assertFalse(NoteForm({"body": "  "}).is_valid())
