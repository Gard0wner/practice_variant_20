"""
Автоматизовані модульні тести доменних моделей та стратегій ціноутворення (models.py).
"""

import unittest

from models import (
    Client,
    KeyType,
    LoyaltyPricingStrategy,
    Order,
    StandardPricingStrategy,
    UrgentPricingStrategy,
)


class TestDomainModels(unittest.TestCase):
    def setUp(self) -> None:
        self.order = Order(client_id=1, key_type_id=1, quantity=2, total_price=240.0)

    def test_client_promote_to_regular(self) -> None:
        client = Client("Петренко Іван", "+380501112233", is_regular=False)
        self.assertFalse(client.is_regular)
        client.promote_to_regular()
        self.assertTrue(client.is_regular)

    def test_key_type_validation_and_label(self) -> None:
        kt = KeyType("Сейфовий", complexity_level=3, base_price=300.0, estimated_minutes=30)
        self.assertEqual(kt.complexity_label(), "Складний")
        with self.assertRaises(ValueError):
            KeyType("Помилковий", complexity_level=5, base_price=100.0, estimated_minutes=10)

    def test_order_valid_lifecycle_transitions(self) -> None:
        self.assertEqual(self.order.status, Order.STATUS_NEW)
        self.order.change_status(Order.STATUS_IN_PROGRESS)
        self.assertEqual(self.order.status, Order.STATUS_IN_PROGRESS)
        self.order.change_status(Order.STATUS_READY)
        self.assertEqual(self.order.status, Order.STATUS_READY)
        self.order.change_status(Order.STATUS_COMPLETED)
        self.assertEqual(self.order.status, Order.STATUS_COMPLETED)

    def test_order_invalid_transition_new_to_completed(self) -> None:
        with self.assertRaises(ValueError):
            self.order.change_status(Order.STATUS_COMPLETED)

    def test_order_terminal_state_blocks_changes(self) -> None:
        self.order.change_status(Order.STATUS_CANCELLED)
        with self.assertRaises(ValueError):
            self.order.change_status(Order.STATUS_IN_PROGRESS)

    def test_pricing_strategies(self) -> None:
        self.assertEqual(StandardPricingStrategy().calculate(100.0, 3), 300.0)
        self.assertEqual(UrgentPricingStrategy().calculate(100.0, 2), 260.0)
        self.assertEqual(LoyaltyPricingStrategy().calculate(100.0, 5), 450.0)


if __name__ == "__main__":
    unittest.main()