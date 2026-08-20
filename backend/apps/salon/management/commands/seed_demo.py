from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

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
    help = 'Creates a rich and idempotent demo dataset for development.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset-demo',
            action='store_true',
            help='Remove demo business data before recreating the fake dataset.',
        )

    def handle(self, *args, **options):
        if options['reset_demo']:
            self._reset_demo_business()

        plans = self._plans()
        business = self._business(plans['starter'])
        users = self._users()
        self._team(business, users)
        professionals = self._professionals(business)
        services = self._services(business)
        clients = self._clients(business)
        self._availability_blocks(business, professionals)
        templates = self._templates(business)
        appointments = self._appointments(business, clients, professionals, services)
        self._timeline_events(business, appointments)
        self._payments(business, appointments)
        self._expenses(business)
        self._cash_closings(business)
        self._message_logs(business, appointments, templates)

        self.stdout.write(self.style.SUCCESS('Demo data ready.'))
        self.stdout.write('Login: admin@salon.local / admin123')
        self.stdout.write('Reception: reception@salon.local / admin123')
        self.stdout.write(f'Public link: /agendar/{business.public_slug}')

    def _reset_demo_business(self):
        business = Business.objects.filter(name='SalonABC').first()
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

    def _plans(self):
        starter, _ = Plan.objects.update_or_create(
            code='starter',
            defaults={
                'name': 'Starter',
                'monthly_price': Decimal('79.00'),
                'max_team': 3,
                'max_clients': 200,
                'max_appointments_per_month': 500,
            },
        )
        pro, _ = Plan.objects.update_or_create(
            code='pro',
            defaults={
                'name': 'Pro',
                'monthly_price': Decimal('149.00'),
                'max_team': 10,
                'max_clients': 2000,
                'max_appointments_per_month': 3000,
            },
        )
        premium, _ = Plan.objects.update_or_create(
            code='premium',
            defaults={
                'name': 'Premium',
                'monthly_price': Decimal('249.00'),
                'max_team': 30,
                'max_clients': 8000,
                'max_appointments_per_month': 10000,
            },
        )
        return {'starter': starter, 'pro': pro, 'premium': premium}

    def _business(self, plan):
        business, _ = Business.objects.get_or_create(
            name='SalonABC',
            defaults={
                'phone': '11999990000',
                'address': 'Rua das Flores, 120 - Centro',
                'public_slug': 'salonabc',
            },
        )
        updates = {}
        if business.name != 'SalonABC':
            updates['name'] = 'SalonABC'
        if not business.public_slug:
            updates['public_slug'] = 'salonabc'
        if not business.phone:
            updates['phone'] = '11999990000'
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

    def _users(self):
        return {
            'admin': self._user('admin@salon.local', 'Leticia', is_staff=False),
            'reception': self._user('reception@salon.local', 'Reception', is_staff=False),
            'professional': self._user('professional@salon.local', 'Ana', is_staff=False),
            'support': self._user('support@salon.local', 'Support', is_staff=True),
        }

    def _user(self, email, first_name, is_staff):
        user, _ = User.objects.get_or_create(username=email, defaults={'email': email})
        user.email = email
        user.first_name = first_name
        user.is_staff = is_staff
        user.set_password('admin123')
        user.save()
        return user

    def _team(self, business, users):
        team = [
            (users['admin'], 'Leticia Admin', 'admin@salon.local', 'owner'),
            (users['reception'], 'Camila Reception', 'reception@salon.local', 'reception'),
            (users['professional'], 'Ana Souza', 'professional@salon.local', 'professional'),
        ]
        for user, name, email, role in team:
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
            ('Ana Souza', '11988887777', 'Feminine cuts and blowouts', Decimal('35.00')),
            ('Bruno Lima', '11977776666', "Beard, fade, and men's hair", Decimal('40.00')),
            ('Carla Mendes', '11966665555', 'Coloring and highlights', Decimal('38.00')),
            ('Diego Santos', '11955556666', 'Manicure, pedicure, and foot spa', Decimal('30.00')),
        ]
        return {
            name: Professional.objects.update_or_create(
                business=business,
                name=name,
                defaults={
                    'phone': phone,
                    'specialty': specialty,
                    'commission_rate': commission,
                    'active': True,
                },
            )[0]
            for name, phone, specialty, commission in data
        }

    def _services(self, business):
        data = [
            ("Women's haircut", 45, '75.00'),
            ("Men's haircut", 35, '55.00'),
            ('Beard', 30, '40.00'),
            ('Blowout', 60, '95.00'),
            ('Hydration', 50, '110.00'),
            ('Coloring', 120, '260.00'),
            ('Manicure', 45, '45.00'),
            ('Pedicure', 45, '50.00'),
            ('Eyebrows', 25, '35.00'),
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
            ('Maria Fernanda', '11955554444', 'Prefers late afternoon times.'),
            ('Joao Pereira', '11944443333', 'Recurring client every 20 days.'),
            ('Bianca Alves', '11933332222', 'Likes smooth blowout finishing.'),
            ('Renata Costa', '11922221111', 'Allergic to products with ammonia.'),
            ('Fernanda Lima', '11911110000', 'Usually pays with Pix.'),
            ('Patricia Rocha', '11899998888', 'Prefers Ana when available.'),
            ('Lucas Martins', '11888887777', 'Haircut and beard together.'),
            ('Camila Nunes', '11877776666', 'Interested in a monthly package.'),
            ('Marina Teixeira', '11866665555', 'First visit from Instagram.'),
            ('Rafael Gomes', '11855554444', 'Always confirm by WhatsApp.'),
            ('Juliana Prado', '11844443333', 'Follow-up for hydration.'),
            ('Andre Oliveira', '11833332222', 'Quick lunchtime appointment.'),
        ]
        return {
            name: Client.objects.update_or_create(
                business=business,
                phone=phone,
                defaults={'name': name, 'notes': notes},
            )[0]
            for name, phone, notes in data
        }

    def _availability_blocks(self, business, professionals):
        today = timezone.localdate()
        blocks = [
            ('Team lunch', None, 'lunch', self._aware(today, time(12, 0)), self._aware(today, time(13, 0)), True),
            (
                'Ana time off',
                professionals['Ana Souza'],
                'time_off',
                self._aware(today + timedelta(days=2), time(14, 0)),
                self._aware(today + timedelta(days=2), time(18, 0)),
                False,
            ),
            (
                'Local holiday',
                None,
                'holiday',
                self._aware(today + timedelta(days=7), time(0, 0)),
                self._aware(today + timedelta(days=7), time(23, 59)),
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
            'confirmation': 'Hi {client}, confirming your {service} appointment with {professional} on {date} at {time}. Confirm here: {confirmation_link}',
            'reminder': 'Hi {client}, reminder for your {service} appointment tomorrow at {time}. See you then!',
            'reschedule': 'Hi {client}, we need to reschedule your {service} appointment. To cancel it, use {cancel_link}.',
            'aftercare': 'Hi {client}, thanks for visiting! How was your {service} appointment?',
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
        schedule = [
            (-5, 'Ana Souza', 'Maria Fernanda', ['Blowout'], time(9, 0), 'completed', 'paid', 'Client praised the finish.'),
            (-5, 'Bruno Lima', 'Lucas Martins', ["Men's haircut", 'Beard'], time(10, 0), 'completed', 'paid', ''),
            (-4, 'Carla Mendes', 'Renata Costa', ['Coloring'], time(14, 0), 'completed', 'paid', 'Use ammonia-free product.'),
            (-3, 'Diego Santos', 'Camila Nunes', ['Manicure', 'Pedicure'], time(9, 30), 'completed', 'paid', ''),
            (-2, 'Ana Souza', 'Bianca Alves', ['Hydration', 'Blowout'], time(15, 0), 'completed', 'paid', ''),
            (-1, 'Bruno Lima', 'Rafael Gomes', ["Men's haircut"], time(11, 0), 'missed', 'pending', 'No-show.'),
            (0, 'Ana Souza', 'Patricia Rocha', ["Women's haircut"], time(10, 0), 'confirmed', 'pending', ''),
            (0, 'Bruno Lima', 'Joao Pereira', ['Beard'], time(11, 0), 'scheduled', 'pending', ''),
            (0, 'Carla Mendes', 'Marina Teixeira', ['Eyebrows'], time(16, 30), 'confirmed', 'partial', 'Deposit paid at reception.'),
            (1, 'Diego Santos', 'Juliana Prado', ['Manicure'], time(9, 0), 'scheduled', 'pending', ''),
            (1, 'Ana Souza', 'Fernanda Lima', ['Blowout'], time(16, 0), 'confirmed', 'pending', ''),
            (2, 'Bruno Lima', 'Andre Oliveira', ["Men's haircut", 'Beard'], time(10, 0), 'scheduled', 'pending', ''),
            (3, 'Carla Mendes', 'Renata Costa', ['Hydration'], time(14, 0), 'confirmed', 'pending', 'Post-coloring follow-up.'),
            (4, 'Ana Souza', 'Maria Fernanda', ["Women's haircut", 'Blowout'], time(9, 0), 'scheduled', 'pending', ''),
            (5, 'Diego Santos', 'Camila Nunes', ['Pedicure'], time(10, 30), 'scheduled', 'pending', ''),
            (6, 'Bruno Lima', 'Lucas Martins', ['Beard'], time(17, 0), 'scheduled', 'pending', ''),
            (8, 'Carla Mendes', 'Bianca Alves', ['Coloring'], time(13, 30), 'scheduled', 'pending', ''),
            (9, 'Ana Souza', 'Patricia Rocha', ['Hydration', 'Blowout'], time(15, 0), 'scheduled', 'pending', ''),
        ]
        appointments = []
        for day_offset, professional_name, client_name, service_names, start_time, status, payment_status, notes in schedule:
            starts_at = self._aware(today + timedelta(days=day_offset), start_time)
            selected_services = [services[name] for name in service_names]
            appointments.append(
                self._appointment(
                    business,
                    clients[client_name],
                    professionals[professional_name],
                    selected_services,
                    starts_at,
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

    def _timeline_events(self, business, appointments):
        for appointment in appointments:
            ClientTimelineEvent.objects.update_or_create(
                business=business,
                client=appointment.client,
                appointment=appointment,
                kind='appointment_created',
                title='Appointment registered',
                defaults={'detail': f'{appointment.service} with {appointment.professional}'},
            )
            if appointment.status in ['completed', 'missed', 'cancelled']:
                ClientTimelineEvent.objects.update_or_create(
                    business=business,
                    client=appointment.client,
                    appointment=appointment,
                    kind='appointment_status',
                    title=f'Status: {appointment.get_status_display()}',
                    defaults={'detail': appointment.notes},
                )

    def _payments(self, business, appointments):
        methods = ['pix', 'card', 'cash', 'pix', 'card']
        paid_appointments = [item for item in appointments if item.payment_status == 'paid']
        for index, appointment in enumerate(paid_appointments):
            amount = sum(service.price for service in appointment.services.all()) or appointment.service.price
            Payment.objects.update_or_create(
                business=business,
                appointment=appointment,
                defaults={
                    'amount': amount,
                    'method': methods[index % len(methods)],
                    'paid_at': appointment.ends_at + timedelta(minutes=5),
                    'notes': 'Demo payment',
                },
            )
            ClientTimelineEvent.objects.update_or_create(
                business=business,
                client=appointment.client,
                appointment=appointment,
                kind='payment',
                title='Payment registered',
                defaults={'detail': f'Paid amount: R$ {amount}'},
            )

    def _expenses(self, business):
        today = timezone.localdate()
        expenses = [
            (-6, 'supplies', 'Color supplies purchase', '420.00'),
            (-5, 'maintenance', 'Dryer maintenance', '180.00'),
            (-3, 'marketing', 'Instagram promotion', '95.00'),
            (-1, 'supplies', 'Nail polish restock', '160.00'),
            (0, 'other', 'Coffee and water for reception', '48.00'),
        ]
        for day_offset, category, description, amount in expenses:
            spent_at = self._aware(timezone.localdate() + timedelta(days=day_offset), time(18, 0))
            Expense.objects.update_or_create(
                business=business,
                description=description,
                spent_at=spent_at,
                defaults={'category': category, 'amount': Decimal(amount), 'notes': 'Demo expense'},
            )

    def _cash_closings(self, business):
        today = timezone.localdate()
        for day_offset in range(-5, 1):
            date = today + timedelta(days=day_offset)
            totals = calculate_cash_closing(business, date)
            CashClosing.objects.update_or_create(
                business=business,
                date=date,
                defaults={
                    'opening_amount': Decimal('100.00'),
                    'cash_total': totals['cash_total'],
                    'pix_total': totals['pix_total'],
                    'card_total': totals['card_total'],
                    'other_total': totals['other_total'],
                    'expense_total': totals['expense_total'],
                    'gross_total': totals['gross_total'],
                    'net_total': totals['net_total'],
                    'notes': 'Demo closing generated automatically.',
                },
            )

    def _message_logs(self, business, appointments, templates):
        for appointment in appointments[:8]:
            starts = timezone.localtime(appointment.starts_at)
            body = templates['confirmation'].body
            body = body.replace('{client}', appointment.client.name)
            body = body.replace('{service}', appointment.service.name)
            body = body.replace('{professional}', appointment.professional.name)
            body = body.replace('{date}', starts.strftime('%d/%m/%Y'))
            body = body.replace('{time}', starts.strftime('%H:%M'))
            body = body.replace('{confirmation_link}', f'/api/public/confirm/{appointment.confirmation_token}/')
            MessageLog.objects.update_or_create(
                business=business,
                client=appointment.client,
                appointment=appointment,
                template=templates['confirmation'],
                channel='whatsapp',
                recipient=appointment.client.phone,
                defaults={
                    'status': 'simulated',
                    'subject': 'Appointment confirmation',
                    'body': body,
                    'provider_payload': {'mock': True, 'seed': True},
                },
            )
            ClientTimelineEvent.objects.update_or_create(
                business=business,
                client=appointment.client,
                appointment=appointment,
                kind='message',
                title='Mock message sent',
                defaults={'detail': 'Confirmation template via WhatsApp mock.'},
            )

    def _aware(self, date, hour):
        return timezone.make_aware(datetime.combine(date, hour))
