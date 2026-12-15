"""
Шар бізнес-логіки майстерні виготовлення ключів (Варіант № 20).
Інкапсулює бізнес-правила, контроль життєвого циклу замовлення, вибір стратегії ціноутворення,
валідацію даних та SQL-фільтрацію.
"""

import re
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

    PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s()]{7,20}$")

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db = db_manager

    def _validate_phone(self, phone: str) -> str:
        cleaned = phone.strip() if phone else ""
        if not self.PHONE_PATTERN.match(cleaned):
            raise ValueError(
                "Некоректний формат телефону. Використовуйте 7–20 символів (цифри, +, -, пробіли)."
            )
        return cleaned

    def _require_order(self, order_id: int) -> Order:
        order = self.db.get_order_by_id(order_id)
        if not order:
            raise ValueError(f"Замовлення з ID={order_id} не знайдено.")
        return order

    #  CRUD та пошук клієнтів 

    def register_client(self, full_name: str, phone: str, is_regular: bool = False) -> Client:
        valid_phone = self._validate_phone(phone)
        client = Client(full_name=full_name, phone=valid_phone, is_regular=is_regular)
        try:
            return self.db.add_client(client)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Клієнт із номером телефону '{valid_phone}' вже зареєстрований.") from exc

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
            client.phone = self._validate_phone(phone)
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

    def search_clients(self, query: str) -> List[Client]:
        if not query or not query.strip():
            return self.db.get_all_clients()
        return self.db.search_clients(query)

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

    #  Ціноутворення (Strategy) та життєвий цикл замовлень 

    def select_pricing_strategy(self, is_urgent: bool, is_regular_client: bool, quantity: int) -> PricingStrategy:
        """Обирає конкретну стратегію ціноутворення (патерн Strategy)."""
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

    def change_order_status(self, order_id: int, new_status: str, comment: str = "") -> Tuple[Order, bool]:
        """
        Переводить замовлення у новий стан з перевіркою життєвого циклу,
        записом у журнал статусів та автоматичним присвоєнням статусу постійного клієнта
        після 3-го виконаного замовлення. Повертає (Order, чи_підвищено_клієнта).
        """
        order = self._require_order(order_id)
        normalized_status = new_status.strip().upper()
        old_status = order.status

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

    def search_orders(
        self,
        status: Optional[str] = None,
        client_query: Optional[str] = None,
        sort_by: str = "id_asc",
    ) -> List[Order]:
        normalized_status = status.strip().upper() if (status and status.strip()) else None
        if normalized_status and normalized_status not in Order.ALLOWED_TRANSITIONS:
            raise ValueError(f"Невідомий статус для фільтрації: {normalized_status}")
        return self.db.filter_and_sort_orders(
            status=normalized_status,
            client_query=client_query,
            sort_by=sort_by,
        )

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

    def seed_demo_data(self) -> int:
        """Заповнює базу демонстраційними записами (8 замовлень) для перевірки пошуку/фільтрації."""
        if self.db.get_all_clients() or self.db.get_all_key_types():
            raise ValueError("База даних вже містить записи. Демо-наповнення доступне лише для порожньої БД.")

        c1 = self.register_client("Коваленко Олександр Ігорович", "+380501234567", True)
        c2 = self.register_client("Мельник Ірина Сергіївна", "+380672345678", False)
        c3 = self.register_client("Бондаренко Дмитро Васильович", "+380933456789", True)
        c4 = self.register_client("Ткаченко Олена Миколаївна", "+380664567890", False)

        k1 = self.add_key_type("Англійський циліндровий", 1, 120.0, 10)
        k2 = self.add_key_type("Сувальдний сейфовий", 2, 250.0, 25)
        k3 = self.add_key_type("Домофонний RFID-брелок", 1, 90.0, 5)
        k4 = self.add_key_type("Автомобільний ключ із чипом", 3, 1200.0, 60)

        o1, _ = self.create_order(c1.id, k1.id, 2, False, "Дублікати для квартири")
        self.change_order_status(o1.id, Order.STATUS_IN_PROGRESS, "Взято в роботу")
        self.change_order_status(o1.id, Order.STATUS_READY, "Нарізано та перевірено")
        self.change_order_status(o1.id, Order.STATUS_COMPLETED, "Оплачено та видано")

        o2, _ = self.create_order(c2.id, k2.id, 1, True, "Терміново, втрачено основний ключ")
        self.change_order_status(o2.id, Order.STATUS_IN_PROGRESS, "Позачергова обробка")
        self.change_order_status(o2.id, Order.STATUS_READY, "Готово")

        o3, _ = self.create_order(c3.id, k3.id, 6, False, "Для офісу (опт)")
        self.change_order_status(o3.id, Order.STATUS_IN_PROGRESS, "Прошивка міток")

        self.create_order(c4.id, k4.id, 1, True, "Авто Toyota Camry")
        self.create_order(c1.id, k3.id, 3, False, "Для батьків")

        o6, _ = self.create_order(c2.id, k1.id, 1, False, "Помилкове замовлення")
        self.change_order_status(o6.id, Order.STATUS_CANCELLED, "Клієнт знайшов ключ")

        o7, _ = self.create_order(c3.id, k2.id, 2, False, "Гаражний замок")
        self.change_order_status(o7.id, Order.STATUS_IN_PROGRESS, "У роботі")
        self.change_order_status(o7.id, Order.STATUS_READY, "Очікує клієнта")
        self.change_order_status(o7.id, Order.STATUS_COMPLETED, "Видано")

        self.create_order(c4.id, k1.id, 5, False, "Для орендарів")
        return 8