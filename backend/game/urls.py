from django.urls import path

from . import views

urlpatterns = [
    path("config/", views.public_config),
    path("categories/", views.categories),
    path("badges/", views.badge_list),
    path("me/", views.me),
    path("games/", views.games),
    path("games/<int:game_id>/", views.game_detail),
    path("games/<int:game_id>/guess/", views.guess),
    path("games/<int:game_id>/hint/", views.hint),
    path("games/<int:game_id>/reveal/", views.reveal),
    path("daily/", views.daily_summary),
    path("challenges/", views.challenges),
    path("challenges/<int:challenge_id>/", views.challenge_detail),
    path("challenges/<int:challenge_id>/play/", views.challenge_play),
    path("challenges/<int:challenge_id>/leaderboard/", views.challenge_leaderboard),
    path("matches/", views.match_create),
    path("matches/<str:code>/", views.match_detail),
    path("matches/<str:code>/join/", views.match_join),
    path("matches/<str:code>/start/", views.match_start),
    path("leaderboard/", views.leaderboard),
]
