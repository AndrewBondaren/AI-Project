# Relief — предметный план перехода на DAG-контракты

Дата: 2026-12-12. Статус: **документальный план / OPEN для контрактной приёмки и реализации**. Разрешена запись только этого документа. Код, DAG, общая карта, owning ТЗ и соседние планы не меняются. NodeId, новое родство и публичные операции для внутренних helpers здесь не назначаются.

## 1. Источники и границы

План детализирует Relief в [общем переходе генераторов](generator-dag-transition-responsibilities.md), T0–T5. Не заменяет [GEN-DAG-1](gen-dag-1-post-geo-ws.md), [реестр семейств](gen-dag-node-dependency.md) и [граф планов](world-generation-plan-dependency-graph.md). Дата записи документа не означает актуализацию статуса соседних реализаций.

Owning норматив: [Terrain generation](../../docs/tz_terrain_generation.md), PC-B/C/D и PC-D1; [Relief](../../docs/tz_terrain_relief.md), владение геометрией, Caller и R41; [consume](../../docs/tz_terrain_relief_consume.md), mill/pack/read граница. Native GEO и снятие старых зависимостей принадлежат [GEO-1](geo-1-designed-water.md), особенно GEO-LEGACY-38, 63, 64, 76, 92, 93 и таблице native bindings после GEO-I9.3. Диагностика River — [owning D1](geo-river-routing-diagnostics-d1.md). Для hills сохраняется норматив L2 open-land hills в [Pack storage](../../docs/tz_world_pack_storage.md).

Исходный caller audit: [LIGHT-RELIEF classes](generator-light-relief-classes.md) и [его review](generator-light-relief-review.md). Его предложение спрятать providers в общем Surface pipeline не является разрешением смешанной orchestration: применять последнее указание пользователя и [обязательные критерии DAG](../rules/dag-generator-interface.mdc). [Surface plan](generator-public-surface-planning.md) остаётся владельцем своей границы, а не владельцем алгоритмов Relief.

Scope: pre-river relief, river bed heights, reliefObjects, mountains/hills и их вызывающие границы. Grade/mill/paint алгоритмы сохраняются; их подключение к L2 требует отдельной closure с Terrain/Pack. Templates CRUD, persistence grades и settings не объявляются принятыми этим вычислительным срезом.

## 2. Подтверждённый AS-IS и disposition

Полные пути начинаются от `backend/app/`; сокращения `generators/`, `planning/`, `pack/`, `materialize/` в таблицах относятся к `backend/app/application/worldData/`. Подтверждение — статическое чтение checkout и поиск callers; runtime trace и тесты в этой документальной задаче не запускались.

| Вызов / файлы | Фактическая работа | Судьба |
|---|---|---|
| `core/container/worldData.py` → `worldData/planning/composition/planProviders.py::register_world_plan_providers` | Baseline handles регистрируют `ReliefPlanProvider` и `RiverReliefPlanProvider` | Сверить DI при cutover; наличие Geo-класса не доказывает production activation |
| `application/worldData/planning/composition/surfacePlanningAssembler.py::prepare/prepare_geo` → `_build` → `PlanningService.get_or_build` → registry → provider | Смешанный порядок Climate/Terrain/Water/Relief/Routes/RiverRelief/Final; cache hit не запускает compute | Перенести очередь самостоятельных операций и cache workflow в owning DAG-план. Не вызывать прежний assembler из новой ноды как готовую целевую операцию |
| `generators/terrain/relief/planning/reliefPlanProvider.py::ReliefPlanProvider.build`, `GeoReliefPlanProvider.build` | Require точных climate/terrain/water envelopes → проверка refs → `_plan_relief` | Оставить доменный расчёт; прямой target public compute binding заморозить до интеграции, registry callback не заменяет такой binding |
| `_plan_relief` → `naturalRelief.mountain_layout` → `_coarse_relief` → `naturalRelief.light_relief` | Один mountain layout; coarse mountain→ravine→basin; light noise/clamp→mountain→ravine | Сохранить внутри владельца. Ни raster, ни template stamp не становятся нодами |
| `naturalRelief.mountain_layout` → `ClimatePlanSampler.sample` через `typical` callback | Получение climate elevation для mountain selection | Отдельный междоменный стык: решить у Climate и координатора, какие ready facts поступают в Relief; вызов чужого sampler не скрывать callback. Текущий sampler не переносить в DAG |
| `mountains/formPipeline.py::materialize_mountain_entry` → spec/range raster, side fill, corridor/saddle, merge peaks | Локальный выбор алгоритма формы одного объекта | Оставить внутренним алгоритмом атомарной операции; не считать выбор формы выбором следующей внешней стадии |
| `reliefPlanProvider.py::RiverReliefPlanProvider.build`, `GeoRiverReliefPlanProvider.build` → `_plan_river_relief` → `river/beds.py::river_beds` | Проверка exact relief ref у routes; coarse и fine bed profiles; Geo пока читает `routes.payload.base` | Сохранить single writer высот у Relief; удаление base строго по GEO-1, без второго алгоритма русел |
| `riverReliefPlanner.py::RiverReliefPlanner.plan_fine` → `river/publication.py::NativeRiverReliefPublicationJob.publish` → `river/execution.py::NativeRiverReliefJob.plan` | Отдельная native операция; envelope/proof admission, compute, fingerprints | Переиспользовать computation. Самостоятельную сборку envelope свести к owning зарегистрированному publisher по GEO-LEGACY-93; не создавать параллельный publisher |
| `NativeRiverReliefPublicationJob.publish` → `FineWaterPublicationJob.admit_result`; `NativeRiverReliefJob.plan` → `CoarseSurfaceProjectionJob.project` | Прямые вызовы Water admission и Terrain projection. `publish` не commit мира | Разделить междоменные вызовы: DAG вызывает принятые публичные операции владельцев и передаёт готовые результаты. Точный разрез и тип результата bed до projection — OPEN, не изобретать POJO здесь |
| `reliefObjects/applyReliefObjectsZ.py::apply_relief_objects_z` | Если pole не передан, вызывает Climate pole pass; мутирует heightmap: mountains→ravines→basins | Нельзя использовать фасад как target orchestration. Локальные kernels сохранить; Climate readiness передать извне. Поиск `backend/app` нашёл definition/re-export, но не производственный call; перед удалением проверить scripts/tests |
| `planning/preWater/terrainBaseJob.py::PreWaterTerrainJob.prepare_revision` | Вызывает mountain/light helpers, `PreWaterHillHostJob`, hill selection, формирует `PreparedNaturalTerrain` | Terrain-owned операция; согласовать единственное mountain planning решение с Relief, не повторять selection в потребителе. Hosts — отдельный стык с Landcover, не переносить чужие вычисления в Relief |
| `PreWaterTerrainJob._prepare_revision` → `hills/hillSelection.py::prepare_hills` → `hillLayout.py::build_hill_layout`; `_tile` → `place_resolved_hills` | Полный tile selection до clipping; hills исключают protected mountains/ravines | Сохранить kernel, seed/salt, порядок, whole-footprint admission. Не создавать Hills domain/service/node |
| `planning/preWater/prepared/materialization.py` → `hillLayout.materialize_hills`; `materialize/terrain/terrainBatchOrchestrator.py` → `hillPlacement.place_hills` | Ready hill layout в natural windows; отдельный старый L2 caller | Граница сохранения — публичная Terrain preparation/materialization. Переключать callers согласованно с Terrain, не переписывать raster |
| `pack/bake/lightGrid/contributors/{relief,mountain,ravine}.py` | Relief читает light base; Mountain → `MountainMaskMaterializer.apply_plan`; Ravine читает frozen effects | Сохранить нанесение без повторного pick/placement; общий compose order остаётся у owning L0 процесса |
| `hydrology/planning/hydrologyPlanProvider.py`, `hydrology/planning/assembly/final/`, `hydrology/query/sourceAssembly.py` | Потребляют river heights/beds для final facts и canonical source | DAG передаёт owning result; Hydrology не получает право повторного carve/reroute |

`RiverReliefPlanner` не обнаружен как вызов baseline application chain поиском по `backend/app`; отдельные native tests не доказывают production wiring. Отсутствие call в этом поиске не доказывает недостижимость через внешние scripts/DI.

## 3. Контракты: имеющееся и что необходимо согласовать

### 3.1. Существующие границы (не новая целевая приёмка)

В `application/worldData/generators/terrain/relief/planning/reliefPlanProvider.py`:

```python
ReliefPlanProvider.build(self, request: PlanRequest[ReliefPlanInput],
    dependencies: PlanDependencyReader, control: PlanBuildControl) -> PlanBuildResult[ReliefPlan]
GeoReliefPlanProvider.build(self, request: PlanRequest[ReliefPlanInput],
    dependencies: PlanDependencyReader, control: PlanBuildControl) -> PlanBuildResult[ReliefPlan]
RiverReliefPlanProvider.build(self, request: PlanRequest[RiverReliefInput],
    dependencies: PlanDependencyReader, control: PlanBuildControl) -> PlanBuildResult[RiverReliefPlan]
GeoRiverReliefPlanProvider.build(self, request: PlanRequest[RiverReliefInput],
    dependencies: PlanDependencyReader, control: PlanBuildControl) -> PlanBuildResult[RiverReliefPlan]
```

В `application/worldData/generators/terrain/relief/planning/riverReliefPlanner.py`:

```python
RiverReliefPlanner.plan_fine(self, inputs: RiverReliefInput, *, world_uid: EntityUid,
    routing_inputs: GeoHydrologyPlanInput, water: PlanEnvelope[FineWaterResult],
    expected_water: PlanRef, routes: PlanEnvelope[GeoHydrologyRoutesPlan],
    expected_routes: PlanRef, control: PlanBuildControl) -> PlanEnvelope[RiverReliefPlan]
```

Последняя сигнатура совпадает по смысловым аргументам с `NativeRiverReliefPublicationJob.publish`. `NativeRiverReliefJob.plan(inputs: RiverReliefInput, *, world_uid: EntityUid, water: FineWaterResult, routes: GeoHydrologyRoutesPlan, control: PlanBuildControl) -> RiverReliefPlan` — внутренняя реализация, не разрешённый обход admission.

Providers сейчас возвращают `PlanBuildResult[T]`; envelope создаёт Planning. Native standalone возвращает `PlanEnvelope[T]`. Их нельзя объявить взаимозаменяемыми без migration proof. Target требует direct DAG → concrete owning public operation; предложения имён открытых pipeline ниже не означают переименование существующих providers или принятие нового facade.

### 3.1a. Открытые pipeline: одна операция, прямой вызов и именование

Уточнение пользователя: сохранение внутри домена допустимо **только для линейной одной операции с единым Input/Output/Error и одним критерием завершения**. Выбор и запуск самостоятельных стадий, включая стадии того же домена, переходят в DAG. Pipeline публичен и вызывается непосредственно из DAG; facade, callback, worker и событие не заменяют этот вызов. Локальные циклы, условия формы/геометрии и проверки внутри одного вычисления остаются алгоритмом владельца. Helpers не становятся публичными pipeline и не переименовываются.

Следующие точные имена — **PROPOSED / OPEN R1**, не existing API и не междоменная приёмка. Суффикс `OpenPipeline` добавлен к полному имени, часть `Pipeline` сохранена. Модули указаны относительно `backend/app/`; интерфейс и реализация предлагаются в одном owning модуле. R1 сначала подтверждает самостоятельность операции и полную сигнатуру, затем имена передаются координатору и пользователю. До этого R2 не начинается.

| Операция | Целевые класс, интерфейс, модуль | Единая граница и DoD | Маршрут / ответственность |
|---|---|---|---|
| Pre-river Relief planning | `ReliefPlanPipelineOpenPipeline`, `IReliefPlanPipelineOpenPipeline`, `application/worldData/generators/terrain/relief/planning/reliefPlanPipelineOpenPipeline.py`; метод `prepare_relief` | Один captured Relief input с готовыми admitted upstream facts → один `PlanBuildResult[ReliefPlan]`; owning Error и полная сигнатура **OPEN R1-E**. DoD: coherent layout/coarse/light без unresolved обязательных inputs по принятой diagnostic policy | DAG → `prepare_relief` → DAG. Climate/Terrain/Water результаты поступают из DAG; pipeline не запускает их операции и не выбирает следующую стадию. `_plan_relief` и geometry helpers — кандидаты внутренних вычислений после снятия foreign calls |
| River bed computation | `RiverReliefPipelineOpenPipeline`, `IRiverReliefPipelineOpenPipeline`, `application/worldData/generators/terrain/relief/planning/riverReliefPipelineOpenPipeline.py`; метод `prepare_river_relief` | Один admitted pre-bed frame + native route facts + depths → один owning bed result; exact Input/Output/Error и полная сигнатура **OPEN R1-E** из-за вынесения Terrain projection. DoD: actual bed records и heights от неизменённого pre-z с сохранёнными identities, без повторного carve | DAG → `prepare_river_relief` → DAG → принятая Terrain projection → DAG → Hydrology final. Полный mapping результата в `RiverReliefPlan` согласуется в R1, новый промежуточный POJO без reuse-аудита не вводится |

`ReliefPlanProvider`, `RiverReliefPlanProvider`, их Geo-варианты, `RiverReliefPlanner`, `NativeRiverReliefPublicationJob` и `NativeRiverReliefJob` — **AS-IS имена без изменений**. Они не объявлены открытыми pipeline только по наличию public метода. Существующие `formPipeline.py` и функции hills — внутренние алгоритмы, суффикс к ним не добавляется. Упомянутые в Surface owning-плане `ISurfacePlanningPipeline`/`SurfacePlanningPipeline` также остаются AS-IS именами предложений того плана; применение суффикса и exact module подтверждает его владелец, Relief их не переименовывает.

Disposition для R0/R1: `_plan_relief` — кандидат одной операции; `river_beds` — внутренний kernel; `PreWaterTerrainJob` — кандидат Terrain операции только после доказательства единого I/O/E/DoD и отделения самостоятельных hosts/layout операций. `SurfacePlanningAssembler`, `TerrainBatchOrchestrator`, native publication с Water admission/Terrain projection нельзя сохранять целиком как pipeline. Для каждого такого разреза доказать, какие стадии самостоятельны, кто вызывает их из DAG и какие факты возвращаются; отсутствие доказательства означает OPEN, даже если все стадии находятся в одном каталоге/домене. Решение о самостоятельности не меняет утверждённый порядок.

### 3.2. Типы, reuse и mapping

| Owning модуль / типы | Состав и ответственность | Mapping и проверка недублирования |
|---|---|---|
| `dataModel/terrain/relief/planning/inputs/reliefPlanInput.py`: `ReliefPlanInput` | seed, masks gates, mountains/ravines policy, declared_mountains, anchors, grid, z bounds, mountain_templates/pick, terrain_merge | Captured immutable inputs; не live World/SQL rows. Не создавать копию этих полей в DAG |
| Там же: `MountainAnchorInput`, `TerrainMergeEntry` | location_uid/position; key/merge_rank | Capture projections, не новый registry и не второй resolver merge priorities |
| Там же: `RiverReliefInput` | z bounds, grid, topology, channel_depths | Два river connection types, positive canonical depths; defaults разрешает capture у owning policy |
| `dataModel/terrain/relief/planning/reliefPlan.py`: `MountainTemplateInput`, `MountainLayout` | template_uid/context/side_recipe; entries/templates/world_pick/terrain_key | Одна selection/stamp identity; None recipe существующего member не равен отсутствующему required template |
| Там же: `LightMountainCell`, `LightRavineCell`, `LightReliefPlan`, `ReliefPlan` | cell/z/facing; cell/z; base/mountain/ravine effects/terrain/merge; coarse surface/layout/light | Terrain coarse→Relief coarse; frozen light→L0 contributors. Полные поля и validators остаются единственным определением в owning POJO |
| Там же: `RiverBedRecord[S]`, `RiverReliefPlan` | river_uid/bed_z; coarse/fine surfaces и coarse/fine beds | Join final по UID внутри coordinate space, не zip. Coarse SurfaceGridCoord и FineXY не смешивать в union/raw tuple API |
| `dataModel/terrain/hills/acceptedHill.py`: `AcceptedHill`, `HillLayout` | origin/radius/height/shape/axis; bounds/hill/left/right | Internal ready geometry в PreparedNaturalTerrain. Не зеркалить дерево в новом публичном Relief payload |
| `dataModel/planning/contracts/{planRequest,planEnvelope,planDependency}.py`, `identity/{planKey,planRef}.py` | Typed request/result/envelope/dependency и world/scope/contract/schema/algorithm/input/output identity | Reuse exact refs; одинаковый payload с чужим proof не success. Никакого нового Relief cache-key языка |

Native mapping сейчас: F envelope + routes envelope → Relief admission → beds → Terrain coarse projection с fine overlay → RiverReliefPlan → native final → canonical source. Pre-river retained samples должны совпасть с F; source mapping, bodies/unions и refs сверяются до вычисления. По GEO-1 native river dependencies — F и routes, fingerprint input — пара routing_inputs/relief_inputs, algorithm 1→2. Это owning запланированное изменение, **не уже реализованный факт**: текущий standalone input proof использует только `inputs`, а target native payload без `base` ещё требуется.

**OPEN контрактный пакет:** конкретные публичные классы/методы Climate sampling, Water admission, Terrain projection и Relief compute после разделения; полные I/O/Error; единый publisher; scope/revision/lifetime/cancellation; mapping промежуточного bed результата в projection без раскрытия mutable buffers. Координатор должен сопоставить GEO-LEGACY-92/93 с переносом get_or_build orchestration в DAG: старый assembler остаётся AS-IS evidence, не целевым вторым движком. До решения пользователя порядок или версии самостоятельно не менять.

### 3.3. Ошибки, эффекты и CRUD

AS-IS: `PlanBuildFailure` и `PlanBuildControl` находятся в `application/planning/service/planningService.py`; providers используют `FieldPathError`, `ResolveContext` и `PlanDiagnostic`. Native admission также бросает `ValueError`, модельная admission — Pydantic validation errors. Некоторые построения базового `FieldPathError` не доказывают наличие concrete owning issue. **Полный именованный Relief Error из dataModel не заморожен; контрактная приёмка OPEN.** Не объявлять generic ValueError готовым публичным error API.

В R1 определить reuse по River D1 и error-contracts: field violation, relation mismatch refs/world/coverage и schema issue имеют разные адреса и владельцев. Независимые ошибки агрегировать `ValidatorAggregationHelper` с exact owning concrete classes и переносом в согласованный carrier; зависимые вычисления не вызывать после отказа. Не заменять все ошибки на одну строку и не терять diagnostics при cache/envelope handoff. Существующие continuation/fallback, включая пропуск unresolved mountain, сохраняются; изменение политики — отдельное решение.

Compute допускает временные карты и owning diagnostic emit, но не SQL, Cache, Pack publication или Snapshot commit. `SurfaceHeightmap` содержит mutable map: frozen оболочка не делает его публичным immutable результатом. `NativeRiverReliefPublicationJob` строит envelope в памяти, не публикует мир. Сохранить shutdown checkpoints до/внутри дорогих циклов и перед возвратом; cancel не превращать в empty result. Retry вычисляет тот же результат из той же revision, не повторяет subtraction глубины над уже изменённой картой.

| Область | Read | Create/write | Update | Delete |
|---|---|---|---|---|
| Геометрия Relief в этом срезе | Явные captured inputs/envelopes | Compute нового immutable результата | Новый расчёт от новой revision, не mutation опубликованного envelope | Вычислительная операция ничего не удаляет |
| Persisted grades/templates | Owning repositories/library/Pack; exact public CRUD closure OPEN | OPEN у владельца persist/library | OPEN, включая invalidation при column change | OPEN, включая grade rays/instances/systems |
| Настройки mountains/ravines/pick/depths/grid | Capture из owning settings, exact public read OPEN | Owning settings CRUD OPEN | Owning settings CRUD OPEN | Owning settings CRUD OPEN |

Это disposition, **не исключение из обязательного CRUD** и не приёмка всего Relief. Перед R1 freeze пройти протокол: предъявить недостающий CRUD владельцу → его конкретный contract → сверка всей цепочки координатором → решение пользователя. Не добавлять искусственный Relief repository для compute-only helpers; неизвестные публичные CRUD/POJO остаются блокером соответствующей полной приёмки.

### 3.3a. Пооперационный реестр CRUD данных

Этот реестр уточняет предыдущую таблицу: compute, получение dependency envelope и пересчёт новой revision **не засчитываются** соответственно как Create/Read/Update/Delete хранимых данных. Для вычислительной подсистемы, не владеющей хранилищем, предъявляется CRUD настоящего владельца. Исключений для Relief пользователь не согласовал.

Фактические владельцы: геометрия и grade semantics — Terrain/Relief; library bodies/membership — TemplateLibrary; опубликованные tiles/sidecars — Pack с lifecycle Snapshot; cache plan envelopes — Planning identity/admission и Cache storage. Наличие repository показывает AS-IS persistence, но не закрывает публичный доменный контракт. Ни протокол, ни SQL-row, ни свободная функция не заменяют требуемый конкретный публичный класс с POJO I/O/Error из dataModel.

| Данные / операция | Подтверждённый класс/модуль/сигнатура или отсутствие | POJO входа, результата, ошибки / gate |
|---|---|---|
| Relief grades — **Create** | `application/worldData/persist/persistReliefGrades.py` содержит свободные persistence functions; `db/repositories/iReliefGradeRepository.py::IReliefGradeRepository.upsert_instance(self, row: ReliefGradeInstanceRow) -> None` и `upsert_system(self, row: ReliefGradeSystemRow) -> None` — async repository protocol | Модели `dataModel/terrain/relief/reliefGradeInstance.py::ReliefGradeInstance`, `reliefGradeSystem.py::ReliefGradeSystem` переиспользовать. Публичный Create class/module/full signature и Input/Result/Error POJO **OPEN R1-D-C**; SQL rows не target Input |
| Relief grades — **Read** | `application/worldData/relief/gradeCatalog.py::load_grade_instance(repo: IReliefGradeRepository, *, world_uid: str, grade_uid: str) -> ReliefGradeInstance | None` и `load_grade_system(repo: IReliefGradeRepository, *, world_uid: str, grade_system_uid: str) -> ReliefGradeSystem | None`, обе async свободные функции | Existing outputs из двух модулей выше; именованные Read request/result/error и concrete public class/module/full signature **OPEN R1-D-R**. Missing отдельно от failure; не выдавать SQL rows наружу |
| Relief grades — **Update** | Тот же repository upsert смешивает создание/обновление; отдельная принятая public update signature не подтверждена | Ownership/version/conflict и merge `cell_refs` по owning persist; Input/Result/Error и public class/module/full signature **OPEN R1-D-U**. Повторный compute не закрывает Update |
| Relief grades — **Delete** | `IReliefGradeRepository.delete_instances_for_world(self, world_uid: str) -> None` (async) — repository, не target публичная операция удаления по объёму | Требуется согласованный scope instances/systems/pack rays при invalidation; конкретный class/module/full signature и Input/Result/Error **OPEN R1-D-D**, совместно Relief/Pack/Snapshot. Не подменять scope-delete удалением всего мира |
| TemplateLibrary relief bodies — **Create** | `application/templateLibrary/reliefTemplateLibraryService.py::ReliefTemplateLibraryService.upsert_outline(self, outline: ReliefTemplate, *, source_file: str | None = None, pack_uid: str | None = None, template_uid: str | None = None, world_uid: str | None = None) -> ReliefTemplateRow` (async) | Input `dataModel/terrain/relief/reliefTemplate.py::ReliefTemplate`; output `db/models/reliefTemplate.py::ReliefTemplateRow` вне dataModel. Concrete Create request/result/error и отдельная семантика Create **OPEN R1-L-C** у TemplateLibrary |
| TemplateLibrary relief bodies — **Read** | Тот же класс: `get_by_uid(self, template_uid: str) -> ReliefTemplateRow` и `find_by_uid(self, template_uid: str) -> ReliefTemplateRow | None`, async | AS-IS `application/templateLibrary/reliefErrors.py::ReliefNotFoundError`; target Input/Result/Error из dataModel и full accepted signature **OPEN R1-L-R**. Read вызывает `ensure_canonical`, поэтому отсутствие write-effect не доказано. DAG должен получить admitted immutable template projection, не live row |
| TemplateLibrary relief bodies — **Update** | Тот же полный `upsert_outline` signature, что в Create; вызывает общий library write service при binding | Отдельные Update input/result/error, expected revision/conflict и class/module/full signature **OPEN R1-L-U** у TemplateLibrary. Общий upsert не считать автоматически двумя принятыми операциями |
| TemplateLibrary relief bodies — **Delete** | Тот же класс: `async delete(self, template_uid: str, *, world_uid=None) -> None`; `world_uid` в AS-IS не аннотирован | Именованные Delete input/result/error и типизированная полная target signature **OPEN R1-L-D**. Relief использует результат owning Library; не создаёт вторую библиотеку |

Для plan envelopes четыре операции storage принадлежат Cache, не Relief. Кандидат уже описан в общем плане: `application/cache/service/cacheService.py::CacheService.get[T](key: CacheKey[T]) -> CacheLookup[T]`, `create[T](entry: CacheEntry[T]) -> CacheCreateResult`, `update[T](entry: CacheEntry[T]) -> CacheUpdateResult`, `evict[T](key: CacheKey[T]) -> CacheEvictResult`, carrier `CacheFailure(CacheError)`. Это ссылка на owning контракт, **не самостоятельная аттестация**: R1-CACHE сверяет exact POJO-модули и Relief-envelope binding по [Cache public contracts](cache-public-contracts.md), включая create conflict, update unchanged/not-found/conflict и evict semantics. DAG вызывает CRUD, передаёт результат owning admission/compute; Relief не вызывает Cache. CRUD Pack artifacts/grade sidecars требует такого же четырёхоперационного evidence от Pack в R1-PACK, включая конкретные методы, POJO-модули и публичный write lifecycle; он не закрыт функциями gradeCatalog.

### 3.3b. Пооперационный реестр CRUD настроек

Настройки не создаются в `ReliefPlanProvider`: он потребляет frozen projection. Реальные semantic owners и existing POJO:

- Terrain/Masks: `dataModel/terrainMasks/worldTerrainMasks.py::{MountainsCategoryPolicy,RavinesCategoryPolicy}`; Terrain hills: `dataModel/terrain/hillPolicy.py::HillPolicy` и registry `dataModel/terrain/worldTerrainRegistry.py`.
- Relief pick: `dataModel/terrain/relief/worldReliefPickPolicy.py::{WorldReliefPickPolicy,ReliefContextPickPolicy,ObjectReliefPickPolicy}`. Владение семантикой Relief не означает наличие отдельного settings storage.
- Hydrology: `dataModel/hydrology/rivers.py::HydrologyRiversPolicy`, в том числе `channel_depth_for`; Relief получает resolved depths, а не владеет hydrology settings.
- Spatial grid: `dataModel/spatial/grid/gridSettings.py::SurfaceGridSettings`. Relief получает принятую grid projection и не создаёт второй grid settings service.

Физический host/world storage и его публичные per-policy операции ещё должны быть подтверждены владельцами в R1-S. Не объявлять строку SQL World или `ReliefPlanInput` новым settings POJO. Требование ниже применяется **к каждому из перечисленных семейств отдельно**; общая строка не объединяет CRUD разных владельцев в универсальный метод.

| Операция настроек | Известное / отсутствующее | Закрытие и доказательство |
|---|---|---|
| **Create** | Settings POJO перечислены выше. Конкретный публичный класс, модуль, полная create signature и отдельные Input/Result/Error POJO **OPEN R1-S-C** у Terrain/Masks, Relief pick host, Hydrology и Spatial | Каждый владелец предъявляет существующий либо proposed public Create, scope/world identity и эффект. Пользователь подтверждает фактического host для Relief pick. Не создавать в Relief копии foreign policies |
| **Read** | Capture получает source values; это не доказательство публичного Read. Class/module/full signature, request/result/error **OPEN R1-S-R** для каждого владельца | Передать через DAG нужные поля: gates/policies/declares/pick/templates в ReliefPlanInput; grid/z frame и depths в RiverReliefInput. Проверить revision, missing/default policy и immutable результат; никаких live accessors/callback reads внутри compute |
| **Update** | Новая captured revision не заменяет публичный Update. Class/module/full signature и Input/Result/Error **OPEN R1-S-U** для каждого владельца | Expected revision/conflict и invalidation Relief/cache/published outputs принимает владелец; результат через DAG. Не делать обновление чужих policies из Relief |
| **Delete** | Disabled masks/empty effects не означают удаление settings. Class/module/full signature и Input/Result/Error **OPEN R1-S-D** для каждого владельца | Различить remove override, missing и owning defaults; доказать последствия для capture/ref. Не вводить собственную семантику deletion/fallback |

R1-D/L/S/CACHE/PACK закрываются в порядке протокола: потребитель и необходимые поля → конкретный CRUD owner/API с полными сигнатурами и модулями всех POJO → точный Output→Input mapping → согласованный DAG route → проверка координатора → решение пользователя. Нужен запрос пользователя владельцам о недостающих контрактах; в рамках запрета рассылок этот список передаётся родительскому чату/пользователю документом, не отправкой новых сообщений. Если ноды ещё не определены, отметить OPEN binding без назначения NodeId. Отсутствие любого обязательного метода или POJO запрещает приёмку затронутого среза. Здесь не объявляются исключения ни для helper-only подсистемы, ни для storage, ни для settings.

## 4. Ответственность реализации и критерии отказа

| Класс / семейство функций | Допустимые зависимости и эффекты | Проверяемый критерий / отказ |
|---|---|---|
| `ReliefPlanProvider`, `GeoReliefPlanProvider` | Relief input + готовые typed dependencies; локальная геометрия/diagnostics | Те же inputs дают те же layout/heights; отказ при запуске чужого provider, Cache или SQL |
| `RiverReliefPlanProvider`, `GeoRiverReliefPlanProvider` | Relief + routes; single bed writer | Собственный terminal receiver исключён из spec; receiver притока может принадлежать bed основной реки. Overlapping beds merge min от pre-z. Отказ при reroute, повторном mountain build или foreign ref |
| `RiverReliefPlanner` | Публичный native вход; делегирует owning admission/compute | Caller не обходит proof. Отказ при создании отдельного маршрута публикации, расходящегося с registered path |
| `NativeRiverReliefPublicationJob` | AS-IS admission/diagnostic join/envelope; target разрез R1 | Exact F/routes proofs. Отказ target при прямом Water call или двойном publisher; до разделения этот класс не target PASS |
| `NativeRiverReliefJob` | Bed execution; текущий projection call подлежит разделению | Retained pre-z равны F, fine beds корректны; отказ target при прямом Terrain operation или чтении снятого base |
| `PreWaterTerrainJob` | Terrain-owned natural recipe и ready result; R1 согласует hosts/layout handoff | Tile-complete hills до window clipping; отказ при вторичном selection в L0/L2 либо скрытом чужом workflow |
| `MountainMaskMaterializer.apply_plan`, `ReliefContributor`, `MountainContributor`, `RavineContributor` | Применение ready effects к локальной L0 рабочей карте | Paint не перестраивает форму. Отказ при повторном pick/placement или публикации Pack из contributor |
| `SurfacePlanningAssembler`, `PlanningService`, `PlanRegistry`, `PlanDependencyReader` | AS-IS callers/dispatch; reader только готовые dependencies | Caller audit HIT/MISS; отказ target при сохранённом смешанном get_or_build workflow за фасадом |
| `TerrainBatchOrchestrator` | AS-IS L2 caller, изменения у Terrain | Проверить hills→следующие stages и effects в owning плане; не принимается как direct target, пока nested closure не завершена |
| `mountain_layout`, `light_relief`, `formPipeline`, collect/stamp/range/side helpers | Только алгоритм Relief; внешние ready facts по R1 | Сохранены UID, max-rise, seeded selection, форма/facing и порядок. Отказ при изобретении нод для внутренних стадий |
| `hillSelection`, `hillRaster`, `hillLayout`, `hillPlacement` | Existing Terrain algorithms и готовые policies/hosts | Whole hill fit, exclusion, seed/salt и window equivalence; отказ при новом независимом выборе для каждого окна |
| `reliefObjects` mountain/ravine/basin/river kernels | Локальные z computations, topology и ready recipes | Нет скрытого Climate fallback на target boundary; bounds и single writer сохранены |

Это перечисление не разрешает автоматический перенос всех соседних классов: transitive closure grade/discover/volume/paint в R0 остаётся отдельным обязательным audit у Terrain/Relief. При добавлении класса в implementation scope сначала дополнить его роль, dependencies/effects и критерий отказа. Отсутствие такой строки запрещает приёмку реализации.

Общие helpers (`coordinates/light/grid`, `terrain/noise`, `fine_topology`, fingerprint/encoding, terrain merge) вынести на отдельное рассмотрение владельцев без правок. Climate sampler и Terrain projection не объявлять общими helpers по одному факту reuse. Не менять imports/ownership ради косметического выравнивания каталогов.

## 5. Порядок исполнения и этапы поставки

Сохраняемый норматив PC-B/C/D: базовая поверхность → общий pre-river relief → hydrology routes → river beds → final water facts. River повторно не строит mountain/basin. Native GEO уточняет предшественников F/W/P2 и exact refs в owning плане; не заменять их baseline зависимостями. Light/full выполняются в принятом общем порядке, light до full. Для grade неизменен R41 mill→paint→один fill→pack; fill-only инвалидирует старый grade, но не запускает mill. Ветвление нужности grade, HIT/MISS и внешних стадий принадлежит DAG; внутренний алгоритм формы остаётся у владельца.

| Этап | Предусловие и работа | Файлы будущего среза / проверка / выход |
|---|---|---|
| **R0: closure и baseline** | Документировать каждый фактический entry до Relief, включая scripts/tests/native и L2 grade; сопоставить актуальный GEO и Terrain планы | `reliefPlanProvider.py`, `river/{publication,execution,beds}.py`, `naturalRelief.py`, `surfacePlanningAssembler.py`, `planProviders.py`, `preWater/terrainBaseJob.py`, `terrainBatchOrchestrator.py`, L0 contributors. Поиск usages + таблица trace; выход: каждый caller keep/split/remove и полная ответственность всех классов. Текущий §2 — старт evidence, не закрытие всего R0 |
| **R1: freeze** | R0; владельцы Relief/Terrain/GEO/Climate/Surface представляют exact public methods и POJO/Error, projection/admission cut, publisher и версии; R1-E замораживает OpenPipeline из §3.1a, R1-D/L/S/CACHE/PACK закрывают каждый CRUD из §3.3a–b | Owning модели `reliefPlanInput.py`, `reliefPlan.py`, `preparedTerrain.py`, GEO inputs/results, Planning contracts и конкретные public API/POJO-модули CRUD, предъявленные владельцами. Проверить одну операцию/I/O/E/DoD, отсутствие дублей и full generic chain; сверка координатора и решение пользователя. До них R2 запрещён |
| **R2: локальные owning порты** | Принятый R1 и отдельное разрешение кода; выделить accepted compute/admission, сохранить kernels, совместно убрать direct foreign calls | Relief provider/native файлы и принятые в R1 public modules; никаких выдуманных новых путей заранее. Тесты Relief/native beds/hills и typing fixtures в owning подпапках. Выход: public operation напрямую вызываема, нет Cache/world effects, согласованные diagnostics и refs |
| **R3: consumers и DAG binding** | Verified R2 + готовые Climate/Water/Terrain/Planning ports; разрешение владельцу DAG | Surface composition/DI, GEO final/source, L0/L2 callers и owning DAG-файлы меняют только их владельцы. HIT/MISS, no_extent, cancel, mismatch, no rivers и missing-template trace. Выход: прямые DAG calls, вся междоменная передача результатов через DAG, ни callback scheduler, ни второй executor |
| **R4: единый cutover и cleanup** | GEN-CUTOVER, GEO-ACCEPTED, Pack/Snapshot/source gates и явное решение пользователя | Удаление устаревшей orchestration и GEO legacy только после полного caller switch; повторный usages audit включая scripts/tests. Выход: один принятый путь, без compatibility fallback и без удаления пользовательских данных |

R0 можно выполнять параллельно документальным трекам Terrain/GEO/Surface/Climate. R2 независимых kernels допустим только после своего freeze и разрешения; изменение общих `reliefPlan.py`/`reliefPlanProvider.py` имеет одного writer на срез. Параллельная подготовка документов не разрешает распараллелить runtime routes→beds→final или повторить mountain selection.

## 6. Проверки этапов

Команды ниже — план будущего запуска из `backend`, **не результаты этой задачи**:

```powershell
.venv/Scripts/python.exe -B -m unittest tests.relief.test_relief_objects_z tests.relief.test_relief_mountain_stamp tests.relief.test_mountain_pass_builder tests.relief.test_passbuilder_review_fixes
.venv/Scripts/python.exe -B -m unittest tests.geo1.native_relief.test_beds tests.geo1.hill_hosts.test_hosts tests.geo1.support_sources.test_relief
.venv/Scripts/python.exe -B -m unittest tests.regions.test_open_land_hills tests.regions.test_terrain_hills_registry_cutover
```

R0 фиксирует исходные результаты этих групп до правок и выбирает существующие Planning/GEO integration tests по фактическому accepted binding. R2 добавляет только необходимые проверки изменённой границы; R3 проходит registered путь и настоящий HIT/MISS. Точный typing scope/команда принимается в R1 после определения public modules; ненулевой exit code без ожидаемых диагностик не evidence.

Обязательные сценарии: одинаковые seed/revision → одинаковые layout/z/ref; mountain extent не зависит от bake tile; clip окна не выбирает hills заново; no-river сохраняет surfaces и empty beds; собственный receiver исключён из spec (основная река вправе менять bed в точке впадения притока), overlapping paths не вычитают depth дважды; wrong world/frame/version/ref и подмена routing inputs отвергаются до эффекта; несколько независимых diagnostic failures сохраняют порядок и concrete owner; cancel не возвращает success; upstream diagnostics не теряются/не эмитируются дважды. Смена wire/fingerprint проверяется encode/decode и объяснённым diff fixtures, не механической регенерацией. Frozen POJO проверяются вместе с вложенными данными и revalidation.

При любом несоответствии принятому runtime поведению остановить зависимый срез. Не исправлять fallback, геометрию или настройки под видом DAG/error migration. Сервер, bake мира и SQL в этой документальной задаче не запускать.

## 7. Зависимости для общего графа и handoff

| Соседний план | Требуемый результат | Что получает сосед |
|---|---|---|
| `generator-dag-transition-responsibilities.md`, GEN-DAG-1 / node registry | GEN-CONTRACTS и утверждённое место операций; GEN-PORTS после R2 | Exact Relief public I/O/Error, disposition mixed calls и порядок; без назначенных NodeId |
| `generator-public-surface-planning.md` | Captured input ownership, cache identify/admit/evaluate split, единый publisher | Relief/RiverRelief results и refs; Surface не запускает чужие операции |
| `geo-1-designed-water.md` | Native routes/F/W/P2 и снятие base; GEO-LEGACY-76/92/93; G10-A acceptance | Post-bed heights и bed records для final/source с exact source provenance |
| `geo-river-routing-diagnostics-d1.md` | Concrete diagnostics/carrier и reporting disposition | Сохранённые outcomes/continuations и перенос diagnostics до fingerprint |
| [Terrain transition](terrain-dag-transition.md#43-пакет-междоменных-handoff) | Prepared natural/hill hosts, projection и L2 boundary; единый mountain layout | Сохранённые локальные helpers и готовые relief geometry, без нового Hills API; конкретные пересечения — §9 |
| [Climate transition](climate-dag-transition.md#5-междоменные-mapping-и-неизменный-порядок) | Ready elevation facts вместо скрытого sampler/pole pass | Точные потребности selection, без Climate orchestration внутри Relief; конкретный callback — §9 |
| `world-generation-plan-dependency-graph.md` | Применимые publication/Pack/Snapshot/cutover gates | Этот документ даёт локальные рёбра подготовки, но не редактирует и не переутверждает общий граф |

Hard dependency: R0→R1→R2→R3→R4; внешние public contracts→R1, verified ports→R3, production gates→R4. Существующие accepted решения не переоткрываются без изменения затронутой границы.

Пакет §2–§7 предназначен назначенному координатору `Between domain operations`, thread `01a218a4-bfc5-7012-b18b-8ed986cc786d`, затем пользователю по [правилу координации](../rules/interdomain-contract-coordination.mdc). В этой задаче рассылка запрещена: пакет сохранён для передачи через пользователя/родительский чат, сообщений координатору не отправлено. Локальный документ и review не заменяют его проверку общей цепочки.

## 8. Условия приёмки и статус

Применять [единый checklist](../rules/review-checklist.mdc) и [review process](../rules/review-split.mdc), включая примеры A–D: field vs relation vs schema diagnostics, exact collector admission, сохранение типов в helper/callback и точные typing negatives. Не копировать чужие issue types только ради формы.

На текущем срезе подтверждены AS-IS symbols, внутренняя природа hills/mountain kernels, места смешанной orchestration и native legacy/proof gaps. **OPEN:** полная transitive closure grade/L2, concrete target signatures/error POJO/CRUD, совместное решение по sampler/projection/Water admission, единственному layout/publisher, координаторская проверка и решение пользователя. Любой такой OPEN означает отказ в приёмке implementation-ready плана соответствующего среза. Документ пригоден для последовательной подготовки R0/R1, но не разрешает runtime-реализацию.

Отдельное ревью выполняется после сохранения документа; его результат сообщается в диалоге без отдельного файла отчёта. Runtime, code tests, production cutover и пользовательская приёмка этой записью не объявляются выполненными.

<a id="responsibility-overlaps"></a>
## 9. Пересечения ответственности

Адресная сверка 2026-12-12 по поручению пользователя. Ниже — дополнение к [AS-IS §2](#2-подтверждённый-as-is-и-disposition), а не второй инвентарь алгоритмов. Номера строк относятся к прочитанному checkout. **AS-IS** означает найденный вызов; **предложение** не принято координатором/пользователем. Наличие нескольких владельцев разных частей цепочки не считается конфликтом. Подтверждённых взаимоисключающих заявок соседних планов на один алгоритм здесь не обнаружено; обнаружены повторные точки вычисления, прямые внешние вызовы и незамороженные владельцы публичных операций.

### 9.1 Relief ↔ Terrain: mountain preparation и hills

**AS-IS, повторная точка вычисления.** [Relief `_plan_relief`, строка 97](../../backend/app/application/worldData/generators/terrain/relief/planning/reliefPlanProvider.py:97) вызывает `mountain_layout`, затем `light_relief` (100). [Terrain `PreWaterTerrainJob.__init__`, 74–77](../../backend/app/application/worldData/generators/terrain/planning/preWater/terrainBaseJob.py:74) вызывает те же функции и сохраняет layout/light в `PreparedNaturalTerrain` (130). Relief возвращает их в `ReliefPlan`; Terrain строит natural preparation, protection и hills. Это две точки **вызова одного kernel**, не доказанное дублирование его реализации и не доказательство двойного исполнения в одном production run. Но target «одно planning решение» нельзя закрыть одним лишь одинаковым seed.

**Рекомендуемая граница / OPEN R1-E с Terrain:** одно owning Relief решение → DAG → Terrain preparation; Terrain получает ready layout/light/protection по принятому контракту, не выбирает mountains повторно. Сверить identity/ref и судьбу обоих callers: [наш §3.1a](#31a-открытые-pipeline-одна-операция-прямой-вызов-и-именование), [Terrain §2](terrain-dag-transition.md#2-as-is-проверенные-маршруты-и-disposition), [§4.3](terrain-dag-transition.md#43-пакет-междоменных-handoff) и [§5.1](terrain-dag-transition.md#51-уточнение-линейности-и-openpipeline). Terrain уже предлагает отделить mixed preparation и не вводить общий NaturalTerrainOpenPipeline до доказательства отдельной операции — противоречия с Relief нет. Exact публичный результат этой передачи пока OPEN.

**Обычная зависимость, не конфликт владения hills.** [PreWaterTerrainJob._prepare_revision, 120–125](../../backend/app/application/worldData/generators/terrain/planning/preWater/terrainBaseJob.py:120) выбирает hills по готовым hosts и exclusions; `_tile` (143) применяет resolved hills. Hills входят в аудит Relief как geometry helpers, но публичной Hills-операции или отдельного durable owner этот план не вводит. Terrain сохраняет natural/window вычисление, Relief сохраняет mountain/ravine kernels. Семантика clipping, seed и whole-footprint admission — [наш §4](#4-ответственность-реализации-и-критерии-отказа), [Terrain §5.1](terrain-dag-transition.md#51-уточнение-линейности-и-openpipeline). Общие kernels отдельно, без переноса файлов.

### 9.2 Relief/Terrain ↔ Landcover: hosts для hills

**AS-IS, скрытый внешний запуск.** [PreWaterTerrainJob.__init__, 69–70](../../backend/app/application/worldData/generators/terrain/planning/preWater/terrainBaseJob.py:69) создаёт `PreWaterHillHostJob` и читает `resolved_hill_policies`; `_prepare_revision` вызывает `project_tile` (120), `_tile` — `project` (138). [Landcover `PreWaterHillHostJob`, 61–88](../../backend/app/application/worldData/generators/terrain/landcover/planning/preWaterHillHosts.py:61) определяет policies и host keys; он не рассчитывает hill heights. Направление: Landcover `(FineXY,TerrainKey)` + `(TerrainKey,HillPolicy|None)` → Terrain selection/height application; Relief mountain/ravine geometry определяет protected/excluded cells.

**Предложение согласовано по направлению, API OPEN:** Landcover считает hosts, DAG передаёт полный готовый результат Terrain. Самостоятельный запуск Landcover из Terrain убирается, hills не переносятся в Landcover. Причина OPEN — existing `PreWaterHillHostPlanner.prepare` (104) не доказывает полноту результата с policies, которые Terrain сейчас читает отдельно у job. Сверить с Landcover/Terrain complete coverage, pre-water revision и отсутствие цикла через final water. Связи: [наш §3.2](#32-типы-reuse-и-mapping), [Landcover §4.2](landcover-dag-transition.md#42-пакет-для-координатора--open-без-выдуманных-методов), [§4.3](landcover-dag-transition.md#43-линейная-операция-и-точные-условные-имена-openpipeline), [Terrain §2](terrain-dag-transition.md#2-as-is-проверенные-маршруты-и-disposition). Владельцы алгоритмов не спорят; незавершён публичный handoff.

### 9.3 Relief ↔ Climate: elevation sampling и pole fallback

**AS-IS, внешний вызов в callback.** [naturalRelief.mountain_layout, 34–36](../../backend/app/application/worldData/generators/terrain/relief/planning/naturalRelief.py:34) передаёт в mountain collection callback `typical`, вызывающий [ClimatePlanSampler.sample, 59](../../backend/app/application/worldData/generators/climate/planning/climatePlanSampler.py:59). Climate считает `typical_elevation_z`; Relief использует его для выбора mountain entries. Это не новый климатический алгоритм в Relief, но caller запускает чужую операцию за callback. Старый [apply_relief_objects_z, 29](../../backend/app/application/worldData/generators/terrain/reliefObjects/applyReliefObjectsZ.py:29) дополнительно выбирает pole fallback, когда поле не передано; его production caller здесь не подтверждён.

**OPEN с Climate:** ready samples/fields → DAG → Relief selection; точный bounded input, scope/ref/error и возможный pure-helper reuse должны быть приняты отдельно. Не создавать per-cell ноды и не копировать Climate sampler в Relief. Решение запуска Climate — DAG, вычисление Climate — Climate, mountain selection — Relief. См. [наш §3.1a](#31a-открытые-pipeline-одна-операция-прямой-вызов-и-именование) и [Climate §5](climate-dag-transition.md#5-междоменные-mapping-и-неизменный-порядок): соседний план явно требует ready results и отдельной проверки helper-классификации. Это согласующаяся декомпозиция, не конфликт владения.

### 9.4 Relief ↔ GEO/Water ↔ Terrain: native river beds, admission и projection

**Обычная предметная зависимость:** GEO/Water определяет воду/routes/receivers, Relief пишет bed heights, Hydrology final вычисляет water facts по actual beds. [river_beds, 18](../../backend/app/application/worldData/generators/terrain/relief/planning/river/beds.py:18) возвращает owning `RiverBedRecord`; [Hydrology river_roles, 19](../../backend/app/application/worldData/generators/hydrology/planning/assembly/final/riverFacts.py:19) проверяет join по UID и вычисляет roles; [build_source_payload, 18 и 39](../../backend/app/application/worldData/generators/hydrology/query/sourceAssembly.py:18) собирает canonical source и bed evidence. Final/source не получают право повторного carve. [GEO transition §1](geo-1-dag-transition.md#1-классы-генерации) прямо оставляет изменение высот Relief, а [§4](geo-1-dag-transition.md#4-порядок-перехода-и-проверка-результата) требует results routes→river→final для source: конкурирующей заявки на bed writer нет.

**AS-IS, два прямых междоменных вызова:** [NativeRiverReliefPublicationJob.publish, 52](../../backend/app/application/worldData/generators/terrain/relief/planning/river/publication.py:52) вызывает [FineWaterPublicationJob.admit_result, 36](../../backend/app/application/worldData/generators/hydrology/water/planning/fine/publication.py:36); затем [NativeRiverReliefJob.plan, 35](../../backend/app/application/worldData/generators/terrain/relief/planning/river/execution.py:35) вызывает [CoarseSurfaceProjectionJob.project, 19](../../backend/app/application/worldData/generators/terrain/planning/projection/coarseSurface.py:19). Water проверяет свой envelope; Relief проверяет согласованность routes/retained heights и считает fine beds; Terrain считает coarse projection с fine overlay. Native `publish` также собирает diagnostics и ref, но не пишет Pack/мир.

**Спорный разрез, не принято:** [наш §3.1a](#31a-открытые-pipeline-одна-операция-прямой-вызов-и-именование) предлагает DAG→Water admission→Relief compute→Terrain projection→Hydrology final. Нужно сверить с GEO, Terrain и Planning, какой owning typed результат Relief существует **до** projection и кто собирает итоговый RiverReliefPlan/envelope. `TerrainProjectionPlanner.project_coarse` (52 того же файла) — найденная API-кандидатура, а не доказательство принятого DAG-порта. Не отдавать эту сборку ноде как доменный алгоритм и не создавать зеркальный DTO. [Terrain §4.3](terrain-dag-transition.md#43-пакет-междоменных-handoff), [GEO §3–4](geo-1-dag-transition.md#3-существующие-классы-и-точки-переноса), owning [GEO-1, GEO-LEGACY-63/64/76/93](geo-1-designed-water.md) задают gate. Текущий `GeoRiverReliefPlanProvider.build` [190–199](../../backend/app/application/worldData/generators/terrain/relief/planning/reliefPlanProvider.py:190) ещё читает `routes.payload.base`; отсутствие native cutover нельзя скрыть новой вывеской OpenPipeline.

### 9.5 Relief ↔ Planning/Surface: publisher, dispatch и порядок

**AS-IS, смешанная orchestration:** [SurfacePlanningAssembler.prepare, 71–80; prepare_geo, 111–120](../../backend/app/application/worldData/planning/composition/surfacePlanningAssembler.py:71) выбирает последовательные calls Relief→Routes→RiverRelief→Final через `_build/get_or_build`. [PlanningService._build, 165–185](../../backend/app/application/planning/service/planningService.py:165) dispatch-ит provider, создаёт envelope и пишет cache. Отдельный native [NativeRiverReliefPublicationJob.publish, 30](../../backend/app/application/worldData/generators/terrain/relief/planning/river/publication.py:30) сам строит envelope. Это две существующие архитектурные точки сборки wrapper; одновременная публикация одной revision в production этой проверкой не доказана.

**OPEN единый publisher и переход:** Relief считает свой result/diagnostics, Planning владеет contract identity/admission, Cache хранит, DAG выбирает compute/cache lifecycle и очередь самостоятельных операций. [Planning §2–4](planning-dag-transition.md#2-подтверждённый-as-is-и-callers) уже запрещает перенос прежнего workflow в Surface pipeline; [§4.1](planning-dag-transition.md#41-одна-операция-и-точное-имя-openpipeline) задаёт его новое предложенное имя. Сверить это с owning GEO-LEGACY-92/93, где описан registered путь через старый assembler: staging миграции не должен превратить legacy assembler во второй target orchestrator. Это различие уровня/этапа документов, а не автоматически доказанное противоречие нормативов. Наши [§3.2](#32-типы-reuse-и-mapping), [§5 R1/R3](#5-порядок-исполнения-и-этапы-поставки) оставляют решение координатору и пользователю.

### 9.6 Relief ↔ Masks/Materialization: применение frozen light effects

**Обычная зависимость:** [ReliefContributor.apply, 11](../../backend/app/application/worldData/pack/bake/lightGrid/contributors/relief.py:11) читает frozen base и меняет локальный compose; [MountainMaskMaterializer.apply_plan, 22](../../backend/app/application/worldData/generators/terrain/mountains/materializer.py:22) применяет frozen mountain cells, не выбирает mountains заново. Relief считает layout/z/facing; contributor наносит их на requested tiles; Pack владеет writer/publication. Общий [compose_light_grid, 23](../../backend/app/application/worldData/pack/bake/lightGrid/bake.py:23) вызывает разные contributors — смешанную очередь нельзя оставить скрытой за Relief pipeline. Здесь нет оснований переносить весь L0 compose в Relief.

Порядок и вывод: [наш §2 и §4](#4-ответственность-реализации-и-критерии-отказа), [Masks §2](masks-dag-transition.md#2-as-is-фактические-вызовы-и-порядок), [Materialization §2–3](materialization-dag-transition.md#2-as-is-проверенные-вызовы-порядок-и-эффекты). Сверить direct DAG boundary ready effects→owning materialization с Masks/Materialization; отдельный public pipeline для каждого contributor не предполагается. Локальный paint остаётся внутри одной принятой операции; выбор самостоятельных стадий — DAG.

### 9.7 Relief ↔ TemplateLibrary/Surface: template read и frozen projection

**Нормальная зависимость с незакрытой revision-гарантией:** [TemplateSnapshotLoader.load_relief, 115](../../backend/app/application/templateLibrary/templateSnapshotLoader.py:115) читает библиотечный snapshot; [load_relief_templates_for_world, 19–24](../../backend/app/application/templateLibrary/loadReliefTemplatesForWorld.py:19) извлекает bodies; [PackMaterializationOrchestrator._materialize_l0_pack, 174–175](../../backend/app/application/worldData/pack/bake/l0/packMaterializationOrchestrator.py:174) передаёт их в `mountain_template_inputs`, затем capture. Library выбирает effective library records и проверяет их; Surface создаёт frozen projection; Relief делает pick/stamp, не выполняя live read.

**OPEN с Library/Planning:** exact read result/ref→`MountainTemplateInput`, missing required member против existing member с None recipe; независимые `load` и `load_relief` не объявлять одной атомарной revision. Mixed read→capture→planning запускает DAG. Это не право Relief реализовать library CRUD. Ссылки: [наш §3.3a](#33a-пооперационный-реестр-crud-данных), [TemplateLibrary §2–3](template-library-dag-transition.md#2-подтверждённая-as-is-цепочка), [§5.1](template-library-dag-transition.md#51-crud-данных--четыре-отдельные-операции). По прочитанным планам владельцы согласуются; exact публичный read и mapping ещё не приняты.

### 9.8 Relief ↔ Persist/Pack/Materialization: grade data и commit

**AS-IS, owning values против storage-effects:** [persist_relief_grades, 113](../../backend/app/application/worldData/persist/persistReliefGrades.py:113) читает prior refs, пишет systems/instances через repository в persist pass. [L0 `_persist_bake_relief_grades`, 301–308](../../backend/app/application/worldData/pack/bake/l0/packMaterializationOrchestrator.py:301) передаёт instances; [persist_detailed_grades, 116–128](../../backend/app/application/worldData/pack/bake/detailed/detailedBakeRefine.py:116) передаёт также systems. Это различие callers, **не установленная потеря данных**: соответствующие producer сценарии надо проверить до изменения. Relief определяет grade semantics/membership, storage helper делает mapping/merge/write, Pack хранит tile/sidecar, Snapshot/Pack lifecycle определяет публикацию.

**Не отсутствующий semantic owner, а OPEN публичный CRUD/lifecycle:** [Persist §2.4](persist-dag-transition.md#24-relief-writer-и-read-helpers), [§5](persist-dag-transition.md#5-target-границы-и-обязательный-пакет-координатору) не объявляют отдельный Persist-домен и требуют owning Relief storage handler. Это согласуется с [нашим §3.3a R1-D](#33a-пооперационный-реестр-crud-данных). Совместно с Persist/Materialization/Pack определить concrete C/R/U/D, scope deletion/invalidation, UOW/retry и outcomes без открытия repository DAG. [Materialization §5.1](materialization-dag-transition.md#51-отдельный-crud-gate-данных-и-настроек) оставляет те же OPEN. Формулировка «Relief/Persist» не заменяет назначение конкретного public class до freeze. Helpers row mapping/bulk не менять и не превращать в ноды.

### 9.9 Relief ↔ Regions: observations из pre-river высот

**AS-IS, read/aggregation, не повторный relief compute:** [regions/factConsumers/relief.py::contribute, 9](../../backend/app/application/worldData/regions/factConsumers/relief.py:9) читает `context.terrain.relief_z`, собирает mean/flatness и возвращает `ReliefFacts`; при missing cells возвращает None. Regions владеет агрегацией фактов для scoring, Relief — исходными высотами. Этот конкретный adapter не вызывает Relief provider, не пишет z и не доказывает скрытый запуск генерации; неизвестность не превращается в zero/default.

**OPEN bounded handoff:** проверить provenance pre-river surface и lifetime working view во всей callback closure, не переносить вычисление mean/flatness в отдельный Relief generator без основания. Готовые данные/наблюдения через DAG, локальная Regions aggregation после них. [Regions §2](regions-dag-transition.md#2-as-is-конкретные-цепочки-и-disposition) и [§3.2](regions-dag-transition.md#32-ответственность-классов) выделяют callback issue всей цепочки; [Landcover §4.2](landcover-dag-transition.md#42-пакет-для-координатора--open-без-выдуманных-методов) требует ready observations. Сверить с ними exact result owner и scope; [наш §3.2](#32-типы-reuse-и-mapping) не создаёт копию `ReliefFacts`.

### 9.10 Решения, которые эта сверка не принимает

Реальные OPEN: единственная mountain preparation (§9.1); hosts+policies handoff (§9.2); Climate sampling boundary (§9.3); разрез native admission/bed/projection и итоговый result owner (§9.4); один envelope publisher и переход с registry dispatch (§9.5); concrete CRUD/revision/lifecycle (§9.7–9.8). Ни один из них не принят локально. Exact proposals с отсутствующими кодом/POJO обозначены в §3.1a и §3.3a–b; их реализации в checkout не предполагаются. Соседние планы теперь найдены и связаны выше; отдельного `hydrology-dag-transition.md` нет, owning сосед — `geo-1-dag-transition.md` и GEO-1.

Критерии [OpenPipeline §3.1a](#31a-открытые-pipeline-одна-операция-прямой-вызов-и-именование), [CRUD данных §3.3a](#33a-пооперационный-реестр-crud-данных), [настроек §3.3b](#33b-пооперационный-реестр-crud-настроек) сохраняются. Общие helpers остаются предметом отдельного review без правок. Любой pipeline оставляется только как одна линейная операция с единым I/O/E/DoD и прямым вызовом DAG; mixed и внутридоменное межоперационное управление — DAG. Следующий шаг — пакет R1 указанным владельцам через разрешённую пользователем координацию; данная задача сообщений не отправляет и соседних файлов не меняет.
