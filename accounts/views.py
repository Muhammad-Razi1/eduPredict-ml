from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .decorators import role_required
from .forms import UserRegisterForm


def home(request):
    """Landing page: send logged-in users onward; others need to sign in."""
    if request.user.is_authenticated:
        return redirect("analytics_dashboard")
    return redirect("login")


@role_required("admin")
def register(request):
    """Admin-only page for creating new accounts (teachers, students, analysts)."""
    form = UserRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        new_user = form.save()
        messages.success(request, f"Account for {new_user.username} created.")
        return redirect("register")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    """Any logged-in user can view their own profile."""
    return render(request, "accounts/profile.html")
