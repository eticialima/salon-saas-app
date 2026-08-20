import { CurrencyPipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatOptionModule } from '@angular/material/core';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { ActivatedRoute } from '@angular/router';

import { SalonApi } from '../../core/api/salon-api';
import { PublicBookingProfile } from '../../core/models/salon.models';

@Component({
  selector: 'app-public-booking',
  standalone: true,
  imports: [
    CurrencyPipe,
    FormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatOptionModule,
    MatSelectModule,
    MatSnackBarModule,
  ],
  templateUrl: './public-booking.html',
  styleUrl: './public-booking.scss',
})
export class PublicBookingComponent implements OnInit {
  private readonly api = inject(SalonApi);
  private readonly route = inject(ActivatedRoute);
  private readonly snackBar = inject(MatSnackBar);

  readonly profile = signal<PublicBookingProfile | null>(null);
  readonly loading = signal(false);
  private slug = '';

  form = {
    client_name: '',
    client_phone: '',
    professional: null as number | null,
    service: null as number | null,
    starts_at: this.defaultDateTime(),
    notes: '',
  };

  ngOnInit() {
    this.slug = this.route.snapshot.paramMap.get('slug') || '';
    this.loading.set(true);
    this.api.publicBookingProfile(this.slug).subscribe({
      next: (profile) => {
        this.profile.set(profile);
        this.loading.set(false);
      },
      error: () => {
        this.loading.set(false);
        this.snackBar.open('Public schedule not found.', 'OK', { duration: 3500 });
      },
    });
  }

  submit() {
    if (
      !this.form.client_name ||
      !this.form.client_phone ||
      !this.form.professional ||
      !this.form.service
    ) {
      this.snackBar.open('Fill in the booking details.', 'OK', { duration: 3000 });
      return;
    }
    this.api
      .createPublicBooking(this.slug, {
        client_name: this.form.client_name,
        client_phone: this.form.client_phone,
        professional: this.form.professional,
        service: this.form.service,
        starts_at: new Date(this.form.starts_at).toISOString(),
        notes: this.form.notes,
      })
      .subscribe({
        next: () => {
          this.snackBar.open('Appointment requested successfully.', 'OK', { duration: 3500 });
          this.form = {
            client_name: '',
            client_phone: '',
            professional: null,
            service: null,
            starts_at: this.defaultDateTime(),
            notes: '',
          };
        },
        error: (error) => this.snackBar.open(this.extractError(error), 'OK', { duration: 4500 }),
      });
  }

  private defaultDateTime(): string {
    const date = new Date();
    date.setHours(date.getHours() + 1, 0, 0, 0);
    return date.toISOString().slice(0, 16);
  }

  private extractError(error: unknown): string {
    const fallback = 'Could not book this time.';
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
