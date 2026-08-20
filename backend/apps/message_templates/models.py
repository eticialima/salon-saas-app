from django.db import models

from appointments.models import Appointment
from clients.models import Client
from salon.models import Business


class MessageTemplate(models.Model):
    KIND_CHOICES = [
        ('confirmation', 'Confirmation'),
        ('reminder', 'Reminder'),
        ('reschedule', 'Reschedule'),
        ('aftercare', 'Aftercare'),
    ]

    business = models.ForeignKey(Business, related_name='message_templates', on_delete=models.CASCADE)
    kind = models.CharField(max_length=24, choices=KIND_CHOICES)
    title = models.CharField(max_length=120)
    body = models.TextField()

    class Meta:
        ordering = ['kind']
        unique_together = ('business', 'kind')

    def __str__(self) -> str:
        return self.title


class MessageLog(models.Model):
    CHANNEL_CHOICES = [
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('manual', 'Manual'),
    ]
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('simulated', 'Simulated'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
    ]

    business = models.ForeignKey(Business, related_name='message_logs', on_delete=models.CASCADE)
    client = models.ForeignKey(Client, related_name='message_logs', on_delete=models.CASCADE)
    appointment = models.ForeignKey(
        Appointment,
        related_name='message_logs',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    template = models.ForeignKey(
        MessageTemplate,
        related_name='message_logs',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    channel = models.CharField(max_length=24, choices=CHANNEL_CHOICES, default='whatsapp')
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='simulated')
    recipient = models.CharField(max_length=160)
    subject = models.CharField(max_length=160, blank=True)
    body = models.TextField()
    provider_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.get_channel_display()} to {self.recipient}'
