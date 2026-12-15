# Результати автоматизованого тестування unittest (День 18)

Автоматизовані модульні та інтеграційні тести розміщені у каталозі `tests/` (`test_models.py`, `test_services.py`, `test_database.py`) і використовують ізольовану базу даних SQLite `:memory:` та тимчасові файли (`tempfile`), не змінюючи робочу БД `workshop.db`.

## Команда запуску
```bash
python -m unittest discover -s tests -v