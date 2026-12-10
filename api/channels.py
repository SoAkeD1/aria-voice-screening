"""How a screening call reaches the candidate. Only the browser exists today; a phone channel
(LiveKit SIP, Phase 10) would implement the same interface.

This module creates LiveKit access tokens, so it lives in api/: core/ never imports LiveKit.
"""

import json
from datetime import timedelta
from secrets import token_hex
from typing import Protocol

from core.calls import REJOIN_WINDOW_S
from core.config import Settings

TOKEN_MINUTES = 15  # a join token only needs to live long enough to connect


class CallChannel(Protocol):
    name: str

    def join(self, application_id: str, room: str | None = None) -> dict:
        """Connection details for the candidate. `room`: rejoin this existing room."""
        ...


class BrowserChannel:
    name = "browser"

    def __init__(self, settings: Settings):
        if not (settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret):
            raise RuntimeError("LiveKit is not configured")
        self.settings = settings

    def join(self, application_id: str, room: str | None = None) -> dict:
        from livekit import api as lk

        s = self.settings
        room = room or f"call-{application_id}-{token_hex(3)}"
        # The dispatch only applies when the room is first created, so a rejoin never starts a
        # second copy of Aria.
        dispatch = lk.RoomAgentDispatch(
            agent_name=s.agent_name, metadata=json.dumps({"application_id": application_id})
        )
        grants = lk.VideoGrants(room_join=True, room=room, can_publish=True, can_subscribe=True)
        token = (
            lk.AccessToken(s.livekit_api_key, s.livekit_api_secret)
            .with_identity(f"candidate-{application_id}")
            .with_name("Candidate")
            .with_ttl(timedelta(minutes=TOKEN_MINUTES))
            .with_grants(grants)
            .with_room_config(
                # LiveKit closes a room 20 s after the last person leaves (agents don't count), which
                # cut off a dropped candidate. Keep it open for the whole rejoin wait; Aria deletes
                # the room herself when the call ends or the wait runs out.
                lk.RoomConfiguration(agents=[dispatch], departure_timeout=REJOIN_WINDOW_S + 60)
            )
            .to_jwt()
        )
        return {"url": s.livekit_url, "token": token, "room": room}
