from tkinter import ttk
from model.dataclasses import ItemData

class ItemCard(ttk.Frame):

    def __init__(self, parent: ttk.Frame) -> None:
        super().__init__(parent, padding=16, style="Card.TFrame")

        self.columnconfigure(0, weight=1)

        self.image_box = ttk.Frame(self, height=140, style="ImageBox.TFrame")
        self.image_box.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        self.name_label = ttk.Label(
            self,
            text="Item Name",
            style="CardTitle.TLabel",
            anchor="center"
        )
        self.name_label.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        prices = ttk.Frame(self)
        prices.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        prices.columnconfigure(0, weight=1)
        prices.columnconfigure(1, weight=1)

        self.sell_label = ttk.Label(prices, text="Sell: -", style="Value.TLabel")
        self.sell_label.grid(row=0, column=0, sticky="w")

        self.buy_label = ttk.Label(prices, text="Buy: -", style="Value.TLabel")
        self.buy_label.grid(row=0, column=1, sticky="e")

        self.orders_label = ttk.Label(
            self,
            text="Orders",
            style="Section.TLabel"
        )
        self.orders_label.grid(row=3, column=0, sticky="w", pady=(8, 4))

        self.orders_text = ttk.Label(
            self,
            text="",
            justify="left",
            style="Muted.TLabel"
        )
        self.orders_text.grid(row=4, column=0, sticky="ew")

        self._empty()

    def _empty(self) -> None:
        self.set_item(
            ItemData(
                name="(empty)",
                buy_value=0,
                sell_value=0,
                top_sell_orders=[],
                top_buy_orders=[],
            )
        )

    def set_item(self, item: ItemData) -> None:
        self.name_label.config(text=item.name)

        self.sell_label.config(text=f"Sell: {item.sell_value}p")
        self.buy_label.config(text=f"Buy: {item.buy_value}p")

        sell_orders = ", ".join(map(str, item.top_sell_orders[:5]))
        buy_orders = ", ".join(map(str, item.top_buy_orders[:5]))

        self.orders_text.config(
            text=f"Sellers: {sell_orders}\nBuyers: {buy_orders}"
        )