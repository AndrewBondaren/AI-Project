# Artifacts — архитектура этапа 1: штатная запись в живом процессе

## Возврат решения Artifacts — 2026-11-29

По прямому поручению пользователя восстановлено решение §7: после confirmed close admission незавершённый full-stage claim даёт OperationBusyError без ожидания, снятия holds и записи terminal, в том числе при здоровом работающем owner. Для local-only writers сохраняется ожидание; перед окончательным release local/full guards повторяются в одном UOW. Unknown/fault predicate сохраняет исходную категорию. Предыдущая правка об ожидании живого full owner отменена; дополнительное различение живого и завершившегося owner и связанный OPEN не требуются. Возврат этого решения не означает runtime PASS или приёмки всего архитектурного пакета. Автоматический recovery/retry не добавляется.

Актуализировано 2026-11-29. Единая актуальная редакция owning-плана. Статус: архитектурный пакет на приёмку, НЕ runtime PASS. Эта редакция заменяет накопленные варианты методов внутри документа. **Единственный нормативный перечень методов и constructors — §2**; ниже только ссылки на M/C и описание поведения. Код и SQL этой правкой не меняются.

## 1. Архитектура, scope и критерий приёмки

В scope: continuous full claim, два existing local участка, atomic seal/completion, штатная конкуренция, cancellation/repeated cancellation, ранние отказы и unknown SQL outcome. Process death/restart takeover — OUT. Windows-specific gate/process-object решения отклонены пользователем; Linux primitive вместо них автоматически не назначается. Finalizer, successor generation, stage-2 local link/prohibition и новый cancellation workflow не являются зависимостями этапа 1.

[Отложенный план](artifacts-stage-finalization-deferred.md) и [сводка этапа 2](artifacts-stage-finalization-unified-contract.md) — отдельный неактивный пакет. Их методы/таблицы не переобъявляются здесь и не становятся accepted от ссылки. [Persistence этапа 2](artifacts-stage-persistence-contract.md) НЕ является DDL этапа 1; для текущей реализации действует §4.

| Класс / модуль относительно backend/app | Ответственность / effects / зависимости | Проверка / отказ |
|---|---|---|
| ArtifactStageOpenPipeline, application/artifacts/staging/artifactOpenPipeline | Pure admission/descriptor, один writer; M03 | Не вызывает begin/recover, не выбирает следующий DAG CALL |
| StageAttemptService, application/artifacts/staging/stageAttemptService | M01/M02, validated delegation в store | Нет physical IO, stage call или второго lifecycle |
| ArtifactStageWriter, application/artifacts/staging/artifactStageWriter | M04; full lifetime вокруг reserve и двух local contexts; existing registry/catalog/admission/log | Нет второго local acquire вокруг backend write; нет false success после неизвестного seal |
| ArtifactInputAdmission / ArtifactDescriptorBuilder, application/artifacts/staging | Existing pure checks/codec; новые roots §6 | Нет SQL; независимые diagnostics не теряются |
| ArtifactReservationVerifier, application/artifacts/staging/artifactReservationVerifier | M05; общий assert/verify/assert без acquisition | Не дублирует catalog/codec predicates, не логирует |
| IStageAttemptStore / SqliteStageAttemptStore, application/artifacts/storage/stageAttemptStore и db/repositories/sqlite/artifacts/stageAttemptStore | M06–M11, единственный writer stage facts; existing scopes/operations/catalog | Не получает backend/OS gate/job, не переносит scope в cleanup task |
| StageWriteClaim, internal stageAttemptStore | Issued task/store-bound lifetime, exact acquisition и permit; не public DTO | Нельзя создать authority из structural permit/row или повторно dispatch после closing |
| SqliteStageExecutionDrain, db/repositories/sqlite/artifacts/stageExecutionDrain | M12/M13 через ScopedSqliteAccess; все operation acquisitions | Нет worker management/commit/wait, unknown не превращается в drained |
| SqliteArtifactWriterClaims, db/repositories/sqlite/artifacts/writerClaims | M18/C06; единственный read-only query/validator existing local writer chains, extracted from catalog | Сохраняет filters/order/row type; corrupt chain → PublicationInfrastructureError, scope/IO/unknown сохраняются; нет lifecycle policy, записи или ожидания |
| SqliteOperationStore, db/repositories/sqlite/snapshotCore/operations/operationStore | Publication owner; dependency delta C07/M19, local/full guards в owning transition UOW | NEW READY→APPLYING и NEW terminal запрещены при active claims; existing terminal replay неизменен, release собственного claim не блокируется |
| SqliteArtifactCatalog, db/repositories/sqlite/artifacts/catalogStore | Existing reserve/hold; M14 scoped seal с едиными predicates | Нет второго commit completion, provisional ref не объявляется confirmed |
| SqliteArtifactLeases, db/repositories/sqlite/artifacts/leaseStore | Existing local acquisition/cleanup; отличать body error от drain failure | Нет synthetic local acquire или full-drain guard перед собственной local записью |
| ContentAddressedBlobBackend, storage/artifacts/blobBackend | Existing physical IO/temp cleanup/join; carriers §5 | Не теряет cleanup error при cancellation; не нужен новый OS gate |
| Existing registry/backend interfaces, holders, GC | Existing codec/binding/read/GC protection | Не менять verify/delete lock order; не переносить lease authority в ref |
| Publication lifecycle consumers и commit store/driver/registry | Existing operation ownership, ACK/quarantine; согласуемые full guards | Нет foreign public calls или второго coordinator; guards в owning UOW |

Actual writer пока принимает lease и не имеет full context. Actual local cleanup и worker join существуют, но нуждаются в адресной error-boundary дельте §5. Stage store/drain и scoped seal/completion в проверенном runtime отсутствуют. Наличие local tests не подтверждает target full lifetime.

## 2. Единственный перечень методов и composition

Все новые signatures PROPOSED. Async указан явно. Store реализует M01/M02 по тому же контракту, а не вводит вторую публичную поверхность. Existing unchanged методы читаются из owning interfaces; повторных объявлений здесь нет.

| ID | Владелец / exact signature | Граница |
|---|---|---|
| M01 | StageAttemptService.begin(request: StageBeginInput) -> StageAttemptResult, async | Public; registered initial generation, no stage dispatch |
| M02 | StageAttemptService.recover(request: StageRecoveryInput) -> StageAttemptResult, async | Public observation/replay в живом процессе; no successor/finalization |
| M03 | ArtifactStageOpenPipeline.stage(request: ArtifactAuthorizedStageInput[C]) -> ArtifactRef, async | Public single write |
| M04 | ArtifactStageWriter.write(permit: StageAttemptPermit, prepared: PreparedArtifact[C]) -> ArtifactRef, async | Internal |
| M05 | ArtifactReservationVerifier.verify(reservation: StagingReservation) -> None, async | Internal assert/registry.verify/assert |
| M06 | IStageAttemptStore.claim_stage(permit: StageAttemptPermit) -> AbstractAsyncContextManager[StageWriteClaim] | Internal full context |
| M07 | IStageAttemptStore.seal_stage(claim: StageWriteClaim, reservation: StagingReservation) -> ArtifactRef, async | One owning UOW, confirmed return |
| M08 | SqliteStageAttemptStore._acquire(permit: StageAttemptPermit, claim_id: EntityUid) -> StageWriteClaim, async | Exact acquisition, no worker dispatch |
| M09 | SqliteStageAttemptStore._begin_cleanup(claim: StageWriteClaim) -> StageAcquisitionRow | Synchronous owner check/closing |
| M10 | SqliteStageAttemptStore._release_acquired(acquisition: StageAcquisitionRow) -> None, async | Child task, own UOW, idempotent exact release |
| M11 | SqliteStageAttemptStore._drain_release(claim: StageWriteClaim) -> None, async | Single cleanup-task lifetime/ACK |
| M12 | IStageExecutionDrain.is_drained(scope: CommitReadScope, operation_id: EntityUid) -> bool, async | Internal existing scoped read |
| M13 | IStageExecutionDrain.assert_drained(scope: CommitScope, operation_id: EntityUid) -> None, async | Internal assertion, Busy/fault |
| M14 | SqliteArtifactCatalog.seal_in_scope(scope: CommitScope, reservation: StagingReservation) -> ArtifactRef, async | Provisional result, no commit |
| M15 | OperationLedger[R].cancel(operation_id: EntityUid, fence: int) -> OperationRecord[R], async | Existing public Publication method; выбранное поведение Busy §7, wiring на общей приёмке |
| M16 | IArtifactLeases[R].cancel(operation_id: EntityUid, fence: int) -> OperationRecord[R], async; implemented by SqliteArtifactLeases[R] | Existing internal lifecycle boundary, owner Publication despite artifacts storage path |
| M17 | ArtifactStagingService.cancel(operation_id: EntityUid, fence: int) -> OperationRecord, async | Existing Artifacts facade caller of M15; preserve result validation/log policy, no automatic retry |
| M18 | SqliteArtifactWriterClaims.read_active(scope: CommitReadScope \| CommitScope, operation_id: EntityUid \| None = None, artifact_id: EntityUid \| None = None) -> tuple[ArtifactWriterClaimRow, ...], async | Internal read-only existing local-chain semantics; operation-wide call задаёт только operation_id |
| M19 | SqliteOperationStore.writer_claims -> SqliteArtifactWriterClaims, read-only property | Concrete composition dependency, не public domain API |
| M20 | SqliteArtifactWriterClaims.access -> ScopedSqliteAccess, read-only property | Concrete identity check; без setter |
| C01 | ArtifactStageWriter(contract, registry, catalog, admission, log, *, attempts: IStageAttemptStore, verifier: ArtifactReservationVerifier) | Existing typed dependencies + required additions |
| C02 | ArtifactReservationVerifier(registry: ArtifactFormatRegistryBinding, admission: IArtifactWriteAdmission) | Stateless |
| C03 | ArtifactStagingService(registry, catalog, leases, holders, gc, ledger, log, *, verifier: ArtifactReservationVerifier) | Existing facade with shared verifier |
| C04 | SqliteStageAttemptStore[R](scopes: SqliteArtifactScope, operations: SqliteOperationStore[R], catalog: SqliteArtifactCatalog, *, stage_drain: IStageExecutionDrain) | SQL only |
| C05 | SqliteStageExecutionDrain(access: ScopedSqliteAccess) | Stateless; implements M12/M13 |
| C06 | SqliteArtifactWriterClaims(access: ScopedSqliteAccess) | Stateless reader, no operations/catalog dependency |
| C07 | SqliteOperationStore[R](commits, access, codec, evidence, artifacts, *, record_model, stage_drain: IStageExecutionDrain, writer_claims: SqliteArtifactWriterClaims) | Publication constructor delta; типы unchanged параметров — actual constructor, источник: Publication resolution §3 |
| C08 | SqliteArtifactCatalog(scopes: SqliteArtifactScope, operations: SqliteOperationStore, artifacts: SqliteOperationArtifacts, *, writer_claims: SqliteArtifactWriterClaims) | Existing constructor + required reader; existing composition checks сохраняются |
| C09 | SqliteArtifactLeases[R](scopes, operations, artifacts, *, stage_drain: IStageExecutionDrain) | Publication lifecycle constructor delta; типы unchanged параметров — actual constructor |
| C10 | SqliteArtifactHolders(scopes, operations, artifacts, history, *, stage_drain: IStageExecutionDrain) | Publication lifecycle constructor delta; типы unchanged параметров — actual constructor |

C01/C03 require verifier registry/admission identity. C04/leases/catalog use same scopes/access/operations/coordinator; stateless drain wrappers need not be singleton, but their access/registry must match. No hot-rebind/no-op drain. Assembly: access/scopes → C05 full drain + C06 local reader → C07 operations → C08 catalogs → C04 attempts / C09 leases / C10 holders → backend/registry → verifier/writer/service. C07/C08 проверяют через M20 reader.access is consumer access и общий registry/coordinator; C08 дополнительно требует reader is operations.writer_claims. Оба nested constructors C09/C10 передают M19 в создаваемый catalog. Reader не зависит от operations/catalog: обратного constructor/import цикла нет. Stage store использует готовый catalog, не получает backend и не копирует local query. Existing H2 record-model/codec/result-binding identities сохраняются. Constructor mismatch → fail-fast TypeError/ValueError по existing policy до IO; runtime scope checks не заменяются assembly checks.

Cutover local query: existing catalog._writers делегирует M18; прежний query/validator удаляется из catalog в той же правке. Filters/order/ArtifactWriterClaimRow и operation-wide охват всех fences сохраняются. В NEW lifecycle transitions Publication вызывает M18 и M13 в том же write scope до mutations; terminal replay не приобретает новые effects. Release собственного local/full claim не требует operation-wide drain. Это синхронизированное предложение Artifacts/Publication, не объявление общей приёмки. Required dependencies без defaults передаются в PacksWiring.initialize_pack_storage, live_database, artifactFixtures.adapters, typing sqlite_composition и direct constructors; полный inventory callers повторить перед реализацией. Exact complete lifecycle consumer coverage остаётся на общей приёмке.

Legacy service seal retains its signature and local context, invokes M05 and existing standalone catalog seal. Standalone catalog seal delegates M14; M07 invokes M14 within its own UOW. Only one implementation of seal predicates. Constructors callers in tests/staging and typing composition must be re-inventoried before code; no guessed production factory or default backend.

## 3. Caller trace и штатный порядок

DAG → M01 → permit through DAG → M03 → pure admission/descriptor → M04 → M06 → reserve → backend-owned first local acquisition/write/temp cleanup/release → second existing local acquisition → M05 → M07/M14 + completion → second local release → M11/M10 → result/log. В этом target stage trace нет вызова чужого public service. Existing facade M17→M15 описан отдельно в §7 и не доказывает приёмку нового DAG маршрута. Same content/PreparedArtifact validation and identity remain owning requirements; Engine mapping/registration is separately accepted.

Full claim exists before reserve and across the gap between local contexts. It does not keep a SQL transaction open over physical IO. No stage-2 local/full joint release, finalizer or prohibition. Hold release belongs to operation lifecycle, not full cleanup.

| Failure point | Required outcome |
|---|---|
| Before acquired full | No dispatch/release of nonexistent claim |
| Acquisition cancelled before handoff | Exact lookup: confirmed absent → no release; acquired + no handoff → M10; unknown → pending, no dispatch/reacquire |
| Full acquired, before reserve or confirmed reserve rollback | Full release without reservation/local row; no-dispatch is structural, not a guessed missing row |
| Reserve committed, no backend call | Full release after stopping dispatch; operation hold remains for lawful lifecycle completion/cancel |
| Reserve unknown | No backend dispatch/compensation; full release only on lawful usable UOW with known acquisition/no-dispatch; quarantine cannot be bypassed |
| Unknown local acquisition/release | Drain carrier, no full release; no-yield is not rollback proof |
| Body error + confirmed worker/local cleanup | Original body error after full release; no automatic retry |
| Seal rollback/unknown | Earlier physical effects may remain. Preserve commit category, no false ref/compensation |
| Confirmed seal, later cleanup/log fault | Historical completion preserved; no false rollback/unknown seal |

M01/M02 first validate persisted integrity then immutable binding. Historical completion is returned before current closed/cancel refusal, and is not current retention. Initial unconsumed permit can be returned only with current writable authority. Consumed incomplete generation returns Unresolved; M02 never issues successor. Unknown/IO faults are not Unresolved. Stable caller stage_id and exact binding before effects remain caller responsibilities, not a new allocator in Artifacts.

## 4. Persistence этапа 1 — самостоятельная схема B/G/A/C/X

Existing local rows do not encode logical stage; existing seal event cannot distinguish two logical stages with the same ref. Therefore five proposed insert-only facts, in app.db.models.artifacts.stageAttemptRows, owned by one stage store. No L/P tables, finalizer, predecessor transition or stage-2 triggers.

S=(operation_id,stage_id), G=(S,generation), K=(G,claim_id). All references compare exact composite identities. Generation is strictly 1 in this stage. Foreign keys enforced on every connection. Public POJO validation applies on decoding; no defaults for corrupt rows.

| Row/table | Fields / keys / conditions |
|---|---|
| StageBindingRow / artifact_stage_bindings | PK S; world_uid, operation_kind, preparation_fingerprint, operation_fence; artifact_kind, format_key/version, content_hash, nbytes, row_count. FK operation_id to existing operation; immutable full lease/ref correspondence |
| StageGenerationRow / artifact_stage_generations | PK G; FK S→B; CHECK generation=1; predecessor_generation NULL only, no successors |
| StageAcquisitionRow / artifact_stage_acquisitions | PK G, claim_id UNIQUE, UNIQUE K, FK G→G row; one consumption before dispatch |
| StageCompletionRow / artifact_stage_completions | PK S; generation, claim_id, artifact_id; composite FK K→A, FK artifact_id→catalog; full descriptor matches B |
| StageReleaseRow / artifact_stage_releases | PK G; claim_id; composite FK K→A. **No reservation, L, P or completion prerequisite** |

M01 inserts B/G atomically; exact repeat compares complete binding. M08 requires current writable operation/exact generation, no previous A/C/X; insertion committed before handle delivery. M07 requires issued owner/full acquisition without X, live existing local writer, current lease/hold, descriptor match; M14 and C commit atomically. C insert must preserve these predicates in the same UOW; no separate completion writer. M10 checks exact A and inserts X, or confirms matching X. Integrity checked before business refusal; orphan C/X is fault.

C without X and X without C are valid. X means confirmed completion of this live execution's effects, NOT successful stage or hold release. Physical proof is a precondition of the private live owner path, not a fictional SQL trigger. No-L/no-P release is intentionally legal in this schema; do not copy stage-2 X trigger. All facts retained, no TTL/delete/cascade/update API.

M12/M13 examine all acquisitions for operation across fences; acquired without matching X is not drained. Unconsumed B/G alone is not active execution. Corruption/unknown is fault, not True or Busy. Operation-level guards must not be called as a prerequisite of the same execution's own local acquire/seal/release (self-deadlock). Exact live lifecycle consumer coverage remains an acceptance gate.

## 5. Cancellation и ошибки drain

M09 runs synchronously in the owner after all invoked local contexts finish (or proved no-dispatch). It validates issuer/task/lifetime, closes dispatch irreversibly and returns immutable acquisition row. M11 creates one child for M10 with no await in the handoff gap, retains it, shields parent waits and inspects its final outcome. Child gets no live scope/connection/task-affine handle; M10 opens its own UOW through existing infrastructure. No second cleanup task or implicit retry.

**Direct cancellation child — distinct branch.** Parent cancellation while child continues → keep waiting. Child itself cancelled → task.result raising CancelledError is NOT confirmed release. It must not be converted to normal post-cleanup cancellation. Parent, with dispatch still closed and no active parent scope, may perform one read-only exact authoritative lookup through usable infrastructure: matching X → release confirmed; X absent → release unconfirmed; lookup unknown/quarantined → unknown. No second release task/write is started. Failure to perform/finish this lookup, including further cancellation, retains pending outcome and drain-failure category; do not promise bounded successful cleanup. This is live-process transaction reconciliation, not restart recovery.

Apply the same distinction to existing local cleanup: inspect its exact acquisition/release chain after direct child cancellation, not just task.done or no-yield. Existing confirmed rollback of acquisition creates no writer; unknown acquisition before yield is not treated as ordinary body failure. No synthetic acquire for inspection.

Proposed ArtifactLiveDrainError(PublicationInfrastructureError) and ArtifactLiveDrainUnknown(UnknownCommitOutcome), in existing application.artifacts.errors, carry cause/context only, no new DTO. They identify unconfirmed acquisition/drain/cleanup, not ordinary body errors. Scope/registry quarantine and original unknown category preserved.

Boundaries: local writer marks failed cleanup/unknown acquisition; backend marks worker-drain/temp-unlink failure, including _temp exception cleanup and write finally. Executor future result must be examined after cancellation: do not discard its drain carrier and raise only CancelledError. Body error with successful cleanup stays original. If drain unconfirmed and either cause is SQL unknown, outer category remains unknown. Causes must preserve body, cleanup and cancellation without replacement. Confirmed seal is never reclassified as absent by later cleanup failure.

Required probes: repeated parent cancellation; direct child cancellation before BEGIN/during write/after COMMIT ACK; body unknown + cleanup OSError; _temp unlink fault under cancellation; both local contexts; parent scope rejection in child; no dispatch after closing; exactly one release write; no release when local outcome unconfirmed.

## 6. Public POJO / Errors / diagnostics

Все новые типы ниже PROPOSED, владелец Artifacts. Модуль `app.dataModel.artifacts.staging.stageAttempt`: strict/frozen/extra-forbid records, positive strict generation, explicit discriminators. Не создаются копии в Publication.

| Тип | Поля / invariant |
|---|---|
| StageBinding | stage_id: EntityUid; lease: OperationLeaseRef; artifact: ArtifactRef |
| StageBeginInput | binding: StageBinding |
| StageRecoveryInput | binding: StageBinding; generation: positive int — восстанавливаемая попытка |
| StageAttemptPermit | binding: StageBinding; generation: positive int; структурный POJO НЕ authority |
| StageAttemptAllowed | kind: Literal['allowed']; permit: StageAttemptPermit |
| StageConfirmed | kind: Literal['confirmed']; binding: StageBinding; completed_generation: positive int |
| StageRecoveryRefused | kind: Literal['refused']; binding: StageBinding; code: StageRecoveryRefusalCode; cancelled: OperationCancelled | None |
| StageRecoveryUnresolved | kind: Literal['unresolved']; binding: StageBinding; code: StageRecoveryUnresolvedCode |
| StageBindingConflict | requested: StageBinding; registered: StageBinding; одинаковый ключ, разные bindings |
| ArtifactStageAdmissionFailure | permit: StageAttemptPermit; code: StageAdmissionCode |

StageAttemptResult = discriminated union Allowed/Confirmed/Refused/Unresolved. Confirmed — исторический seal данной generation, не current hold. cancelled непустой iff code=OPERATION_CANCELLED; operation_id совпадает с binding. StageBindingConflict — отдельная logic issue, не фиктивная ошибка поля.

Enums в том же модуле:
- StageRecoveryRefusalCode: OPERATION_CANCELLED, ADMISSION_CLOSED, STALE_OPERATION_FENCE, STALE_STAGE_ATTEMPT.
- StageRecoveryUnresolvedCode: STAGE_UNTRACKED, ATTEMPT_NOT_QUIESCENT, INSUFFICIENT_EVIDENCE.
- StageAdmissionCode: PERMIT_UNREGISTERED, GENERATION_STALE, GENERATION_ACTIVE, GENERATION_COMPLETED.

Existing ArtifactLeaseFailure используется для stage lease refusal; новые enums не заменяют его и не копируют persisted corruption в business refusal. Recovery refusal — результат решения об операции восстановления, stage admission failure — отказ потребления permit; разделение методов и carriers не позволяет смешать эти значения.

Публичные методы объявлены только в §2 (M01–M03).

Declared expected exception carrier в `app.application.artifacts.staging.stageAttemptErrors`: StageBindingRejected(error: StageBindingConflict). Malformed typed inputs отклоняются Pydantic construction validation; не изобретается JSON endpoint. Infrastructure, UnknownCommitOutcome и CancelledError распространяются, НЕ становятся Unresolved. Unresolved означает успешно установленную недостаточность доказательства.

В `app.dataModel.artifacts.staging.stageInput` предложены ArtifactAuthorizedStageInputBase(permit: StageAttemptPermit, prepared: PreparedArtifactBase) и ArtifactAuthorizedStageInput[C], наследующий base и сужающий prepared до PreparedArtifact[C] с existing instance-preserving validation. Existing generic inputs не изменяются молча.

Для M03 Единственный окончательный target error roster — таблица ниже. Stage не возвращает Confirmed вместо ArtifactRef.

### Typed diagnostics

Reuse ArtifactInputIssue/ArtifactInputError, FieldPathError, CheckedPath, FieldRef и ValidatorAggregationHelper. Никаких ручных ModelIdentity/segments и mirror lease/ref POJO.

| Нарушение | Root / owners / path |
|---|---|
| Prepare content | existing ArtifactPrepareStageInputBase / content; без изменений |
| Stage content | ArtifactAuthorizedStageInputBase.prepared → PreparedArtifactBase.content |
| Stage format | ArtifactAuthorizedStageInputBase.prepared |
| Descriptor vs encoded content | ArtifactAuthorizedStageInputBase.prepared → PreparedArtifactBase.descriptor |
| permit.binding.artifact vs prepared.descriptor | proposed ArtifactStageBindingIssue: permit + descriptor: ArtifactRef; relation issue, не подмена field path |

ArtifactStageBindingIssue в stageAttempt.py сравнивает два operand одного запроса, а не request против durable registration (StageBindingConflict). Порядок независимой pure проверки: content, format, request binding relation; field issues собираются existing helper. Proposed ArtifactStageInputFailure(fields: ArtifactInputError | None, binding: ArtifactStageBindingIssue | None) требует хотя бы одно непустое поле. Codec descriptor check выполняется только после admission, использует тот же aggregate с fields. Зависимые вычисления после content failure не запускаются. StageInputBindingRejected WITHDRAWN; прямой ArtifactInputRejected на authorized stage WITHDRAWN. Prepare и не мигрированные legacy consumers сохраняют existing carrier.

| Публичная операция | Expected exception carrier / payload (окончательный target) |
|---|---|
| prepare_stage | existing ArtifactInputRejected / ArtifactInputError |
| begin, recover | StageBindingRejected / StageBindingConflict; остальные ожидаемые решения в StageAttemptResult |
| authorized stage: pure input/descriptor | ArtifactStageInputRejected / ArtifactStageInputFailure |
| authorized stage: durable binding | StageBindingRejected / StageBindingConflict |
| authorized stage: permit consumption | ArtifactStageAdmissionRejected / ArtifactStageAdmissionFailure |
| authorized stage: operation lease | existing ArtifactLeaseRefused / ArtifactLeaseFailure |

Новые carriers — stageAttemptErrors; payload — stageAttempt.py, кроме existing ArtifactInputError/ArtifactLeaseFailure. Для всех методов infrastructure/codec/storage corruption, UnknownCommitOutcome и CancelledError сохраняют категории/cause; это не expected result enum. Malformed construction input остаётся Pydantic ValidationError. Эта таблица отменяет промежуточные комбинации carriers, а не existing API вне миграции.

Schema bases и все referenced owners включаются в конкретный cold allowlist; IDs не назначаются этим документом. Python/JSON/canonical full Error round-trip должен сохранить root/owners/order. Новый root требует отдельного Fields/C0 согласования, старый scoped verdict не переносится автоматически.

Уточнение по artifacts-stage-recovery-fields-review.md: получен scoped PASS TARGET цепочкам roots и разделению field/relation, не full SR-05. Authorized base — sibling, НЕ наследник lease-содержащего ArtifactStageInputBase. Все новые logic DTO/aggregate и вложенные StageAttemptPermit/StageBinding: ConfigDict(strict=True, frozen=True, extra='forbid', revalidate_instances='always'). ArtifactStageBindingIssue допускается только при permit.binding.artifact != descriptor; равные operands отклоняются validator. StageBindingConflict требует одинакового ключа и неравных полных bindings. Aggregate требует хотя бы один непустой компонент; relation не дублируется field issue.

Admission сначала собирает content → format через ValidatorAggregationHelper с exact allowed issue classes, затем берёт snapshot(), проверяет доступную relation и только после этого поднимает один ArtifactStageInputRejected. Преждевременный raise_if_any запрещён. Invalid content не отменяет независимые format/relation, если descriptor/permit доступны и типизированы. Если malformed operand отсутствует/невалиден, зависимая проверка пропускается без выдуманных operands; доступные structural/field diagnostics сохраняются. Codec запускается только после успешного pure admission; его exception не превращается в mismatch. Требования Fields к forged model_copy negatives, full Python/JSON/canonical closure и identity остаются gates реализации, не runtime PASS.

## 7. Cancel: выбранное поведение Busy и статус приёмки

**Точная формулировка выбранного поведения; общая архитектурная приёмка отдельно.** Для M15/M16 после подтверждённого закрытия operation admission проверить full-stage drain через M12 вне write UOW. Если результат False, завершить текущий вызов исключением existing OperationBusyError БЕЗ ожидания изменения full claim, освобождения operation holds или записи нового terminal. Это правило одинаково для ещё работающей execution и execution, оставшейся pending после cleanup fault. Если full drained, но есть только local writers, сохранить existing ожидание local; перед каждой итерацией повторять full check. В final write UOW повторить local predicate через M18 и full predicate через M13 до первого release; holds и cancellation terminal записать атомарно. Ошибки/Unknown predicate передавать исходной категорией, не превращать в Busy.

Уже существующий terminal обрабатывается по existing exact replay policy, не переписывается в новую cancellation. Stale/malformed/infrastructure errors сохраняются; Busy не является transferable proof закрытой admission, разрешением stage retry/finalization или успешной отменой. Его нельзя распознавать по тексту exception и автоматически запускать следующий CALL.

**Зачем предложено:** full claim может остаться pending после неподтверждённого cleanup; ожидание такого claim не имеет гарантированного завершения. Busy возвращает управление caller. **Отличие:** actual cancel ждёт local writers; первоначальное расширение добавляло ожидание full. Данное предложение также немедленно отказывает при здоровом работающем full owner — оно шире обработки ошибок. Наличие full guard само по себе не требует Busy. Источник — [Publication, уточнение этапа 1 от 28 ноября](artifacts-stage-recovery-publication-resolution.md).

### Зависимости и владельцы этого изменения

Сигнатуры объявлены только в §2; здесь M-ссылки и точные владельцы. Это не задания на новые домены/механизмы.

| Граница / конкретный метод | Владелец домена | Что требуется / вход → выход | Тип зависимости и статус |
|---|---|---|---|
| M15 OperationLedger.cancel, application/publication/service/operationLedger.py | Publication (инфраструктура Snapshot) | Передавать выбранный observable Busy для full blocker без retry/успешного record | Внешний к Artifacts public contract; метод actual, поведение выбрано пользователем, общая приёмка wiring/цепочки OPEN |
| M16 IArtifactLeases.cancel / SqliteArtifactLeases.cancel, application/artifacts/storage/artifactLeases.py и db/repositories/sqlite/artifacts/leaseStore.py | Publication — operation lifecycle; размещение файла не меняет владельца | Existing operation_id/fence → close ACK → M12 → local wait либо Busy → final UOW/M13 → existing OperationRecord | Внешнее behavioral/wiring согласование; нет нового service, constructor default/full-drain stub запрещены |
| M12 IStageExecutionDrain.is_drained / SqliteStageExecutionDrain | Artifacts | Current scoped operation facts → True/False; active acquisition без exact release даёт False; corrupt/unknown даёт fault | Owning внутренняя реализация, публичный API Publication не вызывается. Port proposed, actual adapter отсутствует |
| M13 IStageExecutionDrain.assert_drained / SqliteStageExecutionDrain | Artifacts; вызывающий lifecycle UOW — Publication | Existing CommitScope + operation_id → None или OperationBusyError/fault до первого operation release | Междоменный internal scoped port; same access/registry/coordinator и проверка в final UOW обязательны, приёмка wiring OPEN |
| M18 SqliteArtifactWriterClaims.read_active; M19/M20 и C07–C10 composition | Artifacts — local-chain reader; Publication — operation store и transition policy | Existing scoped facts → active local rows; transition consumer отказывает до release, не фильтрует historical fences | Internal dependency из §2; общий reader вместо копии query, shared acceptance OPEN |
| M17 ArtifactStagingService.cancel, application/artifacts/staging/artifactStaging.py | Artifacts, existing consumer M15 | Record только при подтверждённом исходе; Busy выходит до success validation/log. Не emit LEASE_RELEASED на Busy | Owning caller compatibility; существующая цепочка сохраняется, новая foreign orchestration не добавляется |
| Caller M15/M17 из DAG | DAG — назначенный координатор | Перенести exception как declared error; не считать await обещанием будущего cancelled result и не вводить implicit retry | Exact production node/method для cancellation в этом срезе НЕ предъявлен. Нельзя назначить его по догадке; integration остаётся OPEN, сама реализация Artifacts не создаёт ноду |

Новых зависимостей от Source/Pack, generator/gameplay, Engine recovery, OS services, Windows/Linux locks или public finalizer это предложение не требует. Existing transaction/ACK/quarantine и OperationBusyError переиспользуются, второй coordinator не вводится. Их наличие не заменяет приёмку смены поведения M15.

**Статус:** поведение Busy восстановлено по решению пользователя от 29 ноября; повторный выбор между ожиданием и Busy не требуется. Общая архитектурная приёмка wiring/публичной цепочки и runtime evidence остаются OPEN. Runtime M15/M16 unchanged. §7 — единственное нормативное определение waiting/Busy в документе; вводный раздел фиксирует историю выбора, не альтернативный алгоритм. Проверки: healthy full owner → Busy; pending-after-error → Busy; local-only → wait; full predicate fault → same fault; final race → no release/terminal; existing terminal replay и M17 no-success-log-on-Busy.

## 8. Проверки, implementation order, remaining OPEN

1. Architecture acceptance: §2 exact boundaries, §4 stage-1 facts, §5 cancellation, §6 POJO/error closure and §7 public behavior/complete lifecycle guard wiring.
2. Extract M18/C06 без смены existing query semantics; C07/C08/M19 composition и caller cutover без дубля query/default reader. Implement rows/constraints + stage store/drain using existing UOW; meaningful uniqueness/integrity/rollback/unknown tests.
3. Implement M06/M08–M11 and local/backend drain error boundaries; repeated/direct task cancellation and early no-reservation cases.
4. Implement M14/M07 и lifecycle local/full guards в согласованных transition UOW, shared verifier/composition, затем target public writer. Нельзя активировать full writer до подключения guards ко всем затронутым lifecycle consumers. Both local lifetimes and full gap protection must be tested; foreign reader/access rejection, corrupt/historical local claims, NEW transition refusal и own-claim release без self-deadlock обязательны.
5. Consumer cutover/registration separately; no production binding inferred from BLOB/test.rows.

Existing tests found: test_leases.test_twice_cancelled_writer_waits_for_blocked_begin_and_rollback; test_staging.test_cancel_drains_claim_and_gc_retains_until_release; test_staging.test_cancel_drains_repeatedly_cancelled_placement_before_gc. Not run by this plan consolidation; they do not prove absent full mechanism.

OPEN: general acceptance of new public POJO and stable caller mapping; exact lifecycle consumer/SQL guard coverage и общая приёмка реализации выбранного cancel behavior; runtime tests of new store/seal/error boundaries. Выбор Busy не переоткрывается. No runtime/code-go inferred from documentation. CRUD scope: create immutable stage facts, read observation, no update/delete; no new settings. Full domain ARCH-0 is not claimed.

## Исторические ссылки

### Итоговое решение владельца Artifacts по Q1

Process death not considered by user decision. Windows-specific proposal rejected; no process-object barrier or surviving witness prerequisite. Historical investigation and remaining stage-2 work belong to [deferred plan](artifacts-stage-finalization-deferred.md) / [unified stage-2 summary](artifacts-stage-finalization-unified-contract.md), not this implementation sequence.

### Этап 1: синхронизация со штатным actual path — приоритетная редакция

All current methods are in §2, trace in §3, persistence in §4 and tests/order in §8. Older duplicated method declarations removed, not alternative contracts. Cross-document references to stage-1 sections should resolve to these sections; stage-2 summaries must not inherit this schema by assumption.
