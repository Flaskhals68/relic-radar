from enum import Enum, auto
from controller.maincontroller import MainController
from controller.controller import Controller
from model.model import Model
from view.cli import CliView
from view.tkgui.tkgui import TKGui
from view.view import View

from tkinter import ttk, Tk
import argparse

class ViewType(Enum):
    CLI = auto()
    GUI = auto()

class App:
    def __init__(self, view_type: ViewType) -> None:
        print("Init app...")
        self.model: Model = Model()
        self.controller: MainController = Controller(self.model)
        match view_type:
            case ViewType.CLI:
                self.view: View = CliView(self.controller)
            case ViewType.GUI:
                self.view = TKGui(self.controller)
            case _:
                raise ValueError(f"Unsupported view type: {view_type}")
        self.model.add_observer(self.view)
        
    def run(self):
        self.view.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Launch relic-radar with a view type")
    parser.add_argument("--view-type", "-v",
                        choices=["cli", "gui"],
                        default="gui",
                        help="Choose the view type to run: 'cli' or 'gui' (default: gui)")
    args = parser.parse_args()
    chosen = args.view_type.lower()
    view_type = ViewType.CLI if chosen == "cli" else ViewType.GUI

    app = App(view_type=view_type)
    app.run()