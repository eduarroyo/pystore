from random import randint

class InventoryRepository:
    def get_stock_by_product_id(self, product_id:int):
        return {
            "product_id": product_id,
            "quantity": randint(0, 100)
        }

    def get_product_by_id(self, product_id: int):
        if product_id == 999:
            return None

        return {
            "product_id": product_id
        }