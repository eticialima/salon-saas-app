import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('appointments', '0004_appointment_confirmation_token'),
        ('clients', '0001_initial'),
        ('message_templates', '0001_initial'),
        ('salon', '0002_business_public_slug_businessavailabilityblock'),
    ]

    operations = [
        migrations.CreateModel(
            name='MessageLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('channel', models.CharField(choices=[('whatsapp', 'WhatsApp'), ('email', 'E-mail'), ('sms', 'SMS'), ('manual', 'Manual')], default='whatsapp', max_length=24)),
                ('status', models.CharField(choices=[('draft', 'Rascunho'), ('simulated', 'Simulado'), ('sent', 'Enviado'), ('failed', 'Falhou')], default='simulated', max_length=24)),
                ('recipient', models.CharField(max_length=160)),
                ('subject', models.CharField(blank=True, max_length=160)),
                ('body', models.TextField()),
                ('provider_payload', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('appointment', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='message_logs', to='appointments.appointment')),
                ('business', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='message_logs', to='salon.business')),
                ('client', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='message_logs', to='clients.client')),
                ('template', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='message_logs', to='message_templates.messagetemplate')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
