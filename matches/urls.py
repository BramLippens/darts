from django.urls import path

from . import views

urlpatterns = [
    path("", views.scorer, name="home"),
    path("api/matches/", views.save_match, name="save_match"),
    path("history/", views.history, name="history"),
    path("matches/<int:pk>/", views.match_detail, name="match_detail"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("players/<str:username>/", views.player, name="player"),
]
