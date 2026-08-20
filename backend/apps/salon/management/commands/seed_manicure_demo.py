from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from appointments.models import Appointment, ClientTimelineEvent
from clients.models import Client
from employees.models import Professional
from message_templates.models import MessageLog, MessageTemplate
from payment.models import CashClosing, Expense, Payment
from payment.serializers import calculate_cash_closing
from salon.models import Business, BusinessAvailabilityBlock, Plan, Subscription
from services.models import Service
from users.models import TeamMember

User = get_user_model()


class Command(BaseCommand):
    help = 'Creates a demo dataset for a manicure and pedicure studio.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset-demo',
            action='store_true',
            help='Remove manicure demo business data before recreating it.',
        )

    def handle(self, *args, **options):
        if options['reset_demo']:
            self._reset_business()

        plan = self._plan()
        business = self._business(plan)
        owner = self._user('nails@salon.local', 'Nails', is_staff=False)
        reception = self._user('schedule.nails@salon.local', 'Schedule', is_staff=False)
        professional_user = self._user('manicure@salon.local', 'Duda', is_staff=False)
        self._team(business, owner, reception, professional_user)
        professionals = self._professionals(business)
        services = self._services(business)
        clients = self._clients(business)
        self._blocks(business, professionals)
        templates = self._templates(business)
        appointments = self._appointments(business, clients, professionals, services)
        self._timeline(appointments)
        self._payments(appointments)
        self._expenses(business)
        self._cash_closings(business)
        self._message_logs(appointments, templates)

        self.stdout.write(self.style.SUCCESS('Manicure demo data ready.'))
        self.stdout.write('Login: nails@salon.local / admin123')
        self.stdout.write('Reception: schedule.nails@salon.local / admin123')
        self.stdout.write(f'Public link: /agendar/{business.public_slug}')

    def _reset_business(self):
        business = Business.objects.filter(name='SalonXYZ').first()
        if not business:
            return

        Payment.objects.filter(business=business).delete()
        MessageLog.objects.filter(business=business).delete()
        ClientTimelineEvent.objects.filter(business=business).delete()
        Appointment.objects.filter(business=business).delete()
        CashClosing.objects.filter(business=business).delete()
        Expense.objects.filter(business=business).delete()
        BusinessAvailabilityBlock.objects.filter(business=business).delete()
        MessageTemplate.objects.filter(business=business).delete()
        TeamMember.objects.filter(business=business).delete()
        Subscription.objects.filter(business=business).delete()
        Client.objects.filter(business=business).delete()
        Professional.objects.filter(business=business).delete()
        Service.objects.filter(business=business).delete()
        business.delete()

    def _plan(self):
        plan, _ = Plan.objects.update_or_create(
            code='starter',
            defaults={
                'name': 'Starter',
                'monthly_price': Decimal('79.00'),
                'max_team': 3,
                'max_clients': 200,
                'max_appointments_per_month': 500,
            },
        )
        return plan

    def _business(self, plan):
        business, _ = Business.objects.get_or_create(
            name='SalonXYZ',
            defaults={
                'phone': '11970001111',
                'address': 'Av. Primavera, 45 - Vila Mariana',
                'public_slug': 'salonxyz',
            },
        )
        updates = {}
        if business.name != 'SalonXYZ':
            updates['name'] = 'SalonXYZ'
        if not business.public_slug:
            updates['public_slug'] = 'salonxyz'
        if updates:
            for field, value in updates.items():
                setattr(business, field, value)
            business.save(update_fields=list(updates))
        Subscription.objects.update_or_create(
            business=business,
            defaults={
                'plan': plan,
                'provider': 'mock',
                'status': 'trialing',
                'current_period_end': timezone.localdate() + timedelta(days=14),
            },
        )
        return business

    def _user(self, email, first_name, is_staff):
        user, _ = User.objects.get_or_create(username=email, defaults={'email': email})
        user.email = email
        user.first_name = first_name
        user.is_staff = is_staff
        user.set_password('admin123')
        user.save()
        return user

    def _team(self, business, owner, reception, professional_user):
        members = [
            (owner, 'Duda Owner', 'nails@salon.local', 'owner'),
            (reception, 'Lari Schedule', 'schedule.nails@salon.local', 'reception'),
            (professional_user, 'Duda Martins', 'manicure@salon.local', 'professional'),
        ]
        for user, name, email, role in members:
            member, _ = TeamMember.objects.get_or_create(
                business=business,
                email=email,
                defaults={'user': user, 'name': name, 'role': role},
            )
            member.user = user
            member.name = name
            member.role = role
            member.active = True
            member.save()

    def _professionals(self, business):
        data = [
            ('Duda Martins', '11970002222', 'Gel extensions and nail strengthening', '35.00'),
            ('Lari Araujo', '11970003333', 'Traditional manicure and nail art', '30.00'),
            ('Pri Santos', '11970004444', 'Pedicure, foot spa, and gel polish', '32.00'),
        ]
        return {
            name: Professional.objects.update_or_create(
                business=business,
                name=name,
                defaults={
                    'phone': phone,
                    'specialty': specialty,
                    'commission_rate': Decimal(commission),
                    'active': True,
                },
            )[0]
            for name, phone, specialty, commission in data
        }

    def _services(self, business):
        data = [
            ('Traditional manicure', 45, '38.00'),
            ('Traditional pedicure', 50, '42.00'),
            ('Manicure and pedicure', 90, '75.00'),
            ('Gel polish', 60, '85.00'),
            ('Gel extensions', 150, '180.00'),
            ('Extension maintenance', 120, '130.00'),
            ('Simple nail art', 30, '25.00'),
            ('Foot spa', 60, '95.00'),
            ('Nail strengthening', 70, '110.00'),
        ]
        return {
            name: Service.objects.update_or_create(
                business=business,
                name=name,
                defaults={'duration_minutes': duration, 'price': Decimal(price), 'active': True},
            )[0]
            for name, duration, price in data
        }

    def _clients(self, business):
        data = [
            ('Aline Ribeiro', '11971000001', 'Always asks for French tips.'),
            ('Bruna Lopes', '11971000002', 'Prefers gel polish.'),
            ('Cecilia Ramos', '11971000003', 'Biweekly client.'),
            ('Daniela Prado', '11971000004', 'Likes subtle nail art.'),
            ('Elaine Castro', '11971000005', 'Sensitive cuticles.'),
            ('Fabiana Mota', '11971000006', 'Monthly extensions.'),
            ('Giovana Reis', '11971000007', 'Pays by card.'),
            ('Helena Duarte', '11971000008', 'Prefers early times.'),
            ('Isabela Moraes', '11971000009', 'Recurring foot spa.'),
            ('Larissa Campos', '11971000010', 'Came from referral.'),
        ]
        return {
            name: Client.objects.update_or_create(
                business=business,
                phone=phone,
                defaults={'name': name, 'notes': notes},
            )[0]
            for name, phone, notes in data
        }

    def _blocks(self, business, professionals):
        today = timezone.localdate()
        blocks = [
            (
                'Workstation sanitizing',
                None,
                'time_off',
                self._aware(today, time(4, 0)),
                self._aware(today, time(5, 0)),
                True,
            ),
            (
                'Supplies purchase',
                professionals['Duda Martins'],
                'time_off',
                self._aware(today + timedelta(days=3), time(10, 0)),
                self._aware(today + timedelta(days=3), time(12, 0)),
                False,
            ),
        ]
        for title, professional, block_type, starts_at, ends_at, repeats_weekly in blocks:
            BusinessAvailabilityBlock.objects.update_or_create(
                business=business,
                title=title,
                defaults={
                    'professional': professional,
                    'block_type': block_type,
                    'starts_at': starts_at,
                    'ends_at': ends_at,
                    'repeats_weekly': repeats_weekly,
                    'active': True,
                },
            )

    def _templates(self, business):
        templates = {
            'confirmation': 'Hi {client}, your {service} appointment with {professional} is booked for {date} at {time}. Confirm here: {confirmation_link}',
            'reminder': 'Hi {client}, friendly reminder: tomorrow you have {service} at {time}.',
            'reschedule': 'Hi {client}, we need to adjust your {service} appointment. To cancel, use {cancel_link}.',
            'aftercare': 'Hi {client}, thanks for visiting! Avoid strong products for the next few hours to preserve the polish.',
        }
        labels = dict(MessageTemplate.KIND_CHOICES)
        return {
            kind: MessageTemplate.objects.update_or_create(
                business=business,
                kind=kind,
                defaults={'title': labels[kind], 'body': body},
            )[0]
            for kind, body in templates.items()
        }

    def _appointments(self, business, clients, professionals, services):
        today = timezone.localdate()
        rows = [
            (-4, 'Lari Araujo', 'Aline Ribeiro', ['Traditional manicure', 'Simple nail art'], time(9, 0), 'completed', 'paid', ''),
            (-3, 'Pri Santos', 'Isabela Moraes', ['Foot spa'], time(10, 0), 'completed', 'paid', ''),
            (-2, 'Duda Martins', 'Fabiana Mota', ['Extension maintenance'], time(17, 0), 'completed', 'paid', ''),
            (-1, 'Lari Araujo', 'Daniela Prado', ['Gel polish'], time(10, 0), 'completed', 'paid', ''),
            (0, 'Pri Santos', 'Elaine Castro', ['Traditional pedicure'], time(9, 0), 'confirmed', 'pending', 'Careful with cuticles.'),
            (0, 'Lari Araujo', 'Bruna Lopes', ['Traditional manicure'], time(10, 30), 'scheduled', 'pending', ''),
            (0, 'Duda Martins', 'Cecilia Ramos', ['Nail strengthening'], time(17, 0), 'confirmed', 'partial', 'Deposit paid.'),
            (1, 'Pri Santos', 'Giovana Reis', ['Manicure and pedicure'], time(9, 0), 'scheduled', 'pending', ''),
            (1, 'Lari Araujo', 'Larissa Campos', ['Simple nail art', 'Traditional manicure'], time(17, 0), 'scheduled', 'pending', ''),
            (2, 'Duda Martins', 'Fabiana Mota', ['Gel extensions'], time(17, 0), 'scheduled', 'pending', ''),
            (4, 'Pri Santos', 'Helena Duarte', ['Foot spa'], time(9, 0), 'scheduled', 'pending', ''),
            (5, 'Lari Araujo', 'Aline Ribeiro', ['Gel polish'], time(10, 0), 'scheduled', 'pending', ''),
        ]
        appointments = []
        for day_offset, professional_name, client_name, service_names, starts, status, payment_status, notes in rows:
            selected_services = [services[name] for name in service_names]
            appointments.append(
                self._appointment(
                    business,
                    clients[client_name],
                    professionals[professional_name],
                    selected_services,
                    self._aware(today + timedelta(days=day_offset), starts),
                    status,
                    payment_status,
                    notes,
                )
            )
        return appointments

    def _appointment(self, business, client, professional, services, starts_at, status, payment_status, notes):
        duration = sum(service.duration_minutes for service in services)
        appointment, _ = Appointment.objects.update_or_create(
            business=business,
            professional=professional,
            starts_at=starts_at,
            defaults={
                'client': client,
                'service': services[0],
                'ends_at': starts_at + timedelta(minutes=duration),
                'status': status,
                'payment_status': payment_status,
                'notes': notes,
            },
        )
        appointment.services.set(services)
        return appointment

    def _timeline(self, appointments):
        for appointment in appointments:
            ClientTimelineEvent.objects.update_or_create(
                business=appointment.business,
                client=appointment.client,
                appointment=appointment,
                kind='appointment_created',
                title='Appointment registered',
                defaults={'detail': f'{appointment.service} with {appointment.professional}'},
            )
            if appointment.status == 'completed':
                ClientTimelineEvent.objects.update_or_create(
                    business=appointment.business,
                    client=appointment.client,
                    appointment=appointment,
                    kind='appointment_status',
                    title='Appointment completed',
                    defaults={'detail': 'Client served in demo data.'},
                )

    def _payments(self, appointments):
        methods = ['pix', 'card', 'cash', 'pix']
        paid = [appointment for appointment in appointments if appointment.payment_status == 'paid']
        for index, appointment in enumerate(paid):
            amount = sum(service.price for service in appointment.services.all()) or appointment.service.price
            Payment.objects.update_or_create(
                business=appointment.business,
                appointment=appointment,
                defaults={
                    'amount': amount,
                    'method': methods[index % len(methods)],
                    'paid_at': appointment.ends_at + timedelta(minutes=5),
                    'notes': 'Manicure demo payment',
                },
            )
            ClientTimelineEvent.objects.update_or_create(
                business=appointment.business,
                client=appointment.client,
                appointment=appointment,
                kind='payment',
                title='Payment registered',
                defaults={'detail': f'Paid amount: R$ {amount}'},
            )

    def _expenses(self, business):
        today = timezone.localdate()
        rows = [
            (-5, 'supplies', 'New collection nail polishes', '320.00'),
            (-3, 'supplies', 'Files, pliers, and disposables', '145.00'),
            (-1, 'maintenance', 'Sterilization and booth maintenance', '90.00'),
            (0, 'marketing', 'Sponsored nail art posts', '70.00'),
        ]
        for day_offset, category, description, amount in rows:
            spent_at = self._aware(today + timedelta(days=day_offset), time(18, 0))
            Expense.objects.update_or_create(
                business=business,
                description=description,
                spent_at=spent_at,
                defaults={'category': category, 'amount': Decimal(amount), 'notes': 'Demo expense manicure'},
            )

    def _cash_closings(self, business):
        today = timezone.localdate()
        for day_offset in range(-4, 1):
            date = today + timedelta(days=day_offset)
            totals = calculate_cash_closing(business, date)
            CashClosing.objects.update_or_create(
                business=business,
                date=date,
                defaults={
                    'opening_amount': Decimal('80.00'),
                    'cash_total': totals['cash_total'],
                    'pix_total': totals['pix_total'],
                    'card_total': totals['card_total'],
                    'other_total': totals['other_total'],
                    'expense_total': totals['expense_total'],
                    'gross_total': totals['gross_total'],
                    'net_total': totals['net_total'],
                    'notes': 'Manicure demo closing.',
                },
            )

    def _message_logs(self, appointments, templates):
        for appointment in appointments[:6]:
            starts = timezone.localtime(appointment.starts_at)
            body = templates['confirmation'].body
            body = body.replace('{client}', appointment.client.name)
            body = body.replace('{service}', appointment.service.name)
            body = body.replace('{professional}', appointment.professional.name)
            body = body.replace('{date}', starts.strftime('%d/%m/%Y'))
            body = body.replace('{time}', starts.strftime('%H:%M'))
            body = body.replace('{confirmation_link}', f'/api/public/confirm/{appointment.confirmation_token}/')
            MessageLog.objects.update_or_create(
                business=appointment.business,
                client=appointment.client,
                appointment=appointment,
                template=templates['confirmation'],
                channel='whatsapp',
                recipient=appointment.client.phone,
                defaults={
                    'status': 'simulated',
                    'subject': 'Appointment confirmation',
                    'body': body,
                    'provider_payload': {'mock': True, 'seed': 'manicure'},
                },
            )
            ClientTimelineEvent.objects.update_or_create(
                business=appointment.business,
                client=appointment.client,
                appointment=appointment,
                kind='message',
                title='Mock message sent',
                defaults={'detail': 'Confirmation sent via WhatsApp mock.'},
            )

    def _aware(self, date, hour):
        return timezone.make_aware(datetime.combine(date, hour))
