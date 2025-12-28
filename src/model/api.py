import requests

from model.dataclasses import ItemShort, Order, OrderWithUser, UserShort

class Api:
    baseUrl = "https://api.warframe.market/v2"

    def get_items(self) -> list[ItemShort]:
        print("Fetching items...")
        url = f"{self.baseUrl}/items"
        r = requests.get(url=url)
        data = r.json()
        error = data["error"]
        if error:
            raise Exception(error)
        return [self._parse_item_short(item) for item in data["data"]]
        
    
    def get_top_orders(self, item: ItemShort) -> tuple[list[OrderWithUser], list[OrderWithUser]]:
        """
        Fetches the top sell and buy orders for a given item.
        Args:
            item (ItemShort): The item to fetch orders for.
        Returns:
            tuple[list[OrderWithUser], list[OrderWithUser]]: A tuple containing:
                - list[OrderWithUser]: List of top sell orders with associated user information.
                - list[OrderWithUser]: List of top buy orders with associated user information.
        Raises:
            Exception: If the API response contains an error.
        """
        
        print("Fetching top orders...")
        url = f"{self.baseUrl}/orders/item/{item.slug}/top"
        r = requests.get(url=url)
        data = r.json()
        
        error = data["error"]
        if error:
            raise Exception(error)
        
        sell_orders = [
            OrderWithUser(
                order=self._parse_order(order),
                user=self._parse_user_short(order["user"])
            )
            for order in data["data"]["sell"]
        ]
        
        buy_orders = [
            OrderWithUser(
                order=self._parse_order(order),
                user=self._parse_user_short(order["user"])
            )
            for order in data["data"]["buy"]
        ]
        return sell_orders, buy_orders
        
    def _parse_item_short(self, item_data) -> ItemShort:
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
                vaulted=item_data.get("vaulted"),
                trading_tax=item_data.get("tradingTax"),
                tradable=item_data.get("tradable"),
                i18n=item_data.get("i18n"),
            )
            
        
    def _parse_order(self, order_data: dict) -> Order:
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
    
    def _parse_user_short(self, user_data: dict) -> UserShort:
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