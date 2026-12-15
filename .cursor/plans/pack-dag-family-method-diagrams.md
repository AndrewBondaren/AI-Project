# Pack DAG — семейства, ноды и публичные методы

## Статус и граница — 2026-12-13

Пользователь согласовал представленную схему локального Pack-ядра и поручил сохранить диаграммы со ссылками из плана и ТЗ. Основание: обсуждение в чате Pack DAG integration `01a26ac8-dab6-7b50-ab55-c6a83da93c7a`, ответ «Хорошо, сохрани эти диаграммы и оставь ссылкой в плане и тз».

Согласование 2026-12-12 относилось к исходному составу 3 read + 11 write. По уточнению пользователя 2026-12-13 прямой переход Pack → Artifacts запрещён. Старая cold-ветка снята с реализации. [Изменённая граница чтения](gen-dag-cache-pack-source-families.md#pack-read-cutover) требует совместной приёмки. Число read-нод пока открыто. Схема 11 write сохраняется.

Источники: [план семейств](gen-dag-cache-pack-source-families.md), [ТЗ World Pack](../../docs/tz_world_pack_storage.md), [порядок Pack writes](pack-write-order-trace.md), [актуальные owning уточнения](pack-staging-owning-contract-delta.md).

## Обозначения

- **Engine CALL** связывает ноду семейства с operation-нодой через механизм Engine.
- **Public call** — один вызов публичного owning-метода внутри operation-ноды. Коробки методов справа не являются дополнительными DAG-нодами.
- Результат или ошибка возвращается через operation-ноду и завершённый CALL к ноде семейства.
- `read_pack` и `write_pack` не вызывают Pack напрямую. Вызов чужого `node.execute`, перенос доменных алгоритмов в DAG и прямой Pack → Source запрещены.

<a id="pack-read-boundary"></a>

## Семейство чтения

Карта показывает роли и возврат данных через Engine. Пунктиром обозначены предложенные вызовы без назначенных NodeId. Вход — одна явная команда. Получение адреса показано отдельно. Выбор Cache hit/miss и автоматический запуск resolve здесь не назначаются.

```mermaid
flowchart LR
    R["read_pack · одна команда"]
    R -->|"CALL · адрес"| R1["resolve_pack_manifest"]
    R1 -->|"Public call"| M1["Pack · PinnedManifestReader.resolve"]
    M1 -->|"через leaf и возврат CALL"| A["Адрес либо отказ Pack"]
    R -->|"CALL · готовый hit"| R3["admit_cached_pack_manifest"]
    R3 -->|"Public call"| M3["Pack · PinnedManifestReader.admit_cached"]
    M3 -->|"через leaf и возврат CALL"| B["Допущенные bytes либо отказ Pack"]
    R -.->|"cold · только после проверки адреса и pin"| F["Engine CALL · семейство Artifacts"]
    F -.->|"CALL"| L["Операция чтения Artifacts"]
    L -.->|"Public call"| V["Artifacts · ArtifactReadOpenPipeline.read_verified · проект"]
    V -->|"возврат через leaf и семейство"| C["read_pack · продолжение"]
    C -->|"отказ или ошибка"| X["Остановка с исходной причиной"]
    C -.->|"CALL · только при успехе"| P["Операция допуска Pack"]
    P -.->|"Public call"| M["Pack · публичный метод для готовых bytes · OPEN"]
    M -->|"через leaf и возврат CALL"| B
```

| Нода | Ответственность |
|---|---|
| `read_pack` | Вести последовательность CALL выбранной команды, проверять корреляцию возвратов и останавливаться на отказе. Не вычислять ключ, не читать storage, не выполнять admission. `all` вне LOCAL14 |
| `resolve_pack_manifest` | Передать `ManifestPinRead` в `resolve`; вернуть адрес manifest и cache key либо owning refusal. Содержимое manifest не читает. |
| Семейство и операция Artifacts, OPEN | Через Engine вызвать операцию Artifacts. Только её leaf обращается к [предложенному публичному read_verified](artifacts-public-staging-dag.md#L406). Artifacts защищает физическое чтение, сверяет descriptor, лимит, размер и digest. Результат содержит исходный запрос и bytes |
| Допуск Pack, OPEN | Передать pin, адрес и полученный результат одному публичному методу Pack. Pack сверяет связь с исходным запросом, декодирует manifest и проверяет его семантику. Вернуть `VerifiedManifestBytes` либо `ManifestReadRefusal` без повторного IO |
| `admit_cached_pack_manifest` | Передать pin, адрес и готовую cache entry в `admit_cached`; вернуть допущенные bytes либо refusal. Самостоятельно к Cache не обращается. |

**Почему исключена старая leaf.** [PinnedManifestReader.read_verified](../../backend/app/application/worldData/pack/read/pinnedManifestReader.py#L41) сам вызывает backend Artifacts. Передача через DI сохраняет нарушение. Существующий `ManifestStorageRead` содержит только pin и address. В [текущих POJO](../../backend/app/dataModel/worldPack/read/pinnedManifest.py) нет входа для admission результата Artifacts. Метод `_admit` приватный. Использовать вместо недостающего контракта искусственную Cache entry запрещено.

**Условие старта cold.** Прежде чем разрешить IO, владельцы должны показать проверку исходного pin, ref и key и непрерывную защиту. Стрелка на карте обозначает предусловие. DAG не проверяет эти доменные факты сам. Для resolve и hit также требуется сверка вложенного guard. Переход через чужой публичный метод внутри guard запрещён. Механизм и точные типы перечислены среди [открытых решений](gen-dag-cache-pack-source-families.md#pack-read-cutover).

## Семейство записи

Публичный владелец — существующий [PackPreparationService](../../backend/app/application/worldData/pack/preparation/packPreparationService.py). Owning входы — [operations.py](../../backend/app/dataModel/worldPack/preparation/operations.py).

```mermaid
flowchart LR
    subgraph DAG["DAG — семейство записи"]
        W["write_pack"]
        W1["start_empty_pack"]
        W2["write_pack_wilderness_chunk"]
        W3["write_pack_wilderness_chunks"]
        W4["write_pack_tile_grade_slots"]
        W5["write_pack_location_grade_slots"]
        W6["write_pack_spatial_root"]
        W7["write_pack_coarse_climate"]
        W8["replace_pack_locations_index"]
        W9["delete_pack_part"]
        W10["delete_pack_location_terrain"]
        W11["delete_pack_settlement_structure"]

        W -->|"Engine CALL"| W1
        W -->|"Engine CALL"| W2
        W -->|"Engine CALL"| W3
        W -->|"Engine CALL"| W4
        W -->|"Engine CALL"| W5
        W -->|"Engine CALL"| W6
        W -->|"Engine CALL"| W7
        W -->|"Engine CALL"| W8
        W -->|"Engine CALL"| W9
        W -->|"Engine CALL"| W10
        W -->|"Engine CALL"| W11
    end

    subgraph PACK["Pack — PackPreparationService"]
        M1["start_empty(PackPreparationEmptyInput)"]
        M2["write_wilderness_chunk(PackWildernessChunkInput)"]
        M3["write_wilderness_chunks(PackWildernessChunksInput)"]
        M4["write_tile_grade_slots(PackTileGradeSlotsInput)"]
        M5["write_location_grade_slots(PackLocationGradeSlotsInput)"]
        M6["write_spatial_root(PackSpatialRootInput)"]
        M7["write_coarse_climate(PackCoarseClimateInput)"]
        M8["replace_locations_index(PackLocationsIndexInput)"]
        M9["delete_part(PackDeletePartInput)"]
        M10["delete_location_terrain(PackDeleteLocationTerrainInput)"]
        M11["delete_settlement_structure(PackDeleteSettlementStructureInput)"]
    end

    W1 -->|"Public call"| M1
    W2 -->|"Public call"| M2
    W3 -->|"Public call"| M3
    W4 -->|"Public call"| M4
    W5 -->|"Public call"| M5
    W6 -->|"Public call"| M6
    W7 -->|"Public call"| M7
    W8 -->|"Public call"| M8
    W9 -->|"Public call"| M9
    W10 -->|"Public call"| M10
    W11 -->|"Public call"| M11
```

Все 11 write-методов возвращают [PackPreparationState](../../backend/app/dataModel/worldPack/preparation/state.py). Owning exception — [PackPreparationFailure](../../backend/app/application/worldData/pack/preparation/errors.py), содержащая [PackPreparationError](../../backend/app/dataModel/worldPack/preparation/errors.py). Точная DAG-композиция ошибок принимается в карточках; owning диагностика не копируется в новый набор кодов.

| Нода | Ответственность |
|---|---|
| `write_pack` | Принять одну типизированную команду, вызвать соответствующую leaf через Engine CALL, вернуть результат или объявленную ошибку. Следующую write-операцию самостоятельно не выбирает. |
| `start_empty_pack` | Запросить начальное состояние подготовки для публикации без Pack и допустимой пустой сборки. Не создаёт опубликованный Pack. |
| `write_pack_wilderness_chunk` | Передать один готовый chunk вместе с исходным state и metadata evidence; вернуть изменённый state. |
| `write_pack_wilderness_chunks` | Передать готовый batch одной публичной операции. Не раскладывает batch на вызовы single-chunk ноды. |
| `write_pack_tile_grade_slots` | Передать готовый grade sidecar тайла и state в owning write. Не вычисляет и не объединяет grade payload. |
| `write_pack_location_grade_slots` | Передать готовый grade sidecar локации и state в owning write. |
| `write_pack_spatial_root` | Передать готовый spatial root с адресом, artifact и provenance; вернуть state после owning проверки и изменения. |
| `write_pack_coarse_climate` | Передать готовую coarse climate часть; вернуть изменённый state. Климат не рассчитывает. |
| `replace_pack_locations_index` | Передать готовую замену части locations index. Проверку и замену выполняет Pack. |
| `delete_pack_part` | Запросить удаление части по логическому адресу из state. Не удаляет физический artifact и не запускает GC. |
| `delete_pack_location_terrain` | Запросить owning удаление terrain-представления локации с предусмотренным Pack изменением связанных записей состояния. |
| `delete_pack_settlement_structure` | Запросить owning удаление settlement-представления с предусмотренным Pack изменением связанных записей состояния. |

Публичная write-операция выполняет owning admission и одно изменение состояния. Chunk-методы используют `WildernessChunkAdmission` и `apply_wilderness_chunks`; grade-методы — `_write_grade_slots`. Это внутренние реализации Pack, а не дополнительные DAG-операции. Отдельные классы `…OpenPipeline` вокруг этих методов данной схемой не вводятся и не объявляются существующими.

## Условия дальнейшей детализации

- Место интеграции публичного метода Pack — соответствующая operation-нода. Каждая leaf передаёт owning request, один раз вызывает публичный метод и сохраняет точный результат/диагностику.
- При последовательных изменениях согласованный caller передаёт полученный `S₁` следующей операции. Схема не разрешает объединять две независимо изменённые копии `S₀` и не назначает новый порядок writes.
- Проверка UUID пройдена. Pack 2 исправил F1/F3, пользователь закрыл F2. Для приёмки самих нод остаются проверки контрактов, CALL, ошибок и восстановления. Сохранённый результат не подтверждает живой pin. Дочерний invocation сохраняет исходного владельца pin.
- Генераторные callers и producer/consumer edges не назначены. `prepare`, `activate`, `release`, полный Source exchange и production cutover не входят в показанное ядро; будущие привязки требуют отдельных подтверждённых контрактов. Это не удаление соответствующих операций из owning Pack-плана.
- Подключение генератора не является условием приёмки независимой локальной интеграции. Исторические отозванные bindings из [первого Pack/Source маршрута](pack-source-first-route-review.md) этой записью не восстанавливаются.
- Код не создавался; runtime PASS, независимая приёмка и разрешение реализации данным документом не заявляются.

<a id="local14-review-corrections"></a>

## LOCAL14: исправление документальных пробелов независимого ревью

Основание — [отчёт 2026-12-12](pack-dag-local14-independent-review-2026-12-12.md). Числа 3/11, 35 моделей и 16 нод относятся к проверенной тогда схеме. Для чтения O1–O3 пересматриваются по [CURRENT LOCAL14](gen-dag-cache-pack-source-families.md#pack-local14-current). Прежние результаты не подтверждают новую цепочку.

### O1: существующие механизмы локального lifecycle fixture

**Граница:** тестовая композиция через existing Engine API и реальные Pack/Artifacts/SQLite owners. Не production entrypoint и не новый публичный `PackReadExecutionBinding`. Отсутствующий public seam между `ExecutionAdmission.run` / `DAGEngine.run`, persistence исходного root и acquire до первого CALL остаётся **NONE / NOT IMPLEMENTED**, отдельной интеграционной задачей. Fixture не доказывает готовность этого seam и не меняет уже сохранённый admitted Input.

| Шаг fixture | Existing класс/метод и точные данные | Ответственность / критерий отказа |
|---|---|---|
| 1. Композиция | NodeRegistry, GraphCompiler, invocation_root=`read_pack`, TaskType и PlanRevision. Для cold требуются принятые bindings Pack и Artifacts | Реальные parent и leaf через CALL. Отсутствующий target или попытка зарегистрировать старую cold leaf отклоняются до IO |
| 2. Session state | `ExecutionState(execution_id, registry, plan_revision=revision, pass_number=0)`; `set_cursor(ExecutionCursor(task_type, PassStage.PRE_LLM))` | Quiescent state с настоящими catalog/metadata; snapshot без cursor/revision недопустим |
| 3. Исходный root | `InvocationCoordinator.create(plan, execution_id, revision, NodeId("read_pack"), limit, input=None, identity_required=False)` | Исходный invocation берётся из `coordinator.graph.root`, membership проверяется по actual record/execution/revision. ID root не угадывается из имени child |
| 4. Pin identity и input | Тест берёт UUID из `store.get_store_id()`, execution и invocation из записи root, world_uid и max_bytes из опубликованного тестового мира и бюджета reader. Для единственного чтения в execution фиксирует logical_read_key по выбранной операции и один раз создаёт pin_id через `runtime_uid()`. [Источники адреса и записи Cache](#local14-read-operands) | Одинаковые шесть полей идентичности в `PinIntent` и `ManifestPinRead`. Полный запрос сформирован до первого сохранения. При restore ключи не генерируются повторно. Владение pin корневым invocation предложено только для локального теста |
| 5. Полный checkpoint | `InvocationCoordinator.encode(input, ReadPackInput)` в root record.input; graph.initial_task=task_type.value; graph.session=`ExecutionSnapshotService[Never]().encode(state, registry)`; `CheckpointCodec.encode(graph)`; `store.create(execution_id, blob)` | Metadata/current format/contract versions/attempt counters/cursor получаются existing snapshot capture, не ручным SessionFrame. Все поля заданы до create; проверяются read_header и decode. Setup state освобождается через existing release после capture, не используется как recovered live state |
| 6. Acquire до CALL | После сохранения checkpoint выполнить `ExecutionPins.acquire(intent)` и сопоставить возвращённый `ArtifactRef` с ожидаемым ref публикации | Для положительного сценария требуется полное равенство ref. Учитывать собственное чтение manifest при acquire отдельно от IO операции. При расхождении не править сохранённый вход и не выдавать успешный результат |
| 7. Запуск и восстановление | Existing `DAGEngine.resume(execution_id, ...)`, InvocationOptions с тем же store, identity_required=False, локально workers=1; real ExecutionPins как pack_closer | Resume существующего checkpoint → ExecutionRecovery/read_header → session decode → PassExecution → CALL. `DAGEngine.run` здесь не вызывается: второй root не создаётся. Голый run_invocation не считается полным lifecycle |
| 8. Durable завершение | Drain → OwnedExecution.stop → committed stop intent → ExecutionRecovery → confirm_closed(close/read_closed) → store.finalize | Leaf не закрывает pin; ошибку/unknown commit outcome нельзя выдавать за confirmed CLOSED/finalized |
| 9. Cleanup | Existing `ExecutionPins.cleanup` с соответствующими finalized stop/CLOSED | Отдельное действие fixture после завершения владельца, не finally у leaf и не cleanup до drain |

Основания: [InvocationCoordinator](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py), [ExecutionSnapshotService](../../backend/app/application/engine/runtime/dag/lifecycle/executionSnapshotService.py), [read_header](../../backend/app/application/engine/runtime/invocations/recovery/checkpointHeader.py), [ExecutionAdmission.resume](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py), [ExecutionPins](../../backend/app/db/repositories/sqlite/worldPack/executionPins.py). `ExecutionPins.acquire` проверяет существование checkpoint, но сам не доказывает принадлежность invocation graph; проверка actual root в шаге 3 обязательна.

<a id="local14-read-operands"></a>

#### Какие данные готовы до первого checkpoint

Источник тестовой публикации — [ExecutionPinFixture.connect_pack и publish](../../backend/tests/spatial_pack/test_execution_pins.py#L41). Для локального набора использовать инициализированную публикацию мира `w1`, результат `publish("a", 1)` обозначен ниже как M. Проверить равенство `head.pack_hash` и `M.content_hash`. Сохранить эту публикацию и её защиту на время подготовки данных. Служебные `b"checkpoint"`, `"inv"` и `self.intent` из старого `asyncSetUp` не использовать как checkpoint, root или pin тестируемого Engine.

Каждый тест сам готовит данные. Подготовительные обращения проходят через соответствующие семейства и Engine CALL. У каждого запуска свой ExecutionId, один root, одна команда, собственный pin и завершение по шагам 8–9. Внутри cold-команды несколько CALL сохраняют одного владельца. Между запусками передаются только материализованные значения. Порядок подготовки не задаёт порядок генератора.

| Проверяемая операция | Что достаётся тесту до шага 5 | Проверка после acquire |
|---|---|---|
| `resolve_pack_manifest` | Достаточно собственного `ManifestPinRead` из шага 4. Адрес на входе отсутствует | Убедиться, что `ExecutionPins.acquire(intent)` вернул M, затем выполнить CALL. Из успешного `ReadPackOutput.result.value` взять `ManifestAddress` с `address.ref == M`. Ключ возвращает Pack |
| Cold после согласования границ | Взять готовый address из подготовительного resolve для M. Использовать pin текущего запуска. Точный контракт команды OPEN | Новый acquire должен вернуть M. Проверить отказ при чужом адресе до IO. Для успеха проследить CALL Artifacts → возврат request и payload → CALL Pack → `VerifiedManifestBytes` для M. Проверить один физический read в штатной ветке без учёта acquire |
| `admit_cached_pack_manifest` | Для M взять address и готовую `CacheHit.entry` из подготовки Cache ниже. Передать `ManifestCachedRead(pin=pin, address=address, entry=hit.entry)` с pin текущего запуска | После нового acquire для M проверить совпадение результата с проверенными bytes для M. На участке от входа в leaf до возврата запретить повторное чтение blob |

Для подготовки тёплого Cache использовать [пример работы с Cache](../../backend/tests/spatial_pack/test_pinned_manifest_reader.py#L16) только для заполнения данных вне тестируемой ноды. Источник `verified` — завершённая cold-команда для M с допуском Pack после CALL Artifacts. Требовать `verified.ref == address.ref == M`. В изолированном Cache из `Container.pack_manifest_cache_service()` сохранить через `create` запись `CacheEntry[bytes](key=address.key, value=verified.payload)`. Требовать `CacheAdmission.STORED`, затем `get(address.key)` с `CacheHit` и совпадающим ключом. При отказе или промахе остановить зависимый пример. Внутри Pack-ноды нет вызовов Cache.

Отрицательный пример — после получения адреса M опубликовать другую версию через `publish("b", 2)` до acquire нового запуска. Убедиться, что новый pin получил другой ref. Передать сохранённый адрес M без исправлений. Требовать отказ до физического чтения команды и без переключения ветки. Сохранить семантику `IDENTITY_MISMATCH` при отказе Pack. Форму ошибки Artifacts согласовать отдельно. Проверить смену head **после** acquire, когда живой pin продолжает указывать на M.

```mermaid
flowchart TD
    P["Fixture: настоящий plan + registry"] --> S["ExecutionState + cursor PRE_LLM"]
    S --> R["Coordinator.create: actual root"]
    R --> I["Original identity + typed Input"]
    M["Для storage и cached — готовый адрес M от Pack"] -.-> I
    H["Только для cached — CacheHit.entry для M"] -.-> I
    I --> C["SnapshotService.encode + CheckpointCodec + store.create"]
    C --> A["ExecutionPins.acquire(original PinIntent)"]
    A --> E["DAGEngine.resume: existing checkpoint"]
    E --> F["read_pack · исходный владелец pin"]
    F -->|"адрес или hit"| G["CALL Pack · без чтения blob"]
    F -.->|"cold после допуска"| V["CALL Artifacts · защищённое чтение"]
    V -->|"успешный возврат"| K["read_pack · проверка корреляции"]
    K -.->|"CALL"| P["Pack · допуск готовых bytes"]
    G --> D["Возврат результата или ошибки + drain"]
    P --> D
    V -->|"отказ без допуска Pack"| D
    D --> T["OwnedExecution.stop: committed intent"]
    T --> X["Recovery → confirm_closed → store.finalize"]
    X --> U["Отдельный cleanup matching finalized stop"]
    D --> B["Completed bytes: локальное потребление без нового storage read"]
```

**Тестовый lifecycle consumer:** предложен один `PackReadLifecycleBinding` в `backend/tests/spatial_pack/nodes/PackReadLifecycleBinding/binding.py`, реализующий существующий `LifecycleBinding[ReadPackOutput]`. Это test helper, не production facade или пустая нода. Constructor принимает existing `ExecutionPlan`, `PlanRevision`, `TaskType`; `compile(task_type: TaskType, pass_number: int) -> tuple[PlanRevision, ExecutionPlan]` возвращает только подготовленный локальный plan для выбранного task/pass 0, остальные случаи отклоняет. `consumer=NodeId("read_pack")`, `reads=(RequiredOutput(OutputRef(NodeId("read_pack"), ReadPackOutput)),)`, `response_type=ReadPackOutput`. `resolve(view: DAGReadView) -> ResolveResult[ReadPackOutput]` читает настоящий опубликованный root output; refusal остаётся внутри результата, не превращается в successful manifest bytes. `transition(view) -> TaskType | None` возвращает None: следующая domain operation не назначается. `async apply_effects(view) -> None` не выполняет writes: сценарий — read. DAGEngine получает типизированные existing LLM/runtime dependencies даже при отсутствии LLM-групп; None вместо обязательных портов и fake success nodes недопустимы.

**Restore disposition и проверки:**

- До нового IO требуется актуальная проверка полномочий исходного владельца. Child invocation ID не записывается в pin request. Проверить отказ при чужих store/execution/invocation/key/pin и при CLOSED.
- Восстановить checkpoint после завершённого CALL Artifacts до допуска Pack. Проверить соответствие сохранённого ответа исходному запросу, продолжение с нужного этапа и отсутствие второго IO. Подмена ответа и отказ Artifacts останавливают цепочку до вызова Pack. Проверить защиту при гонке с close и GC.
- Completed invocation/outcome и terminal execution replay используют сохранённые bytes/result без повторного reader/storage call и без reacquire. Это право потребить уже возвращённые materialized bytes внутри локального сценария, не восстановленная live pin authority и не доказательство Source closure/publication completion.
- Нормальное и ошибочное завершение должны подтвердить drain до close, persisted stop, CLOSED, finalize и отдельный cleanup. При сбое между acquire и первым CALL fixture обязана завершить existing recovery/stop, а не оставить hold; при отсутствующем/повреждённом session checkpoint recovery отклоняется до domain read.

#### Отмена и владелец сессии

1. Только для теста отмены использовать [Session из test_input_wait](../../backend/tests/dag_typing/invocations/test_input_wait.py#L51) через существующий `InteractionPort`. Передать `Session("a")` в `InvocationOptions.interaction` и до шага 5 записать `graph.interaction_owner = port.owner`. Источник owner — сам Session с `world_uid="world"`, `player_uid="player"`, `session_uid="a"`. Это идентичность тестового взаимодействия Engine. Для Pack остаются мир публикации `w1`, исходный root и его PinIntent. Этот тест не доказывает авторизацию игрока на доступ к миру. Обычные чтения без отмены используют `interaction=None`.
2. Следовать [проверке с двумя соединениями](../../backend/tests/dag_typing/invocations/test_input_wait.py#L363) к одному SQLite execution store. В первом запуске дождаться входа в guarded read после acquire. На время проверки удержать чтение до возврата результата. Со второго соединения вызвать `cancel_execution(execution_id)` с `Session("foreign")`. Ожидать `PermissionError` без изменения состояния отмены, stop intent и защиты pin. Отдельно проверить отказ при отсутствии порта. [ExecutionInteraction](../../backend/app/application/engine/runtime/invocations/interaction/executionInteraction.py#L35) проверяет наличие порта и равенство owner через `InputWaitCoordinator.check_owner`. Для этой операции не требуются WaitInput, bind или authorize пользовательского ответа.
3. Повторить отмену со второго соединения с `Session("a")`. Проверить сохранение cancellation и отзыв старого claim. Дождаться выхода из guard и завершения активной работы. [ExecutionRecovery](../../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py#L90) может сама продолжить recovery после конфликта владения. При перезапуске использовать тот же owner и `DAGEngine.resume`. Ожидать `Failed("execution cancelled")` с реальным pack_closer, подтверждённый CLOSED и finalized stop. Только затем вызвать `ExecutionPins.cleanup(stop_intent)`. Повторное восстановление возвращает терминальный отказ без чтения и acquire. Одного CancelledError или сохранённого признака отмены недостаточно для освобождения hold.

**Граница проверки 2026-12-12.** Два существующих теста `tests.spatial_pack.test_pinned_manifest_reader` прошли вне sandbox после ошибки создания временного файла в sandbox. Также прошли `InputWaitTests.test_cancel_active_execution_from_second_connection` и `test_owner_stops_failed_execution_after_cancellation`. Они проверяют отдельно Reader/Cache и отмену Engine. Совместный запуск LOCAL14 с реальными нодами, восстановлением и pack_closer ещё предстоит.

### O3: transport, удержание state и измеримая локальная приёмка

`InvocationCoordinator.encode` сохраняет **JSON**, проверяет immutable Input и JSON round-trip owning типов. Root и child имеют собственные input/output wire slots. Для записи pending хранит только operation. Для cold измерить также промежуточный ответ Artifacts и продолжение после согласования типов. CheckpointCodec сохраняет graph, lifecycle session добавляет catalog/result snapshot. В LOCAL14 нет transport по ссылке на PackPreparationState и нет основания обещать удержание только S₀/S₁ в памяти.

Для одного family CALL явно учитывать два input wire slots (parent и leaf), два terminal output slots, pending и session/checkpoint representation; это перечень сохраняемых мест, **не верхняя граница числа RAM-копий**. Encode/decode и запись checkpoint создают дополнительные представления. Последовательное выполнение ограничивает одновременно исполняемые leaf, но не удаляет уже сохранённые record inputs/results. workers — concurrency limit, invocation_limit — число invocation, не лимит bytes. Новую GC/state-normalization/cache/reference transport эту интеграцию вводить не требуется.

Применимый `manifest_max_bytes` ограничивает manifest IO, не preparation state, graph/session или decoded peak memory. У рассматриваемого пути не установлен отдельный числовой лимит сериализованного PackPreparationState; он не выдумывается в DAG. [Owning budget plan](pack-budget-enforcement.md) отделяет это от массовых benchmarks 1000/4000/16000, относящихся к будущему массовому implementation-срезу.

Локальный evidence roster для `test_pack_state_transport.py`:

| Проверка | Требуемое evidence / отказ |
|---|---|
| Все согласованные операции | Проверить для каждой операции Input → family CALL → leaf → публичный метод → Output/error → checkpoint → restore. Ровно один вызов метода за штатное выполнение leaf. Для cold проверить все передачи между семействами. Подготовительные запуски учитывать отдельно. Batch входит в проверку |
| State chain | На existing owning fixtures минимум три последовательных admitted состояния; каждый следующий Input получает предыдущий Output state. Две независимо изменённые копии S₀ не сливаются |
| Batch | Реальные valid batches из одной и двух различных entries; JSON сохраняет concrete owning типы и tuples. Никакой DAG-конверсии list→tuple или mirror DTO |
| Размеры | Для каждого выбранного размера записать bytes Input/Output, serialized graph/checkpoint/session, количество records и сохранённых input/output slots |
| Память и время | Измерить peak allocated memory и encode/CALL/checkpoint/restore duration на том же наборе; явно указать fixture cardinality и окружение. Не выводить world-scale budget из малого примера |
| Отказы | Owning отказ/агрегация целиком проходят adapter/restore; negative input не вызывает следующий domain transition. Transport failure не вызывает leaf и не теряет исходную причину |

Эти малые размеры — состав тестов, не продуктовые лимиты. Пока измерений нет, resource evidence OPEN. Если требуемый deployment profile не имеет утверждённого state budget, его capacity readiness остаётся отдельно OPEN; это не запрещает локальные single writes и не объявляет массовую интеграцию принятой.

### Владельцы исправлений и оставшиеся gates

| Пункт ревью | Кто исправляет | Текущий статус |
|---|---|---|
| F1 batch JSON, F3 JsonFieldError | Pack 2 | Исправлены. Независимый ревьювер повторил 15 тестов batch успешно. [Матрица Pack](pack-local-responsibility-matrix.md#L239) отделяет результат от полной приёмки кода |
| F2 | Engine | Пользователь подтвердил закрытие. В [payload](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L75) сохранён тип результата, [live](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L285) инициализирован до try. Pyright по backend/tests/dag_typing/typing/pyrightconfig.json дал 0 диагностик |
| O1 | Pack DAG | Указаны источники address и entry до checkpoint, конкретный порт и проверки отмены. Дополнения ожидают сверки. Владение pin исходным root предложено для теста |
| O2 | Pack DAG | Повторное ревью закрыло документальное замечание по регистрации, фабрикам и фазе. Согласование контрактов и проверка реализации остаются |
| O3 | Pack DAG | Повторное ревью закрыло документальное замечание по ресурсам. Измерений пока нет |
| O4 | Pack DAG и Pack 2 | Состав 3/11 отделён от исторического 5/25. Pack 2 обновил статусы F1/F3 и ссылку на полный lifecycle в матрице |

Строки O1–O4 выше описывают исходное ревью. Для чтения требуется согласование новой [карты](#pack-read-boundary), включая проверку до IO, pin lifetime, ошибки, продолжение, регистрацию и тесты после restore. Локальные результаты UUID, Time/Lifecycle mixed, Snapshot/H3 и Artifacts сохраняются. Реализация и приёмка Pack integration этим документом не разрешены.
