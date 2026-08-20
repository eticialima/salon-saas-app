import { CurrencyPipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';

import { AuthService } from '../../core/api/auth';
import { SalonStore } from '../../core/api/salon-store';
import { Plan, SupportBusiness } from '../../core/models/salon.models';

@Component({
  selector: 'app-saas',
  standalone: true,
  imports: [CurrencyPipe, MatButtonModule, MatSnackBarModule, MatTableModule],
  templateUrl: './saas.html',
  styleUrl: './saas.scss',
})
export class SaasComponent implements OnInit {
  readonly auth = inject(AuthService);
  readonly store = inject(SalonStore);
  private readonly snackBar = inject(MatSnackBar);

  readonly plans = signal<Plan[]>([]);
  readonly support = signal<SupportBusiness[]>([]);
  readonly supportColumns = [
    'name',
    'plan',
    'subscription_status',
    'team_count',
    'clients_count',
    'appointments_count',
  ];

  ngOnInit() {
    this.auth.plans().subscribe((plans) => this.plans.set(plans));
    if (this.auth.user()?.is_staff) {
      this.auth.supportBusinesses().subscribe((items) => this.support.set(items));
    }
  }

  checkout(provider: 'mock' | 'mercado_pago' | 'stripe', plan: string) {
    this.auth.billingCheckout(this.store.businessId(), provider, plan).subscribe({
      next: (result) => {
        this.snackBar.open(`Mock checkout created: ${result.checkout_url}`, 'OK', {
          duration: 4500,
        });
        this.store.refreshAll();
      },
      error: () => this.snackBar.open('Could not prepare checkout.', 'OK', { duration: 3000 }),
    });
  }
}
