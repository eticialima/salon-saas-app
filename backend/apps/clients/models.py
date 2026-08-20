from django.db import models

from salon.models import Business


class Client(models.Model):
    business = models.ForeignKey(Business, related_name='clients', on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=32)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('business', 'phone')

    def __str__(self) -> str:
        return self.name
