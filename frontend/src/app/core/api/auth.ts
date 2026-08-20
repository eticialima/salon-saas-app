import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';

import {
  AuthResponse,
  AuthUser,
  BillingCheckout,
  Plan,
  SupportBusiness,
} from '../models/salon.models';

const API_URL = 'http://localhost:8000/api';
const TOKEN_KEY = 'salon.auth.token';
const USER_KEY = 'salon.auth.user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);

  token = signal(localStorage.getItem(TOKEN_KEY) || '');
  user = signal<AuthUser | null>(this.readUser());
  isAuthenticated = computed(() => Boolean(this.token()));

  login(email: string, password: string) {
    return this.http.post<AuthResponse>(`${API_URL}/auth/login/`, { email, password });
  }

  registerBusiness(payload: {
    owner_name: string;
    email: string;
    password: string;
    business_name: string;
    phone: string;
    address: string;
    plan: string;
  }) {
    return this.http.post<AuthResponse>(`${API_URL}/auth/register-business/`, payload);
  }

  plans() {
    return this.http.get<Plan[]>(`${API_URL}/plans/`);
  }

  billingCheckout(businessId: number, provider: 'mock' | 'mercado_pago' | 'stripe', plan: string) {
    return this.http.post<BillingCheckout>(`${API_URL}/billing/checkout/?business=${businessId}`, {
      provider,
      plan,
    });
  }

  supportBusinesses() {
    return this.http.get<SupportBusiness[]>(`${API_URL}/internal/support/`);
  }

  acceptAuth(response: AuthResponse) {
    localStorage.setItem(TOKEN_KEY, response.token);
    localStorage.setItem(USER_KEY, JSON.stringify(response.user));
    this.token.set(response.token);
    this.user.set(response.user);
  }

  logout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    this.token.set('');
    this.user.set(null);
  }

  private readUser(): AuthUser | null {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) {
      return null;
    }
    try {
      return JSON.parse(raw) as AuthUser;
    } catch {
      return null;
    }
  }
}
