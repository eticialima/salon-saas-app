from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from appointments.views import AppointmentViewSet
from clients.views import ClientViewSet
from employees.views import ProfessionalViewSet
from message_templates.views import MessageLogViewSet, MessageTemplateViewSet
from payment.views import CashClosingViewSet, ExpenseViewSet, PaymentViewSet, financial_report
from salon.views import BusinessAvailabilityBlockViewSet, BusinessViewSet, billing_checkout, dashboard, internal_support, plans, public_booking, public_business, public_confirm_appointment
from services.views import ServiceViewSet
from users.views import TeamMemberViewSet, login, me, register_business

router = DefaultRouter()
router.register('businesses', BusinessViewSet)
router.register('team', TeamMemberViewSet)
router.register('professionals', ProfessionalViewSet)
router.register('clients', ClientViewSet)
router.register('services', ServiceViewSet)
router.register('appointments', AppointmentViewSet)
router.register('payments', PaymentViewSet)
router.register('expenses', ExpenseViewSet)
router.register('cash-closings', CashClosingViewSet)
router.register('message-templates', MessageTemplateViewSet)
router.register('message-logs', MessageLogViewSet)
router.register('availability-blocks', BusinessAvailabilityBlockViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/login/', login),
    path('api/auth/register-business/', register_business),
    path('api/auth/me/', me),
    path('api/plans/', plans),
    path('api/dashboard/', dashboard),
    path('api/financial-report/', financial_report),
    path('api/billing/checkout/', billing_checkout),
    path('api/internal/support/', internal_support),
    path('api/public/<slug:slug>/', public_business),
    path('api/public/<slug:slug>/book/', public_booking),
    path('api/public/confirm/<uuid:token>/', public_confirm_appointment),
    path('api/', include(router.urls)),
]
