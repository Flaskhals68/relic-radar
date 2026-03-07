from enum import Enum, auto
from controller.maincontroller import MainController
from controller.controller import Controller
from model.model import Model
from view.cli import CliView
from view.tkgui.tkgui import TKGui
from view.view import View

from tkinter import ttk, Tk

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
    app = App(view_type=ViewType.GUI)
    app.run()