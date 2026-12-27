from django.urls import path
from .views import csrf_cookie_view
from .views import PhoneValidationView, OTPRequestView, OTPVerifyView, CurrentUserView,LogoutView

urlpatterns = [
    path(
        "phone/validate/",
        PhoneValidationView.as_view(),
        name="phone-validate"
    ),
    path(
        "otp/request/",
        OTPRequestView.as_view(),
        name="otp-request"
    ),
        path(
        "otp/verify/",
        OTPVerifyView.as_view(),
        name="otp-verify"
    ),
    path(
        "me/",
        CurrentUserView.as_view(),
        name="current-user"
    ),
    path(
        "logout/",
        LogoutView.as_view(),
        name="logout"
    ),
    path(
        "csrf/",
        csrf_cookie_view,
        name="csrf-token"
    ),
]
