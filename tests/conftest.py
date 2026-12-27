"""Offline test fixtures. No Discord connection and no game API calls.

res/data.py loads rocbot.sqlite by relative path at import, so tests run from the repo root.
"""

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


class FakeCtx:
    """Stands in for a discord.py Context: records everything sent."""

    def __init__(self):
        self.sent = []
        self.events = []  # "defer" / "send", in order

    async def defer(self, **kwargs):
        self.events.append("defer")

    async def send(self, content=None, **kwargs):
        self.events.append("send")
        self.sent.append(SimpleNamespace(content=content, **kwargs))

    @property
    def embeds(self):
        return [s.embed for s in self.sent if getattr(s, "embed", None) is not None]


class FakeEmoji:
    def __init__(self, name):
        self.name = name

    def __str__(self):
        return f"<:{self.name}:1>"


@pytest.fixture
def ctx():
    return FakeCtx()


@pytest.fixture
def bot_self():
    """What cogs pass to res/ helpers: an object whose .client has .emojis."""
    return SimpleNamespace(client=SimpleNamespace(emojis=[FakeEmoji("barrier")]))
