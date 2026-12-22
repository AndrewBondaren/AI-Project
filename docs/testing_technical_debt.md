# Техдолг тестов

## TEST-DB-1 — ручные копии SQL-схемы в тестах persist

**Статус:** открыт, отдельная задача. Зафиксирован 2026-10-06.

Три тестовых модуля создают `map_cell_patches` собственными функциями
`_map_cell_patches_ddl()`, вместо использования основной схемы:

- [`test_bootstrap_map_cell_writer.py`](../backend/tests/mapCells/test_bootstrap_map_cell_writer.py:16)
- [`test_database_bootstrap_conn.py`](../backend/tests/mapCells/test_database_bootstrap_conn.py:23)
- [`test_map_cell_persist_perf.py`](../backend/tests/mapCells/test_map_cell_persist_perf.py:28)

В [прогоне P1](../.local/nl-payload-p1-tests.log) восемь тестов падали из-за
отсутствия `system_grade_uid` в копиях схемы. Колонку добавили во все три
копии. При повторной проверке прошли 13 тестов этих модулей. Риск повторного
расхождения с основной схемой сохраняется до удаления ручных DDL.

**Решение:** создавать временные тестовые БД из основной
`backend/app/db/migrations/0001_initial.sql` через общий test helper;
удалить три ручные копии DDL. При необходимости подготовить валидные
parent/world fixtures для ограничений основной схемы. Сохранить проверки
записи, видимости между соединениями и транзакций.

**Критерий закрытия:** восемь тестов записи проходят на основной схеме;
ручных `_map_cell_patches_ddl()` в этих модулях нет. Добавление только
недостающей колонки в копии не закрывает этот техдолг.

`test_save_pass_insert_only` проходит и проверяет ожидаемый `ValueError`
при запрещённой записи wilderness terrain. Эта проверка не входит в TEST-DB-1.
