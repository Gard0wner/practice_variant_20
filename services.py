"""
Шар бізнес-логіки майстерні виготовлення ключів (Варіант № 20).
"""

import sqlite3
from typing import Dict, List, Optional, Tuple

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

    #  CRUD клієнтів 

    def register_client(self, full_name: str, phone: str, is_regular: bool = False) -> Client:
        client = Client(full_name=full_name, phone=phone, is_regular=is_regular)
        try:
            return self.db.add_client(client)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Клієнт із номером телефону '{phone.strip()}' вже зареєстрований.") from exc

    def list_clients(self) -> List[Client]:
        return self.db.get_all_clients()

    def get_client(self, client_id: int) -> Client:
        client = self.db.get_client_by_id(client_id)
        if not client:
            raise ValueError(f"Клієнта з ID={client_id} не знайдено.")
        return client

    def update_client(
        self,
        client_id: int,
        full_name: Optional[str] = None,
        phone: Optional[str] = None,
        is_regular: Optional[bool] = None,
    ) -> Client:
        client = self.get_client(client_id)
        if full_name is not None and full_name.strip():
            client.full_name = full_name.strip()
        if phone is not None and phone.strip():
            client.phone = phone.strip()
        if is_regular is not None:
            client.is_regular = bool(is_regular)

        try:
            self.db.update_client(client)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Номер телефону '{client.phone}' вже використовується іншим клієнтом.") from exc
        return client

    def delete_client(self, client_id: int) -> None:
        self.get_client(client_id)
        try:
            self.db.delete_client(client_id)
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Неможливо видалити клієнта ID={client_id}: у нього є пов'язані замовлення."
            ) from exc

    #  CRUD каталогу ключів 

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

    def get_key_type(self, key_type_id: int) -> KeyType:
        key_type = self.db.get_key_type_by_id(key_type_id)
        if not key_type:
            raise ValueError(f"Тип ключа з ID={key_type_id} не знайдено.")
        return key_type

    def update_key_type(
        self,
        key_type_id: int,
        name: Optional[str] = None,
        complexity_level: Optional[int] = None,
        base_price: Optional[float] = None,
        estimated_minutes: Optional[int] = None,
    ) -> KeyType:
        kt = self.get_key_type(key_type_id)
        updated_kt = KeyType(
            name=name.strip() if (name is not None and name.strip()) else kt.name,
            complexity_level=complexity_level if complexity_level is not None else kt.complexity_level,
            base_price=base_price if base_price is not None else kt.base_price,
            estimated_minutes=estimated_minutes if estimated_minutes is not None else kt.estimated_minutes,
            key_type_id=kt.id,
        )
        try:
            self.db.update_key_type(updated_kt)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Тип ключа з назвою '{updated_kt.name}' вже існує.") from exc
        return updated_kt

    def delete_key_type(self, key_type_id: int) -> None:
        self.get_key_type(key_type_id)
        try:
            self.db.delete_key_type(key_type_id)
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Неможливо видалити тип ключа ID={key_type_id}: він використовується у замовленнях."
            ) from exc

    #  Ціноутворення та життєвий цикл замовлень (День 10) 

    def select_pricing_strategy(self, is_urgent: bool, is_regular_client: bool, quantity: int) -> PricingStrategy:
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
        client = self.get_client(client_id)
        key_type = self.get_key_type(key_type_id)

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

    def start_order_processing(self, order_id: int, comment: str = "") -> Tuple[Order, int]:
        key_type = self.get_key_type(self._require_order(order_id).key_type_id)
        note = comment.strip() or "Майстер розпочав нарізання дублікатів"
        order, _ = self.change_order_status(order_id, Order.STATUS_IN_PROGRESS, note)
        return order, key_type.estimated_minutes * order.quantity

    def _require_order(self, order_id: int) -> Order:
        order = self.db.get_order_by_id(order_id)
        if not order:
            raise ValueError(f"Замовлення з ID={order_id} не знайдено.")
        return order

    def change_order_status(self, order_id: int, new_status: str, comment: str = "") -> Tuple[Order, bool]:
        """
        Переводить замовлення у новий стан з перевіркою життєвого циклу,
        записом у журнал статусів та автоматичним присвоєнням статусу постійного клієнта
        після 3-го виконаного замовлення. Повертає (Order, чи_підвищено_клієнта).
        """
        order = self._require_order(order_id)
        normalized_status = new_status.strip().upper()
        old_status = order.status

        # Перевірка допустимості переходу згідно з бізнес-правилами BR-04 та BR-05
        order.change_status(normalized_status)

        promote_client_id: Optional[int] = None
        if normalized_status == Order.STATUS_COMPLETED:
            completed_before = self.db.count_completed_orders_for_client(order.client_id)
            client = self.db.get_client_by_id(order.client_id)
            if client and not client.is_regular and (completed_before + 1) >= 3:
                promote_client_id = client.id

        self.db.update_order_status_with_log(
            order_id=order.id,
            old_status=old_status,
            new_status=normalized_status,
            comment=comment.strip(),
            promote_client_id=promote_client_id,
        )
        return order, (promote_client_id is not None)

    def update_order_parameters(
        self,
        order_id: int,
        quantity: Optional[int] = None,
        is_urgent: Optional[bool] = None,
        notes: Optional[str] = None,
    ) -> Tuple[Order, str]:
        order = self._require_order(order_id)
        if order.status != Order.STATUS_NEW:
            raise ValueError(
                f"Редагування дозволено лише для замовлень у статусі NEW (поточний: {order.status})."
            )

        new_qty = quantity if quantity is not None else order.quantity
        if new_qty < 1 or new_qty > 100:
            raise ValueError("Кількість ключів у замовленні має бути від 1 до 100.")
        new_urgent = is_urgent if is_urgent is not None else order.is_urgent
        new_notes = notes.strip() if notes is not None else order.notes

        client = self.get_client(order.client_id)
        key_type = self.get_key_type(order.key_type_id)
        strategy = self.select_pricing_strategy(new_urgent, client.is_regular, new_qty)

        order.quantity = new_qty
        order.is_urgent = new_urgent
        order.total_price = strategy.calculate(key_type.base_price, new_qty)
        order.notes = new_notes

        self.db.update_order_details(order)
        return order, strategy.description()

    def delete_order(self, order_id: int) -> None:
        order = self._require_order(order_id)
        if order.status not in {Order.STATUS_NEW, Order.STATUS_CANCELLED}:
            raise ValueError(
                f"Неможливо видалити замовлення #{order_id} у статусі '{order.status}'. "
                "Дозволено видаляти лише NEW або CANCELLED."
            )
        self.db.delete_order(order_id)

    def list_orders(self) -> List[Order]:
        return self.db.get_all_orders()

    def get_order_details(
        self, order_id: int
    ) -> Optional[Tuple[Order, Optional[Client], Optional[KeyType], List[OrderStatusLog]]]:
        order = self.db.get_order_by_id(order_id)
        if not order:
            return None
        client = self.db.get_client_by_id(order.client_id)
        key_type = self.db.get_key_type_by_id(order.key_type_id)
        logs = self.db.get_order_logs(order.id)
        return order, client, key_type, logs

    def get_order_history(self, order_id: int) -> List[OrderStatusLog]:
        self._require_order(order_id)
        return self.db.get_order_logs(order_id)

    def get_statistics(self) -> Dict[str, object]:
        return self.db.get_workshop_statistics()