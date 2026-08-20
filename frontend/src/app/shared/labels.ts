import { AppointmentStatus, PaymentMethod } from '../core/models/salon.models';

export function statusLabel(status: AppointmentStatus): string {
  return {
    scheduled: 'Scheduled',
    confirmed: 'Confirmed',
    completed: 'Completed',
    missed: 'No-show',
    cancelled: 'Cancelled',
  }[status];
}

export function methodLabel(method: PaymentMethod): string {
  return {
    cash: 'Cash',
    pix: 'Pix',
    card: 'Card',
    other: 'Other',
  }[method];
}
