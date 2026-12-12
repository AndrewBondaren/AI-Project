# Pack DAG — семейства, ноды и публичные методы

## Статус и граница — 2026-12-12

Пользователь согласовал представленную схему локального Pack-ядра и поручил сохранить диаграммы со ссылками из плана и ТЗ. Основание: обсуждение в чате Pack DAG integration `01a26ac8-dab6-7b50-ab55-c6a83da93c7a`, ответ «Хорошо, сохрани эти диаграммы и оставь ссылкой в плане и тз».

Здесь зафиксировано сопоставление двух семейств и 14 operation-нод с существующими публичными методами Pack. Это согласование схемы, не полная приёмка implementation-плана, POJO, регистраций, lifecycle или разрешение писать код. Для каждой операции остаётся обязательной отдельная точная карточка Input/Output/Error, CALL/restore и готовности owning метода.

Источники: [план семейств](gen-dag-cache-pack-source-families.md), [ТЗ World Pack](../../docs/tz_world_pack_storage.md), [порядок Pack writes](pack-write-order-trace.md), [актуальные owning уточнения](pack-staging-owning-contract-delta.md).

## Обозначения

- **Engine CALL** связывает ноду семейства с operation-нодой через механизм Engine.
- **Public call** — один вызов публичного owning-метода внутри operation-ноды. Коробки методов справа не являются дополнительными DAG-нодами.
- Результат или ошибка возвращается через operation-ноду и завершённый CALL к ноде семейства.
- `read_pack` и `write_pack` не вызывают Pack напрямую. Вызов чужого `node.execute`, перенос доменных алгоритмов в DAG и прямой Pack → Source запрещены.

## Семейство чтения

Публичный владелец — существующий [PinnedManifestReader](../../backend/app/application/worldData/pack/read/pinnedManifestReader.py). Owning POJO — [pinnedManifest.py](../../backend/app/dataModel/worldPack/read/pinnedManifest.py).

```mermaid
flowchart LR
    subgraph DAG["DAG — семейство чтения"]
        R["read_pack"]
        R1["resolve_pack_manifest"]
        R2["read_verified_pack_manifest"]
        R3["admit_cached_pack_manifest"]

        R -->|"Engine CALL"| R1
        R -->|"Engine CALL"| R2
        R -->|"Engine CALL"| R3
    end

    subgraph PACK["Pack — PinnedManifestReader"]
        M1["resolve(ManifestPinRead)<br/>→ ManifestAddress или ManifestReadRefusal"]
        M2["read_verified(ManifestStorageRead)<br/>→ VerifiedManifestBytes или ManifestReadRefusal"]
        M3["admit_cached(ManifestCachedRead)<br/>→ VerifiedManifestBytes или ManifestReadRefusal"]
    end

    R1 -->|"Public call"| M1
    R2 -->|"Public call"| M2
    R3 -->|"Public call"| M3
```

| Нода | Ответственность |
|---|---|
| `read_pack` | Принять одну типизированную команду, вызвать соответствующую leaf через Engine CALL и вернуть результат. Minimal one-command profile предложен для согласования; `all` остаётся отдельным OPEN и не входит в LOCAL14. |
| `resolve_pack_manifest` | Передать `ManifestPinRead` в `resolve`; вернуть адрес manifest и cache key либо owning refusal. Содержимое manifest не читает. |
| `read_verified_pack_manifest` | Передать pin и адрес в `read_verified`; вернуть проверенные bytes либо refusal. Guard, физическое чтение и admission выполняет Pack. |
| `admit_cached_pack_manifest` | Передать pin, адрес и готовую cache entry в `admit_cached`; вернуть допущенные bytes либо refusal. Самостоятельно к Cache не обращается. |

Внутренний pipeline `resolve`: проверка запроса → manifest guard → адрес и cache key. Для `read_verified`: проверка запроса → guard → сверка адреса → чтение проверенных bytes → Pack admission. Для `admit_cached`: проверка запроса → guard → сверка адреса/cache entry/digest/размера → Pack admission. Эти стадии остаются внутри Pack и не становятся отдельными нодами.

Схема не задаёт обязательную последовательность `resolve → read_verified → admit_cached`. Cached и physical reads не являются двумя безусловными проверками. Автоматическая cache-ветка и её внешний caller здесь не назначаются.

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
- Наличие метода не доказывает готовность binding. UUID transport имеет отдельный scoped PASS и не переоткрывается. Batch JSON round-trip (F1) и expectation owning negative test (F3) переданы Pack 2. Exact POJO/registration/error mapping, pin identity/lifetime и restore требуют приёмки пакета. Сохранённый outcome не доказывает живой pin; child invocation не становится его владельцем автоматически.
- Генераторные callers и producer/consumer edges не назначены. `prepare`, `activate`, `release`, полный Source exchange и production cutover не входят в показанное ядро; будущие привязки требуют отдельных подтверждённых контрактов. Это не удаление соответствующих операций из owning Pack-плана.
- Подключение генератора не является условием приёмки независимой локальной интеграции. Исторические отозванные bindings из [первого Pack/Source маршрута](pack-source-first-route-review.md) этой записью не восстанавливаются.
- Код не создавался; runtime PASS, независимая приёмка и разрешение реализации данным документом не заявляются.

<a id="local14-review-corrections"></a>

## LOCAL14: исправление документальных пробелов независимого ревью

Основание — [отчёт 2026-12-12](pack-dag-local14-independent-review-2026-12-12.md) и поручение пользователя «То что у нас — нужно править. То что в ядре pack, нужно править в pack 2». [CURRENT LOCAL14 в плане](gen-dag-cache-pack-source-families.md#pack-local14-current) содержит exact roster 3/11, поля 35 POJO, 16 node classes, отдельный composition-класс, registration/factory signatures, phase и historical disposition. Здесь конкретизированы O1 и O3. Все новые декларации — предложение до решения пользователя; перечисленные проверки ещё не выполнены. Сам отчёт ревью не переписывается.

### O1: существующие механизмы локального lifecycle fixture

**Граница:** тестовая композиция через existing Engine API и реальные Pack/Artifacts/SQLite owners. Не production entrypoint и не новый публичный `PackReadExecutionBinding`. Отсутствующий public seam между `ExecutionAdmission.run` / `DAGEngine.run`, persistence исходного root и acquire до первого CALL остаётся **NONE / NOT IMPLEMENTED**, отдельной интеграционной задачей. Fixture не доказывает готовность этого seam и не меняет уже сохранённый admitted Input.

| Шаг fixture | Existing класс/метод и точные данные | Ответственность / критерий отказа |
|---|---|---|
| 1. Композиция | NodeRegistry, proposed Pack registrations/bindings, GraphCompiler; plan с invocation_root=`read_pack`, выбранные TaskType и PlanRevision | Реальные parent/leaf в PRE_LLM; три leaf доступны CALL, не обязательные roots. Ошибка регистрации/типов до Pack call |
| 2. Session state | `ExecutionState(execution_id, registry, plan_revision=revision, pass_number=0)`; `set_cursor(ExecutionCursor(task_type, PassStage.PRE_LLM))` | Quiescent state с настоящими catalog/metadata; snapshot без cursor/revision недопустим |
| 3. Исходный root | `InvocationCoordinator.create(plan, execution_id, revision, NodeId("read_pack"), limit, input=None, identity_required=False)` | Исходный invocation берётся из `coordinator.graph.root`, membership проверяется по actual record/execution/revision. ID root не угадывается из имени child |
| 4. Pin identity и input | `store.get_store_id()`, existing ExecutionId и actual root; caller фиксирует logical_read_key и pin_id один раз; pin_id через existing runtime_uid. Owning `ManifestPinRead`, затем нужный ManifestStorageRead/ManifestCachedRead и exact operation/family Input | Тот же набор identity входит в existing PinIntent и owning request. Объект запроса полностью сформирован **до первой persistence**, не исправляется после restore. Это предложенная root-owner policy только для local fixture |
| 5. Полный checkpoint | `InvocationCoordinator.encode(input, ReadPackInput)` в root record.input; graph.initial_task=task_type.value; graph.session=`ExecutionSnapshotService[Never]().encode(state, registry)`; `CheckpointCodec.encode(graph)`; `store.create(execution_id, blob)` | Metadata/current format/contract versions/attempt counters/cursor получаются existing snapshot capture, не ручным SessionFrame. Все поля заданы до create; проверяются read_header и decode. Setup state освобождается через existing release после capture, не используется как recovered live state |
| 6. Acquire до CALL | Bound real `ExecutionPins.acquire(PinIntent)` после существования checkpoint | Точный исходный owner; Pack сам проверяет hold/seal/manifest. Никаких новых receipt/token/context, DTO не служит доказательством acquire |
| 7. Запуск и восстановление | Existing `DAGEngine.resume(execution_id, ...)`, InvocationOptions с тем же store, identity_required=False, локально workers=1; real ExecutionPins как pack_closer | Resume существующего checkpoint → ExecutionRecovery/read_header → session decode → PassExecution → CALL. `DAGEngine.run` здесь не вызывается: второй root не создаётся. Голый run_invocation не считается полным lifecycle |
| 8. Durable завершение | Drain → OwnedExecution.stop → committed stop intent → ExecutionRecovery → confirm_closed(close/read_closed) → store.finalize | Leaf не закрывает pin; ошибку/unknown commit outcome нельзя выдавать за confirmed CLOSED/finalized |
| 9. Cleanup | Existing `ExecutionPins.cleanup` с соответствующими finalized stop/CLOSED | Отдельное действие fixture после завершения владельца, не finally у leaf и не cleanup до drain |

Основания: [InvocationCoordinator](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py), [ExecutionSnapshotService](../../backend/app/application/engine/runtime/dag/lifecycle/executionSnapshotService.py), [read_header](../../backend/app/application/engine/runtime/invocations/recovery/checkpointHeader.py), [ExecutionAdmission.resume](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py), [ExecutionPins](../../backend/app/db/repositories/sqlite/worldPack/executionPins.py). `ExecutionPins.acquire` проверяет существование checkpoint, но сам не доказывает принадлежность invocation graph; проверка actual root в шаге 3 обязательна.

```mermaid
flowchart TD
    P["Fixture: настоящий plan + registry"] --> S["ExecutionState + cursor PRE_LLM"]
    S --> R["Coordinator.create: actual root"]
    R --> I["Original identity + typed Input"]
    I --> C["SnapshotService.encode + CheckpointCodec + store.create"]
    C --> A["ExecutionPins.acquire(original PinIntent)"]
    A --> E["DAGEngine.resume: existing checkpoint"]
    E --> F["read_pack → Engine CALL → manifest leaf"]
    F --> G["PinnedManifestReader: guard original owner"]
    G --> D["Возврат materialized outcome + drain"]
    D --> T["OwnedExecution.stop: committed intent"]
    T --> X["Recovery → confirm_closed → store.finalize"]
    X --> U["Отдельный cleanup matching finalized stop"]
    D --> B["Completed bytes: локальное потребление без нового storage read"]
```

**Тестовый lifecycle consumer:** предложен один `PackReadLifecycleBinding` в `backend/tests/spatial_pack/nodes/PackReadLifecycleBinding/binding.py`, реализующий существующий `LifecycleBinding[ReadPackOutput]`. Это test helper, не production facade или пустая нода. Constructor принимает existing `ExecutionPlan`, `PlanRevision`, `TaskType`; `compile(task_type: TaskType, pass_number: int) -> tuple[PlanRevision, ExecutionPlan]` возвращает только подготовленный локальный plan для выбранного task/pass 0, остальные случаи отклоняет. `consumer=NodeId("read_pack")`, `reads=(RequiredOutput(OutputRef(NodeId("read_pack"), ReadPackOutput)),)`, `response_type=ReadPackOutput`. `resolve(view: DAGReadView) -> ResolveResult[ReadPackOutput]` читает настоящий опубликованный root output; refusal остаётся внутри результата, не превращается в successful manifest bytes. `transition(view) -> TaskType | None` возвращает None: следующая domain operation не назначается. `async apply_effects(view) -> None` не выполняет writes: сценарий — read. DAGEngine получает типизированные existing LLM/runtime dependencies даже при отсутствии LLM-групп; None вместо обязательных портов и fake success nodes недопустимы.

**Restore disposition и проверки:**

- Pending leaf проходит новый owning guard с исходным root identity; child invocation ID не записывается в pin request. Проверить отдельный отказ при чужих store/execution/invocation/key/pin и при CLOSED.
- Completed invocation/outcome и terminal execution replay используют сохранённые bytes/result без повторного reader/storage call и без reacquire. Это право потребить уже возвращённые materialized bytes внутри локального сценария, не восстановленная live pin authority и не доказательство Source closure/publication completion.
- Нормальное и ошибочное завершение должны подтвердить drain до close, persisted stop, CLOSED, finalize и отдельный cleanup. При сбое между acquire и первым CALL fixture обязана завершить existing recovery/stop, а не оставить hold; при отсутствующем/повреждённом session checkpoint recovery отклоняется до domain read.
- Cancellation проверяется отдельной веткой. Для `DAGEngine.cancel_execution` нужен existing authenticated InteractionPort: fixture передаёт корректный port в InvocationOptions и сохраняет его interaction_owner до первого store.create. Отмена invocation, stop intent и finalized execution различны. После cancel дождаться завершения активного task; existing recovery/resume обрабатывает cancellation checkpoint и durable stop/close/finalize. Один пойманный CancelledError или save_cancelled не разрешает cleanup. Подтвердить, что guard завершён до release hold; не менять cleanup semantics ради теста.
- InteractionPort в cancellation fixture использует existing owner/bind/authorize contract, не новый Pack identity. Конкретный existing test port выбрать по соответствию authenticated owner; отсутствие такого порта — отдельный setup gate, не разрешение подменить его безусловным authorize. В базовом read сценарии interaction=None допустим, cancellation API без port не вызывается.

Сценарий O1 теперь задан через existing entry и полный session snapshot. Его compile/runtime evidence остаётся OPEN до отдельного разрешения реализации и проверки; прежние manifest tests с tempfile setup error не засчитываются как PASS.

### O3: transport, удержание state и измеримая локальная приёмка

`InvocationCoordinator.encode` сохраняет **JSON**, проверяет immutable Input и JSON round-trip owning типов. Root и child имеют собственные input/output wire slots; parent pending хранит только operation. CheckpointCodec сохраняет graph, lifecycle session добавляет catalog/result snapshot. В LOCAL14 нет transport по ссылке на PackPreparationState и нет основания обещать удержание только S₀/S₁ в памяти.

Для одного family CALL явно учитывать два input wire slots (parent и leaf), два terminal output slots, pending и session/checkpoint representation; это перечень сохраняемых мест, **не верхняя граница числа RAM-копий**. Encode/decode и запись checkpoint создают дополнительные представления. Последовательное выполнение ограничивает одновременно исполняемые leaf, но не удаляет уже сохранённые record inputs/results. workers — concurrency limit, invocation_limit — число invocation, не лимит bytes. Новую GC/state-normalization/cache/reference transport эту интеграцию вводить не требуется.

Применимый `manifest_max_bytes` ограничивает manifest IO, не preparation state, graph/session или decoded peak memory. У рассматриваемого пути не установлен отдельный числовой лимит сериализованного PackPreparationState; он не выдумывается в DAG. [Owning budget plan](pack-budget-enforcement.md) отделяет это от массовых benchmarks 1000/4000/16000, относящихся к будущему массовому implementation-срезу.

Локальный evidence roster для `test_pack_state_transport.py`:

| Проверка | Требуемое evidence / отказ |
|---|---|
| Все 14 операций | Valid owning fixture проходит exact Input → family CALL → leaf → actual method → Output/error → checkpoint → restore; счётчик public вызова равен одному. Batch сохраняется в roster после owning F1 fix |
| State chain | На existing owning fixtures минимум три последовательных admitted состояния; каждый следующий Input получает предыдущий Output state. Две независимо изменённые копии S₀ не сливаются |
| Batch | Реальные valid batches из одной и двух различных entries; JSON сохраняет concrete owning типы и tuples. Никакой DAG-конверсии list→tuple или mirror DTO |
| Размеры | Для каждого выбранного размера записать bytes Input/Output, serialized graph/checkpoint/session, количество records и сохранённых input/output slots |
| Память и время | Измерить peak allocated memory и encode/CALL/checkpoint/restore duration на том же наборе; явно указать fixture cardinality и окружение. Не выводить world-scale budget из малого примера |
| Отказы | Owning отказ/агрегация целиком проходят adapter/restore; negative input не вызывает следующий domain transition. Transport failure не вызывает leaf и не теряет исходную причину |

Эти малые размеры — состав тестов, не продуктовые лимиты. Пока измерений нет, resource evidence OPEN. Если требуемый deployment profile не имеет утверждённого state budget, его capacity readiness остаётся отдельно OPEN; это не запрещает локальные single writes и не объявляет массовую интеграцию принятой.

### Владельцы исправлений и оставшиеся gates

| Пункт ревью | Кто исправляет | Текущий статус |
|---|---|---|
| F1 batch JSON, F3 JsonFieldError assertion | Pack 2 | Передано owning исправление; DAG не меняет admission/диагностику под transport |
| F2 static error type erasure | Координатор и владелец Engine | Existing DAG-TYPING-ERROR-01/LIVE-01, без дублирования. Четыре diagnostics связаны с payload generic; пятая live — analyzer OPEN. Runtime утрата error/утечка не доказаны |
| O1 | Pack DAG | Предложен полный existing session/resume setup; fixture execution и root-owner policy ещё требуют проверки/согласования |
| O2 | Pack DAG | Exact registrations/factories/phase/composition описаны в CURRENT плана; freeze и typing будущих declarations OPEN |
| O3 | Pack DAG совместно с owning budget scope | Retention/limits/evidence roster описаны; замеров и runtime PASS нет |
| O4 | Pack DAG | CURRENT 3/11 отделён от historical 5/25 и One/All; прошлые API не удалены |

Дальнейший freeze требует решения пользователя по one-command exact пакету и local root-owner policy, затем закрытия применимых technical gates и независимой проверки. Исправление документации — не code-go. UUID, Time/Lifecycle mixed, Snapshot/H3 и Artifacts локальные PASS не переоткрываются и не выдаются за Pack integration PASS.
