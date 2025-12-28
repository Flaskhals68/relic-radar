
from abc import ABC, abstractmethod

class MainController(ABC):
    # TODO: Change return to list of actual Item data class 
    @abstractmethod
    def get_data(self, item: str) -> list[dict[str, str]]: pass