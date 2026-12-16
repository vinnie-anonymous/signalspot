from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

# --- Reliability score settings (kept in one place so they are easy to explain) ---
RECENT_DAYS = 30        # only reports from the last 30 days count
MIN_REPORTS = 3         # fewer than this -> "Unverified"
DECAY_DAYS = 10         # a report's weight halves when it is 10 days old
SPEED_TARGET_MBPS = 50  # download speed that earns the full speed score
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
          5. Fewer than 3 recent reports -> "Unverified" (not enough evidence).
        """
        reports = list(self.recent_reports())
        count = len(reports)
        if count < MIN_REPORTS:
            return {"verified": False, "count": count, "score": None, "label": "Unverified",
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

        return {"verified": True, "count": count, "score": score, "label": label, "badge": badge,
                "avg_download": round(avg_dl, 1), "avg_upload": round(avg_ul, 1), "avg_rating": round(avg_rating, 1)}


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
