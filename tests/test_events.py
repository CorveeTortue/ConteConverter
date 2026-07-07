"""Tests de l'event bus (app/core/events.py)."""

from app.core.events import EventBus, EventType


def test_emission_sans_abonne_ne_leve_pas() -> None:
    """Émettre sans abonné est un no-op silencieux."""
    bus = EventBus()
    bus.emit(EventType.CONVERSION_STARTED)


def test_abonne_recoit_les_donnees() -> None:
    """Un abonné reçoit l'événement avec ses données en kwargs."""
    bus = EventBus()
    recus: list[dict[str, object]] = []
    bus.subscribe(EventType.CONVERSION_PROGRESS, lambda **data: recus.append(data))

    bus.emit(EventType.CONVERSION_PROGRESS, fraction=0.5)

    assert recus == [{"fraction": 0.5}]


def test_plusieurs_abonnes_sont_tous_appeles() -> None:
    """Chaque abonné du même type d'événement est notifié."""
    bus = EventBus()
    appels: list[str] = []
    bus.subscribe(EventType.CONVERSION_COMPLETED, lambda **_: appels.append("a"))
    bus.subscribe(EventType.CONVERSION_COMPLETED, lambda **_: appels.append("b"))

    bus.emit(EventType.CONVERSION_COMPLETED)

    assert appels == ["a", "b"]


def test_abonne_ne_recoit_pas_les_autres_types() -> None:
    """Un abonné n'est notifié que pour le type auquel il est abonné."""
    bus = EventBus()
    appels: list[str] = []
    bus.subscribe(EventType.CONVERSION_STARTED, lambda **_: appels.append("started"))

    bus.emit(EventType.CONVERSION_FAILED, message="boom")

    assert appels == []


def test_desabonnement() -> None:
    """Après désabonnement, le callback n'est plus appelé."""
    bus = EventBus()
    appels: list[str] = []

    def callback(**_: object) -> None:
        appels.append("x")

    bus.subscribe(EventType.CONVERSION_STARTED, callback)
    bus.unsubscribe(EventType.CONVERSION_STARTED, callback)

    bus.emit(EventType.CONVERSION_STARTED)

    assert appels == []


def test_desabonnement_inconnu_est_silencieux() -> None:
    """Désabonner un callback jamais abonné ne lève pas d'erreur."""
    bus = EventBus()
    bus.unsubscribe(EventType.CONVERSION_STARTED, lambda **_: None)
