from django import forms

from .models import Note, Task, TaskList
from datetime import time

INPUT_CLASSES = "w-full min-h-12 rounded-xl border border-line bg-white px-3.5 py-2.5 text-base"

def time_label(value):
    hour, minute = value.hour, value.minute
    return f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"


TIME_CHOICES = [("", "No start time")] + [
    (f"{t:%H:%M:%S}", time_label(t)) for t in (time(h, m) for h in range(24) for m in (0, 15, 30, 45))
]

class TaskListForm(forms.ModelForm):
    class Meta:
        model = TaskList
        fields = ["name"]


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "task_list", "scheduled_date", "start_time", "duration_minutes"]
        labels = {"title": "Task", "task_list": "List", "scheduled_date": "Due date (optional)", "start_time": "Start time (optional)", "duration_minutes": "Duration (optional)"}
        widgets = {
            "title": forms.TextInput(attrs={"class": INPUT_CLASSES}),
            "scheduled_date": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}, format="%Y-%m-%d"),
            "task_list": forms.Select(attrs={"class": INPUT_CLASSES}),
            "duration_minutes": forms.Select(attrs={"class": INPUT_CLASSES}),
            "start_time": forms.Select(attrs={"class": INPUT_CLASSES}, choices=TIME_CHOICES),
        }


    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        TaskList.inbox_for(user)
        self.fields["task_list"].queryset = user.task_lists.all()
        self.fields["task_list"].required = False
        self.fields["task_list"].empty_label = None

        saved = self.instance.start_time
        if saved and f"{saved:%H:%M:%S}" not in dict(TIME_CHOICES):
            self.fields["start_time"].widget.choices = sorted(TIME_CHOICES + [(f"{saved:%H:%M:%S}", time_label(saved))])


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["body"]
