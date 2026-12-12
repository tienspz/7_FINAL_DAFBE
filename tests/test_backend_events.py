"""Backpressure and capacity tests for the SSE event broker."""

from __future__ import annotations

from backend.events import EventBroker


def test_publish_reaches_every_subscriber() -> None:
    broker = EventBroker()
    first = broker.subscribe()
    second = broker.subscribe()

    assert first is not None and second is not None
    assert broker.publish("snapshot", {"changed": True}) == 2
    assert broker.subscribers() == 2

    for subscription in (first, second):
        message = subscription.get(timeout=0.1)
        assert message is not None
        assert message["event"] == "snapshot"
        assert message["data"] == {"changed": True}


def test_slow_subscriber_keeps_newest_events_and_reports_drops() -> None:
    broker = EventBroker(max_queue=2)
    subscription = broker.subscribe()
    assert subscription is not None

    broker.publish("snapshot", {"sequence": 1})
    broker.publish("snapshot", {"sequence": 2})
    broker.publish("snapshot", {"sequence": 3})

    queued = [
        subscription.queue.get_nowait()["data"]["sequence"],
        subscription.queue.get_nowait()["data"]["sequence"],
    ]
    assert queued == [2, 3]
    assert broker.stats()["dropped_total"] == 1


def test_capacity_limit_is_enforced_under_the_same_lock() -> None:
    broker = EventBroker()
    assert broker.subscribe(limit=1) is not None
    assert broker.subscribe(limit=1) is None
    assert broker.stats()["subscribers"] == 1


def test_unsubscribe_closes_and_removes_the_subscription() -> None:
    broker = EventBroker()
    subscription = broker.subscribe()
    assert subscription is not None

    broker.unsubscribe(subscription)

    assert subscription.closed is True
    assert broker.subscribers() == 0
    assert broker.publish("snapshot", {"changed": True}) == 0
