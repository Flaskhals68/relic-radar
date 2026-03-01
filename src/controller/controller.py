import asyncio
from controller.maincontroller import MainController
from model.model import Model, ItemData
from model.observer import Observer

class Controller(MainController):
    def __init__(self, model) -> None:
        super().__init__()
        self.model: Model = model
    
    # TODO: return actual data from model
    def get_data(self, item_name: str) -> ItemData:
        # self.model.api.get_top_orders(item_name)
        return self.model.get_item_data(item_name)
    
    def update(self):
        return self.model.update()