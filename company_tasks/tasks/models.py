from django.db import models
from django.core.exceptions import ValidationError

class Employee(models.Model):
    name        = models.CharField(max_length=120)
    email       = models.EmailField(unique=True)
    department  = models.CharField(max_length=100)
    joining_date = models.DateField()

    def __str__(self):
        return f"{self.name} ({self.department})"


class Task(models.Model):
    class Status(models.TextChoices):
        PENDING     = "PENDING", "Pending"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED   = "COMPLETED", "Completed"

    title       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date    = models.DateField()
    status      = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    # CASCADE ensures: when an employee is deleted, related tasks are deleted automatically
    employee    = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="tasks")

    def __str__(self):
        return self.title

    # ---- Validation rule: prevent >5 PENDING tasks for the same employee ----
    def clean(self):
        super().clean()
        if self.employee and self.status == Task.Status.PENDING:
            # Count *other* pending tasks for this employee
            existing = Task.objects.filter(employee=self.employee, status=Task.Status.PENDING)
            if self.pk:
                existing = existing.exclude(pk=self.pk)
            if existing.count() >= 5:
                raise ValidationError(
                    {"status": "This employee already has 5 pending tasks. Complete some before adding more."}
                )
