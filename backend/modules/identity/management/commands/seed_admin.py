from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Seed a default FlowForge admin/superuser for local development."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin")
        parser.add_argument("--email", default="admin@flowforge.local")
        parser.add_argument("--password", default="Admin123!ChangeMe")
        parser.add_argument(
            "--reset-password",
            action="store_true",
            help="Reset password if the user already exists.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        username = options["username"]
        email = options["email"]
        password = options["password"]
        reset_password = options["reset_password"]

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )

        changed = False
        if created:
            user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(
                f"Created superuser '{username}' ({email}). Password: {password}"
            ))
            return

        # Ensure existing seeded/admin user has expected flags.
        for field, value in (("email", email), ("is_staff", True), ("is_superuser", True), ("is_active", True)):
            if getattr(user, field) != value:
                setattr(user, field, value)
                changed = True

        if reset_password:
            user.set_password(password)
            changed = True

        if changed:
            user.save()
            self.stdout.write(self.style.SUCCESS(
                f"Updated existing user '{username}' (superuser/staff/active ensured)."
                + (" Password reset." if reset_password else "")
            ))
        else:
            self.stdout.write(self.style.WARNING(
                f"User '{username}' already exists; no changes. Use --reset-password to reset password."
            ))
