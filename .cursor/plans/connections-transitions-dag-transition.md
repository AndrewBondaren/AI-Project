# Connections / Transitions: план перехода на DAG-контракты

> **Граница от 2026-12-14.** Применяется [единый домен Locations](../../docs/tz_locations.md#граница-домена-locations). Для локальных вычислений поселения действует внутренняя граница. Внешние потребители и самостоятельные операции рассматриваются отдельно. Ниже предложения о разделении этих подсистем на домены или обязательных CALL только из-за смены модуля сняты. В DAG выносить выбор и запуск самостоятельных операций и междоменные связи. Локальные вычисления сохранять внутри операции. Условия публичного CRUD и линейности OpenPipeline обязательны.

Дата: 2026-12-12. Статус: **предметный план подготовки и миграции, OPEN для приёмки реализации**. AS-IS ниже проверен по рабочему дереву; proposed не означает accepted. Единственное изменение текущего задания — этот документ. Runtime, NodeId, чужие планы, общая карта, ТЗ и SQL не меняются.

## 1. Источники и границы

- SoT: [Transitions](../../docs/tz_location_transitions.md), [Connections](../../docs/tz_structure_connections.md), [Settlement outdoor C17/C19/C20/C23/C24](../../docs/tz_settlement_outdoor.md).
- Сохранить решения [location-transitions-done](location-transitions-done.md): общий Transition, конечная геометрия перед identity, SQL наружных и pack внутренних переходов; portal migration, surface search, wallOpening и regenerate reconciliation отложены. Этот план не открывает их заново.
- Оркестрация: [общая ответственность T0–T5](generator-dag-transition-responsibilities.md), [GEN-DAG-1](gen-dag-1-post-geo-ws.md), [реестр зависимостей нод](gen-dag-node-dependency.md), [граф планов](world-generation-plan-dependency-graph.md). Их OPEN не закрываются этим документом.
- Приёмка: [DAG](../rules/dag-generator-interface.mdc), [review checklist](../rules/review-checklist.mdc), [review process](../rules/review-split.mdc), [координация](../rules/interdomain-contract-coordination.mdc).

Connections здесь — данные графа и их публичная граница, а не новый генератор дорог. Transitions — агрегат перехода, validation/storage classification и CRUD. Road владеет построением дорожного графа; Structures — геометрией проходов и внутренних лестниц; Settlement/Area — размещением, воротами и extraction; Persist/Pack/Snapshot — согласованными effects. Общие helpers рассматриваются отдельно без переноса в этом срезе.

Все новые междоменные решения проходят координатора `Between Domain Operations 2`, thread `01a274cc-2d98-7ea0-8f8e-22009c75334b`, затем пользователя. По текущему поручению рассылка запрещена: пакет §7 передаётся через пользователя. Ни именование нод, ни приёмка границы здесь не выполняются.

## 2. Проверенный AS-IS и disposition

Полные пути с `api/`, `db/`, `dataModel/`, `core/`, `application/` относительны `backend/app/`. Сокращения: `worldData/` и `worldBundle/` относительны `backend/app/application/`; `settlementOutdoor/`, `generators/`, `persist/` относительны `backend/app/application/worldData/`. Это текущие вызовы, а не разрешённые target routes.

| Цепочка / файлы и символы | Факт и effects | Решение плана |
|---|---|---|
| `api/routes/connections.py::{list_connection_nodes,list_connection_edges,list_connections}` → container → `IConnectionNodeRepository.get_by_world` / `IConnectionEdgeRepository.get_by_world` | HTTP читает SQL напрямую; выдаёт `asdict` | Перевести transport на принятый DAG read после готовности owning контракта. URL/payload сохранять; прямой SQL путь удалить при cutover |
| `application/worldBundle/connectionGraphService.py::ConnectionGraphService` → repositories; `worldBundle/entity/sections.py` и `worldBundle/registry.py` → этот сервис | get/export/import nodes/edges; import через `import_list` callback и `prepare_import_row`, `ImportResult`; edge import удаляет draft `location_uid` | Bundle wire остаётся у Bundle. Смешанную import/read последовательность передать owning DAG-плану; callback не выдавать за target public operation. Helpers не переносить |
| `worldData/persist/connectionPersistService.py::persist_graph` → nodes.upsert_bulk → edges.upsert_bulk → edge_cells.upsert_bulk при непустом списке | Три SQL write, собственной общей транзакции у сервиса нет; возвращает счётчики | Графовой persistence обязанностью распоряжается Persist совместно с владельцем графа; не создавать второго writer. Не объявлять метод атомарным вне внешней tx |
| `worldData/persist/settlementPersistService.py::persist/persist_outdoor` | Читает cells/children/city edges для skip; `sorted(scopes,key=str)` выбирает map cells / граф city / граф district / buildings; вызывает генераторные collectors и сервисы | Смешанное ветвление вынести в DAG-план Persist/Settlement. Сохранить условия skip и фактический sorted-порядок; не завернуть старый persist целиком в leaf |
| `settlementOutdoor/settlementOutdoorTopologyJob.py::plan_one` → locations/nodes reads → footprint terrain → `plan_slots_and_city_graph` → `extract_topology` → `persist_topology` | C23 generation и SQL соединены одним job | DAG получает готовые входы через owners, вызывает атомарную Settlement operation, затем согласованный write. Внутренний planner остаётся Settlement |
| `settlementOutdoor/settlementOutdoorPackingJob.py::run_queue/materialize_district` → terrain/snapshot/graph reads → `generate_layout` → `extract_settlement` → SQL → pack completion/invalidation | Смешанный C11/C24 pipeline; не только Transitions | Передать whole-workflow декомпозицию Settlement/DAG/Pack/Persist. Не переставлять encode/SQL/publish; отдельный переход lifecycle описан §5 |
| `settlementOutdoor/settlementOutdoorExtract.py::{extract_topology,extract_settlement}` → `project_settlement_transitions` → `validate_transitions` → `partition_transitions` → `BuildingInteriorTransitionsWire` | Чистая projection; duplicate UID, scope и MAIN_ENTRANCE checks; не выполняет I/O | Сохранить локальное вычисление. Решение об owning boundary projection принять в T1; сам факт импорта функции не требует отдельной ноды |
| `settlementOutdoor/settlementOutdoorSqlPersist.py::{persist,persist_topology}` | Одна tx: district payload merge → locations → levels (только persist) → graph → transitions. `_persist_transitions`: existing UID сохранить, missing собрать и bulk upsert | Не дробить tx на независимые DAG SQL commits. Согласовать staged/domain write и общий commit с Persist/Snapshot; текущий no-overwrite сохранить |
| `worldData/transitions/transitionReadService.py::for_level/entries_of` → SQL service → `WorldPackReader.read_building_interior_transitions` → validation → `_merge` → дополнительный SQL read по packed UID | Pack routing explicit; SQL выигрывает; обновлённый SQL aggregate может перестать соответствовать запросу, поэтому финальная фильтрация после merge | Смешанные Pack/SQL read вынести в DAG orchestration; pure merge/filter остаются у Transitions. Нельзя потерять дополнительные SQL lookup при split |
| `worldData/transitions/transitionService.py` → `db/repositories/sqlite/transitionRepository.py` | CRUD одного агрегата; repository revalidate → rows+две sides; savepoint внутри внешней tx, иначе собственная tx | Сохранить aggregate writer и projection. Подготовить типизированный публичный контракт без нового error framework; runtime write lifecycle согласовать отдельно |
| `generators/structure/physicalTransition.py::{physical_transition,level_endpoint,transform_transition}` ← passages entry/doorway/archway, staircase builder/surfaceCorridor/staircaseTunnelOrchestrator | Строит endpoints/Transition с предварительным UID; transform_transition пересчитывает UID при преобразовании endpoints; без I/O | Оставить в Structures как внутренний алгоритм; нет отдельного Transition generator/pipeline/node |
| `generators/assemblers/settlementAssembler/planner/topologyPlan.py`, `layoutCells.py`, `areaAssembler/planner/areaBarriers.py` → `transitionIdentity.transition_uid` | Ворота и перенос окончательных endpoints; детерминированный UID | Сохранить производителей и shared identity; не remint в SQL/Pack/DAG |
| `generators/road/connectionPolicy.py`, `persist/connectionUids.py`, `settlementOutdoor/settlementOutdoorUids.py`; hydrology `riverConnectionEmit.py`, `load/loadConnectionGraph.py` | Общие policy/identity и отдельный производитель/потребитель графа | Внести в closure проверки границ; не присваивать Road/Water Connections-домену. Общие helpers — отдельное рассмотрение без правок |

Найденные цепочки достаточны для перечисленных швов, но не доказывают полноту всех engine/chat/background callers. Полная closure — обязательный выход S0; не объявлять её выполненной по одному `rg`.

## 3. Ответственность классов и внутренних операций

Каждая строка задаёт проверяемое сохранение обязанности; внешний класс упомянут как зависимость, а не как переданный этому плану файл реализации.

| Класс / операция | Допустимые зависимости, ответственность и эффекты | Критерий выхода / основание отказа |
|---|---|---|
| `TransitionService` | Один owning aggregate CRUD через `ITransitionRepository`, registry для entry query; сейчас SQL effects | CRUD сохраняет обе sides и world binding. Отказ при вызове Pack/генератора/чужого домена |
| `ITransitionRepository`, `SqliteTransitionRepository` | SQL adapter одного агрегата, reference context, mapper/bulkSql/Database; atomic write | Ошибка второй side откатывает aggregate, чужой world не переназначается; отказ при частичной записи или скрытом regenerate |
| `TransitionRepositoryContext` | world_uid, registry, levels/locations/nodes maps от caller; не загрузчик | Нет скрытых reads; foreign/missing refs отклоняются; raw mutable maps не объявлять готовым immutable public DTO |
| `TransitionReadService`, `BuildingTransitionPackBinding` | AS-IS объединение SQL/Pack; binding: settlement_uid/building_uid/level_uids/owner_location_uids | Target pure merge не вызывает Pack/SQL; routing/дополнительные lookup orchestration через DAG. Отказ при сохранении скрытого `_building` I/O за новым фасадом |
| `TransitionValidationError`, `validate_transitions` | Проверка aggregate/registry/reference/world/z; сейчас ValueError carrier, fail-fast | Сохранить semantic checks; не превращать unknown в None. Target concrete field/relation errors и aggregation ещё OPEN |
| `BuildingTransitionScope`, `TransitionPartition`, `partition_transitions` | Явные building_uid/level_uids/transition_uids → sql tuple и building map; pure classification | Runtime/directional/non-interior идут SQL; нет inference parent/owner, нет writers; nested dict не считать deeply immutable |
| `SettlementTransitionProjection`, `project_settlement_transitions` | Pure validation/scopes/MAIN_ENTRANCE + SQL list/Pack blocks | Ровно один перенос данных без remint; missing main/duplicate scope/UID отклоняются до effects; размещение public boundary OPEN |
| `ConnectionPersistService`, `ConnectionPersistResult` | Графовые rows → repository bulk → три ImportResult; не строит roads | nodes до edges до cells; ошибка не маскируется failed=0. Atomicity/error contract требует T1, нет самостоятельного cross-domain scheduler |
| `ConnectionGraphService` | Bundle import/export + graph SQL access в AS-IS | Сохранить wire clean/мир; target public typed graph boundary не равна `list[dict]`; никаких генераторов в import |
| `SettlementPersistService`, `SettlementPersistResult` | AS-IS mixed scope workflow и отчёт; target orchestration уйдёт владельцу DAG | Проверить skip/sequence/счётчики; отказ при переносе ветвящегося сервиса целиком в leaf |
| `SettlementOutdoorSqlPersist`, `ExtractedSettlement`, `ExtractedTopology` | AS-IS extraction carriers и единая SQL tx; generator internals не public DAG input | После разделения сохраняется transaction envelope; отказ при per-domain частичных commit или утечке DistrictSlot/SettlementLayout наружу |
| `SettlementOutdoorTopologyJob`, `SettlementOutdoorPackingJob`, `DistrictPackContext` | AS-IS mixed jobs/context; только evidence соседнего workflow | Их публичность и все вложенные классы принимает Settlement-план. Отказ в интеграции до полной карты классов этого владельца |
| `WorldPackReader`, `BuildingShellWire`, `BuildingInteriorTransitionsWire` | Pack owning read/codec; transitions block, world/level binding | Round-trip сохраняет Transition; reader не materialize missing. Public read/version/error contract предъявляет Pack |
| `ConnectionNode`, `ConnectionEdge`, `ConnectionEdgeCell` и соответствующие `I*Repository` / SQLite adapters | Графовые DB rows и storage, не геометрический planner | Нельзя выдать DB модель за утверждённый dataModel public contract. В S1 проверить каждый adapter и ссылочную целостность, отсутствие overlap с Road DTO |

`transition_uid`, `_endpoint`, `_location`, physical helpers, road policy и projection — внутренние функции без собственной исполнительной роли. Их циклы/условия вычисляют результат; выбор следующей самостоятельной операции принадлежит DAG. Для сохранения helper проверить отсутствие I/O/callback dispatch и то, что вызывающая публичная граница принадлежит владельцу вычисления.

## 4. Input → Output / Error и reuse

### 4.1 Существующие сигнатуры, не целевой freeze

- `TransitionService.create(transition: Transition) -> Transition`, `read(uid: str) -> Transition | None`, `update(uid: str, patch: Mapping[str, Any]) -> Transition`, `delete(uid: str) -> bool` — async. `entries_of(world_uid, location_uid)`, `for_level(world_uid, level_uid)`, `for_node(world_uid,node_uid)` возвращают `list[Transition]`.
- `TransitionReadService.for_level(world_uid: str, level_uid: str) -> list[Transition]`, `entries_of(world_uid: str, location_uid: str) -> list[Transition]` — async; binding/context переданы constructor. Typed query/result/error ещё не заморожены.
- `ConnectionPersistService.persist_graph(nodes: list[ConnectionNode], edges: list[ConnectionEdge], edge_cells: list[ConnectionEdgeCell] | None = None) -> ConnectionPersistResult` — async; downstream repositories возвращают counts.
- `ConnectionGraphService.get_nodes/get_edges(world_uid: str)` → соответствующие typed DB lists; export → `list[dict]`, import `(world_uid: str, data: list[dict]) -> ImportResult` — async. Это Bundle wire, не целевой DAG контракт.
- `validate_transitions(world_uid: str, transitions: Sequence[Transition], *, levels: Mapping[str, LocationLevel], locations: Mapping[str, NamedLocation], nodes: Mapping[str, ConnectionNode], registry: WorldTransitionTypeRegistry) -> None`.
- `partition_transitions(transitions: Sequence[Transition], *, building_scopes: Sequence[BuildingTransitionScope], registry: WorldTransitionTypeRegistry) -> TransitionPartition`.
- `project_settlement_transitions(world_uid: str, transitions: Sequence[Transition], *, levels: Mapping[str,LocationLevel], locations: Mapping[str,NamedLocation], nodes: Mapping[str,ConnectionNode], building_scopes: Sequence[BuildingTransitionScope], registry: WorldTransitionTypeRegistry) -> SettlementTransitionProjection`.

AS-IS errors: reference validation — `TransitionValidationError(ValueError)`; projection/partition/world binding — `ValueError`; POJO admission — Pydantic validation; update absent — `KeyError`; SQL conflict/storage exceptions распространяются. `read=None` и `delete=False` не являются storage failure. Самостоятельных accepted Input/Output/Error из dataModel для graph CRUD и transition queries/update пока не предъявлено. **S1 блокирует реализацию до exact signatures**, не подставляет выдуманные DTO/методы/ноды.

### 4.2 POJO и отсутствие дублей

| Owning модель / модуль | Семантика / поля и reuse |
|---|---|
| `dataModel/locations/transitions/transition.py::Transition` | transition_uid/world_uid/type, source/destination, обе sides, origin, bidirectionality/activity/access, type_params и presentation metadata; единый aggregate для generator/SQL/Pack, не копировать в DAG |
| `transitionEndpoint.py::TransitionEndpoint` | space, level_uid, host_location_uid, node_uid, x/y/z; host ≠ owner ≠ semantic parent. `EndpointIdentityGeometry`, `TransitionSpace`, `EndpointGeometryKind` — identity/closed geometry, не новый навигационный домен |
| `transitionSide.py::TransitionSide`, `TransitionSideId` | owner, discovery/accessibility, difficulty/guard overrides, display_name; две стороны не отдельные public CRUD entities |
| `transitionParams.py` concrete Physical/Gate/Staircase params, `transitionType.py`, `transitionOrigin.py` | Варианты и origin reuse из владельца; не новый role enum и не автоматически расширяемые portal destinations |
| `worldTransitionTypeRegistry.py`, `transitionTypeEntry.py`; `connections/connectionType/worldConnectionTypeRegistry.py`, `connectionTypeEntry.py` | World registries разных сущностей; Transition type не равен дорожному connection_type. Registry CRUD — отдельно от graph/aggregate CRUD |
| `db/models/connectionNode.py`, `connectionEdge.py`, `connectionEdgeCell.py` | node identity/xyz/type/graph_level/world/location/portal fields; edge identity/endpoints/type/level/world + дорожные атрибуты; cell edge_uid/xyz/seq. DB persistence representation; не клонировать целиком в новый DTO без сравнения Road/World contracts |
| `db/models/transition.py`, `transitionSide.py`, `transitionProjection.py` | SQL проекция aggregate и side rows, не второе доменное Transition; round-trip обязан сохранять значения |
| `dataModel/worldPack/wire/settlementStructureWire.py` | Pack block/world/levels/transitions; wire projection того же aggregate, не альтернативная семантика |

Полный field-by-field audit всех registry entries, params, DB rows, planned DTO и error POJO — выход S1, сейчас OPEN. Frozen Transition содержит вложенные списки; immutable snapshot гарантия не доказана frozen alone. Не копировать payload для маскировки mutable контракта.

Новые field issues должны иметь concrete owning `FieldPathError`, relation issues — собственный typed relation payload, schema issues не выдавать за value path. Переиспользовать `ValidatorAggregationHelper` и `FieldRef`/`bind_field`; новый универсальный collector запрещён. Stable independent issue aggregation и перенос cause в принятый carrier проверяются до эффектов. Форма error migration не разрешает менять fallback, no-overwrite и условия продолжения batch. При обнаружении изменения fail-fast semantics — отдельное согласование, не молчаливая правка runtime.

### 4.3 CRUD matrix для S1

| Предмет | Create | Read | Update | Delete |
|---|---|---|---|---|
| Transition data | Service.create есть; typed error OPEN | read/queries есть; versioned read OPEN | Service.update есть; Any patch недопустим для target | Service.delete есть; lifecycle/tombstone и pack overlay OPEN |
| Connection data | persist/import upsert не доказывает публичный create | get_nodes/get_edges есть; нет accepted graph result/error | Отдельный public update/error OPEN | Отдельный public delete/error и refs policy OPEN |
| Transition settings/registry | Concrete public CRUD OPEN | registry передаётся context; owning World read binding OPEN | OPEN | OPEN |
| Connection settings/registry | Concrete public CRUD OPEN | Registry/settings ownership и public World/Road read OPEN | OPEN | OPEN |

Для каждого OPEN владелец обязан предъявить dataModel Input/Result/Error, класс/модуль/полную сигнатуру, identity/version/lifetime и consumers. Не вводить фиктивный сервис настроек, если владелец уже World; согласовать reuse через координатора. Нет утверждённого исключения из полного CRUD — нет приёмки домена целиком.

### 4.4 Пооперационный реестр CRUD и настоящий владелец настроек

Уточнение пользователя 2026-12-12. Все сигнатуры ниже — AS-IS, async; они не замещают target named Input/Result/Error. База путей — `backend/app/`. Отсутствующий target class/module/signature/POJO явно OPEN до S1, а не назначен из предположений.

| Данные / операция | Конкретный существующий класс, модуль и сигнатура | Input / Result / Error и обязательный выход S1 |
|---|---|---|
| Transitions Create | `application/worldData/transitions/transitionService.py::TransitionService.create(self, transition: Transition) -> Transition` | Input/Result: `dataModel/locations/transitions/transition.py::Transition`; отдельные named request/result и concrete dataModel error OPEN; conflict/world mismatch не сводить к False |
| Transitions Read | Тот же класс: `read(self, uid: str) -> Transition | None` | Result тот же Transition; named query/found/absent/error POJO OPEN. Query methods перечислены §4.1; покрыть их вместе с SQL/Pack scope |
| Transitions Update | Тот же класс: `update(self, uid: str, patch: Mapping[str, Any]) -> Transition` | Result Transition; typed partial-update Input и dataModel error OPEN; сохранить missing/explicit null и запрет смены identity |
| Transitions Delete | Тот же класс: `delete(self, uid: str) -> bool` | Named Input/Result/Error OPEN; различить удалено/отсутствует/отказ/unknown, согласовать SQL/Pack deletion policy |
| Connections Create | `application/worldData/persist/connectionPersistService.py::ConnectionPersistService.persist_graph(self, nodes: list[ConnectionNode], edges: list[ConnectionEdge], edge_cells: list[ConnectionEdgeCell] | None = None) -> ConnectionPersistResult` — существующий upsert, **не public create** | Input DB rows, result application dataclass; concrete public create class/module/signature и все dataModel I/O/Error OPEN; reuse Persist writer, не создать дубль |
| Connections Read | `application/worldBundle/connectionGraphService.py::ConnectionGraphService.get_nodes(self, world_uid: str) -> list[ConnectionNode]`; `get_edges(self, world_uid: str) -> list[ConnectionEdge]` | Result DB rows; typed public graph query/result/error в dataModel OPEN; Bundle export list[dict] непригоден как target |
| Connections Update | Самостоятельный public update класса домена не найден; repository upsert не заменяет его | Concrete class/module/signature и named Input/Result/Error OPEN в S1; принять refs/version/conflict и сохранить границу Road |
| Connections Delete | Самостоятельный public delete класса домена не найден; SQLite adapters имеют delete_by_world | Concrete class/module/signature и named Input/Result/Error OPEN в S1; destructive scope и связанные transitions/cells требуют owning policy |

Настройки реально хранятся в `db/models/world.py::World.transition_type_registry/connection_type_registry`; транспорт записи сейчас — `application/worldData/registries/worldService.py::WorldService`. Семантикой реестров владеют соответствующие dataModel модули, сохранением world — World. Connections/Transitions потребляют готовые typed registries через DAG, не создают параллельный settings store. Дорожные `dataModel/roads/worldRoadSettings.py::WorldRoadSettings` — зависимость Road, не наши defaults; конкретный read/write port этого владельца остаётся S1 OPEN.

Обозначения POJO настроек: **TS** = `dataModel/locations/transitions/worldTransitionTypeRegistry.py::WorldTransitionTypeRegistry`; **CS** = `dataModel/connections/connectionType/worldConnectionTypeRegistry.py::WorldConnectionTypeRegistry`. TS/CS используются для admission и type lookup, но это ещё не request/result/error CRUD.

| Настройки / операция | Существующий World API (модуль/класс выше), роль TS/CS | Незакрытый target контракт / шаг |
|---|---|---|
| TS Create | `create(self, data: dict) -> World` создаёт весь World с registry; не отдельный registry create | Typed TS creation Input/Result/Error, public class/module/signature владельца OPEN → S1 World/координатор |
| TS Read | `get_by_id(self, world_uid: str) -> World`; registry slice нормализуется через jsonValidation | Named typed read Input/Result/Error с TS и revision OPEN → S1; не передавать raw World row как новый public snapshot |
| TS Update | `update(self, world_uid: str, data: dict) -> WorldUpdateResult` | Typed TS update Input/Result/Error, version и зависимые aggregate semantics OPEN → S1 |
| TS Delete | `delete(self, world_uid: str) -> None` удаляет **мир**, не TS | Registry delete/reset контракт OPEN → S1; World.delete не использовать для удаления настройки |
| CS Create | `create(self, data: dict) -> World`, CS в составе world | Typed CS creation Input/Result/Error, public class/module/signature OPEN → S1 World/координатор |
| CS Read | `get_by_id(self, world_uid: str) -> World`; нормализованный CS нужен графовому admission | Named typed read Input/Result/Error с CS/revision OPEN → S1 |
| CS Update | `update(self, world_uid: str, data: dict) -> WorldUpdateResult` | Typed CS update Input/Result/Error и политика использованных connection_type OPEN → S1 |
| CS Delete | `delete(self, world_uid: str) -> None` — удаление всего мира | CS delete/reset Input/Result/Error и public class/module/signature OPEN → S1; исключение себе не назначать |

AS-IS World result — `db/models/world.py::World`, update result — application `WorldUpdateResult` в worldService.py (world/warning/requires_force/map_cells_invalidated); errors — `application/worldData/errors.py::{WorldDataNotFoundError,WorldDataValidationError,...}`, validation/import errors и storage failures. Это не набор concrete CRUD POJO из dataModel. Существование общего World API не закрывает восемь строк registry CRUD. S1 запрашивает у World владельца точные публичные контракты, сопоставляет TS/CS поля с admission и передаёт координатору до приёмки. Новый универсальный CRUD с переключателем или четыре фиктивные обёртки не разрешаются.

## 5. Целевые маршруты и неизменный порядок

Target принцип: transport → engine DAG → публичная операция владельца → DAG → следующий владелец. Не domain→domain, не callback/worker facade, не branching domain pipeline. Внутренние линейные вычисления остаются за owning операцией, DAG не получает `DistrictSlot`, `SettlementLayout` или алгоритм размещения дверей.

### 5.1 Допуск открытого pipeline

Оставлять доменным pipeline разрешено только **одну линейную операцию с единым Input/Output/Error и критерием завершения**, публичную и вызываемую непосредственно из DAG. Даже внутридоменный выбор/запуск самостоятельных стадий и их lifecycle уходит в DAG. Алгоритмические условия/циклы внутри вычисления результата допустимы; hidden worker/callback dispatch — нет.

В текущем Connections/Transitions scope **открытый pipeline не объявлен**: CRUD services — публичные операции, identity/validation/partition/physical helpers — внутренние вычисления. Сохранять mixed `TransitionReadService` или `SettlementPersistService` целиком как pipeline запрещено. §2/§3 описывают split, не переименование старого orchestration.

Если S1 докажет необходимость открыть линейный pipeline, до приёмки обязательно вписать его точный target class, interface и Python module, каждый с добавленным суффиксом `OpenPipeline`; существующая часть `Pipeline` сохраняется. Также вписать полную сигнатуру единственной операции, именованные dataModel I/O/Error, DoD и прямой caller из DAG. Сейчас эти конкретные имена **OPEN, не проектируются ради helper**. Для внешних Settlement/Structures операций это выход owning плана, а не разрешение этому плану выдумать классы. Одного слова Pipeline в таблице недостаточно; неизвестная граница блокирует S2/S3.

Следующий порядок остаётся обязательным:

1. Согласно GEN и C23: light publication прежде full; full L0 прежде C23. Внутри C23 сохранить `plan_district_slots → plan_settlement_entries → plan_city_street_grid`. World roads начинаются от готовых settlement_gate после C23, не от центра pin и не ждут building packing.
2. Для detailed location сохранить L2 refine → применимый C11. C24 требует готовый census; отсутствие не запускает inline topology. Branch/queue/skip решает DAG по owning результатам, не новый Transition pipeline.
3. Structures/Settlement завершают placement/rotation/z → final endpoints и окончательный UID → extraction/validation → partition. Существующие промежуточные пересчёты UID внутри geometry transformations сохраняются: physical_transition вычисляет предварительный UID, transform_transition обновляет его. Extraction/SQL/Pack/DAG окончательный UID не пересчитывают. Validation и partition остаются одним локальным вычислением, не парой нод.
4. В AS-IS C19: encode tmp до SQL lock → locations/levels → graph nodes/edges → transitions → SQL commit → pack replace/manifest → invalidate. Сохранить aggregate no-overwrite и SQL-first merge. Target publication — staged artifacts/Pack до gameplay, typed patches через DAG→Snapshot после gameplay по общему GEN/Pack/Snapshot gate. Это согласуемая замена lifecycle, а не разрешение копировать C19 в новые ноды или переупорядочить локальные compute stages.
5. Split read: explicit world/query/binding → SQL selection и Pack owning read → необходимые SQL overrides для packed UID → Transitions pure merge → final filter. Допустимую параллельность первых reads можно принимать только после единого revision/pin contract; пока её не предполагаем. Pack missing/corrupt и SQL absent различать; delete/pack resurrection policy OPEN, не исправлять её попутно.

Retry: identity детерминированна, но это не доказательство idempotent publication. После SQL commit повтор pack не должен повторять generate. Cancellation между rows агрегата откатывает savepoint; outcome после commit требует owning recovery. Нужны operation identity, world scope, source/publication version и корреляция; текущий world_uid сам по себе их не заменяет. Нельзя автоматически retry unknown outcome или превращать ошибку в empty graph.

## 6. Исполнимые этапы

Идентификаторы S0–S5 — этапы работы, **не NodeId**. S0/S1 — документация, последующие этапы только после отдельной команды реализации. Никаких чужих файлов текущим заданием.

| Этап / вход | Работа, файлы будущего scope | Проверка и выход |
|---|---|---|
| S0: текущие источники | Достроить caller closure API/container/Bundle/generators/persist/bake/engine/chat/background по символам §2; проверить все methods и adapters, связать каждый с owning планом | Список caller→callee→effect/ветвление без неизвестных путей; сохранены accepted order и proposals. Незакрытые классы соседей — явный OPEN |
| S1: S0 + владельцы | В этом плане зафиксировать exact public signatures и POJO/error audit §3–4; сопоставить поля refs/world/registry/geometry/owners; согласовать read overlay/delete, graph CRUD, registry CRUD, write transaction/lifecycle | Координатор проверил всю цепочку и три запрета; пользователь принял точный scope. До этого S2 запрещён. Чужие планы уточняют их владельцы |
| S2: accepted S1 + разрешение | Owning Transitions: `worldData/transitions/transitionService.py`, validation/read/storagePolicy и принятые dataModel modules; DB adapter/projections только по разрешённой карте. Graph public port размещение выбирается в S1, без нового дубля ConnectionGraphService | Typed I/O/Error всей цепочки; characterization CRUD/partition/read/identity совпадает; validators не вызывают effects при refusal. Public operation не экспортирует internals |
| S3: S2 + готовые Persist/Road/Structures/Settlement/Pack ports | Владельцы разделяют jobs/read/persist §2; выдача готовых данных, pure merge и projection сохранены. Смешанные последовательности реализует DAG-план; здесь новые ноды не пишутся | Нет domain→domain calls, hidden callback executor и доменного branching scheduler; transaction/recovery и порядок §5 сохранены; полный handoff accepted |
| S4: S3 + GEN cutover + явное разрешение | Владельцы transport/container/Bundle заменяют callers на один accepted DAG route, удаляют обходящие вызовы одновременно; debug тот же путь | Все production/debug/background callers прошли trace; никакого legacy fallback. Отдельно data/settings CRUD и настройки World/Road |
| S5: S4 | Независимое ревью, обновление owning evidence; только согласованные legacy deletions по отдельной карте | Общий checklist PASS, все обязательные OPEN закрыты, пользовательская приёмка. До этого не объявлять runtime DAG-ready |

Параллельно допустимы документационные S0 по Road/Structures/Persist/Pack и подготовка characterization. После S1 независимые owning ports могут разрабатываться параллельно без общих файлов. Registry/model/SQL projection и shared helpers имеют одного согласованного writer. S3 ждёт применимые ports, S4 — целостный маршрут; параллельность подготовки не меняет runtime order.

### Проверки этапов (сервер не запускать)

Команды из `backend`; выполняются на будущем implementation срезе, **не заявлены выполненными этим документом**:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests/transitions -p 'test_transition_*.py'
.venv/Scripts/python.exe -B -m unittest tests.structure.test_structure_transitions tests.structure.test_room_connection
```

S0: `rg -n 'TransitionService|TransitionReadService|persist_graph|ConnectionGraphService|project_settlement_transitions|transition_uid' backend/app` + adaptive caller search; не ограничиваться production exports.

S2: existing `test_transition_crud/repository/contract/identity/schema/registry_wire/storage_policy/materialization/outdoor_persist/pack_roundtrip/read` покрывают стартовый baseline. Проверить missing world/level/node, coordinate mismatch, two-side rollback, update absent/identity change, custom registry type, duplicate scope/UID, directional/runtime SQL, interior Pack, SQL override перестал соответствовать query, no-overwrite regenerate. Не считать текущие tests доказательством новых bindings.

S2 typing: project Pyright по новым public contracts и всем затронутым callers/helpers; positive assert_type и negative exact diagnostics для чужого owner/key/result. Tests размещать в owning подпапках. Несколько independent field/relation issues — стабильный порядок, сохранение carrier, dependent effect не вызван. Address schema не заменить tuple примитивов; примеры A–D checklist применять по смыслу, не копировать их types.

S3/S4: trace успешной full→C23→road и L2→C11 цепочки; отказ до write; cancel до/после commit; pack failure после SQL; повтор без generate; API debug и Bundle не обходят DAG; SQL/Pack world/version mismatch. Контрольные counts/UID/geometry и сохранённое CRUD-состояние до/после сравнить. Точные test modules интеграции и команды должен дать owning DAG/Persist plan до допуска S3, сейчас OPEN.

## 7. Зависимости для общего графа и пакет координатору

| Ребро планов / gate | Требуемый выход владельца → наш вход / наш результат |
|---|---|
| `generator-dag-transition-responsibilities` T0/T1 → S1; S2/S3 → GEN-PORTS; GEN-CUTOVER → S4 | Принятые роли/маршруты/typed transport; ни один binding здесь не назначен |
| `location-transitions-done` → S0/S1 | Существующие POJO, policy и отложенный portal/reconcile scope; не повторять старую миграцию |
| [Road](road-dag-transition.md) R1 → S1/S3 | Готовые graph nodes/edges/cells, World/type/settings binding, отсутствие persist у producer; C23 gates → Road input; стык X1 ниже |
| [Structures](structure-dag-transition.md) S1 → S1/S3 | Final endpoints/Transition, explicit building scope и levels после размещения; common identity helper остаётся; X2 |
| [Settlement](settlement-dag-transition.md) S1 ↔ S1, затем его ports → S3 | C23/C11 public result, census/slots остаются internal; extraction ownership и MAIN_ENTRANCE гарантии; X4 |
| [Persist](persist-dag-transition.md) P1 → S1/S3 | Один writer/transaction envelope, no-overwrite policy, concrete graph and transition write/error; X5 |
| Pack / Snapshot / Source планы из `world-generation-plan-dependency-graph` → S1/S3/S4 | Pinned read/version/errors, staged artifact/patch handoff, commit/recovery/cancellation; текущий reader/SQL adapter не доказывает readiness |
| World owning registry CRUD → S1/S3 | `WorldTransitionTypeRegistry`, `WorldConnectionTypeRegistry` и явные reference snapshots → admission/projection; не читать чужие stores внутри домена |

Двусторонняя запись Settlement↔S1 означает совместное документальное согласование, **не циклическое runtime hard edge**. Общая карта требует фазового разложения: contract freeze соседей + S1 → implementation ports → integration. Не добавлять циклы взаимного ожидания реализации.

Запрос пользователю/координатору на следующую приёмку: уточнить у владельцев конкретные public методы и dataModel Input/Output/Error для graph CRUD, registry CRUD, reference reads, Pack read и единого write lifecycle; определить owning pure merge/projection boundary; принять порядок §5 и применимые revisions. До ответа зависимая интеграция OPEN. Это передаваемый пакет, не отправленная рассылка.

## 8. Статус проверки

Подтверждены чтением основные AS-IS швы §2, существующие сигнатуры §4 и отсутствие необходимости создавать домен из physical/identity helpers. Нового runtime/API/DTO этим документом не создано.

Приёмка реализации **не пройдена**: S0 full closure, S1 exact contracts/errors/POJO audit, соседние ports, междоменная координация и пользовательское решение OPEN. Наличие сохранённого плана не закрывает эти gates. Отдельное ревью выполняется по единому checklist, без отдельного файла отчёта и без права ревьювера самостоятельно менять междоменные решения.

Отдельное архитектурное ревью 2026-12-12: подтверждены scope, разделение AS-IS/proposed, mixed read/write швы и порядок encode → SQL → publish → invalidate. Исправлены два замечания: сохранение промежуточных пересчётов UID и однозначные базы сокращённых путей. Checklist: PASS для документального scope и проверенных швов; OPEN для полной caller/class closure, exact contracts/CRUD/типизации/errors, runtime/wire/recovery и интеграционных доказательств; N/A для размещения новых тестов (тесты не менялись). План пригоден для дальнейшей подготовки контрактов, но не принят к реализации. Markdown-ссылки проверены на существование файлов; runtime tests не запускались.

## 9. Пересечения ответственности

Адресная сверка 2026-12-12 по поручению пользователя. Строки кода ниже относятся к проверенному рабочему дереву и являются навигацией, а не зафиксированной ревизией. AS-IS — наблюдаемый вызов; рекомендация — предложение до совместного S1 и решения координатора/пользователя. Наличие общего POJO или helper само по себе не конфликт. Критерии [OpenPipeline](#51-допуск-открытого-pipeline) и [16 CRUD-позиций](#44-пооперационный-реестр-crud-и-настоящий-владелец-настроек) сохраняются; новых классов/нод здесь нет.

### X1. Road / District → Connections: окончательный граф

**Обычная зависимость данных; target public contract OPEN, конкурирующий writer не найден.** В [DistrictAssembler.assemble](../../backend/app/application/worldData/generators/assemblers/districtAssembler/districtAssembler.py#L152), строки 152, 176 и 289–290: `_plan_streets` получает Road graph, `add_alleys` дополняет его, затем nodes/edges попадают в DistrictLayout. Потребитель записи — [ConnectionPersistService.persist_graph](../../backend/app/application/worldData/persist/connectionPersistService.py#L41), строки 41–52. Road считает дорожную геометрию, District завершает граф после размещения; Connections/Persist сохраняют готовый результат, не запускают Road.

Сверены наш [§4.4](#44-пооперационный-реестр-crud-и-настоящий-владелец-настроек), [Road §4 producer→consumer и §4.2 CRUD](road-dag-transition.md#4-контракт-и-пакет-междоменного-согласования) (таблица непосредственно перед §4.1), [District §10](district-dag-transition.md#10-уточнение-восемь-crud-операций-и-настоящие-владельцы). Road прямо требует публиковать граф **после аллей**, не промежуточный frame, и не создаёт writer. Сверить Road R1 / District D1 / наш S1: какой prepared result фиксирует последнюю мутацию nodes/edges/roles/world/graph_level, кто проверяет revision/endpoints и когда результат становится неизменяемым. Это отсутствие принятого handoff, не доказанное дублирование Road и Connections.

### X2. Structures / Building / Area → Transitions: геометрия, перенос и identity

**Обычная зависимость от owning POJO и helper; публичная граница результата OPEN.** [physicalTransition.py](../../backend/app/application/worldData/generators/structure/physicalTransition.py#L12), функции `level_endpoint` (12), `physical_transition` (17), `transform_transition` (28–38), строят и преобразуют Transition, пересчитывая предварительный UID. [layoutCells.rebind_layout_to_building](../../backend/app/application/worldData/generators/assemblers/settlementAssembler/layoutCells.py#L31), строки 31–62, меняет ссылки и UID при final building binding. [transitionIdentity.transition_uid](../../backend/app/application/worldData/transitions/transitionIdentity.py#L9) считает identity по переданным endpoints; SQL не участвует. [extract_settlement](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorExtract.py#L244), строки 244–269, принимает уже окончательные building transitions.

Сверены наш [§5.1 и порядок п.3](#51-допуск-открытого-pipeline), [Structures §3](structure-dag-transition.md#3-внутренняя-последовательность-которую-требуется-сохранить), [Building §3.1](building-dag-transition.md#31-контрактный-пакет-b1), [Area §4](area-dag-transition.md#4-контрактный-пакет-a1-что-требуется-согласовать). Structures считает passages/geometry; Area/Settlement применяют placement/rebinding; Transitions владеет формой aggregate/identity правилом. Building не должен зеркалировать StructureLayout. Спор о том, передавать в Area Building result или непосредственно Structure result, уже отмечен в Building §5; этот план **не принимает сторону** и не создаёт второй Transition DTO. S1 совместно с этими владельцами должен зафиксировать единственного исполнителя каждого transform и final binding; shared helper оставить без правок, не создавать fake Transition pipeline.

### X3. Area / Barrier и Settlement → Transitions: фактические ворота

**Нормальный producer→aggregate стык, не общий владелец всех ворот.** [StructureAreaAssembler.assemble](../../backend/app/application/worldData/generators/assemblers/areaAssembler/structureAreaAssembler.py#L318), строки 318 и 431: строит barrier, завершает геометрию/threshold/z, затем вызывает [area_gate_transitions](../../backend/app/application/worldData/generators/assemblers/areaAssembler/planner/areaBarriers.py#L42), строки 42–54. Вход — фактические gate cells, выход — Transition/GateTransitionParams; запись отсутствует. Отдельно [settlement_gate_transitions](../../backend/app/application/worldData/generators/assemblers/settlementAssembler/planner/topologyPlan.py#L55), строки 55–71 и вызов 107, строит C23 gates по city nodes. Эти producers имеют разные scope, поэтому не являются дублями только из-за типа GATE.

Сверены наш [§2](#2-проверенный-as-is-и-disposition), [Area §3/§4.1](area-dag-transition.md#3-disposition-обязанности-классов-и-функций), [Barrier §2.1/§4](barrier-dag-transition.md#21-проверенная-вложенная-цепочка), [Settlement §2](settlement-dag-transition.md#2-проверенное-as-is-вызовы-данные-эффекты). Решение о наличии физического barrier и его клетках принимает Area/Settlement с Barrier helpers; Transition validation проверяет aggregate, не генерирует барьер. Рекомендация S1: сохранить порядок barrier → final z → gate aggregate и проверку отсутствующего barrier, согласовать scope/UID маппинг без выделения самостоятельной операции ради helper. Конфликт заявок на владение не найден.

### X4. Settlement extraction ↔ Transitions ↔ Pack: projection и validation

**Открытая классификация общей функции, не принятое право на прямой междоменный вызов.** [extract_topology/extract_settlement](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorExtract.py#L161), строки 174 и 317–327, вызывают [project_settlement_transitions](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorTransitions.py#L25). В последнем: строка 36 — reference validation; 37–57 — UID/scope/MAIN_ENTRANCE checks; 58 — [partition_transitions](../../backend/app/application/worldData/transitions/transitionStoragePolicy.py#L27); 61–65 — Pack wire construction. Входят Transition + world/levels/locations/nodes/registry/building scopes, выходят SQL aggregates и building pack blocks. I/O в этой функции нет.

Наш [§2/§3](#3-ответственность-классов-и-внутренних-операций) предлагает сохранить вычисление, но оставляет owning boundary OPEN; [Settlement §3](settlement-dag-transition.md#3-disposition-и-ответственность-реализации) прямо требует отличить pure shared helper от самостоятельной Transitions operation. Это **не противоречащие принятые решения**: оба плана оставляют выбор открытым. Рекомендация: Settlement владеет сбором окончательных building scopes и C20 presence requirement; Transitions — aggregate/reference semantics и classification; Pack — wire/codec. S1 с Settlement/Pack должен решить, где accepted atomic operation заканчивается и является ли вызов общей функцией или требует результата через DAG. Пока это не решено, нельзя признать весь extract допустимым публичным OpenPipeline или вынести каждую validation-функцию в отдельную ноду.

### X5. Persist / Locations / Transitions / Snapshot: одна запись и commit

**Подтверждённый mixed storage шов; опасность дробления транзакции, не два подтверждённых target writer.** [SettlementOutdoorSqlPersist.persist/persist_topology](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorSqlPersist.py#L38), строки 38–56: locations → levels (только persist) → graph → transitions в одной SQL tx. `_persist_transitions` (71–82) читает существующие UID и пишет только missing. [SqliteTransitionRepository._write/create/update/upsert_bulk](../../backend/app/db/repositories/sqlite/transitionRepository.py#L38), строки 38–67, 93, 104, 144: aggregate validation и savepoint/transaction, две sides вместе. Graph writer из X1 сам общей tx не открывает.

Сверены наш [§5 п.4](#51-допуск-открытого-pipeline), [Persist §2.3](persist-dag-transition.md#23-действующий-outdoor-sql--pack-путь) и [§3A](persist-dag-transition.md#3a-уточнение-допуска-pipeline-решение-пользователя-2026-12-12), [Locations §6](locations-dag-transition.md#6-междоменные-передачи-и-порядок). Роли согласуются: policy aggregate/no-overwrite у владельцев данных, SQL adapters у Persist, transaction/publication lifecycle у согласованного Snapshot/bootstrap binding. **OPEN:** точный handler/UOW контракт и runtime mapping этих данных; не подтверждены готовые production handlers данного среза. Рекомендация S1/P1/Locations OPEN-W: один commit owner, собственные validators до writes, сохранение nested savepoint и missing-only semantics; не заменить текущую tx независимыми DAG CRUD commits. Смешанное управление переносится в DAG, SQL FK-порядок внутри одной записи остаётся внутренним.

### X6. Transitions ↔ Pack: combined read, overlay и удаление

**Подтверждённая скрытая междоменная read orchestration в AS-IS, target owner/binding OPEN.** [TransitionReadService._building/_merge/for_level/entries_of](../../backend/app/application/worldData/transitions/transitionReadService.py#L36), строки 36–79: SQL selection → [WorldPackReader.read_building_interior_transitions](../../backend/app/application/worldData/pack/io/worldPackReader.py#L126) → reference validation → дополнительные SQL reads по packed UID → SQL-wins merge → final filter. Pack читает/декодирует building block; Transitions определяет query matching/override semantics. Это не только pure `_merge`: строка 54 выполняет await SQL read.

Сверены наш [§5 п.5](#51-допуск-открытого-pipeline), [Locations §2/§6](locations-dag-transition.md#6-междоменные-передачи-и-порядок), [Pack concrete reads, «Сохранить generic публичный метод» и «Именованные модели»](pack-read-concrete-models.md#сохранить-generic-публичный-метод). У Pack предложены settlement read payload и generic contract; это **не доказательство готового building-transitions binding**. Рекомендация с Pack: reads/lookup scheduling через DAG, pure overlay/filter оставить Transitions, не копировать codecs. Сверить publication pin/world/revision, absent/refusal/error и необходимые override UIDs. Delete SQL не означает удаление packed record: `_merge` использует packed item при отсутствующем SQL. Политика tombstone/delete и её владелец требуют совместного Transitions/Pack/Snapshot решения; не добавлять tombstone или resurrection fix этой документационной задачей.

### X7. Locations / World registries → Transitions: reference admission и settings

**Обычная зависимость на чужие данные с незакрытым публичным read/CRUD.** [TransitionRepositoryContext](../../backend/app/db/repositories/iTransitionRepository.py#L18) передаёт world_uid/registry/maps. [transitionValidation._location/_endpoint/validate_transitions](../../backend/app/application/worldData/transitions/transitionValidation.py#L20), строки 20–95, проверяет существование/world, level→location, z и node geometry. Locations владеет identity/parent/storage, Transitions — допустимость endpoint/side ссылки; parent не выводит physical entry. [WorldService](../../backend/app/application/worldData/registries/worldService.py#L87), строки 87, 96, 105, 154, читает/меняет весь World, не отдельный typed registry CRUD.

Сверены наш [§4.4](#44-пооперационный-реестр-crud-и-настоящий-владелец-настроек), [Locations §6](locations-dag-transition.md#6-междоменные-передачи-и-порядок) и [Road §4.2](road-dag-transition.md#42-create--read--update--delete-данных-и-настроек). Политика referenced location/node deletion и актуальность context при update — **OPEN**, не подтверждённое противоречие. Сверить Locations OPEN-R/W, World settings owner и наш S1: versioned snapshot и missing/conflict, кто предотвращает dangling refs в общем UOW. Отдельного нового World DAG-плана в проверенном наборе не найдено; read_world/settings ownership нельзя закрыть ссылкой на Road-план. Все восемь TS/CS CRUD остаются учтёнными; storage/semantics owners не дублируются.

### X8. Bundle / HTTP ↔ Connections: второй вход к тем же данным

**AS-IS обход DAG и открытый transport cutover; не новая семантика графа.** [ConnectionNodesSectionHandler/ConnectionEdgesSectionHandler](../../backend/app/application/worldBundle/entity/sections.py#L85), строки 85–123, вызывают [ConnectionGraphService](../../backend/app/application/worldBundle/connectionGraphService.py#L23), строки 23–50: get/export/import, import_list→repo.upsert; `prepare_edge` удаляет draft location_uid. [HTTP connections routes](../../backend/app/api/routes/connections.py#L13), строки 13–43, читают repository напрямую. Bundle решает wire/section order; Connections должен владеть accepted data admission/read/write; HTTP только транспорт.

Сверены наш [§2 и S4](#6-исполнимые-этапы), [Bundle-2 «Целевое состояние»/слои](bundle-2-section-handlers-done.md#целевое-состояние), [GEN T0–T5](generator-dag-transition-responsibilities.md#3-порядок-перехода). Bundle-2 — existing delivery, **не принятый DAG-cutover план**; отдельный новый Bundle DAG binding в проверенном наборе не найден. Рекомендация S1/S4 с Bundle/GEN: единый typed graph CRUD, сохранённый import order и wire policy, переключение всех callers без второго writer/fallback. Нового владельца Bundle этот план не назначает.

### X9. Hydrology / GEO ↔ Connections: ограниченное evidence, не активный runtime маршрут

**Helper/stub, а не доказанный действующий междоменный pipeline.** [load_connection_graph](../../backend/app/application/worldData/generators/hydrology/load/loadConnectionGraph.py#L35), строки 22–70, получает уже переданные World/locations/nodes/edges, выбирает координаты из location при наличии, вычисляет grid indices и создаёт LoadedConnectionGraph; SQL не читает. [emit_river_connections](../../backend/app/application/worldData/generators/hydrology/rivers/riverConnectionEmit.py#L10), строки 10–23, сейчас возвращает `([], [])`. Поиск обоих имён в `backend/app` нашёл только определения и локальный forwarding `load_connection_graph_from_rows`; внешний production caller этим поиском не подтверждён.

Это уточняет краткую инвентаризацию нашего [§2](#2-проверенный-as-is-и-disposition): названия load/emit не доказывают реальный producer/consumer workflow. [GEO §3](geo-1-dag-transition.md#3-существующие-классы-и-точки-переноса) — соседний контекст, но exact публичный binding этих двух функций не предъявлен. Рекомендация: shared helper review отдельно, не расширять GEO/Connections контракт из stub и не делать его hard prerequisite S3. При появлении реального caller сверить координатную семантику/graph ownership с Hydrology/GEO; сейчас конфликт и запись данных не обнаружены.

### Итог сверки и отдельное ревью дополнения

**Реальные спорные/незамкнутые точки:** X4 — classification и владелец границы projection; X5 — конкретный общий UOW/handlers; X6 — mixed read, pin и delete overlay; X7 — referential deletion/settings contracts; X8 — отсутствующий exact Bundle cutover binding. X2 содержит уже отмеченный соседями выбор Building/Structure result, не разрешаемый Transitions. Противоречащих **принятых** заявок на владельца Transition или графа в проверенных разделах не найдено. X1/X2/X3/X7 — обычные зависимости данных/типов в указанной части; X9 — неактивная helper/stub инвентаризация. Эти статусы не принимают чужие планы.

Отдельный проход review выполняется автором без новых агентов и рассылок по текущему поручению: scope/source и адресные traces проверены; AS-IS/proposed различены; reuse/ответственность сопоставлены с соседними разделами. Типизация/ошибки/aggregation/runtime-wire/retry критерии остаются **OPEN S1/P1**, как в §8, без обещания нового готового контракта. Проверенные примеры A–D checklist применяются к будущим exact carriers/typed paths; отсутствие их в этом дополнении не объявляется PASS реализации. Новых тестов нет (placement N/A), runtime tests не запускались. Никакой новый helper, OpenPipeline, CRUD store или NodeId не предложен. Полный caller closure всего генератора остаётся S0, этот раздел закрывает только перечисленные стыки.
