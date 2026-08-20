from rest_framework import serializers
from django.utils import timezone

from appointments.models import ClientTimelineEvent
from appointments.serializers import AppointmentSerializer
from .models import MessageLog, MessageTemplate


class MessageTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageTemplate
        fields = ['id', 'business', 'kind', 'title', 'body']
        read_only_fields = ['business']


class MessageLogSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='client.name', read_only=True)
    appointment_summary = serializers.SerializerMethodField()

    class Meta:
        model = MessageLog
        fields = [
            'id',
            'business',
            'client',
            'client_name',
            'appointment',
            'appointment_summary',
            'template',
            'channel',
            'status',
            'recipient',
            'subject',
            'body',
            'provider_payload',
            'created_at',
        ]
        read_only_fields = ['business', 'provider_payload', 'created_at']

    def get_appointment_summary(self, obj):
        if not obj.appointment:
            return ''
        return f'{obj.appointment.starts_at:%d/%m %H:%M} - {obj.appointment.client.name}'


class CommunicationPreviewSerializer(serializers.Serializer):
    appointment = serializers.IntegerField()
    template = serializers.IntegerField()
    channel = serializers.ChoiceField(choices=MessageLog.CHANNEL_CHOICES, default='whatsapp')

    def validate(self, attrs):
        business = self.context['business']
        appointment = business.appointments.select_related('client', 'professional', 'service').filter(pk=attrs['appointment']).first()
        template = business.message_templates.filter(pk=attrs['template']).first()
        if not appointment:
            raise serializers.ValidationError({'appointment': 'Appointment not found.'})
        if not template:
            raise serializers.ValidationError({'template': 'Template not found.'})
        attrs['appointment'] = appointment
        attrs['template'] = template
        return attrs

    def to_representation(self, instance):
        appointment = self.validated_data['appointment']
        template = self.validated_data['template']
        channel = self.validated_data['channel']
        body = render_message(template.body, appointment, self.context['request'])
        return {
            'appointment': AppointmentSerializer(appointment).data,
            'template': MessageTemplateSerializer(template).data,
            'channel': channel,
            'recipient': default_recipient(channel, appointment),
            'subject': template.title,
            'body': body,
        }


class CommunicationSendSerializer(CommunicationPreviewSerializer):
    recipient = serializers.CharField(required=False, allow_blank=True)
    subject = serializers.CharField(required=False, allow_blank=True)
    body = serializers.CharField(required=False, allow_blank=True)

    def save(self, **kwargs):
        business = self.context['business']
        appointment = self.validated_data['appointment']
        template = self.validated_data['template']
        channel = self.validated_data['channel']
        body = self.validated_data.get('body') or render_message(template.body, appointment, self.context['request'])
        log = MessageLog.objects.create(
            business=business,
            client=appointment.client,
            appointment=appointment,
            template=template,
            channel=channel,
            status='simulated',
            recipient=self.validated_data.get('recipient') or default_recipient(channel, appointment),
            subject=self.validated_data.get('subject') or template.title,
            body=body,
            provider_payload={'mock': True, 'reason': 'No external provider configured.'},
        )
        ClientTimelineEvent.objects.create(
            business=business,
            client=appointment.client,
            appointment=appointment,
            kind='message',
            title=f'Mock message via {log.get_channel_display()}',
            detail=body[:240],
        )
        return log


def default_recipient(channel, appointment):
    if channel in ['whatsapp', 'sms']:
        return appointment.client.phone
    return ''


def render_message(template_body, appointment, request):
    services = list(appointment.services.all()) or [appointment.service]
    starts = timezone.localtime(appointment.starts_at)
    confirmation_url = request.build_absolute_uri(f'/api/public/confirm/{appointment.confirmation_token}/')
    cancel_url = request.build_absolute_uri(f'/api/public/confirm/{appointment.confirmation_token}/?status=cancelled')
    replacements = {
        '{client}': appointment.client.name,
        '{service}': ' + '.join(service.name for service in services),
        '{professional}': appointment.professional.name,
        '{date}': starts.strftime('%d/%m/%Y'),
        '{time}': starts.strftime('%H:%M'),
        '{confirmation_link}': confirmation_url,
        '{cancel_link}': cancel_url,
        '{cliente}': appointment.client.name,
        '{servico}': ' + '.join(service.name for service in services),
        '{profissional}': appointment.professional.name,
        '{data}': starts.strftime('%d/%m/%Y'),
        '{hora}': starts.strftime('%H:%M'),
        '{confirmacao_link}': confirmation_url,
        '{cancelamento_link}': cancel_url,
    }
    message = template_body
    for key, value in replacements.items():
        message = message.replace(key, value)
    return message
