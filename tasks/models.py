from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class TaskList(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="task_lists")
    name = models.CharField(max_length=60)
    is_inbox = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_inbox", "name", "pk"]
        constraints = [models.UniqueConstraint(fields=["owner"], condition=models.Q(is_inbox=True), name="one_inbox_per_user")]

    def __str__(self):
        return self.name

    @classmethod
    def inbox_for(cls, user):
        return cls.objects.get_or_create(owner=user, is_inbox=True, defaults={"name": "Inbox"})[0]


class Task(models.Model):
    DURATIONS = [(15, "15 min"), (30, "30 min"), (45, "45 min"), (60, "1 hr"), (90, "1 hr 30 min"), (120, "2 hr"), (180, "3 hr"), (240, "4 hr")]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    task_list = models.ForeignKey(TaskList, on_delete=models.CASCADE, related_name="tasks", blank=True)
    scheduled_date = models.DateField(default=timezone.localdate, null=True, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(choices=DURATIONS, null=True, blank=True)
    position = models.PositiveIntegerField(default=0)
    start_time = models.TimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_date", models.F("start_time").asc(nulls_last=True), "created_at"]
        indexes = [models.Index(fields=["owner", "scheduled_date"])]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.task_list_id is None:
            self.task_list = TaskList.inbox_for(self.owner)
        if self._state.adding and not self.position:
            highest = self.task_list.tasks.aggregate(models.Max("position"))["position__max"]
            self.position = (highest or 0) + 1
        super().save(*args, **kwargs)

    @property
    def day_part(self):
        if self.start_time is None:
            return "anytime"
        if self.start_time.hour < 12:
            return "morning"
        return "afternoon" if self.start_time.hour < 17 else "evening"

    def get_absolute_url(self):
        return reverse("tasks:task_detail", args=[self.pk])

    @property
    def is_overdue(self):
        return not self.is_completed and self.scheduled_date is not None and self.scheduled_date < timezone.localdate()


class Note(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="notes")
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
