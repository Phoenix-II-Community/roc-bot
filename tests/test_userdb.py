"""res/userdb.py against a throwaway database (never the real rocbot-users.sqlite)."""

import pytest

from res import userdb


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(userdb, "_DB", str(tmp_path / "users.sqlite"))
    userdb.init_db()


async def test_link_assigns_slots_and_caps_at_two():
    assert "slot 1" in await userdb.link_account("u1", "Alpha", "p1")
    assert "slot 2" in await userdb.link_account("u1", "Beta", "p2")
    msg = await userdb.link_account("u1", "Gamma", "p3")
    assert "already have 2" in msg
    assert [a["pilot_name"] for a in await userdb.get_accounts("u1")] == [
        "Alpha",
        "Beta",
    ]


async def test_pilot_claimed_by_someone_else_is_rejected():
    await userdb.link_account("u1", "Alpha", "p1")
    msg = await userdb.link_account("u2", "Alpha", "p1")
    assert "already linked" in msg
    assert await userdb.get_accounts("u2") == []


async def test_unlink_frees_the_slot_and_removes_its_notifications():
    await userdb.link_account("u1", "Alpha", "p1")
    await userdb.set_notification("u1", 1, "ssss", True)
    assert len(await userdb.get_all_notification_subscriptions()) == 1

    assert await userdb.unlink_account("u1", 1) == "Slot 1 unlinked."
    assert await userdb.get_all_notification_subscriptions() == []
    assert await userdb.unlink_account("u1", 1) == "No account in slot 1."
    assert "slot 1" in await userdb.link_account("u1", "Alpha", "p1")


async def test_notification_needs_a_linked_slot():
    msg = await userdb.set_notification("u1", 1, "ss", True)
    assert "No account in slot 1" in msg


async def test_rank_and_name_updates():
    await userdb.link_account("u1", "Alpha", "p1")
    await userdb.set_notification("u1", 1, "sss", True)
    await userdb.update_last_rank("u1", 1, "sss", 7)
    await userdb.update_pilot_name("u1", 1, "AlphaRenamed")
    (sub,) = await userdb.get_all_notification_subscriptions()
    assert sub["last_rank"] == 7
    assert sub["pilot_name"] == "AlphaRenamed"
