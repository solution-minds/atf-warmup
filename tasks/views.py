from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import NoteForm, TaskForm, TaskListForm
from .models import Note, Task, TaskList


def get_selected_date(request):
    try:
        return parse_date(request.GET.get("date", "")) or timezone.localdate()
    except ValueError:
        return timezone.localdate()


def get_user_task(request, task_id):
    return get_object_or_404(Task, pk=task_id, owner=request.user)


def get_user_list(request, list_id):
    return get_object_or_404(TaskList, pk=list_id, owner=request.user)


def build_sidebar_context(request):
    TaskList.inbox_for(request.user)
    today = timezone.localdate()
    return {
        "task_lists": request.user.task_lists.annotate(open_count=Count("tasks", filter=Q(tasks__is_completed=False))).order_by("-is_inbox", "name", "pk"),
        "today_count": request.user.tasks.filter(is_completed=False, scheduled_date__lte=today).count(),
    }


def build_week_days(request, selected_date):
    today = timezone.localdate()
    planned = request.user.tasks.values_list("scheduled_date", flat=True).distinct()
    past = planned.filter(scheduled_date__lt=today).order_by("-scheduled_date")[:2]
    future = planned.filter(scheduled_date__gt=today).order_by("scheduled_date")[:2]
    return sorted({*past, today, selected_date, *future})


def build_board_context(request):
    selected_date = get_selected_date(request)
    is_today = selected_date == timezone.localdate()
    tasks_for_date = list(request.user.tasks.filter(scheduled_date=selected_date).select_related("task_list"))
    completed_count = sum(task.is_completed for task in tasks_for_date)
    total_count = len(tasks_for_date)
    day_parts = [("morning", "Morning", "bg-morning"), ("afternoon", "Afternoon", "bg-afternoon"),
                 ("evening", "Evening", "bg-evening"), ("anytime", "Anytime", "bg-mint")]
    day_part_groups = [
        {"name": name, "tint_class": tint, "tasks": [task for task in tasks_for_date if task.day_part == part]}
        for part, name, tint in day_parts
    ]
    overdue_tasks = (
        request.user.tasks.filter(is_completed=False, scheduled_date__lt=selected_date).select_related("task_list")
        if is_today else []
    )
    return {
        **build_sidebar_context(request),
        "selected_date": selected_date,
        "today": timezone.localdate(),
        "week_days": build_week_days(request, selected_date),
        "is_today": is_today,
        "day_part_groups": day_part_groups,
        "overdue_tasks": overdue_tasks,
        "completed_count": completed_count,
        "total_count": total_count,
        "progress_percent": round(completed_count * 100 / total_count) if total_count else 0,
    }


def build_list_context(request, task_list):
    show = request.GET.get("show")
    show = show if show in ("open", "done") else "all"
    tasks = task_list.tasks.order_by("is_completed", "position", "pk")
    if show != "all":
        tasks = tasks.filter(is_completed=show == "done")
    return {
        **build_sidebar_context(request),
        "current_list": task_list,
        "show": show,
        "tasks": tasks,
        "open_count": task_list.tasks.filter(is_completed=False).count(),
        "has_completed": task_list.tasks.filter(is_completed=True).exists(),
    }


@login_required
def task_list(request):
    return render(request, "tasks/task_list.html", build_board_context(request))


@login_required
def list_detail(request, list_id):
    return render(request, "tasks/list_detail.html", build_list_context(request, get_user_list(request, list_id)))


@login_required
@require_POST
def list_create(request):
    list_form = TaskListForm(request.POST)
    if not list_form.is_valid():
        return redirect("tasks:task_list")
    list_form.instance.owner = request.user
    return redirect("tasks:list_detail", list_form.save().pk)


@login_required
@require_POST
def list_rename(request, list_id):
    task_list = get_user_list(request, list_id)
    list_form = TaskListForm(request.POST, instance=task_list)
    if list_form.is_valid():
        list_form.save()
    return redirect("tasks:list_detail", task_list.pk)


@login_required
@require_POST
def list_delete(request, list_id):
    get_object_or_404(TaskList, pk=list_id, owner=request.user, is_inbox=False).delete()
    return redirect("tasks:task_list")


@login_required
@require_POST
def item_add(request, list_id):
    task_list = get_user_list(request, list_id)
    title = request.POST.get("title", "").strip()[:200]
    if title:
        Task.objects.create(owner=request.user, task_list=task_list, title=title, scheduled_date=None)
    return redirect("tasks:list_detail", task_list.pk)


@login_required
@require_POST
def clear_completed(request, list_id):
    task_list = get_user_list(request, list_id)
    task_list.tasks.filter(is_completed=True).delete()
    return redirect("tasks:list_detail", task_list.pk)


@login_required
@require_POST
def list_reorder(request, list_id):
    task_list = get_user_list(request, list_id)
    tasks_by_id = {str(task.pk): task for task in task_list.tasks.all()}
    moved = [tasks_by_id[task_id] for task_id in dict.fromkeys(request.POST.getlist("task")) if task_id in tasks_by_id]
    for position, task in enumerate(moved, start=1):
        task.position = position
    Task.objects.bulk_update(moved, ["position"])
    return HttpResponse(status=204)


@login_required
@require_POST
def task_toggle(request, task_id):
    task = get_user_task(request, task_id)
    task.is_completed = not task.is_completed
    task.save(update_fields=["is_completed"])
    source = request.GET.get("source")
    if not request.headers.get("HX-Request"):
        return redirect("tasks:task_list")
    if source == "detail":
        return render(request, "tasks/partials/completion.html", {"task": task})
    if source == "list":
        return render(request, "tasks/partials/list_board.html", build_list_context(request, task.task_list))
    return render(request, "tasks/partials/task_board.html", build_board_context(request))


@login_required
def task_create(request):
    initial = {"scheduled_date": get_selected_date(request)}
    list_id = request.GET.get("list", "")
    if list_id.isdigit():
        initial["task_list"] = get_user_list(request, list_id)
    task_form = TaskForm(request.POST or None, initial=initial, user=request.user)
    task_form.instance.owner = request.user
    if request.method == "POST" and task_form.is_valid():
        return redirect(task_form.save())
    return render(request, "tasks/task_detail.html", {"task_form": task_form, "is_editing": True})


@login_required
def task_detail(request, task_id):
    task = get_user_task(request, task_id)
    is_editing = request.method == "POST" or "edit" in request.GET
    task_form = TaskForm(request.POST or None, instance=task, user=request.user)
    if request.method == "POST" and task_form.is_valid():
        return redirect(task_form.save())
    if request.method == "POST":
        task.refresh_from_db()
    return render(request, "tasks/task_detail.html", {"task": task, "task_form": task_form, "is_editing": is_editing})


@login_required
@require_POST
def task_delete(request, task_id):
    task = get_user_task(request, task_id)
    if task.scheduled_date:
        list_url = f"{reverse('tasks:task_list')}?date={task.scheduled_date.isoformat()}"
    else:
        list_url = reverse("tasks:list_detail", args=[task.task_list_id])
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
