from django.contrib import admin

from .models import Challenge, DictionaryEntry, Game, Guess, Match, Profile, UserBadge


class GuessInline(admin.TabularInline):
    model = Guess
    extra = 0
    readonly_fields = ["word", "marks", "created_at"]


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "mode", "category", "word", "status", "score", "started_at"]
    list_filter = ["mode", "status", "category"]
    inlines = [GuessInline]


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ["title", "creator", "category", "word", "max_attempts", "created_at"]
    list_filter = ["category"]


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ["code", "host", "category", "status", "created_at"]


admin.site.register(Profile)
admin.site.register(UserBadge)
admin.site.register(DictionaryEntry)
