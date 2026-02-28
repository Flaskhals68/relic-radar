from abc import ABC, abstractmethod
from model.observer import Observer
from controller.maincontroller import MainController

class View(ABC, Observer):
    def __init__(self, controller: MainController) -> None:
        self.controller = controller
    
    @abstractmethod
    def run(self) -> None:
        raise NotImplementedError("view.run not implemented")