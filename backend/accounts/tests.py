from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta
from .models import OTPCode
from .otp import verify_otp
from .services import create_otp, validate_otp, verify_otp_and_get_customer
from django.urls import reverse
from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client
from unittest.mock import patch

class OTPValidationTests(TestCase):
    def test_otp_cannot_be_reused(self):
        phone = "09123456785"
        code = create_otp(phone)

        first_attempt = validate_otp(phone, code)
        second_attempt = validate_otp(phone, code)

        self.assertTrue(first_attempt)
        self.assertFalse(second_attempt)
    def test_otp_locked_after_five_attempts(self):
        phone = "09123456784"

        code = create_otp(phone)

        otp = OTPCode.objects.get(
            phone_number="+989123456784"
        )

        self.assertTrue(
            verify_otp(otp.phone_number, code, otp.code_hash)
        )
        self.assertGreater(otp.expires_at, timezone.now())
        self.assertFalse(otp.is_used)

        otp.attempts = 5
        otp.save(update_fields=["attempts"])

        self.assertFalse(validate_otp(phone, code))
    def test_expired_otp_is_rejected(self):
        phone = "09123456786"
        code = create_otp(phone)

        otp = OTPCode.objects.get(
            phone_number="+989123456786"
        )

        otp.expires_at = timezone.now() - timedelta(seconds=1)
        otp.save(update_fields=["expires_at"])

        result = validate_otp(phone, code)

        self.assertFalse(result)
    def test_five_wrong_attempts(self):
        phone = "09123456787"
        code = create_otp(phone)

        wrong_code = "000000" if code != "000000" else "111111"

        for _ in range(5):
            self.assertFalse(validate_otp(phone, wrong_code))

        otp = OTPCode.objects.get(
            phone_number="+989123456787"
        )

        self.assertEqual(otp.attempts, 5)
        self.assertFalse(otp.is_used)
        self.assertFalse(validate_otp(phone,code))
    @override_settings(DEBUG=True)
    def test_verify_api_accepts_valid_code_once(self):
        phone = "09123456788"
        code = create_otp(phone)

        url = reverse("otp-verify")
        payload = {
            "phone_number": phone,
            "code": code
        }

        response = self.client.post(
            url,
            payload,
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        otp = OTPCode.objects.get(
            phone_number="+989123456788"
        )

        self.assertTrue(otp.is_used)

        second_response = self.client.post(
            url,
            payload,
            content_type="application/json"
        )

        self.assertEqual(second_response.status_code, 400)
    def test_customer_created_only_after_valid_otp(self):
        User = get_user_model()
        phone = "09123456791"

        code = create_otp(phone)
        wrong_code = "000000" if code != "000000" else "111111"

        result = verify_otp_and_get_customer(phone, wrong_code)

        self.assertIsNone(result)
        self.assertFalse(
            User.objects.filter(phone_number="+989123456791").exists()
        )

        user = verify_otp_and_get_customer(phone, code)

        self.assertIsNotNone(user)
        self.assertEqual(user.phone_number, "+989123456791")
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff)

        self.assertEqual(
            User.objects.filter(phone_number="+989123456791").count(),
            1
        )
    def test_existing_customer_is_reused(self):
        User = get_user_model()
        phone = "09123456792"

        existing_user = User.objects.create_user(
            username="existing_customer_test",
            phone_number="+989123456792",
            password=None
        )

        code = create_otp(phone)

        returned_user = verify_otp_and_get_customer(phone, code)

        self.assertIsNotNone(returned_user)

        self.assertEqual(
            returned_user.pk,
            existing_user.pk
        )

        self.assertEqual(
            User.objects.filter(
                phone_number="+989123456792"
            ).count(),
            1
        )
    @override_settings(DEBUG=True)
    def test_valid_otp_creates_login_session(self):
        phone = "09123456793"
        code = create_otp(phone)

        url = reverse("otp-verify")

        response = self.client.post(
            url,
            {
                "phone_number": phone,
                "code": code
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        User = get_user_model()

        user = User.objects.get(
            phone_number="+989123456793"
        )

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(user.pk)
        )
class CurrentUserAPITests(TestCase):

    def test_logged_in_user_can_view_profile(self):
        User = get_user_model()

        user = User.objects.create_user(
            username="profile_test_user",
            phone_number="+989123456794",
            password=None
        )

        self.client.force_login(user)

        response = self.client.get(
            reverse("current-user")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], user.pk)
        self.assertEqual(
            response.data["phone_number"],
            "+989123456794"
        )

    def test_anonymous_user_cannot_view_profile(self):
        response = self.client.get(
            reverse("current-user")
        )

        self.assertIn(response.status_code, [401, 403])
class LogoutAPITests(TestCase):

    def test_logout_invalidates_session(self):
        User = get_user_model()

        user = User.objects.create_user(
            username="logout_test_customer",
            phone_number="+989123456795",
            password=None
        )

        self.client.force_login(user)

        self.assertIn(SESSION_KEY, self.client.session)

        response = self.client.post(
            reverse("logout")
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(SESSION_KEY, self.client.session)

        profile_response = self.client.get(
            reverse("current-user")
        )

        self.assertIn(profile_response.status_code, [401, 403])
    def test_logout_without_csrf_is_rejected(self):
        User = get_user_model()

        user = User.objects.create_user(
            username="csrf_test_customer",
            phone_number="+989123456796",
            password=None
        )

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(user)

        response = csrf_client.post(
            reverse("logout")
        )

        self.assertEqual(response.status_code, 403)

        self.assertIn(
            SESSION_KEY,
            csrf_client.session
        )
    def test_logout_with_valid_csrf_token(self):
        User = get_user_model()

        user = User.objects.create_user(
            username="csrf_valid_customer",
            phone_number="+989123456797",
            password=None
        )

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(user)

        csrf_response = csrf_client.get(
            reverse("csrf-token")
        )

        self.assertEqual(csrf_response.status_code, 200)
        self.assertIn("csrftoken", csrf_client.cookies)

        token = csrf_client.cookies["csrftoken"].value

        response = csrf_client.post(
            reverse("logout"),
            HTTP_X_CSRFTOKEN=token
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(SESSION_KEY, csrf_client.session)

        profile_response = csrf_client.get(
            reverse("current-user")
        )

        self.assertIn(profile_response.status_code, [401, 403])
class OTPRequestSecurityTests(TestCase):

    @override_settings(DEBUG=True)
    def test_otp_request_cooldown(self):
        url = reverse("otp-request")

        payload = {
            "phone_number": "09123456798"
        }

        first_response = self.client.post(
            url,
            payload,
            content_type="application/json"
        )

        self.assertEqual(first_response.status_code, 202)

        second_response = self.client.post(
            url,
            payload,
            content_type="application/json"
        )

        self.assertEqual(second_response.status_code, 429)

        self.assertEqual(
            OTPCode.objects.filter(
                phone_number="+989123456798"
            ).count(),
            1
        )
    @override_settings(DEBUG=True)
    def test_ip_rate_limit(self):
        url = reverse("otp-request")
        test_ip = "192.0.2.25"

        for i in range(10):
            phone = f"09123456{i:03d}"

            response = self.client.post(
                url,
                {"phone_number": phone},
                content_type="application/json",
                REMOTE_ADDR=test_ip
            )

            self.assertEqual(response.status_code, 202)

        blocked_response = self.client.post(
            url,
            {"phone_number": "09123456010"},
            content_type="application/json",
            REMOTE_ADDR=test_ip
        )

        self.assertEqual(blocked_response.status_code, 429)

        self.assertFalse(
            OTPCode.objects.filter(
                phone_number="+989123456010"
            ).exists()
        )
    @override_settings(DEBUG=True)
    def test_otp_verify_ip_rate_limit(self):
        url = reverse("otp-verify")
        test_ip = "203.0.113.77"

        payload = {
            "phone_number": "09123456789",
            "code": "123456"
        }

        for _ in range(30):
            response = self.client.post(
                url,
                payload,
                content_type="application/json",
                REMOTE_ADDR=test_ip
            )

            self.assertEqual(response.status_code, 400)

        blocked_response = self.client.post(
            url,
            payload,
            content_type="application/json",
            REMOTE_ADDR=test_ip
        )

        self.assertEqual(blocked_response.status_code, 429)
class OTPLoginFlowTests(TestCase):

    @override_settings(DEBUG=True)
    def test_complete_login_flow(self):
        phone = "09123456770"
        test_ip = "192.0.2.150"

        with patch("accounts.views.send_otp_sms") as mock_sms:
            response = self.client.post(
                reverse("otp-request"),
                {"phone_number": phone},
                content_type="application/json",
                REMOTE_ADDR=test_ip
            )

        self.assertEqual(response.status_code, 202)
        mock_sms.assert_called_once()

        sent_phone, sent_code = mock_sms.call_args.args

        self.assertEqual(sent_phone, "+989123456770")

        verify_response = self.client.post(
            reverse("otp-verify"),
            {"phone_number": phone, "code": sent_code},
            content_type="application/json",
            REMOTE_ADDR=test_ip
        )

        self.assertEqual(verify_response.status_code, 200)

        profile_response = self.client.get(
            reverse("current-user")
        )

        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(
            profile_response.data["phone_number"],
            "+989123456770"
        )