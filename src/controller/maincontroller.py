
from abc import ABC, abstractmethod
from model.model import ItemData

class MainController(ABC):
    # TODO: Change return to list of actual Item data class 
    @abstractmethod
    def get_data(self, item: str) -> ItemData:
        raise NotImplementedError("get_data not implemented")