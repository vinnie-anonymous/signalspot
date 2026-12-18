import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from spots.models import OutdatedFlag, Report, Spot

# (name, type, free, outlets, typical download Mbps, typical rating)
TEMPLATES = [
    ("Central Library", "library", True, True, 45, 4.5),
    ("Bean & Brew Cafe", "cafe", False, True, 28, 4.0),
    ("University Main Block", "campus", True, False, 60, 4.2),
    ("HubSpace Co-working", "coworking", False, True, 95, 4.8),
    ("Sunrise Hotel Lounge", "hotel", False, True, 18, 3.2),
    ("City Park Kiosk", "other", True, False, 6, 2.0),
    ("Quiet Corner Cafe", "cafe", True, True, 35, 4.1),
    ("Tech Hub Campus Library", "campus", True, True, 70, 4.6),
    ("Riverside Cafe", "cafe", False, False, 12, 2.8),
    ("Community Learning Center", "library", True, True, 30, 3.9),
]


class Command(BaseCommand):
    help = "Create demo users, spots and reports around a chosen map point."

    def add_arguments(self, parser):
        parser.add_argument("--lat", type=float, help="Latitude of your city centre")
        parser.add_argument("--lng", type=float, help="Longitude of your city centre")
        parser.add_argument("--city", type=str, default="Your City")

    def handle(self, *args, **opts):
        if opts["lat"] is None or opts["lng"] is None:
            raise CommandError("Give your city centre, e.g.: python manage.py seed_data --lat 31.52 --lng 74.35 --city Lahore")
        random.seed(7)
        users = []
        for name in ["amina", "brian", "chloe", "dawood", "elena"]:
            u, created = User.objects.get_or_create(username=name, defaults={"email": f"{name}@example.com"})
            if created:
                u.set_password("demo12345")
                u.save()
            users.append(u)

        now = timezone.now()
        for tmpl_name, stype, free, outlets, speed, rating in TEMPLATES:
            spot, created = Spot.objects.get_or_create(
                name=tmpl_name, address=f"{opts['city']} (demo data)",
                defaults=dict(
                    spot_type=stype, is_free=free, has_outlets=outlets,
                    price_info="" if free else "Buy something to get the password",
                    latitude=opts["lat"] + random.uniform(-0.03, 0.03),
                    longitude=opts["lng"] + random.uniform(-0.03, 0.03),
                    created_by=random.choice(users),
                ),
            )
            if not created:
                continue
            for _ in range(random.randint(3, 8)):
                r = Report.objects.create(
                    spot=spot, user=random.choice(users),
                    download_mbps=round(max(1, speed * random.uniform(0.7, 1.3)), 1),
                    upload_mbps=round(max(0.5, speed * random.uniform(0.15, 0.4)), 1),
                    rating=max(1, min(5, round(rating + random.uniform(-1, 1)))),
                    comment=random.choice(["", "Stable most of the day", "Slows down at lunch", "Great for video calls", "Drops sometimes"]),
                )
                Report.objects.filter(pk=r.pk).update(created_at=now - timedelta(days=random.uniform(0, 28)))
        # Demo of the "report as outdated" feature: three users flag one spot after its last report.
        demo = Spot.objects.filter(name="Riverside Cafe").first()
        if demo:
            for u in users[:3]:
                OutdatedFlag.objects.get_or_create(spot=demo, user=u)
        self.stdout.write(self.style.SUCCESS("Demo data created. Demo users: amina, brian, chloe, dawood, elena (password: demo12345)"))
