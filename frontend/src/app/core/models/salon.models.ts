export type PaymentMethod = 'cash' | 'pix' | 'card' | 'other';
export type AppointmentStatus = 'scheduled' | 'confirmed' | 'completed' | 'missed' | 'cancelled';
export type PaymentStatus = 'pending' | 'partial' | 'paid' | 'refunded';
export type TeamRole = 'owner' | 'reception' | 'professional';
export type BusinessRole = TeamRole | 'staff' | '';
export type AvailabilityBlockType = 'time_off' | 'holiday' | 'lunch';
export type CommunicationChannel = 'whatsapp' | 'email' | 'sms' | 'manual';
export type CommunicationStatus = 'draft' | 'simulated' | 'sent' | 'failed';
export type ExpenseCategory =
  'supplies' | 'rent' | 'payroll' | 'marketing' | 'maintenance' | 'other';

export interface Business {
  id: number;
  name: string;
  phone: string;
  address: string;
  public_slug: string;
  plan_name: string;
  subscription_status: string;
  user_role: BusinessRole;
}

export interface AuthUser {
  id: number;
  email: string;
  name: string;
  is_staff: boolean;
}

export interface AuthResponse {
  token: string;
  user: AuthUser;
  businesses: Business[];
}

export interface Plan {
  id: number;
  code: string;
  name: string;
  monthly_price: string;
  max_team: number;
  max_clients: number;
  max_appointments_per_month: number;
}

export interface BillingCheckout {
  checkout_url: string;
  mock: boolean;
  subscription: {
    provider: string;
    status: string;
    plan: Plan;
  };
}

export interface SupportBusiness {
  id: number;
  name: string;
  plan: string;
  subscription_status: string;
  team_count: number;
  clients_count: number;
  appointments_count: number;
}

export interface Professional {
  id: number;
  name: string;
  phone: string;
  specialty: string;
  commission_rate: string;
  active: boolean;
}

export interface Client {
  id: number;
  name: string;
  phone: string;
  notes: string;
  total_spent: string;
  appointments_count: number;
}

export interface Service {
  id: number;
  name: string;
  duration_minutes: number;
  price: string;
  active: boolean;
}

export interface Appointment {
  id: number;
  client: number;
  client_name: string;
  client_phone: string;
  professional: number;
  professional_name: string;
  service: number;
  service_name: string;
  service_price: string;
  services: number[];
  service_names: string[];
  service_total: string;
  starts_at: string;
  ends_at: string;
  status: AppointmentStatus;
  payment_status: PaymentStatus;
  notes: string;
}

export interface TeamMember {
  id: number;
  name: string;
  email: string;
  role: TeamRole;
  active: boolean;
}

export interface AvailabilityBlock {
  id: number;
  professional: number | null;
  professional_name: string;
  title: string;
  block_type: AvailabilityBlockType;
  starts_at: string;
  ends_at: string;
  repeats_weekly: boolean;
  active: boolean;
}

export interface ClientTimelineEvent {
  id: number;
  kind: string;
  title: string;
  detail: string;
  appointment: number | null;
  appointment_starts_at: string | null;
  created_at: string;
}

export interface Payment {
  id: number;
  appointment: number | null;
  amount: string;
  method: PaymentMethod;
  paid_at: string;
  client_name: string;
  professional: number;
  professional_name: string;
  service: number;
  service_name: string;
}

export interface Expense {
  id: number;
  category: ExpenseCategory;
  category_label: string;
  description: string;
  amount: string;
  spent_at: string;
  notes: string;
}

export interface CashClosing {
  id: number;
  date: string;
  opening_amount: string;
  cash_total: string;
  pix_total: string;
  card_total: string;
  other_total: string;
  expense_total: string;
  gross_total: string;
  net_total: string;
  notes: string;
  closed_at: string;
}

export interface FinancialReport {
  gross_total: string;
  expense_total: string;
  net_total: string;
  payments_count: number;
  expenses_count: number;
  by_method: Array<{ method: PaymentMethod; total: string }>;
  by_professional: Array<{
    professional: number;
    professional_name: string;
    revenue: string;
    commission_rate: string;
    commission: string;
  }>;
  by_service: Array<{
    service: number;
    service_name: string;
    revenue: string;
    count: number;
  }>;
}

export interface MessageTemplate {
  id: number;
  kind: string;
  title: string;
  body: string;
}

export interface MessageLog {
  id: number;
  client: number;
  client_name: string;
  appointment: number | null;
  appointment_summary: string;
  template: number | null;
  channel: CommunicationChannel;
  status: CommunicationStatus;
  recipient: string;
  subject: string;
  body: string;
  created_at: string;
}

export interface CommunicationPreview {
  appointment: Appointment;
  template: MessageTemplate;
  channel: CommunicationChannel;
  recipient: string;
  subject: string;
  body: string;
}

export interface Dashboard {
  business: Business | null;
  today_appointments: number;
  clients: number;
  monthly_revenue: string;
  open_appointments: number;
}

export interface PublicBookingProfile {
  business: Business;
  professionals: Professional[];
  services: Service[];
}
