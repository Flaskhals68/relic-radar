from dataclasses import dataclass, field

@dataclass
class ItemI18N:
    name: str
    description: str | None = None
    wiki_link: str | None = None
    icon: str | None = None
    thumb: str | None = None
    sub_icon: str | None = None

@dataclass
class ItemShort:
    id: str
    slug: str
    game_ref: str
    tags: list[str] = field(default_factory=list)
    set_root: bool | None = None
    set_parts: list[str] | None = None
    quantity_in_set: int | None = None
    rarity: str | None = None
    bulk_tradable: bool | None = None
    subtypes: list[str] | None = None
    max_rank: int | None = None
    max_charges: int | None = None
    max_amber_stars: int | None = None
    max_cyan_stars: int | None = None
    base_endo: int | None = None
    endo_multiplier: float | None = None
    ducats: int | None = None
    vosfor: int | None = None
    req_mastery_rank: int | None = None
    vaulted: bool | None = None
    trading_tax: int | None = None
    tradable: bool | None = None
    i18n: dict[str, ItemI18N] = field(default_factory=dict)

    @property
    def english(self) -> ItemI18N | None:
        return self.i18n.get("en")

@dataclass
class Order:
    id: str
    type: str
    platinum: int
    quantity: int
    per_trade: int | None = None
    rank: int | None = None
    charges: int | None = None
    subtype: str | None = None
    amber_stars: int | None = None
    cyan_stars: int | None = None
    visible: bool = True
    created_at: str = ""
    updated_at: str = ""
    item_id: str = ""
    group: str = ""

@dataclass
class UserShort:
    id: str
    ingame_name: str
    avatar: str | None = None
    reputation: int = 0
    locale: str = ""
    platform: str = ""
    crossplay: bool = False
    status: str = ""
    activity: dict | None = None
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
    sales_48h: int | None = None
    image_url: str | None = None
    image_bytes: bytes | None = None
    tradable: bool = True
    
@dataclass
class ItemFull:
    id: str
    slug: str
    game_ref: str
    tags: list[str] = field(default_factory=list)
    set_root: bool | None = None
    set_parts: list[str] | None = None
    quantity_in_set: int | None = None
    rarity: str | None = None
    bulk_tradable: bool | None = None
    subtypes: list[str] | None = None
    max_rank: int | None = None
    max_charges: int | None = None
    max_amber_stars: int | None = None
    max_cyan_stars: int | None = None
    base_endo: int | None = None
    endo_multiplier: float | None = None
    ducats: int | None = None
    vosfor: int | None = None
    req_mastery_rank: int | None = None
    vaulted: bool | None = None
    trading_tax: int | None = None
    tradable: bool | None = None
    i18n: dict[str, ItemI18N] = field(default_factory=dict)