from model.api import Api
from model.dataclasses import ItemShort

class Model:
    def __init__(self) -> None:
        self.api = Api()
        self.items: list[ItemShort] = self.api.get_items()