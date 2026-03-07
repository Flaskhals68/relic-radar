import asyncio
from model.api import Api
from model.dataclasses import ItemShort, ItemData
from model.dataextractor import DataExtractor
from model.observer import Observable
from model.events import Event

class Model(Observable):
    def __init__(self) -> None:
        super().__init__()
        self.api = Api()
        self.data_extractor = DataExtractor()
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = self._init_item_map(self.items)
    
    def _load_items(self):
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = self._init_item_map(self.items)
    
    def _init_item_map(self, items: list[ItemShort]):
        return {
            item.i18n["en"]["name"]: item
            for item in items
            if item.i18n is not None and "en" in item.i18n and "name" in item.i18n["en"]
        }
    
    # Get ItemShort from the in-game item name
    def _get_item(self, name: str) -> ItemShort:
        if name not in self.item_map:
            raise KeyError(f"Item '{name}' not found in item map")
        return self.item_map[name]
    
    def get_item_data(self, name: str) -> ItemData:
        if "forma" in name.lower():
            return self._default_data("Forma")
        try:
            item = self._get_item(name)
        except KeyError:
            print(f"No item {name} found. Returning default data")
            return self._default_data(name)
        
        sell_orders, buy_orders = self.api.get_top_orders(item.slug)
        sell_value = sell_orders[0].order.platinum if sell_orders and sell_orders[0].order.platinum is not None else 0
        buy_value = buy_orders[0].order.platinum if buy_orders and buy_orders[0].order.platinum is not None else 0
        top_sell_orders = [order.order.platinum for order in sell_orders[:5]]
        top_buy_orders = [order.order.platinum for order in buy_orders[:5]]
        return ItemData(
            name=name,
            sell_value=sell_value,
            buy_value=buy_value,
            top_sell_orders=top_sell_orders,
            top_buy_orders=top_buy_orders
        )
        
    def update(self):
        item_names = self.data_extractor.get_items_on_screen()
        item_data_batch = [] 
        for name in item_names:
            data = self.get_item_data(name)
            item_data_batch.append(data)
        
        self.notify(
            event=Event.ITEMS_UPDATE,
            data=item_data_batch   
        )
            
    def _default_data(self, name: str) -> ItemData:
        return ItemData(
                name=name,
                sell_value=0,
                buy_value=0,
                top_sell_orders=[],
                top_buy_orders=[]
            )