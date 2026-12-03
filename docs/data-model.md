# Модель класів та структура бази даних (Варіант № 20)

## 1. Архітектура та класи предметної області (`models.py`)

### 1.1. `Client` (Клієнт)
- **Атрибути:**
  - `id: int | None` — унікальний ідентифікатор клієнта;
  - `full_name: str` — ПІБ клієнта;
  - `phone: str` — контактний номер телефону (унікальний);
  - `is_regular: bool` — прапорець постійного клієнта;
  - `created_at: str` — дата та час реєстрації у форматі ISO (`YYYY-MM-DD HH:MM:SS`).
- **Методи:**
  - `__init__(...)` — ініціалізація атрибутів клієнта;
  - `promote_to_regular() -> None` — переведення клієнта в статус постійного;
  - `__str__() -> str` — форматоване текстове представлення.

### 1.2. `KeyType` (Тип ключа)
- **Атрибути:**
  - `id: int | None` — унікальний ідентифікатор типу ключа;
  - `name: str` — назва типу ключа (напр., *Англійський*, *Сувальдний*, *Автомобільний чип-ключ*);
  - `complexity_level: int` — складність виготовлення (`1` — простий, `2` — середній, `3` — складний);
  - `base_price: float` — базова вартість виготовлення 1 одиниці (грн);
  - `estimated_minutes: int` — орієнтовний час виготовлення (хв).
- **Методи:**
  - `__init__(...)` — ініціалізація та базова перевірка коректності значень;
  - `complexity_label() -> str` — текстовий опис складності;
  - `__str__() -> str` — форматоване відображення позиції каталогу.

### 1.3. `Order` (Замовлення)
- **Атрибути:**
  - `id: int | None` — унікальний номер замовлення;
  - `client_id: int` — зовнішній ключ на клієнта;
  - `key_type_id: int` — зовнішній ключ на тип ключа;
  - `quantity: int` — кількість дублікатів (`1..100`);
  - `is_urgent: bool` — ознака терміновості;
  - `status: str` — поточний стан (`NEW`, `IN_PROGRESS`, `READY`, `COMPLETED`, `CANCELLED`);
  - `total_price: float` — розрахована підсумкова вартість замовлення;
  - `created_at: str` — дата та час створення;
  - `notes: str` — додатковий коментар майстра.
- **Методи:**
  - `can_transition_to(new_status: str) -> bool` — перевіряє допустимість зміни статусу згідно з графом переходів;
  - `change_status(new_status: str) -> None` — змінює статус або генерує `ValueError` при порушенні життєвого циклу;
  - `__str__() -> str` — рядок із короткою інформацією про замовлення.

### 1.4. `OrderStatusLog` (Запис журналу статусів)
- **Атрибути:**
  - `id: int | None` — первинний ключ запису;
  - `order_id: int` — посилання на замовлення;
  - `old_status: str | None` — попередній статус (`None` при створенні);
  - `new_status: str` — встановлений статус;
  - `changed_at: str` — мітка часу зміни статусу;
  - `comment: str` — пояснення або причина зміни.
- **Методи:**
  - `__str__() -> str` — форматований рядок історії для виводу в консоль.

### 1.5. Патерн проєктування `Strategy` (Розрахунок вартості)
- `PricingStrategy` (ABC) — визначає контракт `calculate(base_price: float, quantity: int) -> float`.
- `StandardPricingStrategy` — стандартний тариф: `base_price * quantity`.
- `UrgentPricingStrategy` — терміновий тариф (+30%): `base_price * quantity * 1.30`.
- `LoyaltyPricingStrategy` — тариф лояльності / опту (-10%): `base_price * quantity * 0.90`.

---

## 2. Зв'язки між класами
- **Асоціація (`1` до `0..*`):** один `Client` може оформити багато замовлень `Order`.
- **Асоціація (`1` до `0..*`):** один `KeyType` може використовуватися у багатьох замовленнях `Order`.
- **Композиція (`1` до `1..*`):** кожне замовлення `Order` володіє власною історією переходів `OrderStatusLog`; при видаленні замовлення його логи втрачають сенс і видаляються каскадно.
- **Залежність / Агрегація:** `OrderService` використовує `DatabaseManager` для персистентності та обирає конкретну реалізацію `PricingStrategy` під час розрахунку вартості.

---

## 3. Проєктування бази даних SQLite (`workshop.db`)

Для збереження даних обрано вбудовану реляційну СУБД **SQLite 3** (стандартний модуль `sqlite3` у Python), оскільки вона не потребує окремого сервера, підтримує транзакції та зовнішні ключі (`PRAGMA foreign_keys = ON`).

### Таблиця `clients`
| Поле | Тип SQLite | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Унікальний ID клієнта |
| `full_name` | `TEXT` | `NOT NULL` | ПІБ клієнта |
| `phone` | `TEXT` | `NOT NULL UNIQUE` | Номер телефону |
| `is_regular` | `INTEGER` | `NOT NULL DEFAULT 0` | `1` — постійний клієнт, `0` — звичайний |
| `created_at` | `TEXT` | `NOT NULL` | Час реєстрації |

### Таблиця `key_types`
| Поле | Тип SQLite | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Унікальний ID типу ключа |
| `name` | `TEXT` | `NOT NULL UNIQUE` | Назва типу ключа |
| `complexity_level` | `INTEGER` | `NOT NULL CHECK(complexity_level BETWEEN 1 AND 3)` | Рівень складності (1–3) |
| `base_price` | `REAL` | `NOT NULL CHECK(base_price > 0)` | Базова ціна за 1 ключ |
| `estimated_minutes` | `INTEGER` | `NOT NULL CHECK(estimated_minutes > 0)` | Час виготовлення (хв) |

### Таблиця `orders`
| Поле | Тип SQLite | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Номер замовлення |
| `client_id` | `INTEGER` | `NOT NULL`, `FOREIGN KEY (client_id) REFERENCES clients(id)` | ID клієнта |
| `key_type_id` | `INTEGER` | `NOT NULL`, `FOREIGN KEY (key_type_id) REFERENCES key_types(id)` | ID типу ключа |
| `quantity` | `INTEGER` | `NOT NULL CHECK(quantity BETWEEN 1 AND 100)` | Кількість ключів |
| `is_urgent` | `INTEGER` | `NOT NULL DEFAULT 0` | `1` — термінове, `0` — звичайне |
| `status` | `TEXT` | `NOT NULL` | Поточний статус замовлення |
| `total_price` | `REAL` | `NOT NULL CHECK(total_price >= 0)` | Підсумкова сума (грн) |
| `created_at` | `TEXT` | `NOT NULL` | Дата та час оформлення |
| `notes` | `TEXT` | `DEFAULT ''` | Коментар до замовлення |

### Таблиця `order_status_logs`
| Поле | Тип SQLite | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | ID запису журналу |
| `order_id` | `INTEGER` | `NOT NULL`, `FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE` | ID замовлення |
| `old_status` | `TEXT` | `NULL` | Попередній статус |
| `new_status` | `TEXT` | `NOT NULL` | Новий статус |
| `changed_at` | `TEXT` | `NOT NULL` | Дата та час переходу |
| `comment` | `TEXT` | `DEFAULT ''` | Примітка до зміни |