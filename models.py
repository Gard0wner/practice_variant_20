"""
Моделі предметної області та стратегії ціноутворення (Варіант № 20).
Містить 4 доменні сутності та реалізацію патерна проєктування Strategy.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional


def current_timestamp() -> str:
    """Повертає поточну дату та час у форматі ISO."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Client:
    """Сутність 1: Клієнт майстерні виготовлення ключів."""

    def __init__(
        self,
        full_name: str,
        phone: str,
        is_regular: bool = False,
        client_id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        if not full_name or not full_name.strip():
            raise ValueError("ПІБ клієнта не може бути порожнім.")
        if not phone or not phone.strip():
            raise ValueError("Номер телефону не може бути порожнім.")

        self.id = client_id
        self.full_name = full_name.strip()
        self.phone = phone.strip()
        self.is_regular = bool(is_regular)
        self.created_at = created_at or current_timestamp()

    def promote_to_regular(self) -> None:
        """Переводить клієнта в категорію постійних."""
        self.is_regular = True

    def __str__(self) -> str:
        status_label = "Постійний (-10%)" if self.is_regular else "Звичайний"
        id_str = f"#{self.id}" if self.id is not None else "#NEW"
        return f"[{id_str}] {self.full_name} | Тел: {self.phone} | Статус: {status_label}"


class KeyType:
    """Сутність 2: Тип ключа в каталозі послуг майстерні."""

    COMPLEXITY_NAMES = {
        1: "Простий",
        2: "Середній",
        3: "Складний",
    }

    def __init__(
        self,
        name: str,
        complexity_level: int,
        base_price: float,
        estimated_minutes: int,
        key_type_id: Optional[int] = None,
    ) -> None:
        if not name or not name.strip():
            raise ValueError("Назва типу ключа не може бути порожньою.")
        if complexity_level not in (1, 2, 3):
            raise ValueError("Рівень складності має бути від 1 до 3.")
        if base_price <= 0:
            raise ValueError("Базова ціна повинна бути більшою за 0.")
        if estimated_minutes <= 0:
            raise ValueError("Час виготовлення повинен бути більшим за 0 хв.")

        self.id = key_type_id
        self.name = name.strip()
        self.complexity_level = int(complexity_level)
        self.base_price = round(float(base_price), 2)
        self.estimated_minutes = int(estimated_minutes)

    def complexity_label(self) -> str:
        """Повертає текстовий опис складності виготовлення."""
        return self.COMPLEXITY_NAMES.get(self.complexity_level, "Невідомо")

    def __str__(self) -> str:
        id_str = f"#{self.id}" if self.id is not None else "#NEW"
        return (
            f"[{id_str}] {self.name} | Складність: {self.complexity_level} ({self.complexity_label()}) "
            f"| Ціна: {self.base_price:.2f} грн | Час: ~{self.estimated_minutes} хв"
        )


class Order:
    """Сутність 3: Замовлення на виготовлення ключів із контролем життєвого циклу."""

    STATUS_NEW = "NEW"
    STATUS_IN_PROGRESS = "IN_PROGRESS"
    STATUS_READY = "READY"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_CANCELLED = "CANCELLED"

    ALLOWED_TRANSITIONS = {
        STATUS_NEW: {STATUS_IN_PROGRESS, STATUS_CANCELLED},
        STATUS_IN_PROGRESS: {STATUS_READY, STATUS_CANCELLED},
        STATUS_READY: {STATUS_COMPLETED},
        STATUS_COMPLETED: set(),
        STATUS_CANCELLED: set(),
    }

    STATUS_LABELS = {
        STATUS_NEW: "Прийнято (NEW)",
        STATUS_IN_PROGRESS: "У роботі (IN_PROGRESS)",
        STATUS_READY: "Готово до видачі (READY)",
        STATUS_COMPLETED: "Видано клієнту (COMPLETED)",
        STATUS_CANCELLED: "Скасовано (CANCELLED)",
    }

    def __init__(
        self,
        client_id: int,
        key_type_id: int,
        quantity: int,
        total_price: float,
        is_urgent: bool = False,
        status: str = STATUS_NEW,
        notes: str = "",
        order_id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        if quantity < 1 or quantity > 100:
            raise ValueError("Кількість ключів у замовленні має бути від 1 до 100.")
        if total_price < 0:
            raise ValueError("Підсумкова вартість не може бути від'ємною.")
        if status not in self.ALLOWED_TRANSITIONS:
            raise ValueError(f"Невідомий статус замовлення: {status}")

        self.id = order_id
        self.client_id = int(client_id)
        self.key_type_id = int(key_type_id)
        self.quantity = int(quantity)
        self.is_urgent = bool(is_urgent)
        self.status = status
        self.total_price = round(float(total_price), 2)
        self.created_at = created_at or current_timestamp()
        self.notes = notes.strip() if notes else ""

    def status_text(self) -> str:
        """Повертає текстове представлення поточного стану."""
        return self.STATUS_LABELS.get(self.status, self.status)

    def can_transition_to(self, new_status: str) -> bool:
        """Перевіряє, чи дозволений перехід із поточного статусу в new_status."""
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, set())

    def change_status(self, new_status: str) -> None:
        """Змінює статус замовлення згідно з бізнес-правилами BR-04 та BR-05."""
        if new_status not in self.ALLOWED_TRANSITIONS:
            raise ValueError(f"Невідомий цільовий статус: {new_status}")
        if not self.can_transition_to(new_status):
            allowed = ", ".join(sorted(self.ALLOWED_TRANSITIONS[self.status])) or "немає (термінальний стан)"
            raise ValueError(
                f"Недопустимий перехід статусу: {self.status} -> {new_status}. Дозволено: {allowed}."
            )
        self.status = new_status

    def __str__(self) -> str:
        id_str = f"#{self.id}" if self.id is not None else "#NEW"
        urgent_tag = " [ТЕРМІНОВО]" if self.is_urgent else ""
        return (
            f"Замовлення {id_str}{urgent_tag} | Клієнт ID:{self.client_id} | "
            f"Ключ ID:{self.key_type_id} x{self.quantity} шт. | "
            f"Сума: {self.total_price:.2f} грн | Статус: {self.status_text()}"
        )


class OrderStatusLog:
    """Сутність 4: Запис історії змін статусу замовлення."""

    def __init__(
        self,
        order_id: int,
        new_status: str,
        old_status: Optional[str] = None,
        comment: str = "",
        log_id: Optional[int] = None,
        changed_at: Optional[str] = None,
    ) -> None:
        self.id = log_id
        self.order_id = int(order_id)
        self.old_status = old_status
        self.new_status = new_status
        self.changed_at = changed_at or current_timestamp()
        self.comment = comment.strip() if comment else ""

    def __str__(self) -> str:
        prev = self.old_status if self.old_status else "СТВОРЕНО"
        note = f" ({self.comment})" if self.comment else ""
        return f"[{self.changed_at}] Замовлення #{self.order_id}: {prev} -> {self.new_status}{note}"


# ==============================================================================
# ПАТЕРН ПРОЄКТУВАННЯ: STRATEGY (Розрахунок вартості замовлення)
# ==============================================================================


class PricingStrategy(ABC):
    """Абстрактна стратегія розрахунку вартості виготовлення ключів."""

    @abstractmethod
    def calculate(self, base_price: float, quantity: int) -> float:
        """Обчислює підсумкову вартість замовлення."""

    @abstractmethod
    def description(self) -> str:
        """Повертає назву застосованого тарифу."""


class StandardPricingStrategy(PricingStrategy):
    """Стандартний тариф без націнок та знижок."""

    def calculate(self, base_price: float, quantity: int) -> float:
        return round(base_price * quantity, 2)

    def description(self) -> str:
        return "Стандартний тариф (100%)"


class UrgentPricingStrategy(PricingStrategy):
    """Термінове виготовлення поза чергою (+30% до вартості)."""

    URGENT_MULTIPLIER = 1.30

    def calculate(self, base_price: float, quantity: int) -> float:
        return round(base_price * quantity * self.URGENT_MULTIPLIER, 2)

    def description(self) -> str:
        return "Терміновий тариф (+30%)"


class LoyaltyPricingStrategy(PricingStrategy):
    """Тариф лояльності для постійних клієнтів або при опті від 5 шт. (-10%)."""

    LOYALTY_MULTIPLIER = 0.90

    def calculate(self, base_price: float, quantity: int) -> float:
        return round(base_price * quantity * self.LOYALTY_MULTIPLIER, 2)

    def description(self) -> str:
        return "Пільговий тариф лояльності / опт (-10%)"