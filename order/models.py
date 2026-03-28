from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal

# Ensure you have these apps installed and models exist
from inventory.models import Inventory
from printer.models import Printer

class Employee(models.Model):
    class Role(models.TextChoices):
        DESIGNER = 'DESIGNER', 'Designer'
        COLOURER = 'COLOURER', 'Colourer'
        OPERATOR = 'OPERATOR', 'Printer Operator'
        ADMIN = 'ADMIN', 'Admin'

    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300, null=True, blank=True)
    age = models.IntegerField(null=True, blank=True)
    role = models.CharField(max_length=50, choices=Role.choices)

    def __str__(self):
        return f"{self.name} ({self.get_role_display()})"

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        DESIGNING = 'DESIGNING', 'Designing'
        PRINTING = 'PRINTING', 'Printing'
        PAINTING = 'PAINTING', 'Painting'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    customer_name = models.CharField(max_length=200)
    customer_contact = models.CharField(max_length=200, null=True, blank=True)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    date_created = models.DateTimeField(auto_now_add=True)
    date_due = models.DateField(null=True, blank=True)

    other_costs = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    @property
    def material_cost(self):
        """Sums material costs from PrintJobs and ExtraDecorations."""
        pj_mat = sum(job.material_cost_calculated for job in self.print_jobs.all())
        ed_mat = sum(dec.material_cost_calculated for dec in self.extra_decorations.all())
        return pj_mat + ed_mat

    @property
    def total_cost(self):
        """Sums Total costs (Material + Labor) from PrintJobs and ExtraDecorations + Other Costs."""
        pj_total = sum(job.total_cost for job in self.print_jobs.all())
        ed_total = sum(dec.total_cost for dec in self.extra_decorations.all())
        return pj_total + ed_total + self.other_costs

    @property
    def profit(self):
        return self.selling_price - self.total_cost

    @property
    def amount_paid(self):
        """Sums up all invoices linked to this order that are marked PAID"""
        # Ensure your Invoice model has a related_name='invoices' to Order
        if hasattr(self, 'invoices'):
            paid_invoices = self.invoices.filter(status='PAID')
            return sum(inv.amount for inv in paid_invoices)
        return Decimal(0)

    @property
    def balance_due(self):
        return self.selling_price - self.amount_paid

    def save(self, *args, **kwargs):
        # NOTE: Designer/Colourer cost logic removed because fields were moved to PrintJob
        # and pay_rate was removed from Employee. 
        # Costs are now calculated dynamically via the properties above.
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order #{self.id} - {self.customer_name}"

class PrintJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = 'QUEUED', 'Queued'
        PRINTING = 'PRINTING', 'Printing'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='print_jobs')
    printer = models.ForeignKey(Printer, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Material Logic
    material_used = models.ForeignKey(Inventory, on_delete=models.SET_NULL, null=True, blank=True)
    material_amount_used = models.DecimalField(max_digits=10, decimal_places=3, default=0, help_text="Amount in grams/ml")
    
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    
    # Labor Logic
    designer = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='designed_orders', limit_choices_to={'role': Employee.Role.DESIGNER})
    designer_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Manual Input")
    
    colourer = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='coloured_orders', limit_choices_to={'role': Employee.Role.COLOURER})
    colourer_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Manual Input")

    def clean(self):
        """Logic to prevent double-booking a printer."""
        if self.printer and self.start_time and self.end_time:
            overlapping_jobs = PrintJob.objects.filter(
                printer=self.printer,
                start_time__lt=self.end_time, 
                end_time__gt=self.start_time
            ).exclude(id=self.id)

            if overlapping_jobs.exists():
                raise ValidationError(f"Printer {self.printer.name} is already booked during this time.")

    @property
    def material_cost_calculated(self):
        if self.material_used and self.material_amount_used:
            return self.material_used.cost_per_unit * self.material_amount_used
        return Decimal(0)

    @property
    def total_cost(self):
        """Material + Designer + Colourer"""
        return self.material_cost_calculated + self.designer_cost + self.colourer_cost

    def save(self, *args, **kwargs):
        self.clean()
        
        # Inventory Deduction Logic
        if self.pk:
            original = PrintJob.objects.get(pk=self.pk)
            old_amount = original.material_amount_used or Decimal(0)
            new_amount = self.material_amount_used or Decimal(0)
            
            if original.material_used == self.material_used:
                if self.material_used:
                    difference = new_amount - old_amount
                    self.material_used.amount_in_stock -= difference
                    self.material_used.save()
            else:
                if original.material_used:
                    original.material_used.amount_in_stock += old_amount
                    original.material_used.save()
                if self.material_used:
                    self.material_used.amount_in_stock -= new_amount
                    self.material_used.save()
        else:
            if self.material_used:
                self.material_used.amount_in_stock -= (self.material_amount_used or Decimal(0))
                self.material_used.save()

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.material_used:
            self.material_used.amount_in_stock += (self.material_amount_used or Decimal(0))
            self.material_used.save()
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"Job {self.id} for Order #{self.order.id}"
    
    
class ExtraDecoration(models.Model):
    class Status(models.TextChoices):
        QUEUED = 'QUEUED', 'Queued'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress' # Renamed from PRINTING for clarity
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='extra_decorations')
    material_used = models.ForeignKey(Inventory, on_delete=models.SET_NULL, null=True, blank=True)
    material_amount_used = models.DecimalField(max_digits=10, decimal_places=3, default=0, help_text="Amount in grams/ml")
    
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)

    @property
    def material_cost_calculated(self):
        if self.material_used and self.material_amount_used:
            return self.material_used.cost_per_unit * self.material_amount_used
        return Decimal(0)

    @property
    def total_cost(self):
        # Currently only tracks material, but property allows expansion later
        return self.material_cost_calculated

    def save(self, *args, **kwargs):
        # Inventory Deduction Logic (Same as PrintJob)
        if self.pk:
            original = ExtraDecoration.objects.get(pk=self.pk)
            old_amount = original.material_amount_used or Decimal(0)
            new_amount = self.material_amount_used or Decimal(0)
            
            if original.material_used == self.material_used:
                if self.material_used:
                    difference = new_amount - old_amount
                    self.material_used.amount_in_stock -= difference
                    self.material_used.save()
            else:
                if original.material_used:
                    original.material_used.amount_in_stock += old_amount
                    original.material_used.save()
                if self.material_used:
                    self.material_used.amount_in_stock -= new_amount
                    self.material_used.save()
        else:
            if self.material_used:
                self.material_used.amount_in_stock -= (self.material_amount_used or Decimal(0))
                self.material_used.save()

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.material_used:
            self.material_used.amount_in_stock += (self.material_amount_used or Decimal(0))
            self.material_used.save()
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"Decoration {self.id} for Order #{self.order.id}"