import os
import keyboard
from typing import Any
from controller.maincontroller import MainController
from view.view import View
from model.events import Event

class CliView(View):
    def __init__(self, controller: MainController) -> None:
        super().__init__(controller)
    
    def update(self, event: str, data: Any = None):
        try:
            os.system("cls")
        except Exception:
            pass
        
        match event:
            case Event.ITEMS_UPDATE:
                if not data:
                    print("No items returned.")
                    return
                
                for item in data:
                    self._print_item(item)
                    
            case Event.NO_CLIENT_ERROR:
                print("ERROR: No Warframe client running")
                    
            case _:
                pass
                
    def run(self):
        while True:
            print("Press F5 to update > ")
            keyboard.wait("f5")
            self.controller.update()
            
    def _format_value(self, v: Any) -> str:
        try:
            if isinstance(v, int):
                return f"{v:,}"
            if isinstance(v, float):
                return f"{v:,.2f}"
            return str(v)
        except Exception:
            return str(v)

    def _print_item(self, item: Any) -> None:
        width = 60
        sep = "-" * width
        name = getattr(item, "name", "<unknown>")
        sell = self._format_value(getattr(item, "sell_value", "N/A"))
        buy = self._format_value(getattr(item, "buy_value", "N/A"))

        print(sep)
        print(name.center(width))
        print(sep)
        print(f"{'Sell Value:':15} {sell}")
        print(f"{'Buy Value:':15} {buy}")
        top_sells = getattr(item, "top_sell_orders", None)
        top_buys = getattr(item, "top_buy_orders", None)
        if top_sells:
            print("\nTop sell orders: ", end="")
            print(", ".join(str(o) for o in top_sells[:5]))
        else:
            print("\nNo current sell orders")
        if top_buys:
            print("\nTop buy orders: ", end="")
            print(", ".join(str(o) for o in top_buys[:5]))
        else:
            print("\nNo current buy orders")
        # print(sep)
        print()