"""Feedback weight resolution using centralized application configuration."""

from adaptive_music.config import FeedbackWeightsConfig, get_settings
from adaptive_music.domain.models import FeedbackEvent, FeedbackType


def resolve_feedback_weight(
    event: FeedbackEvent | FeedbackType,
    weights: FeedbackWeightsConfig | None = None,
) -> float:
    """Resolve a feedback event or event type into its configured numeric weight.

    Separates event representation (what happened) from preference influence
    (how strongly it shifts preferences). Defaults to ``get_settings().feedback_weights``
    when no explicit ``FeedbackWeightsConfig`` is supplied.

    Raises:
        ValueError: If ``event`` has an unsupported or invalid event type.
    """
    resolved_weights = weights if weights is not None else get_settings().feedback_weights
    event_type = event.event_type if isinstance(event, FeedbackEvent) else event

    weight_map: dict[FeedbackType, float] = {
        FeedbackType.LIKE: resolved_weights.like,
        FeedbackType.REPLAY: resolved_weights.replay,
        FeedbackType.COMPLETION: resolved_weights.completion,
        FeedbackType.SKIP: resolved_weights.skip,
    }
    if not isinstance(event_type, FeedbackType) or event_type not in weight_map:
        raise ValueError(f"Unsupported feedback event type: {event_type!r}")

    return weight_map[event_type]
