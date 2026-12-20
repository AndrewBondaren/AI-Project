# Engine — инвентаризация механизмов для транзакционной композиции

**2026-12-13 · Приложение к [плану TransactionalPythonNode, G0](dag-transactional-python-node.md).** Здесь собраны проверенные свойства кода, границы повторного использования и результаты экспериментов. Решения пользователя, порядок Capture и условия приёмки ведутся в основном плане.

**Применимость подтверждена. Исполнимость G0 открыта.** Engine уже связывает типизированные вызовы, различает их экземпляры и восстанавливает граф. Publication уже умеет открыть и завершить физическую транзакцию. Для совместной работы этих механизмов ещё нужно связать исполнение нескольких CALL с одной попыткой, исключить частичный commit и безопасно восстановить исход.

## 1. Границы исследования

Инвентаризация через Python AST охватила все файлы `*.py` в трёх каталогах. Подсчитаны определения классов, включая вложенные. По коду и тестам детально прослежены пути, влияющие на G0. Предметные алгоритмы старых генераторов и LLM построчно не проверялись.

| Каталог относительно backend | Файлы | Классы | Строки |
|---|---:|---:|---:|
| `app/application/engine` | 176 | 233 | 10 808 |
| `app/dataModel/engine` | 23 | 86 | 849 |
| `app/application/cancellation` | 8 | 7 | 213 |
| **Всего** | **207** | **326** | **11 870** |

Дополнительно изучены подключение Engine, SQLite ExecutionStore, Publication, Artifacts, Snapshot, Pack, Time и Lifecycle. Эти файлы в подсчёт не входят.

| Путь | Что установлено |
|---|---|
| Текущее подключение приложения | [Контейнер](../../backend/app/core/container/engine.py#L204) создаёт LLMExecutionEngine. Его [порядок исполнения](../../docs/tz_engine_flow.md#L31) отличается от типизированного runtime. |
| Типизированный runtime | [DAGEngine](../../backend/app/application/engine/runtime/dagEngine.py#L36) связывает admission, pass, recovery и interaction. [DAGExecutor.run_python_phase](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L227) разделяет обычные уровни и маршрут с invocation_root. Предмет G0 — маршрут вызовов. |
| Принятые операции | [Time](../../backend/app/composition/snapshotTime/nodeBinding.py#L20) уже объявляет цели CALL. [WorldSnapshotService.apply](../../backend/app/application/worldSnapshot/service/worldSnapshotService.py#L60) удерживает физическую запись внутри одной операции. Эти маршруты сохраняются. |

Основания проверки — [ТЗ Engine §§6–10](../../docs/tz_engine_node_context.md#L85), [контракт invocation](dag-invocations-bake-admission.md#L24), [критерии DAG](../rules/dag-generator-interface.mdc#L10) и [единый чеклист](../rules/review-checklist.mdc).

## 2. Карта повторного использования

| Участок | Что уже есть | Что проверить или расширить для G0 |
|---|---|---|
| Объявление операции | [PythonNode](../../backend/app/application/engine/nodeTypes/pythonNode.py#L20) исполняет один метод. [ResumablePythonNode](../../backend/app/application/engine/nodeTypes/resumablePythonNode.py#L14) связывает start и resume через S | PublicNode наследует первую роль, TransactionalPythonNode — вторую. Новые типы пока не реализованы. |
| Регистрация и DI | [NodeRegistry](../../backend/app/application/engine/registration/nodeRegistry.py#L21) допускает подклассы. [NodeRegistration.validate_node](../../backend/app/application/engine/registration/nodeRegistration.py#L27) проверяет isinstance и id. [ExecutionBindings](../../backend/app/application/engine/contracts/executionBindings.py#L105) создаёт экземпляр | Сохранить роль и режим при регистрации через базовый класс. Исключить подмену экземпляра и executor. Самостоятельный режим PublicNode определяется контрактом метода. |
| Компиляция | [GraphCompiler](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L111) проверяет deps, чтения, фазы, сигнатуры CALL и циклы | Проверять состав, владельца и доступ через root, deps и динамический resume. Запретить вложение и вход в середину транзакции. |
| Вызов и возврат | [NodeContract](../../backend/app/application/engine/contracts/nodeContract.py#L61), [CallTarget](../../backend/app/application/engine/contracts/invocation/callTarget.py#L27), [Call и Complete](../../backend/app/application/engine/contracts/invocation/nodeStep.py#L12), [CallResults.get](../../backend/app/application/engine/contracts/invocation/resumeEvent.py#L46) сохраняют связь I/O/E | Использовать существующие контракты. Декларация разрешённых вызовов не удостоверяет выполнение обязательных операций конкретной ветви. |
| Координация | [InvocationCoordinator](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L177) учитывает попытки, принимает RETURN и проверяет адрес CALL. [InvocationRecord](../../backend/app/dataModel/engine/dag/invocations/record.py#L69) хранит статус, caller и результат | Изолировать внутренние шаги от общего сохраняемого графа. Не допускать самостоятельный retry участника и обход допуска при восстановлении. |
| Публикация | [DAGContext.publish_batch](../../backend/app/application/engine/runtime/dag/context/dagContext.py#L196) проверяет записи каталога перед их совместной публикацией | Атомарная видимость результатов в памяти не обеспечивает атомарность записи в БД. Публиковать внешний O только после подтверждения исхода и обязательного завершения работ. |
| Доступ к данным | [IPublicationCommitStore.transaction](../../backend/app/application/worldSnapshot/storage/commitStore.py#L9), [CommitScope и IDomainCommitBinding](../../backend/app/application/worldSnapshot/contracts/commitScope.py#L15), [SqliteScopeRegistry](../../backend/app/db/repositories/sqlite/shared/capabilities/scopeRegistry.py#L43), [ScopedSqliteAccess](../../backend/app/db/repositories/sqlite/shared/access/scopedAccess.py#L9) | Проверить подключение через инфраструктуру владельца без импортов доменов в Engine. Доказать допуск участника и разрешённого эффекта в текущей попытке. |
| Возобновление | [ExecutionRecovery](../../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py#L35) удерживает lease и возвращает подтверждённый ответ execution. [confirm_closed](../../backend/app/application/engine/runtime/invocations/recovery/closeConfirmation.py#L6) повторно читает подтверждение Pack после потери ответа | Применим принцип проверки исхода перед повтором. Подтверждение закрытия Pack относится ко всему execution. Для Capture требуется отдельное установление исхода по C. |

## 3. Применение результатов исследования к G0

Целевую границу определяет [режим B в основном плане](dag-transactional-python-node.md#режим-b-и-границы-расширения). Эксперименты с обычным Complete относятся к существующему runtime. Для композиции согласованы [Commit и Rollback](dag-transactional-python-node.md#14-команды-завершения-и-доступ-участников). Условия чтения при восстановлении определяет [Engine §4.4](dag-transactional-python-node.md#44-восстановление-без-гонки), продолжение внешнего caller — [§4.8](dag-transactional-python-node.md#48-восстановление-ожидающего-caller). [Дополнительные пробы §8](#8-влияние-режима-b-на-действующие-исполнения) уточняют пределы повторного использования.

1. **Checkpoint.** Влияние сохранения всего графа на соседние шаги разобрано в [§4](#4-пять-препятствий-для-исполнения). Для внутренних и обычных CALL см. [границы и статус согласования ТЗ](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена).
2. **Доступ.** [Проверка срока доступа после bind](#тип-шага-и-срок-доступа) выявила ограничение действующего реестра. Для [допуска участника](dag-transactional-python-node.md#одноразовый-допуск-участника) остаётся доказать связь операции C с подготовкой L и правом на writer.
3. **Подтверждение результатов.** [NodeValidationContext](../../backend/app/application/engine/runtime/validation/nodeValidationContext.py#L15) содержит выход и адрес попытки. Истории обязательных эффектов в нём нет. Удостоверение [фактов ветви для prepare_commit](publication-source-capture-transaction.md#публичные-операции-publication) остаётся OPEN.
4. **Идентичность и срок хранения.** [Проекция transaction_uid](dag-transactional-python-node.md#13-детерминированный-transaction_uid-и-повтор-операции) и [атомарный допуск](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки) сопоставлены с действующими идентификаторами ниже.
5. **Конкуренция.** [Опыты с файловой SQLite](#файловая-sqlite-и-физический-выход) показывают влияние записи на renew другого execution. Условия параллельного исполнения заданы в [границах режима B](dag-transactional-python-node.md#режим-b-и-границы-расширения).

### Идентификаторы и границы их действия

| Идентификатор | Проверенное назначение | Ограничение |
|---|---|---|
| ExecutionId, InvocationId, PlanInstanceId | [PlanInstance.bind](../../backend/app/application/engine/runtime/invocations/planInstance.py#L14) и [allocate](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L93) различают вызовы одного NodeId | Одно execution может содержать несколько транзакций. |
| caller, caller_step, CallKey | [accept](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L244) сопоставляет повтор dispatch с предыдущим вводом и целью | Адрес одного перехода не покрывает всю композицию. |
| [ExecutionIdentity.result_key](../../backend/app/dataModel/engine/dag/identity.py#L44) | Ключ результата — execution_id, invocation_id, attempt | Счётчик растёт и при resume. Кандидат для корреляции — зафиксированный адрес внешней попытки до первого внутреннего CALL. |
| [Claim](../../backend/app/application/engine/contracts/invocation/executionStore.py#L30) | owner_id и fence различают поколения владельца execution | Один claim может охватывать несколько активных вызовов. |
| transaction_uid, C, L, capture_uid | В [кандидате Capture](dag-transactional-python-node.md#31-что-именно-подтверждает-каждая-идентичность) это ключ допуска, устойчивая операция, подготовка и объект Source соответственно | [Проба с двумя соединениями](#7-проверки-после-третьего-ревью) показывает предел уникальности по одному UID. Условия смены адреса попытки определены в [§4.3](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки). |

**Проверка app.ids.** [runtime_uid](../../backend/app/ids/deterministicIds.py#L136) использует uuid4. [entity_uid](../../backend/app/ids/deterministicIds.py#L73) требует world_uid и закрытый [UidKind](../../backend/app/ids/uidKind.py#L10). У общего контракта транзакций нет обязательного мира. [Нормализация](../../backend/app/ids/deterministicIds.py#L46) допускает совпадение представлений параметра `x="a|y=b"` и пары `x="a", y="b"`. Ограничение [EntityUid](../../backend/app/dataModel/identity/uid.py#L8) разрешает такие символы.

**Выбор G0.** [§1.3](dag-transactional-python-node.md#13-детерминированный-transaction_uid-и-повтор-операции) задаёт новый общий UidKind.TRANSACTION и app.ids.transaction_uid. В памяти проверен существующий [state_fingerprint](../../backend/app/ids/deterministicIds.py#L168) на структуре из contract_id и отображения именованных параметров. Все шесть перестановок трёх ролей Capture дали одинаковый отпечаток. При смене контракта или каждого из UID по отдельности отпечаток менялся. Пример с разделителями дал разные отпечатки. Для будущей функции добавить проверки дубликатов имён до преобразования пар в отображение, некорректных типов, совместимой смены версии, операции без мира и канонического UUID. Нового тега и функции в коде пока нет.

[Таблица dag_executions](../../backend/app/db/migrations/0001_initial.sql#L2144) адресуется по execution_id и хранит текущий checkpoint. Историческая проверка всех ранее выданных UID исключена из требований. Отдельный бессрочный журнал для этой цели не нужен. ExecutionIdentity остаётся адресом вызова. Проверить одновременный допуск, поздние результаты и восстановление корреляции с операцией после потери ACK.

## 4. Пять препятствий для исполнения

Все пять имеют приоритет P1 для G0. Это ограничения при соединении существующих механизмов. Приведённые примеры не означают нарушения контракта обычных CALL.

| Граница | Наблюдение и последствие | Проверка для приёмки |
|---|---|---|
| Одна task | **ACTUAL · 15.12.2026.** При workers=1 штатный [планировщик](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L152) выполнил CountCaller.start, Transform.execute и CountCaller.resume в трёх разных task. [Ветка resume](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L203) обходит PythonExecutor. Scope привязан к task. | Проверить [владение от открытия до выхода](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена). Ограничения workers и обёртки одного execute недостаточно. |
| Гарантированный откат | [NodeRunner](../../backend/app/application/engine/runtime/execution/nodeRunner.py#L179) возвращает отказ или отмену значением. [Контекст Publication](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L51) при обычном выходе инициирует commit | Откатить запись при отказе, пропущенном шаге, отмене между CALL и ошибке до допуска commit. Следующий CALL для отката не требуется. См. опыт ниже. |
| Владение и последний CAS | [SQLiteExecutionStore](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L27) отвергает уже открытую транзакцию. Сохранение обновляет lease. Есть также [внешний heartbeat](../../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py#L68) | Предъявить условную проверку owner, fence, revision, lease и отсутствия stop в той же физической записи. При потере владения исключить commit. Независимые БД без общей границы такой гарантии не дают. |
| Потеря ACK и отмена | [Драйвер](../../backend/app/db/repositories/sqlite/shared/transactions/transactionDriver.py#L21) дожидается ответа worker. [cancel_execution](../../backend/app/application/engine/runtime/invocations/interaction/executionInteraction.py#L102) сохраняет отмену всего графа. См. [наблюдаемые исходы Publication](#отмена-и-исход-команды-publication). | Проверить [восстановление §4.4](dag-transactional-python-node.md#44-восстановление-без-гонки) по [сквозному сценарию](dag-transactional-python-node.md#сквозная-проверка), включая число вызовов чтения. |
| Изоляция checkpoint | [OwnedExecution](../../backend/app/application/engine/runtime/invocations/ownedExecution.py#L42) сохраняет [весь граф](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L19). Промежуточные записи A могут попасть в save соседней B или в [сохранение при отмене](../../backend/app/application/engine/runtime/dag/lifecycle/sessionRecovery.py#L55) | При прерванной A сохранить B и восстановить граф. Сохранить результат B, исключить возобновление A с середины и публикацию предварительного O. |

### Пределы повторного использования

**Исполнение.** [Проба с командой выхода](#8-влияние-режима-b-на-действующие-исполнения) выявила потерю типа команды в run_resumable. Применимость begin, finish, event и PythonNodeExecutor к [переходам композиции](dag-transactional-python-node.md#41-граница-типа-и-допуска) требует проверки.

**Подключение владельца.** Существующий [порт транзакции](../../backend/app/application/worldSnapshot/storage/commitStore.py#L9) расположен в WorldSnapshot. Проверить подключение [адаптера Publication](dag-transactional-python-node.md#14-команды-завершения-и-доступ-участников) без зависимости общего Engine от WorldSnapshot.

**Граница доказательства.** Пробы в одном execution не подтверждают межпроцессную исключительность по UID. См. [сценарии приёмки](dag-transactional-python-node.md#доказательства-и-недостающие-проверки).

## 5. Проверенные примеры

Диагностические опыты выполнены в памяти на основе [тестового Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138) и [сборки runtime](../../backend/tests/dag_typing/invocations/test_world_calls.py#L198). Они не входят в число штатных тестов. Процесс не завершался аварийно, прерывание имитировалось после записи checkpoint.

| Опыт | Наблюдение |
|---|---|
| Обычный Pipeline | Возвращён count=5. Для одного parent зарегистрированы три попытки, включая resume. |
| Неверный тип в Complete или незаявленная цель | Получены FAILED и TypeError соответственно. |
| Ранний Complete корректного типа | SUCCEEDED без единого дочернего вызова. |
| Сразу format с проверяемым входом 77 | SUCCEEDED с count=77 при пропущенном count. |
| Ошибка или отмена в дочернем вызове, обработанная вызывающей нодой | Внешняя нода смогла вернуть успешный Complete. Обработанная ошибка сама по себе не запрещает завершение обычного графа. |
| Три одновременных вызова Transform через CallGroup | Три разные task и три адреса call-1/transform, call-2/transform, call-3/transform. Родитель завершился успешно при статусах детей FAILED, CANCELLED и SUCCEEDED. |

### Точка восстановления после отката SQLite

**ACTUAL · повторная проверка 15.12.2026.** В тестовом [Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138) Transform при count вставлял одну строку в SQLite в памяти. Через [CheckpointCodec.encode](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L19) сохранили две версии графа — начальную и после четырёх шагов с результатом count. Затем откатили вставку. Для каждого варианта загрузили выбранную точку через MemoryExecutionStore и повторно вызвали [run_invocation](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L80).

| Точка восстановления | identity_required | Повторно выполненные операции Transform | Результат | Строк в БД |
|---|---|---|---|---|
| После count | False | format | `count=5` | 0 |
| До начала | False | count и format | `count=5` | 1 |
| После count | True | Нет | `RestoreFailure` до вызова | 0 |

Третий вариант проверяет [запрет восстановления незавершённого вызова](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L111) при требовании [идентичности живых объектов](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L58). Проба моделирует откат без падения процесса и без реализации Capture. Вывод для режима B приведён в [основном плане](dag-transactional-python-node.md#наблюдения-на-существующем-engine).

### Опыт с физическим откатом

Тестовая leaf вставляла одну строку в SQLite в памяти перед возвратом либо исключением. Вызов [DAGExecutor._invocation_step](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L187) выполнялся в SqlitePublicationCommitStore.transaction. В первом проходе контекст завершался обычным выходом после получения StepEffect. Во втором проходе при отмене, ошибке или отсутствии Complete проба принудительно выходила из контекста исключением. После выхода проверялось число строк конкретной попытки.

| Исход leaf | Обычный выход | Явный откат при неуспехе |
|---|---:|---:|
| Успех | 1 | 1 |
| Объявленная ошибка | 1 | 0 |
| CancelledError из leaf | 1 | 0 |
| RuntimeError из leaf | 1 | 0 |

Условие опыта применялось к одной leaf. Для композиции промежуточный CALL допустим, обычный Complete в качестве команды завершения запрещён. Перед физическим commit по команде Commit требуются подтверждение владельца и последний CAS. Опыт не проверял новые команды, повторную внешнюю отмену или потерю ACK.

### Штатные проверки и граница вывода

Прогон 2026-12-13 из `backend` через `.venv/Scripts/python.exe -B -m unittest`. Сервер не запускался.

| Набор | Прошло |
|---|---:|
| Все модули `test_*.py` в [dag_typing](../../backend/tests/dag_typing/), включая [точные диагностики Pyright](../../backend/tests/dag_typing/integration/test_types.py#L59) | 432 |
| [Права доступа](../../backend/tests/snapshotCore/lifecycle/test_capabilities.py), [контекст попытки](../../backend/tests/snapshotCore/contracts/test_attempt_context.py), [транзакция Publication](../../backend/tests/snapshotCore/storage/publication/test_attempt_transaction.py), [Time](../../backend/tests/time/test_write_chain_sqlite.py), [Lifecycle](../../backend/tests/lifecycle/test_time_lifecycle_write_chain.py) | 29 |
| Примеры A–D из [чеклиста](../rules/review-checklist.mdc#L23) — инварианты PatchSet, ошибки Artifacts, типизация и агрегация ошибок, проверка вариантов контрактов | 66 |
| **Итого отдельных тестов** | **527** |

В первом прогоне dag_typing прошли 429 из 430 тестов. Создание временной SQLite было запрещено правами каталога. Повторный запуск этого теста и двух оставшихся тестов Pyright с доступом к временным файлам прошёл. Повтор учтён один раз.

Существующие тесты подтверждают поведение проверенных маршрутов, типизацию и перенос ошибок в этих сценариях. Для приёмки G0 остаются открытыми сквозные I/O/E Capture, доступ к общей записи, удостоверение обязательных эффектов, защита от потери владельца, восстановление и вторая независимая композиция. В [правиле DAG](../rules/dag-generator-interface.mdc#L59) ещё указана прежняя базовая нода. Согласование источников и критерии дальнейшей проверки собраны в [§5 основного плана](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации).

## 6. Проверка предложений второго раунда

Пробы 2026-12-13 в памяти относятся к [кандидату §4.3–4.6](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки). Использованы Python с `-B`, SQLite в памяти и текущие классы приложения. Новых производственных методов, миграции и тестовых файлов нет.

| Проба | Результат и ограничение |
|---|---|
| Два соединения к общей SQLite, действующая [таблица execution](../../backend/app/db/migrations/0001_initial.sql#L2144) и [SQLiteExecutionStore.claim](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L76) | Второй владелец одного execution отклонён. Два разных execution с одинаковым содержимым blob оба получили claim. Просроченный по fence release отвергнут. Renew внутри открытой записи на том же соединении отклонён. Это проверка текущего кода, не нового UID |
| Модель резерва, два соединения и упрощённые таблицы активных попыток и эффектов | Исключения после вставки и после обновления checkpoint откатили обе записи. Устаревшая revision также не оставила резерва. Активный дубликат заблокирован, другой UID допущен. Старое освобождение не затронуло новую A. Модель проверяла атомарность изменения двух строк, без полноценного blob, checksum и планировщика |
| Гонка при восстановлении | При двух раздельных чтениях «C нет» и «A завершена» оба ответа оказались истинными, хотя между чтениями появился C. При проверке отсутствия C после завершения ответ уже отрицательный. При занятом writer барьер не прошёл. После закрытия A поздний условный commit с нулём обновлённых строк откатил пробный эффект |
| Отдельная модель последнего CAS и повторное открытие сериализованного образа SQLite в памяти | По отдельности изменены revision, fence, owner, срок lease и статус остановки. Во всех пяти случаях ноль изменённых строк и отсутствие эффекта после отката. После commit видны маркер и эффект, после rollback и повторного барьера — закрытая A без нового эффекта. Повтор барьера не меняет исход. При наличии прежнего C и откате новой A различимы обе записи |
| Текущие [ContractValidator](../../backend/app/application/engine/runtime/validation/contractValidator.py#L66) и [InvocationCoordinator.encode](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L85) | В пробной frozen-модели сериализатор преобразовал C в c. Подкласс ошибки восстановился базовым типом. Обе повторные сериализации дали тот же JSON, сравнение конкретных классов и полей выявило обе потери. Контрольный SourceCapture с пустыми mappings сохранился. Два упрощённых входа с разным числом refs прошли отдельно, сравнение с производителем выявило сокращение набора |

**Не доказано пробами.** Реальное падение процесса и файловая SQLite, взаимное исключение разных процессов, отмена при ожидании worker, подтверждение очистки, доступ через заимствованную GuardedConnection, полный SourceCapturePreparation и сквозной wire всех вариантов. Для проверки нужны точки отказа перед каждым переходом и после физического завершения до ACK, включая сам барьер и снятие резерва. Проверить также подмену родителя, потерю Rb при тех же UID, старый RETURN с CaptureRetryAllowed и попытку закончить stop до разрешения A.

## 7. Проверки после третьего ревью

Пробы 2026-12-13 относятся к [§4.7–4.9](dag-transactional-python-node.md#47-защита-исходной-операции). Использованы Python с `-B`, текущие классы приложения и изолированные модели SQLite в памяти. Схема репозитория не менялась.

| Граница | Воспроизведено | Проверенный предел предложения |
|---|---|---|
| Операция C | Два соединения. После rollback строки результата C остался резерв u1/A. При уникальности только UID и A запрос с u2/B и прежним C записал другой результат | Дополнительный UNIQUE по области и C отклонил B вместе с его checkpoint, пропустил другой C, сохранил защиту до и после замены A → A2. Позднее освобождение A изменило ноль строк |
| Остальные писатели | В упрощённых таблицах использована проверка перед INSERT. В состоянии PENDING обычная запись с тем же C и попытка Capture без WRITING отклонены. Другая операция прошла | После rollback перехода в WRITING вновь виден PENDING. При успешном переходе видны результат и COMMITTED. Не проверялись реальные таблицы, триггеры проекта, старые клиенты и перенос диагностик |
| Родитель | На [Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138) ожидающий родитель не готов. Замена CALL на том же шаге отвергнута. После обычного восстановления незаконченный ребёнок снова стал READY | В пробе с принудительным шагом k+1 штатный кодек сохранил два разных адреса. Результат второго CALL доступен на k+2, но первый ребёнок остался RUNNING. Это подтверждает необходимость отдельного завершения исходного ожидания. Событие и атомарное разрешение не реализованы |
| Значение на restore | Тестовая frozen strict модель с зависящим от режима JSON-валидатором восстановила C как c. Контрактная проверка пропустила оба значения | Отпечаток от типизированной проекции исходного объекта совпал в исходном режиме и разошёлся в изменённом. Проверены различия слота, шага, класса и bool против int. Полная проекция всех типов и интеграция с checkpoint не проверялись |

Обычный [state_fingerprint](../../backend/app/ids/deterministicIds.py#L168) на сырых данных теряет различия tuple и списка, целочисленного и строкового ключа JSON. Свидетельство §4.9 использует предварительно размеченную структуру. Проверка wire не заменяет сверку происхождения и исхода операции.

### Общий журнал и ключ K

**17.12.2026 · границы доказательства для [решения №8](publication-operation-exclusivity.md).** Проверены действующие классы и экспериментальные ограничения на изолированных БД. В рабочую схему изменения не вносились. [Карта влияния](publication-operation-exclusivity.md#5-карта-влияния-по-владельцам) задаёт проверки на будущей реализации.

**Первая модель.** На копии 0001_initial.sql в памяти расширен CHECK вида операции, добавлены таблица резервов и проверка перед INSERT. При PENDING отклонены 12 сочетаний четырёх видов с INSERT, INSERT OR REPLACE и INSERT OR IGNORE. Три независимые обычные операции прошли. После отката снова виден PENDING, после успешного повтора — COMMITTED и строка Capture. Проверены только ограничения БД.

| Дополнительная проба | Наблюдение и предел вывода |
|---|---|
| Действующие адаптеры и модель K в памяти | В PENDING и CLOSED_NO_COMMIT проверены Snapshot admission и по три вида операций через OperationLedger и SqliteArtifactLeases. Все 14 вызовов дали `IntegrityError` с кодом 1811. После каждого набора новые строки операции, запроса, событий, lease, holds и writers отсутствовали. Транзакция закрылась. Отдельный вызов ArtifactStagingService дал тот же отказ. Независимый claim и открытие L прошли. |
| Преобразование ошибки в памяти | Для Snapshot, Ledger и Staging сверка класса строки, расширенного кода и точного маркера триггера позволила передать подкласс OperationBusyError с исходной причиной. Другой триггер неизменяемости с кодом 1811 и нарушение FK с кодом 787 сохранили свои ошибки. Обычный Busy остался прежним. Это проба преобразования, не утверждённый API. |
| Два процесса, временная файловая SQLite с WAL, модель резерва и реальная таблица операций | Уникальность области и C отклонила другой UID. Во время записи конкурент видел PENDING и при истечении времени ожидания получил SQLITE_BUSY. До записи, после rollback и после барьера тот же C защищал триггер. При передаче A → A2 резерв не освобождался, позднее снятие A изменило ноль строк. После commit модельной строки C и после снятия K повторную вставку отвергла неизменяемость. Независимый идентификатор прошёл. `foreign_key_check` пуст. Полный checkpoint, terminal и смена Claim в этой пробе не моделировались. |
| Прежние клиенты с диагностической строкой нового вида | На расширенной копии схемы read, Snapshot claim, open_operation, recover и cancel дошли до `PublicationInfrastructureError: unknown terminal storage discriminator`. Проверялось распознавание тега до разбора тела. Достоверность результата Capture не проверялась. |
| Закрытый тип журнала, строгий Pydantic | Три значения OperationKind и литерал Capture прошли JSON round-trip. Иной вид отклонён. OperationLeaseRef отверг Capture в Python и JSON. Действующий OperationBindingMismatch отверг Capture в stored_kind. Сквозная статическая типизация остаётся OPEN. |
| Совместимость вида и результата на копии DDL | После расширения только списков видов SQLite допустила Capture с cancelled и с двумя отказами snapshot_apply (rejected, conflict), а также каждый из трёх обычных видов с результатом Capture. Модель двусторонней проверки отклонила все шесть пар. Ограничение фаз отклонило PREPARING для C. Прошли Capture со своим результатом, Snapshot rejected, Pack с rejected и с pack_activation, Gameplay с cancelled. Проверена форма SQL-строк без проверки тела кодеком. |
| Модель отложенного FK на той же таблице попыток | Без ограничения преждевременный commit сохранил WRITING. В пробе вычисляемое поле для WRITING требовало COMMITTED по тому же адресу попытки через составную отложенную ссылку. Commit был отклонён, после явного rollback сохранился PENDING. Передача A → A2 и штатная фиксация COMMITTED прошли. Добавился один индекс. Проверка не удостоверяет право перехода, terminal или ACK. |
| Модель технического E на действующем Engine | После `CheckpointCodec.restore` ожидаемый CALL сохранил `CallFailure` с экспериментальным подклассом `NodeError` и исходным operation_id. Отдельные пробы вернули `CallCancelled` и `CallRuntimeFailure` с ExecutionIdentity. Проверен транспорт, фактический [допуск K](dag-transactional-python-node.md#47-защита-исходной-операции) в пробе не участвовал. |

**Исходная регрессия · 54 теста PASS.** Из `backend` через `.venv/Scripts/python.exe -B -m unittest -q` запущены шесть модулей из `tests.snapshotCore.storage` — [publication.test_claim_mapping](../../backend/tests/snapshotCore/storage/publication/test_claim_mapping.py), [publication.test_snapshot_logging](../../backend/tests/snapshotCore/storage/publication/test_snapshot_logging.py), [publication.test_atomicity](../../backend/tests/snapshotCore/storage/publication/test_atomicity.py), [artifacts.test_leases](../../backend/tests/snapshotCore/storage/artifacts/test_leases.py), [artifacts.test_publication_protection](../../backend/tests/snapshotCore/storage/artifacts/test_publication_protection.py) и [publication.test_transition_drain](../../backend/tests/snapshotCore/storage/publication/test_transition_drain.py). Прогон относится к исходной реализации до подключения K.

## 8. Влияние режима B на действующие исполнения

Наблюдения независимого ревью и адресных проб 2026-12-13. Использованы действующий код, тестовые модели и SQLite в памяти. Эти результаты обосновывают [проверки совместимости](dag-transactional-python-node.md#проверки-совместимости-режима-b). Реализация режима B отсутствует.

| Участок | Что воспроизведено | Вывод для проверки |
|---|---|---|
| [Реестр](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L85) и [checkpoint](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L38) | В тестовой Pipeline добавление неиспользуемой регистрации изменило реестр, восстановление отклонено. Строгая модель отвергла дополнительное поле даже со значением null | Проверить изоляцию регистраций и формата по режиму и версии, сохранить проверку равенства прежних реестров |
| [Команда выхода](#тип-шага-и-срок-доступа) | Проверены обе ветви runner и повторный RETURN с одинаковым выходом | Вид команды теряется до физического выхода |
| [Лимит](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L93) | При трёх занятых адресах из четырёх снижение лимита до трёх блокировало соседний CALL. После восстановления с лимитом четыре сосед занял последнее место. При отказе accept успел изменить continuation | Локального уменьшения лимита в памяти недостаточно. Проверить восстановление остатка и публикацию шага целиком |
| [Ответ](../../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py#L139) и [ввод](../../backend/app/application/engine/runtime/invocations/inputWaitCoordinator.py#L57) | В тесте с преобразованием регистра резолвер вернул C. Без stop intent повтор дал c, с intent уже первый ответ дал c. В отдельной пробе сериализатор с делением на десять привёл 71 и 72 к одной квитанции при одном request_id, потребитель получил 7 | Сравнивать с исходным экземпляром. Примеры не доказывают потерю данных у конкретной рабочей модели |
| [Продление lease](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L160) | На двух соединениях общей SQLite в памяти BEGIN IMMEDIATE одной операции блокировал renew независимого execution. После rollback продление прошло | См. [пробы с WAL](#файловая-sqlite-и-физический-выход). Влияние на другой процесс остаётся OPEN |

### Тип шага и срок доступа

**ACTUAL · 15.12.2026 · изолированные пробы.** Виртуальный модуль Pyright в строгом режиме использовал проектные [ResumablePythonNode](../../backend/app/application/engine/nodeTypes/resumablePythonNode.py#L21) и [NodeStep](../../backend/app/application/engine/contracts/invocation/nodeStep.py#L58). Для [типа шага §4.1](dag-transactional-python-node.md#41-граница-типа-и-допуска) с подклассами Complete сужение start/resume прошло. Возврат обычного Complete из суженного шага дал `reportReturnType`, независимый от NodeStep класс результата при переопределении start — `reportIncompatibleMethodOverride`. Обе команды прошли как результат обычного NodeStep. Отдельная проба объявления протокола attempt и обращения к ACK из finally прошла без диагностик. Реализацию адаптера и сквозную типизацию это не проверяет.

**Проверки к решению от 17.12.2026.** В [тестовом графе](../../backend/tests/dag_typing/invocations/test_world_calls.py) команды имитировали подклассами `Complete` в памяти. Физическая транзакция в этих пробах не открывалась.

| Граница | Наблюдение |
|---|---|
| ACTUAL · [NodeRunner](../../backend/app/application/engine/runtime/execution/nodeRunner.py#L64) | После `start` и `resume` все три варианта `Commit(1)`, `Rollback(1)` и `Complete(1)` дали обычный `Complete` с тем же значением `Count.value`. |
| ACTUAL · [finish](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L188) при прямой передаче шага | Первый шаг дал `SUCCEEDED`. При неизменной попытке смена команды в обе стороны с `value=1` прошла как повтор. Замена значения на 2 вызвала `conflicting or stale RETURN`. |
| ACTUAL · [ContractValidator.validate](../../backend/app/application/engine/runtime/validation/contractValidator.py#L75) | И `Count`, и его подкласс приняты с сохранением исходного экземпляра. Эта проверка сама по себе не гарантирует точный класс O. |
| Модель · 12 проверок допуска шага | Сохранены исходные `Commit`, `Rollback`, типизированный `Call` и обычный `Complete` вне композиции. Отклонены команды вне композиции, `Complete` внутри, подклассы O и команды, повреждённый O, `CallGroup` и базовый `SuspendedCall`. Последний прошёл статическую проверку суженного типа. |

**Штатные проверки · 80 тестов PASS.** Проверены существующие ноды Artifacts для stage и prepare stage, регистрация, валидация, граф, компиляция вызовов и допуск объявленной ошибки. Это исходное состояние до реализации режима B.

#### Срок доступа в действующей транзакции

В SQLite в памяти после выхода из [SqliteArtifactScope.bind](../../backend/app/db/repositories/sqlite/artifacts/access/artifactScope.py#L42) в той же task [registry.check](../../backend/app/db/repositories/sqlite/shared/capabilities/scopeRegistry.py#L43) принял сохранённые права записи и производного чтения. Оба были отвергнуты после выхода из общей транзакции. В этом сценарии срок доступа совпал со сроком транзакции. Для [одного CALL режима B](dag-transactional-python-node.md#одноразовый-допуск-участника) нужен более короткий срок.

**16.12.2026 · ACTUAL.** В транзакции C заимствование через [transaction(L)](../../backend/app/db/repositories/sqlite/artifacts/access/artifactScope.py#L53) вернуло тот же scope с operation_id C. После bind оставались действующими как кешированный read_scope, так и отдельный read_only. Владелец UOW мог повторно вызвать issue. Проверки чужой task и записи через read scope сработали.

**Модель · SQLite в памяти.** В тестовом расширении существующей записи связь с активным допуском проверяли при доступе. Несколько SQL прошли. Старые права и производные чтения отклонены после возврата, сбоя и отмены ещё внутри A. Следующий участник получил собственный scope. Отклонены повторный вход, выдача в обход допуска и обращение участника к корневому scope. Если отказ выдачи перехватить, без фиксации нарушения возможен нормальный выход. При сохранении недействительности попытки модель прервала выход.

С реальными reserve и seal_in_scope и модельной записью событий [writer](../../backend/app/db/models/artifacts/leaseRows.py#L20) после смены scope найден тот же W1. Успех оставил одну пару acquire/release. При ошибке, отмене и откате перед seal новые reservation и события writer не сохранились. Отдельный PASS — 27 штатных тестов `tests.snapshotCore.lifecycle.test_capabilities` и `tests.snapshotCore.storage.artifacts.test_leases`. Привязка к реальному Engine и публичные операции G0 в этих пробах отсутствовали.

### Файловая SQLite и физический выход

**ACTUAL · 15.12.2026.** Временный файл с WAL, один процесс, один event loop. [Publication](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L33) удерживала запись с паузой 60 мс. Через второе соединение выполнялся renew того же либо другого execution. Время ниже измерено от начала паузы до физического выхода Publication. Измеренные значения не задают нормативов длительности.

| Вариант | Выход Publication | Результат renew |
|---|---|---|
| Синхронный SQLiteExecutionStore, ожидание занятости 250 мс | 347–364 мс | SQLITE_BUSY в обоих сценариях. При нулевом ожидании ошибка возникала сразу. |
| Тот же SQL продления через отдельный [GuardedConnection](../../backend/app/db/guardedConnection.py#L15) | 69–74 мс | Успех во всех шести прогонах после освобождения записи. Полный адаптер не испытывался. |

При lease 1 с и ожидании занятости 1,2 с синхронный вызов задержал выход до 1,384 с. К моменту проверки внутри записи lease истекла. После выхода renew версии 2 восстановил её при прежних owner и fence.

#### Отмена и исход команды Publication

**ACTUAL · 15.12.2026.** В [тесте отмены во время COMMIT](../../backend/tests/snapshotCore/storage/publication/test_atomicity.py#L285) отмена поступила, пока SQLite выполняла команду. После завершения команды [контекст Publication](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L70) передал вызывающему `CancelledError`, а журнал операции `tick` содержал `COMMITTED`. [Отмена во время ROLLBACK](../../backend/tests/snapshotCore/storage/publication/test_atomicity.py#L318) также привела к `CancelledError`, но сохранилось прежнее состояние мира и в журнале не было итогового результата `tick`.

**Модель выхода.** В отдельной пробе использованы реальный контекст Publication, модель условного обновления строки попытки и контрольная вставка. При отмене в добавленном ожидании после успешного CAS запись откатилась. Без промежуточного ожидания при той же постановке отмены запись зафиксировалась. В обоих случаях вызывающий получил CancelledError. При имитации потери ACK после COMMIT и после ROLLBACK возникал UnknownCommitOutcome. Новое соединение увидело строку только после COMMIT. Это проверка границы драйвера, без реализации режима B и журнала Capture.

**Граница проверки.** 15.12.2026 прошли оба теста отмены, тесты потери подтверждения [COMMIT](../../backend/tests/snapshotCore/storage/publication/test_atomicity.py#L196) и [ROLLBACK](../../backend/tests/snapshotCore/storage/publication/test_atomicity.py#L240), [удержания lease до завершения отмены](../../backend/tests/dag_typing/invocations/test_world_calls.py#L587) и [повтора после сбоя до checkpoint](../../backend/tests/dag_typing/invocations/test_world_calls.py#L1201). Эти шесть тестов проверяют действующие механизмы по отдельности. Проверка их совместной работы в режиме B остаётся [OPEN](dag-transactional-python-node.md#сквозная-проверка).

**16.12.2026 · проверка [контракта попытки](dag-transactional-python-node.md#вход-в-попытку).** В 17 сценариях SQLite в памяти использованы действующий контекст Publication, контрольная вставка и тестовый драйвер, отмечавший успешный возврат физической команды. Отдельная отметка в опыте позволила сопоставить команду с наблюдаемым выходом. В действующем порте такого свойства нет. [CasTransactionOutcome](../../backend/app/dataModel/worldSnapshot/results/publication.py#L56) содержит PENDING и ROLLED_BACK для диагностики конфликта CAS.

| Условие | Наблюдение |
|---|---|
| Вернуть отказ обычным return из тела transaction | Контрольная строка зафиксирована. Исключение из тела при активной транзакции привело к откату. |
| Ошибка до BEGIN, ошибка выдачи scope после BEGIN, отмена во время BEGIN | В первом случае ACK отсутствовал. В двух остальных случаях отмечен ROLLBACK до входа в тело. |
| Отмена и ошибка отзыва scope после команды | При сбое отзыва наружу вышла ошибка очистки. В модели сохранились команда и признак отмены драйвера. После COMMIT строка была видна, после ROLLBACK отсутствовала. |
| Потеря подтверждения каждой команды либо неожиданное завершение записи до исключения из тела | При потере ACK получены UnknownCommitOutcome и карантин. В отдельной пробе с преждевременным откатом и обычным исключением [действующий контекст](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L51) передал исходное исключение без подтверждения команды и карантина. Это ограничение для B. |

**Модель CAS · 11 сценариев.** На одном соединении использованы реальные ExecutionIdentity, Claim и контекст Publication, тестовая строка допуска, контрольный эффект и модель одноразового разрешения. Допустимая фиксация прошла с двумя формами входа. При прежнем результате, отказе, нулевом CAS, подмене результата, раннем и повторном разрешении эффект откатился. Чужие поколение, операция и адрес попытки отклонены до тела. Откат оставлял PENDING. Устойчивый барьер, реальный ExecutionStore режима B, журнал Capture и вторая полноценная композиция в опыт не входили.

**PASS · локальные проверки.** Строгий Pyright принял модель интерфейса и [проекцию успешного ref](publication-source-capture-transaction.md#подтверждение-команды-для-capture), отклонил присваивание ack исполнителем и передачу SourceCaptureRef вместо EntityUid. Из backend прошли 18 штатных тестов через `.\.venv\Scripts\python.exe -B -m unittest -q tests.snapshotCore.storage.publication.test_atomicity.AtomicSnapshotCommitTests tests.snapshotCore.storage.publication.test_atomicity.AssignedPublicationTests.test_conflict_rollback_requires_acknowledgement tests.snapshotCore.lifecycle.test_capabilities.CommitCapabilityTests`. Модельные сценарии в это число не входят.

## 9. Повторный вход и конкурентная отмена

Наблюдения на действующем Engine в памяти 2026-12-13. [Решение о допуске](dag-transactional-python-node.md#411-закрепление-режима-и-проверка-декларации) и [обработка отмены](dag-transactional-python-node.md#412-отмена-ожидающего-ребёнка-в-режиме-b) описаны в основном плане. Реализация режима B этими пробами не проверялась.

| Граница | Проверенное поведение |
|---|---|
| [Повторный run](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py#L61) | При прежнем execution_id и новом плане без invocation_root второй Engine дошёл до apply_effects и вернул другой успех. Сохранённый граф остался WAITING_INPUT с revision 12. Воспроизведено в независимом ревью при identity_required=False без stop intent. |
| [SQLiteExecutionStore.create](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L44) и [MemoryExecutionStore.create](../../backend/app/application/engine/runtime/invocations/memoryExecutionStore.py#L27) | Два последовательных вызова с одним ID и разными байтами вернули None. При повторном чтении в обоих хранилищах осталась первая запись с revision 0. Проверена семантика create при совпадении ключа. Гонка двух процессов остаётся OPEN. |
| [Реестр и CALL](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L35) | В тестовой Pipeline после dispatch count при прежних идентификаторах и версиях исключили будущий format из разрешённых целей. Равенство реестров сохранилось, decode принял граф. При исключении уже сохранённого count тот же decode отклонил граф. |
| [Отмена ребёнка](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L138) | В независимой пробе отмена изменила revision с 12 до 13 при прежнем fence 2. После resume получен cancelled/count=4. [Преобразование checkpoint](../../backend/app/application/engine/contracts/invocation/executionStore.py#L59) со старой строгой моделью отвергло дополнительное поле recovery даже со значением null. |

### Запуск без корня и общий execution_id

**ACTUAL · 17.12.2026.** Пробы на [PassTests](../../backend/tests/dag_typing/lifecycle/test_passes.py#L504) и [Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138) с общей SQLite в памяти. Исполнение с корнем использовало действующий checkpoint версии 2. Транзакционная композиция в этих пробах не участвовала. Решение и граница проверки — в [§4.11](dag-transactional-python-node.md#изоляция-запусков-без-invocation_root).

| Проба | Наблюдение |
|---|---|
| Приостановить обычный граф без корня на запросе и повторить run с тем же ID | В одном экземпляре [проверка активных запусков](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py#L44) отклонила повтор. В другом экземпляре Pipeline завершился с revision 25, fence 1. После продолжения первый граф выполнил apply_effects и вернул свой ответ. Между [load](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py#L61) и обычным исполнением ID не резервируется. |
| Повторить запуск без корня после успеха. Отдельно отменить его и возобновить | При двух последовательных запусках получены значения 2 и 3 без записи в dag_executions. Без конкурента локальный снимок восстановился как с InvocationOptions, так и без них. Если после отмены второй экземпляр завершил Pipeline с тем же ID, [resume](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py#L140) выбрал устойчивую запись, изменил fence с 1 до 2 и вернул RestoreFailure. Снимок остался в памяти. |
| В тестовом binding сменить план без корня на план с корнем на втором проходе | [Вызов из фазы Python](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L288) создал запись до ошибки сопоставления адреса `pass-1/root`. Проба подтверждает достижимость этого входа после исходного допуска. Успешный переход между режимами не проверялся. |

**Модель альтернативы · два соединения SQLite.** При вставке условных записей двух форматов [первичный ключ dag_executions](../../backend/app/db/migrations/0001_initial.sql#L2144) оставил одного победителя в обеих очередностях. После отката первая запись не мешала следующей вставке. После удаления записи обычного запуска тот же ID снова стал доступен другому формату. Постоянная запись меняет условия повторного запуска и требует правил хранения. Это проверка свойства ключа, без реализации протокола владения.

**PASS · существующий lifecycle.** Из backend выполнено `.venv\Scripts\python.exe -B -m unittest -q tests.dag_typing.lifecycle.test_passes`, пройдены 33 теста. Изоляция клиентов B пока не проверена.

## 10. Влияние допуска и остановки на Engine

Основание — [§4.13](dag-transactional-python-node.md#413-допуск-ввода-и-отмены-до-первой-записи) и [§4.14](dag-transactional-python-node.md#414-остановка-и-выдача-ответа-без-рабочего-плана). Ниже указаны точки интеграции и цена для режима B. Обязательность изменения каждого перечисленного класса отдельно не установлена.

| Граница | Действующий механизм и необходимая проверка | Влияние на обычный путь |
|---|---|---|
| [DAGEngine](../../backend/app/application/engine/runtime/dagEngine.py#L77) и [ExecutionInteraction](../../backend/app/application/engine/runtime/invocations/interaction/executionInteraction.py#L39) | На активном графе accept_input получает claim до проверки плана. Отмена ребёнка и всего execution может записать checkpoint без resume. Для [допуска §4.13](dag-transactional-python-node.md#413-допуск-ввода-и-отмены-до-первой-записи) проверить применимость существующей проверки заголовка, владельца и плана. Оценить стоимость дополнительной компиляции и сверки отпечатка. | Сохранить публичные сигнатуры, права владельца и правила квитанций. Общему InputWaitCoordinator не требуется проверять декларации всех нод. |
| [ExecutionStore](../../backend/app/application/engine/contracts/invocation/executionStore.py#L69), [SQLite](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L76) и [memory](../../backend/app/application/engine/runtime/invocations/memoryExecutionStore.py#L33) | Текущий claim меняет fence без ожидаемой revision. Повторное чтение после захвата не устраняет уже совершённую запись. Различать [рабочий claim](dag-transactional-python-node.md#413-допуск-ввода-и-отмены-до-первой-записи) и [захват для восстановления при intent](dag-transactional-python-node.md#414-остановка-и-выдача-ответа-без-рабочего-плана). Конкуренция может увеличить число повторных чтений. | Глобальный запрет claim при intent нарушил бы F2. Действующие CAS отмены и правила lease обычных графов сохранить. Не вводить новую очередь и общий запрет отмены. |
| [ExecutionRecovery](../../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py#L114), [заголовок](../../backend/app/application/engine/runtime/invocations/recovery/checkpointHeader.py#L10) и [terminal replay](../../backend/app/application/engine/runtime/invocations/recovery/terminalReplay.py#L10) | Использовать ветви intent и finalized до проверки рабочего маршрута. Для выдачи B нужны устойчивые данные контракта и свидетельство, доступные без нод. Проверить также чтение результата победителя при конфликте claim. | Сохранить F2/F4, тип ExecutionStopIntent и протокол Pack. Повтор готового ответа обходится без нового claim. Изменение формата обычного checkpoint не требуется для этих проверок. |
| Планировщик и исполнители | Изменение касается допуска, записи checkpoint и повторной выдачи. Проверить влияние повторных сверок на время ввода, отмены, объём записи и оставшуюся lease. Сравнить с исходной версией на тех же данных. | Новых оснований менять scheduler, workers, allocate, обычный CALL или Snapshot, Time и Lifecycle эти три замечания не дают. |

**Проверки 2026-12-13.** Действующий Engine, Python с -B и SQLite в памяти на схеме 0001_initial.sql. Каждая операция ввода и отмены проверена на отдельном execution. В тестовой Pipeline после ожидания убран будущий FORMAT при неизменных версиях и равном реестре. Пары ниже обозначают (revision, fence).

| Проба | Наблюдение |
|---|---|
| accept_input и resume_input | Из (6, 1) получены (7, 2) и (11, 3) соответственно. В обоих случаях ввод принят. Во втором случае TypeError об отсутствующей цели CALL возник уже после записи. |
| cancel_waiting_child и cancel_execution | Из (6, 1) получены (7, 1) и (7, 2) соответственно. Проверки только в ExecutionAdmission не охватывают эти записи. |
| Повтор отмены в AskAndFormat | До остановки и после ответа без intent повтор успешен без новой записи. При intent и после finalized получен InputConflict без изменения checkpoint. Проверены оба значения enable_stop_intent. |
| Остановка с COMPLETED | При запрещённых compile и CheckpointCodec.restore тестовый Pack подтвердил CLOSED после имитации потери ответа close. Неподходящий тип ответа привёл к RestoreFailure при уже сохранённой final_revision 23. Совместимый повтор без claim вернул cancelled/count=4. Вызов close был один. |
| Остановка с FAILED | После отмены execution обращение чужой сессии получило PermissionError без вызова close. При запрещённых compile и CheckpointCodec.restore исходная сессия завершила остановку через run. Повтор через resume без claim вернул тот же Failed с диагностикой execution cancelled. Вызов close был один. |

Пробы проверяют действующую семантику и места возможных регрессий. Условный claim B, его формат, файловая конкуренция и затраты режима B остаются предметом приёмки.

### Смена исполнителя и общая отмена

В SQLite в памяти на действующем AskAndFormat первый экземпляр остановлен на Waiting. Второй принял тот же корректный ввод через resume_input. В таблице указано фактическое поведение текущего Engine с тестовым Pack. Целевые правила B заданы в [§4.11](dag-transactional-python-node.md#411-закрепление-режима-и-проверка-декларации).

| При запуске | При возобновлении | Наблюдение |
|---|---|---|
| Pack | Без Pack, флаг выключен | Нет intent и finalized, close не вызван |
| Pack | Без Pack, флаг включён | Есть intent, нет finalized и close |
| Без Pack, флаг выключен | Pack | Есть intent и finalized, один close |
| Pack | Pack | Есть intent и finalized, один close |
| Без Pack, флаг выключен | Без Pack, флаг выключен | Нет intent и finalized, close не вызван |

**Влияние на Engine.** [DAGEngine](../../backend/app/application/engine/runtime/dagEngine.py#L45) вычисляет stop_enabled для экземпляра. Для B до допуска проверить возможности исполнителя и применять закреплённую политику конкретного execution на всех проходах и при восстановлении. Переключение общего флага у работающего экземпляра может затронуть соседние исполнения. В checkpoint B нужны устойчивые сведения об обязательствах и принятой общей отмене. Представление и проверка совместимости остаются OPEN.

**Граница повторного использования.** В отдельных пробах до ввода и после его принятия обычный cancel_execution оставил повтор общей отмены без новой записи. Поздний ввод, повтор квитанции и отмена ребёнка дали InputConflict. [InputWaitCoordinator.accept](../../backend/app/application/engine/runtime/invocations/inputWaitCoordinator.py#L61) уже проверяет graph.cancellation. В B до разрешения A это правило требуется и для [принятого запроса общей отмены](dag-transactional-python-node.md#413-допуск-ввода-и-отмены-до-первой-записи), когда окончательное закрытие графа ещё запрещено. Проверить этот запрос при допуске ввода, старта и commit, сохранив возможность чтения исхода и очистки. Новая очередь, изменение стандартных CALL и перенос транзакционной логики в общий обработчик ввода этими пробами не обоснованы.

### Восстановление и запись checkpoint

**ACTUAL · 17.12.2026.** Дополнение к [§9](#9-повторный-вход-и-конкурентная-отмена) и проверкам остановки. Использованы тестовые графы действующего Engine и SQLite в памяти. Результаты отдельно от [контракта B](dag-transactional-python-node.md#48-восстановление-ожидающего-caller).

| Проба | Наблюдение |
|---|---|
| [Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138), два занятых адреса. Роли A и R смоделированы обычными вызовами COUNT и FORMAT, шаг k+1 выставлен вручную | После restore координатор вернул RUNNING в READY. На k+2 event содержал только результат R. При лимите 2 не поместился R, при 3 после успешного R не поместился следующий CALL, при 4 поместились оба. При нехватке мест allocate мог оставить часть зависимостей в памяти до сохранения. |
| Чужая сессия возобновляет Ask. Отдельно в запись подставлена тестовая оболочка B | При PermissionError revision осталась 6, fence изменился с 1 до 2. Неизвестную версию 5 хранилище отвергло. Под версией 2 захват той же оболочки удался, разбор графа завершился ошибкой. Номер 5 использован только в пробе. |
| Две отмены ожидающих детей с revision 8 | Первый CAS принят, второй отклонён. После перечитывания и повтора обе отмены сохранились, caller получил два CallCancelled. В отдельной пробе вручную изменён initial_task вместе с отменой и пересчитана checksum. При сохранении владельцем постороннее изменение потерялось. Штатная отмена это поле не меняет. |
| Запрет компиляции при повторе без intent. Подстановка другого класса ответа с теми же полями | Без intent повтор потребовал компиляции. Подмена класса прошла при обычном ответе и finalized. В пробе с сериализатором абсолютного значения после авторизации −5 сохранилось +5. Повтор с +5 и тем же request_id вернул ту же квитанцию. См. [проверку значений](dag-engine-value-preservation.md#3-общая-проверка). |

**Модель SQLite.** Условный захват отклонил устаревшую revision, чужую версию и второй захват. Для [завершения при нехватке лимита](dag-transactional-python-node.md#410-резерв-вызовов-для-восстановления) использованы dag_executions и временная таблица активных попыток. Неверное поколение и сбой между записью checkpoint и удалением резерва сохранили обе исходные записи. При потере ACK после commit сохранились итог A и отказ caller, резерв снят, устаревший повтор отклонён. Интеграция с физической транзакцией Publication не проверялась.

**PASS · действующий Engine.** 50 тестов из backend через `.venv\Scripts\python.exe -B -m unittest -q` для модулей `tests.dag_typing.invocations` — `test_execution_stop_intent`, `test_input_wait`, `test_world_calls`, `test_uuid_transport`. Приёмка B остаётся OPEN.

### Передача содержимого из Artifacts в Source

**ACTUAL · 17.12.2026 · модель на действующем Engine.** В [тестовой Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138) двум целям назначены экспериментальные типы результата чтения и входа подготовки. Первый вернул один полный BLOB ref и байты, второй получил исходный witness и весь результат чтения. Входные байты — повтор последовательности 0…255. Для бинарного поля заданы `ser_json_bytes` и `val_json_bytes` со значением base64 непосредственно в его модели. Измерены байты всего графа по [CheckpointCodec.encode](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L19).

| Размер тела | После RETURN чтения | После следующего CALL |
|---:|---:|---:|
| 256 | 2 391 | 3 779 |
| 65 536 | 89 433 | 177 865 |
| 1 048 576 | 1 400 155 | 2 799 311 |

[InvocationCoordinator.accept](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L229) сохранил отдельные JSON в terminal производителя и input потребителя. После restore вход во всех трёх случаях совпал с переданным содержимым. В другой пробе `PreparedArtifact[bytes]` с байтами 00 FF не прошёл кодирование даже с base64 у внешней оболочки.

**Продолжение пробы.** Для 1 МиБ после завершения родителя в сериализованном графе осталось 2 799 341 байт. В независимой модели с упрощёнными типами граф после завершения родителя занимал 2 798 589 байт, после [упаковки остановки SQLite](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L17) — 3 731 634 байта. Обе копии сохранились. Это размеры в памяти для двух разных моделей. Время записи, пиковое потребление памяти и [нагрузка реального набора](dag-transactional-python-node.md#сквозная-проверка) не измерялись.

**Модель · 18.12.2026 · SQLite в памяти.** При суммарном объёме тел 1 МиБ увеличение числа уникальных ref с 1 до 1 024 увеличило итоговый граф с 2 799 341 до 3 261 046 байт. В отдельном прогоне [Pipeline](../../backend/tests/dag_typing/invocations/test_world_calls.py#L138) с двумя CALL, одним исполнителем и одним телом 1 МиБ зарегистрировано 10 обновлений `checkpoint_blob` суммарно на 16 799 973 байта. Последний граф занимал 2 799 010 байт, дополнительная [запись остановки](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L89) — 3 732 187 байт. Измерены длины BLOB. Объём физических записей на диск неизвестен. [Сохранение результата шага и допуск следующего старта](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L169) фиксируют разные переходы.

### Проверка основания для чтения

**ACTUAL · ограничения SQLite.** На [действующей миграции](../../backend/app/db/migrations/0001_initial.sql#L2069) в памяти с внешними ключами и модельным телом исхода допущена последовательность PREPARING → запись cancelled → первый OPEN → удержание, запись, seal и освобождение writer → TERMINAL. `foreign_key_check` пуст. Запрет отмены проверяется при записи исхода. При [первом OPEN](../../backend/app/db/migrations/0001_initial.sql#L2113) проверяется фаза без проверки отсутствия исхода.

Это контрпример для вывода PREPARING без исхода из одного OPEN. [Штатное открытие](../../backend/app/db/repositories/sqlite/artifacts/leaseAdmission.py#L61) создаёт операцию и первый допуск атомарно, [cancel](../../backend/app/db/repositories/sqlite/artifacts/leaseCancellation.py#L32) закрывает допуск. Достижимость через публичный API не установлена. [Условие чтения G0](artifacts-public-staging-dag.md#допуск-исходного-набора-g0) проверяется отдельно.

**Модель · 18.12.2026.** При сохранении того же `OperationLeaseRef` и удержания ACQUIRE в SQLite проверены PREPARING с OPEN, PREPARING с CLOSED и READY с CLOSED. Восстановленная из JSON L совпадала во всех трёх случаях. В отдельной пробе на [CheckpointCodec.restore](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L23) экспериментальная проверка текущей доступности в `validate_restored` отклонила уже сохранённый успешный результат с `RestoreFailure` после имитации закрытия L. Это обосновывает [разделение проверок при восстановлении](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок). Реальный контракт G0 в пробе не участвовал.

### Привязка запроса Capture

**Модель · 17.12.2026.** Через [merge_manifests](../../backend/app/encoding/canonicalCodec.py#L128) объединены схемы [Artifacts](../../backend/app/application/artifacts/encoding/coreManifest.py#L29) и [Source](../../backend/app/application/worldData/sourceVersioning/encoding/sourceProofSchemaV1.py#L26). Проверены [проекции №10.3](publication-source-capture-transaction.md#отпечатки-операции-capture) на тестовых POJO. При точном повторе совпали оба отпечатка. Смена C либо fence L изменила только второй. Исключение Rc из body_refs или смена версии обеих проекций с 1 на 2 изменила оба. Запись и восстановление из БД в пробу не входили.

## 11. Публичный метод и диагностика

**16.12.2026 · граница исследования.** Воспроизведение на действующем typed Engine и отдельные модели в памяти. Условия подключения находятся в [§4.1](dag-transactional-python-node.md#привязка-публичного-метода) и [§4.6](dag-transactional-python-node.md#исход-публичного-метода-и-return). Исполнимость G0 остаётся OPEN. Обычные Artifacts, Snapshot и Cache здесь служат примерами разных контрактов.

### Привязка и срок жизни

| Проба | Наблюдение |
|---|---|
| ACTUAL · [фабрика и precompile](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L41) на [тестовых регистрациях Artifacts](../../backend/tests/dag_typing/test_artifact_stage_leaves.py#L27) | Проверку прошли исходный класс, его подкласс и точный класс с другой реализацией service.begin. После одного precompile два compile вернули одну ноду даже при смене сервиса в тестовой фабрике. Новый precompile создал другую привязку. У ранее выданного плана остался первый экземпляр. |
| Модель · неизменяемая специализация регистрации и одна привязанная операция | Проверка функции и её владельца отклонила чужой экземпляр, произвольную функцию, переопределение и другой метод до обращения к тестовому хранилищу. При смене атрибута сервиса после проверки повторный поиск мог вызвать обычный метод в обход допуска. Сохранённая привязка вызвала исходный метод один раз. В пробе ожидаемого владельца задавала сборка запроса. |
| ACTUAL · [CheckpointCodec.decode](../../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L35) | С прежними версиями восстановились планы с новым экземпляром и с другой реализацией метода. Смена версии и добавление регистрации отклонены. Это разные проверки совместимости графа и конкретного вызова. |

**Проверки к решению от 17.12.2026.** Граница вывода для [регистрации §4.1](dag-transactional-python-node.md#41-граница-типа-и-допуска) проверена отдельно от фактической сборки приложения.

| Граница | Наблюдение |
|---|---|
| ACTUAL · [NodeRegistry](../../backend/app/application/engine/registration/nodeRegistry.py#L41) | При вызове из нетипизированной пробы `register_python` принял resumable-класс. `_register` создал базовую `NodeRegistration`. У `get` с исходным контрактом статически доступны I/O/E, обращение к специализированному `method` дало `reportAttributeAccessIssue`. |
| Модель · группы целей | Две группы сохранили исходные экземпляры `CallTarget`. Повтор одной цели в третьей группе отклонил [NodeContract](../../backend/app/application/engine/contracts/nodeContract.py#L37). Строгий Pyright принял разнородные цели и отклонил `NodeId` вместо `DomainId`. |
| Модель · хранение записи | При подстановке специализированной записи в тестовый реестр в памяти `get` и `graph_registrations` вернули тот же экземпляр. Сверка по `is` отвергла обычную запись с тем же контрактом и равную по полям копию объявления. Штатная точка записи специализацию пока не создаёт. |
| Модель · строгий Pyright на [StageAttemptService.begin](../../backend/app/application/artifacts/staging/stageAttemptService.py#L12) | После сверки тождества типизированное объявление сохранило `StageAttemptService`, `StageBeginInput` и `StageAttemptResult`. Подмена входа на `StageRecoveryInput` или сервиса на `object` дала `reportArgumentType`, возврат исходного результата как `StageAttemptNodeOutput` дал `reportReturnType`. |

### Результат и транспорт ошибки

**ACTUAL.** [begin](../../backend/app/application/engine/nodes/artifacts/stage/beginArtifactStageNode.py#L20) и [recover](../../backend/app/application/engine/nodes/artifacts/stage/recoverArtifactStageNode.py#L20) преобразуют StageBindingRejected.error в StageAttemptNodeError.error. [stage](../../backend/app/application/engine/nodes/artifacts/stage/stageArtifactNode.py#L23) передаёт тот же StageBindingConflict в StageArtifactError.error. Там же ArtifactLeaseRefused.failure передаётся через это поле с другим вариантом POJO. У [Snapshot](../../backend/app/application/engine/nodes/snapshot/applyTimeSnapshotNode.py#L24) используются fault и outcome. Доменная отмена операции в этом примере имеет собственный E и отличается от отмены task.

| Проба в памяти | Результат и предел вывода |
|---|---|
| Указать исходное исключение в `raise PythonNodeError(...) from failure`, передав другой допустимый StageBindingConflict | Причина осталась той же, структурная проверка E прошла, значения различались. Поле исключения можно переназначить. В args[0] у [StageBindingRejected](../../backend/app/application/artifacts/staging/stageAttemptErrors.py#L8) оказался POJO, у [ArtifactLeaseRefused](../../backend/app/application/artifacts/lifecycle/leaseErrors.py#L6) только строка кода. |
| Провести begin и recover через [NodeRunner](../../backend/app/application/engine/runtime/execution/nodeRunner.py#L181) и PythonNodeExecutor с тестовым IStageAttemptStore | По шесть исходов на метод. Действующий адаптер и модель однократного преобразования на границе сохранили полный StageBindingConflict. PublicationInfrastructureError, UnknownCommitOutcome и необъявленный ValueError дали FAILED без E. CancelledError дал CANCELLED. По одному обращению к store. В модели точку преобразования подставляли в памяти. Физический выход SQLite этим опытом не проверялся. |
| Ограничить перехват самим вызовом и проверить ошибку того же класса после него | При широком перехвате сбой отзыва после успеха стал допустимым StageAttemptNodeError. При узком перехвате сбой отзыва либо упаковки дал FAILED без E. Для исходного StageBindingRejected получено одно преобразование с сохранённой причиной. Регистрация приняла подкласс с переопределённым execute. Сверка реализации отличила подмену. Строгий Pyright принял модель общего адаптера begin/recover. |
| Совместить первичный отказ, ошибку или отмену с исключением из finally | Исключение из finally вытеснило исходный канал во всех трёх случаях. Модель синхронного прекращения доступа с отдельной фиксацией сбоя сохранила E, первоначальную ошибку или CANCELLED. После успеха метода сбой исключил выдачу O. |
| Передать фактический [SourceFailure](../../backend/app/dataModel/sourceVersioning/sourceErrors.py#L74) через модельный E с двумя field_issues и двумя logic_issues | Упаковка могла создать другой экземпляр. Адреса и порядок сохранились при корректной передаче до CallResults и при проверенном восстановлении. Сверка содержимого отличила смену operation, пропуск и перестановку issues, замену отказа успехом и другой класс E. Реальный носитель E для Capture ещё не принят. |
| Получить RETURN через [finish и event](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L188) при обоих значениях identity_required | У модельной ноды пропуск метода, перехваченный повторный вход и замена StageRecoveryRefused на StageAttemptAllowed дали CallSuccess. Сверка до finish различила эти случаи без кодирования. Для объявленного retry_policy обычный finish вернул READY. Отключение error_policy этого не исключает. |

### Общие поля и границы переиспользования

- На двух регистрациях begin и recover проверены ссылки на [result и error](../../backend/app/dataModel/engine/dag/artifacts/stageAttemptNode.py#L7). При раздельном построении путей вызовов bind_field было четыре, при подготовке одной пары путей — два. Оба плана получили одинаковый набор записей CheckpointCodec.registry. JSON Schema моделей не изменилась. Сравнивались адреса в памяти, прирост производительности DAG не измерялся. Пример объявления рядом с POJO уже есть в [Physics](../../backend/app/dataModel/physics/settings/settingsIssues.py#L21).
- Все четыре варианта StageAttemptResult прошли [проверку ветви](../../backend/app/dataModel/fields/checkedPath.py#L156) для одного поля result. StageBindingConflict в этом поле отклонён. Перенос ссылки StageAttemptNodeError.error на StageArtifactError отклонён несмотря на совпадение имени поля. Заморозка пустого пути для ArtifactRef и StagingReservation отклонена. [FieldRef](../../backend/app/dataModel/fields/fieldRef.py#L17) для класса исключения не прошёл статическую и runtime-проверку.
- В [ответе Cache](../../backend/app/application/engine/nodes/cache/readCacheEntryNode.py#L25) lookup получен от метода, key перенесён из входа. В искусственно изменённом ответе с прежним CacheMiss и другим допустимым ключом прошли структурная проверка и round-trip. Это предел проверки одного поля. Штатная нода такую подмену в опыте не выполняла.

**PASS · локальные проверки.** Строгий Pyright принял общие типизированные ссылки и обработку объявленных исключений. Для ссылки чужого владельца и передачи ArtifactLeaseFailure вместо StageBindingConflict получены две ожидаемые диагностики `reportArgumentType`. Штатный прогон из backend через `.venv\Scripts\python.exe -B -m unittest -q` прошёл 96 тестов. Набор — `tests.dag_typing` с модулями `test_artifact_stage_leaves`, `test_artifact_prepare_stage_leaves`, `registry.test_binding`, `registry.test_validation`, `registry.test_graph`, классом `invocations.test_world_calls.CompilerTests` и тестом `invocations.test_world_calls.RecoveryTests.test_live_declared_error_admission`, а также `tests.sourceVersioning.test_foundation` и `tests.cache.test_read_cache_node`. Модельные пробы выполнялись отдельно и в это число не входят.

### Защита при REPLAY

**ACTUAL · 16.12.2026.** Для [проверки G0](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0) в SQLite в памяти вызван [read_operation_held](../../backend/app/db/repositories/sqlite/artifacts/holderStore.py#L183). При C ≠ L получен отказ на идентичности операции как в PREPARING, так и в APPLYING. С собственным write scope L открытый admission отклонён, после закрытия в READY отсутствовал claim. В APPLYING чтение через read scope отклонено, через write scope получены обе ссылки. Для двух артефактов с одним общим владельцем зафиксировано по четыре вызова [operations._load](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L101) и [artifacts.read](../../backend/app/db/repositories/sqlite/artifacts/operationArtifacts.py#L18). Это обращения к журналу и каталогу. Чтение содержимого не измерялось. Отдельно после reserve до seal получены is_held=True и is_sealed=False.

**Модель.** Для трёх обязательных refs и дополнительных удержаний L проверены дескрипторы, SEALED и цепочки в read scope транзакции C. Загрузку сведений об операции в _lease заменяли заранее прочитанной записью L. Отклонены чужое удержание, отсутствие seal, неизвестный ref, конфликт дескриптора, другой fence, другой мир и CLOSED. Изменений БД не было. Проба не подтверждает передачу CaptureAdmitted, полноту входа Source или физическую доступность содержимого.

**PASS · действующий контракт.** 21 штатный тест в `tests.snapshotCore.storage.artifacts.test_scoped_held` и `tests.snapshotCore.contracts.test_receipt_facts`. Модельные пробы в число тестов не включены.

### Проверка проекции lease

**16.12.2026 · ACTUAL.** [Проверка Artifacts](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L113) выбирает запись по operation_id и использует из неё world_uid, kind, preparation_fingerprint, fence и phase. Первые четыре поля и ключ уже есть в [OperationLeaseRef](../../backend/app/dataModel/artifacts/lifecycle/lease.py#L12). [Полная загрузка](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L101) читает также удержания. [PublicationOwner](../../backend/app/dataModel/artifacts/lifecycle/operation/claim.py#L12) относится к claim и не связывает L с запросом Capture. Принятый контракт приведён в [плане Publication](publication-source-capture-transaction.md#привязка-и-результат).

| Модель в памяти | Наблюдение |
|---|---|
| Подставить вместо загрузки по ключу подтверждение другой подготовки, отличающейся только operation_id | Действующая проверка после такой подстановки пропустила замену. При штатном чтении принадлежность записи гарантирует запрос по ключу. Сравнение полных L выявило каждую из пяти одиночных подмен. |
| Передать модельный результат через [CallResults.get](../../backend/app/application/engine/contracts/invocation/resumeEvent.py#L46) | При смене C или request_fingerprint проекция L осталась прежней. Другая попытка может вернуть полностью совпадающие значения. Строгий Pyright принял обе ссылки на lease и отклонил ссылку на request_fingerprint вместо lease. Pyright также принял operation_id и preparation_fingerprint из L вместо однотипных C и request_fingerprint. |
| SQLite с миграциями проекта, модель проверки L перед [reserve](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L173) и [seal_in_scope](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L193) | При штатной загрузке внутри обеих проверок и начальной проверке L было три обращения к событию операции и два к artifacts.read. При подстановке проекции после проверки L осталось одно обращение к событию и ни одного к artifacts.read. В обоих случаях Artifacts дважды проверил локальный допуск. События writer задавались в опыте. Время исполнения не измерялось. |
| Проверить границу актуальности внутри той же транзакции | Отсутствие и закрытие admission различены как LEASE_ABSENT и ADMISSION_CLOSED. После искусственного перехода L в READY прежняя проекция дала ADMISSION_CLOSED вместо PHASE_NOT_WRITABLE. Новая проверка отклонила READY. В отдельной пробе до записи терминального события уже существовал исход при PREPARING. Модель отклонила это состояние. |

**PASS · существующий код.** 34 теста из backend через `.venv\Scripts\python.exe -B -m unittest -q` с `tests.snapshotCore.storage.artifacts.test_leases.ArtifactLeaseTests`, `tests.dag_typing.test_artifact_stage_leaves`, `tests.dag_typing.test_artifact_prepare_stage_leaves`, `tests.dag_typing.registry.test_binding` и `tests.dag_typing.invocations.test_world_calls.RecoveryTests.test_live_declared_error_admission`. Модельные проверки выполнены отдельно. Реальный admit, запись C, проверка происхождения в Engine и конкурентное исполнение G0 этим не подтверждены.
