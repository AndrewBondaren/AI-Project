# Persist: предметный план перехода на DAG-контракты

Дата сверки: 2026-12-12. Статус: **DRAFT / интеграционная приёмка OPEN**. Разрешена подготовка этого документа, не runtime. Persist здесь — область ответственности существующей папки, а не объявление нового домена, универсального CRUD-сервиса или семейства нод. NodeId, родство и новые публичные методы этим документом не назначаются.

## 1. Источники, границы и решения

- [Общая карта ответственности](generator-dag-transition-responsibilities.md), T0→T1→T2→T3→T4; [GEN-DAG-1](gen-dag-1-post-geo-ws.md), [семейства и зависимости](gen-dag-node-dependency.md), [общий граф планов](world-generation-plan-dependency-graph.md) — orchestration и gates, без дублирования их схемы.
- [Правило DAG](../rules/dag-generator-interface.mdc), [координация](../rules/interdomain-contract-coordination.mdc), [чеклист ревью](../rules/review-checklist.mdc), [процесс ревью](../rules/review-split.mdc), [implement-plan](../../.agents/skills/implement-plan/SKILL.md).
- [Outdoor ТЗ](../../docs/tz_settlement_outdoor.md), §8, C19, §14/P2; [Outdoor implementation](settlement-outdoor-pack-done.md); [City ТЗ](../../docs/tz_city_generation.md), §8/§11.5; [Relief ТЗ](../../docs/tz_terrain_relief.md), SQL catalog R43 / Persist; [структура worldData](worlddata-domain-restructure.md), шаг 8 уже выполнен. Перенос папок повторять не требуется.
- [Snapshot ТЗ](../../docs/tz_world_snapshot.md), [публичные методы Snapshot](snapshot-public-methods-contract.md), [Snapshot integration](snapshot-public-contracts-dag-integration.md), [Pack staging/cutover](pack-staging-completion-cutover.md), [Pack storage ТЗ](../../docs/tz_world_pack_storage.md). Локальные PASS этих планов не означают готовность generator cutover.

Сохраняются доменные вычисления, UID, merge, SQL batching и согласованные условия skip/default. Смешанные последовательности операций переходят в DAG. Общие helpers только инвентаризируются для отдельного рассмотрения, не перемещаются и не унифицируются этим срезом. SQL-схема, новые миграции, runtime, общая карта, чужие планы, commit/push и рассылки вне разрешения. Действующие paths удаляются только после принятой замены; после cutover обходов не остаётся.

Междоменный пакет §5–7 предназначен координатору `Between domain operations`, thread `01a218a4-bfc5-7012-b18b-8ed986cc786d`, через пользователя. В этой задаче сообщений в другие чаты нет. До координаторской сверки и решения пользователя никакой proposed контракт не считается принятым.

## 2. AS-IS: реальные методы, порядок и callers

Все пути ниже относительно `backend/app/`, если не оговорено иное. AS-IS означает факт кода, не принятую target-архитектуру.

### 2.1 SettlementPersistService — оставшийся смешанный writer

`application/worldData/persist/settlementPersistService.py`:

```python
async def persist(self, world: World, settlement: NamedLocation, *,
    layout: SettlementLayout | None = None,
    occupancy_cells: list[MapCell] | None = None,
    scopes: frozenset[SettlementPersistScope],
    skip_if_initialized: bool = True) -> SettlementPersistResult: ...
async def persist_outdoor(self, world: World, settlement: NamedLocation,
    layout: SettlementLayout, *,
    skip_if_initialized: bool = True) -> SettlementPersistResult: ...
```

`World`, `NamedLocation`, `MapCell` — `db/models/`; `SettlementLayout` — assembler internal, не стабильный public POJO. `SettlementPersistScope` — `persist/settlementPersistScope.py`. `SettlementPersistResult` в том же application-модуле: applied/skipped scopes, `ImportResult` cells/buildings, optional `ConnectionPersistResult`. Ошибки owning dataModel-carrier не объявлены; исключения вложенных операций распространяются. `failed=0` не гарантирует атомарный успех.

При skip читает все map cells мира, children поселения и city edges, затем `needs_settlement_outdoor_persist`. Далее `sorted(scopes, key=str)`: buildings → connections_city → connections_district → map_cells_geometry → map_cells_surface → occupancy для полного множества. Нет layout/пустая occupancy — skip, не отказ. Buildings: `get_by_id`, существующие не перезаписываются. City/district: extract графа → `ConnectionPersistService.persist_graph`; map cells: `MapCellService.save_generated` / `save_settlement_surface`. Общая транзакция здесь не открывается.

Caller evidence: `core/container/worldData.py` создаёт сервис; `core/container/engine.py` помещает его в dependency map. По поиску символов в `backend` непосредственный вызов `persist_outdoor` извне класса не найден; это **не доказательство** отсутствия динамического consumer. Outdoor HTTP использует другой путь (§2.3). Перед удалением обязательна проверка строковых dependency keys, регистрации и dormant engine. ТЗ Outdoor P2 прямо фиксирует leftover writer, не разрешая оживить occupancy flood.

Disposition: **split/remove after closure**. Readiness/выбор scope и межоперационный порядок — DAG; extract — Settlement; записи — соответствующие storage owners. Не сохранять универсальный `persist(scopes)` как target pipeline и не переименовывать его в оркестратор нового домена.

### 2.2 ConnectionPersistService — локальная последовательность записи графа

`persist/connectionPersistService.py`:

```python
async def persist_graph(self, nodes: list[ConnectionNode],
    edges: list[ConnectionEdge],
    edge_cells: list[ConnectionEdgeCell] | None = None
) -> ConnectionPersistResult: ...
```

Все три входных типа — `db/models/`; result — application dataclass с `ImportResult` nodes/edges/edge_cells. Порядок: `node_repo.upsert_bulk` → `edge_repo.upsert_bulk` → optional `edge_cell_repo.upsert_bulk`. Метод сам не открывает общую транзакцию. Exception-carrier не объявлен, counts не commit receipt. При автономном использовании возможны частичные effects согласно repository transaction binding; не обещать rollback всех трёх шагов.

Callers: SettlementPersistService; `settlementOutdoor/settlementOutdoorSqlPersist.py`; construction в `core/container/worldData.py`; tests/transitions и `backend/scripts/debug_settlement_persist.py` собирают тот же writer. **Keep internal/reuse** последовательности FK-записи за принятым owning storage-контрактом. Не разносить nodes/edges/cells по нодам и не создавать новую графовую модель. Public exposure как есть не принимается: SQL rows и отсутствие owning Error требуют T1.

### 2.3 Действующий Outdoor SQL + Pack путь

`settlementOutdoor/settlementOutdoorSqlPersist.py`, `SettlementOutdoorSqlPersist`:

```python
async def persist(self, extracted: ExtractedSettlement) -> None: ...
async def persist_topology(self, extracted: ExtractedTopology) -> None: ...
```

`ExtractedSettlement` / `ExtractedTopology` объявлены в `settlementOutdoorExtract.py`: districts/nodes/edges/transitions; settlement также buildings/levels/wire. Есть repository context и SQL rows — это internal extraction, не target переносимый DTO.

`persist`: одна `Database.transaction()` → merge DistrictPayload с существующим → upsert districts+buildings → levels → graph → transitions. `persist_topology`: districts → graph → transitions в одной transaction. `_persist_transitions` сохраняет существующие агрегаты и пишет только отсутствующие; отсутствие context при непустых transitions даёт `ValueError`. `_district_payload_rows` сохраняет поля прежнего DistrictPayload, обновляет только переданные поля incoming; это не replace всей записи.

Call chains: `api/routes/locations.py` → `SettlementOutdoorOrchestrator.materialize/materialize_all/materialize_under/materialize_state` → `SettlementOutdoorPackingJob`; C23 идёт через `SettlementOutdoorTopologyJob` → `persist_topology`. Packing job: generate layout района → extract → encode tmp → SQL persist/COMMIT → publish settlement structure/manifest → invalidate. Topology job: terrain read → plan slots/city graph → extract → SQL persist. Контейнер — `core/container/worldData.py`.

**Split orchestration**, keep local extraction/merge у владельцев. Нельзя заменить одну текущую SQL transaction независимыми DAG-вызовами с отдельными commit. Условия typed apply handlers/общего UOW и их ownership должны быть приняты Snapshot/Bootstrap/Connections/Locations/Transitions; до этого перенос записи OPEN. C19 — evidence legacy recovery, не target право генератора публиковать мир.

### 2.4 Relief writer и read helpers

`persist/persistReliefGrades.py`:

```python
async def persist_relief_grades(repo: IReliefGradeRepository, *,
    world_uid: str, instances: list[ReliefGradeInstance],
    systems: list[ReliefGradeSystem] | None = None,
    replace_world: bool = True) -> int: ...
```

При `replace_world=False` читает только instances по UID → `apply_prior_cell_refs` → row mapping. Затем одна `repo.persist_session()`: optional delete instances мира → systems → instances через `bulkSql.iter_batches`. Возвращает число входных instances; не ref опубликованной версии. При `replace_world=True` даже пустой batch выполняет delete. Read prior выполняется до session: сериализуемость merge при конкуренции не доказана и должна проверяться в целевом UOW.

Проверенные callers: `pack/bake/l0/packMaterializationOrchestrator.py::_persist_bake_relief_grades`; `pack/bake/detailed/detailedBakeRefine.py::persist_detailed_grades`; `pack/refine/fine/fineRefineGradePersist.py::persist_refine_grade_instances`, вызываемый `fineScenePathRefine.py` и `fineRectDrain.py`. Все передают `replace_world=False`; optional repo означает no-op, detailed/refine также пропускают пустые instances. L0 wrapper не передаёт systems, detailed/refine передают. Эти различия не исправлять попутно.

**Keep internal/reuse**, не отдельная нода на `_bulk_with_progress` или mapping. Выбор lifecycle bake/runtime и междоменный Pack→Relief вызов перенести в согласованную orchestration; не открывать репозиторий DAG. `relief/gradeCatalog.py::load_grade_instance/load_grade_system/load_grade_membership` используют обратные row helpers; перенос writer не должен ломать чтение каталога.

## 3. Ответственность классов и границы реализации

| Класс/группа | Допустимая ответственность, зависимости и effects | Проверяемая приёмка / признак отказа |
|---|---|---|
| SettlementPersistService | Только AS-IS evidence; target mixed workflow разбирается §2.1 | Полный caller closure перед удалением; FAIL при сохранении scope dispatcher или скрытом MapCell/Connections call за target фасадом |
| SettlementPersistResult, SettlementPersistScope | Legacy отчёт и выбор scopes | Не выдаются за новые domain POJO/readiness/publication; FAIL при использовании counts как commit |
| ConnectionPersistService, ConnectionPersistResult | Внутренняя FK-запись готового графа и диагностические counts | nodes→edges→cells, единый accepted transaction owner; FAIL при compute/readiness/publication или обещании отсутствующей атомарности |
| SettlementOutdoorSqlPersist | AS-IS transaction/merge; target только согласованные storage implementations за handlers | Merge и transition preservation сохранены; FAIL если самостоятельно orchestrates чужие публичные CRUD либо делает отдельный commit в Snapshot UOW |
| ExtractedSettlement, ExtractedTopology | Внутренний результат extract у Settlement | Не просачиваются в public DAG API с SQL rows/repository context; FAIL при публичной зависимости от assembler layout |
| SettlementOutdoorOrchestrator, SettlementOutdoorPackingJob, SettlementOutdoorTopologyJob | AS-IS callers; локальный compute остаётся Settlement, смешанные read/compute/persist/publish sequences переходят GEN | Проверка вложенной цепочки; FAIL при переносе всего job в новую ноду без разложения внешних операций |
| MapCellService; WorldData container; engine composition | Первый — существующий cell owner; контейнеры только binding/lifetime | Не добавлять второй writer или orchestration в DI; удалить obsolete binding вместе с последним consumer |
| IConnectionNodeRepository/IConnectionEdgeRepository/IConnectionEdgeCellRepository | Внутренние storage dependencies graph writer; concrete implementations сверить в P0 | Не публиковать repositories DAG; injected fault на edge проверяет фактические эффекты и UOW |
| INamedLocationRepository, ILocationLevelRepository, ITransitionRepository, Database | SQL storage и transaction substrate; payload/transition policy у owners | Context и transaction не теряются; отказ при разделении атомарной операции без принятого протокола |
| IReliefGradeRepository и его concrete binding | Один local persist pass; batch/merge/wipe семантика R43 | Один commit на pass, systems перед instances, без world scan; FAIL при wipe detailed из light/full |
| ReliefGradeInstance/ReliefGradeSystem, SQL Row counterparts | Owning relief values и отдельная storage projection | Round-trip UID/membership/angle/cell refs; строки БД не второй public контракт |
| WorldSnapshotService | `application/worldSnapshot/service/worldSnapshotService.py::apply(self, patch_set: PatchSet[S]) -> T`, async; T ограничен SnapshotApplyResult | Только принятый world apply/publication, не запуск генерации; concrete S/T и handlers этого среза OPEN |

Полный concrete roster зависимостей и методов закрывается P0/P1; таблица не заявляет приёмку непроверенных repository implementations. Bootstrap обозначает фазу initialization/publication, не новый класс PersistBootstrap. Его exact public binding требуется от owning плана.

Общие helpers: `connectionUids.py::connection_node_uid` используется road/layouts/gridLayout и areaAssembler/planner/areaPaths; сохранить UID inputs/enum coercion/tag/parent. `instance_to_row/system_to_row/instance_from_row/system_from_row`, `gradeInstanceMerge.apply_prior_cell_refs`, `bulkSql.iter_batches`, `_bulk_with_progress` — отдельная reuse-инвентаризация без изменения. Callable с `...`, Sequence[object], raw dict и Any в существующих helpers не объявляются целевой типизацией.

### 3A. Уточнение допуска pipeline (решение пользователя 2026-12-12)

Этот пункт уточняет все формулировки «keep internal» и «локальные операции» выше. Принадлежность стадий одному домену сама по себе не разрешает сохранять pipeline. Допустим только линейный ход **одной** принятой операции с едиными Input/Output/Error и DoD; открытая операция вызывается непосредственно из DAG. Выбор и запуск самостоятельных операций, в том числе внутри одного домена, их ветвление и lifecycle принадлежат DAG. Локальные условия обработки значения, циклы batching и FK-порядок внутри атомарной записи не становятся нодами.

| AS-IS | Решение по pipeline и проверка |
|---|---|
| SettlementPersistService.persist / persist_outdoor | Не допустимый target pipeline: выбирает самостоятельные scopes/записи. Scope selection и запуск операций передаются DAG, helpers extract остаются владельцу |
| SettlementOutdoorOrchestrator / PackingJob / TopologyJob | Не сохраняются как target orchestration даже для веток внутри Settlement. Отделить одну compute-операцию от readiness, terrain reads, SQL и publication. Точная открытая compute-граница принадлежит Settlement-плану и пока OPEN |
| ConnectionPersistService.persist_graph | Пока internal storage helper, не объявленный OpenPipeline. Возможность сохранить nodes→edges→cells как одну запись требует общего контракта/DoD/UOW владельца Connections. Не разрешает открытый вызов этого AS-IS метода из DAG |
| persist_relief_grades и relief wrappers | Первый — internal SQL helper; wrappers не становятся публичными pipeline. Условие отсутствующего repo/пустого результата фиксируется как AS-IS; target выбор самостоятельной записи/публикации согласуется DAG, локальный batch no-op остаётся реализацией одной операции |
| UID, row mapping, bulk/progress helpers | Не публичные pipeline. Только отдельная инвентаризация/reuse без правок и без новых нод |

**Реестр открытых Persist pipeline: пуст.** Этот план не предлагает открывать helpers или смешанные writers как pipeline. Поэтому целевые имена класса/интерфейса/модуля сейчас не назначаются. Это не исключение из naming gate: если P1 решит открыть конкретную одну операцию, до приёмки он обязан назвать точные owning module/class/interface, полную сигнатуру, Input/Output/Error и DoD. К полному имени каждого открытого класса, интерфейса и Python-модуля добавить `OpenPipeline`, сохранив уже имеющееся `Pipeline`; AS-IS имена не переименовывать в описании. Отсутствие любого имени или прямого DAG caller означает OPEN и запрет P2 для этой границы. Готовый service CRUD не переименовывается в OpenPipeline только ради суффикса.

## 4. POJO, ошибки и переиспользование

Relief owner: `dataModel/terrain/relief/reliefGradeInstance.py::ReliefGradeInstance` — grade/world UID, kind, height/length, cell_refs, angle/facing, canal/structure refs, template/owner/site/system UID. `reliefGradeSystem.py::ReliefGradeSystem` — system/world UID, упорядоченные grade_instance_uids, owner/display_name. Reuse этих значений, без PersistGrade-копии. Frozen модели содержат списки, поэтому deep immutability не доказана; `extra=ignore` и существующие defaults нельзя молча ужесточать.

Settlement owner: `dataModel/locations/settlement/district/districtPayload.py::DistrictPayload`; Transition owner: `dataModel/locations/transitions/transition.py::Transition`; Pack owner: `dataModel/worldPack/wire/settlementStructureWire.py::SettlementStructureWire`. Их payload принадлежит владельцам, не Persist; полный field-by-field public mapping и входное admission закрываются P1 совместно с ними. Наличие internal extracted bundle не доказывает этот mapping.

`application/imports/result.py::ImportResult`, application Persist results и primitive int/None — существующие отчёты, не dataModel-контракты ошибок/публикации. Новый универсальный PersistError не вводить. В P1 предъявить конкретные owning field issues и relation issues, carrier и error→consumer mapping. Ошибка world/membership relation не маскируется field path. Независимые проверки агрегировать существующим ValidatorAggregationHelper в стабильном порядке до effects; SQL/IO failure не смешивать с admission, unknown outcome не выдавать за rollback. Политика skip/no-op и исключений AS-IS сохраняется до отдельного разрешения поведения.

## 5. Target границы и обязательный пакет координатору

Предложение, **не accepted API**: локальные алгоритмы extract/row mapping/graph batch/relief merge остаются у владельцев; DAG получает готовые owning results, решает запуск самостоятельных операций и передаёт результаты по принятым public contracts. Не создавать Persist domain только из имени папки.

| Producer → consumer через DAG | Передаваемые данные / обязательная сверка | Что ещё OPEN |
|---|---|---|
| Settlement preparation → owning storage/Bootstrap | world + settlement/district identity, districts/buildings/levels/graph/transitions, prepared Pack content; no layout/repo context | Concrete public class/module/full signature и именованные dataModel Input/Output/Error; связь SQL/catalog и staged Pack publication |
| Relief compute → owning Relief storage/publication handler | world_uid; instances/system memberships; coverage/operation identity от approved producer | Exact typed request/result/error, scope/version/retry/UOW. AS-IS `replace_world` не превращать в произвольный публичный switch |
| Connections preparation → owning graph storage handler | nodes→edges→cells; одинаковые world/graph/endpoints identities | Owning POJO вместо db rows; согласование FK и transaction scope вместе с Settlement |
| Bootstrap → Pack/Artifacts/Publication | lawful lease, prepared refs и identity/version по owning staging плану | Concrete accepted generator binding; ACTIVE не равен staged/READY_INACTIVE; никакой второй commit Persist |
| Runtime prepared changes → Patch/PatchSet → Snapshot | Typed prepared refs/patches, expected base/identity и применимые sections | Concrete production union, handlers, apply errors/receipt и rollback/unknown; Snapshot не вызывает materialization |

Для каждой строки P1 обязан дать точные поля Output→Input, ownership, типы/семантику UID/version, lifetime/retention, error carrier, retry/cancellation, authoritative writes и проверенный consumer. Нельзя передать internals в Any/dict и назвать это замкнутым контрактом. Пока данных нет, строка блокирует интеграцию, но не подготовительный аудит и reuse-проверки.

CRUD gate проверяется отдельно по create/read/update/delete данных и настроек у каждого **реального владельца**. Write-only Persist helper не подтверждает полноту домена; искусственные CRUD/helper-service и настройки Persist не создавать. Применимость, конкретные методы и отсутствие собственного settings domain требуют явной сверки P1, не самовольного исключения из правила.

### 5A. Отдельная матрица Create/Read/Update/Delete данных и настроек

Persist не имеет собственного формата доменных данных или конфигурационного POJO в проверенных `persist/*.py`: он принимает чужие значения/rows, зависимости repository и параметры вызова. `scopes`, `skip_if_initialized`, `replace_world` — AS-IS параметры операции, не доказанные самостоятельные настройки Persist. Это вывод о текущем коде, **не принятое исключение из CRUD**. Если P0 обнаружит собственные данные/настройки, P1 обязан назначить владельца и заполнить все восемь контрактов до реализации. Дублирующий PersistSettings/PersistCrudService не создавать.

Owning зависимости: [Settlement](settlement-dag-transition.md) — подготовка/extract; Locations — named locations/levels; [Connections/Transitions](connections-transitions-dag-transition.md) — graph/transition aggregates и их registry; [Relief](relief-dag-transition.md) — grade instances/systems и relief policies; World registries — хранение world settings; MapCells — legacy cell operations; Pack/Snapshot — публикация по ссылкам §1. Наличие метода repository не закрывает публичный CRUD владельца.

Во всех OPEN ячейках P1 требует **для каждой операции отдельно** модуль, concrete публичный класс, полную сигнатуру, модули и имена dataModel Input/Output/Error; для settings также конкретный settings POJO и его использование. Ни один незаполненный тип ниже не считается неявно `dict`, `Any`, primitive или `None`.

| Данные: операция | Реальный владелец и AS-IS evidence | Target пробел и шаг закрытия |
|---|---|---|
| Create | Locations/levels, Connections, Transitions, Relief; §2 показывает write consumers. `application/worldData/transitions/transitionService.py::TransitionService.create(self, transition: Transition) -> Transition` (async), `Transition` из `dataModel/locations/transitions/transition.py` | OPEN P1: concrete create ports Locations/levels/graph/grades, request/result/error POJO; у Transition нет доказанного полного owning Error-контракта. Bulk upsert не доказывает create-only семантику |
| Read | Те же owners плюс MapCells. `TransitionService.read(self, uid: str) -> Transition | None` (async), тот же модуль/POJO. Relief `gradeCatalog` (§2.4) — свободные функции, не concrete public CRUD class | OPEN P1: типизированный lookup Input/result/error каждого owner, distinction absent/error, world/version binding; wrappers over raw repository не принимаются |
| Update | `TransitionService.update(self, uid: str, patch: Mapping[str, Any]) -> Transition` (async); Locations district merge, граф/grades upsert — §2 | OPEN P1: заменить непроверенный public raw patch owning контрактом, указать update-only/missing/conflict семантику для каждого владельца, модуль/class/signature/Input/Output/Error. Не менять merge policy в Persist |
| Delete | `TransitionService.delete(self, uid: str) -> bool` (async); Relief optional world wipe — §2.4; MapCells clear — ниже | OPEN P1: named request/result/error и dependency/FK/retention guarantees владельцев. Wipe, bool и cascade SQL не являются доказательством принятого удаления. Запись этого плана не разрешает delete runtime |

Для legacy MapCells точные AS-IS методы `application/worldData/mapCells/mapCellService.py::MapCellService`: async `save_generated(self, cells: list[MapCell]) -> ImportResult`, `save_settlement_surface(self, cells: list[MapCell]) -> ImportResult`, `get_all(self, world_uid: str) -> list[MapCell]`, `clear(self, world_uid: str) -> None`. `MapCell` — `db/models/mapCell.py`, `ImportResult` — `application/imports/result.py`; named dataModel CRUD Inputs/Results/Errors и раздельные create/update не предъявлены: OPEN P1. Legacy retirement проверяется P0/P4, не заменяется новым occupancy API.

| Настройки: операция | Владелец / текущая граница | Target пробел и шаг закрытия |
|---|---|---|
| Create | World registries хранят настройки мира, Relief/Connections/Transitions определяют семантику своих policies/registry. `application/worldData/registries/worldService.py::WorldService.create(self, data: dict) -> World` (async) создаёт мир целиком | OPEN P1: отдельная применимость settings Create каждого owner, concrete class/module/signature и settings/Input/Output/Error POJO. Создание world row не подтверждает принятие settings CRUD |
| Read | `WorldService.get_by_id(self, world_uid: str) -> World` (async), тот же модуль; TransitionService получает `WorldTransitionTypeRegistry` в constructor | OPEN P1: owning settings read request/result/error и version/pin; constructor registry не самостоятельный public Read. Не читать World/repository из Persist вместо DAG-передачи готового owning результата |
| Update | `WorldService.update(self, world_uid: str, data: dict) -> WorldUpdateResult` (async), result в том же application-модуле | OPEN P1: concrete settings update contracts owners, error/conflict и field mapping; raw dict и WorldUpdateResult не заменяют dataModel контракт |
| Delete | `WorldService.delete(self, world_uid: str) -> None` (async) удаляет мир, а не доказывает удаление отдельной настройки | OPEN P1: owning settings Delete signature/Input/Output/Error/settings POJO и semantics default/reset/forbidden. Нельзя придумать reset, взять чужое исключение или приравнять delete world к delete settings |

AS-IS `World` — `db/models/world.py`; WorldData ошибки — `application/worldData/errors.py`, не требуемые именованные dataModel settings Errors. Проверенный settings-type Transitions — `dataModel/locations/transitions/worldTransitionTypeRegistry.py::WorldTransitionTypeRegistry`; точные settings POJO Relief/world policies и CRUD transport mapping ещё OPEN у владельцев. SQL world columns из R43 — лишь evidence хранения, не новый settings API. Pack `manifest_max_bytes` допускает только уже зафиксированное узкое исключение правила; оно не распространяется на Persist, graph/grade policies или остальные настройки.

P0 заполняет пооперационный список всех фактических consumers для каждой строки; P1 получает от каждого владельца полные контракты и mapping полей через DAG, координатор проверяет цепочку, пользователь принимает применимость/порядок. P2/P3 зависимой границы запрещены до этого. Результат этой матрицы — восемь отдельных **OPEN**, а не отсутствие CRUD-требований к области Persist.

## 6. Порядок, эффекты и условия отказа

Источник target порядка — правило DAG и accepted GEN/Pack/Snapshot решения, legacy evidence — §2 и Outdoor C19/R43. Full сохраняет L0→C23; detailed location сохраняет L2→C11 для settlement-like, wilderness — только L2. Persist не меняет эти условия и не добавляет новый глобальный bake.

Внутри graph сохраняется nodes→edges→cells; внутри Relief merge prior→systems→instances и единый persist-pass. Внутри текущего Outdoor SQL сохраняются merge/location→levels (для packing)→graph→transitions. Target publication заменяет legacy C19 только отдельным accepted cutover, не перестановкой строк кода. DAG не вычисляет геометрию, UID, merge или SQL/CAS policy. Snapshot storage delegation — согласованный apply lifecycle, не разрешение обычному доменному pipeline вызывать соседей.

Проверить исходы: до effects admission refusal; ошибка посередине SQL pass; post-commit/pre-publish crash; потерянный tmp; повтор с тем же operation identity; отмена до/после durable boundary; unknown commit outcome. Нельзя повторно generate/commit по одному лишь отсутствию success response. AS-IS idempotent upsert не доказывает exactly-once lifecycle. Retry/rollback/lease authority target предоставляет owning publication план.

## 7. Исполнимые этапы и зависимости от планов

| Этап | Вход и работа; будущие файлы среза | Проверка и критерий выхода |
|---|---|---|
| P0 — closure и baseline | §2; проверить весь `persist/*.py`, Outdoor SqlPersist/jobs/extract, `core/container/{worldData,engine}.py`, routes locations/map, все три relief wrappers, dynamic dependency keys и concrete repositories. Дополнить только этот план при разрешении | Полный caller/owner matrix, точные symbols/signatures/effects и transaction boundaries; отсутствие неизвестного caller обязательно перед удалением |
| P1 — owning contracts и согласование | P0 + Settlement/Connections/Relief/Bootstrap owning предложения, Pack staging и Snapshot public integration; подготовить §5 field mapping/POJO/Error/CRUD roster и concrete classes | Координатор сверяет цепочку и три запрета, пользователь принимает порядок и scope. Любой missing public type/method/owner/порядок = OPEN, без реализации зависимого шага |
| P2 — локальная reuse-реализация | Только после P1 и отдельной команды. `persist/connectionPersistService.py`, `persist/persistReliefGrades.py`, owning accepted dataModel/adapter files (точные новые пути фиксирует P1), tests/relief и tests/transitions | Сохранены FK, batching, merge/no-op, single transaction; нет новой генерации, public SQL rows и двойного writer. Addressed tests + typing до caller migration |
| P3 — перенос orchestration | P2 + готовые owning public ports и runtime; GEN меняет approved bindings, владельцы Outdoor/Pack меняют перечисленные §2 callers, Bootstrap/Snapshot — publication binding. Не менять ноды из Persist-задачи | API/debug/background идут через engine, leaf прямо вызывает owning operation; нет callback/worker-фасада со скрытым прежним flow. Atomicity и accepted порядок подтверждены end-to-end |
| P4 — cutover/удаление | P3, применимые GEN/Pack/Snapshot gates и явное разрешение. Старый SettlementPersistService/scope/result и DI удалить только после доказанного closure; helpers сохранять при callers | Повторный поиск production/debug/dormant paths, отсутствие fallback; AS-IS file retirement не уничтожает нужные graph/relief helpers. Новые contracts/handlers проверены на целевом lifecycle |

P0 допускает независимую сверку graph, Relief и Settlement. После P1 локальные проверки graph и Relief могут выполняться параллельно без общих edits. Это параллельность работы над планом/кодом, **не разрешение распараллелить runtime writes**. Outdoor shared transaction и publication cutover последовательны. Shared helpers, DI и common contract files имеют одного назначенного исполнителя на срез.

Рёбра для общего графа: owning Settlement/Connections/Relief contracts → P1; Bootstrap publication contract + Pack staging/completion + Snapshot applicable apply contracts → P1 integration closure; P1→P2→P3→P4; GEN-PORTS/runtime + P2 → P3; GEN-CUTOVER и publication gates → P4. Не требовать завершения всего Snapshot/Pack для независимой P0/P2 проверки; применять именно затронутые guarantees. Самостоятельные новые планы владельцев, если ещё не созданы, — зависимость по роли, а не выдуманная ссылка. Общий граф настоящей задачей не редактируется.

## 8. Проверки и отдельное ревью

Предлагаемые команды из `backend`, после разрешения реализации; здесь они **не выполнялись**:

```powershell
.venv/Scripts/python.exe -B -m unittest tests.relief.test_relief_grade_persist tests.transitions.test_transition_outdoor_persist tests.transitions.test_transition_pack_roundtrip
```

Для каждого этапа дополнить существующие owning tests только недостающими гарантиями: graph ordering и mid-edge fault; Relief empty/replace=false, сохранение prior refs, system FK/round-trip, rollback на instance failure и concurrent prior merge; Outdoor сохранение district fields/transition aggregates и отказ без context с rollback; C19/cutover crash/retry на boundary; poisoned world/version/lease и прекращение зависимых effects. Typing gate должен проверять точные ожидаемые diagnostics для неверного owning DTO и callback result, а не просто ненулевой exit code. Тесты только в owning подпапках, backend-сервер не запускать.

Отдельная документальная проверка после сохранения выполняется по всему единому checklist, включая примеры A–D как критерии адреса/агрегации/typing, не как доказательство Persist PASS. Никакого отдельного файла отчёта. Обязательные статусы для приёмки этого проекта перехода:

- Scope/AS-IS/disposition/reuse: проверяется по §1–4 и фактическим callers; полный dynamic/concrete closure пока OPEN P0.
- Три запрета DAG: target задан §5–6; AS-IS mixed paths не объявлены соответствующими. Реализация маршрута OPEN P3.
- Ответственность каждого target класса, public boundary, exact contracts и CRUD/POJO analysis: **OPEN P1**, provisional роли §3 не заменяют concrete roster.
- Порядок: существующий фиксирован §2/6, target переход требует принятия P1; атомарность междоменной записи OPEN, независимые commit запрещены.
- Ошибки/типизация/runtime-wire: пробелы указаны §4–5; field/relation/carrier/immutable admission требуют owning решения. Это препятствие приёмке, не разрешение создать универсальные ошибки.
- Размещение новых tests: N/A, код и tests не менялись. Эксплуатационные гарантии и позитивные/отрицательные доказательства: OPEN до P2–P4, перечень §6/8.

Документ является самостоятельным планом доведения Persist-границ до приёмки; **переход и междоменные контракты пока не приняты**. Definition of Done всего перехода: выполнены P0–P4, все применимые обязательные критерии PASS, нет обходных callers/двойного writer, подтверждены публикация и отказ с сохранением порядка и owning типов, решение пользователя зафиксировано.

## 9. Пересечения ответственности

Адресная сверка 2026-12-12. Номера строк относятся к прочитанному рабочему дереву; перед реализацией повторить поиск символов. Ниже перечислены стыки, а не повтор алгоритмов §2. **AS-IS** — подтверждённый вызов/импорт; **PROPOSED/OPEN** — предложенная граница без принятого binding. Упоминание одного файла в нескольких планах само по себе не конфликт владения. Изменения чужих файлов и передача сообщений этой сверкой не разрешаются.

### 9.1 Settlement → Persist → Locations: generated rows и payload merge

- **Места:** [SettlementOutdoorPackingJob.materialize_district](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorPackingJob.py), строки 240, 250–275: генерация/extract → `self._sql.persist(extracted)`; [SettlementOutdoorTopologyJob.plan_one](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorTopologyJob.py), строки 112, 151–158: topology/extract → `persist_topology`. [SettlementOutdoorSqlPersist.persist/persist_topology/_district_payload_rows](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorSqlPersist.py), строки 38–69: чтение existing district и merge validated `DistrictPayload`, запись districts/buildings/levels.
- **Направление/решение:** Settlement вычисляет generated UID/геометрию и формирует `ExtractedSettlement`/`ExtractedTopology`; SQL adapter читает текущие Locations rows, объединяет только supplied district fields и пишет дерево. Выбор C23/C11 и последовательности делает AS-IS job/orchestrator, а не Locations. Public CRUD Locations — соседняя граница, текущий writer работает прямо через repositories.
- **Сверка планов:** [наш §2.3](#23-действующий-outdoor-sql--pack-путь), [§5A](#5a-отдельная-матрица-createreadupdatedelete-данных-и-настроек); [Settlement §3](settlement-dag-transition.md#3-disposition-и-ответственность-реализации) отдаёт writer на persist/Snapshot handoff, [§4.2](settlement-dag-transition.md#42-crud-данных-отдельные-create--read--update--delete) называет Locations владельцем rows; [Locations §6](locations-dag-transition.md#6-междоменные-передачи-и-порядок) оставляет integration `OPEN-W`.
- **Классификация:** нормальная producer→storage зависимость плюс **OPEN ownership границы общего writer**, не подтверждённый спор владельцев payload. Рекомендуется сохранить генерацию у Settlement, CRUD/row validation у Locations, merge под общей принятой write transaction. P1 с Settlement/Locations/Snapshot должен закрепить конкретные public contracts, generated/authored no-overwrite и owner transaction. Фраза «handoff Persist» не назначает папку новым владельцем всех Location данных и не разрешает новый универсальный сервис.

### 9.2 Persist ↔ Connections/Transitions: атомарность графа и переходов

- **Места:** [SettlementOutdoorSqlPersist](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorSqlPersist.py), строки 39–56 — внешний transaction, `persist_graph` и `_persist_transitions`; строки 71–82 — проверка context, read по transition UID, запись только missing. [ConnectionPersistService.persist_graph](../../backend/app/application/worldData/persist/connectionPersistService.py), строки 41–52 — nodes→edges→cells, без собственной общей transaction. [TransitionService](../../backend/app/application/worldData/transitions/transitionService.py), строки 16–26 — отдельные create/read/update/delete через repository.
- **Направление/решение:** готовые nodes/edges и Transition aggregates идут из extract через SQL adapter в owning repositories; adapter решает missing/no-overwrite и передаёт `TransitionRepositoryContext`. Connections writer только пишет готовый граф; он не вычисляет дороги. TransitionService не вызывается этим outdoor writer: наличие параллельного CRUD entry само по себе не означает повторную запись одного события.
- **Сверка:** [наш §2.2](#22-connectionpersistservice--локальная-последовательность-записи-графа), [§2.3](#23-действующий-outdoor-sql--pack-путь); [Connections/Transitions §2](connections-transitions-dag-transition.md#2-проверенный-as-is-и-disposition), [§3](connections-transitions-dag-transition.md#3-ответственность-классов-и-внутренних-операций) и [пересечение X5](connections-transitions-dag-transition.md#x5-persist--locations--transitions--snapshot-одна-запись-и-commit) описывают тот же writer и требуют сохранить transaction envelope; полный пооперационный CRUD остаётся у их S1 и нашего P1.
- **Классификация:** фактический смешанный writer; **спорный технический разрез, но не противоречащие заявки планов**. Нельзя превратить текущую transaction в независимые commits публичных CRUD из DAG. P1 с Connections/Transitions, Locations и Snapshot должен определить typed apply/transaction ownership, admission context и сохранение existing transitions. До этого ни `persist_graph` целиком, ни три его bulk-шага не назначаются нодами. Domain validation принадлежит соответствующему owner, orchestration самостоятельных операций — DAG.

### 9.3 Settlement/Persist ↔ Pack/Bootstrap/Snapshot: SQL и публикация

- **AS-IS места:** [SettlementOutdoorPackingJob.materialize_district](../../backend/app/application/worldData/settlementOutdoor/settlementOutdoorPackingJob.py), строки 271–290: encode tmp → SQL persist → publish structure → invalidate. Это управление делает job. SQL adapter §9.1 не пишет Pack; Pack writer получает encoded structure и publication metadata, не вычисляет Settlement layout.
- **Target, не существующий вызов:** [WorldSnapshotService.apply](../../backend/app/application/worldSnapshot/service/worldSnapshotService.py), строки 24–33, существует как owning entry, но непосредственное подключение перечисленных Persist helpers к этому apply настоящей сверкой не установлено. Отдельного `bootstrap-dag-transition.md`/PersistBootstrap-класса в проверенном перечне нет; Bootstrap здесь фаза, public binding OPEN. Конкретный Bootstrap SQL+Pack atomic publication contract нельзя вывести из метода `apply` по имени.
- **Сверка:** [наш §5](#5-target-границы-и-обязательный-пакет-координатору), [§6](#6-порядок-эффекты-и-условия-отказа); [Settlement §5](settlement-dag-transition.md#5-порядок-исполнения-и-эффекты); [Pack staging: standalone и scoped handoff](pack-staging-completion-cutover.md#узкая-координаторская-сверка-arch-stage--2026-11-24), [Snapshot §4: transaction ownership](snapshot-public-methods-contract.md#4-вложенные-вызовы-и-transaction-ownership). Pack документ прямо отделяет generator/gameplay integration от своих локальных staging результатов. Snapshot определяет publication commit store владельцем transaction, запрещает самостоятельный nested commit handler/service/DAG и требует validation до handler.apply; mapping конкретных Persist данных в handlers остаётся OPEN.
- **Классификация:** **AS-IS скрытая межоперационная orchestration относительно target DAG**, target owner/binding/UOW пока OPEN. Рекомендация: DAG управляет согласованными фазами; Pack/Publication владеют bootstrap публикацией, Snapshot — применимым runtime apply, Persist helpers остаются storage реализацией. P1 сверяет с этими сторонами commit/rollback/unknown/retry и refs→receipt, сохраняя C19 evidence без объявления C19 целевым протоколом. Доказанного дублирования commit в текущем Snapshot этим пунктом не заявляется.

### 9.4 Materialization/Pack → Persist ↔ Relief/Terrain: каталог grades

- **Места вызовов:** [packMaterializationOrchestrator.py::_persist_bake_relief_grades](../../backend/app/application/worldData/pack/bake/l0/packMaterializationOrchestrator.py), строки 301–314; [detailedBakeRefine.py::persist_detailed_grades](../../backend/app/application/worldData/pack/bake/detailed/detailedBakeRefine.py), строки 116–131; [fineRefineGradePersist.py::persist_refine_grade_instances](../../backend/app/application/worldData/pack/refine/fine/fineRefineGradePersist.py), строки 11–24. Получатель [persistReliefGrades.py::persist_relief_grades](../../backend/app/application/worldData/persist/persistReliefGrades.py), строки 113–174; merge на 144, transaction на 151, systems/instances на 155/162.
- **Направление/решение:** computed `ReliefGradeInstance`/`ReliefGradeSystem` идут из materialization result/aggregate в SQL. Wrappers выбирают skip по отсутствию repo/instances и передают `replace_world=False`; L0 не передаёт systems. Relief semantics и merge refs остаются у Relief; persist читает prior rows и выполняет catalog batch. Геометрия/sidecars записываются Pack другими операциями; int count не доказывает согласованную публикацию SQL+Pack.
- **Сверка:** [наш §2.4](#24-relief-writer-и-read-helpers), [§4](#4-pojo-ошибки-и-переиспользование); [Materialization §2](materialization-dag-transition.md#2-as-is-проверенные-вызовы-порядок-и-эффекты), [§4](materialization-dag-transition.md#4-контракты-подтверждённое-и-отсутствующее); [Relief §3.3a](relief-dag-transition.md#33a-пооперационный-реестр-crud-данных), [Terrain §4.3](terrain-dag-transition.md#43-пакет-междоменных-handoff).
- **Классификация:** нормальная передача готовых owning values, но **AS-IS прямой междоменный write** и **OPEN публичный владелец catalog CRUD/связность с Pack**. Relief-план относит semantic ownership Terrain/Relief, а persistence closure оставляет owning persist; наш план не заявляет свой Grade domain. Противоречия пока нет, есть незавершённое назначение concrete public class. P1 вместе с Relief/Terrain/Materialization/Pack/Snapshot закрепляет этот класс, scope/ref/version/error и atomic publication. Сохранить no-wipe/merge/no-op, не исправлять отличие L0 systems и не дробить local FK batch на ноды.

### 9.5 Relief ↔ Persist: обратное чтение и чистые mapping helpers

- **Места:** [gradeCatalog.py::load_grade_instance/load_grade_system/load_grade_membership](../../backend/app/application/worldData/relief/gradeCatalog.py), строки 22–61; чтения repositories и вызовы `instance_from_row` на 31 / `system_from_row` на 43. Их реализации — [persistReliefGrades.py](../../backend/app/application/worldData/persist/persistReliefGrades.py), строки 75–111. Обратная зависимость writer→Relief — `apply_prior_cell_refs`, импорт на 10 / вызов на 144.
- **Направление:** SQL rows → existing relief POJO; catalog выбирает чтение system по membership instance. Mapping helper преобразует значения, не выбирает внешние операции и не пишет данные; merge helper объединяет готовые refs. Это не новый публичный read pipeline.
- **Сверка:** [наш §3](#3-ответственность-классов-и-границы-реализации), [§3A](#3a-уточнение-допуска-pipeline-решение-пользователя-2026-12-12); [Relief §3.3a](relief-dag-transition.md#33a-пооперационный-реестр-crud-данных), Read/Update.
- **Классификация:** **обычный reuse**, не конфликт и не основание создать новый домен/nodes. Helpers отдельно без изменений; P0 перед удалением writer файла проверяет read imports. Публичный CRUD catalog остаётся OPEN §5A, свободные функции не закрывают gate.

### 9.6 Road/Area → connectionUids: общая identity без storage effect

- **Места:** [gridLayout.py::generate_grid.get_or_create](../../backend/app/application/worldData/generators/road/layouts/gridLayout.py), строки 75–82; [areaPaths.py::_make_node](../../backend/app/application/worldData/generators/assemblers/areaAssembler/planner/areaPaths.py), строки 39–49 → [connectionUids.py::connection_node_uid](../../backend/app/application/worldData/persist/connectionUids.py), строка 18 и тело функции.
- **Направление/решение:** Road/Area задают world, level/type, координаты, tag/parent; helper вычисляет детерминированный UID. Caller определяет геометрию и необходимость node; helper не читает SQL и не запускает persist.
- **Сверка:** [наш §3A](#3a-уточнение-допуска-pipeline-решение-пользователя-2026-12-12); [Road: общие helpers](road-dag-transition.md#общие-helpers--отдельное-рассмотрение-без-переноса), [Area §7](area-dag-transition.md#7-зависимости-для-общего-графа-и-пакет-согласования), [Connections/Transitions §2](connections-transitions-dag-transition.md#2-проверенный-as-is-и-disposition).
- **Классификация:** **обычный shared helper**, не передача Road/Area Persist-владельцу и не запрещённый вызов чужой самостоятельной операции. Оставить без изменения; возможное размещение/унификация — отдельное согласование пользователей helper. Публичный OpenPipeline/CRUD для UID-функции не создаётся.

### 9.7 Legacy Settlement writer ↔ MapCells/Locations/Connections: overlap записи

- **Места:** [SettlementPersistService.persist](../../backend/app/application/worldData/persist/settlementPersistService.py), строки 69–98 — readiness reads, 100–180 — scope dispatcher; MapCells writes на 108/118/128, graph writes на 139/147, building get/upsert в ветке BUILDINGS. Второй путь generated rows — SQL adapter §9.1. DI остаётся в `core/container/worldData.py::settlement_persist_service`, строки 298–306, и `core/container/engine.py`, строка 221.
- **Направление/решение:** legacy service читает rows/cells/edges, решает skip и набор записей, извлекает данные из layout; MapCellService/Locations/Connections выполняют writes. Это **перекрытие потенциальных writers** с Outdoor path, но активное двойное выполнение одного запроса не доказано: поиск direct `persist_outdoor` не нашёл внешнего вызова, dynamic dependency map требует отдельной проверки.
- **Сверка:** [наш §2.1](#21-settlementpersistservice--оставшийся-смешанный-writer), [§5A](#5a-отдельная-матрица-createreadupdatedelete-данных-и-настроек); [Locations §2](locations-dag-transition.md#2-as-is-конкретные-вызовы-и-эффекты), [Settlement §6](settlement-dag-transition.md#6-этапы-поставки-и-зависимости-планов), [Connections/Transitions §3](connections-transitions-dag-transition.md#3-ответственность-классов-и-внутренних-операций). Отдельного `map-cells-dag-transition.md` в проверенном списке нет; exact owning retirement/public API решение OPEN, не выдуманный соседний план.
- **Классификация:** **смешанная orchestration и legacy overlap**, а не подтверждённый спор между авторами планов. P0/P4 с GEN/Settlement/Locations закрывают dynamic callers и назначают один implementation slice удаления; MapCells scope не восстанавливается как authored outdoor writer. Сначала accepted replacement, затем удаление obsolete service/DI, без fallback. Полные data/settings CRUD owners продолжают проверяться §5A.

### 9.8 Что остаётся спорным и как закрывается

В прочитанных планах **не найдено двух несовместимых принятых заявок на владение** одной операцией. Реальные незамкнутые вопросы: общий writer/UOW для §9.1–9.3; concrete grade CRUD и согласованная SQL/Pack версия для §9.4; retirement/dynamic callers для §9.7. Обычные стыки — готовые owning данные и helper reuse §9.5–9.6; их не переносить в DAG автоматически.

P1 собирает ответы названных владельцев в exact class/module/method/Input/Output/Error/DoD и mapping, сохраняет отдельные CRUD данных/настроек (§5A) и OpenPipeline gate (§3A). Координатор проверяет полную цепочку, пользователь принимает спорные границы; настоящая запись не заменяет это согласование. До него P2/P3 соответствующей границы OPEN. Предложенная связь с Bake Operations lifecycle не подтверждена прямым Persist caller: [Bake §2](bake-operations-dag-transition.md#2-as-is-доказанная-вызывающая-цепочка) не предъявляет concrete production binding; не считать её уже реализованной зависимостью или назначением второго writer.

Отдельное ревью дополнения по единому checklist: scope/AS-IS-vs-proposal и адресные пересечения описаны; ссылки/символы сверяются после патча. Ownership/typed contracts/ошибки/atomicity/порядок integration — OPEN по перечисленным P0/P1 gates, не PASS реализации. Новые тесты и runtime изменения отсутствуют (N/A для размещения тестов); crash/concurrency/typing evidence остаётся проверками P2–P4 из §8. Наличие этой карты не закрывает транзитивный audit всех callers.
