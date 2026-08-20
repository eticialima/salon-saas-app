from rest_framework import viewsets

from salon.tenancy import BusinessScopedMixin
from .models import Professional
from .serializers import ProfessionalSerializer


class ProfessionalViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = Professional.objects.all()
    serializer_class = ProfessionalSerializer
    read_roles = ['owner', 'reception', 'professional']
    write_roles = ['owner']
    search_fields = ['name', 'phone', 'specialty']
    ordering_fields = ['name', 'commission_rate', 'active']
