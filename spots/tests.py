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
