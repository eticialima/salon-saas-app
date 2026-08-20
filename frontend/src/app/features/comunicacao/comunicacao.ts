import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatOptionModule } from '@angular/material/core';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';

import { SalonApi } from '../../core/api/salon-api';
import { SalonStore } from '../../core/api/salon-store';
import {
  CommunicationChannel,
  CommunicationPreview,
  MessageTemplate,
} from '../../core/models/salon.models';

@Component({
  selector: 'app-comunicacao',
  standalone: true,
  imports: [
    DatePipe,
    FormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatOptionModule,
    MatSelectModule,
    MatSnackBarModule,
    MatTableModule,
  ],
  templateUrl: './comunicacao.html',
  styleUrl: './comunicacao.scss',
})
export class ComunicacaoComponent {
  readonly store = inject(SalonStore);
  private readonly api = inject(SalonApi);
  private readonly snackBar = inject(MatSnackBar);

  readonly preview = signal<CommunicationPreview | null>(null);
  readonly logColumns = ['created_at', 'channel', 'client', 'status'];

  templateForm = {
    id: null as number | null,
    kind: 'confirmation',
    title: '',
    body: '',
  };

  messageForm = {
    appointment: null as number | null,
    template: null as number | null,
    channel: 'whatsapp' as CommunicationChannel,
    recipient: '',
    subject: '',
    body: '',
  };

  editTemplate(template: MessageTemplate) {
    this.templateForm = {
      id: template.id,
      kind: template.kind,
      title: template.title,
      body: template.body,
    };
  }

  newTemplate() {
    this.templateForm = {
      id: null,
      kind: 'confirmation',
      title: '',
      body: '',
    };
  }

  saveTemplate() {
    if (!this.store.canManageSettings()) {
      this.snackBar.open('This profile cannot edit templates.', 'OK', { duration: 3000 });
      return;
    }
    const payload = {
      kind: this.templateForm.kind,
      title: this.templateForm.title,
      body: this.templateForm.body,
    };
    const request = this.templateForm.id
      ? this.api.updateMessageTemplate(this.store.businessId(), this.templateForm.id, payload)
      : this.api.createMessageTemplate(this.store.businessId(), payload);
    request.subscribe({
      next: () => {
        this.snackBar.open('Template saved.', 'OK', { duration: 3000 });
        this.newTemplate();
        this.store.refreshCommunication();
      },
      error: (error) => this.snackBar.open(this.extractError(error), 'OK', { duration: 4000 }),
    });
  }

  buildPreview() {
    if (!this.messageForm.appointment || !this.messageForm.template) {
      this.snackBar.open('Choose an appointment and a template.', 'OK', { duration: 3000 });
      return;
    }
    this.api
      .previewMessage(this.store.businessId(), {
        appointment: this.messageForm.appointment,
        template: this.messageForm.template,
        channel: this.messageForm.channel,
      })
      .subscribe({
        next: (preview) => {
          this.preview.set(preview);
          this.messageForm.recipient = preview.recipient;
          this.messageForm.subject = preview.subject;
          this.messageForm.body = preview.body;
        },
        error: (error) => this.snackBar.open(this.extractError(error), 'OK', { duration: 4000 }),
      });
  }

  simulateSend() {
    if (!this.store.canOperateAgenda()) {
      this.snackBar.open('This profile cannot simulate sends.', 'OK', { duration: 3000 });
      return;
    }
    if (!this.messageForm.appointment || !this.messageForm.template || !this.messageForm.body) {
      this.snackBar.open('Generate a preview before simulating.', 'OK', { duration: 3000 });
      return;
    }
    this.api
      .simulateSendMessage(this.store.businessId(), {
        appointment: this.messageForm.appointment,
        template: this.messageForm.template,
        channel: this.messageForm.channel,
        recipient: this.messageForm.recipient,
        subject: this.messageForm.subject,
        body: this.messageForm.body,
      })
      .subscribe({
        next: () => {
          this.snackBar.open('Mock send registered in history.', 'OK', { duration: 3500 });
          this.preview.set(null);
          this.messageForm.body = '';
          this.store.refreshCommunication();
        },
        error: (error) => this.snackBar.open(this.extractError(error), 'OK', { duration: 4000 }),
      });
  }

  channelLabel(channel: CommunicationChannel): string {
    return {
      whatsapp: 'WhatsApp',
      email: 'Email',
      sms: 'SMS',
      manual: 'Manual',
    }[channel];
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
