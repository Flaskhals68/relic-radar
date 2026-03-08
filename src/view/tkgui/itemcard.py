import io
import requests
import threading
from tkinter import ttk
from model.dataclasses import ItemData
from PIL import Image, ImageOps, ImageTk

class ItemCard(ttk.Frame):
    IMAGE_WIDTH = 200
    IMAGE_HEIGHT = 100

    _image_cache: dict[str, bytes] = {}

    def __init__(self, parent: ttk.Frame) -> None:
        super().__init__(parent, padding=16, style="Card.TFrame")

        self.columnconfigure(0, weight=1)

        self._image_request_token = 0
        self._current_image_url: str | None = None
        self._tk_image: ImageTk.PhotoImage | None = None

        self.image_box = ttk.Frame(self, height=self.IMAGE_HEIGHT, style="ImageBox.TFrame")
        self.image_box.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.image_box.grid_propagate(False)
        self.image_box.columnconfigure(0, weight=1)
        self.image_box.rowconfigure(0, weight=1)

        self.image_label = ttk.Label(
            self.image_box,
            text="No image",
            style="Image.TLabel",
            anchor="center",
            justify="center",
        )
        self.image_label.grid(row=0, column=0, sticky="nsew")

        self.name_label = ttk.Label(
            self,
            text="Item Name",
            style="CardTitle.TLabel",
            anchor="center",
            wraplength=self.IMAGE_WIDTH
        )
        self.name_label.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        prices = ttk.Frame(self, style="Card.TFrame")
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

        sell_orders = ", ".join(map(str, item.top_sell_orders[:5])) or "-"
        buy_orders = ", ".join(map(str, item.top_buy_orders[:5])) or "-"

        self.orders_text.config(
            text=f"Sellers: {sell_orders}\nBuyers: {buy_orders}"
        )

        self._set_image(item)

    def _set_image(self, item: ItemData) -> None:
        self._image_request_token += 1
        token = self._image_request_token

        if item.image_bytes is not None:
            self._apply_image_bytes(item.image_bytes)
            return

        if not item.image_url:
            self._show_placeholder("No image")
            return

        self._current_image_url = item.image_url

        cached_bytes = self._image_cache.get(item.image_url)
        if cached_bytes is not None:
            self._apply_image_bytes(cached_bytes)
            return

        self._show_placeholder("Loading image...")

        threading.Thread(
            target=self._download_image,
            args=(item.image_url, token),
            daemon=True,
        ).start()

    def _download_image(self, image_url: str, token: int) -> None:
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            image_bytes = response.content
        except requests.RequestException:
            image_bytes = None

        self.after(
            0,
            lambda: self._finish_image_load(token, image_url, image_bytes),
        )

    def _finish_image_load(
        self,
        token: int,
        image_url: str,
        image_bytes: bytes | None,
    ) -> None:
        if token != self._image_request_token:
            return

        if image_url != self._current_image_url:
            return

        if image_bytes is None:
            self._show_placeholder("Image unavailable")
            return

        self._image_cache[image_url] = image_bytes
        self._apply_image_bytes(image_bytes)

    def _apply_image_bytes(self, image_bytes: bytes) -> None:
        try:
            image = Image.open(io.BytesIO(image_bytes))
            image = image.convert("RGBA")
            image = ImageOps.contain(image, (self.IMAGE_WIDTH, self.IMAGE_HEIGHT))
        except Exception:
            self._show_placeholder("Image unavailable")
            return

        self._tk_image = ImageTk.PhotoImage(image)
        self.image_label.config(image=self._tk_image, text="")

    def _show_placeholder(self, text: str) -> None:
        self._tk_image = None
        self.image_label.config(image="", text=text)