from typing import Protocol, Any
from model.events import Event

class Observer(Protocol):
    def update(self, event: Event, data: Any = None) -> None:
        ...

class Observable:
    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def add_observer(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def remove_observer(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: Event, data: Any = None) -> None:
        for observer in list(self._observers):
            observer.update(event, data)