# Publication — архитектура этапа 1: full-stage guards

2026-11-29. Единая редакция для проверки и последующей реализации. Заменяет накопленные альтернативные требования этого документа. Код/SQL не меняются. Publication — инфраструктурная часть Snapshot, owner operation lifecycle/transaction acknowledgement; Artifacts — owner stage authority и physical lifetime.

## 1. Scope, источники и статус

В scope: reuse existing local writer-chain predicate; same-scope local/full guards для operation transitions; cancel; constructor wiring; совместимость atomic seal/completion. Публичные stage методы, acquisition/release stage facts и worker drain реализует Artifacts по [owning resolution](artifacts-stage-recovery-owning-resolution.md), §§2–8, M01–M17/C01–C05.

OUT: process death/restart takeover, Windows/Linux gates/witnesses, finalizer, successor, новый cancellation workflow, Source/Pack completion, generator/gameplay, новые DAG nodes, production activation и общий GC redesign. [Отложенный план](artifacts-stage-finalization-deferred.md) и [этап 2](artifacts-stage-finalization-unified-contract.md) не prerequisites этапа 1.

Источники семантики: [Snapshot ТЗ](../../docs/tz_world_snapshot.md), разделы staged artifacts, operation lifecycle и terminal/unknown; actual leaseStore/catalogStore/holderStore/operationStore/commitScope. Критерии: [dag-generator-interface](../rules/dag-generator-interface.mdc), [координация](../rules/interdomain-contract-coordination.mdc), implement-plan. План задаёт delivery/wiring, не заменяет ТЗ.

Решение пользователя, возвращённое 2026-11-29: после confirmed close full blocker даёт OperationBusyError немедленно, в том числе при здоровом работающем owner; local-only blockers ожидаются. Различение live/failed owner не вводится. Выбор поведения не переоткрывается, но не означает runtime PASS или общей архитектурной приёмки.

AS-IS: cancel ждёт только local writers; full-stage store/drain отсутствуют. Existing writer имеет два local участка с промежутком. Catalog seal требует local writer/hold и владеет своей transaction. Предлагаемые additions ниже ещё не implemented. Reader extraction и точное interdomain wiring — PROPOSED до Artifacts/координаторской сверки. Сама консолидация не code-go.

## 2. Требования и единственные контракты текущего слоя

| ID | Требование / основание | Критерий отказа |
|---|---|---|
| R1 | Любой NEW operation transition, перечисленный в §5, проверяет все local/full acquisitions в том же UOW до effects; READY observation не proof | Latest read вместо scoped check, фильтр только current fence/stage/link |
| R2 | Один existing local query/validator для catalog и operation store; без constructor cycle | Копия SQL/predicates или operationStore → catalog → operationStore |
| R3 | Новые operation hold releases и cancellation terminal — один confirmed commit | Раздельный commit, release при pending/unknown |
| R4 | Own local/full claim release не требует operation-wide drain | Self-deadlock, release до owning worker drain |
| R5 | Constructor authority graph общий; no default/no-op/hot-rebind | Другой access/registry/coordinator либо fake drain |
| R6 | Исторический terminal/completion не означает текущий hold/drain | Новая mutation на replay, утрата evidence после cancel/GC |
| R7 | Full blocker → Busy; local-only → wait; unknown сохраняет категорию | Busy как proof close/trigger retry, timeout release |
| R8 | Stage seal и exact completion атомарны; handle остаётся internal | Standalone seal затем evidence, provisional result как confirmed |

Все пути ниже относительно backend/app. Existing публичная cancellation boundary неизменна по форме:
- application/publication/service/operationLedger.py: async OperationLedger[R].cancel(operation_id: EntityUid, fence: int) -> OperationRecord[R].
- application/artifacts/storage/artifactLeases.py: async IArtifactLeases[R].cancel(operation_id: EntityUid, fence: int) -> OperationRecord[R]; concrete SqliteArtifactLeases[R].
- application/artifacts/staging/artifactStaging.py: async ArtifactStagingService.cancel(operation_id: EntityUid, fence: int) -> OperationRecord; existing validation/log policy.

Новых публичных POJO/enums/errors этот слой не создаёт. Existing OperationRecord[R], OperationCancelled, OperationCancellationReason.REQUESTED, OperationLeaseRef, ArtifactRef, StagingReservation сохраняют owning модули и validation. StageAttemptPermit/StageWriteClaim и stage errors определены только Artifacts; копии в Publication запрещены.

**Full predicate**, owner Artifacts, application/artifacts/storage/stageAttemptStore.py:
```python
async def is_drained(self, scope: CommitReadScope, operation_id: EntityUid) -> bool: ...
async def assert_drained(self, scope: CommitScope, operation_id: EntityUid) -> None: ...
```
IStageExecutionDrain; concrete db/repositories/sqlite/artifacts/stageExecutionDrain.py::SqliteStageExecutionDrain(access: ScopedSqliteAccess). Stateless scoped read без wait/commit/worker management. Все acquisitions операции, включая historical fences, completed без release и acquisition без reservation. Подтверждённый active → False/OperationBusyError; corrupt/unknown → owning fault, не drained. Exact implementation/authority проверяются, identity разных stateless wrappers не требуется.

**Local predicate**, PROPOSED extraction для R2, db/repositories/sqlite/artifacts/writerClaims.py:
```python
class SqliteArtifactWriterClaims:
    def __init__(self, access: ScopedSqliteAccess) -> None: ...
    @property
    def access(self) -> ScopedSqliteAccess: ...
    async def read_active(
        self, scope: CommitReadScope | CommitScope,
        operation_id: EntityUid | None = None,
        artifact_id: EntityUid | None = None,
    ) -> tuple[ArtifactWriterClaimRow, ...]: ...
```
Перенос exact existing SqliteArtifactCatalog._writers query/chain validation, не новый алгоритм. Existing row из db/models/artifacts/leaseRows.py не копируется. Optional filters сохраняют existing catalog consumers; lifecycle calls передают operation_id и не задают artifact/fence filters. Invalid chain → PublicationInfrastructureError; scope/IO/unknown сохраняют категории. Reader не принимает решения transition и не пишет данные. Catalog._writers становится делегированием; старый query удаляется в том же cutover. New class оправдан единственным stateless reader без зависимости от operations/catalog. Не расширять SqliteOperationArtifacts: он остаётся reader holds.

**Seal compatibility**, stage 1: IStageAttemptStore.seal_stage(claim: StageWriteClaim, reservation: StagingReservation) -> ArtifactRef, async. SqliteArtifactCatalog.seal_in_scope(scope: CommitScope, reservation: StagingReservation) -> ArtifactRef, async; provisional, без commit. Exact signatures M07/M14 принадлежат Artifacts. StageLocalWriter и трёхаргументный seal этапа 2 не реализуются этим планом.

## 3. Exact construction и границы классов

Required keyword additions к существующим constructors:
- SqliteOperationStore[R](commits, access, codec, evidence, artifacts, *, record_model, stage_drain: IStageExecutionDrain, writer_claims: SqliteArtifactWriterClaims). Типы unchanged параметров — actual constructor; typed read-only property writer_claims(self) -> SqliteArtifactWriterClaims возвращает ровно переданный dependency.
- SqliteArtifactCatalog(scopes, operations, artifacts, *, writer_claims: SqliteArtifactWriterClaims).
- SqliteArtifactLeases[R](scopes, operations, artifacts, *, stage_drain: IStageExecutionDrain).
- SqliteArtifactHolders(scopes, operations, artifacts, history, *, stage_drain: IStageExecutionDrain).
- SqliteStageAttemptStore[R](scopes, operations, catalog, *, stage_drain: IStageExecutionDrain) — Artifacts C04, без backend/gate.

Оба existing nested construction sites, SqliteArtifactLeases.__init__ и SqliteArtifactHolders.__init__, создают catalog с writer_claims=operations.writer_claims. External catalogs получают тот же reader из composition. Catalog требует reader.access is scopes.access и reader is operations.writer_claims. Reader property без setter; не менять после construction. Новый mutable registry/cache/locks не допускается.

Assembly: scopes/access → local reader и full-drain adapter → operation store → catalogs → attempts/leases/holders → existing backend/registry/verifier/writer. Operations не зависит от catalog/attempt store. Full adapters могут быть разными stateless instances с exact same access/predicate; same-instance requirement на full adapter запрещён.

Сохраняются checks operations._commits is scopes.commits, operations._access is scopes.access, catalog._operations is operations, catalog._artifacts is operations._artifacts, artifact reader._access is scopes.access, access.registry is commits.registry; history для holders в том же graph. Record model/codec/result binding identities неизменны. Все constructor mismatches — fail-fast TypeError/ValueError по existing composition policy, до IO; runtime scope checks остаются обязательными. Private concrete links не выходят в generic services/DAG.

| Класс / роль | Допустимые зависимости и effects | Отказ |
|---|---|---|
| SqliteArtifactWriterClaims | access; scoped query/chain validation | Writes, lifecycle policy, дублированный query |
| SqliteStageExecutionDrain | access; Artifacts authoritative full predicate | Physical wait, свой commit/authority |
| OperationLedger / ArtifactStagingService | Existing validated delegation и post-outcome log | Retry loop, foreign finalizer, success log на Busy |
| SqliteOperationStore / SqliteArtifactLeases | Existing lifecycle/terminal UOW плюс readers | New terminal/release до обоих guards |
| SqliteArtifactCatalog | Existing catalog/lease predicates, local reader, scoped seal | Второй completion commit, own full-drain requirement при seal |
| SqliteArtifactHolders | Existing hold chain/handoff, catalog, full guard/history | Current-fence-only operation guard, усиление subset/retention семантики |
| SqliteStageAttemptStore / writer / verifier / backend | Owning Artifacts M/C; stage facts/physical lifetime отдельно | Publication забирает physical proof; scope переносится в worker |
| SqliteOperationArtifacts | Existing active holds reader | Использование refs как stage completion/drain proof |
| CommitStore/registry/access/driver/GuardedConnection | Existing UOW/ACK/quarantine/lifetime | Второй coordinator, false ACK, wait physical drain под SQL |
| Evidence/codec/result binding | Existing terminal validation/encoding | Stage completion добавляется в R, ослабляется evidence |
| Log/factories | Existing sink и exact graph assembly | No-op defaults, другой graph, ложный rollback после log fault |

## 4. Единственный cancel порядок и Error

1. Existing validation и first write UOW: integrity/record → exact fence → existing terminal replay либо cancellation evidence → close admission. Result не выдаётся до ACK.
2. Вне write UOW читать full predicate. False → OperationBusyError без hold release/нового terminal. Fault/unknown → исходная категория. При full drained проверить local writers; если local-only busy — existing wait, перед следующей итерацией снова full check. Никакого timeout release/recovery/owner-status marker.
3. Final write UOW: перечитать integrity/fence/terminal. Existing valid terminal возвращается исторически без новых writes; stale fence не обходится.
4. Для NEW cancellation повторить closed admission/applicable evidence, ВСЕ local claims и full assert_drained, затем held refs/hold-chain/fence integrity до первого release. Direct operation без admission допустима только по authoritative lifecycle policy с отсутствием противоречащих staging facts; synthetic lease/admission не создаётся.
5. Existing operation hold releases и record_terminal(OperationCancelled(...REQUESTED)) в одном UOW. Confirmed commit → validated OperationRecord[R]. При confirmed rollback нет новых effects этого UOW; unknown не означает отсутствие effects.

Existing malformed/stale/missing errors старого cancel не нормализуются новым carrier: stale fence остаётся ValueError; broken chains/scope → PublicationInfrastructureError; unknown → UnknownCommitOutcome; invocation cancellation → CancelledError с existing ACK/cleanup semantics. Busy не proof close, не terminal и не разрешение другого CALL. Local/full own release errors следуют Artifacts §5 (включая live drain carriers), не превращаются в успешный drain.

ArtifactStagingService emit LEASE_RELEASED только после existing matching OperationCancelled; Busy/unknown не создают success log. Post-commit log failure не откатывает terminal. Ledger не делает дополнительный latest read или retry.

## 5. Consumer inventory и scoped order

| Actual метод | Required delta / результат |
|---|---|
| leaseStore.finish_preparation | Existing writable → local/full guard в одном UOW → exact sealed/held set → close/READY; blocker Busy, без READY |
| leaseStore.cancel | Только §4; final guards до любого operation hold release |
| holderStore.release, OperationHolder branch | Binding/fence/closed → operation-wide local/full guard → append release; убрать current-fence-only local фильтрацию |
| holderStore.handoff | Existing APPLYING/lease/retention checks → local/full guard → первый destination append; outer caller owns commit; subset semantics сохраняются |
| operationStore.claim_publication | Before NEW READY→APPLYING local reader + full guard; existing terminal/busy ветви без изменения replay |
| operationStore._save через record_terminal/record_refusal | Before NEW terminal local/full guards в том же UOW; exact terminal replay без нового drain. Refusal только после confirmed rollback |
| leaseStore.writer/_cleanup/_release, owning full cleanup | Без operation-wide full-drain precondition для собственного claim release; unknown local release запрещает full-release confirmation |
| catalog.seal/seal_in_scope | Не assert full drained: собственный full claim активен. Exact stage admission/generation проверяет seal_stage |
| open_operation/recover | Existing identity/observation; без reopen/new fence/generation из отсутствия local claims |
| catalog.mark_deleted, holders._release_pin | Existing GC/pin authority; никаких stage history deletion либо фиктивного operation_id |

Fence inventory: actual validator допускает recovery fence+1, но production producer такого перехода в проверенном app не найден; не создавать его этим слоем. Если появится в scope другого принятого плана — closed admission + local/full guard в transition UOW обязательны.

## 6. Transaction, replay и retention

Artifacts seal_stage владеет единственной existing commits.transaction(operation_id): current binding/fence/PREPARING/open, exact full claim, live local reservation writer/hold → scoped seal → exact stage completion в том же scope. Ref до ACK provisional; physical IO до UOW под full lifetime. Closed первым → seal refuses; seal первым → historical completion, cancel не выпускает holds до полного drain. Нельзя standalone seal затем evidence.

Binding scopes только через existing owning infrastructure, без nested/reentrant bind. Unknown acquisition/seal/release не позволяет unconsume/compensation/synthetic retry. Full claim покрывает промежуток между двумя local участками. Historical completion не утверждает нынешний hold. Terminal replay не требует нового quiescence proof и не разрешает cleanup.

Retention: Artifacts сохраняет binding/acquisition/release/completion, operation history append-only. Cancel, terminal и physical GC не разрешают удалять evidence. Deletion API/TTL/settings CRUD не вводятся. В этом срезе нет нового public CRUD или POJO; internal read reuse не становится domain public API.

## 7. Delivery: порядок и завершение слоёв

Это внутренний порядок реализации после архитектурной приёмки, не новый DAG workflow.

| Слой | Scope файлов / prerequisites | Условие завершения |
|---|---|---|
| A — принять boundary | Этот план + Artifacts §§2/5/7, coordinator; подтвердить reader extraction/wiring | Exact contract принят; unresolved foreign assumptions не реализуются |
| B — local reuse | writerClaims.py; catalogStore.py; operationStore.py; nested constructors leaseStore/holderStore; fixtures | Один query/validator, все old filters/chain errors сохранены, полный graph собирается без default/cycle |
| C — full dependency и guards | Owning Artifacts M12/M13 и persistence доступны; operationStore/leaseStore/holderStore | Все §5 callers проверяют обе authority в текущем UOW; собственные releases не deadlock |
| D — cancel consumers | C; leaseStore.cancel, Ledger/facade declarations/tests | Full Busy/local wait/error/log matrix §4, no false release/terminal |
| E — seal compatibility | Artifacts M06/M07/M14 и shared verifier | Один commit seal/completion, lost ACK/rollback/closed races; никакого второго seal алгоритма |
| F — интеграционная проверка | B–E; real shared test graph | Consumer/typing/negative tests ниже; не production activation |

Нельзя активировать новый authorized writer до completion B–E. Независимая реализация Artifacts не получает fake full authority. Точные stage storage rows/DDL и алгоритм worker handoff остаются в owning плане, не переопределяются здесь.

Construction sites: PacksWiring.initialize_pack_storage; tests/snapshotCore/support/fixtures.py::live_database; support/artifactFixtures.py::adapters; tests/typing/snapshotCore/valid.py::sqlite_composition; direct constructors в storage/lifecycle tests, плюс nested constructors §3. Перед кодом повторить rg по всем constructor calls. Actual packs.py содержит старый StoredTerminalCodec() без binding/record_model; этот existing composition defect не разрешает выбрать mock production binding. Production activation OUT; устранение требует existing accepted current-result binding, без второго framework.

Проверки: existing local-only waiting tests сохраняются; добавить healthy full → Busy и pending-after-error → Busy; no LEASE_RELEASED на Busy/unknown; direct/normal terminal replay; all-fence legacy writers; full gap между local contexts; foreign access/scope/reader; corrupt chain не empty; unknown predicate не Busy; final race не release; fault после первого hold append откатывает все releases/terminal; concurrent cancel один terminal; own cleanup без self-deadlock; repeated cancellation/drain errors по Artifacts §5. Atomic seal fault между seal/evidence откатывает оба; физические prior effects не объявляются отсутствующими. Fake drain True не evidence. Тесты не запускать как замену архитектурному согласованию.

## 8. Приёмка, внешние зависимости и отложенные контракты

Три DAG запрета: ни один новый reader/guard не выбирает public operation; services не запускают recovery/finalization; scope/row/handle не входят в node transport. Existing façade delegation не создаёт новый маршрут. Exact production cancellation node не назначается; его integration принимает координатор отдельно. Пользователь и координатор сохраняют общую приёмку; локальный owner verdict её не заменяет.

Осталось до code-go зависимой границы: подтверждение Artifacts reader extraction и error/wiring compatibility; общая сверка всех §5 consumers и assembly; приёмка package. Busy-выбор от 29 ноября не повторный OPEN. Runtime/typing/schema tests отсутствующих additions ещё не выполнены.

Отложенные Q5/RC02 публичные предложения сохраняют прежний смысл, но не являются частью delivery §7: OperationLedger.close_for_cancellation(OperationCloseInput) → OperationCloseResult; Pending.request → Artifacts pending_finalizations; batch items → finalize_execution; final operation cancellation — existing cancel с current recheck. OperationCloseInput содержит operation_id/fence, не synthetic lease; terminal/unknown/Busy не trigger finalization. Полный roster и architecture этапа 2 принимаются по отдельным источникам из §1; ни новый close API, ни StageLocalWriter, ни process-loss proof не prerequisite текущего слоя. Старые альтернативы bounded cancel и полное ожидание full claims исключены из активной инструкции.
