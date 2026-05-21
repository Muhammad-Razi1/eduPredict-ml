from django import forms

from .models import SupportTicket

_FIELD = (
    "mt-1.5 block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 "
    "text-slate-900 placeholder:text-slate-400 shadow-sm transition sm:text-sm "
    "focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 "
    "dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500 "
    "dark:focus:border-indigo-400 dark:focus:ring-indigo-400/25"
)


class SupportTicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ("subject", "body")
        widgets = {
            "subject": forms.TextInput(attrs={"class": _FIELD}),
            "body": forms.Textarea(attrs={"class": _FIELD, "rows": 6}),
        }
