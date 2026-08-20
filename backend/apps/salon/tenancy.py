from django.utils import timezone
from rest_framework.exceptions import NotAuthenticated, NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated

from .models import Business


OWNER_ROLES = ['owner']
OPERATIONS_ROLES = ['owner', 'reception']
READ_ROLES = ['owner', 'reception', 'professional']


class BusinessScopedMixin:
    business_header = 'HTTP_X_BUSINESS_ID'
    permission_denied_message = 'Business access denied.'
    permission_classes = [IsAuthenticated]
    read_roles = READ_ROLES
    write_roles = OPERATIONS_ROLES

    def allowed_businesses(self):
        user = self.request.user
        if not user or not user.is_authenticated:
            raise NotAuthenticated('Autenticacao obrigatoria.')
        if user.is_staff:
            return Business.objects.all()
        return Business.objects.filter(team__user=user, team__active=True).distinct()

    def get_business(self):
        business_id = self.request.META.get(self.business_header) or self.request.query_params.get('business')
        businesses = self.allowed_businesses()
        if business_id:
            try:
                return businesses.get(pk=business_id)
            except Business.DoesNotExist as exc:
                raise NotFound('Business not found.') from exc
        business = businesses.order_by('id').first()
        if not business:
            raise NotFound('No business registered.')
        return business

    def get_business_role(self, business=None):
        user = self.request.user
        if user.is_staff:
            return 'staff'
        business = business or self.get_business()
        member = business.team.filter(user=user, active=True).first()
        if not member:
            member = business.team.filter(email=user.email or user.username, active=True).first()
        if not member:
            raise PermissionDenied(self.permission_denied_message)
        return member.role

    def require_business_role(self, roles, business=None):
        role = self.get_business_role(business)
        if role == 'staff' or role in roles:
            return role
        raise PermissionDenied('This profile cannot perform this action.')

    def get_queryset(self):
        business = self.get_business()
        self.require_business_role(self.read_roles, business)
        return self.queryset.filter(business=business)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['business'] = self.get_business()
        return context

    def create(self, request, *args, **kwargs):
        self.require_business_role(self.write_roles)
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        self.require_business_role(self.write_roles)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        self.require_business_role(self.write_roles)
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        self.require_business_role(self.write_roles)
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        self.require_business_role(self.write_roles)
        self.enforce_plan_limit(serializer.Meta.model)
        serializer.save(business=self.get_business())

    def perform_update(self, serializer):
        self.require_business_role(self.write_roles)
        serializer.save()

    def perform_destroy(self, instance):
        self.require_business_role(self.write_roles, instance.business)
        instance.delete()

    def enforce_plan_limit(self, model):
        business = self.get_business()
        subscription = getattr(business, 'subscription', None)
        if not subscription:
            return
        plan = subscription.plan
        model_name = model.__name__
        if model_name == 'TeamMember' and business.team.count() >= plan.max_team:
            raise PermissionDenied('Team limit reached for this plan.')
        if model_name == 'Client' and business.clients.count() >= plan.max_clients:
            raise PermissionDenied('Client limit reached for this plan.')
        if model_name == 'Appointment':
            month_count = business.appointments.filter(
                starts_at__year=timezone.localdate().year,
                starts_at__month=timezone.localdate().month,
            ).count()
            if month_count >= plan.max_appointments_per_month:
                raise PermissionDenied('Monthly appointment limit reached for this plan.')
