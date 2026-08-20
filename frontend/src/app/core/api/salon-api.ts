import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';

import {
  Appointment,
  AppointmentStatus,
  AvailabilityBlock,
  AvailabilityBlockType,
  Business,
  Client,
  ClientTimelineEvent,
  CommunicationChannel,
  CommunicationPreview,
  Dashboard,
  Expense,
  ExpenseCategory,
  FinancialReport,
  CashClosing,
  MessageLog,
  MessageTemplate,
  Payment,
  PaymentStatus,
  PaymentMethod,
  Professional,
  Service,
  TeamMember,
  TeamRole,
  PublicBookingProfile,
} from '../models/salon.models';

const API_URL = 'http://localhost:8000/api';

@Injectable({ providedIn: 'root' })
export class SalonApi {
  private readonly http = inject(HttpClient);

  businesses() {
    return this.http.get<Business[]>(`${API_URL}/businesses/`);
  }

  createBusiness(payload: { name: string; phone: string; address: string }) {
    return this.http.post<Business>(`${API_URL}/businesses/`, payload);
  }

  dashboard(businessId: number) {
    return this.http.get<Dashboard>(this.url('dashboard/', businessId));
  }

  professionals(businessId: number) {
    return this.http.get<Professional[]>(this.url('professionals/', businessId));
  }

  team(businessId: number) {
    return this.http.get<TeamMember[]>(this.url('team/', businessId));
  }

  createTeamMember(
    businessId: number,
    payload: {
      name: string;
      email: string;
      role: TeamRole;
    },
  ) {
    return this.http.post<TeamMember>(this.url('team/', businessId), payload);
  }

  availabilityBlocks(businessId: number) {
    return this.http.get<AvailabilityBlock[]>(this.url('availability-blocks/', businessId));
  }

  createAvailabilityBlock(
    businessId: number,
    payload: {
      professional: number | null;
      title: string;
      block_type: AvailabilityBlockType;
      starts_at: string;
      ends_at: string;
      repeats_weekly: boolean;
    },
  ) {
    return this.http.post<AvailabilityBlock>(this.url('availability-blocks/', businessId), payload);
  }

  services(businessId: number) {
    return this.http.get<Service[]>(this.url('services/', businessId));
  }

  clients(businessId: number, search = '') {
    const query = search ? `&search=${encodeURIComponent(search)}` : '';
    return this.http.get<Client[]>(this.url(`clients/?${query}`, businessId));
  }

  appointments(businessId: number, date: string, professional: number | '' = '') {
    const query = professional ? `&professional=${professional}` : '';
    return this.http.get<Appointment[]>(this.url(`appointments/?date=${date}${query}`, businessId));
  }

  appointmentsRange(
    businessId: number,
    dateFrom: string,
    dateTo: string,
    professional: number | '' = '',
  ) {
    const professionalQuery = professional ? `&professional=${professional}` : '';
    return this.http.get<Appointment[]>(
      this.url(
        `appointments/?date_from=${dateFrom}&date_to=${dateTo}${professionalQuery}`,
        businessId,
      ),
    );
  }

  payments(
    businessId: number,
    filters: {
      date_from?: string;
      date_to?: string;
      professional?: number | '';
      service?: number | '';
    } = {},
  ) {
    return this.http.get<Payment[]>(this.url(`payments/${this.query(filters)}`, businessId));
  }

  expenses(
    businessId: number,
    filters: {
      date_from?: string;
      date_to?: string;
    } = {},
  ) {
    return this.http.get<Expense[]>(this.url(`expenses/${this.query(filters)}`, businessId));
  }

  createExpense(
    businessId: number,
    payload: {
      category: ExpenseCategory;
      description: string;
      amount: number;
      spent_at: string;
      notes: string;
    },
  ) {
    return this.http.post<Expense>(this.url('expenses/', businessId), payload);
  }

  cashClosings(businessId: number) {
    return this.http.get<CashClosing[]>(this.url('cash-closings/', businessId));
  }

  closeCash(
    businessId: number,
    payload: {
      date: string;
      opening_amount: number;
      notes: string;
    },
  ) {
    return this.http.post<CashClosing>(this.url('cash-closings/', businessId), payload);
  }

  financialReport(
    businessId: number,
    filters: {
      date_from?: string;
      date_to?: string;
      professional?: number | '';
      service?: number | '';
    },
  ) {
    return this.http.get<FinancialReport>(
      this.url(`financial-report/${this.query(filters)}`, businessId),
    );
  }

  messageTemplates(businessId: number) {
    return this.http.get<MessageTemplate[]>(this.url('message-templates/', businessId));
  }

  messageLogs(businessId: number) {
    return this.http.get<MessageLog[]>(this.url('message-logs/', businessId));
  }

  createMessageTemplate(
    businessId: number,
    payload: Pick<MessageTemplate, 'kind' | 'title' | 'body'>,
  ) {
    return this.http.post<MessageTemplate>(this.url('message-templates/', businessId), payload);
  }

  updateMessageTemplate(
    businessId: number,
    templateId: number,
    payload: Partial<Pick<MessageTemplate, 'kind' | 'title' | 'body'>>,
  ) {
    return this.http.patch<MessageTemplate>(
      this.url(`message-templates/${templateId}/`, businessId),
      payload,
    );
  }

  previewMessage(
    businessId: number,
    payload: {
      appointment: number;
      template: number;
      channel: CommunicationChannel;
    },
  ) {
    return this.http.post<CommunicationPreview>(
      this.url('message-templates/preview/', businessId),
      payload,
    );
  }

  simulateSendMessage(
    businessId: number,
    payload: {
      appointment: number;
      template: number;
      channel: CommunicationChannel;
      recipient: string;
      subject: string;
      body: string;
    },
  ) {
    return this.http.post<MessageLog>(
      this.url('message-templates/simulate-send/', businessId),
      payload,
    );
  }

  clientTimeline(businessId: number, clientId: number) {
    return this.http.get<ClientTimelineEvent[]>(
      this.url(`clients/${clientId}/timeline/`, businessId),
    );
  }

  createClient(businessId: number, payload: Pick<Client, 'name' | 'phone' | 'notes'>) {
    return this.http.post<Client>(this.url('clients/', businessId), payload);
  }

  createProfessional(
    businessId: number,
    payload: {
      name: string;
      specialty: string;
      commission_rate: number;
    },
  ) {
    return this.http.post<Professional>(this.url('professionals/', businessId), payload);
  }

  createService(
    businessId: number,
    payload: {
      name: string;
      duration_minutes: number;
      price: number;
    },
  ) {
    return this.http.post<Service>(this.url('services/', businessId), payload);
  }

  createAppointment(
    businessId: number,
    payload: {
      client: number;
      professional: number;
      service: number;
      services?: number[];
      starts_at: string;
      notes: string;
      recurrence_count?: number;
      recurrence_interval_days?: number;
    },
  ) {
    return this.http.post<Appointment>(this.url('appointments/', businessId), payload);
  }

  publicBookingProfile(slug: string) {
    return this.http.get<PublicBookingProfile>(`${API_URL}/public/${slug}/`);
  }

  createPublicBooking(
    slug: string,
    payload: {
      client_name: string;
      client_phone: string;
      professional: number;
      service: number;
      starts_at: string;
      notes: string;
    },
  ) {
    return this.http.post<Appointment>(`${API_URL}/public/${slug}/book/`, payload);
  }

  patchAppointment(
    businessId: number,
    appointmentId: number,
    payload: Partial<{
      professional: number;
      service: number;
      services: number[];
      starts_at: string;
      status: AppointmentStatus;
      payment_status: PaymentStatus;
    }>,
  ) {
    return this.http.patch<Appointment>(
      this.url(`appointments/${appointmentId}/`, businessId),
      payload,
    );
  }

  completeAppointment(businessId: number, appointmentId: number, method: PaymentMethod = 'pix') {
    return this.http.post<Payment>(
      this.url(`appointments/${appointmentId}/complete/`, businessId),
      { method },
    );
  }

  private url(path: string, businessId: number): string {
    const join = path.includes('?') ? '&' : '?';
    return `${API_URL}/${path}${join}business=${businessId}`;
  }

  private query(filters: Record<string, string | number | undefined>): string {
    const params = Object.entries(filters)
      .filter(([, value]) => value !== undefined && value !== '')
      .map(([key, value]) => `${key}=${encodeURIComponent(String(value))}`);
    return params.length ? `?${params.join('&')}` : '';
  }
}
