from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from consultations.models import ConsultantProfile
from wallets.services import get_or_create_wallet


DEMO_CONSULTANTS = [
    ("demo_anaya", "Anaya", "Vedic astrology", "25.00"),
    ("demo_ishan", "Ishan", "Career and finance", "35.00"),
    ("demo_meera", "Meera", "Relationships and wellbeing", "45.00"),
]


class Command(BaseCommand):
    help = "Create local demo consultants and ensure the chosen customer has a wallet."

    def add_arguments(self, parser):
        parser.add_argument("--customer", help="Existing customer username; defaults to the first superuser.")

    def handle(self, *args, **options):
        User = get_user_model()
        username = options.get("customer")
        customer = User.objects.filter(username=username).first() if username else User.objects.filter(is_superuser=True).order_by("id").first()
        if customer is None:
            raise CommandError("No customer was found. Create one with createsuperuser or pass --customer USERNAME.")

        get_or_create_wallet(customer)
        for username, first_name, focus, rate in DEMO_CONSULTANTS:
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first_name, "is_active": True, "is_staff": False},
            )
            if user_created:
                user.set_unusable_password()
                user.save(update_fields=("password",))
            ConsultantProfile.objects.update_or_create(
                user=user,
                defaults={"specialty": focus, "rate_per_minute": rate, "currency": "INR", "is_available": True},
            )

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready for {customer.username}: 3 available consultants; wallet {customer.wallet.balance} {customer.wallet.currency}."
        ))
