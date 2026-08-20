from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from appointments.serializers import ClientTimelineEventSerializer
from salon.tenancy import BusinessScopedMixin
from .models import Client
from .serializers import ClientSerializer


class ClientViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    search_fields = ['name', 'phone', 'notes']
    ordering_fields = ['name', 'created_at', 'total_spent', 'appointments_count']

    def get_queryset(self):
        queryset = super().get_queryset().annotate(
            total_spent=Coalesce(Sum('appointments__payment__amount'), Decimal('0.00')),
            appointments_count=Count('appointments'),
        )
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(phone__icontains=search))
        return queryset

    @action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        client = self.get_object()
        events = client.timeline_events.select_related('appointment').all()
        return Response(ClientTimelineEventSerializer(events, many=True).data)
