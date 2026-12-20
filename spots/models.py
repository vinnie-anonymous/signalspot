from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

# --- Reliability score settings (kept in one place so they are easy to explain) ---
RECENT_DAYS = 30        # only reports from the last 30 days count
MIN_REPORTS = 3         # fewer than this -> "Unrated"
DECAY_DAYS = 10         # a report's weight halves when it is 10 days old
SPEED_TARGET_MBPS = 50  # download speed that earns the full speed score
OUTDATED_FLAG_THRESHOLD = 3  # this many 'outdated' flags (since the last report) -> warning badge
SPEED_POINTS = 60       # speed is worth 60 points ...
RATING_POINTS = 40      # ... and the 1-5 user rating is worth 40


class Spot(models.Model):
    class SpotType(models.TextChoices):
        CAFE = "cafe", "Cafe / Restaurant"
        LIBRARY = "library", "Library"
        CAMPUS = "campus", "Campus"
        COWORKING = "coworking", "Co-working space"
        HOTEL = "hotel", "Hotel / Lounge"
        OTHER = "other", "Other"

    name = models.CharField(max_length=120)
    spot_type = models.CharField(max_length=20, choices=SpotType.choices, default=SpotType.CAFE)
    address = models.CharField(max_length=255)
    latitude = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    is_free = models.BooleanField(default=True, help_text="Is the WiFi free to use?")
    price_info = models.CharField(max_length=120, blank=True, help_text="e.g. 'Buy a coffee for the password'")
    has_outlets = models.BooleanField(default=False, help_text="Power outlets available?")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="spots")
    created_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=True, help_text="Untick to hide a spam spot without deleting it.")
    is_verified = models.BooleanField(
        default=False, help_text="Tick after an admin has visited or checked this place in person.")
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="verified_spots")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("spot_detail", args=[self.pk])

    def recent_reports(self):
        cutoff = timezone.now() - timedelta(days=RECENT_DAYS)
        return self.reports.filter(created_at__gte=cutoff)

    def reliability(self):
        """Return a dict describing this spot's reliability.

        Formula (explain this in your report):
          1. Take reports from the last 30 days.
          2. Give each report a weight = 1 / (1 + age_in_days / 10), so newer reports count more.
          3. Weighted average download speed and weighted average rating.
          4. score = min(avg_download / 50, 1) * 60 + (avg_rating / 5) * 40   -> 0-100
          5. Fewer than 3 recent reports -> "Unrated" (not enough evidence).
        """
        reports = list(self.recent_reports())
        count = len(reports)
        if count < MIN_REPORTS:
            return {"verified": False, "count": count, "score": None, "label": "Unrated", "bars": 0,
                    "badge": "secondary", "avg_download": None, "avg_upload": None, "avg_rating": None}

        now = timezone.now()
        weights = [1 / (1 + ((now - r.created_at).total_seconds() / 86400) / DECAY_DAYS) for r in reports]
        total = sum(weights)

        def weighted_avg(attr):
            return sum(getattr(r, attr) * w for r, w in zip(reports, weights)) / total

        avg_dl = weighted_avg("download_mbps")
        avg_ul = weighted_avg("upload_mbps")
        avg_rating = weighted_avg("rating")
        score = round(min(avg_dl / SPEED_TARGET_MBPS, 1) * SPEED_POINTS + (avg_rating / 5) * RATING_POINTS)

        if score >= 80:
            label, badge = "Excellent", "success"
        elif score >= 60:
            label, badge = "Good", "primary"
        elif score >= 40:
            label, badge = "Fair", "warning"
        else:
            label, badge = "Poor", "danger"

        bars = 4 if score >= 80 else 3 if score >= 60 else 2 if score >= 40 else 1  # WiFi-style signal bars

        return {"verified": True, "count": count, "score": score, "label": label, "badge": badge, "bars": bars,
                "avg_download": round(avg_dl, 1), "avg_upload": round(avg_ul, 1), "avg_rating": round(avg_rating, 1)}

    def set_verified(self, user, value=True):
        """Mark the place as checked (or remove the mark), remembering who did it and when."""
        self.is_verified = value
        self.verified_at = timezone.now() if value else None
        self.verified_by = user if value else None
        self.save(update_fields=["is_verified", "verified_at", "verified_by"])

    # --- "Report as outdated" feature ---
    def _last_report_time(self):
        return self.reports.order_by("-created_at").values_list("created_at", flat=True).first()

    def _flags_since_last_report(self):
        """Flags only count until someone submits a fresh report, which 'clears' the doubt."""
        flags = self.outdated_flags.all()
        last = self._last_report_time()
        return flags.filter(created_at__gt=last) if last else flags

    def outdated_flag_count(self):
        return self._flags_since_last_report().count()

    def is_possibly_outdated(self):
        return self.outdated_flag_count() >= OUTDATED_FLAG_THRESHOLD

    def user_has_flagged(self, user):
        return self._flags_since_last_report().filter(user=user).exists()


class Report(models.Model):
    spot = models.ForeignKey(Spot, on_delete=models.CASCADE, related_name="reports")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    download_mbps = models.FloatField(
        "Download speed (Mbps)", validators=[MinValueValidator(0.1), MaxValueValidator(1000)])
    upload_mbps = models.FloatField(
        "Upload speed (Mbps)", validators=[MinValueValidator(0.1), MaxValueValidator(1000)])
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.spot} - {self.download_mbps} Mbps by {self.user}"


class OutdatedFlag(models.Model):
    """A user saying 'this spot's WiFi info may no longer be true'. One flag per user per spot."""
    spot = models.ForeignKey(Spot, on_delete=models.CASCADE, related_name="outdated_flags")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="outdated_flags")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["spot", "user"], name="one_flag_per_user_per_spot")]

    def __str__(self):
        return f"{self.user} flagged {self.spot} as outdated"
