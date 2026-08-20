from rest_framework import viewsets

from salon.tenancy import BusinessScopedMixin
from .models import Service
from .serializers import ServiceSerializer


class ServiceViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    read_roles = ['owner', 'reception', 'professional']
    write_roles = ['owner']
    search_fields = ['name']
    ordering_fields = ['name', 'duration_minutes', 'price', 'active']
