import django.db.models.deletion
from django.db import migrations, models


def move_tasks_into_inbox(apps, schema_editor):
    Task = apps.get_model("tasks", "Task")
    TaskList = apps.get_model("tasks", "TaskList")
    for owner_id in Task.objects.values_list("owner_id", flat=True).distinct():
        inbox, _ = TaskList.objects.get_or_create(owner_id=owner_id, is_inbox=True, defaults={"name": "Inbox"})
        owned = Task.objects.filter(owner_id=owner_id)
        owned.filter(task_list=None).update(task_list=inbox)
        for position, task in enumerate(owned.order_by("scheduled_date", "start_time", "created_at"), start=1):
            Task.objects.filter(pk=task.pk).update(position=position)


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("tasks", "0002_lists")]
    operations = [
        migrations.RunPython(move_tasks_into_inbox, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="task",
            name="task_list",
            field=models.ForeignKey(blank=True, on_delete=django.db.models.deletion.CASCADE, related_name="tasks", to="tasks.tasklist"),
        ),
    ]
