import { CurrencyPipe } from '@angular/common';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { AuthService } from '../../core/api/auth';
import { SalonStore } from '../../core/api/salon-store';
import { SaasComponent } from './saas';

describe('SaasComponent', () => {
  let fixture: ComponentFixture<SaasComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SaasComponent],
      providers: [
        CurrencyPipe,
        {
          provide: AuthService,
          useValue: {
            user: signal({ id: 1, email: 'support@salon.local', name: 'Support', is_staff: true }),
            plans: () =>
              of([
                {
                  id: 1,
                  code: 'starter',
                  name: 'Starter',
                  monthly_price: '79.00',
                  max_team: 3,
                  max_clients: 200,
                  max_appointments_per_month: 500,
                },
              ]),
            supportBusinesses: () => of([]),
            billingCheckout: () =>
              of({ checkout_url: 'https://billing.mock.local', mock: true, subscription: {} }),
          },
        },
        {
          provide: SalonStore,
          useValue: {
            businessId: signal(1),
            dashboard: signal({
              business: {
                id: 1,
                name: 'Studio',
                phone: '',
                address: '',
                public_slug: 'studio',
                plan_name: 'Starter',
                subscription_status: 'trialing',
                user_role: 'staff',
              },
              today_appointments: 0,
              clients: 0,
              monthly_revenue: '0.00',
              open_appointments: 0,
            }),
            refreshAll: () => undefined,
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(SaasComponent);
    fixture.detectChanges();
  });

  it('renders the current plan', () => {
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('Starter');
  });
});
