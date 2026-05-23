from django.db import models


# Create your models here.
class Employee(models.Model):
    ROLE_CHOICES = [
        ("employee", "User"),
        ("admin", "Admin"),
        ("restaurant", "restaurante"),
    ]

    document_id = models.CharField(max_length=30, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="employee")
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.full_name


class WeeklyMenu(models.Model):
    week_name = models.CharField(max_length=100)
    image = models.ImageField(upload_to="menus/")
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.week_name


class LunchOrder(models.Model):

    SCHEDULE_CHOICES = [
        ("12:00", "12:00"),
        ("12:30", "12:30"),
        ("13:00", "1:00"),
    ]

    PROTEIN_CHOICES = [
        ("pollo", "Pechuga de pollo"),
        ("res", "Asada de res"),
        ("cerdo", "Asada de cerdo"),
        ("chorizo", "Chorizo asado"),
        ("especial", "Proteina especial"),
    ]

    SOUP_CHOICES = [
        ("normal", "Normal"),
        ("none", "Sin sopa"),
    ]

    RICE_CHOICES = [
        ("normal", "Normal"),
        ("poco", "Poco arroz"),
        ("none", "Sin arroz"),
    ]

    DRINK_CHOICES = [
        ("juice", "Jugo del día"),
        ("lemonade", "Limonada"),
        ("water", "Agua"),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    order_date = models.DateField()
    schedule = models.CharField(max_length=20, choices=SCHEDULE_CHOICES)
    protein = models.CharField(max_length=30, choices=PROTEIN_CHOICES)
    soup = models.CharField(max_length=20, choices=SOUP_CHOICES)
    rice = models.CharField(max_length=20, choices=RICE_CHOICES)
    drink = models.CharField(max_length=20, choices=DRINK_CHOICES)
    observations = models.TextField(blank=True)
    delivered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("employee", "order_date")
        ordering = ["-order_date", "schedule"]

    def __str__(self):
        return f"{self.employee.full_name} - {self.order_date}"
