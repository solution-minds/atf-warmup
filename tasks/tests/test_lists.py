from django.urls import reverse

from tasks.models import Task, TaskList

from .base import TaskTestCase


class ListTests(TaskTestCase):
    def test_other_users_list_is_hidden(self):
        theirs = TaskList.objects.create(owner=self.stranger, name="Private")
        for name in ["list_rename", "list_delete", "item_add", "clear_completed", "list_reorder"]:
            response = self.client.post(reverse(f"tasks:{name}", args=[theirs.pk]), {"name": "x", "title": "x"})
            self.assertEqual(response.status_code, 404, name)
        self.assertEqual(self.client.get(reverse("tasks:list_detail", args=[theirs.pk])).status_code, 404)

    def test_inbox_cannot_be_deleted(self):
        inbox = TaskList.inbox_for(self.owner)
        self.assertEqual(self.client.post(reverse("tasks:list_delete", args=[inbox.pk])).status_code, 404)

    def test_add_reorder_and_clear(self):
        work = TaskList.objects.create(owner=self.owner, name="Work")
        for title in ["One", "Two"]:
            self.client.post(reverse("tasks:item_add", args=[work.pk]), {"title": title})
        one, two = work.tasks.order_by("position")
        self.assertIsNone(one.scheduled_date)
        self.client.post(reverse("tasks:list_reorder", args=[work.pk]), {"task": [two.pk, one.pk]})
        self.assertEqual(list(work.tasks.order_by("position")), [two, one])
        Task.objects.filter(pk=one.pk).update(is_completed=True)
        response = self.client.get(reverse("tasks:list_detail", args=[work.pk]) + "?show=open")
        self.assertEqual(list(response.context["tasks"]), [two])
        self.client.post(reverse("tasks:clear_completed", args=[work.pk]))
        self.assertEqual(list(work.tasks.all()), [two])
