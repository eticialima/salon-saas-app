import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';
import { catchError, throwError } from 'rxjs';

const TOKEN_KEY = 'salon.auth.token';
const USER_KEY = 'salon.auth.user';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const snackBar = inject(MatSnackBar);
  return next(req).pipe(
    catchError((error: HttpErrorResponse) => {
      const message = extractMessage(error);
      if (error.status === 401) {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
      }
      if (!req.url.includes('/auth/login/')) {
        snackBar.open(message, 'OK', { duration: 4200 });
      }
      return throwError(() => error);
    }),
  );
};

function extractMessage(error: HttpErrorResponse): string {
  if (typeof error.error === 'string' && error.error) {
    return error.error;
  }
  if (error.error?.detail) {
    return error.error.detail;
  }
  if (error.error && typeof error.error === 'object') {
    const value = Object.values(error.error).flat().join(' ');
    if (value) {
      return value;
    }
  }
  if (error.status === 0) {
    return 'Could not connect to the server.';
  }
  return 'Could not complete the action.';
}
