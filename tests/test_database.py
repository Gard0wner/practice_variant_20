"""
Автоматизовані інтеграційні тести SQLite (database.py):
CRUD, транзакційний журнал статусів, SQL-пошук/сортування та повторне відкриття файлу БД.
"""

from pathlib import Path
import tempfile
import unittest

from database import DatabaseManager
from models import Client, KeyType, Order


class TestDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self.db = DatabaseManager(":memory:")

    def tearDown(self) -> None:
        self.db.close()

    def test_add_and_get_client(self) -> None:
        saved = self.db.add_client(Client("Тест Клієнт", "+380671112233", True))
        self.assertIsNotNone(saved.id)
        fetched = self.db.get_client_by_id(saved.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.full_name, "Тест Клієнт")
        self.assertTrue(fetched.is_regular)

    def test_update_and_delete_key_type(self) -> None:
        kt = self.db.add_key_type(KeyType("Домофонний", 1, 80.0, 5))
        kt.base_price = 95.0
        self.assertTrue(self.db.update_key_type(kt))
        self.assertEqual(self.db.get_key_type_by_id(kt.id).base_price, 95.0)
        self.assertTrue(self.db.delete_key_type(kt.id))
        self.assertIsNone(self.db.get_key_type_by_id(kt.id))

    def test_order_creation_creates_initial_status_log(self) -> None:
        c = self.db.add_client(Client("Анна Іванова", "+380631112233"))
        k = self.db.add_key_type(KeyType("Циліндровий", 1, 120.0, 10))
        order = self.db.add_order(Order(c.id, k.id, 2, 240.0))

        logs = self.db.get_order_logs(order.id)
        self.assertEqual(len(logs), 1)
        self.assertIsNone(logs[0].old_status)
        self.assertEqual(logs[0].new_status, Order.STATUS_NEW)

    def test_filter_and_sort_orders_sql(self) -> None:
        c1 = self.db.add_client(Client("Бойко Тарас", "+380501000001"))
        c2 = self.db.add_client(Client("Савчук Марія", "+380501000002"))
        k = self.db.add_key_type(KeyType("Сувальдний", 2, 200.0, 20))

        o1 = self.db.add_order(Order(c1.id, k.id, 1, 200.0))
        o2 = self.db.add_order(Order(c2.id, k.id, 3, 600.0))
        self.db.update_order_status_with_log(o2.id, Order.STATUS_NEW, Order.STATUS_IN_PROGRESS)

        in_progress = self.db.filter_and_sort_orders(status=Order.STATUS_IN_PROGRESS)
        self.assertEqual(len(in_progress), 1)
        self.assertEqual(in_progress[0].id, o2.id)

        sorted_desc = self.db.filter_and_sort_orders(sort_by="price_desc")
        self.assertEqual([o.id for o in sorted_desc], [o2.id, o1.id])

    def test_case_insensitive_client_search(self) -> None:
        self.db.add_client(Client("Шевченко Тарас", "+380991112233"))
        found = self.db.search_clients("шевченко")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].full_name, "Шевченко Тарас")

    def test_data_persistence_after_reopening_file(self) -> None:
        """Перевірка збереження записів у SQLite після закриття та повторного відкриття БД."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_file = Path(temp_dir) / "persistence_test.db"

            first_db = DatabaseManager(db_file)
            c = first_db.add_client(Client("Постійний Замовник", "+380509998877", True))
            k = first_db.add_key_type(KeyType("Автоключ", 3, 1000.0, 45))
            o = first_db.add_order(Order(c.id, k.id, 1, 1300.0, is_urgent=True))
            first_db.close()

            second_db = DatabaseManager(db_file)
            try:
                loaded_order = second_db.get_order_by_id(o.id)
                self.assertIsNotNone(loaded_order)
                self.assertEqual(loaded_order.total_price, 1300.0)
                self.assertTrue(loaded_order.is_urgent)
                self.assertEqual(len(second_db.get_order_logs(o.id)), 1)
            finally:
                second_db.close()


if __name__ == "__main__":
    unittest.main()