import { Routes } from '@angular/router';

import { PublicBookingComponent } from './features/public-booking/public-booking';
import { ShellComponent } from './features/shell/shell';

export const routes: Routes = [
  {
    path: 'agendar/:slug',
    component: PublicBookingComponent,
  },
  {
    path: '',
    component: ShellComponent,
  },
];
