"""
PP ERP — Event bus abstraction.
Publish domain events for audit, analytics, and downstream (e.g. create invoice on order approved).
"""
from abc import ABC, abstractmethod
from typing import Any


class EventBus(ABC):
    """Abstract event bus. Implement with RabbitMQ, Kafka, or in-memory for tests."""

    @abstractmethod
    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        """Publish event to topic. Payload should be JSON-serializable."""
        pass


class InMemoryEventBus(EventBus):
    """In-memory implementation for dev/tests. No persistence."""

    def __init__(self) -> None:
        self._events: list[tuple[str, dict]] = []

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        self._events.append((topic, payload))

    def drain(self) -> list[tuple[str, dict]]:
        out = self._events.copy()
        self._events.clear()
        return out
