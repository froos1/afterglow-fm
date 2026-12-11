"""Small, deterministic helpers for selecting the next track in AFTERGLOW FM."""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Optional, TypeVar

T = TypeVar("T")


def choose_next_track(
    track_ids: Sequence[T],
    current_track_id: Optional[T],
    *,
    shuffle: bool = False,
    repeat_mode: str = "off",
    automatic: bool = False,
    chooser=random.choice,
) -> Optional[T]:
    """
    Return the next track ID.

    repeat_mode:
      - "off": stop at the end of the current list
      - "all": wrap to the start
      - "one": repeat the current track only on automatic end-of-track
    """
    ids = list(track_ids)
    if not ids:
        return None

    if repeat_mode not in {"off", "all", "one"}:
        repeat_mode = "off"

    if current_track_id not in ids:
        return ids[0]

    if automatic and repeat_mode == "one":
        return current_track_id

    if shuffle:
        options = [track_id for track_id in ids if track_id != current_track_id]
        if options:
            return chooser(options)
        return current_track_id if repeat_mode == "all" else None

    index = ids.index(current_track_id)
    if index + 1 < len(ids):
        return ids[index + 1]

    if repeat_mode == "all":
        return ids[0]

    return None
