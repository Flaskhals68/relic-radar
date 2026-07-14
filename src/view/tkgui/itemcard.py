import io
import requests
import threading
from tkinter import ttk
from model.dataclasses import ItemData
from PIL import Image, ImageOps, ImageTk


class ItemCard(ttk.Frame):
    NAME_AREA_V = 70
    NAME_AREA_H = 32
    MIN_IMAGE_HEIGHT = 60
    MAX_IMAGE_HEIGHT = 150
    H_IMAGE_WIDTH = 140

    _image_cache: dict[str, bytes] = {}

    def __init__(self, parent: ttk.Frame) -> None:
        super().__init__(parent, padding=16, style="Card.TFrame")

        self._horizontal: bool | None = None
        self._image_request_token = 0
        self._current_image_url: str | None = None
        self._tk_image: ImageTk.PhotoImage | None = None
        self._last_image_bytes: bytes | None = None
        self._img_w = self.MAX_IMAGE_HEIGHT
        self._img_h = self.MAX_IMAGE_HEIGHT

        # --- image ------------------------------------------------------------
        self.image_box = ttk.Frame(self, style="ImageBox.TFrame")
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

        # --- data content -----------------------------------------------------
        self.content = ttk.Frame(self, style="Card.TFrame")

        self.name_label = ttk.Label(
            self.content, text="Item Name", style="CardTitle.TLabel"
        )
        self.divider = ttk.Frame(self.content, style="Divider.TFrame", height=1)

        self.prices = ttk.Frame(self.content, style="Card.TFrame")
        self.prices.columnconfigure(0, weight=1)
        self.prices.columnconfigure(1, weight=1)
        self.sell_col = ttk.Frame(self.prices, style="Card.TFrame")
        self.sell_col.grid(row=0, column=0, sticky="w")
        ttk.Label(self.sell_col, text="SELL", style="Caption.TLabel").grid(sticky="w")
        self.sell_label = ttk.Label(self.sell_col, text="-", style="Sell.TLabel")
        self.sell_label.grid(sticky="w")
        self.buy_col = ttk.Frame(self.prices, style="Card.TFrame")
        self.buy_col.grid(row=0, column=1, sticky="e")
        ttk.Label(self.buy_col, text="BUY", style="Caption.TLabel", anchor="e").grid(sticky="e")
        self.buy_label = ttk.Label(self.buy_col, text="-", style="Buy.TLabel", anchor="e")
        self.buy_label.grid(sticky="e")

        # Shown in place of the price columns when the item cannot be traded.
        self.untradable_label = ttk.Label(
            self.prices, text="Not tradable", style="Muted.TLabel"
        )

        self.badge_row = ttk.Frame(self.content, style="Card.TFrame")
        self.badge = ttk.Frame(self.badge_row, style="Badge.TFrame", padding=(10, 5))
        self.badge.grid(row=0, column=0)
        self.sales_label = ttk.Label(self.badge, text="", style="Badge.TLabel")
        self.sales_label.grid(row=0, column=0)

        self.orders_text = ttk.Label(
            self.content, text="", justify="left", style="Muted.TLabel"
        )

        self.content.bind("<Configure>", self._on_content_resize)
        self.set_orientation(horizontal=False)
        self.clear()

    # ---------------------------------------------------------------- layout
    def set_orientation(self, horizontal: bool) -> None:
        """Vertical: image on top, data stacked below. Horizontal: image on the
        left with a compact data block (name, then prices + sales on one row,
        then orders) on the right so the row stays short."""
        if horizontal == self._horizontal:
            return
        self._horizontal = horizontal

        self.image_box.grid_forget()
        self.content.grid_forget()
        for w in (self.name_label, self.divider, self.prices, self.badge_row, self.orders_text):
            w.grid_forget()
        for i in range(2):
            self.columnconfigure(i, weight=0, minsize=0)
            self.rowconfigure(i, weight=0, minsize=0)
        for r in range(6):
            self.content.rowconfigure(r, weight=0, minsize=0)
        self.content.columnconfigure(0, weight=1)

        if horizontal:
            self.content.columnconfigure(1, weight=0)
            self.content.rowconfigure(0, minsize=self.NAME_AREA_H)
            self.content.rowconfigure(3, weight=1)
            self.name_label.configure(anchor="w")
            self.name_label.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
            self.prices.grid(row=1, column=0, sticky="ew", pady=(0, 10))
            self.badge_row.grid(row=1, column=1, sticky="e", padx=(16, 0), pady=(0, 10))
            self.orders_text.grid(row=2, column=0, columnspan=2, sticky="ew")

            self.columnconfigure(0, minsize=self.H_IMAGE_WIDTH)
            self.columnconfigure(1, weight=1)
            self.rowconfigure(0, weight=1)
            self.image_box.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
            self.content.grid(row=0, column=1, sticky="nsew")
        else:
            self.content.columnconfigure(1, weight=1)
            self.content.rowconfigure(0, minsize=self.NAME_AREA_V)
            self.content.rowconfigure(5, weight=1)
            self.name_label.configure(anchor="center")
            self.name_label.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 12))
            self.divider.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            self.prices.grid(row=2, column=0, columnspan=2, sticky="ew")
            self.badge_row.grid(row=3, column=0, columnspan=2, sticky="w", pady=(14, 0))
            self.orders_text.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(14, 0))

            self.columnconfigure(0, weight=1)
            self.rowconfigure(0, weight=1, minsize=self.MIN_IMAGE_HEIGHT)
            self.image_box.grid(row=0, column=0, sticky="nsew", pady=(0, 14))
            self.content.grid(row=1, column=0, sticky="nsew")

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

    def _on_content_resize(self, event) -> None:
        self.name_label.config(wraplength=max(120, event.width - 8))

    # ----------------------------------------------------------------- data
    def clear(self) -> None:
        """Reset the card to its empty, no-item state."""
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

        # An untradable reward has no listing on the market, so a price of "0p"
        # would read as a failed lookup rather than the truth.
        self.sell_label.config(text="-" if not item.tradable else f"{item.sell_value}p")
        self.buy_label.config(text="-" if not item.tradable else f"{item.buy_value}p")
        self._set_untradable(not item.tradable)

        if item.sales_48h is None:
            self.sales_label.config(text="Sales 48h -")
        else:
            self.sales_label.config(text=f"Sales 48h - {item.sales_48h}")

        sell_orders = ", ".join(map(str, item.top_sell_orders[:5])) or "-"
        buy_orders = ", ".join(map(str, item.top_buy_orders[:5])) or "-"
        self.orders_text.config(
            text=f"Sellers   {sell_orders}\nBuyers    {buy_orders}"
        )

        self._set_image(item)

    def _set_untradable(self, untradable: bool) -> None:
        if untradable:
            self.sell_col.grid_remove()
            self.buy_col.grid_remove()
            self.untradable_label.grid(row=0, column=0, columnspan=2, sticky="w")
        else:
            self.untradable_label.grid_remove()
            # grid_remove() remembers the placement, so grid() restores it.
            self.sell_col.grid()
            self.buy_col.grid()

    # ---------------------------------------------------------------- image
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