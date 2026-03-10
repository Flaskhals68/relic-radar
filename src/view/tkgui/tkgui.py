import ttkbootstrap as ttk
from ttkbootstrap import Window
from typing import Any
from model.events import Event
from controller.maincontroller import MainController
from view.view import View
from view.tkgui.itemcard import ItemCard
import keyboard

class TKGui(View):
    MIN_WIDTH = 500
    MIN_HEIGHT = 500
    CARD_COUNT = 4
    
    CARD_MIN_WIDTH = 260
    CARD_PAD_X = 6
    CARD_PAD_Y = 6
    
    REFRESH_HOTKEY = "f5"
    
    def __init__(self, controller: MainController):
        self.controller = controller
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

    def _init_root(self) -> None:
        self.root = Window(themename="darkly")

        self.root.title("Relic Radar")
        self.root.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        style = ttk.Style()

        style.configure(
            "Card.TFrame",
            background="#1e293b",
            relief="flat",
            borderwidth=0,
        )

        style.configure(
        "Image.TLabel",
        background="#334155",
        foreground="#cbd5e1",
        font=("Segoe UI", 10),
        anchor="center",
        justify="center",
        )

        style.configure(
            "CardTitle.TLabel",
            background="#1e293b",
            foreground="#f8fafc",
            font=("Segoe UI", 14, "bold"),
            anchor="center",
        )

        style.configure(
            "Value.TLabel",
            background="#1e293b",
            foreground="#e2e8f0",
            font=("Segoe UI", 11),
        )

        style.configure(
            "Section.TLabel",
            background="#1e293b",
            foreground="#94a3b8",
            font=("Segoe UI", 10, "bold"),
        )

        style.configure(
            "Muted.TLabel",
            background="#1e293b",
            foreground="#cbd5f5",
            font=("Segoe UI", 10),
        )

        style.configure(
            "Error.TLabel",
            background="#2b2b2b",
            foreground="#ef4444",
            font=("Segoe UI", 10, "bold"),
            anchor="center",
            justify="center",
        )

        style.configure(
            "TButton",
            font=("Segoe UI", 10),
            padding=(10, 6),
        )

        style.map(
            "TButton",
            foreground=[("pressed", "#ffffff"), ("active", "#ffffff")],
        )

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, padding=20)
        outer.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(2, weight=1)

        self.error_label = ttk.Label(outer, text="", style="Error.TLabel")
        self.error_label.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._clear_error()

        self.cards_frame = ttk.Frame(outer)
        self.cards_frame.grid(row=2, column=0, sticky="nsew")
            
        self.cards: list[ItemCard] = []
        for _ in range(self.CARD_COUNT):
            self.cards.append(ItemCard(self.cards_frame))
            
        controls = ttk.Frame(outer)
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(controls, text=f"Refresh ({self.REFRESH_HOTKEY.capitalize()})", command=self._refresh).grid(row=0, column=0, padx=(0, 8))

        self._relayout_cards(cols=self.CARD_COUNT)

        self.cards_frame.bind("<Configure>", self._on_cards_frame_resize)

    def _on_cards_frame_resize(self, event) -> None:
        needed_for_4 = 4 * self.CARD_MIN_WIDTH + 8 * self.CARD_PAD_X
        cols = 4 if event.width >= needed_for_4 else 2

        if cols != self._current_cols:
            self._relayout_cards(cols)

    def _relayout_cards(self, cols: int) -> None:
        self._current_cols = cols

        for card in self.cards:
            card.grid_forget()

        rows = (self.CARD_COUNT + cols - 1) // cols

        for c in range(self.CARD_COUNT):
            self.cards_frame.columnconfigure(c, weight=0, uniform="")
        for r in range(self.CARD_COUNT):
            self.cards_frame.rowconfigure(r, weight=0)

        for c in range(cols):
            self.cards_frame.columnconfigure(c, weight=1, uniform="cards")
        for r in range(rows):
            self.cards_frame.rowconfigure(r, weight=1)

        for i, card in enumerate(self.cards):
            row = i // cols
            col = i % cols
            card.grid(
                row=row,
                column=col,
                sticky="nsew",
                padx=self.CARD_PAD_X,
                pady=self.CARD_PAD_Y,
            )

    def _init_hotkeys(self):
        keyboard.add_hotkey(
            self.REFRESH_HOTKEY,
            self._refresh
        )
        
    def _refresh(self):
        self.root.after(0, self.controller.update)
        return None