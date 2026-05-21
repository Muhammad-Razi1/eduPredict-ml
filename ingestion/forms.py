from django import forms

_FIELD_CLASS = (
    "mt-1.5 block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 "
    "text-slate-900 placeholder:text-slate-400 shadow-sm transition sm:text-sm "
    "focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 "
    "file:mr-3 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-3 file:py-2 file:text-sm file:font-semibold "
    "file:text-indigo-700 hover:file:bg-indigo-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 "
    "dark:placeholder:text-slate-500 dark:focus:border-indigo-400 dark:focus:ring-indigo-400/25 "
    "dark:file:bg-indigo-950 dark:file:text-indigo-200 dark:hover:file:bg-indigo-900"
)


class DatasetUploadForm(forms.Form):
    attendance = "attendance"
    lms = "lms"
    enrollment = "enrollment"

    DATASET_CHOICES = [
        (attendance, "Attendance (one row per student × course × day)"),
        (lms, "LMS activity (minutes & clicks per day)"),
        (enrollment, "Enrollment (student × course × semester + optional grade)"),
    ]

    dataset_type = forms.ChoiceField(
        choices=DATASET_CHOICES,
        label="What kind of data is this?",
    )
    file = forms.FileField(
        label="CSV file",
        help_text="Max 5 MB. Must include the columns described on this page.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", _FIELD_CLASS)
        self.fields["file"].widget.attrs.setdefault("accept", ".csv")

    def clean_file(self):
        upload = self.cleaned_data["file"]
        name = upload.name.lower()
        if not name.endswith(".csv"):
            raise forms.ValidationError("Please upload a .csv file.")
        if upload.size > 5 * 1024 * 1024:
            raise forms.ValidationError("File is too large (max 5 MB).")
        return upload
