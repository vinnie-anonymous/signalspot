from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from spots.models import OutdatedFlag, Report, Spot

DEMO_USERNAMES = ["amina", "brian", "chloe", "dawood", "elena"]   # created by seed_data
DEMO_SUFFIX = "(demo data)"                                         # seed_data marks every demo spot's address


class Command(BaseCommand):
    help = ("Delete the demo spots, reports, flags and demo users created by seed_data. "
            "Your own account, spots and reports are NOT touched.")

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="Skip the confirmation question")

    def handle(self, *args, **opts):
        spots = Spot.objects.filter(address__endswith=DEMO_SUFFIX)
        # Never delete staff accounts, even if one happens to use a demo name.
        users = User.objects.filter(username__in=DEMO_USERNAMES, is_staff=False, is_superuser=False)

        self.stdout.write("This will delete:")
        self.stdout.write(f"  {spots.count()} demo spot(s) (and all their reports and flags)")
        self.stdout.write(f"  {users.count()} demo user(s): {', '.join(users.values_list('username', flat=True)) or 'none'}")
        self.stdout.write("  (everything else is kept)")

        if not opts["yes"] and input("Type 'yes' to continue: ").strip().lower() != "yes":
            self.stdout.write(self.style.WARNING("Cancelled. Nothing was deleted."))
            return

        spots.delete()
        users.delete()   # also removes any reports and flags those users made on your own spots
        self.stdout.write(self.style.SUCCESS(
            f"Done. Remaining: {Spot.objects.count()} spot(s), {Report.objects.count()} report(s), "
            f"{OutdatedFlag.objects.count()} flag(s), {User.objects.count()} user(s)."))
