from controller.maincontroller import MainController
from model.model import Model

class Controller(MainController):
    def __init__(self, model) -> None:
        super().__init__()
        self.model: Model = model
    
    # TODO: return actual data from model
    def get_data(self, item: str) -> list[dict[str, str]]:
        return [{}]