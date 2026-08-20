from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import serializers
from rest_framework.authtoken.models import Token

from salon.models import Business, Plan, Subscription
from salon.serializers import BusinessSerializer
from .models import TeamMember

User = get_user_model()


class TeamMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamMember
        fields = ['id', 'business', 'user', 'name', 'email', 'role', 'active']
        read_only_fields = ['business', 'user']


class AuthResponseSerializer(serializers.Serializer):
    token = serializers.CharField()
    user = serializers.DictField()
    businesses = BusinessSerializer(many=True)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs['email'], password=attrs['password'])
        if not user:
            raise serializers.ValidationError('Invalid email or password.')
        attrs['user'] = user
        return attrs

    def save(self, **kwargs):
        return auth_payload(self.validated_data['user'])


class RegisterBusinessSerializer(serializers.Serializer):
    owner_name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)
    business_name = serializers.CharField(max_length=140)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    address = serializers.CharField(max_length=220, required=False, allow_blank=True)
    plan = serializers.CharField(required=False, default='starter')

    def validate_email(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('User already registered.')
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['email'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['owner_name'],
        )
        business = Business.objects.create(
            name=validated_data['business_name'],
            phone=validated_data.get('phone', ''),
            address=validated_data.get('address', ''),
            public_slug=unique_slug(validated_data['business_name']),
        )
        TeamMember.objects.create(
            business=business,
            user=user,
            name=validated_data['owner_name'],
            email=validated_data['email'],
            role='owner',
        )
        plan = Plan.objects.filter(code=validated_data.get('plan', 'starter'), active=True).first() or Plan.objects.filter(active=True).first()
        if plan:
            Subscription.objects.create(
                business=business,
                plan=plan,
                provider='mock',
                status='trialing',
                current_period_end=timezone.localdate() + timedelta(days=14),
            )
        return auth_payload(user)


def auth_payload(user):
    token, _ = Token.objects.get_or_create(user=user)
    businesses = Business.objects.filter(team__user=user, team__active=True).distinct()
    if user.is_staff:
        businesses = Business.objects.all()
    return {
        'token': token.key,
        'user': {'id': user.id, 'email': user.email or user.username, 'name': user.get_full_name() or user.username, 'is_staff': user.is_staff},
        'businesses': BusinessSerializer(businesses, many=True, context={'user': user}).data,
    }


def unique_slug(name):
    base_slug = slugify(name)[:70] or 'business'
    slug = base_slug
    suffix = 2
    while Business.objects.filter(public_slug=slug).exists():
        slug = f'{base_slug}-{suffix}'
        suffix += 1
    return slug
