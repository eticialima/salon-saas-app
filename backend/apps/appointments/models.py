import uuid

from django.core.exceptions import ValidationError
from django.db import models

from clients.models import Client
from employees.models import Professional
from salon.models import Business, BusinessAvailabilityBlock
from services.models import Service


class Appointment(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('missed', 'No-show'),
        ('cancelled', 'Cancelled'),
    ]
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('partial', 'Partial'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ]

    business = models.ForeignKey(Business, related_name='appointments', on_delete=models.CASCADE)
    client = models.ForeignKey(Client, related_name='appointments', on_delete=models.PROTECT)
    professional = models.ForeignKey(Professional, related_name='appointments', on_delete=models.PROTECT)
    service = models.ForeignKey(Service, related_name='appointments', on_delete=models.PROTECT)
    services = models.ManyToManyField(Service, related_name='multi_service_appointments', blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='scheduled')
    payment_status = models.CharField(max_length=24, choices=PAYMENT_STATUS_CHOICES, default='pending')
    confirmation_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['starts_at']

    def clean(self) -> None:
        if self.ends_at <= self.starts_at:
            raise ValidationError('End time must be after start time.')
        if not all([
            self.client.business_id == self.business_id,
            self.professional.business_id == self.business_id,
            self.service.business_id == self.business_id,
        ]):
            raise ValidationError('Client, professional, and service must belong to the same business.')

        overlap = Appointment.objects.filter(
            business=self.business,
            professional=self.professional,
            starts_at__lt=self.ends_at,
            ends_at__gt=self.starts_at,
        ).exclude(pk=self.pk)
        overlap = overlap.exclude(status__in=['cancelled', 'missed'])
        if overlap.exists():
            raise ValidationError('This professional already has an appointment at this time.')

        blocks = BusinessAvailabilityBlock.objects.filter(
            business=self.business,
            active=True,
        ).filter(models.Q(professional__isnull=True) | models.Q(professional=self.professional))
        for block in blocks:
            if block.repeats_weekly:
                same_weekday = block.starts_at.weekday() == self.starts_at.weekday()
                time_overlap = block.starts_at.time() < self.ends_at.time() and block.ends_at.time() > self.starts_at.time()
                if not same_weekday or not time_overlap:
                    continue
            elif not (block.starts_at < self.ends_at and block.ends_at > self.starts_at):
                continue
            raise ValidationError(f'Blocked time: {block.title}.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.client} com {self.professional}'


class ClientTimelineEvent(models.Model):
    EVENT_CHOICES = [
        ('appointment_created', 'Appointment created'),
        ('appointment_status', 'Status changed'),
        ('payment', 'Payment'),
        ('message', 'Message'),
        ('note', 'Note'),
    ]

    business = models.ForeignKey(Business, related_name='timeline_events', on_delete=models.CASCADE)
    client = models.ForeignKey(Client, related_name='timeline_events', on_delete=models.CASCADE)
    appointment = models.ForeignKey(
        Appointment,
        related_name='timeline_events',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    kind = models.CharField(max_length=32, choices=EVENT_CHOICES)
    title = models.CharField(max_length=140)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return self.title
