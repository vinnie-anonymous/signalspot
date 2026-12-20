from django import forms
from django.utils import timezone

from .models import Report, Spot


class SpotForm(forms.ModelForm):
    class Meta:
        model = Spot
        fields = ["name", "spot_type", "address", "latitude", "longitude", "is_free", "price_info", "has_outlets"]
        widgets = {
            "latitude": forms.NumberInput(attrs={"step": "any", "id": "id_latitude"}),
            "longitude": forms.NumberInput(attrs={"step": "any", "id": "id_longitude"}),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 3:
            raise forms.ValidationError("Enter a spot name of at least 3 characters.")
        return name

    def clean(self):
        cleaned = super().clean()
        name, address = cleaned.get("name"), cleaned.get("address")
        if name and address and Spot.objects.filter(name__iexact=name, address__iexact=address).exists():
            raise forms.ValidationError("This spot has already been added.")
        if cleaned.get("is_free") is False and not cleaned.get("price_info"):
            self.add_error("price_info", "Describe how much it costs.")
        return cleaned


class ReportForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[("", "Select a rating")] + [(i, f"{i} / 5") for i in range(5, 0, -1)],
        coerce=int, empty_value=None, label="Overall reliability rating")

    class Meta:
        model = Report
        fields = ["download_mbps", "upload_mbps", "rating", "comment"]
        widgets = {
            "download_mbps": forms.NumberInput(attrs={"step": "0.1", "placeholder": "e.g. 24.5"}),
            "upload_mbps": forms.NumberInput(attrs={"step": "0.1", "placeholder": "e.g. 8.2"}),
            "comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Optional: crowded? drops at lunch time?"}),
        }

    def __init__(self, *args, user=None, spot=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.spot = spot

    def clean(self):
        cleaned = super().clean()
        # Anti-spam rule: one report per user per spot per day.
        if self.user and self.spot:
            today = timezone.localdate()
            if Report.objects.filter(user=self.user, spot=self.spot, created_at__date=today).exists():
                raise forms.ValidationError("You have already submitted a report for this spot today. You can report again tomorrow.")
        return cleaned
