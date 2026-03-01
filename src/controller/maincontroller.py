
from abc import ABC, abstractmethod
from model.model import ItemData

class MainController(ABC):
    @abstractmethod
    def get_data(self, item: str) -> ItemData:
        raise NotImplementedError("'get_data' not implemented")
    
    @abstractmethod
    def update(self):
        raise NotImplementedError("'update' not implemented")