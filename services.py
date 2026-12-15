"""
Шар бізнес-логіки майстерні виготовлення ключів.
З'єднує доменні моделі (models.py) та шар збереження даних (database.py).
"""

import sqlite3
from typing import List, Optional, Tuple

from database import DatabaseManager
from models import (
    Client,
    KeyType,
    LoyaltyPricingStrategy,
    Order,
    OrderStatusLog,
    PricingStrategy,
    StandardPricingStrategy,
    UrgentPricingStrategy,
)


class WorkshopService:
    """Основний сервіс керування процесами майстерні виготовлення ключів."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db = db_manager

    # Управління клієнтами

    def register_client(self, full_name: str, phone: str, is_regular: bool = False) -> Client:
        client = Client(full_name=full_name, phone=phone, is_regular=is_regular)
        try:
            return self.db.add_client(client)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Клієнт із номером телефону '{phone.strip()}' вже зареєстрований.") from exc

    def list_clients(self) -> List[Client]:
        return self.db.get_all_clients()

    # Управління каталогом ключів

    def add_key_type(
        self,
        name: str,
        complexity_level: int,
        base_price: float,
        estimated_minutes: int,
    ) -> KeyType:
        key_type = KeyType(
            name=name,
            complexity_level=complexity_level,
            base_price=base_price,
            estimated_minutes=estimated_minutes,
        )
        try:
            return self.db.add_key_type(key_type)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Тип ключа з назвою '{name.strip()}' вже існує в каталозі.") from exc

    def list_key_types(self) -> List[KeyType]:
        return self.db.get_all_key_types()

    # Розрахунок вартості (патерн Strategy) та замовлення

    def select_pricing_strategy(self, is_urgent: bool, is_regular_client: bool, quantity: int) -> PricingStrategy:
        """Обирає стратегію ціноутворення згідно з бізнес-правилом BR-03."""
        if is_urgent:
            return UrgentPricingStrategy()
        if is_regular_client or quantity >= 5:
            return LoyaltyPricingStrategy()
        return StandardPricingStrategy()

    def create_order(
        self,
        client_id: int,
        key_type_id: int,
        quantity: int,
        is_urgent: bool = False,
        notes: str = "",
    ) -> Tuple[Order, str]:
        """Створює замовлення, розраховує вартість і повертає (Order, опис_тарифу)."""
        client = self.db.get_client_by_id(client_id)
        if not client:
            raise ValueError(f"Клієнта з ID={client_id} не знайдено.")

        key_type = self.db.get_key_type_by_id(key_type_id)
        if not key_type:
            raise ValueError(f"Тип ключа з ID={key_type_id} не знайдено.")

        strategy = self.select_pricing_strategy(is_urgent, client.is_regular, quantity)
        total_price = strategy.calculate(key_type.base_price, quantity)

        order = Order(
            client_id=client.id,
            key_type_id=key_type.id,
            quantity=quantity,
            total_price=total_price,
            is_urgent=is_urgent,
            notes=notes,
        )
        saved_order = self.db.add_order(order)
        return saved_order, strategy.description()

    def list_orders(self) -> List[Order]:
        return self.db.get_all_orders()

    def get_order_details(self, order_id: int) -> Optional[Tuple[Order, Optional[Client], Optional[KeyType]]]:
        order = self.db.get_order_by_id(order_id)
        if not order:
            return None
        client = self.db.get_client_by_id(order.client_id)
        key_type = self.db.get_key_type_by_id(order.key_type_id)
        return order, client, key_type