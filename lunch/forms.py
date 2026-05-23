from django import forms
from .models import LunchOrder
from .models import Employee
from .models import WeeklyMenu


class LunchOrderForm(forms.ModelForm):
    class Meta:
        model = LunchOrder
        fields = [
            "order_date",
            "schedule",
            "protein",
            "soup",
            "rice",
            "drink",
            "observations",
        ]

        widgets = {
            "order_date": forms.DateInput(attrs={"type": "date"}),
            "observations": forms.Textarea(attrs={"rows": 3}),
        }


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            "document_id",
            "full_name",
            "email",
            "role",
            "active",
        ]


class EmployeeCSVUploadForm(forms.Form):
    csv_file = forms.FileField(label="Archivo CSV")


class WeeklyMenuForm(forms.ModelForm):
    class Meta:
        model = WeeklyMenu
        fields = [
            "week_name",
            "image",
            "active",
        ]
