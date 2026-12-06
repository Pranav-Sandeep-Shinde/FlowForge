from django.urls import path

from .views import CsrfView, LoginView, LogoutView, MeView, RegisterView

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="identity-csrf"),
    path("register/", RegisterView.as_view(), name="identity-register"),
    path("login/", LoginView.as_view(), name="identity-login"),
    path("logout/", LogoutView.as_view(), name="identity-logout"),
    path("me/", MeView.as_view(), name="identity-me"),
]
