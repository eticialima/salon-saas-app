from rest_framework import serializers
from django.utils.text import slugify

from .models import Business, BusinessAvailabilityBlock, Plan, Subscription


class BusinessSerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source='subscription.plan.name', read_only=True)
    subscription_status = serializers.CharField(source='subscription.status', read_only=True)
    user_role = serializers.SerializerMethodField()

    class Meta:
        model = Business
        fields = [
            'id',
            'name',
            'phone',
            'address',
            'public_slug',
            'plan_name',
            'subscription_status',
            'user_role',
            'created_at',
        ]
        read_only_fields = ['public_slug', 'created_at']

    def get_user_role(self, business):
        user = self.context.get('user') or getattr(self.context.get('request'), 'user', None)
        if not user or not user.is_authenticated:
            return ''
        if user.is_staff:
            return 'staff'
        member = business.team.filter(user=user, active=True).first()
        if not member:
            member = business.team.filter(email=user.email or user.username, active=True).first()
        return member.role if member else ''

    def create(self, validated_data):
        business = Business(**validated_data)
        base_slug = slugify(business.name)[:70] or 'business'
        slug = base_slug
        suffix = 2
        while Business.objects.filter(public_slug=slug).exists():
            slug = f'{base_slug}-{suffix}'
            suffix += 1
        business.public_slug = slug
        business.save()
        return business


class BusinessAvailabilityBlockSerializer(serializers.ModelSerializer):
    professional_name = serializers.CharField(source='professional.name', read_only=True)

    class Meta:
        model = BusinessAvailabilityBlock
        fields = [
            'id',
            'business',
            'professional',
            'professional_name',
            'title',
            'block_type',
            'starts_at',
            'ends_at',
            'repeats_weekly',
            'active',
        ]
        read_only_fields = ['business']

    def validate(self, attrs):
        business = self.context['business']
        professional = attrs.get('professional') or getattr(self.instance, 'professional', None)
        starts_at = attrs.get('starts_at') or getattr(self.instance, 'starts_at', None)
        ends_at = attrs.get('ends_at') or getattr(self.instance, 'ends_at', None)
        if starts_at and ends_at and ends_at <= starts_at:
            raise serializers.ValidationError({'ends_at': 'O fim precisa ser depois do inicio.'})
        if professional and professional.business_id != business.id:
            raise serializers.ValidationError({'professional': 'Professional belongs to another business.'})
        return attrs


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = ['id', 'code', 'name', 'monthly_price', 'max_team', 'max_clients', 'max_appointments_per_month']


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = ['id', 'business', 'plan', 'provider', 'status', 'external_reference', 'current_period_end', 'created_at']
