from rest_framework import serializers

from .models import Professional


class ProfessionalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Professional
        fields = ['id', 'business', 'name', 'phone', 'specialty', 'commission_rate', 'active']
        read_only_fields = ['business']
