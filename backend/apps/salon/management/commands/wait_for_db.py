import time

from django.core.management.base import BaseCommand
from django.db import OperationalError, connections


class Command(BaseCommand):
    help = 'Waits until the default database accepts connections.'

    def add_arguments(self, parser):
        parser.add_argument('--retries', type=int, default=30)
        parser.add_argument('--delay', type=float, default=1.0)

    def handle(self, *args, **options):
        retries = options['retries']
        delay = options['delay']

        for attempt in range(1, retries + 1):
            try:
                connections['default'].ensure_connection()
            except OperationalError as error:
                if attempt == retries:
                    self.stderr.write(self.style.ERROR(f'Database unavailable after {retries} attempts: {error}'))
                    raise error
                self.stdout.write(f'Database unavailable, retrying ({attempt}/{retries})...')
                time.sleep(delay)
            else:
                self.stdout.write(self.style.SUCCESS('Database ready.'))
                return
