import { CurrencyPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatOptionModule } from '@angular/material/core';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatListModule } from '@angular/material/list';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';

import { SalonApi } from '../../core/api/salon-api';
import { SalonStore } from '../../core/api/salon-store';

@Component({
  selector: 'app-cadastros',
  standalone: true,
  imports: [
    CurrencyPipe,
    FormsModule,
    MatButtonModule,
    MatCheckboxModule,
    MatFormFieldModule,
    MatInputModule,
    MatListModule,
    MatOptionModule,
    MatSelectModule,
    MatSnackBarModule,
  ],
  templateUrl: './cadastros.html',
  styleUrl: './cadastros.scss',
})
export class CadastrosComponent {
  readonly store = inject(SalonStore);
  private readonly api = inject(SalonApi);
  private readonly snackBar = inject(MatSnackBar);

  businessForm = {
    name: '',
    phone: '',
    address: '',
  };

  teamForm = {
    name: '',
    email: '',
    role: 'reception' as const,
  };

  blockForm = {
    professional: null as number | null,
    title: '',
    block_type: 'time_off' as const,
    starts_at: this.defaultDateTime(12),
    ends_at: this.defaultDateTime(13),
    repeats_weekly: false,
  };

  professionalForm = {
    name: '',
    specialty: '',
    commission_rate: 0,
  };

  serviceForm = {
    name: '',
    duration_minutes: 45,
    price: 0,
  };

  createProfessional() {
    this.api.createProfessional(this.store.businessId(), this.professionalForm).subscribe({
      next: () => {
        this.snackBar.open('Professional saved.', 'OK', { duration: 3000 });
        this.professionalForm = { name: '', specialty: '', commission_rate: 0 };
        this.store.refreshAll();
      },
      error: () => this.snackBar.open('Could not save the professional.', 'OK', { duration: 3000 }),
    });
  }

  createBusiness() {
    this.api.createBusiness(this.businessForm).subscribe({
      next: (business) => {
        this.snackBar.open('Business created.', 'OK', { duration: 3000 });
        this.businessForm = { name: '', phone: '', address: '' };
        this.store.businesses.set([...this.store.businesses(), business]);
        this.store.businessId.set(business.id);
        this.store.refreshAll();
      },
      error: () => this.snackBar.open('Could not create the business.', 'OK', { duration: 3000 }),
    });
  }

  createTeamMember() {
    this.api.createTeamMember(this.store.businessId(), this.teamForm).subscribe({
      next: () => {
        this.snackBar.open('Role saved.', 'OK', { duration: 3000 });
        this.teamForm = { name: '', email: '', role: 'reception' };
        this.store.refreshAll();
      },
      error: () => this.snackBar.open('Could not save the role.', 'OK', { duration: 3000 }),
    });
  }

  createAvailabilityBlock() {
    this.api
      .createAvailabilityBlock(this.store.businessId(), {
        ...this.blockForm,
        starts_at: new Date(this.blockForm.starts_at).toISOString(),
        ends_at: new Date(this.blockForm.ends_at).toISOString(),
      })
      .subscribe({
        next: () => {
          this.snackBar.open('Block created.', 'OK', { duration: 3000 });
          this.blockForm = {
            professional: null,
            title: '',
            block_type: 'time_off',
            starts_at: this.defaultDateTime(12),
            ends_at: this.defaultDateTime(13),
            repeats_weekly: false,
          };
          this.store.refreshAll();
        },
        error: () => this.snackBar.open('Could not create the block.', 'OK', { duration: 3000 }),
      });
  }

  publicBookingUrl(): string {
    const slug = this.store.dashboard()?.business?.public_slug;
    return slug ? `${window.location.origin}/agendar/${slug}` : '';
  }

  roleLabel(role: string): string {
    return (
      {
        owner: 'Owner',
        reception: 'Reception',
        professional: 'Professional',
      }[role] || role
    );
  }

  createService() {
    this.api.createService(this.store.businessId(), this.serviceForm).subscribe({
      next: () => {
        this.snackBar.open('Service saved.', 'OK', { duration: 3000 });
        this.serviceForm = { name: '', duration_minutes: 45, price: 0 };
        this.store.refreshAll();
      },
      error: () => this.snackBar.open('Could not save the service.', 'OK', { duration: 3000 }),
    });
  }

  private defaultDateTime(hour: number): string {
    const date = new Date();
    date.setHours(hour, 0, 0, 0);
    return date.toISOString().slice(0, 16);
  }
}
