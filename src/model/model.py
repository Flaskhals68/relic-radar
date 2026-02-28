from model.api import Api
from model.dataclasses import ItemShort, ItemData
from model.observer import Observable

class Model(Observable):
    def __init__(self) -> None:
        super().__init__()
        self.api = Api()
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = {
            item.i18n["en"]["name"]: item
            for item in self.items
            if item.i18n is not None and "en" in item.i18n and "name" in item.i18n["en"]
        }
        
    def update(self):
        pass
    
    # Get ItemShort from the in-game item name
    def _get_item(self, name: str) -> ItemShort:
        return self.item_map[name]
    
    def get_item_data(self, name: str) -> ItemData:
        item = self._get_item(name)
        sell_orders, buy_orders = self.api.get_top_orders(item.slug)
        sell_value = sell_orders[0].order.platinum or 0 # TODO: Add None handling
        buy_value = buy_orders[0].order.platinum or 0
        # print(f"Sell value: {sell_value}\nBuy value: {buy_value}")
        top_sell_orders = [order.order.platinum for order in sell_orders[:5]]
        top_buy_orders = [order.order.platinum for order in buy_orders[:5]]
        return ItemData(
            name=name,
            sell_value=sell_value,
            buy_value=buy_value,
            top_sell_orders=top_sell_orders,
            top_buy_orders=top_buy_orders
        )