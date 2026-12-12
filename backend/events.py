"""In-process publish/subscribe broker for Server-Sent Events.

Each subscriber owns a bounded queue: a slow or abandoned client drops its
oldest messages instead of blocking a refresh or growing without limit.
"""

from __future__ import annotations

import queue
import threading
from dataclasses import dataclass, field
from typing import Any

from pipeline.util import utc_now_iso


@dataclass(eq=False)
class Subscription:
    """One SSE connection's message queue."""

    queue: "queue.Queue[dict[str, Any]]" = field(
        default_factory=lambda: queue.Queue(maxsize=64)
    )
    closed: bool = False

    def get(self, timeout: float | None = None) -> dict[str, Any] | None:
        try:
            return self.queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def close(self) -> None:
        self.closed = True
        while True:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break


class EventBroker:
    """Thread-safe fan-out of backend events to open SSE streams."""

    def __init__(self, *, max_queue: int = 64) -> None:
        self._max_queue = max(1, int(max_queue))
        self._lock = threading.Lock()
        self._subscribers: set[Subscription] = set()
        # Monotonic counter exposed through /api/health. A rising value means a
        # browser is not draining its SSE queue fast enough, which is the first
        # signal of backpressure before the subscriber cap is reached.
        self._dropped = 0

    def subscribe(self, *, limit: int | None = None) -> Subscription | None:
        """Register a subscriber, or return ``None`` when ``limit`` is reached.

        The capacity check and the registration happen under one lock. Checking
        ``subscribers()`` before calling this method would let two simultaneous
        ``/api/events`` requests both pass the check and overshoot the limit.
        """
        subscription = Subscription(queue=queue.Queue(maxsize=self._max_queue))
        with self._lock:
            if limit is not None and len(self._subscribers) >= max(0, int(limit)):
                return None
            self._subscribers.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        with self._lock:
            self._subscribers.discard(subscription)
        subscription.close()

    def publish(self, event: str, data: dict[str, Any]) -> int:
        """Deliver one event and return how many subscribers received it."""
        message = {
            "event": str(event),
            "data": data,
            "published_at": utc_now_iso(),
        }
        with self._lock:
            subscribers = list(self._subscribers)
        delivered = 0
        dropped = 0
        for subscription in subscribers:
            if subscription.closed:
                continue
            try:
                subscription.queue.put_nowait(message)
            except queue.Full:
                # Keep the newest event for a slow client: drop the oldest
                # queued message, then retry once. Every discarded event is
                # counted so /api/health exposes backpressure rather than
                # hiding it behind a bounded queue.
                discarded = False
                try:
                    subscription.queue.get_nowait()
                    discarded = True
                except queue.Empty:
                    pass
                try:
                    subscription.queue.put_nowait(message)
                except queue.Full:
                    dropped += 1
                    continue
                if discarded:
                    dropped += 1
            delivered += 1
        if dropped:
            with self._lock:
                self._dropped += dropped
        return delivered

    def subscribers(self) -> int:
        with self._lock:
            return len(self._subscribers)

    def stats(self) -> dict[str, int]:
        """Snapshot of subscriber pressure for ``/api/health``."""
        with self._lock:
            return {
                "subscribers": len(self._subscribers),
                "queue_capacity": self._max_queue,
                "dropped_total": self._dropped,
            }
