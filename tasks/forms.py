from django import forms

from .models import Note, Task

INPUT_CLASSES = "w-full min-h-12 rounded-xl border border-line bg-white px-3.5 py-2.5 text-base"


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "scheduled_date", "day_part", "start_time"]
        labels = {"title": "Task", "scheduled_date": "Date", "day_part": "Part of day", "start_time": "Start time (optional)"}
        widgets = {
            "title": forms.TextInput(attrs={"class": INPUT_CLASSES}),
            "scheduled_date": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}, format="%Y-%m-%d"),
            "day_part": forms.Select(attrs={"class": INPUT_CLASSES}),
            "start_time": forms.TimeInput(attrs={"class": INPUT_CLASSES, "type": "time"}, format="%H:%M"),
        }


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["body"]
