from django.db import models

from appointments.models import Appointment
from salon.models import Business


class Payment(models.Model):
    METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('pix', 'Pix'),
        ('card', 'Card'),
        ('other', 'Other'),
    ]

    business = models.ForeignKey(Business, related_name='payments', on_delete=models.CASCADE)
    appointment = models.OneToOneField(
        Appointment,
        related_name='payment',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=16, choices=METHOD_CHOICES, default='pix')
    paid_at = models.DateTimeField()
    notes = models.CharField(max_length=220, blank=True)

    class Meta:
        ordering = ['-paid_at']

    def __str__(self) -> str:
        return f'{self.amount} - {self.method}'


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('supplies', 'Supplies'),
        ('rent', 'Rent'),
        ('payroll', 'Team'),
        ('marketing', 'Marketing'),
        ('maintenance', 'Maintenance'),
        ('other', 'Other'),
    ]

    business = models.ForeignKey(Business, related_name='expenses', on_delete=models.CASCADE)
    category = models.CharField(max_length=24, choices=CATEGORY_CHOICES, default='other')
    description = models.CharField(max_length=160)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    spent_at = models.DateTimeField()
    notes = models.CharField(max_length=220, blank=True)

    class Meta:
        ordering = ['-spent_at']

    def __str__(self) -> str:
        return f'{self.description} - {self.amount}'


class CashClosing(models.Model):
    business = models.ForeignKey(Business, related_name='cash_closings', on_delete=models.CASCADE)
    date = models.DateField()
    opening_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    cash_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    pix_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    card_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expense_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gross_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.CharField(max_length=220, blank=True)
    closed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        unique_together = ('business', 'date')

    def __str__(self) -> str:
        return f'Closing {self.date}'
