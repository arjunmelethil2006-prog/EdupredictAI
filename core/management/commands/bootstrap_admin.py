import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
class Command(BaseCommand):
    help = 'Create an initial admin from hosting secrets, only if no superuser exists.'
    def handle(self, *args, **kwargs):
        if User.objects.filter(is_superuser=True).exists():
            return
        name = os.getenv('DJANGO_SUPERUSER_USERNAME')
        password = os.getenv('DJANGO_SUPERUSER_PASSWORD')
        if not name or not password:
            raise CommandError('Set DJANGO_SUPERUSER_USERNAME and DJANGO_SUPERUSER_PASSWORD for first deployment.')
        try:
            validate_password(password, User(username=name))
        except ValidationError as exc:
            raise CommandError('Initial admin password does not meet Django password requirements.') from exc
        if User.objects.filter(username=name).exists():
            raise CommandError('Initial admin username already exists; choose a different username.')
        User.objects.create_superuser(username=name, email=os.getenv('DJANGO_SUPERUSER_EMAIL',''), password=password)
        self.stdout.write('Initial administrator created. Remove the bootstrap password from hosting secrets after setup.')
