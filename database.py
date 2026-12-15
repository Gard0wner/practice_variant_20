"""
Модуль доступу до бази даних SQLite (Варіант № 20).
Реалізує програмовану ініціалізацію 4 пов'язаних таблиць, параметризовані CRUD-запити,
транзакційне оновлення станів, пошук, фільтрацію, сортування та статистику.
"""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Dict, Iterator, List, Optional, Union

from models import Client, KeyType, Order, OrderStatusLog, current_timestamp


class DatabaseManager:
    """Клас інкапсулює роботу з базою даних SQLite."""

    def __init__(self, db_path: Union[str, Path] = "workshop.db") -> None:
        self.db_path = str(db_path)
        self._shared_memory_conn: Optional[sqlite3.Connection] = None
        if self.db_path == ":memory:":
            self._shared_memory_conn = self._create_connection()
        self.initialize_schema()

    def _create_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.create_function("PY_LOWER", 1, lambda s: s.lower() if s is not None else None)
        return conn

    @contextmanager
    def _connection_scope(self) -> Iterator[sqlite3.Connection]:
        """Контекстний менеджер для транзакцій (підтримує файл БД та :memory:)."""
        if self._shared_memory_conn is not None:
            conn = self._shared_memory_conn
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        else:
            conn = self._create_connection()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def close(self) -> None:
        """Закриває з'єднання (використовується при завершенні або в tearDown тестів)."""
        if self._shared_memory_conn is not None:
            self._shared_memory_conn.close()
            self._shared_memory_conn = None

    def initialize_schema(self) -> None:
        """Програмно створює 4 пов'язані таблиці, якщо вони ще не існують."""
        with self._connection_scope() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    phone TEXT NOT NULL UNIQUE,
                    is_regular INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS key_types (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    complexity_level INTEGER NOT NULL CHECK(complexity_level BETWEEN 1 AND 3),
                    base_price REAL NOT NULL CHECK(base_price > 0),
                    estimated_minutes INTEGER NOT NULL CHECK(estimated_minutes > 0)
                );

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id INTEGER NOT NULL,
                    key_type_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 100),
                    is_urgent INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL,
                    total_price REAL NOT NULL CHECK(total_price >= 0),
                    created_at TEXT NOT NULL,
                    notes TEXT DEFAULT '',
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE RESTRICT,
                    FOREIGN KEY (key_type_id) REFERENCES key_types(id) ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS order_status_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    old_status TEXT,
                    new_status TEXT NOT NULL,
                    changed_at TEXT NOT NULL,
                    comment TEXT DEFAULT '',
                    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
                );
                """
            )

    #  Приватні мапери рядків БД у доменні об'єкти 

    @staticmethod
    def _row_to_client(row: sqlite3.Row) -> Client:
        return Client(
            full_name=row["full_name"],
            phone=row["phone"],
            is_regular=bool(row["is_regular"]),
            client_id=row["id"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_key_type(row: sqlite3.Row) -> KeyType:
        return KeyType(
            name=row["name"],
            complexity_level=row["complexity_level"],
            base_price=row["base_price"],
            estimated_minutes=row["estimated_minutes"],
            key_type_id=row["id"],
        )

    @staticmethod
    def _row_to_order(row: sqlite3.Row) -> Order:
        return Order(
            client_id=row["client_id"],
            key_type_id=row["key_type_id"],
            quantity=row["quantity"],
            total_price=row["total_price"],
            is_urgent=bool(row["is_urgent"]),
            status=row["status"],
            notes=row["notes"],
            order_id=row["id"],
            created_at=row["created_at"],
        )

    #  CRUD та пошук для клієнтів (clients) 

    def add_client(self, client: Client) -> Client:
        sql = """
            INSERT INTO clients (full_name, phone, is_regular, created_at)
            VALUES (?, ?, ?, ?)
        """
        with self._connection_scope() as conn:
            cursor = conn.execute(
                sql,
                (client.full_name, client.phone, int(client.is_regular), client.created_at),
            )
            client.id = cursor.lastrowid
        return client

    def get_all_clients(self) -> List[Client]:
        sql = "SELECT id, full_name, phone, is_regular, created_at FROM clients ORDER BY id ASC"
        with self._connection_scope() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_client(row) for row in rows]

    def get_client_by_id(self, client_id: int) -> Optional[Client]:
        sql = "SELECT id, full_name, phone, is_regular, created_at FROM clients WHERE id = ?"
        with self._connection_scope() as conn:
            row = conn.execute(sql, (client_id,)).fetchone()
        return self._row_to_client(row) if row else None

    def update_client(self, client: Client) -> bool:
        sql = """
            UPDATE clients
            SET full_name = ?, phone = ?, is_regular = ?
            WHERE id = ?
        """
        with self._connection_scope() as conn:
            cursor = conn.execute(
                sql,
                (client.full_name, client.phone, int(client.is_regular), client.id),
            )
            return cursor.rowcount > 0

    def delete_client(self, client_id: int) -> bool:
        sql = "DELETE FROM clients WHERE id = ?"
        with self._connection_scope() as conn:
            cursor = conn.execute(sql, (client_id,))
            return cursor.rowcount > 0

    def search_clients(self, query: str) -> List[Client]:
        """Регістронезалежний SQL-пошук клієнтів за ПІБ або телефоном."""
        sql = """
            SELECT id, full_name, phone, is_regular, created_at
            FROM clients
            WHERE PY_LOWER(full_name) LIKE PY_LOWER(?) OR phone LIKE ?
            ORDER BY full_name ASC
        """
        pattern = f"%{query.strip()}%"
        with self._connection_scope() as conn:
            rows = conn.execute(sql, (pattern, pattern)).fetchall()
        return [self._row_to_client(row) for row in rows]

    def count_completed_orders_for_client(self, client_id: int) -> int:
        sql = "SELECT COUNT(*) FROM orders WHERE client_id = ? AND status = ?"
        with self._connection_scope() as conn:
            return conn.execute(sql, (client_id, Order.STATUS_COMPLETED)).fetchone()[0]

    #  CRUD для типів ключів (key_types) 

    def add_key_type(self, key_type: KeyType) -> KeyType:
        sql = """
            INSERT INTO key_types (name, complexity_level, base_price, estimated_minutes)
            VALUES (?, ?, ?, ?)
        """
        with self._connection_scope() as conn:
            cursor = conn.execute(
                sql,
                (
                    key_type.name,
                    key_type.complexity_level,
                    key_type.base_price,
                    key_type.estimated_minutes,
                ),
            )
            key_type.id = cursor.lastrowid
        return key_type

    def get_all_key_types(self) -> List[KeyType]:
        sql = """
            SELECT id, name, complexity_level, base_price, estimated_minutes
            FROM key_types ORDER BY id ASC
        """
        with self._connection_scope() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_key_type(row) for row in rows]

    def get_key_type_by_id(self, key_type_id: int) -> Optional[KeyType]:
        sql = """
            SELECT id, name, complexity_level, base_price, estimated_minutes
            FROM key_types WHERE id = ?
        """
        with self._connection_scope() as conn:
            row = conn.execute(sql, (key_type_id,)).fetchone()
        return self._row_to_key_type(row) if row else None

    def update_key_type(self, key_type: KeyType) -> bool:
        sql = """
            UPDATE key_types
            SET name = ?, complexity_level = ?, base_price = ?, estimated_minutes = ?
            WHERE id = ?
        """
        with self._connection_scope() as conn:
            cursor = conn.execute(
                sql,
                (
                    key_type.name,
                    key_type.complexity_level,
                    key_type.base_price,
                    key_type.estimated_minutes,
                    key_type.id,
                ),
            )
            return cursor.rowcount > 0

    def delete_key_type(self, key_type_id: int) -> bool:
        sql = "DELETE FROM key_types WHERE id = ?"
        with self._connection_scope() as conn:
            cursor = conn.execute(sql, (key_type_id,))
            return cursor.rowcount > 0

    #  CRUD, транзакції станів, фільтрація і статистика (orders, order_status_logs) 

    def add_order(self, order: Order, initial_comment: str = "Замовлення прийнято в роботу") -> Order:
        """Транзакційно створює замовлення та перший запис у журналі статусів."""
        insert_order_sql = """
            INSERT INTO orders (client_id, key_type_id, quantity, is_urgent, status, total_price, created_at, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        insert_log_sql = """
            INSERT INTO order_status_logs (order_id, old_status, new_status, changed_at, comment)
            VALUES (?, ?, ?, ?, ?)
        """
        with self._connection_scope() as conn:
            cursor = conn.execute(
                insert_order_sql,
                (
                    order.client_id,
                    order.key_type_id,
                    order.quantity,
                    int(order.is_urgent),
                    order.status,
                    order.total_price,
                    order.created_at,
                    order.notes,
                ),
            )
            order.id = cursor.lastrowid
            conn.execute(
                insert_log_sql,
                (order.id, None, order.status, order.created_at, initial_comment),
            )
        return order

    def get_all_orders(self) -> List[Order]:
        sql = """
            SELECT id, client_id, key_type_id, quantity, is_urgent, status, total_price, created_at, notes
            FROM orders ORDER BY id ASC
        """
        with self._connection_scope() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_order(row) for row in rows]

    def get_order_by_id(self, order_id: int) -> Optional[Order]:
        sql = """
            SELECT id, client_id, key_type_id, quantity, is_urgent, status, total_price, created_at, notes
            FROM orders WHERE id = ?
        """
        with self._connection_scope() as conn:
            row = conn.execute(sql, (order_id,)).fetchone()
        return self._row_to_order(row) if row else None

    def update_order_details(self, order: Order) -> bool:
        sql = """
            UPDATE orders
            SET quantity = ?, is_urgent = ?, total_price = ?, notes = ?
            WHERE id = ?
        """
        with self._connection_scope() as conn:
            cursor = conn.execute(
                sql,
                (order.quantity, int(order.is_urgent), order.total_price, order.notes, order.id),
            )
            return cursor.rowcount > 0

    def update_order_status_with_log(
        self,
        order_id: int,
        old_status: str,
        new_status: str,
        comment: str = "",
        promote_client_id: Optional[int] = None,
    ) -> None:
        """
        Транзакційно оновлює статус замовлення, додає запис у order_status_logs
        та за потреби оновлює ознаку постійного клієнта в таблиці clients.
        """
        update_order_sql = "UPDATE orders SET status = ? WHERE id = ?"
        insert_log_sql = """
            INSERT INTO order_status_logs (order_id, old_status, new_status, changed_at, comment)
            VALUES (?, ?, ?, ?, ?)
        """
        promote_sql = "UPDATE clients SET is_regular = 1 WHERE id = ?"

        with self._connection_scope() as conn:
            conn.execute(update_order_sql, (new_status, order_id))
            conn.execute(
                insert_log_sql,
                (order_id, old_status, new_status, current_timestamp(), comment),
            )
            if promote_client_id is not None:
                conn.execute(promote_sql, (promote_client_id,))

    def delete_order(self, order_id: int) -> bool:
        sql = "DELETE FROM orders WHERE id = ?"
        with self._connection_scope() as conn:
            cursor = conn.execute(sql, (order_id,))
            return cursor.rowcount > 0

    def filter_and_sort_orders(
        self,
        status: Optional[str] = None,
        client_query: Optional[str] = None,
        sort_by: str = "id_asc",
    ) -> List[Order]:
        """SQL-пошук, фільтрація за статусом/клієнтом та сортування замовлень."""
        order_clauses = {
            "id_asc": "o.id ASC",
            "id_desc": "o.id DESC",
            "price_asc": "o.total_price ASC",
            "price_desc": "o.total_price DESC",
            "date_desc": "o.created_at DESC",
        }
        order_by_sql = order_clauses.get(sort_by, "o.id ASC")

        conditions = []
        params: List[object] = []

        if status:
            conditions.append("o.status = ?")
            params.append(status)

        if client_query and client_query.strip():
            conditions.append("(PY_LOWER(c.full_name) LIKE PY_LOWER(?) OR PY_LOWER(o.notes) LIKE PY_LOWER(?))")
            pattern = f"%{client_query.strip()}%"
            params.extend([pattern, pattern])

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        sql = f"""
            SELECT o.id, o.client_id, o.key_type_id, o.quantity, o.is_urgent,
                   o.status, o.total_price, o.created_at, o.notes
            FROM orders o
            JOIN clients c ON o.client_id = c.id
            {where_sql}
            ORDER BY {order_by_sql}
        """
        with self._connection_scope() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [self._row_to_order(row) for row in rows]

    def get_order_logs(self, order_id: int) -> List[OrderStatusLog]:
        sql = """
            SELECT id, order_id, old_status, new_status, changed_at, comment
            FROM order_status_logs
            WHERE order_id = ?
            ORDER BY id ASC
        """
        with self._connection_scope() as conn:
            rows = conn.execute(sql, (order_id,)).fetchall()
        return [
            OrderStatusLog(
                order_id=row["order_id"],
                new_status=row["new_status"],
                old_status=row["old_status"],
                comment=row["comment"],
                log_id=row["id"],
                changed_at=row["changed_at"],
            )
            for row in rows
        ]

    def get_workshop_statistics(self) -> Dict[str, object]:
        """Повертає зведену статистику замовлень і виручки за виконаними роботами."""
        with self._connection_scope() as conn:
            total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            revenue_row = conn.execute(
                "SELECT COALESCE(SUM(total_price), 0.0) FROM orders WHERE status = ?",
                (Order.STATUS_COMPLETED,),
            ).fetchone()
            status_rows = conn.execute(
                "SELECT status, COUNT(*) as cnt FROM orders GROUP BY status"
            ).fetchall()

        by_status = {row["status"]: row["cnt"] for row in status_rows}
        return {
            "total_orders": total_orders,
            "completed_revenue": round(float(revenue_row[0]), 2),
            "by_status": by_status,
        }