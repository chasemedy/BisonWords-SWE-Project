"""REST API for BisonWords. Views validate input and delegate to services/."""
from django.db import IntegrityError
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Challenge, Game, Match, Profile
from .serializers import ChallengeCreateSerializer, badges_json, challenge_json, game_json
from .services import badges, gameplay, matches
from .services.badges import BADGES, badge_payload
from .services.dictionary import DictionaryUnavailable
from .services.words import CATEGORIES, daily_pick, is_valid_category, random_word


def error(message, code="invalid", http=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message, "code": code}, status=http)


def first_error(errors):
    """Dig the first human-readable message out of nested DRF errors."""
    while isinstance(errors, (dict, list)):
        if not errors:
            return "Invalid input."
        errors = next(iter(errors.values())) if isinstance(errors, dict) else errors[0]
    return str(errors)


def handle_game_errors(fn):
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except gameplay.GameError as exc:
            return error(exc.message, exc.code)
        except DictionaryUnavailable:
            return error(
                "The dictionary service is down. Try again in a moment.",
                "dictionary_down",
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )

    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


def today():
    return timezone.localdate()


# ---- Reference data ------------------------------------------------------


@api_view(["GET"])
@permission_classes([AllowAny])
def categories(request):
    return Response([{"key": k, "label": v["label"]} for k, v in CATEGORIES.items()])


@api_view(["GET"])
@permission_classes([AllowAny])
def badge_list(request):
    return Response([badge_payload(code) for code in BADGES])


@api_view(["GET"])
@permission_classes([AllowAny])
def public_config(request):
    """Firebase web config for the React app, read at run time so it can be set
    on the server without rebuilding the frontend. These values are public by
    design; the private service-account key never leaves the server."""
    import os

    keys = {
        "apiKey": os.environ.get("FIREBASE_WEB_API_KEY", ""),
        "authDomain": os.environ.get("FIREBASE_AUTH_DOMAIN", ""),
        "projectId": os.environ.get("FIREBASE_PROJECT_ID", ""),
        "appId": os.environ.get("FIREBASE_APP_ID", ""),
    }
    enabled = all(keys[k] for k in ("apiKey", "authDomain", "projectId"))
    return Response({"firebase": keys if enabled else None})


# ---- Profile -------------------------------------------------------------


def profile_json(user):
    profile = user.profile
    games = Game.objects.filter(user=user)
    finished = games.exclude(status=Game.ACTIVE)
    by_mode = {
        row["mode"]: row
        for row in finished.values("mode").annotate(
            played=Count("id"), wins=Count("id", filter=Q(status=Game.WON)), points=Sum("score")
        )
    }
    earned = user.badges.order_by("awarded_at")
    return {
        "id": user.id,
        "display_name": profile.display_name,
        "email": profile.email,
        "photo_url": profile.photo_url,
        "current_streak": profile.current_streak,
        "best_streak": profile.best_streak,
        "total_points": games.aggregate(t=Sum("score"))["t"] or 0,
        "played": finished.count(),
        "wins": finished.filter(status=Game.WON).count(),
        "by_mode": by_mode,
        "badges": [badge_payload(b.code, b.awarded_at) for b in earned],
        "challenges_created": user.challenges.count(),
    }


@api_view(["GET", "PATCH"])
def me(request):
    if request.method == "PATCH":
        name = (request.data.get("display_name") or "").strip()
        if not 1 <= len(name) <= 40:
            return error("Display name must be 1 to 40 characters.")
        Profile.objects.filter(user=request.user).update(display_name=name)
        request.user.profile.refresh_from_db()
    return Response(profile_json(request.user))


# ---- Solitaire and daily (FR2, FR3) --------------------------------------


@api_view(["GET", "POST"])
def games(request):
    if request.method == "GET":
        recent = Game.objects.filter(user=request.user).exclude(mode=Game.MULTIPLAYER)[:20]
        return Response([game_json(g) for g in recent])

    mode = request.data.get("mode", Game.SOLITAIRE)
    if mode == Game.DAILY:
        return daily_game(request.user)
    if mode != Game.SOLITAIRE:
        return error("Use the challenge or match endpoints for those modes.")

    category = request.data.get("category") or "general"
    if not is_valid_category(category):
        return error("Unknown category.")
    game = Game.objects.create(
        user=request.user, mode=Game.SOLITAIRE, category=category, word=random_word(category)
    )
    return Response(game_json(game), status=status.HTTP_201_CREATED)


def daily_game(user):
    day = today()
    existing = Game.objects.filter(user=user, mode=Game.DAILY, daily_date=day).first()
    if existing:
        return Response(game_json(existing))
    category, word = daily_pick(day)
    try:
        game = Game.objects.create(
            user=user, mode=Game.DAILY, category=category, word=word, daily_date=day
        )
    except IntegrityError:  # two tabs opened it at once
        game = Game.objects.get(user=user, mode=Game.DAILY, daily_date=day)
    return Response(game_json(game), status=status.HTTP_201_CREATED)


@api_view(["GET"])
def daily_summary(request):
    """How everyone did on today's puzzle, so players can compare (FR3)."""
    day = today()
    done = Game.objects.filter(mode=Game.DAILY, daily_date=day).exclude(status=Game.ACTIVE)
    distribution = {}
    for game in done.filter(status=Game.WON):
        n = game.guesses.count()
        distribution[n] = distribution.get(n, 0) + 1
    mine = Game.objects.filter(user=request.user, mode=Game.DAILY, daily_date=day).first()
    category, word = daily_pick(day)
    return Response(
        {
            "date": day,
            "category": category,
            "category_label": CATEGORIES[category]["label"],
            "word_length": len(word),
            "players": done.count(),
            "solved": done.filter(status=Game.WON).count(),
            "distribution": [{"guesses": k, "count": distribution[k]} for k in sorted(distribution)],
            "my_game": game_json(mine) if mine else None,
        }
    )


def own_game(request, game_id):
    return get_object_or_404(Game, pk=game_id, user=request.user)


@api_view(["GET"])
def game_detail(request, game_id):
    return Response(game_json(own_game(request, game_id)))


@api_view(["POST"])
@handle_game_errors
def guess(request, game_id):
    game = own_game(request, game_id)
    _, new_badges = gameplay.submit_guess(game, request.data.get("word"))
    game.refresh_from_db()
    return Response(game_json(game, new_badges))


@api_view(["POST"])
@handle_game_errors
def hint(request, game_id):
    game = own_game(request, game_id)
    new_hint = gameplay.take_hint(game)
    game.refresh_from_db()
    data = game_json(game)
    data["new_hint"] = new_hint
    return Response(data)


@api_view(["POST"])
@handle_game_errors
def reveal(request, game_id):
    game = own_game(request, game_id)
    game, new_badges = gameplay.reveal(game)
    return Response(game_json(game, new_badges))


# ---- Challenges (FR8, FR9, FR14) -----------------------------------------


@api_view(["GET", "POST"])
def challenges(request):
    if request.method == "POST":
        serializer = ChallengeCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"error": first_error(serializer.errors), "code": "invalid", "fields": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        challenge = serializer.save(creator=request.user)
        new_badges = badges.check_after_challenge_created(request.user)
        data = challenge_json(challenge, request.user)
        data["new_badges"] = badges_json(new_badges)
        return Response(data, status=status.HTTP_201_CREATED)

    qs = Challenge.objects.select_related("creator__profile")
    category = request.query_params.get("category")
    if category:
        if not is_valid_category(category):
            return error("Unknown category.")
        qs = qs.filter(category=category)
    if request.query_params.get("mine") == "1":
        qs = qs.filter(creator=request.user)
    search = (request.query_params.get("q") or "").strip()
    if search:
        qs = qs.filter(title__icontains=search)
    return Response([challenge_json(c, request.user) for c in qs[:100]])


@api_view(["GET", "DELETE"])
def challenge_detail(request, challenge_id):
    challenge = get_object_or_404(Challenge, pk=challenge_id)
    if request.method == "DELETE":
        if challenge.creator_id != request.user.id:
            return error("Only the creator can delete this.", "forbidden", status.HTTP_403_FORBIDDEN)
        challenge.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(challenge_json(challenge, request.user))


@api_view(["POST"])
def challenge_play(request, challenge_id):
    challenge = get_object_or_404(Challenge, pk=challenge_id)
    if challenge.creator_id == request.user.id:
        return error("You can't play your own challenge.", "own_challenge")
    game, created = Game.objects.get_or_create(
        user=request.user,
        mode=Game.CHALLENGE,
        challenge=challenge,
        defaults={
            "category": challenge.category,
            "word": challenge.word,
            "max_guesses": challenge.max_attempts,
        },
    )
    return Response(game_json(game), status=status.HTTP_201_CREATED if created else 200)


@api_view(["GET"])
def challenge_leaderboard(request, challenge_id):
    """Per-challenge ranking plus everyone's attempt history (FR9)."""
    challenge = get_object_or_404(Challenge, pk=challenge_id)
    rows = []
    for game in challenge.games.exclude(status=Game.ACTIVE).select_related("user__profile"):
        rows.append(
            {
                "display_name": game.user.profile.display_name,
                "user_id": game.user_id,
                "status": game.status,
                "guesses_used": game.guesses.count(),
                "hints_used": game.hints_used,
                "score": game.score,
                "time_ms": game.duration_ms,
                "finished_at": game.finished_at,
                "marks": [g.marks for g in game.guesses.all()],
            }
        )
    rows.sort(key=lambda r: (-r["score"], r["guesses_used"], r["time_ms"] or 0))
    for i, row in enumerate(rows, start=1):
        row["rank"] = i
    return Response({"challenge": challenge_json(challenge, request.user), "attempts": rows})


# ---- Multiplayer (FR10, FR11) --------------------------------------------


@api_view(["POST"])
def match_create(request):
    category = request.data.get("category") or "general"
    if not is_valid_category(category):
        return error("Unknown category.")
    match = matches.create_match(request.user, category)
    return Response(match_payload(match, request.user), status=status.HTTP_201_CREATED)


def match_payload(match, user):
    data = matches.match_state(match)
    mine = match.games.filter(user=user).first()
    data["my_game"] = game_json(mine) if mine else None
    return data


@api_view(["GET"])
def match_detail(request, code):
    match = get_object_or_404(Match, code=code.upper())
    return Response(match_payload(match, request.user))


@api_view(["POST"])
@handle_game_errors
def match_join(request, code):
    match = get_object_or_404(Match, code=code.upper())
    matches.join_match(match, request.user)
    return Response(match_payload(match, request.user))


@api_view(["POST"])
@handle_game_errors
def match_start(request, code):
    match = get_object_or_404(Match, code=code.upper())
    matches.start_match(match, request.user)
    return Response(match_payload(match, request.user))


# ---- Global leaderboard (FR12) -------------------------------------------

LEADERBOARD_MODES = {"all", Game.SOLITAIRE, Game.DAILY, Game.CHALLENGE, Game.MULTIPLAYER}


@api_view(["GET"])
@permission_classes([AllowAny])
def leaderboard(request):
    mode = request.query_params.get("mode", "all")
    if mode not in LEADERBOARD_MODES:
        return error("Unknown leaderboard mode.")
    qs = Game.objects.exclude(status=Game.ACTIVE)
    if mode != "all":
        qs = qs.filter(mode=mode)
    category = request.query_params.get("category")
    if category:
        qs = qs.filter(category=category)

    totals = (
        qs.values("user_id", "user__profile__display_name", "user__profile__photo_url")
        .annotate(points=Sum("score"), wins=Count("id", filter=Q(status=Game.WON)), played=Count("id"))
        .order_by("-points", "-wins", "user__profile__display_name")
    )
    rows = []
    me_row = None
    for i, row in enumerate(totals, start=1):
        entry = {
            "rank": i,
            "user_id": row["user_id"],
            "display_name": row["user__profile__display_name"],
            "photo_url": row["user__profile__photo_url"],
            "points": row["points"] or 0,
            "wins": row["wins"],
            "played": row["played"],
        }
        if request.user and entry["user_id"] == request.user.id:
            entry["is_me"] = True
            me_row = entry
        if i <= 50:
            rows.append(entry)
    return Response({"mode": mode, "rows": rows, "me": me_row})
