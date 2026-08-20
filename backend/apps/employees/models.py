from django.db import models

from salon.models import Business


class Professional(models.Model):
    business = models.ForeignKey(Business, related_name='professionals', on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=32, blank=True)
    specialty = models.CharField(max_length=120, blank=True)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name
