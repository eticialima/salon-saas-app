from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from clients.models import Client
from employees.models import Professional
from message_templates.models import MessageTemplate
from salon.models import Business, Plan, Subscription
from services.models import Service
from users.models import TeamMember

User = get_user_model()


class ApiSaasTests(APITestCase):
    def setUp(self):
        self.plan = Plan.objects.create(
            code='starter',
            name='Starter',
            monthly_price=Decimal('79.00'),
            max_team=2,
            max_clients=2,
            max_appointments_per_month=10,
        )
        self.user = User.objects.create_user(username='owner@example.com', email='owner@example.com', password='secret123')
        self.reception_user = User.objects.create_user(username='reception@example.com', email='reception@example.com', password='secret123')
        self.other_user = User.objects.create_user(username='other@example.com', email='other@example.com', password='secret123')
        self.business = self._business('Studio A', self.user)
        TeamMember.objects.create(
            business=self.business,
            user=self.reception_user,
            name='Reception',
            email='reception@example.com',
            role='reception',
        )
        self.other_business = self._business('Studio B', self.other_user)
        self.client_obj = Client.objects.create(business=self.business, name='Maria', phone='11999990000')
        self.professional = Professional.objects.create(business=self.business, name='Ana')
        self.service = Service.objects.create(business=self.business, name='Haircut', duration_minutes=30, price=Decimal('50.00'))
        self.template = MessageTemplate.objects.create(
            business=self.business,
            kind='confirmation',
            title='Confirmation',
            body='Hi {client}, confirm {service}: {confirmation_link}',
        )

    def _business(self, name, user):
        business = Business.objects.create(name=name, public_slug=name.lower().replace(' ', '-'))
        Subscription.objects.create(business=business, plan=self.plan, provider='mock', status='trialing')
        TeamMember.objects.create(business=business, user=user, name=user.username, email=user.email, role='owner')
        return business

    def authenticate(self):
        response = self.client.post('/api/auth/login/', {'email': 'owner@example.com', 'password': 'secret123'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")

    def authenticate_reception(self):
        response = self.client.post('/api/auth/login/', {'email': 'reception@example.com', 'password': 'secret123'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        return response

    def test_login_returns_only_user_businesses(self):
        response = self.client.post('/api/auth/login/', {'email': 'owner@example.com', 'password': 'secret123'}, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['businesses']), 1)
        self.assertEqual(response.data['businesses'][0]['id'], self.business.id)
        self.assertEqual(response.data['businesses'][0]['user_role'], 'owner')

    def test_reception_has_limited_permissions(self):
        login_response = self.authenticate_reception()

        self.assertEqual(login_response.data['businesses'][0]['user_role'], 'reception')
        self.assertEqual(self.client.get(f'/api/clients/?business={self.business.id}').status_code, 200)
        self.assertEqual(self.client.get(f'/api/payments/?business={self.business.id}').status_code, 403)
        self.assertEqual(self.client.get(f'/api/team/?business={self.business.id}').status_code, 403)

    def test_business_scoped_endpoint_requires_authentication(self):
        response = self.client.get(f'/api/clients/?business={self.business.id}')

        self.assertEqual(response.status_code, 401)

    def test_user_cannot_access_another_business(self):
        self.authenticate()

        response = self.client.get(f'/api/clients/?business={self.other_business.id}')

        self.assertEqual(response.status_code, 404)

    def test_optional_pagination_and_search(self):
        self.authenticate()
        Client.objects.create(business=self.business, name='Marina', phone='11888880000')

        response = self.client.get(f'/api/clients/?business={self.business.id}&page=1&page_size=1&search=Mari')

        self.assertEqual(response.status_code, 200)
        self.assertIn('results', response.data)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['count'], 2)

    def test_mock_message_send_writes_log(self):
        self.authenticate()
        appointment = self.business.appointments.create(
            client=self.client_obj,
            professional=self.professional,
            service=self.service,
            starts_at=timezone.now() + timedelta(days=1),
            ends_at=timezone.now() + timedelta(days=1, minutes=30),
        )
        appointment.services.set([self.service])

        response = self.client.post(
            f'/api/message-templates/simulate-send/?business={self.business.id}',
            {
                'appointment': appointment.id,
                'template': self.template.id,
                'channel': 'whatsapp',
                'recipient': self.client_obj.phone,
                'subject': 'Test',
                'body': 'Mock message',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['status'], 'simulated')
        self.assertEqual(self.client_obj.timeline_events.filter(kind='message').count(), 1)
