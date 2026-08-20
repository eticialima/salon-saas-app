import { CurrencyPipe, DatePipe, NgClass } from '@angular/common';
import { Component, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FullCalendarModule } from '@fullcalendar/angular';
import { CalendarOptions, EventInput } from '@fullcalendar/angular';
import dayGridPlugin from '@fullcalendar/angular/daygrid';
import interactionPlugin from '@fullcalendar/angular/interaction';
import classicThemePlugin from '@fullcalendar/angular/themes/classic';
import timeGridPlugin from '@fullcalendar/angular/timegrid';
import { MatButtonModule } from '@angular/material/button';
import { MatChipsModule } from '@angular/material/chips';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatMenuModule } from '@angular/material/menu';
import { MatOptionModule } from '@angular/material/core';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTooltipModule } from '@angular/material/tooltip';

import { SalonApi } from '../../core/api/salon-api';
import { SalonStore } from '../../core/api/salon-store';
import { Appointment, MessageTemplate, PaymentStatus } from '../../core/models/salon.models';
import { statusLabel } from '../../shared/labels';

@Component({
  selector: 'app-agenda',
  standalone: true,
  imports: [
    CurrencyPipe,
    DatePipe,
    FormsModule,
    FullCalendarModule,
    MatButtonModule,
    MatChipsModule,
    MatFormFieldModule,
    MatInputModule,
    MatMenuModule,
    MatOptionModule,
    MatSelectModule,
    MatSnackBarModule,
    MatTooltipModule,
    NgClass,
  ],
  templateUrl: './agenda.html',
  styleUrl: './agenda.scss',
})
export class AgendaComponent {
  readonly store = inject(SalonStore);
  private readonly api = inject(SalonApi);
  private readonly snackBar = inject(MatSnackBar);

  readonly selectedAppointment = signal<Appointment | null>(null);
  readonly statusLabel = statusLabel;
  readonly calendarEvents = signal<EventInput[]>([]);

  calendarOptions: CalendarOptions = {
    plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin, classicThemePlugin],
    initialView: 'timeGridWeek',
    locale: 'pt-br',
    height: 'auto',
    nowIndicator: true,
    editable: true,
    eventStartEditable: true,
    eventDurationEditable: false,
    slotMinTime: '07:00:00',
    slotMaxTime: '22:00:00',
    allDaySlot: false,
    headerToolbar: {
      left: 'prev,next today',
      center: 'title',
      right: 'dayGridMonth,timeGridWeek,timeGridDay',
    },
    events: [],
    datesSet: (info) => this.loadCalendarRange(info.start, info.end),
    eventDrop: (info) =>
      this.rescheduleAppointment(Number(info.event.id), info.event.start, info.revert),
    eventClick: (info) => {
      const appointment = this.store
        .appointments()
        .find((item) => item.id === Number(info.event.id));
      if (appointment) {
        this.selectedAppointment.set(appointment);
      }
    },
  };

  appointmentForm = {
    client: null as number | null,
    professional: null as number | null,
    services: [] as number[],
    starts_at: this.defaultDateTime(),
    notes: '',
    recurrence_count: 1,
    recurrence_interval_days: 7,
  };

  constructor() {
    effect(() => {
      const events = this.store.appointments().map((item) => ({
        id: String(item.id),
        title: `${item.client_name} · ${this.serviceText(item)}`,
        start: item.starts_at,
        end: item.ends_at,
        classNames: [`status-${item.status}`, `payment-${item.payment_status}`],
      }));
      this.calendarEvents.set(events);
      this.calendarOptions = {
        ...this.calendarOptions,
        events,
      };
    });
  }

  createAppointment() {
    if (
      !this.appointmentForm.client ||
      !this.appointmentForm.professional ||
      !this.appointmentForm.services.length
    ) {
      this.notify('Fill in client, professional, and services.');
      return;
    }
    const conflict = this.findConflict(
      this.appointmentForm.starts_at,
      this.appointmentForm.professional,
      this.appointmentForm.services,
    );
    if (conflict) {
      this.notify(`Conflict with ${conflict.client_name} at ${this.time(conflict.starts_at)}.`);
      return;
    }

    const primaryService = this.appointmentForm.services[0];
    this.api
      .createAppointment(this.store.businessId(), {
        client: this.appointmentForm.client,
        professional: this.appointmentForm.professional,
        service: primaryService,
        services: this.appointmentForm.services,
        starts_at: new Date(this.appointmentForm.starts_at).toISOString(),
        notes: this.appointmentForm.notes,
        recurrence_count: this.appointmentForm.recurrence_count,
        recurrence_interval_days: this.appointmentForm.recurrence_interval_days,
      })
      .subscribe({
        next: () => {
          this.notify('Appointment created.');
          this.appointmentForm.starts_at = this.defaultDateTime();
          this.appointmentForm.notes = '';
          this.appointmentForm.services = [];
          this.appointmentForm.recurrence_count = 1;
          this.appointmentForm.recurrence_interval_days = 7;
          this.store.refreshAppointments();
          this.store.refreshFinance();
        },
        error: (error) => this.notify(this.extractError(error)),
      });
  }

  updateStatus(item: Appointment, status: Appointment['status']) {
    this.api.patchAppointment(this.store.businessId(), item.id, { status }).subscribe({
      next: () => {
        this.notify('Schedule updated.');
        this.store.refreshAppointments();
        this.store.refreshFinance();
      },
      error: (error) => this.notify(this.extractError(error)),
    });
  }

  updatePaymentStatus(item: Appointment, payment_status: PaymentStatus) {
    this.api.patchAppointment(this.store.businessId(), item.id, { payment_status }).subscribe({
      next: () => {
        this.notify('Payment status updated.');
        this.store.refreshAppointments();
        this.store.refreshFinance();
      },
      error: (error) => this.notify(this.extractError(error)),
    });
  }

  completeAppointment(item: Appointment) {
    this.api.completeAppointment(this.store.businessId(), item.id, 'pix').subscribe({
      next: () => {
        this.notify('Appointment completed and revenue registered.');
        this.store.refreshAppointments();
        this.store.refreshFinance();
      },
      error: (error) => this.notify(this.extractError(error)),
    });
  }

  appointmentsByProfessional(professionalId: number): Appointment[] {
    return this.store.appointments().filter((item) => item.professional === professionalId);
  }

  serviceText(item: Appointment): string {
    return item.service_names?.length ? item.service_names.join(' + ') : item.service_name;
  }

  paymentLabel(status: PaymentStatus): string {
    return {
      pending: 'Payment pending',
      partial: 'Partially paid',
      paid: 'Paid',
      refunded: 'Refunded',
    }[status];
  }

  private rescheduleAppointment(appointmentId: number, startsAt: Date | null, revert: () => void) {
    const appointment = this.store.appointments().find((item) => item.id === appointmentId);
    if (!appointment || !startsAt) {
      revert();
      return;
    }
    const conflict = this.findConflict(
      startsAt.toISOString(),
      appointment.professional,
      appointment.services,
      appointment.id,
    );
    if (conflict) {
      this.notify(`Conflict with ${conflict.client_name} at ${this.time(conflict.starts_at)}.`);
      revert();
      return;
    }
    this.api
      .patchAppointment(this.store.businessId(), appointmentId, {
        starts_at: startsAt.toISOString(),
      })
      .subscribe({
        next: () => {
          this.notify('Appointment rescheduled.');
          this.refreshVisibleAgenda(startsAt);
        },
        error: (error) => {
          revert();
          this.notify(this.extractError(error));
        },
      });
  }

  private loadCalendarRange(start: Date, end: Date) {
    const dateFrom = this.dateOnly(start);
    const inclusiveEnd = new Date(end);
    inclusiveEnd.setDate(inclusiveEnd.getDate() - 1);
    const dateTo = this.dateOnly(inclusiveEnd);
    this.store.refreshAppointmentsRange(dateFrom, dateTo);
  }

  private refreshVisibleAgenda(date: Date) {
    this.store.agendaDate.set(this.dateOnly(date));
    this.store.refreshAppointments();
    this.store.refreshFinance();
  }

  private findConflict(
    startsAt: string,
    professional: number,
    serviceIds: number[],
    ignoreId?: number,
  ): Appointment | null {
    const start = new Date(startsAt);
    const duration = serviceIds.reduce((total, id) => {
      const service = this.store.services().find((item) => item.id === id);
      return total + (service?.duration_minutes || 0);
    }, 0);
    const end = new Date(start.getTime() + duration * 60000);
    return (
      this.store
        .appointments()
        .filter((item) => item.id !== ignoreId)
        .filter((item) => item.professional === professional)
        .filter((item) => !['cancelled', 'missed'].includes(item.status))
        .find((item) => new Date(item.starts_at) < end && new Date(item.ends_at) > start) || null
    );
  }

  private time(value: string): string {
    return new Date(value).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  }

  private dateOnly(date: Date): string {
    return date.toISOString().slice(0, 10);
  }

  whatsAppLink(template: MessageTemplate): string {
    const item = this.selectedAppointment();
    if (!item) {
      return '#';
    }
    const starts = new Date(item.starts_at);
    const message = template.body
      .replaceAll('{client}', item.client_name)
      .replaceAll('{service}', item.service_name)
      .replaceAll('{professional}', item.professional_name)
      .replaceAll('{date}', starts.toLocaleDateString('pt-BR'))
      .replaceAll(
        '{time}',
        starts.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }),
      );
    const phone = item.client_phone.replace(/\D/g, '');
    return `https://wa.me/55${phone}?text=${encodeURIComponent(message)}`;
  }

  private defaultDateTime(): string {
    const date = new Date();
    date.setHours(date.getHours() + 1, 0, 0, 0);
    return date.toISOString().slice(0, 16);
  }

  private notify(message: string) {
    this.snackBar.open(message, 'OK', { duration: 3200 });
  }

  private extractError(error: unknown): string {
    const fallback = 'Could not complete the action.';
    if (!error || typeof error !== 'object' || !('error' in error)) {
      return fallback;
    }
    const body = (error as { error?: unknown }).error;
    if (typeof body === 'string') {
      return body;
    }
    if (body && typeof body === 'object') {
      return Object.values(body).flat().join(' ') || fallback;
    }
    return fallback;
  }
}
