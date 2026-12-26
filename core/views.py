from django.shortcuts import render, redirect


def landing(request):
    if request.user.is_authenticated:
        return redirect("tasks:task_list")
    return render(request, "core/landing.html")


def privacy_policy(request):
    return render(request, "core/privacy_policy.html")
