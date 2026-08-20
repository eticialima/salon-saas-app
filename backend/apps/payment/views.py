from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import Coalesce
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from salon.models import Business
from salon.tenancy import BusinessScopedMixin
from .models import CashClosing, Expense, Payment
from .serializers import CashClosingSerializer, ExpenseSerializer, PaymentSerializer


class PaymentViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = Payment.objects.select_related('appointment__client', 'appointment__professional', 'appointment__service')
    serializer_class = PaymentSerializer
    read_roles = ['owner']
    write_roles = ['owner']
    search_fields = ['appointment__client__name', 'appointment__professional__name', 'appointment__service__name', 'notes']
    ordering_fields = ['paid_at', 'amount', 'method']

    def get_queryset(self):
        queryset = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(paid_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(paid_at__date__lte=date_to)
        professional = self.request.query_params.get('professional')
        service = self.request.query_params.get('service')
        if professional:
            queryset = queryset.filter(appointment__professional_id=professional)
        if service:
            queryset = queryset.filter(appointment__services__id=service).distinct()
        return queryset


class ExpenseViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    read_roles = ['owner']
    write_roles = ['owner']
    search_fields = ['description', 'notes']
    ordering_fields = ['spent_at', 'amount', 'category']

    def get_queryset(self):
        queryset = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(spent_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(spent_at__date__lte=date_to)
        return queryset


class CashClosingViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = CashClosing.objects.all()
    serializer_class = CashClosingSerializer
    read_roles = ['owner']
    write_roles = ['owner']
    search_fields = ['notes']
    ordering_fields = ['date', 'gross_total', 'expense_total', 'net_total', 'closed_at']


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def financial_report(request):
    business_id = request.META.get('HTTP_X_BUSINESS_ID') or request.query_params.get('business')
    allowed = Business.objects.all() if request.user.is_staff else Business.objects.filter(team__user=request.user, team__active=True).distinct()
    try:
        business = allowed.get(pk=business_id) if business_id else allowed.order_by('id').first()
    except Business.DoesNotExist:
        return Response({'detail': 'Business not found.'}, status=404)
    if not business:
        return Response({'detail': 'No business registered.'}, status=404)
    if not request.user.is_staff:
        member = business.team.filter(user=request.user, active=True).first()
        if not member:
            member = business.team.filter(email=request.user.email or request.user.username, active=True).first()
        if not member or member.role != 'owner':
            return Response({'detail': 'This profile cannot access finance.'}, status=403)

    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    professional = request.query_params.get('professional')
    service = request.query_params.get('service')

    payments = Payment.objects.filter(business=business).select_related('appointment__professional', 'appointment__service')
    expenses = Expense.objects.filter(business=business)
    if date_from:
        payments = payments.filter(paid_at__date__gte=date_from)
        expenses = expenses.filter(spent_at__date__gte=date_from)
    if date_to:
        payments = payments.filter(paid_at__date__lte=date_to)
        expenses = expenses.filter(spent_at__date__lte=date_to)
    if professional:
        payments = payments.filter(appointment__professional_id=professional)
    if service:
        payments = payments.filter(appointment__services__id=service).distinct()

    gross_total = payments.aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total']
    expense_total = expenses.aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total']
    by_method = [
        {
            'method': method,
            'total': payments.filter(method=method).aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total'],
        }
        for method in ['cash', 'pix', 'card', 'other']
    ]

    professionals = []
    for professional_obj in business.professionals.all():
        professional_payments = payments.filter(appointment__professional=professional_obj)
        revenue = professional_payments.aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total']
        commission = revenue * professional_obj.commission_rate / Decimal('100.00')
        if revenue or not professional:
            professionals.append({
                'professional': professional_obj.id,
                'professional_name': professional_obj.name,
                'revenue': revenue,
                'commission_rate': professional_obj.commission_rate,
                'commission': commission,
            })

    services = []
    for service_obj in business.services.all():
        service_payments = payments.filter(appointment__services=service_obj).distinct()
        revenue = service_payments.aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total']
        if revenue or not service:
            services.append({
                'service': service_obj.id,
                'service_name': service_obj.name,
                'revenue': revenue,
                'count': service_payments.count(),
            })

    return Response({
        'gross_total': gross_total,
        'expense_total': expense_total,
        'net_total': gross_total - expense_total,
        'payments_count': payments.count(),
        'expenses_count': expenses.count(),
        'by_method': by_method,
        'by_professional': professionals,
        'by_service': services,
    })
