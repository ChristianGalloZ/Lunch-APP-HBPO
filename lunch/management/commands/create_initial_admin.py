from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from lunch.models import Employee


class Command(BaseCommand):
    help = "Create initial production admin user and employee"

    def handle(self, *args, **kwargs):
        document_id = "987654321"
        email = "admin@empresa.com"
        full_name = "Admin HBPO"

        user, created = User.objects.get_or_create(username=document_id)

        user.email = email
        user.first_name = full_name
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.set_password(document_id)
        user.save()

        Employee.objects.update_or_create(
            document_id=document_id,
            defaults={
                "email": email,
                "full_name": full_name,
                "role": "admin",
                "active": True,
            },
        )

        self.stdout.write(self.style.SUCCESS("Super admin creado correctamente"))
