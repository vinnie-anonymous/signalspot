import os
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Report, Spot


def make_spot(**kw):
    defaults = dict(name="Test Cafe", address="1 Main St", latitude=10.0, longitude=20.0)
    defaults.update(kw)
    return Spot.objects.create(**defaults)


def make_report(spot, user, dl=40, rating=4, days_ago=1):
    r = Report.objects.create(spot=spot, user=user, download_mbps=dl, upload_mbps=10, rating=rating)
    Report.objects.filter(pk=r.pk).update(created_at=timezone.now() - timedelta(days=days_ago))
    return r


class ReliabilityTests(TestCase):
    def setUp(self):
        self.users = [User.objects.create_user(f"u{i}", password="pw12345!x") for i in range(4)]
        self.spot = make_spot()

    def test_unverified_with_few_reports(self):
        make_report(self.spot, self.users[0])
        make_report(self.spot, self.users[1])
        rel = self.spot.reliability()
        self.assertFalse(rel["verified"])
        self.assertEqual(rel["label"], "Unverified")

    def test_verified_with_three_reports(self):
        for u in self.users[:3]:
            make_report(self.spot, u, dl=60, rating=5)
        rel = self.spot.reliability()
        self.assertTrue(rel["verified"])
        self.assertEqual(rel["score"], 100)
        self.assertEqual(rel["label"], "Excellent")

    def test_old_reports_are_ignored(self):
        for u in self.users[:3]:
            make_report(self.spot, u, days_ago=45)
        self.assertFalse(self.spot.reliability()["verified"])

    def test_newer_reports_weigh_more(self):
        make_report(self.spot, self.users[0], dl=10, days_ago=25)
        make_report(self.spot, self.users[1], dl=10, days_ago=25)
        make_report(self.spot, self.users[2], dl=100, days_ago=0.1)
        self.assertGreater(self.spot.reliability()["avg_download"], 40)  # plain mean would be 40


class ViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", password="pw12345!x")
        self.spot = make_spot()

    def test_public_pages_load(self):
        for name in ["home", "spot_list", "map"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertEqual(self.client.get(self.spot.get_absolute_url()).status_code, 200)

    def test_add_spot_requires_login(self):
        resp = self.client.get(reverse("add_spot"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp["Location"])

    def test_add_spot_validation(self):
        self.client.login(username="tester", password="pw12345!x")
        resp = self.client.post(reverse("add_spot"), {
            "name": "Bad", "spot_type": "cafe", "address": "x", "latitude": 999, "longitude": 0})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Spot.objects.count(), 1)

    def test_paid_spot_needs_price_info(self):
        self.client.login(username="tester", password="pw12345!x")
        resp = self.client.post(reverse("add_spot"), {
            "name": "Paid Place", "spot_type": "cafe", "address": "2 St", "latitude": 1, "longitude": 1})
        self.assertEqual(Spot.objects.count(), 1)  # is_free unchecked + no price_info -> rejected

    def test_one_report_per_day(self):
        self.client.login(username="tester", password="pw12345!x")
        data = {"download_mbps": 30, "upload_mbps": 5, "rating": 4, "comment": ""}
        url = reverse("add_report", args=[self.spot.pk])
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 200)  # rejected, form re-shown
        self.assertEqual(Report.objects.count(), 1)

    def test_unrealistic_speed_rejected(self):
        self.client.login(username="tester", password="pw12345!x")
        resp = self.client.post(reverse("add_report", args=[self.spot.pk]),
                                {"download_mbps": 99999, "upload_mbps": 5, "rating": 4})
        self.assertEqual(Report.objects.count(), 0)

    def test_hidden_spot_not_visible(self):
        self.spot.is_approved = False
        self.spot.save()
        self.assertEqual(self.client.get(self.spot.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(reverse("spots_api")).json()["count"], 0)

    def test_api_and_filters(self):
        other = make_spot(name="Paid Lounge", is_free=False, price_info="$2")
        data = self.client.get(reverse("spots_api")).json()
        self.assertEqual(data["count"], 2)
        data = self.client.get(reverse("spots_api"), {"price": "paid"}).json()
        self.assertEqual([s["name"] for s in data["spots"]], ["Paid Lounge"])

    def test_signup_creates_user_and_logs_in(self):
        resp = self.client.post(reverse("signup"), {
            "username": "newbie", "email": "n@example.com", "password1": "Str0ng!pass99", "password2": "Str0ng!pass99"})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(username="newbie").exists())


from .models import OutdatedFlag
from .utils import haversine_km


class DistanceTests(TestCase):
    def test_haversine_nairobi_mombasa(self):
        km = haversine_km(-1.2921, 36.8219, -4.0435, 39.6682)
        self.assertAlmostEqual(km, 440, delta=15)

    def test_haversine_same_point_is_zero(self):
        self.assertEqual(haversine_km(5, 5, 5, 5), 0)

    def test_sort_by_distance(self):
        far = make_spot(name="Far Spot", address="a", latitude=-4.04, longitude=39.66)
        near = make_spot(name="Near Spot", address="b", latitude=-1.30, longitude=36.82)
        resp = self.client.get(reverse("spot_list"), {"sort": "distance", "lat": -1.2921, "lng": 36.8219})
        names = [s.name for s in resp.context["page"]]
        self.assertEqual(names, ["Near Spot", "Far Spot"])
        self.assertLess(resp.context["page"][0].distance_km, 5)

    def test_distance_sort_without_location_falls_back(self):
        make_spot()
        resp = self.client.get(reverse("spot_list"), {"sort": "distance"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["distance_note"])

    def test_invalid_coordinates_ignored(self):
        make_spot()
        resp = self.client.get(reverse("spot_list"), {"sort": "distance", "lat": 999, "lng": 0})
        self.assertTrue(resp.context["distance_note"])


class OutdatedFlagTests(TestCase):
    def setUp(self):
        self.users = [User.objects.create_user(f"f{i}", password="pw12345!x") for i in range(4)]
        self.spot = make_spot()
        make_report(self.spot, self.users[3], days_ago=2)

    def flag(self, user):
        self.client.login(username=user.username, password="pw12345!x")
        return self.client.post(reverse("flag_outdated", args=[self.spot.pk]))

    def test_requires_login_and_post(self):
        self.assertEqual(self.client.post(reverse("flag_outdated", args=[self.spot.pk])).status_code, 302)
        self.assertEqual(OutdatedFlag.objects.count(), 0)
        self.client.login(username="f0", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("flag_outdated", args=[self.spot.pk])).status_code, 405)

    def test_three_flags_make_spot_possibly_outdated(self):
        for u in self.users[:2]:
            self.flag(u)
        self.assertFalse(self.spot.is_possibly_outdated())
        self.flag(self.users[2])
        self.assertTrue(self.spot.is_possibly_outdated())

    def test_one_flag_per_user(self):
        self.flag(self.users[0])
        self.flag(self.users[0])
        self.assertEqual(OutdatedFlag.objects.count(), 1)

    def test_new_report_clears_flags(self):
        for u in self.users[:3]:
            self.flag(u)
        self.assertTrue(self.spot.is_possibly_outdated())
        Report.objects.create(spot=self.spot, user=self.users[0], download_mbps=20, upload_mbps=5, rating=4)
        self.assertFalse(self.spot.is_possibly_outdated())

    def test_badge_shown_on_detail_page(self):
        for u in self.users[:3]:
            self.flag(u)
        resp = self.client.get(self.spot.get_absolute_url())
        self.assertContains(resp, "Possibly outdated")
        self.assertTrue(resp.context["possibly_outdated"])


class ChartTests(TestCase):
    def test_chart_needs_two_days(self):
        u = User.objects.create_user("c1", password="pw12345!x")
        spot = make_spot()
        make_report(spot, u, days_ago=1)
        resp = self.client.get(spot.get_absolute_url())
        self.assertNotContains(resp, 'id="speedChart"')
        u2 = User.objects.create_user("c2", password="pw12345!x")
        make_report(spot, u2, dl=80, days_ago=5)
        resp = self.client.get(spot.get_absolute_url())
        self.assertContains(resp, 'id="speedChart"')
        data = resp.context["chart_data"]
        self.assertEqual(len(data["labels"]), 2)
        self.assertEqual(data["download"], [80.0, 40.0])  # oldest day first

    def test_same_day_reports_are_averaged(self):
        spot = make_spot()
        for i, dl in enumerate([20, 40]):
            make_report(spot, User.objects.create_user(f"d{i}", password="pw12345!x"), dl=dl, days_ago=1)
        make_report(spot, User.objects.create_user("d9", password="pw12345!x"), dl=10, days_ago=4)
        data = self.client.get(spot.get_absolute_url()).context["chart_data"]
        self.assertEqual(data["download"], [10.0, 30.0])


class FrontendAssetTests(TestCase):
    def test_pages_load_main_js_and_theme_toggle(self):
        resp = self.client.get(reverse("home"))
        self.assertContains(resp, "js/main.js")
        self.assertContains(resp, 'id="theme-toggle"')
        self.assertContains(resp, 'id="rotator"')

    def test_static_files_exist(self):
        from django.contrib.staticfiles import finders
        self.assertIsNotNone(finders.find("js/main.js"))
        self.assertIsNotNone(finders.find("css/style.css"))


class EffectsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("fx", password="pw12345!x")
        self.spot = make_spot()

    def test_signal_bars_levels(self):
        self.assertEqual(self.spot.reliability()["bars"], 0)  # unverified
        users = [User.objects.create_user(f"b{i}", password="pw12345!x") for i in range(3)]
        for u in users:
            make_report(self.spot, u, dl=60, rating=5)
        self.assertEqual(self.spot.reliability()["bars"], 4)
        spot2 = make_spot(name="Slow Place", address="s")
        for u in users:
            make_report(spot2, u, dl=3, rating=1)
        self.assertEqual(spot2.reliability()["bars"], 1)

    def test_cards_render_signal_bars(self):
        self.assertContains(self.client.get(reverse("spot_list")), "signal-bars")

    def test_report_form_has_gauge(self):
        self.client.login(username="fx", password="pw12345!x")
        resp = self.client.get(reverse("add_report", args=[self.spot.pk]))
        self.assertContains(resp, 'id="speed-gauge"')
        self.assertContains(resp, 'id="id_download_mbps"')

    def test_map_page_has_sidebar_and_effects_js(self):
        resp = self.client.get(reverse("map"))
        self.assertContains(resp, 'id="map-list"')
        self.assertContains(resp, "js/effects.js")

    def test_celebration_shown_once_after_report(self):
        self.client.login(username="fx", password="pw12345!x")
        resp = self.client.post(reverse("add_report", args=[self.spot.pk]),
                                {"download_mbps": 30, "upload_mbps": 5, "rating": 4, "comment": ""}, follow=True)
        self.assertContains(resp, "data-celebrate")
        resp = self.client.get(self.spot.get_absolute_url())
        self.assertNotContains(resp, "data-celebrate")  # does not repeat on refresh

    def test_no_celebration_for_failed_report(self):
        self.client.login(username="fx", password="pw12345!x")
        self.client.post(reverse("add_report", args=[self.spot.pk]), {"download_mbps": 99999, "upload_mbps": 5, "rating": 4})
        self.assertNotContains(self.client.get(self.spot.get_absolute_url()), "data-celebrate")

    def test_static_effects_file_exists(self):
        from django.contrib.staticfiles import finders
        self.assertIsNotNone(finders.find("js/effects.js"))


class ExtrasTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ex", password="pw12345!x")
        self.spot = make_spot()

    def test_rating_must_be_chosen(self):
        self.client.login(username="ex", password="pw12345!x")
        resp = self.client.post(reverse("add_report", args=[self.spot.pk]),
                                {"download_mbps": 20, "upload_mbps": 5, "comment": ""})
        self.assertEqual(resp.status_code, 200)       # form shown again with an error
        self.assertEqual(Report.objects.count(), 0)

    def test_report_form_select_has_blank_first_choice(self):
        self.client.login(username="ex", password="pw12345!x")
        resp = self.client.get(reverse("add_report", args=[self.spot.pk]))
        self.assertContains(resp, "Select a rating")

    def test_home_has_hero_glow(self):
        self.assertContains(self.client.get(reverse("home")), "hero-glow")

    def test_map_has_skeleton_placeholders(self):
        self.assertContains(self.client.get(reverse("map")), 'id="map-skeleton"')

    def test_effects_js_contains_new_features(self):
        from django.contrib.staticfiles import finders
        code = open(finders.find("js/effects.js")).read()
        for marker in ("star-rating", "tilting", "hero-glow", "nav-hidden"):
            self.assertIn(marker, code)


class HeroVideoTests(TestCase):
    def test_home_has_video_with_poster_and_source(self):
        resp = self.client.get(reverse("home"))
        self.assertContains(resp, 'id="hero-video"')
        self.assertContains(resp, "media/hero-network.mp4")
        self.assertContains(resp, "media/hero-poster.jpg")

    def test_video_files_exist_and_are_small(self):
        from django.contrib.staticfiles import finders
        video = finders.find("media/hero-network.mp4")
        self.assertIsNotNone(video)
        self.assertIsNotNone(finders.find("media/hero-poster.jpg"))
        self.assertLess(os.path.getsize(video), 6_000_000)  # keep page weight reasonable

    def test_video_attached_by_javascript_only_when_allowed(self):
        from django.contrib.staticfiles import finders
        code = open(finders.find("js/effects.js")).read()
        for marker in ("hero-video", "saveData", "reduceMotion", "IntersectionObserver"):
            self.assertIn(marker, code)


from django.core.management import call_command


class ClearDemoDataTests(TestCase):
    def test_removes_only_demo_data(self):
        call_command("seed_data", "--lat=1", "--lng=1", "--city=Testville", verbosity=0)
        self.assertGreater(Spot.objects.count(), 0)
        me = User.objects.create_superuser("owner", "o@example.com", "pw12345!x")
        mine = make_spot(name="My Real Spot", address="Real Street 1", created_by=me)
        make_report(mine, me, dl=25)

        call_command("clear_demo_data", "--yes", verbosity=0)

        self.assertEqual(list(Spot.objects.values_list("name", flat=True)), ["My Real Spot"])
        self.assertEqual(Report.objects.count(), 1)
        self.assertEqual(list(User.objects.values_list("username", flat=True)), ["owner"])
        self.assertEqual(OutdatedFlag.objects.count(), 0)

    def test_staff_user_with_demo_name_is_kept(self):
        User.objects.create_superuser("amina", "a@example.com", "pw12345!x")
        call_command("clear_demo_data", "--yes", verbosity=0)
        self.assertTrue(User.objects.filter(username="amina").exists())
