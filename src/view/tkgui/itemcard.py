import io
import requests
import threading
from tkinter import ttk
from model.dataclasses import ItemData
from PIL import Image, ImageOps, ImageTk


class ItemCard(ttk.Frame):
    IMAGE_AREA_HEIGHT = 150
    NAME_AREA_HEIGHT = 70
    MIN_IMAGE_HEIGHT = 60
    MAX_IMAGE_HEIGHT = 150

    _image_cache: dict[str, bytes] = {}

    def __init__(self, parent: ttk.Frame) -> None:
        super().__init__(parent, padding=18, style="Card.TFrame")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, minsize=self.IMAGE_AREA_HEIGHT)   # image
        self.rowconfigure(1, minsize=self.NAME_AREA_HEIGHT)    # name (2 lines)
        self.rowconfigure(6, weight=1)                         # spacer at bottom

        self._image_request_token = 0
        self._current_image_url: str | None = None
        self._tk_image: ImageTk.PhotoImage | None = None
        self._last_image_bytes: bytes | None = None
        self._img_w = self.IMAGE_AREA_HEIGHT
        self._img_h = self.IMAGE_AREA_HEIGHT

        self.image_box = ttk.Frame(self, style="ImageBox.TFrame")
        self.image_box.grid(row=0, column=0, sticky="nsew", pady=(0, 14))
        # Size is driven by the grid cell, not by the image inside it, so a large
        # image can't push the box around (and the image fills the box instead).
        self.image_box.grid_propagate(False)
        self.image_box.columnconfigure(0, weight=1)
        self.image_box.rowconfigure(0, weight=1)
        self.image_box.bind("<Configure>", self._on_image_box_resize)

        self.image_label = ttk.Label(
            self.image_box,
            text="No image",
            style="Image.TLabel",
            anchor="center",
            justify="center",
        )
        self.image_label.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

        self.name_label = ttk.Label(
            self,
            text="Item Name",
            style="CardTitle.TLabel",
            anchor="center",
        )
        # sticky nsew + centered anchor: a one-line name centers within the
        # reserved two-line height so the divider below aligns across cards.
        self.name_label.grid(row=1, column=0, sticky="nsew", pady=(0, 12))

        divider = ttk.Frame(self, style="Divider.TFrame", height=1)
        divider.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        # Price row: SELL / BUY, each a small caption above a large value.
        prices = ttk.Frame(self, style="Card.TFrame")
        prices.grid(row=3, column=0, sticky="ew")
        prices.columnconfigure(0, weight=1)
        prices.columnconfigure(1, weight=1)

        sell_col = ttk.Frame(prices, style="Card.TFrame")
        sell_col.grid(row=0, column=0, sticky="w")
        ttk.Label(sell_col, text="SELL", style="Caption.TLabel").grid(sticky="w")
        self.sell_label = ttk.Label(sell_col, text="-", style="Sell.TLabel")
        self.sell_label.grid(sticky="w")

        buy_col = ttk.Frame(prices, style="Card.TFrame")
        buy_col.grid(row=0, column=1, sticky="e")
        ttk.Label(buy_col, text="BUY", style="Caption.TLabel", anchor="e").grid(sticky="e")
        self.buy_label = ttk.Label(buy_col, text="-", style="Buy.TLabel", anchor="e")
        self.buy_label.grid(sticky="e")

        # 48h sales badge.
        badge_row = ttk.Frame(self, style="Card.TFrame")
        badge_row.grid(row=4, column=0, sticky="ew", pady=(14, 0))
        self.badge = ttk.Frame(badge_row, style="Badge.TFrame", padding=(10, 5))
        self.badge.grid(row=0, column=0, sticky="w")
        self.sales_label = ttk.Label(self.badge, text="", style="Badge.TLabel")
        self.sales_label.grid(row=0, column=0)

        self.orders_text = ttk.Label(
            self,
            text="",
            justify="left",
            style="Muted.TLabel",
        )
        self.orders_text.grid(row=5, column=0, sticky="ew", pady=(14, 0))

        self.bind("<Configure>", self._on_resize)
        self._empty()

    def _empty(self) -> None:
        self.set_item(
            ItemData(
                name="(empty)",
                buy_value=0,
                sell_value=0,
                top_sell_orders=[],
                top_buy_orders=[],
                sales_48h=None,
            )
        )

    def set_item(self, item: ItemData) -> None:
        self.name_label.config(text=item.name)
        self.sell_label.config(text=f"{item.sell_value}p")
        self.buy_label.config(text=f"{item.buy_value}p")

        if item.sales_48h is None:
            self.sales_label.config(text="Sales 48h  ·  —")
        else:
            self.sales_label.config(text=f"Sales 48h  ·  {item.sales_48h}")

        sell_orders = ", ".join(map(str, item.top_sell_orders[:5])) or "-"
        buy_orders = ", ".join(map(str, item.top_buy_orders[:5])) or "-"
        self.orders_text.config(
            text=f"Sellers   {sell_orders}\nBuyers    {buy_orders}"
        )

        self._set_image(item)

    def set_image_size(self, width: int, height: int) -> None:
        """Set the target image size and re-render the current image to fit."""
        width = max(80, int(width))
        height = min(self.MAX_IMAGE_HEIGHT, max(self.MIN_IMAGE_HEIGHT, int(height)))
        if width == self._img_w and height == self._img_h:
            return
        self._img_w, self._img_h = width, height
        if self._last_image_bytes is not None:
            self._apply_image_bytes(self._last_image_bytes)

    def _on_image_box_resize(self, event) -> None:
        self.set_image_size(event.width - 10, event.height - 10)

    def _on_resize(self, event) -> None:
        self.name_label.config(wraplength=max(140, event.width - 60))

    def _set_image(self, item: ItemData) -> None:
        self._image_request_token += 1
        token = self._image_request_token
        self._last_image_bytes = None

        if item.image_bytes is not None:
            self._last_image_bytes = item.image_bytes
            self._apply_image_bytes(item.image_bytes)
            return

        if not item.image_url:
            self._show_placeholder("No image")
            return

        self._current_image_url = item.image_url

        cached_bytes = self._image_cache.get(item.image_url)
        if cached_bytes is not None:
            self._last_image_bytes = cached_bytes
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
        self._last_image_bytes = image_bytes
        self._apply_image_bytes(image_bytes)

    def _apply_image_bytes(self, image_bytes: bytes) -> None:
        try:
            image = Image.open(io.BytesIO(image_bytes))
            image = image.convert("RGBA")
            image = ImageOps.contain(image, (self._img_w, self._img_h))
        except Exception:
            self._show_placeholder("Image unavailable")
            return

        self._tk_image = ImageTk.PhotoImage(image)
        self.image_label.config(image=self._tk_image, text="")

    def _show_placeholder(self, text: str) -> None:
        self._tk_image = None
        self.image_label.config(image="", text=text)
