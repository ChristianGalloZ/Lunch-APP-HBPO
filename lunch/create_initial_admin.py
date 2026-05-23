import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from lunch.models import Employee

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

print("Super admin creado correctamente")
