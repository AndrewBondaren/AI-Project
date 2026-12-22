# Engine / DAG — технический долг по дублированию механизмов

Срез от 2026-12-22 по рабочему дереву на базе `3982274f`, включая локальные изменения и новые файлы. В текущей разработке выявлены три проблемы, в legacy — три. Приоритеты отражают последствия. Порядок миграции остаётся в [DAG-TYPING-1](../.cursor/plans/dag-typing-1.md#L227).

| Контур | ID | Приоритет | Механизм | Подтверждённое последствие |
|---|---|---|---|---|
| Текущий runtime | [RT-01](#rt-01) | P1 | Решение об актуальности результата | В зависимости от стадии восстановления устаревшее значение попадает в эффекты и ответ либо возникает `RestoreFailure` |
| Текущий runtime | [RT-02](#rt-02) | P2 | Периодическое продление lease | Два вызова `renew` для одного claim за один интервал |
| Текущий runtime | [RT-03](#rt-03) | P1 | Удержание lease при отмене | Второй исполнитель входит в ту же ноду до завершения очистки первого |
| Legacy | [LEG-01](#leg-01) | P1 | Определение исхода Python-ноды | Ложный `done`, продолжение исполнения после отмены |
| Legacy | [LEG-02](#leg-02) | P2 | Публикация результата LLM | Повторная запись результата и статуса |
| Legacy | [LEG-03](#leg-03) | P2 | Реализация и регистрация `SceneInitNode` | Конфликт при импорте обеих копий |

## Текущая разработка — `engine/runtime`

Все три проблемы воспроизводятся внутри нового движка без участия legacy. Удаление старых модулей их не устранит.

### RT-01

**OPEN · P1 · Восстановление результата при смене доменной ревизии**

По [ТЗ об актуальности результатов](tz_engine_node_context.md#L209) неподтверждённое чтение лишает актуальности результат и его фактических потребителей. Это дополнительный сценарий для [DAG-TX-VALUES-30](tz_dag_contract_technical_debt.md#dag-tx-values-30). При закрытии этой записи нужно учитывать полный маршрут восстановления.

1. [PassExecution._prepare_reuse](../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py#L162) проверяет опубликованные результаты в каталоге. На момент прерывания успешная запись может быть сохранена только в графе вызовов.
2. [PassExecution.run](../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py#L74) передаёт `invalidate_reuse=False`. [DAGExecutor.run_python_phase](../backend/app/application/engine/runtime/dag/dagExecutor.py#L148) в этом случае подставляет `None` вместо переданных подтверждений.
3. [Проверка графа workflow](../backend/app/application/engine/runtime/dag/workflow/scheduling/reuse.py#L13) пропускает сверку доменных чтений. [Публикация](../backend/app/application/engine/runtime/dag/workflow/publication.py#L51) переносит сохранённый результат в каталог.

**Воспроизведение.** На [Pipeline](../backend/tests/dag_typing/invocations/test_world_calls.py) в `prepare_input` записать чтение `probe=v1`, в `start` вернуть текст версии. В `MemoryExecutionStore` прервать `DAGEngine.run` после сохранения checkpoint с корнем `SUCCEEDED` и выбранной стадией `SessionFrame.cursor`. Для каждой стадии создать отдельное исполнение. Сменить версию на `v2` и вызвать `DAGEngine.resume` на новом экземпляре с подтверждением `probe=v2`.

| Стадия прерывания | Что сохранено | Результат восстановления |
|---|---|---|
| `PRE_LLM` | Результат есть в графе, каталог пуст | Повторного `prepare_input` нет. В `apply_effects` и ответ попадает `v1`. То же при отсутствии подтверждения или чтении без ревизии. |
| `LLM`, `POST_LLM` | Результат есть в графе и каталоге | Каталог снимает результат, граф сохраняет успешную попытку 1. При повторной публикации [проверка номера попытки](../backend/app/application/engine/runtime/dag/workflow/publication.py#L25) выдаёт `RestoreFailure: root catalog attempt differs from durable graph` до эффектов. |
| `TRANSITION`, `EFFECTS`, `RESPONSE` | Вычисление закончено | Сохранена `v1`, на `RESPONSE` уже выполненный эффект не повторился. Это штатная граница [ТЗ](tz_engine_node_context.md#L337). |

**Контроль.** При подтверждённой `v1` на всех шести стадиях за весь запуск получены одно вычисление, один эффект и ответ `v1`. [Тест отдельных фаз](../backend/tests/dag_typing/invocations/calls/test_workflow_barrier.py#L179) проходит с включённой проверкой. По ТЗ внутри одного прохода фазы получают `invalidate_reuse=False`, чтобы сохранить свежие результаты. Расхождение возникает на входе в проход, где проверяется только каталог.

**Критерий закрытия.** Через `run → прерывание → resume` проверить совпадение, несовпадение, отсутствие подтверждения и чтение без ревизии. На входе в исполняемые стадии и при смене прохода согласовать каталог и граф до первого сохранения и выдачи данных потребителям. Пересчитать устаревший результат и его фактических потребителей с возвратом к `PRE_LLM`, сохранить независимые результаты и счётчики попыток. Для смены версии в опыте выше получить один эффект и ответ с `v2`. Сохранить поведение последних трёх стадий.

**OPEN для проверки вложенных вызовов.** Проследить доменное чтение дочерней ноды через [RETURN](../backend/app/application/engine/runtime/invocations/calls/returns.py#L99) до потребителя. Проверить, что [сброс попытки](../backend/app/application/engine/runtime/invocations/transition.py#L44) не теряет принятый ввод и продолжение и не повторяет завершённый CALL без оснований. Опыт с одним корнем этих последствий не доказывает.

### RT-02

**OPEN · P2 · Два таймера продления одного lease**

Пока выполняется долгая нода, [планировщик](../backend/app/application/engine/runtime/dag/workflow/scheduler.py#L82) продлевает lease одновременно с внешним владельцем исполнения. Внешний цикл находится в [ExecutionAdmission](../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py#L124) для нового запуска с сохранением идентичности объектов или в [ExecutionRecovery](../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py#L69) для обычного восстановления.

**Воспроизведение.** Запустить через `DAGEngine.run` одну ноду длительностью 0,51 с с `lease_seconds=1`. В `MemoryExecutionStore` записать место вызова и время каждого периодического `renew`. При `identity_required=False` планировщик и Recovery вызвали его на 354-й мс, при `True` планировщик и Admission — на 341-й мс. В каждой паре совпал claim. Оба запуска завершились успешно.

Каждый [SQLite.renew](../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L189) выполняет транзакцию с `UPDATE`. В этом опыте без отмены измерены повторные вызовы в памяти. Потеря владения при отмене разобрана в [RT-03](#rt-03).

**Критерий закрытия.** Для одного claim работает один периодический цикл. Проверить оба режима, прямой `run_invocation` без внешнего цикла, долгую ноду, [передачу claim до публикации](../backend/app/application/engine/runtime/dag/workflow/phase.py#L39), медленное завершение и отмену с ожиданием очистки. Считать отдельно [продление перед записью checkpoint](../backend/app/application/engine/runtime/invocations/ownedExecution.py#L51). Удаление таймера планировщика без замены оставит прямой вызов без периодического продления.

### RT-03

**OPEN · P1 · При отмене lease истекает во время очистки ноды**

В [прямом вызове](../backend/app/application/engine/runtime/dag/dagExecutor.py#L76) при отмене [планировщик](../backend/app/application/engine/runtime/dag/workflow/scheduler.py#L82) выходит из цикла продления и ждёт `_drain` в `finally`. Внешнего цикла нет. [Освобождение claim](../backend/app/application/engine/runtime/dag/workflow/admission.py#L105) отложено до конца очистки, но срок владения может истечь раньше.

**Воспроизведение.** Проверено в `MemoryExecutionStore` и на двух соединениях с общей базой SQLite в памяти.

1. Вызвать `DAGExecutor.run_invocation` для `Pipeline` с одним worker, `lease_seconds=1`, `identity_required=False`. После сохранения `RUNNING` и входа в `start` отменить задачу. В `finally` ноды ждать 1,23 с.
2. Через 1,07 с после отмены вызвать `run_invocation` с теми же execution ID, корнем и ревизией от другого владельца.
3. Второй владелец вошёл в `start` до завершения первой очистки и закончил с `SUCCEEDED`, fence 2. Первый получил `OwnershipConflict` вместо `CancelledError`. Итоговая запись второго сохранена. Подтверждён повторный вход в ноду. Двойная внешняя запись в опыте не проверялась.

**Границы.** В [ExecutionAdmission](../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py#L124) при `identity_required=True` продление также прекращается во время ожидания отмены. В памяти второй прямой claim прошёл, но `DAGEngine.resume` отказал с `RestoreFailure` по ограничению идентичности. Второй запуск ноды здесь не подтверждён. В контрольном [ExecutionRecovery](../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py#L73) продление продолжалось до конца очистки, конкурент получил `OwnershipConflict`, первая задача — `CancelledError`.

**Критерий закрытия.** На обоих хранилищах проверить прямой вызов, новый запуск и восстановление при однократной и повторной отмене. Удерживать доступный для продления claim до конца очистки дольше срока lease. До её окончания исключить второй вход, затем освободить только свой claim и передать отмену вызывающему. При реальной утрате владения запретить дальнейшие эффекты и перезапись результата победителя. Сохранить восстановление после падения владельца и [доменную защиту от повторных эффектов](tz_engine_node_context.md#L107). Проверять вместе с RT-02.

### Разные обязанности в текущем runtime

| Пара механизмов | Граница ответственности |
|---|---|
| [Публикация уровня](../backend/app/application/engine/runtime/dag/levelPublication.py) и [публикация workflow](../backend/app/application/engine/runtime/dag/workflow/publication.py) | Первая принимает исходы задач. Вторая дополнительно сверяет сохранённые попытки и повторное воспроизведение. |
| [ExecutionLevelSnapshot](../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py) и [ExecutionSnapshotService](../backend/app/application/engine/runtime/dag/lifecycle/executionSnapshotService.py) | Метаданные одного уровня и сохранение состояния для возобновления исполнения. |
| [DAGContext](../backend/app/application/engine/runtime/dag/context/dagContext.py) и [InvocationGraph](../backend/app/dataModel/engine/dag/invocations/record.py) | Каталог актуальных результатов и состояние вызовов. RT-01 касается согласованности решения о повторном использовании. |
| [Барьер планировщика](../backend/app/application/engine/runtime/dag/workflow/scheduling/barrier.py) и [решение уровня](../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py#L22) | Допуск задач и итог уровня уже используют общее правило `decide_python_level`. |

## Legacy — подключённый маршрут чата

[Контейнер приложения](../backend/app/core/container/engine.py#L180) собирает старый `DAGExecutor` и `LLMExecutionEngine` для [ChatService](../backend/app/application/chat/chatService.py#L28). Сценарии ниже относятся к этому маршруту и его реестру нод. [Описание legacy flow](tz_engine_flow.md#L10) фиксирует историческое поведение.

### LEG-01

**OPEN · P1 · Статус ноды и событие SSE расходятся**

[NodeRunner.run](../backend/app/application/engine/execution/nodeRunner.py#L153) записывает `failed` и возвращает `None` при обработанной ошибке. [DAGExecutor._run_level](../backend/app/application/engine/dag/dagExecutor.py#L106) считает признаком ошибки только `isinstance(result, Exception)` после `gather(return_exceptions=True)`. И `None`, и `asyncio.CancelledError` попадают в ветвь `done`.

**Воспроизведение.** Вызвать старый исполнитель с реальным `NodeRunner`, очередью событий и подставным Python-исполнителем для `check_scene`. Успех дал `success / done`, исключение `RuntimeError` — `failed / done`. При отмене дочерней задачи получено `running / done`, затем запустилась нода следующего уровня.

**Критерий закрытия.** Статус, событие и решение о продолжении согласованы. Ошибка не выдаётся за успех. Отмена доходит до владельца исполнения и исключает запуск следующего уровня.

### LEG-02

**OPEN · P2 · Двойная запись результата LLM**

[LLMAggregateExecutor](../backend/app/application/engine/execution/llmAggregateExecutor.py#L146) обновляет `node_results` и `node_status`, затем тот же результат остаётся в `pending_patches`. [После проходов](../backend/app/application/engine/llmExecutionEngine.py#L56) [RepairPatchApplier](../backend/app/application/engine/repair/repairPatchApplier.py#L35) повторяет обе записи, очищает ошибки и дополняет порядок исполнения. Повтор подтверждён чтением кода. Потеря данных не установлена.

**Критерий закрытия.** Для одного успешного результата остаётся одна публикация. Проверить доступность результата следующим нодам, очистку ошибок и порядок исполнения с repair и без него.

### LEG-03

**OPEN · P2 · Две копии SceneInitNode**

[Верхняя копия](../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py) и [копия в scene](../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py) побайтово совпадают. Обе регистрируют `scene_init`. [Штатный импорт](../backend/app/application/engine/nodes/__init__.py#L9) выбирает вторую. Дополнительный импорт первой воспроизводит отказ [NodeRegistry](../backend/app/application/engine/nodes/nodeRegistry.py#L80) с сообщением `Node 'scene_init' is already registered`.

**Критерий закрытия.** Проверены прямые и строковые ссылки на оба пути. Пока legacy используется, остаётся одна реализация и одна регистрация `scene_init`.

### Параллельные модули на время миграции

В `engine/dag` и `engine/runtime/dag` существуют одноимённые `executionPlan.py`, `dagExecutor.py`, `executionState.py`, `executionTrace.py` и `executionLevelSnapshot.py`. Их замены перечислены в [B2-L10…B2-L14](../.cursor/plans/dag-typing-1.md#L242). Остальные пары, включая компилятор, реестры и исполнители, учитываются в том же реестре B2. Вывод старой ветки зависит от переключения потребителей и проверки оставшихся обращений. Эти пары не входят в число пяти проблем выше.
