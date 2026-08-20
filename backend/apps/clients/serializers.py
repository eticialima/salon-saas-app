from rest_framework import serializers

from .models import Client


class ClientSerializer(serializers.ModelSerializer):
    total_spent = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    appointments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Client
        fields = ['id', 'business', 'name', 'phone', 'notes', 'created_at', 'total_spent', 'appointments_count']
        read_only_fields = ['business']
