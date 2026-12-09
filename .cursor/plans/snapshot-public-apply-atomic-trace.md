# Snapshot public apply — S3 atomic trace и contract gates

## Retention protection: impact на consumer — 2026-12-09

Текущий адресный остаток, не пересмотр принятого Snapshot/H3 и не новый алгоритм:
`WorldSnapshotService.apply` предварительно читает holders и отвергает retention-only;
`SnapshotArtifactVerifier` проверяет correspondence owning failure. По принятой
exact границе обязателен cutover этих consumers на atomic Artifacts protection/
verification: ref и claimed lease на входе, actual holder в success, requested
operation holder в failure. Только owning unavailable переводится в diagnostic
после rollback; IO/unknown/cancel сохраняются. Claim/terminal replay предшествует
verification, publication UOW следует после неё. Unused API не завершает этот шаг.

Owner правок — Snapshot; подробные причины, файлы fixtures, acceptance и порядок —
[единственный delivery Artifacts](artifacts-public-staging-dag.md#причинная-карта-независимого-trace--2026-12-09).
Prepared CLOSED operation — принятое пользователем предусловие локального среза;
successful PublicationOwner сам CLOSED не доказывает. Generator/production preparation
wiring выполняется позже и не блокирует этот срез. No automatic staging в Snapshot.
Пользователь 2026-12-09 ответом «Ок» принял exact retention пакет и scoped C1–C6
code-go новым исполнителям. Источник и единственный нормативный roster —
[ТЗ, Exact freeze / code-go](../../docs/tz_world_snapshot.md#artifacts-protection-и-verification-перед-публикацией).
API/consumer error transport и physical pin/foreign-operation policy этого пакета
больше не decision OPEN. Это не runtime PASS, N5 или production activation.
Исторические PROPOSED сведения ниже не переоткрывают уже принятый scoped 01A.

### Owning consumer уточнение — 2026-12-09

Это consumer-обязательства Snapshot по принятому пакету из `docs/tz_world_snapshot.md`
§«Artifacts: protection и verification перед публикацией», не отдельный roster API.
В этой документальной синхронизации runtime не менялся. Actual public `apply` существует;
ниже исторические сообщения об отсутствии public orchestration не описывают
текущее состояние. Единственный delivery/cross-domain G1 остаётся в плане Artifacts.

**Source → producer → consumer:** admitted named PatchSet → обход
`request.sections`, затем `section.patches`, затем `patch.header.artifacts` →
stable unique полных ArtifactRef по первому появлению → SnapshotArtifactVerifier →
owning `IArtifactStaging[T].verify_for_publication(ref, claim.lease)`. Lease берётся
только из PublicationOwner того же admitted request. Уникальность по полному ref,
не только hash; producer order не сортируется. На unique ref один owning вызов.
Snapshot удаляет preliminary `holders(ref)` и самостоятельный выбор snapshot/
operation/retention holder; не открывает внешний guard и не вызывает public verify
в дополнение к новому методу. Один guard/reuse остаётся обязанностью Artifacts.

**Correspondence:** success — existing VerifiedArtifactRef с exact исходным ref.
Если actual holder — OperationHolder, его lease обязан полностью совпадать с
claimed lease; SnapshotHolder допускается как owning-selected protected holder,
а не как заранее угаданный Snapshot operand. Foreign operation holder либо иной
undeclared success branch — contract infrastructure fault. Проверку физической
валидности snapshot holder выполняет Artifacts; Snapshot не повторяет lookup.
Unavailable — existing ArtifactVerificationUnavailable с validated failure.ref,
равным исходному ref, и failure.holder == OperationHolder(claim.lease), даже если
внутри guard выбирался snapshot holder. Чужая correlation — infrastructure fault
с cause, не ARTIFACT_UNAVAILABLE. Новых DTO/enum/error-wrapper не вводится.
Принято atomic acquire current operation hold из valid live retention/pin/foreign
protection без снятия original holds. Foreign hold может быть источником физической
защиты, но не возвращаемым current operation holder. Physical protection не
заменяет Pack authentication или Source provenance и не наследует чужую authority.

**Порядок/эффекты:** claim/exact terminal replay → protection/verification каждого
unique ref → publication UOW с прежним expected/H3/Time порядком. Success появляется
только после confirmed exit owning protection; вновь приобретённый operation hold
не освобождается Snapshot сразу после verification. Его lifetime до публикации
должен обеспечивать owning release policy; одного success POJO недостаточно.
Только owning unavailable агрегируется existing collector в producer order как
ARTIFACT_UNAVAILABLE. Отказ verification UOW должен завершиться confirmed rollback
до передачи unavailable; собранный отказ затем прерывает publication UOW до
expected/source/handler effects, и record_refusal вызывается только после confirmed
rollback. Успешные protection UOW предыдущих refs не объявляются откатившимися
вместе с последующей неудачей. IO/corruption/unknown/cancellation не агрегируются
как unavailable, не запускают retry и не вызывают ручной release/compensation.
Exact terminal replay не выполняет protection IO. Empty refs не создают фиктивный
protection вызов и не отменяют поздние scoped handoff prerequisites.

**Prepared CLOSED / локальный G1:** входом служит уже подготовленная operation:
existing finish_preparation завершена до claim. Это принятое предусловие, не OPEN
выбор production producer. Real SQLite composition должна доказать persisted CLOSED;
claim только выдаёт current owner и сам этого не доказывает. Условие сохраняется
для borrowed/retention refs без новых staged bytes. finish(lease, ()) допустим лишь
при действительно пустом operation-held наборе; empty refs не разрешают поздний
admission-less scoped read. Snapshot не вызывает open_operation/finish_preparation/
stage для восполнения подготовки. Generator/production preparation wiring — позже,
вне локального среза и не gate его приёмки; fixture не доказывает production wiring.

**Admission/phase Error boundary:** clean missing/binding/fence/open сохраняют
existing ArtifactLeaseRefused с исходным lease, requirement=CLOSED и owning code
по таблице ТЗ; это не ARTIFACT_UNAVAILABLE/REJECTED и не разрешение retry. Corrupt
persisted state остаётся infrastructure. При exact current fence и phase != APPLYING
принят existing PublicationInfrastructureError как invalid invocation context,
не corruption; changed fence сохраняет existing typed mismatch. Snapshot не создаёт terminal,
record_refusal или cleanup вследствие этих ошибок и не отменяет ранее committed
protection UOW; уже записанный terminal сохраняется. Unknown/cancellation сохраняют
owning transport/priority. Actual verifier не перехватывает ArtifactLeaseRefused;
принято сохранить clean lease refusal без нового declared node Error, wrapper
или blanket lease→infra mapping. Это решение не меняет node payload.

**Обязательства реализации и проверки принятого пакета:** Artifacts обеспечивает success/failure
correspondence, rollback-before-unavailable, lifetime после confirmed acquire,
standalone release против APPLYING и принятую physical pin/foreign-operation policy;
Publication сохраняет принятый admission error transport и
claim/replay/terminal ordering. Snapshot сохраняет S/D/T, typed diagnostics,
H3/Time, поздний same-envelopes intersection и scoped handoff release. No refs не
служит основанием молча расширить accepted 01A на admission-less операции.

Критерии consumer cutover: retention-only проходит реальный owning API без
prelookup; два независимых unavailable дают два diagnostics в исходном порядке;
wrong ref/lease и undeclared success holder дают infrastructure fault; unknown
rollback не записывает refusal; replay не вызывает verification; confirmed acquire
сохраняет protection до разрешённого handoff. Actual tests/runtime/typing этого
cutover не предъявлены: OPEN. По review checklist scope/reuse/порядок описаны;
Документальная синхронизация scope/предусловия с ТЗ выполнена; accepted CLOSED не
переоткрывается. Decision OPEN exact пакета сняты; lifetime/runtime/typing evidence
consumer cutover ещё требуется. Independent Source provenance, полный production
route и N5 не закрыты этим решением и не превращаются в local production-caller gate.
Новые DAG-маршруты, изменение S/D/T и H3/Time не входят в правку; новые тесты и wire
модели не добавлены (N/A для документальной дельты). Общая приёмка не заявлена.

## Текущий delivery apply — решение пользователя 2026-11-24

### Уточнение пользователя 2026-11-25: причина PROPOSED и условие подключения

`IArtifactHolders.read_operation_held(scope: CommitScope, lease: OperationLeaseRef) -> tuple[ArtifactRef, ...]` имеет статус **PROPOSED как новый внутренний метод Artifacts**. Причина: в проверенном коде нет port/export и реализации метода; есть owning предложение, поддержка Publication и consumer PASS Snapshot по сигнатуре/размещению, но документированный финальный scoped verdict владельца не найден. Сумма этих подтверждений не выдаётся за готовую реализацию или общую приёмку. Конкретного несогласованного архитектурного выбора, требующего решения пользователя, сейчас не выявлено.

Метод нужен, потому что existing holders/is_held не перечисляют весь operation-held набор в текущем scope, а internal repository read без проверки lease/fence/attempt не является достаточной authority. Snapshot должен получить проверенный полный набор удержаний для вычисления transferred intersection, сохранив transaction/rollback/unknown guarantees. Это причина появления нового метода, а не требование нового DAG-входа.

По решению пользователя **PROPOSED не блокирует независимое написание кода Snapshot**. Готовность метода — условие завершения зависимого handoff-подключения и приёмки полного apply. Владельцы завершают техническую сверку и реализацию; до наличия проверенного порта зависимое подключение не объявляется готовым. Запрещены фиктивный successful lookup, authority fixture, independent latest read и прямой raw repository вместо порта. Исторические contract-only/no-code-go формулировки ниже не отменяют новое разрешение независимой внутренней реализации. Node POJO, генератор/gameplay и весь Pack completion не включаются в это условие.

**Приоритет scope/разрешения:** пользователь уточнил «Пока маршрут не закрыт, я не даю добро». Текущий проход — только контрактное закрытие apply/handoff; зависимая реализация/активация не разрешена. IN: готовый typed PatchSet, synthetic participants/caller и настоящая owning authority внутри transaction boundary. Генератор, gameplay и верхнее получение inputs — EXTERNAL OUT; их реализация, APIs и ноды не являются gates и задания им не выдаются. Проверка existing gameplay_started в expected publication не означает реализацию gameplay. Весь Pack completion и standalone stage не prerequisites scoped handoff. Таблица ниже — внутренние подключения Snapshot, не список новых междоменных OPEN; admission PASS сохраняется.

**Admission → fingerprint → claim реализован и принят.** Actual: SnapshotRequestValidator.validate → PatchSetCodec.fingerprint → WorldSnapshotService._claim_publication, соединённые `_admit_and_claim`. Источник concrete model/registry — один request_codec; public fault/mixed diagnostics описаны в [owning контракте](snapshot-public-methods-contract.md). BUG-ENUM-01 учитывается отдельно в [реестре дефектов](domain-error-enum-bugs-2026-11-24.md): он не возвращает принятый срез в архитектурный OPEN. Общий public apply ещё требует внутренней сборки. Ниже прежние пять OPEN и отсутствие request validator — историческая инвентаризация до реализации, не текущий backlog.

### Остаток внутренней сборки (не новое согласование H2/C2/H3)

### Карточка consumer: assemble → apply_snapshot (synthetic binding)

**Owning ответ по node POJO §3–4, 2026-11-24:** public IO/Error boundary из [карточек нод](dag-write-node-pojo-contracts.md) совместима со Snapshot. `MockApplySnapshotInput.patch_set: MockPatchSet` передаётся единственным аргументом `apply`; exact `MockSnapshotApplyResult` возвращается в `MockApplySnapshotOutput.value` для всех трёх business categories. На ребре assembled.value → input.patch_set нет преобразования; PatchSetAssemblyRefused не вызывает apply. Это подтверждение domain boundary, не принятие proposed NodeIds/wrappers/registration.

Исчерпывающий **declared exception roster целевого публичного apply**: (1) `SnapshotPublicError`, payload `.fault: SnapshotPublicFault`, с пятью kind INVALID_INPUT, ADMISSION_REFUSED, BUSY, INFRASTRUCTURE_FAILURE, OUTCOME_UNKNOWN; (2) `SnapshotOperationCancelledError`, payload `.outcome: OperationCancelled`; (3) `asyncio.CancelledError` как invocation control path, вне NodeError union. Expected unknown публикуется как SnapshotPublicError/OUTCOME_UNKNOWN с сохранённым cause, не как четвёртый business category или третий declared domain exception. Поэтому предложенный `SnapshotPublicNodeError | SnapshotOperationCancelledNodeError` достаточен для declared domain errors; leaf ловит только два соответствующих public exception, переносит payload целиком, не классифицирует raw exceptions и не инициирует retry. Неожиданный raw failure остаётся engine infrastructure failure, не расширяет declared domain roster. Ошибки constructor/composition вне вызова apply не являются дополнительной declared ветвью ноды.

Статус: POJO и `application/worldSnapshot/contracts/applyPort.py::IWorldSnapshotApply` существуют; весь public target ещё не реализован/не принят. Рoster выше — обязательство target implementation, а не утверждение, что current private helpers уже имеют эту внешнюю boundary. Admission PASS не доказывает full apply; node implementation, registration и evidence остаются отдельными статусами. Новый код/IDs не разрешены этим owning ответом.

**Приоритет координации:** координатор сверяет только node Input/Output/Error, exact POJO mapping на ребре и orchestration. Transaction/codec/held-refs internals ниже — ответственность owning Snapshot/Artifacts, не материалы обязательной DAG-приёмки и не самостоятельные DAG gates. Исторические internal reviews не расширяют текущую координацию. Snapshot предъявляет публичные guarantees и честный статус готовности метода; несовместимость public ребра исправляет владелец контракта, не DAG payload adapter. Зависимый code-go до закрытия маршрута не дан.

Единица сверки: `assemble_patch_set` success → `apply_snapshot` Input → public method → Output/Error → DAG consumer. Имена nodes обозначают согласованный маршрут, не утверждение actual registration. Source imports composition: `tests.lifecycle.support.snapshotContracts::{MockAssemblyInput, MockPatchSet, MockSectionUnion, MockDiagnostic, MockSnapshotApplyResult}`; `MockSectionUnion = LifecycleSectionAB | TestDomainSectionA | TestDomainSectionB`, типы из `tests.lifecycle.support.mixedContracts` / `domainSections`. Diagnostic union = owning `LifecycleApplyIssue | MockSubjectIssue`. Это synthetic composition, не production домены.

**Соседний Output → Input:** PatchSetAssembler, связанный с request_model=MockAssemblyInput/result_model=MockPatchSet, возвращает при успехе сам exact MockPatchSet; отдельного success wrapper не требуется. PatchSetAssemblyRefused не передаётся в apply. Consumer требует exact MockPatchSet, а не bare PatchSet[MockSectionUnion], не assembly input и не новый Snapshot DTO. Все поля inherited из `app.dataModel.patch.request.patchSetData.PatchSetData`: format_version:FormatVersion; operation_id:EntityUid; preparation_fingerprint:RevisionHex; world_uid:EntityUid; timeline_id:EntityUid; turn_id:Annotated[StrictInt,Field(ge=1)]; expected_world:WorldPublicationRef; expected_players:tuple[PlayerHeadExpectation,...]; sections:tuple[MockSectionUnion,...]. Общие типы — `patch.values`, `identity.uid`, `validation.diagnostics.runtimeIssueContext`, `worldSnapshot.identity.publication`. Поля обязательные, strict/frozen; порядок sections сохраняется. Concrete assembler/codec binding должен использовать один MockPatchSet class object и registry полного roster; Snapshot не пересобирает результат.

**Public target method:** `app.application.worldSnapshot.contracts.applyPort.IWorldSnapshotApply[MockSectionUnion, MockSnapshotApplyResult].apply(patch_set: PatchSet[MockSectionUnion]) -> MockSnapshotApplyResult`, async; exact runtime input ограничен named MockPatchSet через request_codec. Реализация target — WorldSnapshotService; `_admit_and_claim` не подменяет public apply. T = exact MockSnapshotApplyResult, H2 result/record binding один для записи/replay; новых IDs этим описанием не назначается.

**Business Output T:** category:SnapshotApplyOutcomeKind (COMMITTED/CONFLICT/REJECTED), operation_id:EntityUid, request_fingerprint:RevisionHex, committed:SnapshotCommitRefs|None, diagnostics:tuple[LifecycleApplyIssue|MockSubjectIssue|SnapshotApplyRelationIssue,...]. Imports общих result types — `app.dataModel.worldSnapshot.results.apply`, `outcomeKind`, `applyIssues`. SnapshotCommitRefs содержит world_snapshot, player_snapshots, publication. COMMITTED — refs и пустая diagnostics после commit acknowledgement; CONFLICT/REJECTED — committed=None и непустая typed diagnostics. Immutable request mismatch возвращает предъявляемый refusal без перезаписи старой операции; durable refusal после body допустим только после confirmed rollback и записи refusal.

**Public Error → consumer:** `app.application.worldSnapshot.errors.SnapshotPublicError.fault: SnapshotPublicFault` (`dataModel.worldSnapshot.errors.publicFault`) несёт INVALID_INPUT/ADMISSION_REFUSED с ordered closed input_issues и обеими identities None; BUSY/INFRASTRUCTURE_FAILURE/OUTCOME_UNKNOWN с пустыми issues. BUSY/unknown требуют checked operation_id+request_fingerprint; infrastructure до hash имеет обе None. UnknownCommitOutcome сохраняется cause, не T и не основание retry. `SnapshotOperationCancelledError.outcome: OperationCancelled` сохраняет durable operation_id/reason; это отдельный control outcome, не business T. `asyncio.CancelledError` — invocation cancellation после cleanup, не доказательство durable cancellation/rollback. DAG consumer должен различить T, public fault, persisted cancellation и invocation cancellation; exact engine registration/mapping этих branches проверяется отдельно, не выдумывается в Snapshot. Подтверждённый unknown имеет приоритет над возвратом business refusal/успеха.

**Статусы раздельно:** модели/общий apply Protocol существуют; admission→claim реализован и принят; полный метод apply требует внутренней сборки и собственного evidence. Node registration с этим exact Q/T/Error binding в данном проходе не проверена и не объявлена выполненной; новых nodes/IDs не создаём. Existing private/synthetic tests не являются end-to-end evidence public method/node. Read_operation_held/handoff — только внутренняя зависимость способности apply выдать объявленный outcome, не node Input, Output или отдельный workstream. Генератор/gameplay/получение inputs — EXTERNAL OUT. Текущий проход contract-only, без code-go.

| Шаг | Уже используемый контракт / реализация | Недостающее подключение Snapshot и критерий проверки |
|---|---|---|
| Claim → transaction | `_admit_and_claim` возвращает PublicationOwner либо terminal T; transaction port Publication выдаёт CommitScope | Добавить transaction dependency в composition сервиса и связать owner lease/operation с одной outer transaction; terminal возвращать без её открытия. Проверить foreign scope/fence и replay без handlers |
| Expected/source → validation | SnapshotAttemptContextBuilder/AdmittedSectionView, dependency validator с SectionFingerprint, `_validate_sections`, H3 source binding | Собрать expected world/player/gameplay/timeline/turn guards и source resolution на исходной publication; затем dependency binding и все validate. Один immutable context/view и pinned mapping на attempt, без latest/sibling writes |
| Validation → apply | `_load_pinned_bases`, `_apply_to_target`, immediate C2 receipt validation | После всех успешных validate дочитать remaining bases с reuse source metadata; назначить world/player refs и next_publication один раз, передать общий scope. Отказ apply останавливает остальных и откатывает предыдущие writes |
| Apply → metadata/handoff → CAS | SnapshotMetadataBuilder, `_append_metadata_and_handoff`, world CAS затем player CAS в `_apply_to_target` | Подключить назначение created_at/refs, receipts и точный transferred set; metadata/handoff выполняются внутри yield до CAS. Все эффекты используют ту же transaction; destination closures не угадываются |
| CAS → terminal → commit | Existing OperationStore.record_terminal / record_refusal, concrete H2 T и publication_binding | Записать terminal COMMITTED внутри scope после CAS; вернуть T только после commit acknowledgement. Отказ записывать отдельным record_refusal лишь после подтверждённого rollback; unknown имеет приоритет, никакого hidden retry |
| Публичная граница | IWorldSnapshotApply[S,T], SnapshotPublicError и persisted SnapshotOperationCancelledError | Соединить перечисленные стадии в public apply и полный error mapping без partial success/NotImplemented. Invocation cancellation не заменяет persisted cancellation; engine mapping — отдельная задача |

Критерий завершения сборки: тест вызывает public apply, а не вручную private chain; проверяет happy path с artifact refs, terminal replay, validation refusal, receipt fault после первого write, world/player CAS conflict, rollback metadata/holds/terminal, потерю commit acknowledgement, scope expiry и наблюдение вторым connection. Existing synthetic/private tests сохраняют свой локальный PASS и не подменяют этот критерий. При реализации apply соблюдать зафиксированный ниже порядок; Snapshot не собирает PatchSet, не вызывает foreign public pipeline, не переносит domain predicates в DAG/сервис.

### Time / Lifecycle: принятые контракты и оставшиеся подключения

| Участник | Принятая граница, которую используем | Конкретная работа интеграции |
|---|---|---|
| Time IC-1 | Native TimeAdvanceSection, Time-owned handler/codec и source reader; TimeSnapshotApplyResult с current pair (1,20150), H2 publication_binding, H3 pinned source | Подключить registry/request codec/result binding и scoped Time ports к public attempt; source metadata разрешить до validate, remaining bases после. Прогнать публичный commit/retry/refusal вместо одного private caller. Новый Time контракт не требуется по факту отсутствия этого wiring |
| Time settings + advance | Принятые исходная clock.point/effective_at и общая исходная publication, Time-owned batch; predicates Time/World; SnapshotApplyContext.next_publication уже существует | Подключить settings participant к тому же scope и assigned context; проверить обе validation до writes, отсутствие чтения sibling writes, expected-version conflict и no-op inherited state. Exact settings handler/source binding сверять по актуальному owning time-domain.md; старое «нет next_publication» не повторять как блокер. Наличие/необходимость dependency edge доказывает владелец конкретными inputs, Snapshot не назначает edge сам |
| Lifecycle synthetic A/B | D1–D7, section.domain_evidence, LifecycleSectionHandler и subject handlers; общий admitted view, accepted-change lookup; local H2 carriers → composition MockSectionRefused/MockSnapshotApplyResult из snapshotContracts.py; [binding contract](entity-lifecycle-binding-apply-contract.md), [manifest](lifecycle-mock-result-manifest.md) | Подключить существующую mock composition к public apply/transaction, передать тот же immutable view в validate/apply, scoped readers/writer и assigned refs. Проверить authoritative retry/no-op, subject refusal после Lifecycle validate, rollback и receipt. Не переносить Time H3/ID20150 автоматически. Реальные producers/SQL adapters вне этого synthetic scope |

Это implementation obligations, не новые OPEN принятых контрактов. Обнаруженное несовпадение предъявляется адресно Output→Input через координатора; отсутствие production adapter не отменяет локальное принятие. Полный rollout/ARCH-0 и реальные предметные producers вне данного документального обновления.

### Предъявление Artifacts: exact transactional handoff

**Consumer сверка scoped lookup, 2026-11-24 — PASS документального Output→Input.** Прочитан [owning proposal](artifacts-scoped-held-refs-contract.md): единственное имя `IArtifactHolders.read_operation_held(scope: CommitScope, lease: OperationLeaseRef) -> tuple[ArtifactRef,...]` (async), реализация у SqliteArtifactHolders. Ранее возможное read_operation_refs не вводится. Полный validated unique tuple, persisted-first integrity, lease/fence/APPLYING/closed/drained и отсутствие partial result достаточны Snapshot для вычисления transferred. Guard/corruption → PublicationInfrastructureError, malformed lease → ValidationError; unknown/cancel не переопределяются. Scope operation identity проверяет adapter через registry accessor, не через вымышленное поле scope.operation_id. Это consumer PASS предложения; общей приёмки и реализации порта ещё не заявлено.

**Точное место подключения:** внутри yield `_apply_to_target`, после всех apply и immediate receipt checks: один раз `SnapshotMetadataBuilder.build(...)` → append всех полученных envelopes в текущем scope → `held = await holders.read_operation_held(context.scope, lease)` → `transferred = tuple(ref for ref in held if ref in closure_union)` → existing `holders.handoff(...)` → выход из yield → world CAS → player CAS → record_terminal → внешний commit. closure_union строится existing retention_closure из тех же построенных/appended envelopes, включая наследованные состояния; повторный build или independent history/latest read для расчёта не нужен. Порядок transferred сохраняет owning порядок held, дубли отсутствуют. Lookup находится непосредственно между append metadata и handoff; он не переносится до claim/validation/apply и не меняет принятый порядок фаз.

**Оставшаяся локальная дельта wiring:** current `_append_metadata_and_handoff` принимает готовый transferred и `_append_metadata` скрывает построенные envelopes. При реализации полного apply нужно внутри Snapshot связать однократный build/append с closure calculation и scoped lookup; чужой caller не поставляет authoritative transferred. Exact внутреннее разбиение методов — ответственность Snapshot, не новый междоменный DTO. Existing helper с explicit subset не доказывает full-apply policy. Lookup fault после metadata append выходит наружу для rollback всей попытки, не допускает handoff/CAS; None handoff остаётся provisional. Тест должен доказать порядок append→lookup→handoff→CAS и отсутствие следующих стадий при lookup failure, общий scope/lease, exact intersection и сохранение leftovers. Нового кода до общей узкой сверки нет.

Actual port `application/artifacts/contracts/holderPort.py::IArtifactHolders.handoff(scope: CommitScope, lease: OperationLeaseRef, snapshots: tuple[SnapshotRef,...], retained_refs: tuple[ArtifactRef,...]) -> None` (async). Вызов уже находится в `WorldSnapshotService._append_metadata_and_handoff` после append metadata:

```python
await holders.handoff(
    context.scope, lease,
    (context.world_snapshot, *context.player_snapshots), transferred,
)
```

**Вход:** scope текущей outer transaction; lease исходного claim (identity OperationHolder(lease), включая operation/world/kind/preparation/fence); только назначенные snapshot refs этой попытки; unique exact ArtifactRef tuple `transferred`. Это не все refs запроса и не все исторические holds. Для полного apply Snapshot вычисляет transferred как пересечение refs исходного operation holder с union retention_closure построенных metadata; источник operation-held refs должен быть pinned/проверен через Artifacts authority текущего attempt, не caller payload. Конкретное подключение этого lookup/verification к orchestration ещё требуется; нельзя заменять его угадыванием или независимым latest read. Empty tuple допустим, но не отменяет приобретение inherited published holds.

**Destinations/effect:** actual SqliteArtifactHolders.handoff читает metadata назначенных snapshots через scope.read_scope. Каждому snapshot приобретает SnapshotHolder для его собственного полного retention_closure, включая inherited refs, а не декартово произведение всех snapshots и transferred. Снимает только OperationHolder(lease) для transferred. Непереданные operation refs и holds старых snapshots/ArtifactRetentionHolder сохраняются. Ref, общий world/player, получает оба соответствующих holds. Прямые acquire/release не вызываются Snapshot вместо этого метода.

**Owning уточнение Artifacts, 2026-11-24:** handoff НЕ вычисляет и НЕ проверяет равенство retained_refs полному пересечению operation holds и snapshot closures. Он допускает subset; ref вне planned snapshot closure также допустим при существующем ArtifactRetentionHolder. Поэтому full-intersection policy полного Snapshot.apply — обязанность consumer wiring и его отдельного теста, не гарантия existing handoff. Успешный None не доказывает полноту выбранного transferred.

**Точный остаток authority подключения:** existing holders/is_held не дают scoped enumeration; OperationStore/Ledger.read не принимает scope; internal SqliteOperationArtifacts.read(scope, operation_id) сам по себе не доказывает lease/attempt authority. Ни один из них не объявляется готовым источником полного набора для этой политики. Координатор запросил Publication о scoped record-read authority. Если её нет, через общую сверку определяется минимальная Artifacts internal enumeration/verification capability: tuple[ArtifactRef,...] в том же UOW с проверками lease/fence/APPLYING/closed writer admission/drained writers. Сигнатура нового порта здесь не принята и не реализуется. Latest read, caller refs и прямой raw repository не заменяют authority. Это один конкретный apply-стык, не зависимость от завершения всего staging.

**Output:** None после завершения проверок/записей в borrowed transaction; это подтверждение выполнения handoff внутри попытки, не durable publication и не внешний COMMIT. Metadata уже appended в том же scope; затем world CAS, player CAS, terminal и только внешний commit acknowledgement. Actual implementation проверяет operation scope, lease/fence/APPLYING, drained writers, ownership metadata, sealed refs и наличие source hold либо доказанного предыдущего handoff. Повтор не снимает чужие holds.

**Errors:** strict malformed DTO → ValidationError; actual duplicate refs, scope/operation mismatch, invalid lease/phase/writers, чужая metadata, unsealed ref/missing source-or-destination retention дают contract/guard errors (в том числе ValueError). IO/SQLite/capability errors распространяются с cause. Snapshot не превращает произвольный ValueError в бизнес-отказ и не продолжает CAS после handoff fault. Exact guard taxonomy подтверждает Artifacts; нового error carrier здесь не вводим. Body failure выходит из outer transaction: metadata/holds/domain writes/CAS откатываются вместе. При неизвестном rollback/commit запрещены success и record_refusal до recovery; возврат None от handoff не доказывает commit. Метод не открывает собственную transaction и не подтверждает внешний commit: `_scopes.bind(scope)` — заимствование существующего scope.

**Статус owning сверки:** Artifacts подтвердил existing вызов, scope.operation_id/lease/fence/APPLYING/closed/drained guards, metadata reads в том же scope, sealed/holder chains, приобретение own closures и release только retained_refs, previous-release+destination-hold idempotency и provisional None/outer rollback. Это подтверждение контракта, не новая runtime-приёмка. Осталась authority полного transferred set, описанная выше. При подключении проверить world-only/player/shared/inherited refs, partial transfer с leftovers, stale/foreign scope/fence, missing/unsealed refs до mutations, idempotent повтор, rollback после handoff/CAS и unknown acknowledgement. Full-intersection assertion принадлежит отдельному Snapshot consumer test; existing partial handoff semantics не меняются.

## Историческая инвентаризация до принятия admission (2026-11-24)

Зафиксирована обратная связь второго междоменного координатора (`Between domain operations (2)`, `01a1f529-898c-7342-82f4-1e68983b3a9c`). Это ограниченная сверка, не общая архитектурная/runtime-приёмка. Три прежних локальных замечания независимого ревью закрыты; локальный C2 и проверенное внутреннее service wiring получили PASS (56 независимо выполненных тестов). Public apply, конкретная Lifecycle integration и ARCH-0 остаются OPEN. Synthetic caller частных методов не доказывает публичный маршрут.

Разделы 1–7 ниже сохранены как исторический trace от 2026-11-14: их preliminary R1–R3, сообщения об отсутствии cancellation carrier и старых mismatch carriers не являются текущими OPEN и не отменяют последующие C2/H2/H3 решения. Текущие owning уточнения: [C2 facts/diagnostics](snapshot-receipt-facts-diagnostics.md), [atomic boundary](snapshot-lifecycle-atomic-boundary.md), [H2](snapshot-refusal-transport-h2.md). Новые междоменные предложения требуют общей сверки назначенным DAG-координатором и решения пользователя; эта запись не объявляет их принятыми.

### Пять стыков для последовательного разбора

| № | Стык / статус | Что требуется зафиксировать до зависимой реализации | Ответственность и критерий проверки |
|---|---|---|---|
| 1 | Admission → claim — OPEN | Exact admission Input/Output/Error, источник concrete request model/registry, producer request fingerprint и соединение с `_claim_publication` | PatchSet владеет invariants и canonical encoding; Snapshot адаптирует admission к своему публичному контракту. Нет копии predicates/serializer, нет предположения «caller уже вызвал assemble». Invalid input не доходит до claim; exact replay не запускает новую попытку. |
| 2 | Owner → transaction — OPEN | Constructor dependency transaction owner, exact вызов и привязка scope к полученному claim | Publication владеет transaction/acknowledgement; Snapshot собирает вызовы. Чужой claim/scope отклоняется; unknown rollback/commit не превращается в business refusal. |
| 3 | Expected/source bindings — OPEN | Exact guards/resolver calls, исходные данные и outputs в attempt context | Snapshot проверяет общую publication/source boundary; доменные predicates остаются владельцам. Caller POJO не доказательство authority. Все bindings pinned к исходной publication; все validations раньше любого apply. |
| 4 | Assigned refs / metadata — OPEN | Кто назначает world/player refs, откуда turn_id/created_at, dependency holders и точный transferred set | Snapshot назначает refs и собирает metadata; Artifacts владеет handoff. Нет угадывания destinations/retention. Metadata, handoff, CAS и terminal атомарны; пустой synthetic route не доказывает маршрут с artifact refs. |
| 5 | Public Error boundary — OPEN | Полный exact mapping public ошибок и существующих carriers, включая отказ при сохранении refusal | Infrastructure не становится business diagnostic. Refusal сохраняется после подтверждённого rollback; COMMITTED возвращается после commit acknowledgement. Durable OperationCancelled сохраняет operation_id и отличается от invocation CancelledError; engine mapping остаётся отдельным OPEN. |

### Неизменный порядок публичной попытки

Request admission + request fingerprint → claim / exact terminal replay → outer transaction → expected-context checks → H3 source metadata binding → dependency binding + actual section fingerprints → все handler.validate → remaining pinned bases с reuse source → каждый handler.apply с немедленной receipt validation → metadata / handoff → world CAS → player CAS → terminal в той же transaction → confirmed commit → concrete T.

Replay не означает «без любых hashes»: request fingerprint нужен для claim; проверки целостности persistence сохраняются. Exact terminal replay пропускает новую попытку, dependency/section fingerprint checks, handlers и source reads для повторного исполнения. Actual section fingerprint остаётся после claim/replay и до первого validate, через PatchSet-owned `SectionFingerprint`.

Validation/apply/CAS refusal должен выйти за outer transaction. Сохранение refusal допустимо только после confirmed rollback; возвращать durable refusal можно только после подтверждения его записи. Unknown исход имеет приоритет. Ни private helper, ни новый public caller не вправе менять этот порядок.

### Пункт 1: факты к обсуждению и минимальное направление

**Сведение 2026-11-24:** подробное предложение, owning feedback и делегирование реализации пункта 1 вынесены в [Snapshot apply admission → claim](snapshot-apply-admission-claim.md). Пользователь поручил фиксацию и делегирование ограниченного среза; общая сверка основным координатором остаётся обязательной. Нижний текст фиксирует исходные факты, а не отменяет уточнённый mixed diagnostic transport/owning admission API. Публичный apply и остальные четыре стыка этой делегацией не разрешены.

В actual коде уже существуют:

- `PatchSet.coherent_request()` → `PatchSetInvariants.check_core(self)`: constructor invariants; prepared-order прямо исключён из constructor guarantee.
- `PatchSetInvariants.check_prepared_order(data)` → tuple violations: существующий чистый predicate владельца PatchSet; его не копировать в Snapshot и не заменять повторным assemble.
- `PatchSetCodec[S](registry, request_model).fingerprint(request: PatchSet[S]) -> RevisionHex`: existing canonical producer через `encode` и `content_digest`. Encode проверяет exact concrete model, strict validation, supported format и checked section codecs. Это request fingerprint, не проверка declared section fingerprint.
- `WorldSnapshotService._claim_publication(operation_id, world_uid, preparation_fingerprint, request_fingerprint) -> PublicationOwner | T`: существующий seam, отдельно передающий persisted cancellation. Публичный `apply` пока не соединяет эти части.

Предлагаемое направление для согласования: Snapshot admission использует существующие PatchSet predicates и codec; его собственная ответственность — порядок вызовов и перевод результатов/ошибок в accepted Snapshot boundary. Доменные validate и actual dependency fingerprint checks остаются внутри новой попытки. Не вводить второй serializer, второй набор invariants или Snapshot-owned доменное доказательство. `snapshotRequestValidator.py` в actual validation package отсутствует: такое имя нельзя выдавать за реализованный контракт.

Остаток пункта 1: назвать exact adapter method/signature и источник его зависимостей, roster admission checks и mapping каждого отказа (включая prepared-order и ошибки encoding/registry), проверить выход в claim без повторного assembly. Пока это не предъявлено и не согласовано, пункт 1 остаётся OPEN; выбор направления не равен готовности контракта.

### Следующий delivery и граница scope

Сначала последовательно закрыть пять строк exact контрактами в owning документах и общей координаторской сверкой. Затем реализовать public assembly и synthetic/SQLite tests, вызывающие публичный `apply`; после этого — конкретную Time/Lifecycle integration. Проверки должны покрыть replay, validation refusal, immediate receipt fault, rollback предыдущих writes, CAS, unknown, scope expiry и acknowledgement, а не только private helpers.

IN: Snapshot / Publication transaction-persistence / PatchSet registry, доступные synthetic participants; artifacts handoff для маршрута с refs. OUT: реальные producers, write_changes, завершение Pack, production rollout. OUT не блокирует независимую работу. Новых DAG nodes/IDs/порядка не вводить; C2/H2/H3/D1–D7 не переоткрывать. Эта фиксация документальная: новые тесты в данном проходе не запускались, код не менялся.

## Исторический срез 2026-11-14 (статусы на дату записи)

Concrete предложения R1–R3 на дату этого среза: [snapshot-retention-cancel-diagnostics-contract.md](snapshot-retention-cancel-diagnostics-contract.md). R1 заменяет preliminary artifact→destinations запись на state/history-bound retention, поскольку иначе наследование остаётся неоднозначным. Подробные proposals ниже читаются с этим уточнением; утверждение о ещё не изменённых DTO/code относится только к исторической дате.

2026-11-14. Документальный этап плана snapshot-public-contracts-dag-integration.md. Публичные три метода описаны в snapshot-public-methods-contract.md. Этот документ проверяет именно apply; код/DDL/DAG, Source authored writer, Pack authority и Time T5 не меняются.

## 1. Existing owner/transaction trace

1. WorldSnapshotService revalidates PatchSet и registry/model/version/dependencies, вычисляет canonical request fingerprint через existing PatchSetCodec. DAG собирает PatchSet; Snapshot не строит чужие patches.
2. IOperationStore.claim_publication(SNAPSHOT_APPLY, operation_id, world_uid, preparation_fingerprint, request_fingerprint) — отдельная короткая transaction. Existing реализация либо возвращает PublicationOwner, либо PublicationTerminal, либо PublicationBusy; immutable identity mismatch сейчас ValueError. На terminal не запускаются handlers и повторные target checks.
3. PublicationOwner разрешает service продолжить одну попытку согласно existing claim; source-mutation grant/recovery proposal не переносится сюда автоматически. Artifact refs должны оставаться held от проверки до commit.
4. Владелец publication transaction — SqlitePublicationCommitStore.transaction(operation_id). Service читает expected world/player heads, gameplay/base/timeline/turn и validates все sections в принятом порядке. Конфликт до apply не вызывает handlers.apply.
5. Existing _apply_to_target выдаёт assigned context и последовательно вызывает handlers.apply. Внутри его yield service пишет metadata/handoff. После выхода yield выполняются world CAS, затем player CAS в expected order. Любой отказ/ошибка выходит за outer transaction и откатывает domain writes, metadata, handoff и все CAS вместе.
6. Только после успешного выхода _apply_to_target, но ещё внутри outer transaction, service формирует SnapshotCommitRefs и вызывает record_terminal(scope, COMMITTED). Затем coordinator подтверждает COMMIT; только после этого возвращается COMMITTED и эмитируется success.
7. Existing record_refusal(claim, outcome) открывает **отдельную** короткую transaction после подтверждённого rollback основного apply. Это accepted Snapshot port, не Source proposal с savepoint. При unknown rollback/commit refusal не записывается.

Public refusal возвращается лишь после confirmed record_refusal commit. Если отказ уже вычислен, но запись refusal не удалась, caller получает infrastructure/unknown, а не ложный durable REJECTED. Между rollback и refusal commit crash оставляет unresolved APPLYING; existing claim/recover не является автоматическим takeover. Это explicit runtime recovery limitation, не повод повторить handler из service.

## 2. Caller outcomes и holds — что уже следует из кода

| Состояние | Caller / durable результат |
|---|---|
| Exact stored SnapshotApplyResult | Возврат сохранённого исхода до target refs/handlers; immutable binding сначала |
| PublicationBusy | Public BUSY transport; никакого hidden retry/domain work |
| Body/CAS refusal + confirmed rollback + confirmed refusal commit | Existing CONFLICT/REJECTED, committed=None, исходные diagnostics |
| Refusal commit lost acknowledgement | OUTCOME_UNKNOWN; свежий coordinator читает ledger, не перезапускает body |
| Body commit lost acknowledgement | OUTCOME_UNKNOWN, не CONFLICT и не record_refusal |
| Cancelled invocation | CancelledError после owning cleanup; нельзя объявлять operation cancelled или не committed без acknowledgement |
| Success | Metadata/heads/handoff/terminal видимы вместе на втором connection |

Existing record_refusal **не освобождает operation holds**. Поэтому нельзя обещать cleanup по одному REJECTED/CONFLICT или считать terminal эквивалентом cancel. Если нужен release refused-operation holds, требуется отдельное принятое lifecycle решение; этот trace его не изобретает. Untransferred holds в успешном partial handoff остаются operation-owned по принятому 4D2 evidence.

## 3. Gate R1: отсутствует ownership artifact destinations

**Контрпример:** один SectionApplyReceipt содержит world и player state refs и retained_artifacts=(a,). Возможны три корректных намерения: a принадлежит world, player либо обоим. Existing receipt одинаков во всех случаях. Поэтому flat refs не определяют вход retained: Mapping[SnapshotRef, tuple[ArtifactRef,...]] для metadata builder. Публичный PatchSet также этого не определяет, а DAG не должен знать assigned snapshot IDs. Нельзя автоматически отдать ref всем, выбрать world или вывести назначение по format.

**Предложенное минимальное изменение до зависимого кода:** оставить публичный apply signature, уточнить internal receipt contract владельца Patch/Snapshot. Добавить explicit typed retention assignments на выходе handler, использующие assigned SnapshotRef из SnapshotApplyContext. Предлагаемый record `SnapshotArtifactAssignment` в dataModel/patch/results/artifactAssignment.py: `artifact: ArtifactRef`, `destinations: tuple[SnapshotRef,...]`, nonempty/unique; strict/frozen/extra-forbid/revalidate-always. В SectionApplyReceipt заменить flat retained_artifacts на `artifact_assignments: tuple[SnapshotArtifactAssignment,...]`; unique artifact entries, full union используется для transfer selection. Это **breaking proposal**, не принятый DTO и не разрешение мигрировать код.

Каждая destination должна входить в assigned context и принадлежать section owner согласно contract; foreign world/player отклоняется до metadata append. Много получателей разрешено явно. Inherited state требует полного retention closure текущей секции/назначения, включая no-op; новый receipt contract должен определить, как handler сообщает inherited artifacts без чтения чужих sections. Existing metadata содержит flat per-snapshot retained set, поэтому полное наследование нельзя восстановить автоматически при замене одной из нескольких секций. Этот связанный storage/read вопрос входит в R1 review; простая замена поля сама по себе его не закрывает.

Вариант «передать map из DAG» отвергается: раскрывает assigned internal refs и заставляет caller управлять storage ownership. Variant «оставить плоский receipt, resolver угадает» отвергается контрпримером. До принятия R1 existing проверенные helper/tests остаются как есть; production public apply readiness не заявляется.

## 4. Gate R2: terminal cancellation не имеет public apply representation

**Контрпример:** operation SNAPSHOT_APPLY отменена в PREPARING/READY; claim_publication того же preparation возвращает PublicationTerminal(OperationCancelled). SnapshotApplyResult допускает только COMMITTED/CONFLICT/REJECTED и требует непустые business diagnostics для последних. Преобразовать cancel в REJECTED означает выдумать business reason; CancelledError означает отмену invocation и также неверен.

**Предложение:** не менять SnapshotApplyResult/OperationCancelled enums. В application/worldSnapshot/errors.py добавить `SnapshotOperationCancelledError`, переносящий **existing OperationCancelled** как `outcome`, без нового cancel DTO. Это отдельный declared public control carrier, не SnapshotPublicFault.Kind и не asyncio.CancelledError. DAG mapping различает три факта: business refusal, durable cancelled operation, cancelled invocation.

Replay cancellation проверяет доступное immutable binding: world/kind/preparation и existing publication fingerprint, если он уже установлен. Если отмена раньше claim и publication fingerprint отсутствует, caller получает cancellation **preparation operation**, а не утверждение, что конкретный request fingerprint применялся. Никакой request fingerprint не дописывается в cancelled ledger для replay. Другой preparation binding отклоняется. Это уточнение public error contract требует принятия до реализации; operation terminal roster не расширяется.

## 5. Gate R3: типизация immutable mismatch и core refusal diagnostics

Existing operation store сообщает immutable mismatch через ValueError. Public method не должен классифицировать его по тексту или ловить все ValueError как mismatch: тот же тип может означать повреждённый invariant. До реализации нужно выделить owning typed mismatch carrier со checked operation/request facts либо checked result branch и отдельно определить concrete core FieldPathError codes для accepted REJECTED outcome. Existing generic FieldPathError не инстанцируется; raw строка не typed reason.

Конкретные diagnostics для registry/version, gameplay/timeline/turn, world/player CAS также должны быть сверены с already accepted error contracts before additions. Этот S3 trace не объявляет голые NamedTuple CAS traces готовыми public diagnostics. Scoped D1 metadata остаётся без изменений. При missing persisted parent corruption остаётся infrastructure, не бизнес missing-base refusal.

## 6. Read methods и пределы первого среза

Read_snapshot/read_publication из public-methods-contract.md не зависят от R1–R3: их proposal Input/Output/Error и existing read_scope mechanism можно принимать/реализовывать отдельным разрешённым срезом. Public apply signature accepted freeze сохраняется, но законченный implementation plan обязан закрыть R1–R3 и recovery limitations прежде чем обещать end-to-end readiness.

Внешние Source/Pack/Cache public операции не запускаются из apply. Генераторы/другие домены v1 не перепроектируются и не адаптируются. Не надо менять их producers для документальной проверки этих общих gates. Новые internal receipt/error changes сначала предъявляются пользователю, затем freeze/implementation.

## 7. Evidence и следующий шаг

Прочитаны IOperationStore и SqliteOperationStore claim/record_terminal/record_refusal, OperationRecord/OperationClaim, WorldSnapshotService и builder, owning 4D2 evidence. Выявленные gaps — статический анализ, не новые воспроизведённые runtime баги. Тесты не запускались, код не менялся. git diff --check — документационная проверка.

S3 trace подготовлен; приёмка public apply implementation **не закрыта**. Следующий контрактный результат Snapshot: R1 explicit destination+inherited retention contract и R2 control carrier на пользовательскую приёмку; R3 scoped diagnostics freeze. Не обходить эти изменения с помощью legacy adapters и не переносить их в DAG payload assembly.
