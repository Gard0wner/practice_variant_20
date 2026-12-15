"""
Навчальна практика з дисципліни «Конструювання програмного забезпечення»
Варіант № 20: Система управління майстернею виготовлення ключів
"""

from typing import Optional

from database import DatabaseManager
from models import Order
from services import WorkshopService


def input_int(prompt: str, allow_empty: bool = False) -> Optional[int]:
    """Безпечне зчитування цілого числа з консолі."""
    while True:
        raw = input(prompt).strip()
        if allow_empty and raw == "":
            return None
        try:
            return int(raw)
        except ValueError:
            print("Помилка вводу: очікується ціле число. Спробуйте ще раз.")


def input_float(prompt: str, allow_empty: bool = False) -> Optional[float]:
    """Безпечне зчитування дробового числа з консолі."""
    while True:
        raw = input(prompt).strip().replace(",", ".")
        if allow_empty and raw == "":
            return None
        try:
            return float(raw)
        except ValueError:
            print("Помилка вводу: очікується число (наприклад, 150.50). Спробуйте ще раз.")


def input_bool(prompt: str, allow_empty: bool = False) -> Optional[bool]:
    """Зчитування логічного вибору (1 — Так, 0 — Ні)."""
    while True:
        raw = input(prompt).strip().lower()
        if allow_empty and raw == "":
            return None
        if raw in {"1", "так", "y", "yes", "+"}:
            return True
        if raw in {"0", "ні", "n", "no", "-"}:
            return False
        print("Помилка вводу: введіть 1 (Так) або 0 (Ні).")


def confirm_action(prompt: str) -> bool:
    """Підтвердження критичної операції (видалення)."""
    answer = input(f"{prompt} (введіть 'так' або 'y' для підтвердження): ").strip().lower()
    return answer in {"так", "y", "yes"}


def print_menu() -> None:
    print("\n" + "=" * 70)
    print("МАЙСТЕРНЯ ВИГОТОВЛЕННЯ КЛЮЧІВ — ГОЛОВНЕ МЕНЮ (Варіант № 20)")
    print("=" * 70)
    print("1. Зареєструвати нового клієнта")
    print("2. Переглянути список клієнтів (та пошук за ПІБ/телефоном)")
    print("3. Додати тип ключа до каталогу")
    print("4. Переглянути каталог типів ключів")
    print("5. Оформити нове замовлення")
    print("6. Переглянути список замовлень та деталі за ID")
    print("7. Змінити статус замовлення (В роботу / Готово / Видати / Скасувати)")
    print("8. Переглянути історію статусів замовлення та статистику майстерні")
    print("9. Редагування та видалення даних (Клієнт / Ключ / Замовлення)")
    print("10. Пошук, фільтрація та сортування замовлень (SQL)")
    print("11. Заповнити БД демонстраційними даними (8 замовлень)")
    print("0. Вихід із програми")
    print("-" * 70)


def handle_register_client(service: WorkshopService) -> None:
    print("\n Реєстрація нового клієнта ")
    full_name = input("Введіть ПІБ клієнта: ").strip()
    phone = input("Введіть номер телефону: ").strip()
    is_regular = input_bool("Постійний клієнт? (1 - Так, 0 - Ні): ")
    client = service.register_client(full_name=full_name, phone=phone, is_regular=bool(is_regular))
    print(f"Успішно зареєстровано: {client}")


def handle_list_clients(service: WorkshopService) -> None:
    print("\n Список клієнтів майстерні ")
    query = input("Введіть текст для пошуку за ПІБ/телефоном (або Enter для всіх): ").strip()
    clients = service.search_clients(query) if query else service.list_clients()
    if not clients:
        print("Клієнтів за вашим запитом не знайдено." if query else "Список клієнтів порожній.")
        return
    for client in clients:
        print(client)


def handle_add_key_type(service: WorkshopService) -> None:
    print("\n Додавання типу ключа до каталогу ")
    name = input("Назва типу ключа (напр., Англійський, Сувальдний): ").strip()
    complexity = input_int("Рівень складності (1 - Простий, 2 - Середній, 3 - Складний): ")
    base_price = input_float("Базова ціна за 1 ключ (грн): ")
    estimated_minutes = input_int("Орієнтовний час виготовлення (хв): ")
    key_type = service.add_key_type(
        name=name,
        complexity_level=int(complexity),
        base_price=float(base_price),
        estimated_minutes=int(estimated_minutes),
    )
    print(f"Тип ключа додано: {key_type}")


def handle_list_key_types(service: WorkshopService) -> None:
    print("\n Каталог типів ключів ")
    key_types = service.list_key_types()
    if not key_types:
        print("Каталог типів ключів порожній.")
        return
    for key_type in key_types:
        print(key_type)


def handle_create_order(service: WorkshopService) -> None:
    print("\n Оформлення нового замовлення ")
    if not service.list_clients() or not service.list_key_types():
        print("Неможливо оформити замовлення: спочатку додайте хоча б одного клієнта та тип ключа.")
        return

    client_id = input_int("Введіть ID клієнта: ")
    key_type_id = input_int("Введіть ID типу ключа: ")
    quantity = input_int("Введіть кількість ключів (1–100): ")
    is_urgent = input_bool("Термінове замовлення (+30%)? (1 - Так, 0 - Ні): ")
    notes = input("Примітка до замовлення (необов'язково): ").strip()

    order, tariff_desc = service.create_order(
        client_id=int(client_id),
        key_type_id=int(key_type_id),
        quantity=int(quantity),
        is_urgent=bool(is_urgent),
        notes=notes,
    )
    print(f"Замовлення успішно створено! Застосовано: {tariff_desc}")
    print(order)


def handle_view_orders(service: WorkshopService) -> None:
    print("\n Список замовлень ")
    orders = service.list_orders()
    if not orders:
        print("Список замовлень порожній.")
        return

    for order in orders:
        print(order)

    order_id = input_int("\nВведіть ID замовлення для детального перегляду (або Enter для повернення): ", allow_empty=True)
    if order_id is None:
        return

    details = service.get_order_details(order_id)
    if not details:
        print(f"Замовлення з ID={order_id} не знайдено.")
        return

    order, client, key_type, logs = details
    print("\n" + "-" * 55)
    print(f"Деталі замовлення #{order.id}")
    print(f"Клієнт:      {client.full_name if client else 'Невідомо'} ({client.phone if client else '-'})")
    print(f"Тип ключа:   {key_type.name if key_type else 'Невідомо'}")
    print(f"Кількість:   {order.quantity} шт.")
    print(f"Терміново:   {'Так' if order.is_urgent else 'Ні'}")
    print(f"Вартість:    {order.total_price:.2f} грн")
    print(f"Статус:      {order.status_text()}")
    print(f"Створено:    {order.created_at}")
    print(f"Примітка:    {order.notes or 'відсутня'}")
    print("Журнал етапів:")
    for log in logs:
        print(f"  {log}")
    print("-" * 55)


def handle_change_order_status(service: WorkshopService) -> None:
    print("\n Зміна статусу виконання замовлення ")
    order_id = int(input_int("Введіть ID замовлення: "))
    details = service.get_order_details(order_id)
    if not details:
        print(f"Замовлення з ID={order_id} не знайдено.")
        return

    order, _, _, _ = details
    print(f"Поточний стан: {order.status_text()}")
    allowed = sorted(Order.ALLOWED_TRANSITIONS.get(order.status, set()))
    if not allowed:
        print("Замовлення перебуває у термінальному стані та не може бути змінене.")
        return

    print(f"Доступні наступні статуси: {', '.join(allowed)}")
    new_status = input("Введіть новий статус (IN_PROGRESS / READY / COMPLETED / CANCELLED): ").strip().upper()
    comment = input("Коментар до операції (необов'язково): ").strip()

    updated, promoted = service.change_order_status(order_id, new_status, comment)
    print(f"Статус оновлено! Новий стан: {updated.status_text()}")
    if promoted:
        print("Бонус програми лояльності: клієнт виконав 3 замовлення та отримав статус ПОСТІЙНОГО (-10%)!")


def handle_history_and_stats(service: WorkshopService) -> None:
    print("\n Статистика майстерні та журнал статусів ")
    stats = service.get_statistics()
    print(f"Усього замовлень у системі: {stats['total_orders']}")
    print(f"Виручка за виконаними (COMPLETED): {stats['completed_revenue']:.2f} грн")
    by_status = stats["by_status"]
    if by_status:
        print("Розподіл за статусами:")
        for st, cnt in by_status.items():
            print(f"  - {st}: {cnt} шт.")

    order_id = input_int("\nВведіть ID замовлення для перегляду історії переходів (або Enter для виходу): ", allow_empty=True)
    if order_id is None:
        return

    logs = service.get_order_history(order_id)
    print(f"\nІсторія змін статусів замовлення #{order_id}:")
    for log in logs:
        print(f"  {log}")


def handle_crud_menu(service: WorkshopService) -> None:
    print("\n Редагування та видалення даних ")
    print("1. Редагувати клієнта")
    print("2. Видалити клієнта")
    print("3. Редагувати тип ключа")
    print("4. Видалити тип ключа")
    print("5. Редагувати параметри нового замовлення (лише NEW)")
    print("6. Видалити замовлення (лише NEW або CANCELLED)")
    print("0. Назад")
    sub = input("Оберіть дію: ").strip()

    if sub == "1":
        cid = int(input_int("ID клієнта для редагування: "))
        name = input("Нове ПІБ (Enter — залишити без змін): ")
        phone = input("Новий телефон (Enter — залишити без змін): ")
        reg = input_bool("Постійний клієнт? 1/0 (Enter — без змін): ", allow_empty=True)
        updated = service.update_client(cid, name or None, phone or None, reg)
        print(f"Оновлено: {updated}")

    elif sub == "2":
        cid = int(input_int("ID клієнта для видалення: "))
        client = service.get_client(cid)
        if confirm_action(f"Видалити клієнта {client.full_name}?"):
            service.delete_client(cid)
            print("Клієнта видалено.")
        else:
            print("Видалення скасовано.")

    elif sub == "3":
        kid = int(input_int("ID типу ключа для редагування: "))
        name = input("Нова назва (Enter — без змін): ")
        comp = input_int("Нова складність 1–3 (Enter — без змін): ", allow_empty=True)
        price = input_float("Нова базова ціна (Enter — без змін): ", allow_empty=True)
        mins = input_int("Новий час у хв (Enter — без змін): ", allow_empty=True)
        updated = service.update_key_type(kid, name or None, comp, price, mins)
        print(f"Оновлено: {updated}")

    elif sub == "4":
        kid = int(input_int("ID типу ключа для видалення: "))
        kt = service.get_key_type(kid)
        if confirm_action(f"Видалити тип ключа '{kt.name}'?"):
            service.delete_key_type(kid)
            print("Тип ключа видалено.")
        else:
            print("Видалення скасовано.")

    elif sub == "5":
        oid = int(input_int("ID замовлення для редагування: "))
        qty = input_int("Нова кількість ключів 1–100 (Enter — без змін): ", allow_empty=True)
        urg = input_bool("Термінове? 1/0 (Enter — без змін): ", allow_empty=True)
        notes = input("Нова примітка (Enter — без змін): ")
        updated, tariff = service.update_order_parameters(oid, qty, urg, notes if notes != "" else None)
        print(f"Замовлення оновлено ({tariff}): {updated}")

    elif sub == "6":
        oid = int(input_int("ID замовлення для видалення: "))
        if confirm_action(f"Видалити замовлення #{oid}?"):
            service.delete_order(oid)
            print("Замовлення видалено.")
        else:
            print("Видалення скасовано.")


def handle_search_orders(service: WorkshopService) -> None:
    print("\n Пошук, фільтрація та сортування замовлень ")
    status = input("Фільтр за статусом (NEW, IN_PROGRESS, READY, COMPLETED, CANCELLED або Enter — усі): ").strip()
    client_query = input("Пошук за ПІБ клієнта або приміткою (або Enter — без фільтра): ").strip()
    print("Варіанти сортування: id_asc, id_desc, price_asc, price_desc, date_desc")
    sort_by = input("Оберіть сортування (за замовчуванням id_asc): ").strip() or "id_asc"

    results = service.search_orders(status=status or None, client_query=client_query or None, sort_by=sort_by)
    if not results:
        print("За заданими критеріями замовлень не знайдено.")
        return
    print(f"\nЗнайдено замовлень: {len(results)}")
    for order in results:
        print(order)


def main() -> None:
    db_manager = DatabaseManager("workshop.db")
    service = WorkshopService(db_manager)

    try:
        while True:
            print_menu()
            choice = input("Оберіть пункт меню (0–11): ").strip()

            try:
                if choice == "0":
                    print("Роботу програми завершено. Усі зміни збережено у workshop.db.")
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
                elif choice == "7":
                    handle_change_order_status(service)
                elif choice == "8":
                    handle_history_and_stats(service)
                elif choice == "9":
                    handle_crud_menu(service)
                elif choice == "10":
                    handle_search_orders(service)
                elif choice == "11":
                    count = service.seed_demo_data()
                    print(f"Успішно додано 4 клієнтів, 4 типи ключів та {count} демонстраційних замовлень!")
                else:
                    print("Помилка: неправильний пункт меню. Введіть число від 0 до 11.")
            except ValueError as err:
                print(f"Помилка бізнес-правила або вводу: {err}")
            except Exception as err:
                print(f"Непередбачена помилка: {err}")
    finally:
        db_manager.close()


if __name__ == "__main__":
    main()