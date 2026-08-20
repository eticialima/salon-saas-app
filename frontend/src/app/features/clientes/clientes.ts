import { CurrencyPipe, DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';

import { SalonApi } from '../../core/api/salon-api';
import { SalonStore } from '../../core/api/salon-store';
import { Client, ClientTimelineEvent } from '../../core/models/salon.models';

@Component({
  selector: 'app-clientes',
  standalone: true,
  imports: [
    CurrencyPipe,
    DatePipe,
    FormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatSnackBarModule,
    MatTableModule,
  ],
  templateUrl: './clientes.html',
  styleUrl: './clientes.scss',
})
export class ClientesComponent {
  readonly store = inject(SalonStore);
  private readonly api = inject(SalonApi);
  private readonly snackBar = inject(MatSnackBar);

  readonly clientColumns = ['name', 'phone', 'history'];
  readonly selectedClient = signal<Client | null>(null);
  readonly timeline = signal<ClientTimelineEvent[]>([]);
  clientForm = {
    name: '',
    phone: '',
    notes: '',
  };

  createClient() {
    this.api.createClient(this.store.businessId(), this.clientForm).subscribe({
      next: () => {
        this.snackBar.open('Client saved.', 'OK', { duration: 3000 });
        this.clientForm = { name: '', phone: '', notes: '' };
        this.store.refreshClients();
        this.store.refreshFinance();
      },
      error: () => this.snackBar.open('Could not save the client.', 'OK', { duration: 3000 }),
    });
  }

  loadTimeline(client: Client) {
    this.selectedClient.set(client);
    this.api.clientTimeline(this.store.businessId(), client.id).subscribe({
      next: (events) => this.timeline.set(events),
      error: () => this.snackBar.open('Could not load the history.', 'OK', { duration: 3000 }),
    });
  }
}
