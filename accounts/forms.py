from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.utils import timezone

from .models import Profile

User = get_user_model()


class SignupForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, label="Full name", widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    accept_privacy_policy = forms.BooleanField(
        error_messages={"required": "Tick the box to accept the privacy policy."}
    )

    field_order = ["full_name", "username", "email", "password1", "password2", "accept_privacy_policy"]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email_address = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email_address).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email_address

    @transaction.atomic
    def save(self):
        new_user = super().save()
        Profile.objects.create(
            user=new_user,
            full_name=self.cleaned_data["full_name"],
            privacy_policy_accepted_at=timezone.now(),
        )
        return new_user
