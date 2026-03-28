from django.db import models

# Create your models here.
class Printer(models.Model):
    """
    Manages the 3D printers in the store.
    """
    class Status(models.TextChoices):
        IDLE = 'IDLE', 'Idle'
        PRINTING = 'PRINTING', 'Printing'
        MAINTENANCE = 'MAINTENANCE', 'Maintenance'

    name = models.CharField(max_length=100, help_text="e.g., Prusa 1, Formlabs Main")
    model = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IDLE)

    def __str__(self):
        return f"{self.name} ({self.model}) - {self.get_status_display()}"