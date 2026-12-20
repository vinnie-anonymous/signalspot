from django.contrib import admin
from django.utils import timezone

from .models import OutdatedFlag, Report, Spot


class ReportInline(admin.TabularInline):
    model = Report
    extra = 0
    fields = ("user", "download_mbps", "upload_mbps", "rating", "comment", "created_at")
    readonly_fields = ("created_at",)


class OutdatedFlagInline(admin.TabularInline):
    model = OutdatedFlag
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Spot)
class SpotAdmin(admin.ModelAdmin):
    list_display = ("name", "spot_type", "address", "is_free", "has_outlets", "is_verified", "is_approved", "flags", "created_by", "created_at")
    list_filter = ("is_verified", "spot_type", "is_free", "has_outlets", "is_approved")
    readonly_fields = ("verified_at", "verified_by")
    search_fields = ("name", "address")
    inlines = [ReportInline, OutdatedFlagInline]
    actions = ["mark_verified", "remove_verified", "approve_spots", "hide_spots"]

    def save_model(self, request, obj, form, change):
        # Ticking/unticking "is verified" in the edit form also records who did it and when.
        if "is_verified" in form.changed_data or (not change and obj.is_verified):
            obj.verified_at = timezone.now() if obj.is_verified else None
            obj.verified_by = request.user if obj.is_verified else None
        super().save_model(request, obj, form, change)

    @admin.action(description="✔ Mark selected spots as verified (I checked them)")
    def mark_verified(self, request, queryset):
        for spot in queryset:
            spot.set_verified(request.user, True)
        self.message_user(request, f"{queryset.count()} spot(s) marked as verified.")

    @admin.action(description="Remove the verified mark")
    def remove_verified(self, request, queryset):
        for spot in queryset:
            spot.set_verified(request.user, False)
        self.message_user(request, f"Verified mark removed from {queryset.count()} spot(s).")

    @admin.display(description="Outdated flags")
    def flags(self, obj):
        return obj.outdated_flag_count()

    @admin.action(description="Approve selected spots")
    def approve_spots(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_approved=True)} spot(s) approved.")

    @admin.action(description="Hide selected spots (spam)")
    def hide_spots(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_approved=False)} spot(s) hidden.")


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("spot", "user", "download_mbps", "upload_mbps", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("spot__name", "user__username", "comment")
