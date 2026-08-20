import uuid

from django.db import migrations, models


def populate_confirmation_tokens(apps, schema_editor):
    Appointment = apps.get_model('appointments', 'Appointment')
    for appointment in Appointment.objects.all():
        appointment.confirmation_token = uuid.uuid4()
        appointment.save(update_fields=['confirmation_token'])


class Migration(migrations.Migration):

    dependencies = [
        ('appointments', '0003_appointment_payment_status_appointment_services'),
    ]

    operations = [
        migrations.AddField(
            model_name='appointment',
            name='confirmation_token',
            field=models.UUIDField(default=uuid.uuid4, editable=False, null=True),
        ),
        migrations.RunPython(populate_confirmation_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='appointment',
            name='confirmation_token',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
