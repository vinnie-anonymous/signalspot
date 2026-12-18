from django.contrib import admin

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
    list_display = ("name", "spot_type", "address", "is_free", "has_outlets", "is_approved", "flags", "created_by", "created_at")
    list_filter = ("spot_type", "is_free", "has_outlets", "is_approved")
    search_fields = ("name", "address")
    inlines = [ReportInline, OutdatedFlagInline]
    actions = ["approve_spots", "hide_spots"]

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
