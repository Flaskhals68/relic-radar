import asyncio
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from model.dataclasses import ItemI18N, ItemShort, ItemFull, Order, OrderWithUser, UserShort


class ApiError(RuntimeError):
    pass


class Api:
    base_url = "https://api.warframe.market/v2"
    assets_base_url = "https://warframe.market/static/assets"
    # The v2 API does not yet expose trade statistics, so sales volume is read
    # from the still-supported v1 statistics endpoint.
    stats_base_url = "https://api.warframe.market/v1"

    def __init__(self) -> None:
        self._session = requests.Session()

        retry = Retry(
            total=3,
            backoff_factor=0.5,
            backoff_jitter=0.3,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
            respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_maxsize=8)
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)

    def get_items(self) -> list[ItemShort]:
        payload = self._get_json("/items")
        return [self._parse_item_short(item) for item in payload["data"]]

    def get_top_orders(self, slug: str) -> tuple[list[OrderWithUser], list[OrderWithUser]]:
        payload = self._get_json(f"/orders/item/{slug}/top")
        data = payload["data"]

        sell_orders = [
            OrderWithUser(
                order=self._parse_order(order),
                user=self._parse_user_short(order["user"]),
            )
            for order in data["sell"]
        ]
        buy_orders = [
            OrderWithUser(
                order=self._parse_order(order),
                user=self._parse_user_short(order["user"]),
            )
            for order in data["buy"]
        ]
        return sell_orders, buy_orders

    async def get_top_orders_async(self, slug: str) -> tuple[list[OrderWithUser], list[OrderWithUser]]:
        return await asyncio.to_thread(self.get_top_orders, slug)

    def get_item_image_url(
        self,
        item: ItemShort | ItemFull,
        language: str = "en",
    ) -> str | None:
        localized = item.i18n.get(language) or item.i18n.get("en")
        if localized is None:
            return None

        image_path = localized.sub_icon

        if not image_path:
            return None

        return f"{self.assets_base_url}/{image_path}"

    def get_item_image(
        self,
        item: ItemShort | ItemFull,
        language: str = "en",
    ) -> bytes | None:
        image_url = self.get_item_image_url(item, language=language)
        if image_url is None:
            return None

        response = self._session.get(image_url, timeout=10)
        response.raise_for_status()
        return response.content

    def get_item_full(self, slug: str):
        item_data = self._get_json(f"/item/{slug}")
        return self._parse_item_full(item_data["data"])

    def get_sales_48h(self, slug: str) -> int:
        """Total number of completed sales for an item over the last 48 hours."""
        response = self._session.get(
            f"{self.stats_base_url}/items/{slug}/statistics", timeout=10
        )
        response.raise_for_status()
        payload = response.json().get("payload", {})
        buckets = payload.get("statistics_closed", {}).get("48hours") or []
        return sum(bucket.get("volume", 0) for bucket in buckets)

    def _get_json(self, path: str) -> dict[str, Any]:
        response = self._session.get(f"{self.base_url}{path}", timeout=10)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        error = payload.get("error")
        if error:
            raise ApiError(str(error))

        return payload

    def _parse_item_short(self, item_data: dict[str, Any]) -> ItemShort:
        i18n_raw = item_data.get("i18n") or {}
        i18n = {
            locale: ItemI18N(
                name=localized.get("name", ""),
                description=localized.get("description"),
                wiki_link=localized.get("wikiLink"),
                icon=localized.get("icon"),
                thumb=localized.get("thumb"),
                sub_icon=localized.get("subIcon"),
            )
            for locale, localized in i18n_raw.items()
        }

        return ItemShort(
            id=item_data.get("id", ""),
            slug=item_data.get("slug", ""),
            game_ref=item_data.get("gameRef", ""),
            tags=item_data.get("tags", []),
            set_root=item_data.get("setRoot"),
            set_parts=item_data.get("setParts"),
            quantity_in_set=item_data.get("quantityInSet"),
            rarity=item_data.get("rarity"),
            bulk_tradable=item_data.get("bulkTradable"),
            subtypes=item_data.get("subtypes"),
            max_rank=item_data.get("maxRank"),
            max_charges=item_data.get("maxCharges"),
            max_amber_stars=item_data.get("maxAmberStars"),
            max_cyan_stars=item_data.get("maxCyanStars"),
            base_endo=item_data.get("baseEndo"),
            endo_multiplier=item_data.get("endoMultiplier"),
            ducats=item_data.get("ducats"),
            vosfor=item_data.get("vosfor"),
            req_mastery_rank=item_data.get("reqMasteryRank"),
            trading_tax=item_data.get("tradingTax"),
            tradable=item_data.get("tradable"),
            i18n=i18n,
        )
        
    def _parse_item_full(self, item_data: dict[str, Any]) -> ItemFull:
        i18n_raw = item_data.get("i18n") or {}
        i18n = {
            locale: ItemI18N(
                name=localized.get("name", ""),
                description=localized.get("description"),
                wiki_link=localized.get("wikiLink"),
                icon=localized.get("icon"),
                thumb=localized.get("thumb"),
                sub_icon=localized.get("subIcon"),
            )
            for locale, localized in i18n_raw.items()
        }

        return ItemFull(
            id=item_data.get("id", ""),
            slug=item_data.get("slug", ""),
            game_ref=item_data.get("gameRef", ""),
            tags=item_data.get("tags", []),
            set_root=item_data.get("setRoot"),
            set_parts=item_data.get("setParts"),
            quantity_in_set=item_data.get("quantityInSet"),
            rarity=item_data.get("rarity"),
            bulk_tradable=item_data.get("bulkTradable"),
            subtypes=item_data.get("subtypes"),
            max_rank=item_data.get("maxRank"),
            max_charges=item_data.get("maxCharges"),
            max_amber_stars=item_data.get("maxAmberStars"),
            max_cyan_stars=item_data.get("maxCyanStars"),
            base_endo=item_data.get("baseEndo"),
            endo_multiplier=item_data.get("endoMultiplier"),
            ducats=item_data.get("ducats"),
            vosfor=item_data.get("vosfor"),
            req_mastery_rank=item_data.get("reqMasteryRank"),
            vaulted=item_data.get("vaulted"),
            trading_tax=item_data.get("tradingTax"),
            tradable=item_data.get("tradable"),
            i18n=i18n
        )

    def _parse_order(self, order_data: dict[str, Any]) -> Order:
        return Order(
            id=order_data.get("id", ""),
            type=order_data.get("type", ""),
            platinum=order_data.get("platinum", 0),
            quantity=order_data.get("quantity", 0),
            per_trade=order_data.get("perTrade"),
            rank=order_data.get("rank"),
            charges=order_data.get("charges"),
            subtype=order_data.get("subtype"),
            amber_stars=order_data.get("amberStars"),
            cyan_stars=order_data.get("cyanStars"),
            visible=order_data.get("visible", True),
            created_at=order_data.get("createdAt", ""),
            updated_at=order_data.get("updatedAt", ""),
            item_id=order_data.get("itemId", ""),
            group=order_data.get("group", ""),
        )

    def _parse_user_short(self, user_data: dict[str, Any]) -> UserShort:
        return UserShort(
            id=user_data.get("id", ""),
            ingame_name=user_data.get("inGameName", ""),
            avatar=user_data.get("avatar"),
            reputation=user_data.get("reputation", 0),
            locale=user_data.get("locale", ""),
            platform=user_data.get("platform", ""),
            crossplay=user_data.get("crossplay", False),
            status=user_data.get("status", ""),
            activity=user_data.get("activity"),
            last_seen=user_data.get("lastSeen", ""),
        )
