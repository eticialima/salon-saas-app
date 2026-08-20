from django.contrib import admin

from .models import CashClosing, Expense, Payment

admin.site.register(Payment)
admin.site.register(Expense)
admin.site.register(CashClosing)
