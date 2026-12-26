"""방문 점수. 방문할 때마다 1을 더하고 30일마다 절반으로 줄여, 예전에 많이 가던 곳이 계속 위에 남지 않게 한다."""

from datetime import datetime, timedelta

from .models import Bookmark

HALF_LIFE = timedelta(days=30)
# 두 번 누르기처럼 잇달아 열린 것은 한 번으로 센다.
SAME_VISIT = timedelta(seconds=10)


def score(b: Bookmark, now: datetime) -> float:
    if not b.last_visited_at:
        return 0
    return b.visit_score * 0.5 ** (max(now - b.last_visited_at, timedelta()) / HALF_LIFE)


def record(b: Bookmark, now: datetime) -> None:
    again = b.last_visited_at and now - b.last_visited_at < SAME_VISIT
    b.visit_score = score(b, now) + (0 if again else 1)
    b.last_visited_at = now


def join(keep: Bookmark, other: Bookmark, now: datetime) -> None:
    """중복을 합칠 때 두 기록을 더한다."""
    if other.last_visited_at:
        keep.visit_score = score(keep, now) + score(other, now)
        latest = max(keep.last_visited_at or other.last_visited_at, other.last_visited_at)
        # 점수는 now 기준이므로 마지막 방문 시각의 값으로 되돌려 둔다.
        keep.last_visited_at = latest
        keep.visit_score /= 0.5 ** (max(now - latest, timedelta()) / HALF_LIFE)
