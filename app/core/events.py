"""Event bus découplant la logique de conversion de l'interface graphique.

Le GUI s'abonne aux ``EventType`` ; les converters émettent via l'instance
globale ``event_bus`` sans jamais connaître leurs abonnés.
"""

import threading
from collections.abc import Callable
from enum import Enum, auto


class EventType(Enum):
    """Types d'événements émis pendant le cycle de vie d'une conversion."""

    CONVERSION_STARTED = auto()
    CONVERSION_PROGRESS = auto()
    CONVERSION_COMPLETED = auto()
    CONVERSION_FAILED = auto()


class EventBus:
    """Bus d'événements minimaliste de type publish/subscribe.

    Les émissions peuvent provenir de threads workers : l'accès à la table
    des abonnés est protégé par un verrou. Les callbacks sont exécutés dans
    le thread de l'émetteur ; c'est à l'abonné (le GUI) de re-router vers le
    thread principal si nécessaire (``root.after(0, ...)``).
    """

    def __init__(self) -> None:
        self._subscribers: dict[EventType, list[Callable[..., None]]] = {}
        self._lock = threading.Lock()

    def subscribe(self, event_type: EventType, callback: Callable[..., None]) -> None:
        """Abonne ``callback`` aux événements de type ``event_type``."""
        with self._lock:
            self._subscribers.setdefault(event_type, []).append(callback)

    def unsubscribe(self, event_type: EventType, callback: Callable[..., None]) -> None:
        """Désabonne ``callback`` ; silencieux si l'abonnement n'existe pas."""
        with self._lock:
            callbacks = self._subscribers.get(event_type, [])
            if callback in callbacks:
                callbacks.remove(callback)

    def emit(self, event_type: EventType, **data: object) -> None:
        """Émet un événement : appelle chaque abonné avec ``data`` en kwargs."""
        with self._lock:
            callbacks = list(self._subscribers.get(event_type, []))
        for callback in callbacks:
            callback(**data)


# Instance globale unique, partagée par toute l'application.
event_bus = EventBus()
