from django.contrib import admin
from .models import Employee, WeeklyMenu, LunchOrder


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "role", "active")
    search_fields = ("full_name", "email")
    list_filter = ("role", "active")


@admin.register(WeeklyMenu)
class WeeklyMenuAdmin(admin.ModelAdmin):
    list_display = ("week_name", "active")
    list_filter = ("active",)


@admin.register(LunchOrder)
class LunchOrderAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "order_date",
        "schedule",
        "protein",
        "soup",
        "rice",
        "drink",
        "delivered",
    )
    list_filter = ("order_date", "delivered", "protein", "schedule")
    search_fields = ("employee__full_name", "employee__email")
