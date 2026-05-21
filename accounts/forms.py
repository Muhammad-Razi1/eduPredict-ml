from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User

_TAILWIND_INPUT = (
    "mt-1.5 block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 "
    "text-slate-900 placeholder:text-slate-400 shadow-sm transition sm:text-sm "
    "focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 "
    "dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500 "
    "dark:focus:border-indigo-400 dark:focus:ring-indigo-400/25"
)


class TailwindAuthenticationForm(AuthenticationForm):
    """Same as Django's login form, with Tailwind classes on inputs."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", _TAILWIND_INPUT)


class UserRegisterForm(UserCreationForm):
    """Registration form for admins to create new users.

    Inherits from Django's UserCreationForm, which already provides
    `password1` / `password2` fields and validates that they match.
    We just extend `Meta.fields` to include our custom User fields.
    """

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "institution",
            "phone",
        )
        widgets = {
            "username": forms.TextInput(attrs={"class": _TAILWIND_INPUT, "autocomplete": "username"}),
            "email": forms.EmailInput(attrs={"class": _TAILWIND_INPUT, "autocomplete": "email"}),
            "first_name": forms.TextInput(attrs={"class": _TAILWIND_INPUT}),
            "last_name": forms.TextInput(attrs={"class": _TAILWIND_INPUT}),
            "role": forms.Select(attrs={"class": _TAILWIND_INPUT}),
            "institution": forms.TextInput(attrs={"class": _TAILWIND_INPUT}),
            "phone": forms.TextInput(attrs={"class": _TAILWIND_INPUT, "autocomplete": "tel"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("password1", "password2"):
            self.fields[name].widget.attrs.update(
                {"class": _TAILWIND_INPUT, "autocomplete": "new-password"}
            )
