from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import serializers
from decimal import Decimal

from appointments.models import ClientTimelineEvent
from .models import CashClosing, Expense, Payment


class PaymentSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='appointment.client.name', read_only=True)
    professional = serializers.IntegerField(source='appointment.professional_id', read_only=True)
    professional_name = serializers.CharField(source='appointment.professional.name', read_only=True)
    service = serializers.IntegerField(source='appointment.service_id', read_only=True)
    service_name = serializers.CharField(source='appointment.service.name', read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id',
            'business',
            'appointment',
            'amount',
            'method',
            'paid_at',
            'notes',
            'client_name',
            'professional',
            'professional_name',
            'service',
            'service_name',
        ]
        read_only_fields = ['business']


class ExpenseSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = Expense
        fields = ['id', 'business', 'category', 'category_label', 'description', 'amount', 'spent_at', 'notes']
        read_only_fields = ['business']


class CashClosingSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashClosing
        fields = [
            'id',
            'business',
            'date',
            'opening_amount',
            'cash_total',
            'pix_total',
            'card_total',
            'other_total',
            'expense_total',
            'gross_total',
            'net_total',
            'notes',
            'closed_at',
        ]
        read_only_fields = [
            'business',
            'cash_total',
            'pix_total',
            'card_total',
            'other_total',
            'expense_total',
            'gross_total',
            'net_total',
            'closed_at',
        ]

    def create(self, validated_data):
        business = self.context['business']
        date = validated_data['date']
        totals = calculate_cash_closing(business, date)
        closing, _ = CashClosing.objects.update_or_create(
            business=business,
            date=date,
            defaults={
                **validated_data,
                **totals,
            },
        )
        return closing


class CompleteAppointmentSerializer(serializers.Serializer):
    method = serializers.ChoiceField(choices=Payment.METHOD_CHOICES, default='pix')

    @transaction.atomic
    def save(self, **kwargs):
        appointment = self.context['appointment']
        appointment.status = 'completed'
        appointment.payment_status = 'paid'
        appointment.save()
        services = list(appointment.services.all()) or [appointment.service]
        payment, _ = Payment.objects.update_or_create(
            appointment=appointment,
            defaults={
                'business': appointment.business,
                'amount': sum(service.price for service in services),
                'method': self.validated_data['method'],
                'paid_at': timezone.now(),
            },
        )
        ClientTimelineEvent.objects.create(
            business=appointment.business,
            client=appointment.client,
            appointment=appointment,
            kind='payment',
            title='Payment registered',
            detail=f'{payment.amount} via {payment.get_method_display()}',
        )
        return payment


def calculate_cash_closing(business, date):
    payments = Payment.objects.filter(business=business, paid_at__date=date)
    expenses = Expense.objects.filter(business=business, spent_at__date=date)
    by_method = {
        method: payments.filter(method=method).aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total']
        for method in ['cash', 'pix', 'card', 'other']
    }
    expense_total = expenses.aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total']
    gross_total = sum(by_method.values(), Decimal('0.00'))
    return {
        'cash_total': by_method['cash'],
        'pix_total': by_method['pix'],
        'card_total': by_method['card'],
        'other_total': by_method['other'],
        'expense_total': expense_total,
        'gross_total': gross_total,
        'net_total': gross_total - expense_total,
    }
