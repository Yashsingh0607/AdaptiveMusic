"""Unit tests for the in-memory short-term SessionStore."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from adaptive_music.domain import (
    FeedbackEvent,
    FeedbackType,
    QueueItem,
    ScoreBreakdown,
    SessionState,
)
from adaptive_music.state import SessionStore


def _make_session(
    session_id: str = "sess-001",
    *,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
    seed_genres: tuple[str, ...] = ("electronic",),
) -> SessionState:
    base_created = created_at or datetime(2026, 12, 27, 2, 0, 0, tzinfo=UTC)
    base_updated = updated_at or base_created
    return SessionState(
        session_id=session_id,
        created_at=base_created,
        updated_at=base_updated,
        seed_genres=seed_genres,
    )


def test_empty_store_behavior() -> None:
    """Empty store has length 0 and safely returns None/False on missing lookups."""
    store = SessionStore()

    assert len(store) == 0
    assert store.get("sess-001") is None
    assert store.get("") is None
    assert store.delete("sess-001") is False
    assert store.delete("") is False


def test_create_and_get_round_trip_uses_equality_and_exact_keys() -> None:
    """Created snapshot is retrievable by exact session_id and increments store length."""
    store = SessionStore()
    session = _make_session("sess-001")

    store.create(session)

    assert len(store) == 1
    assert store.get("sess-001") == session
    assert store.get("  sess-001  ") is None
    assert store.get("") is None


def test_create_rejects_duplicate_session_id_without_overwriting() -> None:
    """Duplicate session_id on create raises ValueError and preserves existing state."""
    store = SessionStore()
    original = _make_session("sess-001", seed_genres=("electronic",))
    duplicate = _make_session("sess-001", seed_genres=("ambient",))

    store.create(original)

    with pytest.raises(ValueError, match="sess-001"):
        store.create(duplicate)

    assert len(store) == 1
    assert store.get("sess-001") == original


def test_update_replaces_existing_session_and_preserves_count() -> None:
    """Valid update replaces stored snapshot without changing session count."""
    store = SessionStore()
    t0 = datetime(2026, 12, 27, 2, 0, 0, tzinfo=UTC)
    t1 = t0 + timedelta(minutes=5)
    initial = _make_session("sess-001", created_at=t0, updated_at=t0)
    store.create(initial)

    event = FeedbackEvent(
        track_id="trk-001",
        event_type=FeedbackType.LIKE,
        timestamp=t1,
        session_id="sess-001",
    )
    queue = (
        QueueItem(
            track_id="trk-002",
            position=1,
            score_breakdown=ScoreBreakdown(similarity=0.9, final_score=0.9),
        ),
    )
    updated = SessionState(
        session_id="sess-001",
        created_at=t0,
        updated_at=t1,
        seed_genres=("electronic",),
        taste_vector=(0.6, 0.8),
        played_track_ids=("trk-001",),
        feedback_history=(event,),
        upcoming_queue=queue,
    )

    store.update(updated)

    assert len(store) == 1
    assert store.get("sess-001") == updated


def test_update_rejects_unknown_session_id_with_key_error() -> None:
    """Updating a nonexistent session raises KeyError and does not insert it."""
    store = SessionStore()
    unknown = _make_session("sess-missing")

    with pytest.raises(KeyError, match="sess-missing"):
        store.update(unknown)

    assert len(store) == 0
    assert store.get("sess-missing") is None


def test_delete_lifecycle_and_exact_key_lookup() -> None:
    """delete removes only exact matching keys and is idempotent."""
    store = SessionStore()
    store.create(_make_session("sess-001"))

    assert store.delete("  sess-001  ") is False
    assert len(store) == 1

    assert store.delete("sess-001") is True
    assert len(store) == 0
    assert store.get("sess-001") is None
    assert store.delete("sess-001") is False


def test_multiple_sessions_are_isolated() -> None:
    """Operations on one session do not affect other stored sessions."""
    store = SessionStore()
    t0 = datetime(2026, 12, 27, 2, 0, 0, tzinfo=UTC)
    s1 = _make_session("sess-1", created_at=t0, seed_genres=("electronic",))
    s2 = _make_session("sess-2", created_at=t0, seed_genres=("jazz",))
    store.create(s1)
    store.create(s2)

    s1_updated = _make_session(
        "sess-1",
        created_at=t0,
        updated_at=t0 + timedelta(minutes=2),
        seed_genres=("ambient",),
    )
    store.update(s1_updated)
    assert store.get("sess-2") == s2

    assert store.delete("sess-1") is True
    assert len(store) == 1
    assert store.get("sess-2") == s2


def test_returned_snapshot_is_immutable() -> None:
    """Callers cannot mutate stored snapshots returned from get()."""
    store = SessionStore()
    store.create(_make_session("sess-001"))

    fetched = store.get("sess-001")
    assert fetched is not None
    with pytest.raises(ValidationError):
        fetched.session_id = "sess-hacked"  # type: ignore[misc]


def test_create_and_update_reject_bypassed_snapshots_from_model_copy() -> None:
    """Revalidation rejects corrupted snapshots constructed via model_copy(update=...)."""
    store = SessionStore()
    valid = _make_session("sess-001")
    bypassed = valid.model_copy(update={"taste_vector": ()})

    with pytest.raises(ValidationError, match="taste_vector"):
        store.create(bypassed)
    assert len(store) == 0

    store.create(valid)
    bypassed_queue = valid.model_copy(
        update={
            "upcoming_queue": (
                QueueItem(
                    track_id="trk-001",
                    position=2,
                    score_breakdown=ScoreBreakdown(similarity=0.5, final_score=0.5),
                ),
            )
        }
    )
    with pytest.raises(ValidationError, match="contiguous 1-based"):
        store.update(bypassed_queue)

    assert len(store) == 1
    assert store.get("sess-001") == valid


def test_update_rejects_changed_created_at_and_preserves_stored_snapshot() -> None:
    """created_at must remain immutable across updates; failed update preserves state."""
    store = SessionStore()
    t0 = datetime(2026, 12, 27, 2, 0, 0, tzinfo=UTC)
    original = _make_session("sess-001", created_at=t0, updated_at=t0)
    store.create(original)

    altered_created = _make_session(
        "sess-001",
        created_at=t0 + timedelta(minutes=1),
        updated_at=t0 + timedelta(minutes=5),
    )

    with pytest.raises(ValueError, match="created_at"):
        store.update(altered_created)

    assert len(store) == 1
    assert store.get("sess-001") == original


def test_update_rejects_older_updated_at_and_preserves_stored_snapshot() -> None:
    """updated_at cannot move backwards compared to the stored snapshot."""
    store = SessionStore()
    t0 = datetime(2026, 12, 27, 2, 0, 0, tzinfo=UTC)
    t2 = t0 + timedelta(minutes=10)
    t1 = t0 + timedelta(minutes=5)

    current = _make_session("sess-001", created_at=t0, updated_at=t2)
    store.create(current)

    older_update = _make_session("sess-001", created_at=t0, updated_at=t1)
    with pytest.raises(ValueError, match="updated_at"):
        store.update(older_update)

    assert len(store) == 1
    assert store.get("sess-001") == current
