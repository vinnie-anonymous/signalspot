from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ReportForm, SpotForm
from .models import MIN_REPORTS, RECENT_DAYS, Report, Spot


def _annotated_spots():
    """Approved spots, each annotated with its recent average download speed and report count."""
    cutoff = timezone.now() - timedelta(days=RECENT_DAYS)
    recent = Q(reports__created_at__gte=cutoff)
    return Spot.objects.filter(is_approved=True).annotate(
        avg_dl=Avg("reports__download_mbps", filter=recent),
        n_recent=Count("reports", filter=recent),
    )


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
    else:
        qs = qs.order_by(F("avg_dl").desc(nulls_last=True), "name")
    return qs


def home(request):
    qs = _annotated_spots()
    top = list(qs.filter(n_recent__gte=MIN_REPORTS).order_by(F("avg_dl").desc(nulls_last=True))[:6])
    for s in top:
        s.rel = s.reliability()
    context = {
        "top_spots": top,
        "spot_count": Spot.objects.filter(is_approved=True).count(),
        "report_count": Report.objects.count(),
    }
    return render(request, "home.html", context)


def spot_list(request):
    qs = _apply_filters(request.GET, _annotated_spots())
    page = Paginator(qs, 9).get_page(request.GET.get("page"))
    for s in page:
        s.rel = s.reliability()
    params = request.GET.copy()
    params.pop("page", None)
    context = {
        "page": page,
        "querystring": params.urlencode(),
        "types": Spot.SpotType.choices,
        "f": request.GET,
    }
    return render(request, "spots/spot_list.html", context)


def spot_detail(request, pk):
    spot = get_object_or_404(Spot, pk=pk, is_approved=True)
    already_reported = (
        request.user.is_authenticated
        and spot.reports.filter(user=request.user, created_at__date=timezone.localdate()).exists()
    )
    context = {
        "spot": spot,
        "rel": spot.reliability(),
        "reports": spot.reports.select_related("user")[:20],
        "already_reported": already_reported,
    }
    return render(request, "spots/spot_detail.html", context)


@login_required
def add_spot(request):
    form = SpotForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        spot = form.save(commit=False)
        spot.created_by = request.user
        spot.save()
        messages.success(request, "Spot added! Now be the first to report its speed.")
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
        messages.success(request, "Thanks! Your report has been added.")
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
            "reports": rel["count"], "url": s.get_absolute_url(),
        })
    return JsonResponse({"count": len(data), "spots": data})
