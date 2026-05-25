import csv
import io
from datetime import time, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from .forms import LunchOrderForm, EmployeeCSVUploadForm, EmployeeForm, WeeklyMenuForm
from .models import Employee, LunchOrder, WeeklyMenu
from django.contrib.auth.models import User


def get_current_employee(user):
    return Employee.objects.filter(document_id=user.username, active=True).first()


def is_admin(employee):
    return employee and employee.role == "admin"


def is_restaurant(employee):
    return employee and employee.role == "restaurant"


def is_employee(employee):
    return employee and employee.role == "employee"


def order_is_allowed_for_date(order_date):
    """
    Allows:
    - Monday to Friday
    - Future weekdays
    - Today's order only until 8:35 a.m.
    """
    now = timezone.localtime()
    today = now.date()

    # Monday = 0, Sunday = 6
    if order_date.weekday() > 4:
        return False, "Solo puedes ordenar los almuerzos de lunes a viernes."

    if order_date < today:
        return False, "No puedes ordenar almuerzos para fechas pasadas."

    if order_date == today and now.time() > time(8, 35):
        return False, "Solo puedes hacer el pedido hasta las 8:30 a. m."

    return True, ""


def get_next_business_day(current_date):
    next_date = current_date + timedelta(days=1)

    # weekday(): lunes=0, martes=1, ..., sábado=5, domingo=6
    while next_date.weekday() >= 5:
        next_date += timedelta(days=1)

    return next_date


@login_required
def home(request):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    if employee.role == "restaurant":
        return redirect("restaurant_orders_today")

    if employee.role == "admin":
        return redirect("admin_orders")

    return redirect("place_order")


@login_required
def admin_orders(request):
    employee = get_current_employee(request.user)

    if not employee or employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    orders = LunchOrder.objects.select_related("employee").all()

    employee_id = request.GET.get("employee")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    # order_date = request.GET.get("date")
    delivered = request.GET.get("delivered")

    if employee_id:
        orders = orders.filter(employee_id=employee_id)

    if date_from:
        orders = orders.filter(order_date__gte=date_from)

    if date_to:
        orders = orders.filter(order_date__lte=date_to)

    if delivered == "yes":
        orders = orders.filter(delivered=True)
    elif delivered == "no":
        orders = orders.filter(delivered=False)

    orders = orders.order_by("-order_date", "schedule", "employee__full_name")

    employees = Employee.objects.filter(active=True).order_by("full_name")

    return render(
        request,
        "lunch/admin_orders.html",
        {
            "employee": employee,
            "orders": orders,
            "employees": employees,
            "selected_employee": employee_id,
            "selected_date_from": date_from,
            "selected_date_to": date_to,
            "selected_delivered": delivered,
        },
    )


@login_required
def weekly_menu(request):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    menu = WeeklyMenu.objects.filter(active=True).order_by("-id").first()

    return render(
        request,
        "lunch/weekly_menu.html",
        {
            "employee": employee,
            "menu": menu,
        },
    )


@login_required
def admin_weekly_menu_upload(request):
    employee = get_current_employee(request.user)

    if not employee or employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    if request.method == "POST":
        form = WeeklyMenuForm(request.POST, request.FILES)

        if form.is_valid():
            menu = form.save(commit=False)

            if menu.active:
                WeeklyMenu.objects.exclude(id=menu.id).update(active=False)

            menu.save()

            messages.success(request, "Menú semanal cargado correctamente.")
            return redirect("weekly_menu")
    else:
        form = WeeklyMenuForm()

    return render(
        request,
        "lunch/admin_weekly_menu_upload.html",
        {
            "employee": employee,
            "form": form,
        },
    )


@login_required
def place_order(request):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    if employee.role not in ["employee", "admin"]:
        return HttpResponseForbidden("No tienes permisos para hacer pedidos.")

    if request.method == "POST":
        form = LunchOrderForm(request.POST)

        if form.is_valid():
            order = form.save(commit=False)
            order.employee = employee

            allowed, error_message = order_is_allowed_for_date(order.order_date)

            if not allowed:
                messages.error(request, error_message)
                return render(
                    request,
                    "lunch/place_order.html",
                    {
                        "form": form,
                        "employee": employee,
                    },
                )

            already_exists = LunchOrder.objects.filter(
                employee=employee, order_date=order.order_date
            ).exists()

            if already_exists:
                messages.error(
                    request, "Ya tienes un almuerzo registrado para esta fecha."
                )
                return render(
                    request,
                    "lunch/place_order.html",
                    {
                        "form": form,
                        "employee": employee,
                    },
                )

            try:
                order.save()
                next_date = get_next_business_day(order.order_date)
                request.session["next_order_date"] = next_date.isoformat()
                messages.success(request, "Pedido guardado correctamente.")
                return redirect("place_order")
            except IntegrityError:
                messages.error(
                    request, "Ya tienes un almuerzo registrado para esta fecha."
                )

    else:
        next_order_date = request.session.pop("next_order_date", None)
        if next_order_date:
            form = LunchOrderForm(initial={"order_date": next_order_date})
        else:
            form = LunchOrderForm()

    menu = WeeklyMenu.objects.filter(active=True).order_by("-id").first()

    return render(
        request,
        "lunch/place_order.html",
        {
            "form": form,
            "employee": employee,
            "menu": menu,
        },
    )


@login_required
def my_orders(request):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    if employee.role not in ["employee", "admin"]:
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    orders = LunchOrder.objects.filter(employee=employee).order_by(
        "-order_date", "schedule"
    )

    for order in orders:
        order.can_delete = can_delete_order(order)

    return render(
        request,
        "lunch/my_orders.html",
        {
            "employee": employee,
            "orders": orders,
            "today": orders,
        },
    )


@login_required
def my_order_detail(request, order_id):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    order = get_object_or_404(LunchOrder, id=order_id, employee=employee)

    order.can_delete = can_delete_order(order)

    return render(
        request,
        "lunch/my_order_detail.html",
        {
            "employee": employee,
            "order": order,
        },
    )


@login_required
def restaurant_orders_today(request):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    if employee.role not in ["restaurant", "admin"]:
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    now = timezone.localtime()

    if now.time() < time(8, 35):
        return render(
            request,
            "lunch/restaurant_not_available.html",
            {
                "employee": employee,
            },
        )

    orders = (
        LunchOrder.objects.filter(order_date=now.date())
        .select_related("employee")
        .order_by("schedule", "employee__full_name")
    )

    return render(
        request,
        "lunch/restaurant_orders_today.html",
        {
            "employee": employee,
            "orders": orders,
        },
    )


@login_required
def mark_delivered(request, order_id):
    employee = get_current_employee(request.user)

    if not employee or employee.role not in ["restaurant", "admin"]:
        return HttpResponseForbidden("No tienes permisos para realizar esta acción.")

    order = get_object_or_404(LunchOrder, id=order_id, order_date=timezone.localdate())

    if request.method == "POST":
        order.delivered = True
        order.save(update_fields=["delivered"])
        messages.success(request, "Pedido marcado como entregado.")

    return redirect("restaurant_orders_today")


@login_required
def admin_orders_export_csv(request):
    employee = get_current_employee(request.user)

    if not employee or employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para descargar este archivo.")

    orders = LunchOrder.objects.select_related("employee").all()

    employee_id = request.GET.get("employee")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    delivered = request.GET.get("delivered")

    if employee_id:
        orders = orders.filter(employee_id=employee_id)

    if date_from:
        orders = orders.filter(order_date__gte=date_from)

    if date_to:
        orders = orders.filter(order_date__lte=date_to)

    if delivered == "yes":
        orders = orders.filter(delivered=True)
    elif delivered == "no":
        orders = orders.filter(delivered=False)

    orders = orders.order_by("-order_date", "schedule", "employee__full_name")

    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")

    filename_from = date_from or "inicio"
    filename_to = date_to or "fin"
    response["Content-Disposition"] = (
        f'attachment; filename="pedidos_{filename_from}_a_{filename_to}.csv"'
    )

    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        [
            "Fecha",
            "Nombre",
            "Email",
            "Horario",
            "Proteína",
            "Sopa",
            "Arroz",
            "Bebida",
            "Observaciones",
            "Entregado",
        ]
    )

    for order in orders:
        writer.writerow(
            [
                order.order_date.strftime("%d/%m/%Y"),
                order.employee.full_name,
                order.employee.email,
                order.get_schedule_display(),
                order.get_protein_display(),
                order.get_soup_display(),
                order.get_rice_display(),
                order.get_drink_display(),
                order.observations,
                "Sí" if order.delivered else "No",
            ]
        )

    return response


@login_required
def export_today_orders_csv(request):
    employee = get_current_employee(request.user)

    if not employee or employee.role not in ["restaurant", "admin"]:
        return HttpResponseForbidden("No tienes permisos para descargar este archivo.")

    now = timezone.localtime()

    if now.time() < time(8, 35):
        return HttpResponseForbidden(
            "Los pedidos estarán disponibles después de las 8:35 a. m."
        )

    orders = (
        LunchOrder.objects.filter(order_date=now.date())
        .select_related("employee")
        .order_by("schedule", "employee__full_name")
    )

    response = HttpResponse(content_type="text/csv: charset=utf-8-sig")
    today_str = timezone.localdate().strftime("%y-%m-%d")
    response["Content-Disposition"] = (
        f'attachment; filename="pedidos_hoy_HBPO_{today_str}.csv"'
    )

    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        [
            "Fecha",
            "Nombre",
            "Horario",
            "Proteína",
            "Sopa",
            "Arroz",
            "Bebida",
            "Observaciones",
            "Entregado",
        ]
    )

    for order in orders:
        writer.writerow(
            [
                order.order_date,
                order.employee.full_name,
                order.get_schedule_display(),
                order.get_protein_display(),
                order.get_soup_display(),
                order.get_rice_display(),
                order.get_drink_display(),
                order.observations,
                "Sí" if order.delivered else "No",
            ]
        )

    return response


def create_or_update_user_for_employee(employee):
    user, created = User.objects.get_or_create(
        username=employee.document_id,
        defaults={
            "email": employee.email,
            "first_name": employee.full_name,
            "is_active": employee.active,
            "is_staff": employee.role == "admin",
            "is_superuser": employee.role == "admin",
        },
    )

    user.email = employee.email
    user.first_name = employee.full_name
    user.is_active = employee.active
    user.is_staff = employee.role == "admin"
    user.is_superuser = employee.role == "admin"

    # Si el usuario es nuevo, la contraseña será el documento.
    if created:
        user.set_password(employee.document_id)

    user.save()
    return user


@login_required
def admin_employees(request):
    employee = get_current_employee(request.user)

    if not employee or employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    employees = Employee.objects.all().order_by("full_name")

    return render(
        request,
        "lunch/admin_employees.html",
        {
            "employee": employee,
            "employees": employees,
        },
    )


@login_required
def admin_employee_create(request):
    current_employee = get_current_employee(request.user)

    if not current_employee or current_employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    if request.method == "POST":
        form = EmployeeForm(request.POST)

        if form.is_valid():
            employee = form.save()
            create_or_update_user_for_employee(employee)

            messages.success(
                request,
                f"Empleado {employee.full_name} creado correctamente. Usuario y contraseña: {employee.document_id}",
            )
            return redirect("admin_employees")
    else:
        form = EmployeeForm()

    return render(
        request,
        "lunch/admin_employee_form.html",
        {
            "employee": current_employee,
            "form": form,
        },
    )


@login_required
def admin_employees_upload_csv(request):
    current_employee = get_current_employee(request.user)

    if not current_employee or current_employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    if request.method == "POST":
        form = EmployeeCSVUploadForm(request.POST, request.FILES)

        if form.is_valid():
            csv_file = form.cleaned_data["csv_file"]

            if not csv_file.name.endswith(".csv"):
                messages.error(request, "El archivo debe ser CSV.")
                return redirect("admin_employees_upload_csv")

            file_data = csv_file.read()

            try:
                decoded_file = file_data.decode("utf-8-sig")
            except UnicodeDecodeError:
                decoded_file = file_data.decode("latin-1")

            sample = decoded_file[:2048]

            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;")
                delimiter = dialect.delimiter
            except csv.Error:
                delimiter = ","

            reader = csv.DictReader(io.StringIO(decoded_file), delimiter=delimiter)

            if reader.fieldnames:
                reader.fieldnames = [
                    field.strip().replace("\ufeff", "") for field in reader.fieldnames
                ]

            created_count = 0
            updated_count = 0
            errors = []

            for index, row in enumerate(reader, start=2):
                document_id = (row.get("document_id") or "").strip()
                full_name = (row.get("full_name") or "").strip()
                email = (row.get("email") or "").strip()
                role = (row.get("role") or "employee").strip()
                active_raw = (row.get("active") or "true").strip().lower()

                if not document_id or not full_name:
                    errors.append(
                        f"Fila {index}: document_id y full_name son obligatorios."
                    )
                    continue

                if role not in ["employee", "admin", "restaurant"]:
                    errors.append(
                        f"Fila {index}: rol inválido '{role}'. Usa employee, admin o restaurant."
                    )
                    continue

                active = active_raw in ["true", "1", "yes", "si", "sí", "y"]

                employee, created = Employee.objects.update_or_create(
                    document_id=document_id,
                    defaults={
                        "full_name": full_name,
                        "email": email,
                        "role": role,
                        "active": active,
                    },
                )

                create_or_update_user_for_employee(employee)

                if created:
                    created_count += 1
                else:
                    updated_count += 1

            if errors:
                for error in errors:
                    messages.error(request, error)

            messages.success(
                request,
                f"Importación terminada. Creados: {created_count}. Actualizados: {updated_count}.",
            )

            return redirect("admin_employees")

    else:
        form = EmployeeCSVUploadForm()

    return render(
        request,
        "lunch/admin_employees_upload_csv.html",
        {
            "employee": current_employee,
            "form": form,
        },
    )


@login_required
def admin_employee_edit(request, employee_id):
    current_employee = get_current_employee(request.user)

    if not current_employee or current_employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para ver esta página.")

    employee = get_object_or_404(Employee, id=employee_id)

    if request.method == "POST":
        form = EmployeeForm(request.POST, instance=employee)

        if form.is_valid():
            employee = form.save()
            create_or_update_user_for_employee(employee)

            messages.success(
                request, f"Empleado {employee.full_name} actualizado correctamente."
            )
            return redirect("admin_employees")
    else:
        form = EmployeeForm(instance=employee)

    return render(
        request,
        "lunch/admin_employee_form.html",
        {
            "employee": current_employee,
            "form": form,
            "editing_employee": employee,
        },
    )


@login_required
def admin_employee_delete(request, employee_id):
    current_employee = get_current_employee(request.user)

    if not current_employee or current_employee.role != "admin":
        return HttpResponseForbidden("No tienes permisos para realizar esta acción.")

    employee = get_object_or_404(Employee, id=employee_id)

    if request.method == "POST":
        # Delete related Django user too
        user = User.objects.filter(username=employee.document_id).first()

        employee_name = employee.full_name

        employee.delete()

        if user:
            user.delete()

        messages.success(request, f"Empleado {employee_name} eliminado correctamente.")

    return redirect("admin_employees")


def can_delete_order(order):
    now = timezone.localtime()
    today = now.date()

    if order.order_date < today:
        return False

    if order.order_date == today:
        return now.time() <= time(8, 35)

    return True
    # return order.order_date == now.date() and now.time() <= time(8, 35)


@login_required
def delete_my_order(request, order_id):
    employee = get_current_employee(request.user)

    if not employee:
        return render(request, "lunch/not_registered.html")

    order = get_object_or_404(LunchOrder, id=order_id, employee=employee)

    if not can_delete_order(order):
        messages.error(
            request, "Solo puedes eliminar tu pedido del día hasta las 8:30 a. m."
        )
        return redirect("my_orders")

    if request.method == "POST":
        order.delete()
        messages.success(request, "Pedido eliminado correctamente.")

    return redirect("my_orders")
