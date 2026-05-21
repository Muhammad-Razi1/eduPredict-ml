from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import SupportTicketForm
from .models import SupportTicket


@login_required
def ticket_list(request):
    tickets = SupportTicket.objects.filter(user=request.user)[:50]
    return render(request, "support/ticket_list.html", {"tickets": tickets})


@login_required
def ticket_create(request):
    form = SupportTicketForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ticket = form.save(commit=False)
        ticket.user = request.user
        ticket.save()
        messages.success(request, "Ticket submitted. Staff can update status in Admin.")
        return redirect("support_ticket_list")
    return render(request, "support/ticket_form.html", {"form": form})
