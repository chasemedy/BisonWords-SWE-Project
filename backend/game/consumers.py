"""Websocket for live multiplayer standings.

Clients connect to /ws/matches/<code>/?token=<Firebase ID token or Dev name>
and receive a {"type": "state", "state": {...}} message whenever anything in
the room changes. Moves themselves go through the REST API, so the socket only
ever pushes data out.
"""
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .services import matches


@database_sync_to_async
def _authenticate(token):
    from rest_framework.exceptions import AuthenticationFailed

    from .auth import user_from_token

    if not token:
        return None
    header = token if " " in token else f"Bearer {token}"
    try:
        return user_from_token(header)
    except AuthenticationFailed:
        return None


@database_sync_to_async
def _state_for(code, user):
    from .models import Match

    match = Match.objects.filter(code=code).first()
    if match is None or not match.games.filter(user=user).exists():
        return None
    return matches.match_state(match)


class MatchConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.code = self.scope["url_route"]["kwargs"]["code"].upper()
        query = parse_qs(self.scope.get("query_string", b"").decode())
        user = await _authenticate((query.get("token") or [""])[0])
        state = await _state_for(self.code, user) if user else None
        if state is None:
            await self.close(code=4403)
            return
        self.group = matches.group_name(self.code)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self.send_json({"type": "state", "state": state})

    async def disconnect(self, close_code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if content.get("type") == "ping":
            await self.send_json({"type": "pong"})

    async def match_state(self, event):
        await self.send_json({"type": "state", "state": event["state"]})
