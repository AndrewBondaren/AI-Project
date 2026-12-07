# Artifacts: scoped operation-held lookup для Snapshot — 2026-11-24

Статус: **контракт принят пользователем 2026-12-07; локальная реализация и адресные проверки выполнены** по отдельному поручению. Ответ на consumer заявку `snapshot-public-apply-atomic-trace.md`, срез DAG-SNAPSHOT-01A. Независимое ревью/пользовательская приёмка реализации и полная production-chain остаются OPEN. Не часть standalone stage; его require_standalone сюда не переносится. Новый engine/holder/DTO не вводится.

## Архитектура реализации и ответственность

| Класс / метод | Ответственность | Критерий проверки |
| --- | --- | --- |
| `IArtifactHolders.read_operation_held` | Scoped storage port с существующими CommitScope, OperationLeaseRef и ArtifactRef | Одна typed сигнатура, без нового DAG CALL, carrier или независимого UOW |
| `SqliteArtifactHolders.read_operation_held` | Проверить scope/attempt, перечислить и проверить holder chains/catalog, вернуть exact-fence membership | Отказ до результата при invalid scope/attempt/corruption; отсутствие writes; валидный empty только после проверок |
| Existing `SqliteScopeRegistry`, catalog `_lease`, holder `_chain`/`_hydrate`, catalog `_by_id` | Существующие владельцы capability, admission, chain и descriptor validation | Переиспользование без параллельного валидатора; infrastructure normalization только на новой read boundary |
| `WorldSnapshotService._append_metadata` | Один build и append тех же envelopes; вернуть их вызывающему helper | Нет второго build/latest read; существующие callers могут игнорировать результат |
| `WorldSnapshotService._append_metadata_and_handoff` | Получить held по lease PublicationOwner и пересечь с closure возвращённых envelopes | Producer order сохранён; handoff вызывается и при empty; внешний transferred больше не источник полного intersection |
| Existing `SqliteArtifactHolders.handoff` | Authoritative local/full drain, sealed/target checks и exact-holder transfer | Guards не ослабляются, inherited/shared holds сохраняются |
| Existing `SqlitePublicationCommitStore` | Outer commit/rollback/unknown | Fault выходит исключением; нет CAS/terminal успеха после fault, нет компенсационного release/retry |

Граница — только staged operation с существующей CLOSED admission и APPLYING. Direct publication без staging admission вне 01A: existing handoff уже отказывает LEASE_ABSENT; синтетический admission и empty fallback запрещены. Полный публичный apply, 01B/01C/01D, Stage 2, Engine, operation-wide observer и cancellation не меняются. Scope не сериализуется; новая публичная DAG-нода не требуется.

Порядок реализации: (1) port и adapter; (2) существующий Snapshot helper и его callers; (3) scoped storage/consumer regression и typing. Порядок effects неизменен: claim/replay → existing validation/apply → build один раз → append → read → intersection → handoff даже при empty → existing CAS → terminal → outer commit. Этот helper не реализует отсутствующий полный apply.

## Existing и минимальная дельта

### Разрешённая декомпозиция двух классов — 2026-12-07

#### Исправление типизации holder events — принято пользователем

2026-12-07 пользователь после отчёта holder enum и ссылок ответил
«ок, принимаю, далее». Принято именно holder enum correction: типизированная
Python enum chain при неизменном SQLite TEXT. Это документальная фиксация
принятия пользователем данного исправления, а не независимая приёмка всей
декомпозиции двух классов или full apply. Координатор начинает сверку actual
decomposition и цепочки двух классов; их независимая приёмка остаётся OPEN.

Разрешено пользователем «Правим». Owning enum:
`dataModel/artifacts/lifecycle/holderEventKind.py::ArtifactHolderEventKind`
с ACQUIRE="acquire", RELEASE="release". Existing ArtifactHolderKind задаёт
владельца hold, ArtifactStorageEventKind — storage lifecycle; они не заменяют
этот enum. `ArtifactHolderEventRow.event_kind: ArtifactHolderEventKind`.
Internal `SqliteArtifactHolderEvents.append(access, scope, template,
event_kind: ArtifactHolderEventKind) -> None` заменяет bool без второго API.

SQL boundary: existing mapper `_deserialize` вызывает field metadata `from_db`,
`_serialize` вызывает `to_db`; hooks конкретного поля находятся в holderRows.
Decode принимает только SQL str и конструирует enum; encode принимает только
точный enum и возвращает value. Mapper и ScopedSqliteAccess не меняются.
Ошибки decode/row construction перехватывает existing all_rows/one_row как
PublicationInfrastructureError с cause. Row post_init проверяет прямое создание;
chain и append проверяют подменённый event_kind и нормализуют его в existing
infrastructure error с cause. Нет empty/default при неизвестном статусе.

Consumers: holderEvents chain/append/operation_hold; holderStore template,
active filtering/release/handoff; catalog seal/delete; lease writer/cancel только
для ArtifactHolderEventRow. Writer claim events и их строковый SQL не меняются.
Typed tests/helpers используют enum, raw SQL corruption fixtures сохраняют TEXT.
SQL schema/history/wire values, guard order, 9 catalog baseline diagnostics OUT.
Acceptance: exact positive/negative typing; SQLite enum roundtrip обоих значений;
unknown persisted/forged statuses и cause; sequence/idempotence, reserve/seal,
cancel/handoff/scoped read/pins. Holder enum correction принято пользователем;
независимая приёмка всей декомпозиции и full apply остаётся OPEN.

Реализация enum-среза завершена 2026-12-07, передана для независимой сверки.
В `holderRows.py` применены existing field hooks, `__post_init__` и exact-type
проверка; общий mapper/ScopedSqliteAccess/SQL schema не изменены. Existing mapper
обходит hooks при None: row constructor/read post_init и event owner отвергают
None, SQL поле уже NOT NULL. Прямой to_row на искусственно подменённом None
сохраняет прежний NULL passthrough; ему не приписывается новая проверка.

Fresh evidence enum-среза:
- `test_typing`: PASS, positive exact enum и четыре expected negative diagnostics
  (row/append со строкой либо чужим enum). Explicit holderRows/holderEvents/
  holderStore/leaseStore Pyright — 0; explicit catalogStore — те же 9 baseline
  optional-member diagnostics, не исправлялись.
- Общий прогон `test_holder_event_kind` плюс прежние семь holder/catalog/lease/
  GC/transition/pin suites: 68 tests, 200.017 s, одна ошибка нового fixture,
  остальные 67 прошли. Ошибка — release при ещё OPEN admission; существующий
  SQL guard корректно отказал. Исправлен только fixture через close_preparation.
- После исправления: `test_holder_event_kind` + `contracts.test_typing` —
  5 tests PASS, 4.643 s. Новые четыре runtime tests проверяют enum roundtrip
  обоих статусов в SQLite, TEXT storage, sequence/idempotence, unknown persisted
  status с ValueError cause, direct/forged values и infrastructure TypeError cause.
  Полный 68-test прогон после fixture-only изменения не повторялся; overlapping
  результаты не суммируются и прежний неуспешный прогон не объявляется PASS.
- SQL тесты потребовали разрешённого расширенного доступа после actual WinError5
  temporary directory. Review запрашивался после каждого patch, ответы queued;
  по AGENTS это не блокировало работу и не доказывает видимость карточки.
- Inventory: новый owning enum; holderRows; holderEvents/holderStore/catalogStore/
  leaseStore (только holder rows); gc/drain test consumers; два typing fixtures;
  новый storage/artifacts/test_holder_event_kind.py. Writer claim event_kind и
  его encode/decode/SQL/guards не изменены. Принятие пользователем enum-среза
  не закрывает независимую приёмку всей декомпозиции и full apply.

Implementation clarifications: HolderEvents is stateless; its static methods take
the same borrowed ScopedSqliteAccess as their first argument, rather than storing
it in a constructor. It has no imports from catalog, leases or holders and no UOW.
Composition validation preserves generic S/D/T bounds; admission/build_apply keep
S, claim keeps T, and SnapshotSectionApplication[D: BaseModel] keeps
SectionRegistry[D] and SectionRefused[D] diagnostics. The same context builder
instance creates validation and apply contexts: its producer identity is retained.
The CAS exception has one definition shared by producers and commitScope.
Tests retain service ordering assertions, alongside tests of the extracted jobs.

Статус: оба внутренних переноса реализованы; независимая приёмка OPEN. Пользователь поручил
«Правь оба кейса». Это внутренний extraction без изменения публичных контрактов,
errors или порядка effects. Реализованный 01A и current-result bounds сохраняются.

| Existing метод / ответственность | Целевой владелец, зависимости и typed граница | Критерий проверки |
| --- | --- | --- |
| Holders `_key/_chain/_append/_operation_hold`: identity и event sequence | Новый `db/repositories/sqlite/artifacts/holderEvents.py`, stateless `SqliteArtifactHolderEvents`. Static `chain(access: ScopedSqliteAccess, scope: CommitReadScope \| CommitScope, artifact_id: EntityUid) -> tuple[ArtifactHolderEventRow, ...]`; `append(access: ScopedSqliteAccess, scope: CommitScope, template: ArtifactHolderEventRow, event_kind: ArtifactHolderEventKind) -> None`; `operation_hold(access: ScopedSqliteAccess, scope: CommitScope, artifact_id: EntityUid, lease: OperationLeaseRef) -> None`; private key. Existing validation/infrastructure/SQL errors без нового mapping | Один владелец механизма для holders, catalog reserve/seal/mark_deleted, lease writer/cancel; borrowed scope, без UOW/commit, без delegates старых private primitives |
| Holders `_hydrate/_template/_current/_holders`, public methods, `_release_pin` | Остаются `SqliteArtifactHolders`: typed holder interpretation/admission и прежние зависимости scopes/operations/artifacts/history/stage_drain плюс internal events с тем же access | Exact-fence read после полной validation; all-fence observation/cancel, future/broken/orphan faults, preflight всех targets, drain и executionPins→release_pin неизменны |
| `WorldSnapshotService.__init__`: binding/registry checks | Internal `service/snapshotComposition.py`: `validate_snapshot_composition(registry: SectionRegistry[D], request_codec: PatchSetCodec[S], publication_binding: PublicationResultBinding[T], operations: IOperationStore[T]) -> None`; прежние TypeError/ValueError | Exact shared registry/binding/record, closed diagnostic roster; service constructor signature сохранена |
| `_admit_and_claim`: request validation/fingerprint/error mapping | Reuse `SnapshotRequestValidator[S]` с `admit(request: PatchSet[S]) -> tuple[PatchSet[S], RevisionHex]`; прежние SnapshotPublicError/cause. Service вызывает admission, затем claim | Validation до fingerprint/claim; malformed/classification/infrastructure cases и broad fingerprint catch сохраняются |
| `_claim_publication`: input validation, mismatch и terminal interpretation | Новый `service/snapshotPublicationAdmission.py`, `SnapshotPublicationAdmission[T](binding: PublicationResultBinding[T], operations: IOperationStore[T])`; `claim(operation_id: EntityUid, world_uid: EntityUid, preparation_fingerprint: RevisionHex, request_fingerprint: RevisionHex) -> PublicationOwner \| T` async | Точный T; mismatch identity, busy, cancelled, foreign terminal; replay до target reads; прежние errors и cause |
| `_validate_sections`: dependency checks, handler validation и diagnostic aggregation | Новый `validation/snapshotSectionValidation.py`, `SnapshotSectionValidation[D](registry: SectionRegistry[D], contexts: SnapshotAttemptContextBuilder[D], dependencies: SnapshotPreparedDependencyValidator)`; `validate[S: DomainSection](request: PatchSet[S], *, scope: CommitReadScope, resolved_dependencies: tuple[SectionDependency, ...]) -> SnapshotValidationContext` async | Reuse builders/validators/collector; прежние category precedence, diagnostic order, refusal carrier; assert_bound до каждого handler |
| `_load_pinned_bases`: exact read, dedup и missing aggregation | Новый `service/snapshotPinnedBaseReader.py`, `SnapshotPinnedBaseReader(history: ISnapshotHistoryStore)`; `load(validation: SnapshotValidationContext, *, scope: CommitReadScope, source_bases: Mapping[SnapshotRef, SnapshotEnvelope]) -> Mapping[SnapshotRef, SnapshotEnvelope]` async | Immutable mapping, exact identity, missing indices/order, прежний infrastructure normalization |
| `_apply_to_target`: target/participant/provenance construction | Reuse `SnapshotAttemptContextBuilder.build_apply(scope: CommitScope, validation: SnapshotValidationContext, sections: tuple[DomainSection, ...], snapshot: WorldSnapshotRef, players: tuple[PlayerSnapshotRef, ...], *, bases: Mapping[SnapshotRef, SnapshotEnvelope], request: PatchSet[S]) -> SnapshotApplyContext` | Existing validation/source identity и participant checks, publication UID creation; прежние ValueError/infrastructure errors |
| `_apply_to_target`: один handler apply и immediate receipt validation | Новый `service/snapshotSectionApplication.py`, `SnapshotSectionApplication[D](registry: SectionRegistry[D], contexts: SnapshotAttemptContextBuilder[D], receipts: SnapshotReceiptValidator)`; `apply[S: DomainSection](section: DomainSection, section_index: int, context: SnapshotApplyContext, bases: Mapping[SnapshotRef, SnapshotEnvelope], request: PatchSet[S]) -> SectionApplyReceipt` async | Existing handler dispatch и SectionHandlerContractError normalization; `_ApplyRefused[D]`; C2 до следующего handler. Service сохраняет порядок секций и yield |
| `_apply_to_target`: world/player CAS и trace | Новый `service/snapshotPublicationCas.py`, `SnapshotPublicationCas(world: IWorldPublicationStore, players: IPlayerPublicationStore)`; `publish(context: SnapshotApplyContext) -> None` async | World→players по expected order, прежний CasConflictTrace/PENDING и SnapshotCasConflict; outer transaction owner неизменен |
| `_append_metadata/_append_metadata_and_handoff`: build/append/read/intersection/handoff | Reuse `SnapshotMetadataBuilder.build`; pure `retentionClosure.operation_handoff_refs(envelopes: tuple[SnapshotEnvelope, ...], held: tuple[ArtifactRef, ...]) -> tuple[ArtifactRef, ...]`. Service оставляет вызовы и передачу тех же envelopes; snapshot refs берутся из них | Один build; producer order; inherited/shared/leftover/empty; handoff всегда после read; no CAS после fault |

Existing `_ApplyRefused`, `_SnapshotValidationRefused[D]`, `SnapshotCasConflict`
переносятся в `service/snapshotAttemptErrors.py` без новых payload/классов ошибок;
импорты consumers, включая SQLite commitScope, мигрируют на owning модуль.
Старые private delegates исключительно ради тестов не оставляются: tests вызывают
соответствующих внутренних владельцев, а ordering проверяют на service seams.
Внутренние классы не создают нового public apply или DAG API.

Файлы изменения: этот план; artifacts `holderStore.py`, `catalogStore.py`,
`leaseStore.py`, новый `holderEvents.py`; Snapshot `worldSnapshotService.py`,
`attemptContextBuilder.py`, `snapshotRequestValidator.py`, `retentionClosure.py`,
перечисленные новые модули; SQLite `snapshotCore/commitScope.py`; actual tests,
использующие перенесённые private methods/carriers/patch targets. `executionPins.py`
не требует переноса `_release_pin`: его typed pin boundary сохраняется.

Порядок разработки: holder event owner и все callers → Snapshot owners с reuse →
перевод service/test consumers → scoped typing и runtime regression. После каждого
патча запрашивай открытие diff по AGENTS.md. При `queued` продолжай работу.
Новые public semantics или перестановка effects требуют отдельного exact trace
и решения пользователя. CRUD, DAG/Engine, полный apply, 01B/C/D и Stage2 OUT.

Приёмка: fresh scoped-held/receipt/atomicity/attempt/drain/lease checks, дополнительно
catalog/transition/pin consumers и admission/claim/typing tests. Проверить ошибки
и cause, unknown/cancellation, rollback, generic T, unchanged schema/IDs. Никаких
Any/cast/ignore/model_construct для обхода типов. Архитектурный критерий отдельно
от PASS тестов: изменение validation, target construction, intersection, receipt
или CAS алгоритма не требует изменения service при прежнем порядке этапов.

#### Фактический итог extraction и проверки — 2026-12-07

- `SqliteArtifactHolderEvents` — 62 строки тела; `SqliteArtifactHolders` — 223.
  Старые private event primitives удалены, catalog/leases больше не импортируют
  holderStore ради механизма. GC/drain тестовые перехваты перенесены на events.
  Pin boundary `_release_pin` сохранена.
- `WorldSnapshotService` — 54 строки тела: composition wiring, admission→claim,
  build→append→read→intersection→handoff, section loop, yield→CAS. Semantic jobs
  указаны в карте; нет compatibility delegates перенесённых методов. Один builder
  разделяется validation/application jobs; отдельный builder отвергается по producer.
  CAS exception определён только в snapshotAttemptErrors; commitScope использует его.
- Generic `S/D/T` проверяются в `tests/typing/snapshotCore/currentResultBounds.py`.
  Runtime roster registry имеет `type[BaseModel]`, поэтому collector проверяет
  допустимость issue, а `list[D]` сохраняет тип проверенных handler diagnostics для
  `_SnapshotValidationRefused[D]`. Проверки выполняются в прежнем порядке, без casts.
- Holder/catalog/lease/GC/transition/pin: 64 tests PASS, 194.182 s — suites
  `test_scoped_held`, `test_publication_drain_boundary`, `test_leases`, `test_gc`,
  `test_transition_drain`, `spatial_pack.test_execution_pins`,
  `spatial_pack.test_manifest_pin_retention`.
- Snapshot scoped-held/receipt/atomicity/attempt/drain/lease/claim/current-binding:
  72 tests PASS, 114.476 s. Это восемь suites из snapshotCore: storage.artifacts
  test_scoped_held/test_publication_drain_boundary/test_leases; contracts
  test_receipt_facts/test_publication_current_binding; storage.publication
  test_atomicity/test_attempt_transaction/test_claim_mapping.
- Admission/typing/receipt/Lifecycle snapshot validation: 32 tests PASS, 3.226 s.
  После добавления двух новых tests на service sequencing/caller failure и foreign
  producer: receipt_facts + typing повторно 17 tests PASS, 3.219 s. Проверяют сам
  service, а не только jobs. Счётчики пересекающихся прогонов не суммируются.
- Project valid Pyright и explicit holderEvents/holderStore/leaseStore/service —
  0 errors; Lifecycle nodes positive config — 0 errors. `test_typing` сверяет
  также точные expected negative diagnostics. Backend/commit не запускались.
- Explicit catalogStore показывает 9 прежних reportOptionalMemberAccess в `_lease`:
  восстановленная допатчевая версия в памяти даёт те же 9. Локальная `refuse()`
  всегда raises, но аннотирована `None`; экспериментальная аннотация `Never`
  только в памяти даёт 0. Этот отдельный долг НЕ исправлен в текущем пакете.
- Runtime SQLite тесты выполнены с разрешённым расширенным доступом после WinError5
  на temporary directory. Первый объединённый ограниченный прогон без результата
  прерван и не учитывается как PASS.
- После каждого patch запрошен Codex review; ответы queued относятся к открытию
  панели и не устанавливают видимость карточки. По актуальному AGENTS.md работа
  продолжена без ожидания. Независимая архитектурная приёмка остаётся OPEN;
  public apply, 01B/C/D, Stage2 и production DAG wiring не реализованы этим пакетом.

Existing `app.application.artifacts.contracts.holderPort.IArtifactHolders.handoff(scope:CommitScope, lease:OperationLeaseRef, snapshots:tuple[SnapshotRef,...], retained_refs:tuple[ArtifactRef,...])->None` — async. Concrete `app.db.repositories.sqlite.artifacts.holderStore.SqliteArtifactHolders` заимствует scope, приобретает каждому snapshot holds его metadata closure и снимает только перечисленные operation holds. Собственного commit нет.

Existing holders/is_held не перечисляют полный operation set и не принимают scope. `SqliteOperationArtifacts.read(scope:CommitReadScope, operation_id:EntityUid)->tuple[ArtifactRef,...]` — внутреннее чтение, не authority port. Его JOIN/DISTINCT не доказывает отсутствие orphan/повреждённых holder chains и не проверяет fence. `IOperationStore.read` не принимает scope. Достаточного existing public application метода для заявки не обнаружено.

Принятая дельта **existing IArtifactHolders**, реализация в existing SqliteArtifactHolders:

```python
async def read_operation_held(
    self, scope: CommitScope, lease: OperationLeaseRef,
) -> tuple[ArtifactRef, ...]: ...
```

Imports уже имеются в holderPort.py: CommitScope из `app.application.worldSnapshot.contracts.commitScope`, OperationLeaseRef из `app.dataModel.artifacts.lifecycle.lease`, ArtifactRef из `app.dataModel.artifacts.references`. Это внутренний scoped storage contract для atomic apply, не DAG POJO/public pipeline; scope не транспортируется через DAG. Snapshot передаёт lease исходного PublicationOwner, а не lease из пользовательского payload. PublicationOwner сейчас содержит только lease: новой authority семантики wrapping не добавляет.

## Проверки и lifetime

1. Strict lease validation; registry проверяет issued writable scope, текущие task/connection/lifetime и operation_id(scope)==lease.operation_id. Через existing bind(scope), без вложенной transaction и без reentrant bind. Composition holders/operations/history/access/coordinator — existing общий graph.
2. В том же scope existing helpers проверяют persisted operation/event/terminal/evidence и admission chain до сравнения binding/fence. Требуются exact lease, CLOSED admission и APPLYING. Read не проверяет drain и не ждёт writers: это ответственность existing handoff. Publication request-fingerprint admission остаётся у claim/attempt builder.
3. Получить artifact_id из operation holder events всех fences, **без inner JOIN, скрывающего orphan**. Existing catalog/holder primitives проверяют descriptor и полные chains до dedup/empty. Валидные historical holds другого fence исключаются из результата; broken/future-fence/orphan остаются infrastructure fault. Выбрать active holds exact operation+current fence. Fixture старых active fences не доказывает наличие production resume producer и не разрешает новый resume. Cancel и all-fence observer сохраняют свои инварианты.
4. Вернуть unique tuple в порядке kind.value/format_key/format_version/content_hash. Sealed/body verification не обещается этим read; handoff сохраняет проверки своих targets. Empty законен после проверки attempt и всех найденных chains. Частичного результата нет. Новая таблица/index/holder policy не требуется.

Метод не приобретает/снимает holds, не меняет admission и не коммитит. Tuple — проверенное наблюдение внутри текущего outer write UOW, не token для другой task/transaction. Нельзя вынести read до claim либо заменить его independent latest read. После возврата consumer в том же scope вычисляет intersection с union retention_closure новых metadata и вызывает existing handoff. Handoff повторно проверяет свои preconditions перед append; наличие tuple не отключает эти проверки.

## Errors и atomicity

Malformed lease — existing ValidationError. Invalid scope, scope-operation mismatch, stale/binding/phase/admission failures и persisted/SQL faults — PublicationInfrastructureError с cause для перехваченной ошибки. Exact ArtifactLeaseRefused из existing _lease нормализуется только в новой read boundary; собственные phase/scope-operation checks сразу infrastructure. UnknownCommitOutcome и CancelledError сохраняются без переклассификации. Нет нового carrier/code и blanket catch вокруг Snapshot consumer. Wrong phase означает потерю предусловия claimed attempt, не обязательно programmer error: cancellation может победить между claim и outer UOW; внутри BEGIN IMMEDIATE concurrent writer не меняет phase. Поздний terminal не превращается lookup в replay.

Причина выбора: сохранена прежняя internal infrastructure taxonomy; mapping по случайным exceptions helpers отклонён. Из старого proposal удалены read-owned drain и sealed guarantees: отдельного consumer этих гарантий нет, authoritative checks остаются в handoff. Old-fence filtering — явно принятое изменение read, не изменение cancellation или доказательство штатного resume.

Lookup не изменяет effects; последующий handoff provisional. Любой fault прерывает apply до следующих CAS; rollback внешнего owner отменяет domain writes/metadata/holds/CAS вместе. Unknown rollback/commit остаётся unknown, без record_refusal/компенсационного release/автоматического retry. После окончания scope tuple не является доказательством актуального удержания.

## Actual handoff semantics и предел подтверждения

- Shared ref получает отдельный SnapshotHolder для каждого metadata closure, который его содержит.
- Inherited ref из metadata получает destination hold, даже если отсутствует в transferred.
- Partial transferred снимает только указанные operation holds; leftovers и прежние holders сохраняются.
- Empty transferred не отменяет приобретение destination holds.
- Existing previous-release+destination check поддерживает повтор handoff. Новый lookup возвращает current active set, не реконструирует прошлый transferred; exact terminal replay — owning Publication, не повтор apply.
- Existing handoff сам не требует равенства retained_refs полному intersection; допускает destination через ArtifactRetentionHolder вне snapshot planned set. Для полного Snapshot apply exact intersection формирует и проверяет Snapshot. Не усиливать существующий general port этим consumer-specific требованием молча.

## Приёмка дельты

### Evidence реализации — 2026-12-07

- `backend/app/application/artifacts/contracts/holderPort.py`: typed read port; `backend/app/db/repositories/sqlite/artifacts/holderStore.py`: scoped implementation через existing catalog/holder validation. Поле `_stage_drain` явно аннотировано `IStageExecutionDrain`: устраняет Pyright Never при сохранении exact-type/access guard, runtime semantics не меняются.
- `backend/app/application/worldSnapshot/service/worldSnapshotService.py`: `_append_metadata` возвращает построенные envelopes; `_append_metadata_and_handoff` сам получает exact holds и вычисляет intersection, внешний `transferred` удалён. Единственный найденный test caller обновлён. Публичный apply не добавлен.
- `backend/tests/snapshotCore/storage/artifacts/test_scoped_held.py`: real SQLite scope/admission/binding/fence checks; invalid/expired/read-only/foreign task/database scope; corruption/orphan; historical/future-fence; ordering/empty/no writes; SQL fault cause, Unknown/cancellation preservation. Historical fence — defensive fixture, не production resume proof.
- `backend/tests/snapshotCore/contracts/test_receipt_facts.py`: same-envelope identity/build-once, producer order и empty intersection/handoff. Это mock consumer evidence, не физический commit.
- `backend/tests/snapshotCore/storage/publication/test_atomicity.py`: lookup fault после append не вызывает CAS и откатывает metadata; cancellation после handoff откатывает holds/heads; успешный intersection оставляет leftover operation hold. Peer connection проверяет durable состояние.
- Из backend: `.venv/Scripts/python.exe -B -m unittest tests.snapshotCore.storage.artifacts.test_scoped_held tests.snapshotCore.contracts.test_receipt_facts tests.snapshotCore.storage.publication.test_atomicity tests.snapshotCore.storage.publication.test_attempt_transaction tests.snapshotCore.storage.artifacts.test_publication_drain_boundary tests.snapshotCore.storage.artifacts.test_leases -q` — **62 PASS, 113.171 s**. Выполнено с доступом к temporary test DB после WinError 5 обычного запуска.
- Из backend: `.venv/Scripts/python.exe -B -m unittest tests.snapshotCore.contracts.test_typing -q` — **1 PASS**, positive config и точные expected negative diagnostics. Из repo: `node node_modules/pyright/index.js -p backend/tests/typing/snapshotCore/pyrightconfig.valid.json backend/app/db/repositories/sqlite/artifacts/holderStore.py backend/app/application/worldSnapshot/service/worldSnapshotService.py` — **0 errors**; полный valid config также **0 errors**.
- Это проверка исполнителем локальной дельты, не независимая приёмка. Отдельные scope subcases не суммируются как отдельные unittest tests. Direct apply, 01B–D, Stage 2 и full production wiring не закрыты. Review UI возвращал queued; видимость diff не подтверждена, пользователь разрешил продолжение после чтения файлов.

Контракт согласован владельцами и принят пользователем; повторное проектирование не требуется. Проверить реализацию: same-scope staged attempt; invalid/expired/read-only/foreign task/database/operation scope; stale binding/fence, missing/open admission, wrong phase; corrupt chain/orphan/future fence до результата; historical old-fence filtering; unique deterministic order; valid empty; отсутствие writes/drain/seal calls в read. Consumer checks: build один раз, те же envelopes, exact intersection и producer order, partial/shared/inherited/empty, handoff даже при empty, lookup failure после append без CAS/terminal, подтверждённый rollback и приоритет unknown acknowledgement. Existing handoff guards и all-fence observer/cancel regressions сохраняются. Scoped typing проверяется отдельно; runtime PASS не выводится из static. Новые тесты — в owning подпапках snapshotCore/storage/artifacts и snapshotCore/storage/publication, не корне tests. Standalone ARCH-STAGE не ждёт этой дельты.
