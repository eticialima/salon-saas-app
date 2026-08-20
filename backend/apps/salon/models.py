from django.db import models


class Business(models.Model):
    name = models.CharField(max_length=140)
    phone = models.CharField(max_length=32, blank=True)
    address = models.CharField(max_length=220, blank=True)
    public_slug = models.SlugField(max_length=80, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Plan(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_team = models.PositiveIntegerField(default=3)
    max_clients = models.PositiveIntegerField(default=200)
    max_appointments_per_month = models.PositiveIntegerField(default=500)
    supports_mock_billing = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['monthly_price', 'name']

    def __str__(self) -> str:
        return self.name


class Subscription(models.Model):
    PROVIDER_CHOICES = [
        ('mock', 'Mock'),
        ('mercado_pago', 'Mercado Pago'),
        ('stripe', 'Stripe'),
    ]
    STATUS_CHOICES = [
        ('trialing', 'Trialing'),
        ('active', 'Active'),
        ('past_due', 'Past due'),
        ('cancelled', 'Cancelled'),
    ]

    business = models.OneToOneField(Business, related_name='subscription', on_delete=models.CASCADE)
    plan = models.ForeignKey(Plan, related_name='subscriptions', on_delete=models.PROTECT)
    provider = models.CharField(max_length=24, choices=PROVIDER_CHOICES, default='mock')
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='trialing')
    external_reference = models.CharField(max_length=160, blank=True)
    current_period_end = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['business__name']

    def __str__(self) -> str:
        return f'{self.business} - {self.plan}'


class BusinessAvailabilityBlock(models.Model):
    BLOCK_CHOICES = [
        ('time_off', 'Block'),
        ('holiday', 'Holiday'),
        ('lunch', 'Lunch'),
    ]

    business = models.ForeignKey(Business, related_name='availability_blocks', on_delete=models.CASCADE)
    professional = models.ForeignKey(
        'employees.Professional',
        related_name='availability_blocks',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=120)
    block_type = models.CharField(max_length=24, choices=BLOCK_CHOICES, default='time_off')
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    repeats_weekly = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['starts_at']

    def __str__(self) -> str:
        return self.title
