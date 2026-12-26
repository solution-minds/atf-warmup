from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.debug import sensitive_post_parameters

from .forms import SignupForm


@sensitive_post_parameters("password1", "password2")
def signup(request):
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)

    signup_form = SignupForm(request.POST or None)
    if request.method == "POST" and signup_form.is_valid():
        new_user = signup_form.save()
        login(request, new_user)
        return redirect(settings.LOGIN_REDIRECT_URL)

    return render(request, "accounts/signup.html", {"form": signup_form})


class UserLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    def get_success_url(self):
        return reverse("accounts:login") + "?logged_out=1"
