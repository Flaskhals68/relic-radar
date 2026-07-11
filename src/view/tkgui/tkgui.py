import tkinter.font as tkfont

import ttkbootstrap as ttk
from ttkbootstrap import Window
from typing import Any
from model.events import Event
from controller.maincontroller import MainController
from view.view import View
from view.tkgui.itemcard import ItemCard
import keyboard


class TKGui(View):
    MIN_WIDTH = 560
    MIN_HEIGHT = 620
    INIT_WIDTH = 1040
    INIT_HEIGHT = 720
    CARD_COUNT = 4

    CARD_MIN_WIDTH = 250
    CARD_PAD_X = 8
    CARD_PAD_Y = 8

    # Reference card size the font scale is measured against.
    REF_CARD_WIDTH = 250
    REF_CARD_HEIGHT = 440

    REFRESH_HOTKEY = "f5"

    # ------------------------------------------------------------------ palette
    APP_BG = "#0b1220"
    CARD_BG = "#151f31"
    IMAGEBOX_BG = "#0f1a29"
    DIVIDER = "#25344b"
    BADGE_BG = "#1e2c46"

    TEXT = "#f1f5f9"
    MUTED = "#8b98ad"
    CAPTION = "#64748b"
    SELL_ACCENT = "#38bdf8"
    BUY_ACCENT = "#4ade80"
    BADGE_ACCENT = "#fcd34d"
    ACCENT = "#38bdf8"

    def __init__(self, controller: MainController):
        self.controller = controller
        self._current_cols = self.CARD_COUNT
        self._scale_job = None
        self._init_root()
        self._build_layout()
        self._init_hotkeys()

    def run(self) -> None:
        self.root.mainloop()

    def update(self, event: str, data: Any = None) -> None:
        self._clear_error()
        match event:
            case Event.ITEMS_UPDATE:
                self._update_item_cards(data)
            case Event.NO_CLIENT_ERROR:
                self._display_error(error_msg="No Warframe client running")

    def _update_item_cards(self, data: Any):
        if not isinstance(data, list):
            return

        for i in range(self.CARD_COUNT):
            if i < len(data):
                self.cards[i].set_item(data[i])
            else:
                self.cards[i]._empty()

    def _display_error(self, error_msg: str):
        self.error_label.grid()
        self.error_label.configure(text=error_msg)

    def _clear_error(self):
        self.error_label.configure(text="")
        self.error_label.grid_remove()

    # --------------------------------------------------------------- appearance
    def _init_fonts(self) -> None:
        # Named fonts are shared by the styles below; resizing a font updates
        # every widget that uses it, which is how the UI scales fluidly.
        self._fonts = {
            "header": (tkfont.Font(family="Segoe UI Semibold", size=20), 20, 14),
            "title": (tkfont.Font(family="Segoe UI", size=15, weight="bold"), 15, 11),
            "price": (tkfont.Font(family="Segoe UI", size=21, weight="bold"), 21, 14),
            "caption": (tkfont.Font(family="Segoe UI", size=9), 9, 8),
            "badge": (tkfont.Font(family="Segoe UI", size=10, weight="bold"), 10, 8),
            "muted": (tkfont.Font(family="Segoe UI", size=10), 10, 8),
            "button": (tkfont.Font(family="Segoe UI", size=10), 10, 9),
        }

    def _font(self, key: str) -> tkfont.Font:
        return self._fonts[key][0]

    def _init_root(self) -> None:
        self.root = Window(themename="darkly")
        self.root.title("Relic Radar")
        self.root.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        self.root.geometry(f"{self.INIT_WIDTH}x{self.INIT_HEIGHT}")
        self.root.configure(background=self.APP_BG)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        self._init_fonts()
        style = ttk.Style()

        style.configure("App.TFrame", background=self.APP_BG)
        style.configure("Card.TFrame", background=self.CARD_BG)
        style.configure("ImageBox.TFrame", background=self.IMAGEBOX_BG)
        style.configure("Divider.TFrame", background=self.DIVIDER)
        style.configure("Badge.TFrame", background=self.BADGE_BG)

        style.configure(
            "Header.TLabel",
            background=self.APP_BG,
            foreground=self.TEXT,
            font=self._font("header"),
        )
        style.configure(
            "SubHeader.TLabel",
            background=self.APP_BG,
            foreground=self.MUTED,
            font=self._font("muted"),
        )
        style.configure(
            "Image.TLabel",
            background=self.IMAGEBOX_BG,
            foreground=self.MUTED,
            font=self._font("muted"),
            anchor="center",
            justify="center",
        )
        style.configure(
            "CardTitle.TLabel",
            background=self.CARD_BG,
            foreground=self.TEXT,
            font=self._font("title"),
            anchor="center",
        )
        style.configure(
            "Caption.TLabel",
            background=self.CARD_BG,
            foreground=self.CAPTION,
            font=self._font("caption"),
        )
        style.configure(
            "Sell.TLabel",
            background=self.CARD_BG,
            foreground=self.SELL_ACCENT,
            font=self._font("price"),
        )
        style.configure(
            "Buy.TLabel",
            background=self.CARD_BG,
            foreground=self.BUY_ACCENT,
            font=self._font("price"),
        )
        style.configure(
            "Badge.TLabel",
            background=self.BADGE_BG,
            foreground=self.BADGE_ACCENT,
            font=self._font("badge"),
        )
        style.configure(
            "Muted.TLabel",
            background=self.CARD_BG,
            foreground=self.MUTED,
            font=self._font("muted"),
        )
        style.configure(
            "Error.TLabel",
            background="#2a1416",
            foreground="#f87171",
            font=self._font("badge"),
            anchor="center",
            justify="center",
            padding=10,
        )

        style.configure(
            "Accent.TButton",
            font=self._font("button"),
            padding=(16, 9),
            background=self.ACCENT,
            foreground="#08131f",
            borderwidth=0,
            focuscolor=self.ACCENT,
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#7dd3fc"), ("pressed", "#0ea5e9")],
            foreground=[("active", "#08131f"), ("pressed", "#08131f")],
        )

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, padding=24, style="App.TFrame")
        outer.grid(row=0, column=0, sticky="nsew")
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        # Header bar: title + subtitle on the left, refresh on the right.
        header = ttk.Frame(outer, style="App.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        header.columnconfigure(0, weight=1)

        titles = ttk.Frame(header, style="App.TFrame")
        titles.grid(row=0, column=0, sticky="w")
        ttk.Label(titles, text="Relic Radar", style="Header.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            titles,
            text="Live Warframe.Market prices for your relic rewards",
            style="SubHeader.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ttk.Button(
            header,
            text=f"Refresh  ·  {self.REFRESH_HOTKEY.upper()}",
            style="Accent.TButton",
            command=self._refresh,
        ).grid(row=0, column=1, sticky="e")

        self.error_label = ttk.Label(outer, text="", style="Error.TLabel")
        self.error_label.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        self._clear_error()

        self.cards_frame = ttk.Frame(outer, style="App.TFrame")
        self.cards_frame.grid(row=3, column=0, sticky="nsew")

        self.cards: list[ItemCard] = []
        for _ in range(self.CARD_COUNT):
            self.cards.append(ItemCard(self.cards_frame))

        self._relayout_cards(cols=self.CARD_COUNT)
        self.cards_frame.bind("<Configure>", self._on_cards_frame_resize)

    # -------------------------------------------------------------- responsive
    def _columns_for_width(self, width: int) -> int:
        def fits(cols: int) -> bool:
            return width >= cols * self.CARD_MIN_WIDTH + (cols + 1) * 2 * self.CARD_PAD_X

        if fits(4):
            return 4
        if fits(2):
            return 2
        return 1

    def _on_cards_frame_resize(self, event) -> None:
        cols = self._columns_for_width(event.width)
        if cols != self._current_cols:
            self._relayout_cards(cols)

        # Debounce font scaling so a resize drag doesn't thrash the fonts.
        if self._scale_job is not None:
            self.root.after_cancel(self._scale_job)
        self._scale_job = self.root.after(
            40, lambda w=event.width, h=event.height: self._apply_scale(w, h)
        )

    def _apply_scale(self, frame_w: int, frame_h: int) -> None:
        self._scale_job = None
        cols = self._current_cols
        rows = (self.CARD_COUNT + cols - 1) // cols

        card_w = frame_w / cols
        card_h = frame_h / rows
        scale = min(card_w / self.REF_CARD_WIDTH, card_h / self.REF_CARD_HEIGHT)
        scale = max(0.85, min(scale, 1.8))

        for font, base, minimum in self._fonts.values():
            font.configure(size=max(minimum, round(base * scale)))

    def _relayout_cards(self, cols: int) -> None:
        self._current_cols = cols

        for card in self.cards:
            card.grid_forget()

        rows = (self.CARD_COUNT + cols - 1) // cols

        for i in range(self.CARD_COUNT):
            self.cards_frame.columnconfigure(i, weight=0, uniform="")
            self.cards_frame.rowconfigure(i, weight=0)

        for c in range(cols):
            self.cards_frame.columnconfigure(c, weight=1, uniform="cards")
        for r in range(rows):
            self.cards_frame.rowconfigure(r, weight=1, uniform="cardrows")

        for i, card in enumerate(self.cards):
            card.grid(
                row=i // cols,
                column=i % cols,
                sticky="nsew",
                padx=self.CARD_PAD_X,
                pady=self.CARD_PAD_Y,
            )

    def _init_hotkeys(self):
        keyboard.add_hotkey(self.REFRESH_HOTKEY, self._refresh)

    def _refresh(self):
        self.root.after(0, self.controller.update)
        return None
