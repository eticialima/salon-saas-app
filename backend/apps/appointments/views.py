from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from payment.serializers import CompleteAppointmentSerializer, PaymentSerializer
from salon.tenancy import BusinessScopedMixin
from .models import Appointment
from .serializers import AppointmentSerializer


class AppointmentViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = Appointment.objects.select_related('client', 'professional', 'service')
    serializer_class = AppointmentSerializer
    search_fields = ['client__name', 'client__phone', 'professional__name', 'service__name', 'notes']
    ordering_fields = ['starts_at', 'ends_at', 'status', 'payment_status', 'created_at']

    def get_queryset(self):
        queryset = super().get_queryset()
        date = self.request.query_params.get('date')
        professional = self.request.query_params.get('professional')
        status_param = self.request.query_params.get('status')
        payment_status = self.request.query_params.get('payment_status')
        client = self.request.query_params.get('client')
        service = self.request.query_params.get('service')
        if date:
            parsed = parse_date(date)
            if parsed:
                queryset = queryset.filter(starts_at__date=parsed)
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(starts_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(starts_at__date__lte=date_to)
        if professional:
            queryset = queryset.filter(professional_id=professional)
        if status_param:
            queryset = queryset.filter(status=status_param)
        if payment_status:
            queryset = queryset.filter(payment_status=payment_status)
        if client:
            queryset = queryset.filter(client_id=client)
        if service:
            queryset = queryset.filter(services__id=service).distinct()
        return queryset

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        appointment = self.get_object()
        serializer = CompleteAppointmentSerializer(data=request.data, context={'appointment': appointment})
        serializer.is_valid(raise_exception=True)
        payment = serializer.save()
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)
