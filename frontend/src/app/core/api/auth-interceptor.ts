import { HttpInterceptorFn } from '@angular/common/http';

const TOKEN_KEY = 'salon.auth.token';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token || !req.url.startsWith('http://localhost:8000/api')) {
    return next(req);
  }
  return next(req.clone({ setHeaders: { Authorization: `Token ${token}` } }));
};
