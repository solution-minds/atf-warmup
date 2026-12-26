from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import NoteForm, TaskForm
from .models import Note, Task


def get_selected_date(request):
    try:
        return parse_date(request.GET.get("date", "")) or timezone.localdate()
    except ValueError:
        return timezone.localdate()


def get_user_task(request, task_id):
    return get_object_or_404(Task, pk=task_id, owner=request.user)


def build_board_context(request):
    selected_date = get_selected_date(request)
    is_today = selected_date == timezone.localdate()
    tasks_for_date = list(request.user.tasks.filter(scheduled_date=selected_date))
    completed_count = sum(task.is_completed for task in tasks_for_date)
    total_count = len(tasks_for_date)
    day_part_tints = {"morning": "bg-morning", "afternoon": "bg-afternoon", "evening": "bg-evening"}
    day_part_groups = [
        {
            "name": label,
            "tint_class": day_part_tints[value],
            "tasks": [task for task in tasks_for_date if task.day_part == value],
        }
        for value, label in Task.DayPart.choices
    ]
    overdue_tasks = (
        request.user.tasks.filter(is_completed=False, scheduled_date__lt=selected_date) if is_today else []
    )
    return {
        "selected_date": selected_date,
        "is_today": is_today,
        "day_part_groups": day_part_groups,
        "overdue_tasks": overdue_tasks,
        "completed_count": completed_count,
        "total_count": total_count,
        "progress_percent": round(completed_count * 100 / total_count) if total_count else 0,
    }


@login_required
def task_list(request):
    return render(request, "tasks/task_list.html", build_board_context(request))


@login_required
@require_POST
def task_toggle(request, task_id):
    task = get_user_task(request, task_id)
    task.is_completed = not task.is_completed
    task.save(update_fields=["is_completed"])
    if not request.headers.get("HX-Request"):
        return redirect("tasks:task_list")
    if request.GET.get("source") == "detail":
        return render(request, "tasks/partials/completion.html", {"task": task})
    return render(request, "tasks/partials/task_board.html", build_board_context(request))


@login_required
def task_create(request):
    task_form = TaskForm(request.POST or None, initial={"scheduled_date": get_selected_date(request)})
    if request.method == "POST" and task_form.is_valid():
        task_form.instance.owner = request.user
        return redirect(task_form.save())
    return render(request, "tasks/task_detail.html", {"task_form": task_form, "is_editing": True})


@login_required
def task_detail(request, task_id):
    task = get_user_task(request, task_id)
    is_editing = request.method == "POST" or "edit" in request.GET
    task_form = TaskForm(request.POST or None, instance=task)
    if request.method == "POST" and task_form.is_valid():
        return redirect(task_form.save())
    if request.method == "POST":
        task.refresh_from_db()
    return render(request, "tasks/task_detail.html", {"task": task, "task_form": task_form, "is_editing": is_editing})


@login_required
@require_POST
def task_delete(request, task_id):
    task = get_user_task(request, task_id)
    list_url = f"{reverse('tasks:task_list')}?date={task.scheduled_date.isoformat()}"
    task.delete()
    return redirect(list_url)


def render_notes(request, task):
    if not request.headers.get("HX-Request"):
        return redirect(task)
    return render(request, "tasks/partials/notes.html", {"task": task})


@login_required
@require_POST
def note_create(request, task_id):
    task = get_user_task(request, task_id)
    note_form = NoteForm(request.POST)
    if note_form.is_valid():
        note_form.instance.task = task
        note_form.save()
    return render_notes(request, task)


@login_required
@require_POST
def note_update(request, note_id):
    note = get_object_or_404(Note, pk=note_id, task__owner=request.user)
    task = note.task
    note_form = NoteForm(request.POST, instance=note)
    if note_form.is_valid():
        note_form.save()
    return render_notes(request, task)


@login_required
@require_POST
def note_delete(request, note_id):
    note = get_object_or_404(Note, pk=note_id, task__owner=request.user)
    task = note.task
    note.delete()
    return render_notes(request, task)
