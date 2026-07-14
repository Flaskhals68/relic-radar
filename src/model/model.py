from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from model.api import Api
from model.dataclasses import ItemShort, ItemData
from model.dataextractor import DataExtractor
from model.namematcher import UNTRADABLE_REWARDS, clean_ocr_name, resolve_item_name
from model.observer import Observable
from model.events import Event
from model.screencapture import screenshot

class Model(Observable):
    IMG_PATH = Path("tmp_data/screenshot.png")

    LOCAL_IMAGES = {
        "Forma Blueprint": Path(__file__).resolve().parents[2] / "images" / "forma.png",
    }

    def __init__(self) -> None:
        super().__init__()
        self.api = Api()
        self.data_extractor = DataExtractor()
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = self._init_item_map(self.items)
        self._local_image_cache: dict[str, bytes | None] = {}
    
    def _load_items(self):
        self.items: list[ItemShort] = self.api.get_items()
        self.item_map = self._init_item_map(self.items)
    
    def _init_item_map(self, items: list[ItemShort]) -> dict[str, ItemShort]:
        return {
            item.english.name: item
            for item in items
            if item.english is not None and item.english.name
        }
    
    def _get_item(self, name: str) -> tuple[str, ItemShort]:
        resolved = resolve_item_name(name, self.item_map.keys())
        if resolved is None:
            raise KeyError(f"Item '{name}' not found in item map")
        return resolved, self.item_map[resolved]

    def get_item_data(self, name: str, include_image: bool = False) -> ItemData:
        try:
            name, item_short = self._get_item(name)
        except KeyError:
            untradable = resolve_item_name(name, UNTRADABLE_REWARDS)
            if untradable is not None:
                return self._default_data(
                    untradable,
                    tradable=False,
                    image_bytes=self._local_image(untradable),
                )
            return self._default_data(clean_ocr_name(name) or name)

        
        try:
            sell_orders, buy_orders = self.api.get_top_orders(item_short.slug)
        except requests.RequestException:
            return self._default_data(name)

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
            
    def _local_image(self, name: str) -> bytes | None:
        path = self.LOCAL_IMAGES.get(name)
        if path is None:
            return None

        if name not in self._local_image_cache:
            try:
                self._local_image_cache[name] = path.read_bytes()
            except OSError:
                self._local_image_cache[name] = None

        return self._local_image_cache[name]

    def _default_data(
        self,
        name: str,
        tradable: bool = True,
        image_bytes: bytes | None = None,
    ) -> ItemData:
        return ItemData(
                name=name,
                sell_value=0,
                buy_value=0,
                top_sell_orders=[],
                top_buy_orders=[],
                sales_48h=None,
                tradable=tradable,
                image_bytes=image_bytes,
            )