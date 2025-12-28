from enum import Enum, auto
from controller.maincontroller import MainController
from controller.controller import Controller
from model.model import Model
from view.cli import CliView
from view.view import View

class ViewType(Enum):
    CLI = auto
    GUI = auto

class App:
    def __init__(self, view_type: ViewType) -> None:
        print("Init app...")
        self.model: Model = Model()
        self.controller: MainController = Controller(self.model)
        if view_type == ViewType.CLI:
            self.view: View = CliView()
        else:
            raise ValueError(f"Unsupported view type: {view_type}")
        
    def run(self):
        pass


if __name__ == "__main__":
    app = App(ViewType.CLI)
    app.run()