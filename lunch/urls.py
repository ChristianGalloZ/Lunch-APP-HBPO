from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("pedir-almuerzo/", views.place_order, name="place_order"),
    path("mis-pedidos/", views.my_orders, name="my_orders"),
    path("menu-semanal/", views.weekly_menu, name="weekly_menu"),
    path("admin-pedidos/", views.admin_orders, name="admin_orders"),
    path("admin-empleados/", views.admin_employees, name="admin_employees"),
    path(
        "admin-pedidos/exportar/",
        views.admin_orders_export_csv,
        name="admin_orders_export_csv",
    ),
    path(
        "admin-empleados/nuevo/",
        views.admin_employee_create,
        name="admin_employee_create",
    ),
    path(
        "admin-empleados/subir-csv/",
        views.admin_employees_upload_csv,
        name="admin_employees_upload_csv",
    ),
    path(
        "admin-empleados/<int:employee_id>/editar/",
        views.admin_employee_edit,
        name="admin_employee_edit",
    ),
    path(
        "restaurante/pedidos-hoy/",
        views.restaurant_orders_today,
        name="restaurant_orders_today",
    ),
    path(
        "restaurante/pedidos-hoy/exportar/",
        views.export_today_orders_csv,
        name="export_today_orders_csv",
    ),
    path(
        "restaurante/pedidos/<int:order_id>/entregado/",
        views.mark_delivered,
        name="mark_delivered",
    ),
    path(
        "admin-empleados/<int:employee_id>/eliminar/",
        views.admin_employee_delete,
        name="admin_employee_delete",
    ),
    path("mis-pedidos/<int:order_id>/", views.my_order_detail, name="my_order_detail"),
    path(
        "mis-pedidos/<int:order_id>/eliminar/",
        views.delete_my_order,
        name="delete_my_order",
    ),
    path(
        "admin-menu-semanal/subir/",
        views.admin_weekly_menu_upload,
        name="admin_weekly_menu_upload",
    ),
]
