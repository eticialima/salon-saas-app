import { Injectable, computed, inject, signal } from '@angular/core';
import { forkJoin, of } from 'rxjs';

import {
  Appointment,
  AvailabilityBlock,
  Business,
  Client,
  Dashboard,
  Expense,
  FinancialReport,
  CashClosing,
  MessageLog,
  MessageTemplate,
  Payment,
  Professional,
  Service,
  TeamMember,
} from '../models/salon.models';
import { SalonApi } from './salon-api';

@Injectable({ providedIn: 'root' })
export class SalonStore {
  private readonly api = inject(SalonApi);

  businesses = signal<Business[]>([]);
  businessId = signal(1);
  dashboard = signal<Dashboard | null>(null);
  professionals = signal<Professional[]>([]);
  team = signal<TeamMember[]>([]);
  clients = signal<Client[]>([]);
  services = signal<Service[]>([]);
  appointments = signal<Appointment[]>([]);
  payments = signal<Payment[]>([]);
  expenses = signal<Expense[]>([]);
  cashClosings = signal<CashClosing[]>([]);
  financialReport = signal<FinancialReport | null>(null);
  templates = signal<MessageTemplate[]>([]);
  messageLogs = signal<MessageLog[]>([]);
  availabilityBlocks = signal<AvailabilityBlock[]>([]);
  loading = signal(false);
  agendaDate = signal(new Date().toISOString().slice(0, 10));
  professionalFilter = signal<number | ''>('');
  clientSearch = signal('');
  financeDateFrom = signal(
    new Date(new Date().getFullYear(), new Date().getMonth(), 1).toISOString().slice(0, 10),
  );
  financeDateTo = signal(new Date().toISOString().slice(0, 10));
  financeProfessional = signal<number | ''>('');
  financeService = signal<number | ''>('');

  totalRevenue = computed(() =>
    this.payments().reduce((total, payment) => total + Number(payment.amount), 0),
  );
  currentBusiness = computed(
    () => this.businesses().find((business) => business.id === this.businessId()) || null,
  );
  currentRole = computed(() => this.currentBusiness()?.user_role || '');
  canOperateAgenda = computed(() => ['owner', 'staff', 'reception'].includes(this.currentRole()));
  canManageSettings = computed(() => ['owner', 'staff'].includes(this.currentRole()));
  canManageFinance = computed(() => ['owner', 'staff'].includes(this.currentRole()));
  canManageSaas = computed(() => ['owner', 'staff'].includes(this.currentRole()));

  initialize() {
    if (!localStorage.getItem('salon.auth.token')) {
      this.loading.set(false);
      return;
    }
    this.loading.set(true);
    this.api.businesses().subscribe({
      next: (businesses) => {
        this.businesses.set(businesses);
        this.businessId.set(businesses[0]?.id || 1);
        this.refreshAll();
      },
      error: () => this.loading.set(false),
    });
  }

  refreshAll() {
    this.loading.set(true);
    const businessId = this.businessId();
    const canManageSettings = this.canManageSettings();
    const canManageFinance = this.canManageFinance();
    forkJoin({
      dashboard: this.api.dashboard(businessId),
      professionals: this.api.professionals(businessId),
      team: canManageSettings ? this.api.team(businessId) : of([]),
      services: this.api.services(businessId),
      clients: this.api.clients(businessId, this.clientSearch()),
      appointments: this.api.appointments(businessId, this.agendaDate(), this.professionalFilter()),
      payments: canManageFinance ? this.api.payments(businessId) : of([]),
      expenses: canManageFinance ? this.api.expenses(businessId) : of([]),
      cashClosings: canManageFinance ? this.api.cashClosings(businessId) : of([]),
      financialReport: canManageFinance
        ? this.api.financialReport(businessId, this.financeFilters())
        : of(null),
      templates: this.api.messageTemplates(businessId),
      messageLogs: this.api.messageLogs(businessId),
      availabilityBlocks: canManageSettings ? this.api.availabilityBlocks(businessId) : of([]),
    }).subscribe({
      next: (data) => {
        this.dashboard.set(data.dashboard);
        this.professionals.set(data.professionals);
        this.team.set(data.team);
        this.services.set(data.services);
        this.clients.set(data.clients);
        this.appointments.set(data.appointments);
        this.payments.set(data.payments);
        this.expenses.set(data.expenses);
        this.cashClosings.set(data.cashClosings);
        this.financialReport.set(data.financialReport);
        this.templates.set(data.templates);
        this.messageLogs.set(data.messageLogs);
        this.availabilityBlocks.set(data.availabilityBlocks);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  refreshClients() {
    this.api
      .clients(this.businessId(), this.clientSearch())
      .subscribe((clients) => this.clients.set(clients));
  }

  refreshAppointments() {
    this.api
      .appointments(this.businessId(), this.agendaDate(), this.professionalFilter())
      .subscribe((appointments) => this.appointments.set(appointments));
  }

  refreshAppointmentsRange(dateFrom: string, dateTo: string) {
    this.api
      .appointmentsRange(this.businessId(), dateFrom, dateTo, this.professionalFilter())
      .subscribe((appointments) => this.appointments.set(appointments));
  }

  refreshFinance() {
    if (!this.canManageFinance()) {
      this.payments.set([]);
      this.expenses.set([]);
      this.cashClosings.set([]);
      this.financialReport.set(null);
      return;
    }
    forkJoin({
      dashboard: this.api.dashboard(this.businessId()),
      payments: this.api.payments(this.businessId(), this.financeFilters()),
      expenses: this.api.expenses(this.businessId(), this.financeFilters()),
      cashClosings: this.api.cashClosings(this.businessId()),
      financialReport: this.api.financialReport(this.businessId(), this.financeFilters()),
    }).subscribe((data) => {
      this.dashboard.set(data.dashboard);
      this.payments.set(data.payments);
      this.expenses.set(data.expenses);
      this.cashClosings.set(data.cashClosings);
      this.financialReport.set(data.financialReport);
    });
  }

  refreshCommunication() {
    forkJoin({
      templates: this.api.messageTemplates(this.businessId()),
      messageLogs: this.api.messageLogs(this.businessId()),
    }).subscribe((data) => {
      this.templates.set(data.templates);
      this.messageLogs.set(data.messageLogs);
    });
  }

  financeFilters() {
    return {
      date_from: this.financeDateFrom(),
      date_to: this.financeDateTo(),
      professional: this.financeProfessional(),
      service: this.financeService(),
    };
  }
}
