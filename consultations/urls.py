from django.urls import path
from .views import SessionDetailView, SessionFinishView, SessionListCreateView

urlpatterns = [
    path("", SessionListCreateView.as_view(), name="session-list-create"),
    path("<int:session_id>/", SessionDetailView.as_view(), name="session-detail"),
    path("<int:session_id>/finish/", SessionFinishView.as_view(), name="session-finish"),
]
