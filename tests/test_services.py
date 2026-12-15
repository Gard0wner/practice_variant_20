"""
Автоматизовані тести бізнес-логіки та обробки помилок (services.py).
Використовує ізольовану базу SQLite :memory:.
"""

import unittest

from database import DatabaseManager
from models import Order
from services import WorkshopService


class TestWorkshopService(unittest.TestCase):
    def setUp(self) -> None:
        self.db = DatabaseManager(":memory:")
        self.service = WorkshopService(self.db)
        self.client = self.service.register_client("Коваленко Олег", "+380501234567", is_regular=False)
        self.key_type = self.service.add_key_type("Англійський", 1, 100.0, 10)

    def tearDown(self) -> None:
        self.db.close()

    def test_create_order_urgent_pricing(self) -> None:
        order, desc = self.service.create_order(
            client_id=self.client.id,
            key_type_id=self.key_type.id,
            quantity=2,
            is_urgent=True,
        )
        self.assertEqual(order.total_price, 260.0)
        self.assertIn("+30%", desc)

    def test_create_order_bulk_loyalty_discount(self) -> None:
        order, desc = self.service.create_order(
            client_id=self.client.id,
            key_type_id=self.key_type.id,
            quantity=5,
            is_urgent=False,
        )
        self.assertEqual(order.total_price, 450.0)
        self.assertIn("-10%", desc)

    def test_create_order_nonexistent_client_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.service.create_order(client_id=999, key_type_id=self.key_type.id, quantity=1)

    def test_duplicate_client_phone_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.service.register_client("Інший Клієнт", "+380501234567")

    def test_delete_client_with_orders_blocked(self) -> None:
        self.service.create_order(client_id=self.client.id, key_type_id=self.key_type.id, quantity=1)
        with self.assertRaises(ValueError):
            self.service.delete_client(self.client.id)

    def test_auto_loyalty_promotion_after_three_completed_orders(self) -> None:
        for idx in range(3):
            order, _ = self.service.create_order(self.client.id, self.key_type.id, 1)
            self.service.change_order_status(order.id, Order.STATUS_IN_PROGRESS)
            self.service.change_order_status(order.id, Order.STATUS_READY)
            _, promoted = self.service.change_order_status(order.id, Order.STATUS_COMPLETED)
            if idx < 2:
                self.assertFalse(promoted)
            else:
                self.assertTrue(promoted)

        updated_client = self.service.get_client(self.client.id)
        self.assertTrue(updated_client.is_regular)


if __name__ == "__main__":
    unittest.main()