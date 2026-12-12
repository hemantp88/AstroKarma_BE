from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from core.views import home
from consultations.views import ConsultantListView

urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path("api/v1/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/wallet/", include("wallets.urls")),
    path("api/v1/consultants/", ConsultantListView.as_view(), name="consultant-list"),
    path("api/v1/sessions/", include("consultations.urls")),
]
