import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the initial Django admin user from environment configuration."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_ADMIN_USERNAME", "").strip()
        email = os.environ.get("DJANGO_ADMIN_EMAIL", "").strip()
        password = os.environ.get("DJANGO_ADMIN_PASSWORD", "")
        if not username or not email or not password:
            raise CommandError(
                "Set DJANGO_ADMIN_USERNAME, DJANGO_ADMIN_EMAIL, and DJANGO_ADMIN_PASSWORD."
            )

        user_model = get_user_model()
        user = user_model.objects.filter(username=username).first()
        if user is not None:
            if not user.is_superuser:
                raise CommandError(
                    f"The configured admin username {username!r} already belongs to a non-superuser."
                )
            self.stdout.write(f"Admin user {username!r} already exists; credentials were not changed.")
            return

        user_model.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(f"Created Django admin user {username!r}.")
