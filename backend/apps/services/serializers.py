from rest_framework import serializers

from .models import Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ['id', 'business', 'name', 'duration_minutes', 'price', 'active']
        read_only_fields = ['business']
