from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from appointments.models import Appointment, ClientTimelineEvent
from appointments.serializers import AppointmentSerializer, PublicBookingSerializer
from clients.models import Client
from payment.models import Payment
from rest_framework.exceptions import PermissionDenied
from salon.tenancy import BusinessScopedMixin
from services.serializers import ServiceSerializer
from employees.serializers import ProfessionalSerializer
from .models import Business, BusinessAvailabilityBlock, Plan, Subscription
from .serializers import BusinessAvailabilityBlockSerializer, BusinessSerializer, PlanSerializer, SubscriptionSerializer


class BusinessViewSet(viewsets.ModelViewSet):
    queryset = Business.objects.all()
    serializer_class = BusinessSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Business.objects.all()
        return Business.objects.filter(team__user=self.request.user, team__active=True).distinct()

    def perform_create(self, serializer):
        business = serializer.save()
        from users.models import TeamMember

        TeamMember.objects.get_or_create(
            business=business,
            email=self.request.user.email or self.request.user.username,
            defaults={
                'user': self.request.user,
                'name': self.request.user.get_full_name() or self.request.user.username,
                'role': 'owner',
            },
        )
        plan = Plan.objects.filter(code='starter', active=True).first() or Plan.objects.filter(active=True).first()
        if plan:
            Subscription.objects.get_or_create(
                business=business,
                defaults={'plan': plan, 'provider': 'mock', 'status': 'trialing'},
            )

    def perform_update(self, serializer):
        business = self.get_object()
        if not self.request.user.is_staff:
            member = business.team.filter(user=self.request.user, active=True).first()
            if not member:
                member = business.team.filter(email=self.request.user.email or self.request.user.username, active=True).first()
            if not member or member.role != 'owner':
                raise PermissionDenied('This profile cannot edit the business.')
        serializer.save()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context


class BusinessAvailabilityBlockViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = BusinessAvailabilityBlock.objects.select_related('professional')
    serializer_class = BusinessAvailabilityBlockSerializer
    read_roles = ['owner', 'reception']
    write_roles = ['owner']


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(request):
    business_id = request.META.get('HTTP_X_BUSINESS_ID') or request.query_params.get('business')
    allowed = Business.objects.all() if request.user.is_staff else Business.objects.filter(team__user=request.user, team__active=True).distinct()
    try:
        business = allowed.get(pk=business_id) if business_id else allowed.order_by('id').first()
    except Business.DoesNotExist:
        return Response({'detail': 'Business not found.'}, status=status.HTTP_404_NOT_FOUND)
    if not business:
        return Response({
            'business': None,
            'today_appointments': 0,
            'clients': 0,
            'monthly_revenue': Decimal('0.00'),
            'open_appointments': 0,
        })

    appointments = Appointment.objects.filter(business=business)
    payments = Payment.objects.filter(business=business, paid_at__month=timezone.localdate().month)
    can_view_finance = request.user.is_staff
    if not can_view_finance:
        member = business.team.filter(user=request.user, active=True).first()
        if not member:
            member = business.team.filter(email=request.user.email or request.user.username, active=True).first()
        can_view_finance = bool(member and member.role == 'owner')
    revenue = payments.aggregate(total=Coalesce(Sum('amount'), Decimal('0.00')))['total'] if can_view_finance else Decimal('0.00')
    return Response({
        'business': BusinessSerializer(business).data,
        'today_appointments': appointments.filter(starts_at__date=timezone.localdate()).count(),
        'clients': Client.objects.filter(business=business).count(),
        'monthly_revenue': revenue,
        'open_appointments': appointments.exclude(status__in=['completed', 'cancelled']).count(),
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def public_business(request, slug):
    try:
        business = Business.objects.get(public_slug=slug)
    except Business.DoesNotExist:
        return Response({'detail': 'Public schedule not found.'}, status=status.HTTP_404_NOT_FOUND)
    return Response({
        'business': BusinessSerializer(business).data,
        'professionals': ProfessionalSerializer(business.professionals.filter(active=True), many=True).data,
        'services': ServiceSerializer(business.services.filter(active=True), many=True).data,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def public_booking(request, slug):
    try:
        business = Business.objects.get(public_slug=slug)
    except Business.DoesNotExist:
        return Response({'detail': 'Public schedule not found.'}, status=status.HTTP_404_NOT_FOUND)
    serializer = PublicBookingSerializer(data=request.data, context={'business': business})
    serializer.is_valid(raise_exception=True)
    appointment = serializer.save()
    return Response(AppointmentSerializer(appointment).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([AllowAny])
def public_confirm_appointment(request, token):
    new_status = request.query_params.get('status', 'confirmed')
    if new_status not in ['confirmed', 'cancelled']:
        return Response({'detail': 'Invalid status.'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        appointment = Appointment.objects.select_related('business', 'client').get(confirmation_token=token)
    except Appointment.DoesNotExist:
        return Response({'detail': 'Link not found.'}, status=status.HTTP_404_NOT_FOUND)
    appointment.status = new_status
    appointment.save(update_fields=['status'])
    ClientTimelineEvent.objects.create(
        business=appointment.business,
        client=appointment.client,
        appointment=appointment,
        kind='appointment_status',
        title='Confirmation link response',
        detail=appointment.get_status_display(),
    )
    return Response({'status': appointment.status, 'message': 'Appointment updated.'})


@api_view(['GET'])
@permission_classes([AllowAny])
def plans(request):
    return Response(PlanSerializer(Plan.objects.filter(active=True), many=True).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def billing_checkout(request):
    business_id = request.query_params.get('business') or request.data.get('business')
    provider = request.data.get('provider', 'mock')
    plan_code = request.data.get('plan', 'starter')
    allowed = Business.objects.all() if request.user.is_staff else Business.objects.filter(team__user=request.user, team__active=True).distinct()
    try:
        business = allowed.get(pk=business_id)
    except Business.DoesNotExist:
        return Response({'detail': 'Business not found.'}, status=status.HTTP_404_NOT_FOUND)
    if not request.user.is_staff:
        member = business.team.filter(user=request.user, active=True).first()
        if not member:
            member = business.team.filter(email=request.user.email or request.user.username, active=True).first()
        if not member or member.role != 'owner':
            return Response({'detail': 'This profile cannot manage subscriptions.'}, status=status.HTTP_403_FORBIDDEN)
    plan = Plan.objects.filter(code=plan_code, active=True).first()
    if not plan:
        return Response({'detail': 'Plan not found.'}, status=status.HTTP_404_NOT_FOUND)
    subscription, _ = Subscription.objects.update_or_create(
        business=business,
        defaults={
            'plan': plan,
            'provider': provider,
            'status': 'trialing' if provider == 'mock' else 'past_due',
            'external_reference': f'{provider}:{business.id}:{plan.code}',
        },
    )
    return Response({
        'subscription': SubscriptionSerializer(subscription).data,
        'checkout_url': f'https://billing.mock.local/{provider}/{business.id}/{plan.code}',
        'mock': True,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def internal_support(request):
    if not request.user.is_staff:
        return Response({'detail': 'Internal support access only.'}, status=status.HTTP_403_FORBIDDEN)
    businesses = Business.objects.select_related('subscription__plan').all()
    return Response([
        {
            'id': business.id,
            'name': business.name,
            'plan': getattr(getattr(business, 'subscription', None), 'plan', None).name if hasattr(business, 'subscription') else '',
            'subscription_status': getattr(getattr(business, 'subscription', None), 'status', ''),
            'team_count': business.team.count(),
            'clients_count': business.clients.count(),
            'appointments_count': business.appointments.count(),
        }
        for business in businesses
    ])
