from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from model.api import Api
from model.dataclasses import ItemShort, ItemData
from model.dataextractor import DataExtractor
from model.observer import Observable
from model.events import Event
from model.screencapture import screenshot

class Model(Observable):
    IMG_PATH = Path("tmp_data/screenshot.png")
    
    def __init__(self) -> None:
        super().__init__()
        self.api = Api()
        self.data_extractor = DataExtractor()
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = self._init_item_map(self.items)
    
    def _load_items(self):
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = self._init_item_map(self.items)
    
    def _init_item_map(self, items: list[ItemShort]) -> dict[str, ItemShort]:
        return {
            item.english.name: item
            for item in items
            if item.english is not None and item.english.name
        }
    
    def _get_item(self, name: str) -> ItemShort:
        if name not in self.item_map:
            raise KeyError(f"Item '{name}' not found in item map")
        return self.item_map[name]
    
    def get_item_data(self, name: str, include_image: bool = False) -> ItemData:
        try:
            item_short = self._get_item(name)
        except KeyError:
            return self._default_data(name)

        # The bulk item list already carries the slug and image data, so the
        # only per-item request needed for pricing is the top orders. If it
        # fails (e.g. the API rate-limits us despite retries), degrade to
        # default data for this item rather than failing the whole scan.
        try:
            sell_orders, buy_orders = self.api.get_top_orders(item_short.slug)
        except requests.RequestException:
            return self._default_data(name)

        # Sales volume is supplementary; if it fails, still show pricing with an
        # unknown (None) sales count rather than dropping the whole item.
        try:
            sales_48h = self.api.get_sales_48h(item_short.slug)
        except requests.RequestException:
            sales_48h = None

        image_url = self.api.get_item_image_url(item_short)
        image_bytes = None
        if include_image:
            try:
                image_bytes = self.api.get_item_image(item_short)
            except requests.RequestException:
                image_bytes = None

        return ItemData(
            name=name,
            sell_value=sell_orders[0].order.platinum if sell_orders else 0,
            buy_value=buy_orders[0].order.platinum if buy_orders else 0,
            top_sell_orders=[order.order.platinum for order in sell_orders[:5]],
            top_buy_orders=[order.order.platinum for order in buy_orders[:5]],
            sales_48h=sales_48h,
            image_url=image_url,
            image_bytes=image_bytes,
        )
        
    def update(self):
        try:
            path = screenshot(self.IMG_PATH)
        except:
            self.notify_error()
            return
            
        item_names = self.data_extractor.extract_item_names(path)

        if item_names:
            with ThreadPoolExecutor(max_workers=len(item_names)) as executor:
                item_data_batch = list(executor.map(self.get_item_data, item_names))
        else:
            item_data_batch = []

        self.notify(
            event=Event.ITEMS_UPDATE,
            data=item_data_batch   
        )
        
    def notify_error(self):
        self.notify(Event.NO_CLIENT_ERROR)
            
    def _default_data(self, name: str) -> ItemData:
        return ItemData(
                name=name,
                sell_value=0,
                buy_value=0,
                top_sell_orders=[],
                top_buy_orders=[],
                sales_48h=None,
            )