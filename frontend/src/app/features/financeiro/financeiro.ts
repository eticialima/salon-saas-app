import { CurrencyPipe, DatePipe } from '@angular/common';
import { Component, inject } from '@angular/core';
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
import { ExpenseCategory } from '../../core/models/salon.models';
import { methodLabel } from '../../shared/labels';

@Component({
  selector: 'app-financeiro',
  standalone: true,
  imports: [
    CurrencyPipe,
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
  templateUrl: './financeiro.html',
  styleUrl: './financeiro.scss',
})
export class FinanceiroComponent {
  readonly store = inject(SalonStore);
  private readonly api = inject(SalonApi);
  private readonly snackBar = inject(MatSnackBar);

  readonly methodLabel = methodLabel;
  readonly paymentColumns = ['paid_at', 'client', 'service', 'method', 'amount'];
  readonly expenseColumns = ['spent_at', 'category', 'description', 'amount'];
  readonly commissionColumns = ['professional_name', 'revenue', 'commission_rate', 'commission'];
  readonly serviceColumns = ['service_name', 'count', 'revenue'];
  readonly closingColumns = ['date', 'gross_total', 'expense_total', 'net_total'];

  expenseForm = {
    category: 'supplies' as ExpenseCategory,
    description: '',
    amount: 0,
    spent_at: new Date().toISOString().slice(0, 16),
    notes: '',
  };

  closingForm = {
    date: new Date().toISOString().slice(0, 10),
    opening_amount: 0,
    notes: '',
  };

  applyFilters() {
    this.store.refreshFinance();
  }

  createExpense() {
    if (!this.expenseForm.description || !this.expenseForm.amount) {
      this.snackBar.open('Fill in expense description and amount.', 'OK', { duration: 3000 });
      return;
    }
    this.api
      .createExpense(this.store.businessId(), {
        ...this.expenseForm,
        spent_at: new Date(this.expenseForm.spent_at).toISOString(),
      })
      .subscribe({
        next: () => {
          this.snackBar.open('Expense registered.', 'OK', { duration: 3000 });
          this.expenseForm = {
            category: 'supplies',
            description: '',
            amount: 0,
            spent_at: new Date().toISOString().slice(0, 16),
            notes: '',
          };
          this.store.refreshFinance();
        },
        error: () =>
          this.snackBar.open('Could not register the expense.', 'OK', { duration: 3000 }),
      });
  }

  closeCash() {
    this.api.closeCash(this.store.businessId(), this.closingForm).subscribe({
      next: () => {
        this.snackBar.open('Cash closed.', 'OK', { duration: 3000 });
        this.store.refreshFinance();
      },
      error: () => this.snackBar.open('Could not close cash.', 'OK', { duration: 3000 }),
    });
  }

  exportCsv() {
    const report = this.store.financialReport();
    if (!report) {
      return;
    }
    const rows = [
      ['Summary', 'Amount'],
      ['Gross revenue', report.gross_total],
      ['Expenses', report.expense_total],
      ['Net result', report.net_total],
      [],
      ['Professional', 'Revenue', 'Commission %', 'Commission'],
      ...report.by_professional.map((item) => [
        item.professional_name,
        item.revenue,
        item.commission_rate,
        item.commission,
      ]),
      [],
      ['Service', 'Qty', 'Revenue'],
      ...report.by_service.map((item) => [item.service_name, item.count, item.revenue]),
      [],
      ['Expenses'],
      ['Date', 'Category', 'Description', 'Amount'],
      ...this.store
        .expenses()
        .map((item) => [item.spent_at, item.category_label, item.description, item.amount]),
    ];
    const csv = rows
      .map((row) => row.map((cell) => `"${String(cell ?? '').replaceAll('"', '""')}"`).join(','))
      .join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `financial-report-${this.store.financeDateFrom()}-${this.store.financeDateTo()}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  exportPdf() {
    window.print();
  }
}
