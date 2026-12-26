from django.urls import path

from . import views

app_name = "tasks"

urlpatterns = [
    path("today/", views.task_list, name="task_list"),
    path("lists/new/", views.list_create, name="list_create"),
    path("lists/<int:list_id>/", views.list_detail, name="list_detail"),
    path("lists/<int:list_id>/rename/", views.list_rename, name="list_rename"),
    path("lists/<int:list_id>/delete/", views.list_delete, name="list_delete"),
    path("lists/<int:list_id>/add/", views.item_add, name="item_add"),
    path("lists/<int:list_id>/clear/", views.clear_completed, name="clear_completed"),
    path("lists/<int:list_id>/reorder/", views.list_reorder, name="list_reorder"),
    path("tasks/new/", views.task_create, name="task_create"),
    path("tasks/<int:task_id>/", views.task_detail, name="task_detail"),
    path("tasks/<int:task_id>/toggle/", views.task_toggle, name="task_toggle"),
    path("tasks/<int:task_id>/delete/", views.task_delete, name="task_delete"),
    path("tasks/<int:task_id>/notes/", views.note_create, name="note_create"),
    path("notes/<int:note_id>/edit/", views.note_update, name="note_update"),
    path("notes/<int:note_id>/delete/", views.note_delete, name="note_delete"),
]
