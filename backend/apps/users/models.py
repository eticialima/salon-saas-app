from django.db import models
from django.contrib.auth import get_user_model

from salon.models import Business

User = get_user_model()


class TeamMember(models.Model):
    ROLE_CHOICES = [
        ('owner', 'Owner/Admin'),
        ('reception', 'Reception'),
        ('professional', 'Professional'),
    ]

    business = models.ForeignKey(Business, related_name='team', on_delete=models.CASCADE)
    user = models.ForeignKey(User, related_name='team_memberships', on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    role = models.CharField(max_length=24, choices=ROLE_CHOICES, default='professional')
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        unique_together = ('business', 'email')

    def __str__(self) -> str:
        return self.name
