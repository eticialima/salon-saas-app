from datetime import timedelta

from rest_framework import serializers

from clients.models import Client
from services.models import Service
from .models import Appointment, ClientTimelineEvent


class AppointmentSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='client.name', read_only=True)
    client_phone = serializers.CharField(source='client.phone', read_only=True)
    professional_name = serializers.CharField(source='professional.name', read_only=True)
    service_name = serializers.CharField(source='service.name', read_only=True)
    service_price = serializers.DecimalField(source='service.price', max_digits=10, decimal_places=2, read_only=True)
    services = serializers.PrimaryKeyRelatedField(many=True, queryset=Service.objects.none(), required=False)
    service_names = serializers.SerializerMethodField()
    service_total = serializers.SerializerMethodField()
    recurrence_count = serializers.IntegerField(min_value=1, max_value=24, required=False, write_only=True, default=1)
    recurrence_interval_days = serializers.IntegerField(min_value=1, max_value=365, required=False, write_only=True, default=7)

    class Meta:
        model = Appointment
        fields = [
            'id',
            'business',
            'client',
            'client_name',
            'client_phone',
            'professional',
            'professional_name',
            'service',
            'service_name',
            'service_price',
            'services',
            'service_names',
            'service_total',
            'starts_at',
            'ends_at',
            'status',
            'payment_status',
            'confirmation_token',
            'notes',
            'created_at',
            'recurrence_count',
            'recurrence_interval_days',
        ]
        read_only_fields = ['business', 'ends_at', 'confirmation_token']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        business = self.context.get('business')
        if business:
            self.fields['services'].queryset = business.services.filter(active=True)

    def get_service_names(self, obj):
        services = list(obj.services.all())
        if not services:
            services = [obj.service]
        return [service.name for service in services]

    def get_service_total(self, obj):
        services = list(obj.services.all())
        if not services:
            services = [obj.service]
        return sum(service.price for service in services)

    def validate(self, attrs):
        business = self.context['business']
        for field in ['client', 'professional', 'service']:
            value = attrs.get(field) or getattr(self.instance, field, None)
            if value and value.business_id != business.id:
                raise serializers.ValidationError({field: 'Record belongs to another business.'})
        for service in attrs.get('services', []):
            if service.business_id != business.id:
                raise serializers.ValidationError({'services': 'Service belongs to another business.'})
        return attrs

    def selected_services(self, validated_data, instance=None):
        services = list(validated_data.get('services', []))
        if services:
            return services
        if 'service' in validated_data:
            return [validated_data['service']]
        if instance:
            existing = list(instance.services.all())
            return existing or [instance.service]
        return [validated_data['service']]

    def total_duration(self, services):
        return sum(service.duration_minutes for service in services)

    def create(self, validated_data):
        recurrence_count = validated_data.pop('recurrence_count', 1)
        recurrence_interval_days = validated_data.pop('recurrence_interval_days', 7)
        services = self.selected_services(validated_data)
        validated_data['service'] = services[0]
        validated_data['business'] = self.context['business']
        validated_data['ends_at'] = validated_data['starts_at'] + timedelta(minutes=self.total_duration(services))
        first = super().create(validated_data)
        first.services.set(services)
        ClientTimelineEvent.objects.create(
            business=first.business,
            client=first.client,
            appointment=first,
            kind='appointment_created',
            title='Appointment created',
            detail=f'{first.service.name} with {first.professional.name}',
        )
        for index in range(1, recurrence_count):
            starts_at = first.starts_at + timedelta(days=recurrence_interval_days * index)
            recurring = Appointment.objects.create(
                business=first.business,
                client=first.client,
                professional=first.professional,
                service=first.service,
                starts_at=starts_at,
                ends_at=starts_at + timedelta(minutes=self.total_duration(services)),
                status=first.status,
                payment_status=first.payment_status,
                notes=first.notes,
            )
            recurring.services.set(services)
        return first

    def update(self, instance, validated_data):
        validated_data.pop('recurrence_count', None)
        validated_data.pop('recurrence_interval_days', None)
        old_status = instance.status
        services = self.selected_services(validated_data, instance)
        validated_data['service'] = services[0]
        validated_data.pop('services', None)
        starts_at = validated_data.get('starts_at', instance.starts_at)
        validated_data['ends_at'] = starts_at + timedelta(minutes=self.total_duration(services))
        updated = super().update(instance, validated_data)
        updated.services.set(services)
        if old_status != updated.status:
            ClientTimelineEvent.objects.create(
                business=updated.business,
                client=updated.client,
                appointment=updated,
                kind='appointment_status',
                title='Appointment status updated',
                detail=updated.get_status_display(),
            )
        return updated


class ClientTimelineEventSerializer(serializers.ModelSerializer):
    appointment_starts_at = serializers.DateTimeField(source='appointment.starts_at', read_only=True)

    class Meta:
        model = ClientTimelineEvent
        fields = ['id', 'kind', 'title', 'detail', 'appointment', 'appointment_starts_at', 'created_at']


class PublicBookingSerializer(serializers.Serializer):
    client_name = serializers.CharField(max_length=120)
    client_phone = serializers.CharField(max_length=32)
    professional = serializers.IntegerField()
    service = serializers.IntegerField()
    starts_at = serializers.DateTimeField()
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        business = self.context['business']
        professional = business.professionals.filter(pk=attrs['professional'], active=True).first()
        service = business.services.filter(pk=attrs['service'], active=True).first()
        if not professional:
            raise serializers.ValidationError({'professional': 'Professional unavailable.'})
        if not service:
            raise serializers.ValidationError({'service': 'Service unavailable.'})
        attrs['professional'] = professional
        attrs['service'] = service
        return attrs

    def create(self, validated_data):
        business = self.context['business']
        client, _ = Client.objects.get_or_create(
            business=business,
            phone=validated_data['client_phone'],
            defaults={'name': validated_data['client_name']},
        )
        appointment = Appointment.objects.create(
            business=business,
            client=client,
            professional=validated_data['professional'],
            service=validated_data['service'],
            starts_at=validated_data['starts_at'],
            ends_at=validated_data['starts_at'] + timedelta(minutes=validated_data['service'].duration_minutes),
            notes=validated_data.get('notes', ''),
        )
        ClientTimelineEvent.objects.create(
            business=business,
            client=client,
            appointment=appointment,
            kind='appointment_created',
            title='Public booking created',
            detail=f'{appointment.service.name} with {appointment.professional.name}',
        )
        return appointment
