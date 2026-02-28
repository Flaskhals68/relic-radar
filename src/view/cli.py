from controller.maincontroller import MainController
from view.view import View

class CliView(View):
    def __init__(self, controller: MainController) -> None:
        super().__init__(controller)
    
    def update(self):
        pass

    def run(self):
        while True:
            cmd = input("Enter item name > ")
            try:
                print(f"Fetching: {cmd}")
                data = self.controller.get_data(cmd)
                print(f"Item: {data.name} \nSell value: {data.sell_value} \nBuy value: {data.buy_value}")
                print(f"Top sell orders: {data.top_sell_orders}")
                print(f"Top buy orders: {data.top_buy_orders}")
            except Exception as e:
                print(f"Failed to fetch data: {e}")
            