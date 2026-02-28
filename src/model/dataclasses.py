from dataclasses import dataclass
from typing import Optional

@dataclass
class ItemI18N:
    name: str
    description: Optional[str] = None
    wiki_link: Optional[str] = None
    icon: str = ""
    thumb: str = ""
    sub_icon: Optional[str] = None

@dataclass
class ItemShort:
    id: str
    slug: str
    game_ref: str
    tags: list[str]
    set_root: Optional[bool] = None
    set_parts: Optional[list[str]] = None
    quantity_in_set: Optional[int] = None
    rarity: Optional[str] = None
    bulk_tradable: Optional[bool] = None
    subtypes: Optional[list[str]] = None
    max_rank: Optional[int] = None
    max_charges: Optional[int] = None
    max_amber_stars: Optional[int] = None
    max_cyan_stars: Optional[int] = None
    base_endo: Optional[int] = None
    endo_multiplier: Optional[float] = None
    ducats: Optional[int] = None
    vosfor: Optional[int] = None
    req_mastery_rank: Optional[int] = None
    vaulted: Optional[bool] = None
    trading_tax: Optional[int] = None
    tradable: Optional[bool] = None
    i18n: Optional[dict[str, ItemI18N]] = None
    
@dataclass
class Order:
    id: str
    type: str
    platinum: int
    quantity: int
    per_trade: Optional[int] = None
    rank: Optional[int] = None
    charges: Optional[int] = None
    subtype: Optional[str] = None
    amber_stars: Optional[int] = None
    cyan_stars: Optional[int] = None
    visible: bool = True
    created_at: str = ""
    updated_at: str = ""
    item_id: str = ""
    group: str = ""
    
@dataclass
class Activity:
    # Define fields for Activity as needed
    pass

@dataclass
class UserShort:
    id: str
    ingame_name: str
    avatar: Optional[str] = None
    reputation: int = 0
    locale: str = ""
    platform: str = ""
    crossplay: bool = False
    status: str = ""
    activity: Optional[Activity] = None
    last_seen: str = ""
    
@dataclass
class OrderWithUser:
    order: Order
    user: UserShort

@dataclass
class ItemData:
    name: str
    buy_value: int
    sell_value: int
    top_sell_orders: list[int]
    top_buy_orders: list[int]
    