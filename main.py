"""
Навчальна практика з дисципліни «Конструювання програмного забезпечення»
Варіант № 20: Система управління майстернею виготовлення ключів
"""

from database import DatabaseManager
from services import WorkshopService


def input_int(prompt: str) -> int:
    """Безпечне зчитування цілого числа з консолі."""
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Помилка вводу: очікується ціле число. Спробуйте ще раз.")


def input_float(prompt: str) -> float:
    """Безпечне зчитування дробового числа з консолі."""
    while True:
        raw = input(prompt).strip().replace(",", ".")
        try:
            return float(raw)
        except ValueError:
            print("Помилка вводу: очікується число (наприклад, 150.50). Спробуйте ще раз.")


def input_bool(prompt: str) -> bool:
    """Зчитування логічного вибору (1 — Так, 0 — Ні)."""
    while True:
        raw = input(prompt).strip().lower()
        if raw in {"1", "так", "y", "yes", "+"}:
            return True
        if raw in {"0", "ні", "n", "no", "-"}:
            return False
        print("Помилка вводу: введіть 1 (Так) або 0 (Ні).")


def print_menu() -> None:
    print("\n" + "=" * 65)
    print("МАЙСТЕРНЯ ВИГОТОВЛЕННЯ КЛЮЧІВ — ГОЛОВНЕ МЕНЮ (Варіант № 20)")
    print("=" * 65)
    print("1. Зареєструвати нового клієнта")
    print("2. Переглянути список клієнтів")
    print("3. Додати тип ключа до каталогу")
    print("4. Переглянути каталог типів ключів")
    print("5. Оформити нове замовлення")
    print("6. Переглянути список замовлень та деталі за ID")
    print("7. Змінити статус виконання замовлення")
    print("8. Переглянути історію статусів та статистику")
    print("0. Вихід із програми")
    print("-" * 65)


def handle_register_client(service: WorkshopService) -> None:
    print("\n--- Реєстрація нового клієнта ---")
    full_name = input("Введіть ПІБ клієнта: ").strip()
    phone = input("Введіть номер телефону: ").strip()
    is_regular = input_bool("Постійний клієнт? (1 - Так, 0 - Ні): ")
    client = service.register_client(full_name=full_name, phone=phone, is_regular=is_regular)
    print(f"Успішно зареєстровано: {client}")


def handle_list_clients(service: WorkshopService) -> None:
    print("\n--- Список клієнтів майстерні ---")
    clients = service.list_clients()
    if not clients:
        print("Список клієнтів порожній.")
        return
    for client in clients:
        print(client)


def handle_add_key_type(service: WorkshopService) -> None:
    print("\n--- Додавання типу ключа до каталогу ---")
    name = input("Назва типу ключа (напр., Англійський, Сувальдний): ").strip()
    complexity = input_int("Рівень складності (1 - Простий, 2 - Середній, 3 - Складний): ")
    base_price = input_float("Базова ціна за 1 ключ (грн): ")
    estimated_minutes = input_int("Орієнтовний час виготовлення (хв): ")
    key_type = service.add_key_type(
        name=name,
        complexity_level=complexity,
        base_price=base_price,
        estimated_minutes=estimated_minutes,
    )
    print(f"Тип ключа додано: {key_type}")


def handle_list_key_types(service: WorkshopService) -> None:
    print("\n--- Каталог типів ключів ---")
    key_types = service.list_key_types()
    if not key_types:
        print("Каталог типів ключів порожній.")
        return
    for key_type in key_types:
        print(key_type)


def handle_create_order(service: WorkshopService) -> None:
    print("\n--- Оформлення нового замовлення ---")
    clients = service.list_clients()
    key_types = service.list_key_types()

    if not clients or not key_types:
        print("Неможливо оформити замовлення: спочатку додайте хоча б одного клієнта та тип ключа.")
        return

    client_id = input_int("Введіть ID клієнта: ")
    key_type_id = input_int("Введіть ID типу ключа: ")
    quantity = input_int("Введіть кількість ключів (1–100): ")
    is_urgent = input_bool("Термінове замовлення (+30%)? (1 - Так, 0 - Ні): ")
    notes = input("Примітка до замовлення (необов'язково): ").strip()

    order, tariff_desc = service.create_order(
        client_id=client_id,
        key_type_id=key_type_id,
        quantity=quantity,
        is_urgent=is_urgent,
        notes=notes,
    )
    print(f"Замовлення успішно створено! Застосовано: {tariff_desc}")
    print(order)


def handle_view_orders(service: WorkshopService) -> None:
    print("\n--- Список замовлень ---")
    orders = service.list_orders()
    if not orders:
        print("Список замовлень порожній.")
        return

    for order in orders:
        print(order)

    detail_choice = input("\nВведіть ID замовлення для детального перегляду (або Enter для повернення): ").strip()
    if not detail_choice:
        return
    try:
        order_id = int(detail_choice)
    except ValueError:
        print("Некоректний ID замовлення.")
        return

    details = service.get_order_details(order_id)
    if not details:
        print(f"Замовлення з ID={order_id} не знайдено.")
        return

    order, client, key_type = details
    print("\n" + "-" * 50)
    print(f"Деталі замовлення #{order.id}")
    print(f"Клієнт:      {client.full_name if client else 'Невідомо'} ({client.phone if client else '-'})")
    print(f"Тип ключа:   {key_type.name if key_type else 'Невідомо'}")
    print(f"Кількість:   {order.quantity} шт.")
    print(f"Терміново:   {'Так' if order.is_urgent else 'Ні'}")
    print(f"Вартість:    {order.total_price:.2f} грн")
    print(f"Статус:      {order.STATUS_LABELS.get(order.status, order.status)}")
    print(f"Створено:    {order.created_at}")
    print(f"Примітка:    {order.notes or 'відсутня'}")
    print("-" * 50)


def main() -> None:
    db_manager = DatabaseManager("workshop.db")
    service = WorkshopService(db_manager)

    while True:
        print_menu()
        choice = input("Оберіть пункт меню (0–8): ").strip()

        try:
            if choice == "0":
                print("Роботу програми завершено. Дані збережено у workshop.db.")
                break
            elif choice == "1":
                handle_register_client(service)
            elif choice == "2":
                handle_list_clients(service)
            elif choice == "3":
                handle_add_key_type(service)
            elif choice == "4":
                handle_list_key_types(service)
            elif choice == "5":
                handle_create_order(service)
            elif choice == "6":
                handle_view_orders(service)
            elif choice in {"7", "8"}:
                print("Функція буде реалізована пізніше.")
            else:
                print("Помилка: неправильний пункт меню. Введіть число від 0 до 8.")
        except ValueError as err:
            print(f"Помилка бізнес-правила або вводу: {err}")
        except Exception as err:
            print(f"Непередбачена помилка: {err}")


if __name__ == "__main__":
    main()