from datetime import timedelta
from statistics import mean

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ReportForm, SpotForm
from .models import MIN_REPORTS, OUTDATED_FLAG_THRESHOLD, RECENT_DAYS, OutdatedFlag, Report, Spot
from .utils import haversine_km

CHART_DAYS = 60  # the speed chart looks back this far


def _annotated_spots():
    """Approved spots, each annotated with its recent average download speed and report count."""
    cutoff = timezone.now() - timedelta(days=RECENT_DAYS)
    recent = Q(reports__created_at__gte=cutoff)
    return Spot.objects.filter(is_approved=True).annotate(
        avg_dl=Avg("reports__download_mbps", filter=recent),
        n_recent=Count("reports", filter=recent),
    )


def _decorate(spots):
    """Attach the score and 'possibly outdated' flag so templates can show them."""
    for s in spots:
        s.rel = s.reliability()
        s.possibly_outdated = s.is_possibly_outdated()
    return spots


def _parse_coords(params):
    """Read the visitor's lat/lng from the query string; return (lat, lng) or None if missing/invalid."""
    try:
        lat, lng = float(params.get("lat", "")), float(params.get("lng", ""))
    except ValueError:
        return None
    if -90 <= lat <= 90 and -180 <= lng <= 180:
        return lat, lng
    return None


def _apply_filters(params, qs):
    q = params.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(address__icontains=q))
    spot_type = params.get("type", "")
    if spot_type:
        qs = qs.filter(spot_type=spot_type)
    price = params.get("price", "")
    if price == "free":
        qs = qs.filter(is_free=True)
    elif price == "paid":
        qs = qs.filter(is_free=False)
    if params.get("outlets") == "1":
        qs = qs.filter(has_outlets=True)
    if params.get("verified") == "1":
        qs = qs.filter(is_verified=True)
    try:
        min_speed = float(params.get("min_speed", ""))
        qs = qs.filter(avg_dl__gte=min_speed)
    except ValueError:
        pass
    sort = params.get("sort", "speed")
    if sort == "new":
        qs = qs.order_by("-created_at")
    elif sort == "name":
        qs = qs.order_by("name")
    else:  # "speed", and "distance" before it is sorted in Python
        qs = qs.order_by(F("avg_dl").desc(nulls_last=True), "name")
    return qs


def _chart_data(spot):
    """Daily average download/upload speeds for the last CHART_DAYS days, ready for Chart.js."""
    cutoff = timezone.now() - timedelta(days=CHART_DAYS)
    days = {}
    for r in spot.reports.filter(created_at__gte=cutoff).order_by("created_at"):
        days.setdefault(timezone.localtime(r.created_at).date(), []).append(r)
    labels, download, upload = [], [], []
    for day in sorted(days):
        rs = days[day]
        labels.append(day.strftime("%d %b"))
        download.append(round(mean(r.download_mbps for r in rs), 1))
        upload.append(round(mean(r.upload_mbps for r in rs), 1))
    return {"labels": labels, "download": download, "upload": upload}


def home(request):
    qs = _annotated_spots()
    top = list(qs.filter(n_recent__gte=MIN_REPORTS).order_by(F("avg_dl").desc(nulls_last=True))[:6])
    _decorate(top)
    context = {
        "top_spots": top,
        "spot_count": Spot.objects.filter(is_approved=True).count(),
        "report_count": Report.objects.count(),
    }
    return render(request, "home.html", context)


def spot_list(request):
    qs = _apply_filters(request.GET, _annotated_spots())
    sort = request.GET.get("sort", "speed")
    user_pos = _parse_coords(request.GET)
    distance_note = False

    if sort == "distance" and user_pos:
        items = list(qs)
        for s in items:
            s.distance_km = round(haversine_km(user_pos[0], user_pos[1], s.latitude, s.longitude), 1)
        items.sort(key=lambda s: s.distance_km)
        source = items
    else:
        source = qs
        distance_note = sort == "distance"  # asked for distance but no location was given

    page = Paginator(source, 9).get_page(request.GET.get("page"))
    _decorate(page)
    params = request.GET.copy()
    params.pop("page", None)
    context = {
        "page": page,
        "querystring": params.urlencode(),
        "types": Spot.SpotType.choices,
        "f": request.GET,
        "distance_note": distance_note,
    }
    return render(request, "spots/spot_list.html", context)


def spot_detail(request, pk):
    spot = get_object_or_404(Spot, pk=pk, is_approved=True)
    user = request.user
    already_reported = user.is_authenticated and spot.reports.filter(
        user=user, created_at__date=timezone.localdate()).exists()
    context = {
        "spot": spot,
        "rel": spot.reliability(),
        "reports": spot.reports.select_related("user")[:20],
        "already_reported": already_reported,
        "chart_data": _chart_data(spot),
        "chart_days": CHART_DAYS,
        "possibly_outdated": spot.is_possibly_outdated(),
        "already_flagged": user.is_authenticated and spot.user_has_flagged(user),
        "flag_threshold": OUTDATED_FLAG_THRESHOLD,
        "celebrate": request.session.pop("celebrate_report", False),
    }
    return render(request, "spots/spot_detail.html", context)


@login_required
@require_POST
def toggle_verified(request, pk):
    """Staff only: mark a place as checked in person (or remove the mark)."""
    if not request.user.is_staff:
        raise PermissionDenied
    spot = get_object_or_404(Spot, pk=pk, is_approved=True)
    spot.set_verified(request.user, not spot.is_verified)
    messages.success(request, "Spot marked as verified." if spot.is_verified else "Verified mark removed.")
    return redirect(spot)


@login_required
@require_POST
def flag_outdated(request, pk):
    spot = get_object_or_404(Spot, pk=pk, is_approved=True)
    if spot.user_has_flagged(request.user):
        messages.info(request, "You have already flagged this spot. A new speed report resets the flags.")
    else:
        OutdatedFlag.objects.update_or_create(
            spot=spot, user=request.user, defaults={"created_at": timezone.now()})
        messages.success(request, "Your flag has been recorded. Thank you.")
    return redirect(spot)


@login_required
def add_spot(request):
    form = SpotForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        spot = form.save(commit=False)
        spot.created_by = request.user
        spot.save()
        messages.success(request, "Spot added. You can now submit its first speed report.")
        return redirect("add_report", pk=spot.pk)
    return render(request, "spots/spot_form.html", {"form": form})


@login_required
def add_report(request, pk):
    spot = get_object_or_404(Spot, pk=pk, is_approved=True)
    form = ReportForm(request.POST or None, user=request.user, spot=spot)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.spot = spot
        report.user = request.user
        report.save()
        messages.success(request, "Your report has been recorded. Thank you.")
        request.session["celebrate_report"] = True  # the spot page shows confetti once
        return redirect(spot)
    return render(request, "spots/report_form.html", {"form": form, "spot": spot})


def map_view(request):
    return render(request, "spots/map.html", {"types": Spot.SpotType.choices})


def spots_api(request):
    """JSON endpoint used by the Leaflet map. Supports the same filters as the list page."""
    qs = _apply_filters(request.GET, _annotated_spots())[:500]
    data = []
    for s in qs:
        rel = s.reliability()
        data.append({
            "id": s.pk, "name": s.name, "type": s.get_spot_type_display(), "address": s.address,
            "lat": s.latitude, "lng": s.longitude, "is_free": s.is_free, "has_outlets": s.has_outlets,
            "score": rel["score"], "label": rel["label"], "avg_download": rel["avg_download"],
            "reports": rel["count"], "verified": s.is_verified, "possibly_outdated": s.is_possibly_outdated(), "url": s.get_absolute_url(),
        })
    return JsonResponse({"count": len(data), "spots": data})
