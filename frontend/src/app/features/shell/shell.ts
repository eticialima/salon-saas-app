import { CurrencyPipe } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatOptionModule } from '@angular/material/core';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSelectModule } from '@angular/material/select';
import { MatTabsModule } from '@angular/material/tabs';
import { MatToolbarModule } from '@angular/material/toolbar';

import { SalonStore } from '../../core/api/salon-store';
import { AuthService } from '../../core/api/auth';
import { AgendaComponent } from '../agenda/agenda';
import { CadastrosComponent } from '../cadastros/cadastros';
import { ClientesComponent } from '../clientes/clientes';
import { ComunicacaoComponent } from '../comunicacao/comunicacao';
import { FinanceiroComponent } from '../financeiro/financeiro';
import { SaasComponent } from '../saas/saas';

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [
    AgendaComponent,
    CadastrosComponent,
    ClientesComponent,
    ComunicacaoComponent,
    CurrencyPipe,
    FinanceiroComponent,
    FormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatOptionModule,
    MatProgressBarModule,
    MatSelectModule,
    MatTabsModule,
    MatToolbarModule,
    SaasComponent,
  ],
  templateUrl: './shell.html',
  styleUrl: './shell.scss',
})
export class ShellComponent implements OnInit {
  readonly store = inject(SalonStore);
  readonly auth = inject(AuthService);

  loginForm = {
    email: 'admin@salon.local',
    password: 'admin123',
  };

  registerForm = {
    owner_name: '',
    email: '',
    password: '',
    business_name: '',
    phone: '',
    address: '',
    plan: 'starter',
  };

  ngOnInit() {
    this.store.initialize();
  }

  login() {
    this.auth.login(this.loginForm.email, this.loginForm.password).subscribe((response) => {
      this.auth.acceptAuth(response);
      this.store.businesses.set(response.businesses);
      this.store.businessId.set(response.businesses[0]?.id || 1);
      this.store.refreshAll();
    });
  }

  registerBusiness() {
    this.auth.registerBusiness(this.registerForm).subscribe((response) => {
      this.auth.acceptAuth(response);
      this.store.businesses.set(response.businesses);
      this.store.businessId.set(response.businesses[0]?.id || 1);
      this.store.refreshAll();
    });
  }

  logout() {
    this.auth.logout();
  }
}
