# Реализация нод записи: Time, настройки Time, Lifecycle, Physics

## CURRENT: цепочка подготовки → PatchSet → Snapshot по нодам — 2026-12-12

### Mixed Time + subject A + Lifecycle — реализовано и принято, scoped PASS

Независимый code reviewer `01a26a71-8c47-7d92-8390-568d935df45d`, final turn
`01a26a71-8cfb-7f91-8215-e656d0cdae58`, не обнаружил подтверждённых дефектов
в проверенных **16 файлах test-only mixed-среза (joint9 + DAG7)** и выдал scoped PASS.
Отдельное пользовательское принятие — ответ **«Pass»**, переданный координатором
`01a250e0-2661-7b62-b40e-c91e0ce46841`. Это два основания, не подмена пользовательского
решения независимым вердиктом. Полный final прочитан; нового тестового запуска здесь нет.

Provenance review: working tree относительно `a3a246a45db6f6bd875598d9a20de1bb0d6c843c`;
SHA-256 roster с хешами содержимого —
`527b25eee74a623da3bc96393e352923341fffcb8ff296e6fdd1abfeebb24223`.
Reviewer подтвердил прямое разрешение двух узких annotation exceptions:
turn исполнителя `01a26a41-255e-76a2-bcfe-0748485490ad`, сообщение пользователя
`01a26a57-bd2f-74b1-b209-3e4505d73d19` — «Разрешить узкую аннотационную правку».
Это `backend/tests/snapshotCore/support/fixtures.py` и
`backend/app/application/patch/encoding/sectionFingerprint.py`: только аннотации
и необходимые imports, без изменения runtime-алгоритмов. Посторонние изменения
планов/правил не включены в этот roster и не приписаны исполнителям.

Независимое evidence: mixed suite + exact typing — **13 OK** (66.610 s);
адресная Lifecycle/Time/PatchSet/checklist regression — отдельно **101 OK** (3.856 s);
project Pyright `backend/tests/lifecycle/pyrightconfig.nodes.json` — **0 errors,
0 warnings**. Прогоны не суммируются. После WinError 5 разрешённый SQLite повтор
прошёл; первоначальные ошибки дополнительного probe reviewer исправил, итоговый
probe подтвердил непустые subject/Lifecycle payload, Time state/history и отказ
повреждённого continuation при revalidation.

Проверены real executor Lifecycle→Time→assembly→apply, original operands и один
producer Q; same-graph CLOSED; физический commit трёх участников; refusal-stop,
C2/metadata/CAS rollback, unknown/cancel и reopen exact terminal replay. JSON restore
проверен для двух preparation и трёх write стадий. Manifest сохраняет 144 прежние
entries и добавляет только RECORD94092; closure/terminal/record проверки выполнены
в этом binding. Preparation/claim остаются отдельными durable границами.

По единому checklist независимый scoped PASS охватывает роли/три запрета DAG,
reuse, типизацию, errors/aggregation, native/wire и указанное atomic evidence.
Все прежние mixed runtime/typing/restore/closure OPEN и ожидание runtime handoff
ниже **HISTORICAL/SUPERSEDED только для этого принятого локального среза**.
Existing G5 Time-only и Lifecycle PASS сохраняются. Full repository, production
wiring, capture producer, Physics, generator и общий N5 не приняты; CAS injection
и loss-of-ack моделирование не доказывают произвольные concurrency races.
Новых задач, runtime-правок или расширения scope этим статусом не назначено.

### G5 — Scoped PASS локальной Time write-chain и mock reuse

Независимый final review `01a26765-4d8f-7432-9c00-68eb8719f42d` принял G1–G4:
Time prepare → assemble → apply и исправление mock context reuse. Evidence:
24 Time/transport/SQLite/outcomes/typing/registration/PatchSet tests OK; отдельно
75 mock/checklist tests OK; два независимых Pyright-прогона 0 errors. Числа не
суммируются. Это прочитанный verdict, не новый тестовый запуск этого чата.
`TimePatchSetAssemblyInput` уже существует; `writeTimeChangesNode.py`,
`patchSet/assembleTimePatchSetNode.py`, `snapshot/applyTimeSnapshotNode.py` и
`composition/snapshotTime/{nodeContracts,nodeBinding}.py` связывают accepted route.
Fixture использует один builder и тот же staging. MockAssemblyContext удалён;
existing MockAssemblyInput используется вместо дублирующей context-модели.
Ранее датированные «Time downstream OPEN», предложения создать Time Q/три ноды
и отдельный builder ниже — HISTORICAL/SUPERSEDED в этом local explicit-input scope.
Production capture/DI, произвольная concurrency, отдельный stale-Q race, mixed
Time+Lifecycle, Physics и общий N5 этим PASS не закрыты. Task-plan G5 ведёт его owner.

### История mixed proposal и documentary handoff — до реализации

Ниже сохранены проектные решения и evidence этапов. Текущий runtime verdict —
scoped PASS в CURRENT выше; прежние OPEN этого пакета не являются новыми blockers.

**Промежуточный verdict после независимой сверки — 2026-12-12.**
Reviewer `01a26a12-b831-73d3-9e79-73b353040d3b` подтвердил совместимость
направления с планом; exact mixed package остаётся OPEN, не implementation-go.
Оснований переделывать домены, Snapshot или Engine не найдено. Concrete Q/P/D/T
specializations и composition refusal используют existing generic механизмы;
новый assembler, executor, storage, error framework или восьмиполевый context
не требуются. Два уровня write/preparation соответствуют `docs/tz_patch_system.md`
§«Граница DAG и домена PatchSet»; exact классы/wrappers ещё не frozen.
Existing G5 и локальный Lifecycle PASS сохраняются и не становятся mixed PASS.

Reviewer независимо выполнил `test_patch_assembly` + `test_registry`: 24 tests OK;
existing manifests merge в памяти: 143 entries, root 20150 остаётся Time.
Это evidence reviewer, не новый запуск этого чата и не проверка нового terminal T.
Reachability подтверждает вложенные B-типы в LifecycleSectionAB, но не требует
TestDomainSectionB как секцию сценария A. Минимальный S ниже обоснован;
AB schema/manifest entries не сужаются, B-feature не добавляется.

#### Документальный пакет mixed: принятое направление и exact proposal — 2026-12-12

**Final documentary review завершён.** Пользователь передал полный final reviewer
`01a26a12-b831-73d3-9e79-73b353040d3b` во вложении
`C:/Users/andrb/.codex/attachments/613fabfa-bfd7-4584-8815-7dda8728cad3/Вставленный текст.txt`.
Reviewer не обнаружил подтверждённых архитектурных противоречий: прежние проектные
OPEN порядка, Q ownership, POJO/state, node/continuation/registration и binding
закрыты в документальном срезе. Единственный handoff остаток — exact typing paths —
конкретизирован ниже после чтения actual harness/config/fixtures. Пакет готов к
передаче исполнителям; runtime, mixed closure/typing/restore/atomicity/replay PASS
не объявлены. Исторические pending final review ниже superseded этой записью.

Источник следующего решения: координатор `01a250e0-2661-7b62-b40e-c91e0ce46841`
передал пользовательское «Делай, если нужно делегируй доменам» после предъявления
остатков и последствий. Приняты: CALL Lifecycle section → Time, первый owning
refusal останавливает процесс; sections=(subject A, Lifecycle, Time); полный Q
создаёт только preparation из original восьми operands и успешных sections,
write передаёт Q без пересборки. Это выбор orchestration/диагностики, не новая
доменная зависимость Time. При Lifecycle refusal Time-исход не вычисляется;
при Time refusal готовая Lifecycle section не публикуется. Fault/cancel также
останавливает следующие CALL. Отдельные Time-only и mock маршруты не меняются.

Полные owning ответы DAG `01a1d598-f2e7-7fc1-8c3a-f4386cbfa6a6` (карточки и
последующее уточнение config/state/registration paths) и Snapshot 2
`01a26a06-f89c-78f3-991a-6c798fedf156` (closed binding и allocation-заявка) прочитаны.
Ниже bounded documentary пакет, проверенный final reviewer; allocation назначена
координатором отдельно, источник ниже. Runtime этим заданием запрещён.
Промежуточные OPEN порядка и owner Q выше по
истории superseded только указанным пользовательским решением.

**Closed types и отсутствие дублей.** В `tests/lifecycle/support/timeLifecycleContracts.py`:

- `TimeLifecycleSection = TimeAdvanceSection | TestDomainSectionA | LifecycleSectionAB` (S).
- `TimeLifecycleDiagnostic = TimeCommitRelationIssue | LifecycleApplyIssue | MockSubjectIssue` (D).
- `TimeLifecycleAssemblyInput(PatchSetAssemblyInput[S])` (Q), `TimeLifecyclePatchSet(PatchSet[S])` (P),
  `TimeLifecycleSectionRefused(SectionRefused[D])`, `TimeLifecycleSnapshotApplyResult(SnapshotApplyResult[D])` (T).

Четыре named модели наследуют поля/config/validators без добавлений. Q/P имеют
один и тот же S; порядок union declaration не задаёт порядок Q.sections.
SnapshotApplyRelationIssue уже добавляет generic result, в D его не дублировать.
Existing Time/Mock Q/P/T закрыты на другие rosters и не расширяются. Общий refusal
нужен existing registry; local Time/Lifecycle/subject carriers сохраняются.
OperationRecord[T] — existing generic specialization без нового named subclass.

**Шесть node POJO, рядом с composition types, без imports nodes/services.**
Каждый непосредственно наследует BaseModel и явно задаёт
`ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")`.
Все поля обязательны, без defaults; нового общего base/context нет.
Здесь R = `LifecycleSectionRefused | TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow`;
E = existing `SnapshotPublicNodeError | SnapshotOperationCancelledNodeError`.

| Класс | Exact поля и producer | Проверка / основание отказа |
|---|---|---|
| TimeLifecycleChangesInput | time_request: PrepareAdvance; section_request: PrepareLifecycleSectionAB; subject_section: TestDomainSectionA; assembly_input: Q | Explicit caller даёт все четыре поля. Subject producer/admission/Create/evidence выполняются напрямую до executor, не приписываются CALL. Единственная дополнительная input-проверка: initial Q.sections=(); непустой вход отвергается, не затирается |
| TimeLifecyclePrepareOutput | value: Q \| R | Preparation возвращает полный Q либо неизменный первый owning refusal; нет промежуточного section-bundle DTO |
| TimeLifecycleAssembleOutput | value: P \| PatchSetAssemblyRefused | Один owning assembler result, без изменения diagnostics/paths/order |
| TimeLifecycleWriteOutput | value: T \| R \| PatchSetAssemblyRefused | Owning success/refusal перенесён без переклассификации; assembly/preparation refusal не добавляется в persisted T |
| TimeLifecyclePrepareState | request: TimeLifecycleChangesInput; stage: Literal["lifecycle", "time"]; lifecycle_section: LifecycleSectionAB \| None | Один model_validator(mode="after"): lifecycle iff section is None; time требует concrete LifecycleSectionAB. Иначе ValueError→ValidationError; возвращает self, данные не исправляет. Construction/revalidation/JSON restore выполняют одну проверку |
| TimeLifecycleWriteState | request: TimeLifecycleChangesInput; stage: Literal["prepare", "assemble", "apply"] | Original request + текущая стадия CALL; нет копии восьми полей, промежуточных эффектов или recovery token |

Owning payload сохраняет strict Python/JSON validation и concrete variants;
Python object identity после revalidation/restore не обещается. State validator
не сравнивает domain payload с request; resume не восстанавливает отсутствующую
section повторной preparation. Вложенную immutable closure проверяет existing Engine.

**Exact node cards (documentary review закрыт; все version 1; NodeId = ContractId):**

| Класс / identity | I → O / Error | Обязанность и запрет |
|---|---|---|
| PrepareTimeLifecycleChangesNode / engine.write.mock_time_lifecycle.prepare_changes | TimeLifecycleChangesInput → TimeLifecyclePrepareOutput; Never | CALL двух existing targets ниже; единственный validated constructor полного Q. Нет Time compute, evidence/dependency/patch construction |
| WriteTimeLifecycleChangesNode / engine.write.mock_time_lifecycle.write_changes | TimeLifecycleChangesInput → TimeLifecycleWriteOutput; E | CALL prepare→assemble→apply; Q/P/T передаются без пересборки. Нет orchestration внутренних детей preparation или storage |
| AssembleTimeLifecyclePatchSetNode / engine.patch.mock_time_lifecycle.assemble_patch_set | direct Q → TimeLifecycleAssembleOutput; Never | Один IPatchSetAssembly[Q,P].assemble(input). Нет own predicates, сортировки или fingerprint |
| ApplyTimeLifecycleSnapshotNode / engine.snapshot.mock_time_lifecycle.apply_snapshot | direct P → direct T; E | Один await IWorldSnapshotApply[S,T].apply(input). Нет claim/validation/C2/metadata/CAS/transaction/replay в ноде |

У всех reads=(); у leaf calls=(); error_types=() для Never, для E ровно два
existing класса из `app/dataModel/engine/nodes/snapshot/errors.py`. Никакого
дополнительного write-input, assemble-input или apply-output wrapper.

| Parent / CallKey | Exact target NodeId / ContractId / version | Output → следующий input / state |
|---|---|---|
| preparation / lifecycle | engine.lifecycle.prepare_section / engine.lifecycle.prepare_section / 1; SectionNodeInputAB → SectionNodeOutputAB, Never | SectionNodeInputAB(request=original.section_request). Start state lifecycle/None; success.value LifecycleSectionAB сохраняется в state time; LifecycleSectionRefused завершает preparation |
| preparation / time | prepare_time_changes / engine.time.prepare_time_changes / 1; PrepareAdvance → PrepareTimeChangesOutput, Never | original.time_request передаётся целиком. Success.value TimeAdvanceSection + сохранённая Lifecycle section + original.subject_section → Q; остальные три value variants завершают preparation |
| write / prepare | engine.write.mock_time_lifecycle.prepare_changes / одноимённый ContractId / 1 | Original TimeLifecycleChangesInput → TimeLifecyclePrepareOutput.value; R завершает write, Q целиком → assemble |
| write / assemble | engine.patch.mock_time_lifecycle.assemble_patch_set / одноимённый ContractId / 1 | Q → TimeLifecycleAssembleOutput.value; refusal завершает write, P целиком → apply |
| write / apply | engine.snapshot.mock_time_lifecycle.apply_snapshot / одноимённый ContractId / 1 | P → direct T → TimeLifecycleWriteOutput.value |

Continuation: `engine.write.mock_time_lifecycle.prepare_changes.state` v1 →
TimeLifecyclePrepareState; `engine.write.mock_time_lifecycle.write_changes.state`
v1 → TimeLifecycleWriteState. Parent calls содержат только targets своей строки
маршрута; регистрации используют existing register_resumable/register_python и
PythonNodeExecutor. CallResults.get(key,target), coordinator и checkpoint сохраняют
correlation/contract admission; новые версии не меняют existing маршруты.

Полный Q строится только после двух success обычным валидируемым конструктором:
`format_version, operation_id, preparation_fingerprint, world_uid, timeline_id,
turn_id, expected_world, expected_players` берутся из original.assembly_input;
sections=(original.subject_section, lifecycle_section, time_section). Original Q
остаётся пустым и immutable. Значения не выводятся из proposal, duration/clock/turn
не пересчитываются. Owning assembly/context checks выявляют несовпадения;
родители не нормализуют operands и не вводят новые domain predicates.

**Error transport.** Preparation/assembly refusals — Output.value, structural
ошибки — existing validation/invocation failure. Apply leaf переносит только
SnapshotPublicError(fault) → SnapshotPublicNodeError(fault) и durable
SnapshotOperationCancelledError(outcome) → SnapshotOperationCancelledNodeError(outcome).
CallFailure.error переносится через PythonNodeError; CallCancelled сохраняет
invocation cancellation; CallRuntimeFailure завершает runtime failure без обещания
lossless exception-object transport. Raw busy/lease/infra/unknown/cancel не становятся
business refusal, synthetic terminal, retry или cleanup. Wrong target/result/state
останавливается existing Engine admission; никакого нового error/recovery framework.

**Persisted allocation — назначена координатором для test-only пакета.** После
независимого source audit и final review координатор
`01a250e0-2661-7b62-b40e-c91e0ce46841` передал решение зафиксировать exact
`tests.lifecycle.support.timeLifecycleContracts.TimeLifecycleSnapshotApplyResult`,
CanonicalTypeKind.RECORD, ID **94092**, current pair **(1,94092)**, consumer — joint
PublicationResultBinding[T] → StoredTerminalCodec/operation store → exact replay.
Это отдельное назначение, не вывод из пользовательского решения порядка и не
runtime registration/closure. Existing 20150, 94001,
94001–94062 и 94090–94091 сохраняются. Число не вычислять из model order.
Source audit Snapshot 2: `\b94_?092\b|TimeLifecycleSnapshotApplyResult` по backend,
.cursor, docs, .agents, hidden/no-ignore, extensions py/md/mdc/json/toml/yaml/yml,
без .git/dependencies/bytecode — exit 1, совпадений до этой записи не найдено.
Это отчёт owner о текущем checkout, не global reservation и не runtime closure;
остановленный поиск по runtime logs evidence не является.

Final reviewer отдельно объединил existing Time и Lifecycle snapshot manifests:
144 entries, 20150/94001/94090/94091 сохранены, 94092 отсутствовал. Это другой
набор, чем прежние 143 entries с native fragment; числа не суммируются и ни один
merge не доказывает closure нового T. Audit ограничен текущим checkout.

`timeLifecycleManifest.py` при реализации объединяет compatible existing manifests
и добавляет только назначенную T registration. Nested B-типы AB сохраняются;
B-handler/section в S не добавляются. Q/P/refusal/aliases/OperationRecord[T] и
JSON continuation автоматически новых canonical IDs не получают. Один
PublicationResultBinding[T] используется terminal codec/store/Snapshot;
record.terminal сохраняет T|PackActivationResult|GameplayStarted|OperationCancelled|None.
Canonical whole-record round-trip не обещается: terminal сериализует existing
codec, record собирается store из SQL и проверяется отдельно Python/JSON.

**Один construction graph и владельцы реализации.** Paths ниже относительно
backend/tests/lifecycle. Новые классы — только десять перечисленных моделей и
четыре thin nodes; fixture собирает existing экземпляры, не новый механизм.

| Единственный editor / слой | Exact file roster | Deliverable / gate |
|---|---|---|
| Snapshot/joint; contracts | support/timeLifecycleContracts.py | Четыре named composition модели + два aliases; шесть node POJO по DAG-карточкам в этом же файле. DAG поставляет спецификацию, не правит файл параллельно. No node/service imports |
| Snapshot/joint; persistence/DI | support/timeLifecycleManifest.py; support/timeLifecycleComposition.py | Один registry/refusal/codec/assembler/result binding/operations/staging/access/scope registry/commit store; Time handler/reader/writer и SqliteMockRows/Subject/Lifecycle reuse. Не объединять два готовых service.apply |
| DAG; four nodes | support/nodes/writeChanges/prepareTimeLifecycleChangesNode.py; support/nodes/writeChanges/writeTimeLifecycleChangesNode.py; support/nodes/patchSet/assembleTimeLifecyclePatchSetNode.py; support/nodes/snapshot/applyTimeLifecycleSnapshotNode.py | Exact I/O/state/public calls выше; no domain predicates/IO, app→tests или generic node framework |
| DAG; explicit registrations | support/nodes/writeChanges/timeLifecycleRegistration.py; support/nodes/patchSet/timeLifecycleRegistration.py; support/nodes/snapshot/timeLifecycleRegistration.py | Соответственно register_time_lifecycle_write_orchestrators (два parents + continuations), register_time_lifecycle_assemble_patch_set, register_time_lifecycle_apply_snapshot. Existing registration.py неизменны; import-time registration запрещена |
| Snapshot/joint; shared evidence | test_time_lifecycle_write_chain.py | Единственный editor joint test; DAG предоставляет exact CALL/restore cases. Exact typing roster и existing harness ниже |

**Exact typing roster для handoff (пути от корня репозитория).** Единственный
editor всех трёх файлов — Snapshot/joint; DAG передаёт node/continuation cases.
Это дополнение existing fixtures, не новая инфраструктура и не изменение Time-only route.

| Файл | Минимальная дельта / проверка |
|---|---|
| backend/tests/typing/snapshotCore/valid.py | Добавить mixed positive probes: exact Q→IPatchSetAssembly[Q,P]→P/refusal; IWorldSnapshotApply[S,T]→T; PublicationResultBinding[T]/OperationRecord[T]; четыре node I/O и два state/continuation binding. Existing positive cases сохранить |
| backend/tests/typing/snapshotCore/invalid.py | Добавить адресные negative probes: P вместо Q в assemble, Q вместо P в apply, неверный parent input/state type, чужой T/binding/diagnostic, NodeError при Never. На каждой намеренно ошибочной строке existing `# EXPECT: rule`; без подавлений и Any/cast обходов |
| backend/tests/lifecycle/pyrightconfig.nodes.json | Existing strict include уже охватывает support/nodes (включая четыре новых nodes и три registrations). Добавить только support/timeLifecycleContracts.py, support/timeLifecycleManifest.py, support/timeLifecycleComposition.py и test_time_lifecycle_write_chain.py для explicit проверки полного нового runtime/test roster; strict/Python3.14/venv настройки сохранить |

Без изменений переиспользуются
`backend/tests/snapshotCore/contracts/test_typing.py::TypingGateTests.test_nominal_refs_keys_and_outcomes`
и `backend/tests/typing/snapshotCore/pyrightconfig.{valid,invalid}.json`: positive
config уже включает valid.py, negative — invalid.py. Harness требует positive
exit 0 и пустой generalDiagnostics; negative exit 1 и точное совпадение всего
набора (resolved file=invalid.py, severity=error, zero-based line, rule) с EXPECT.
Для неверных аргументов ожидается reportArgumentType, несовместимого return binding
— reportReturnType; проверять конкретные probes и исключать дополнительные errors,
а не принимать любой nonzero exit. Exact строки определяются размещением probes
в existing fixture. Stage↔section relation проверяется runtime/JSON negative cases,
статическая связь Literal с optional payload этим POJO не обещается.

Команды при реализации: из backend — `.venv/Scripts/python.exe -B -m unittest tests.snapshotCore.contracts.test_typing`;
из root — `node node_modules/pyright/index.js --project backend/tests/lifecycle/pyrightconfig.nodes.json`.
Новые config/harness/typing fixture файлы не нужны; existing Lifecycle negative
fixtures/configs и Time typing suites не меняются. Сейчас эти проверки не запускались.

Fixture предоставляет service/operations/staging/participants одного graph.
Time сохраняет source_required_keys=(CLOCK_SECTION,), exact_publications=world
и borrowed scope; subject/Lifecycle читают свои payload, не Time. Existing
handler/codec local contracts/versions, narrow refusals и single writers сохраняются.
Explicit same-graph open_operation→finish_preparation подтверждает CLOSED до claim;
empty finish только при пустых own holds. Preparation/claim bookkeeping отдельно
от единственного publication commit. Lease — authority из existing контракта,
operation/world/fingerprint inputs не заменяются correlation IDs.

**Delivery и обязательные gates (не runtime PASS):**

1. Final documentary review: завершён в указанном scope; exact typing roster
   дополнен actual paths выше, allocation 94092 назначена координатором.
   Следующий шаг — runtime handoff по этому roster, не повтор архитектурного выбора.
2. Contracts/binding: Q/P same closed S; local refusal subsets; exact T diagnostics
   = SnapshotApplyRelationIssue + D; registry/codec и binding/store/record identities.
   Manifest collisions/reachable closure; P с тремя sections canonical round-trip;
   terminal COMMITTED/REJECTED/CONFLICT с каждым D, чужой root/checksum/row-body
   mismatch; OperationRecord[T] strict Python/JSON и storage read проверяются отдельно.
3. Nodes: real executor CALL и exact trace; Lifecycle refusal не запускает Time;
   Time refusal не запускает assemble; assembly refusal не запускает apply.
   Непустой initial Q, обе несовместимые state комбинации, malformed/extra/wrong
   variants, wrong CALL target/result отвергаются. Original восемь operands и
   sections order сохраняются; несколько независимых assembly diagnostics не теряются.
4. Restore/typing: JSON checkpoint/restart обеих preparation и трёх write стадий,
   success/refusal/declared errors/runtime failure/cancel после restore; existing
   RestoreFailure при несовместимой registration, без миграции. Positive strict
   Pyright всего нового roster и адресные negative cases с exact diagnostics для
   wrong Q/P/T/inputs/state/Error; общий nonzero exit не evidence корректного отказа.
5. Joint SQLite: all validations до writes; один commit Time+subject+Lifecycle,
   metadata/retention и terminal; поздний Time apply refusal/C2, metadata fault,
   injected CAS откатывают ранее сделанные subject/Lifecycle writes. Validation
   refusal не вызывает apply. Unknown rollback/commit не выдаётся за REJECTED,
   postcommit cancellation не выдаётся за rollback. Reopen exact P replay возвращает
   T без повторных participant writes/preparation finish; pure DAG preparation
   при новом root отдельно от Snapshot replay. CAS injection не arbitrary race proof.
6. Независимая scoped приёмка после реализации: unified checklist и owning
   evidence отдельно от прежних 24 tests/143 entries и G5. Статусы обновляются
   по actual результатам, overlapping runs не суммируются.

Checklist documentary disposition: scope/reuse/размещение/границы публичных
операций предъявлены; обязанности и запреты каждого нового класса заданы выше.
Три DAG запрета: orchestration только parents через CALL, public leaf один owning
method, нет hidden callbacks/foreign domain orchestration. UID/refs/lease/digests,
logging consumers/events и failure carriers existing; новый UID/logger/sink не нужен.
Документальный package review завершён, allocation назначена; runtime/wire/typing/
atomic evidence OPEN до реализации. Full CRUD/production/capture producer/Physics/
generator/solver/Engine core/SQL/recovery OUT; G1–G5/C1–C6 повторно не реализуются.

Scope: existing TimeAdvanceSection + existing mock subject A + LifecycleSectionAB
с переходом A. Subject section обязательна: evidence Lifecycle ссылается именно
на неё. Не real entity migration, не production union, не Physics/solver/generator.
Ниже краткая карта reuse; exact имена и назначенная allocation заданы
в документальном пакете выше, без объявления runtime acceptance.

| Граница | Reuse / exact mapping | Что ещё предъявить владельцу |
|---|---|---|
| Input | Один operation_id/world/Q/preparation_fingerprint/turn/expected_players. Time: PrepareAdvance с original capture/duration; Lifecycle: existing direct producers/admission/Create/evidence → готовый section request и TestDomainSectionA | Joint caller должен коррелировать исходные operands, не исправлять несовпадения. Defaults не добавлять |
| Sections / S | Предлагаемый closed roster: TimeAdvanceSection, TestDomainSectionA, LifecycleSectionAB. Existing LifecycleSectionAB сохраняет свой AB generic contract; сценарий использует A | Владельцы подтверждают closure: не добавлять TestDomainSectionB без требуемого producer/evidence; не сужать сам LifecycleSectionAB догадкой |
| Diagnostics / D и result / T | Кандидат diagnostic roster: TimeCommitRelationIssue, LifecycleApplyIssue, MockSubjectIssue; shared SnapshotApplyRelationIssue остаётся existing общей частью результата | Exact named SnapshotApplyResult[D], SectionRefused[D], Q/P specialization и manifest closure подтверждают owners. Не расширять TimeSnapshotApplyResult/MockSnapshotApplyResult или общий Engine union |
| Assembly | Одна Q specialization PatchSetAssemblyInput[S] → existing PatchSetAssembler[Q,P] → одна P specialization PatchSet[S] либо PatchSetAssemblyRefused | Одна пара exact Q/P с одинаковым S, восемь original operands, одна ordered sections tuple; новые поля/validators не нужны |
| Registry / DI | Один SectionRegistry: Time handler/codec + subject A handler/codec + Lifecycle handler/codec/evidence binding. Один PatchSetCodec(registry,P) | Совместить manifests без назначения новых numeric IDs здесь; result/record/terminal codec получают ОДИН PublicationResultBinding[T] |
| Scope / apply | Один Sqlite access/commit store, operations/ledger/staging graph; TimeCommitBinding и subject/Lifecycle ports используют один borrowed scope. Один WorldSnapshotService[S,D,T].apply(P) | Не соединять два готовых service вызовами и двумя commits. Initial Time source/required CLOCK_SECTION и subject state нужны в одной исходной Q |
| CLOSED | Existing open_operation → finish_preparation с own held set; та же identity/fingerprint, один graph | Пустой finish только при пустых own holds; borrowed refs не отменяют admission. Snapshot ничего не auto-open |

**Проверенный dependency/order trace:**
`application/lifecycle/publication/sectionBuilder.py` строит header.depends_on из
`request.domain_evidence[*].section`; actual mock parent сохраняет sections
`(subject_section, lifecycle_section)`. Evidence builder получает PreparedSectionDependency
с key и fingerprint subject section. Time native validators требуют пустой depends_on.
Следовательно subject → Lifecycle dependency уже есть; зависимости Time → Lifecycle
или обратной из этих контрактов НЕ следует. Отдельное пользовательское решение
выше задаёт Lifecycle→Time CALL и sections=(subject A,Lifecycle,Time), first-refusal
stop. Это явный composition order, не добавление зависимости в Time header.

**Output → input / отказ / effects:** successful Time caller.value и Lifecycle section
с exact subject evidence → одна validated Q.sections → один assembler → P → один apply.
Любой preparation/section refusal останавливает сборку; assembly refusal — apply.
Scope mutable predicates остаются owning: Time исходный clock/source; Lifecycle
accepted/current/evidence; all validate до writes. Existing apply/C2 → metadata
для всех receipts → held/intersection/handoff → CAS → terminal → confirmed commit
сохраняется. CAS/metadata fault откатывает ВСЕ записи; unknown не success/retry;
terminal replay не вызывает повторно ни Time, ни subject, ни Lifecycle handlers.
Raw invocation failure/cancellation не расширяют declared business Error.

Exact proposed file roster, registrations и единственные editors предъявлены в
таблице документального пакета выше; прежний неназванный adapter handoff superseded.
Existing sqliteComposition/sqliteParticipants и Time fixture служат источниками
reuse, не второй copied storage/transaction implementation. Time/Lifecycle owning
compatibility сохраняется; shared runtime delta по факту объединения не требуется.

Текущий remaining gate — runtime handoff по завершённому документальному пакету
и затем joint evidence; final documentary review и allocation 94092 закрыты.
Порядок/short-circuit и единственный owner Q уже приняты, повторного выбора нет.
Ни один из них не отменяет принятые local routes. Joint acceptance требует один
commit с Time+subject+Lifecycle, reopening replay, refusal-stop, injected CAS и
metadata rollback, unknown/cancel, wire/typing closure. Два scoped PASS или два
commits этого не доказывают. Runtime/новые агенты/новые API этим документом не созданы.

Поручение пользователя «Делай», переданное координатором: восстановить existing
write + Time + Lifecycle + Physics, предъявить полный trace ДО Engine изменений.
Этот раздел заменяет прежнюю рекомендацию выбрать Time-only/E4. Отдельный выбор
Time-only не требуется и не является решением исходной задачи. Runtime Engine
здесь не меняется; этот preflight не разрешает придумать отсутствующие owning API.

**Уточнение scope по latest owning trace:** текущий вариант А использует готовое
generic Lifecycle + mock participants/producers/evidence. Real subject specialization,
production Lifecycle storage и миграция регионов — будущая интеграция, НЕ gates
этого варианта. Общая production mixed-chain и локальная сборка варианта А имеют
разные критерии готовности. Ни numerical Physics gap, ни generator caller не
останавливают независимую локальную сборку. Требование предъявить Engine delta
до runtime сохраняется; это не повторное согласование уже принятых контрактов.

**Вариант А — реализация завершена, независимый scoped PASS; синхронизация 2026-12-11.**
Основание: [итог owning Lifecycle](entity-lifecycle.md#целевая-архитектура) и
финальный ответ владельца: незакрытых IN-шагов локального scope нет. После P1
(mixed equal/new append) и P2 (prepared typing) — 78 runtime PASS, strict nodes
Pyright 0 errors; negative typing проверяет exact diagnostics. Это прочитанное
owning evidence, не новый прогон интеграционного чата и не static PASS всего dataModel.
`backend/tests/lifecycle/test_sqlite_write_chain.py::preparation` напрямую вызывает
subject producer, Create pipeline с admission и evidence builder ДО executor.
Готовые changes/evidence передаются в `execute`; real executor/CALL покрывает
write_changes → prepare_changes → section, затем real assembler → SQLite Snapshot,
shared subject/Lifecycle commit и terminal replay после reopen. Stale-Q, CAS injection
и metadata fault различены в owning atomic матрице. Mixed delta regression
`test_sqlite_mixed_delta.py` использует mocked rows на storage boundary: это проверка
P1, НЕ дополнительный real SQLite commit. Общую C1–C6 приёмку не повторять.
Исторические IN PROGRESS/OPEN сборки варианта А ниже superseded этим итогом;
production mixed scenario, общий N5, Time caller и Physics route этим не закрыты.

**История назначения 2026-12-10 (исполнено, не текущий gate):**
Реализация назначена существующему Snapshot/joint executor,
чат `01a25b82-b529-7e31-bdc4-304a7c84db3b`. Он сначала предъявляет exact trace и
список файлов, затем выполняет локальную сборку producers/admissions/prepare/
evidence/section → real assembler/apply → shared subject + Lifecycle transaction.
Existing executor/CALL используется там, где accepted nodes уже доступны.
Приёмка требует actual commit/CAS/rollback/terminal replay этой composition;
назначение работы не является PASS. C1–C6 reuse, без повторной реализации механизма.
App Engine edits — только после предварительного предъявления exact delta.
Интеграционный аналитик ведёт этот общий план, не дублирует implementation;
real specialization, generator и numerical Physics не блокируют локальный пакет.

**Time explicit-input caller — реализован, независимый Scoped PASS (2026-12-11).**
Источники: owning `time-domain.md` §Time caller/DAG binding; review
`01a25ab0-6f47-7542-92b0-ed3e00342230`, executor `01a25100-b403-7363-a54b-1ab92af72209`.
Route: existing `PrepareAdvance(operation_id, base: TimeCapture, duration: TimeDuration)`
→ `prepare_time_changes` → CALL `prepare_time_advance` → owning refusal STOP либо
CALL existing `prepare_time_section` → section/refusal. Parent сохраняет operation_id
и Q из ORIGINAL request, не исправляет чужой proposal. Никаких скрытых read/арифметики.
Register Time: 14 registrations, settings-only 11. Continuation request+phase v1,
JSON checkpoint/restore; нового canonical numeric ID transport не требует.
Независимые 7 tests OK и Pyright 0 errors/0 warnings; отдельно три одноразовых
refusal restore probes PASS. Позднее автор добавил permanent restore tests (отдельный
прогон 4 tests PASS); эти результаты не суммируются и не являются новым прогоном
этого чата. Предыдущие caller/checkpoint OPEN superseded только для этого среза.
Capture producer/read_pinned wiring, caller к PatchSet/Snapshot, mixed/N5/Physics
и production wiring вне PASS. Lifecycle composition этим не расширена.

### Actual inventory и границы доказательств

### Шаг 3: конкретный маршрут и минимальный handoff — 2026-12-11

Это предъявление перед реализацией, не новая приёмка и не разрешение Engine edits.
Игровое Physics-ребро относится к координации DAG; owning Physics подтверждает
контракты/границы. Его незаполненность не блокирует имеющиеся write/Time/Lifecycle
маршруты и не требует от пользователя придумать сценарий для их продолжения.
Bake не основание этого ребра; отложенную редакционную корректировку Physics
здесь не выполняем и не делаем вывод о наличии/отсутствии numerical реализации.

**Общая структура:** explicit preparation input → owning preparation → готовые
sections → `IPatchSetAssembly[Q,P].assemble(Q)` → P либо refusal →
`WorldSnapshotService[S,D,T].apply(P)` → T. Это один принятый способ записи с
конкретными specialization, НЕ существующий единый Time+Lifecycle PatchSet.

| Граница | Existing exact binding / вход → выход | Missing / ответственный |
|---|---|---|
| Time preparation | `PrepareAdvance(operation_id, base: TimeCapture, duration: TimeDuration)` → `prepare_time_changes` v1; CALL key `advance` → `prepare_time_advance` v1; success proposal → key `section` → `prepare_time_section` v1. `PrepareTimeChangesOutput.value` = TimeAdvanceSection либо positive/range/context refusal | Готово, reuse. Caller явно поставляет capture/duration; новых read внутри parent нет |
| Lifecycle preparation | `test_sqlite_write_chain.py::preparation`: MockSubjectProducerA.prepare → admission → LifecycleCreatePipelineOpenPipeline.prepare_create → MockLifecycleEvidenceBuilderA.build → MockPrepareChangesInput(section_request, subject_section, assembly_context) | Готово локально. Direct до executor, не CALL этих producers |
| Lifecycle DAG | `write_changes` → prepare_changes → `engine.lifecycle.prepare_section`; затем `engine.patch.mock_lifecycle.assemble_patch_set` → `engine.snapshot.mock_lifecycle.apply_snapshot`, existing v1 registrations | Готово локально; Q=MockAssemblyInput, P=MockPatchSet. Передача success value → request → patch_set уже реализована |
| Time section → assembly | TimePatchSetAssemblyInput → existing PatchSetAssembler → TimePatchSet, actual downstream node binding | G5 Scoped PASS. Прежний missing-Q finding superseded; mixed Q/P отдельно proposal выше |
| Time assembly → apply | ApplyTimeSnapshotNode и WriteTimeChangesNode связывают local Time apply с real SQLite fixture | G5 Scoped PASS. Production/mixed wiring не следует из local PASS |
| Общий atomic Time+Lifecycle | Existing Time S и Mock S различны; каждый имеет собственный D/T/result manifest | Единого принятого closed mixed S/D/T здесь нет. Не расширять TimePatchSet/MockPatchSet, не создавать union всех доменов. Это отдельная граница, не gate уже готового Lifecycle маршрута |
| Physics игровое ребро | Только фактически принятые owning contracts; settings preparation не подставляется вместо physical effect | Координатор предъявляет input действия → owning public operation → prepared result consumer. Пока exact edge не задан, он явно OPEN, без нового solver/ноды и без блокировки остальных edges |

**Concrete composition и DI (не стирать generics):**

- Lifecycle: S=`MockSectionUnion = LifecycleSectionAB | TestDomainSectionA | TestDomainSectionB`;
  D=`MockDiagnostic = LifecycleApplyIssue | MockSubjectIssue`; T=`MockSnapshotApplyResult`.
  `tests/lifecycle/support/sqliteComposition.py::SqliteLifecycleComposition` связывает
  SectionRegistry(MockSectionRefused), subject A/B handlers/codecs, LifecycleSectionHandler
  с accepted/current/writer ports и MockLifecycleEvidenceBinding. `BINDING` использует
  `MOCK_SNAPSHOT_MANIFEST`, StoredTerminalCodec и OperationRecord[T];
  `SnapshotAttemptSteps[S,D,T]` получает PatchSetCodec(registry, MockPatchSet).
- Time: S=`TimeAdvanceSection`, D=`TimeCommitRelationIssue`, T=`TimeSnapshotApplyResult`.
  `make_time_apply` использует TIME_TEST_BINDING/TIME_SNAPSHOT_SCHEMA, SectionRegistry
  (TimeSectionRefused), TimeSectionHandler + TimeAcceptedStateReader + TimeCommitBinding,
  TimeSectionCodec, PatchSetCodec(registry, TimePatchSet), required CLOCK_SECTION и
  exact_publications. Это готовый public apply, не готовый вызов из Time caller.
- Регистрации: `register_time_nodes` даёт 14 entries (settings-only 11); Lifecycle
  test execute регистрирует SectionABNode, mock write leaves и resumable parents.
  Используются existing GraphCompiler, DAGExecutor, PythonNodeExecutor и CALL contracts.
  Для последующих Time assembly/apply targets IDs/versions не назначены этим текстом;
  exact registration/continuation/DI delta должна быть предъявлена ДО app Engine edits.

**Вход сборки и CLOSED:** format_version, operation_id, preparation_fingerprint,
world_uid, timeline_id, turn_id, expected_world, expected_players даёт explicit caller;
sections — только успешные owning результаты, порядок не сортируется. Lease не поле Q.
Lifecycle `SqliteLifecycleComposition.prepare_operation` уже вызывает existing
open_operation → finish_preparation(lease, ()), с теми же operation/world/fingerprint
и пустым own held set. Time `make_time_apply` строит staging внутри, но возвращает
только service/operations: локальная связка должна предъявить preparation caller
того же graph через existing IArtifactStaging, не создавать второй graph и не
auto-open в Snapshot. Prepared CLOSED разрешён как explicit local precondition.

**Порядок отказов и effects:** preparation refusal останавливает section/assembly;
assembly refusal останавливает apply. Section input хранит original operation/Q;
parent не исправляет чужой proposal. Snapshot admission/replay → protection →
publication UOW → expected/source/all validate → remaining bases → apply/C2 →
metadata/handoff → CAS → terminal → confirmed commit остаётся existing алгоритмом.
Business results, declared Snapshot faults, cancellation и invocation failures
не смешиваются; unknown commit не успех/автоматический retry. Scoped protection
effects до publication сохраняют собственный lifecycle. C1–C6 не переимплементировать.

**Минимальный следующий пакет, после согласования узкой Time specialization:**
Time owner предъявляет named assembly input для existing TimePatchSet (без новых
полей/семантики), file candidate `app/composition/snapshotTime/contracts.py`.
DAG owner предъявляет concrete Time binding existing assemble/apply node families
и parent continuation/declared CALL; exact file roster/IDs требует отдельного
предварительного Engine trace, не копирования mock нод в app. Snapshot/joint owner
ведёт `tests/time/publicApplyFixture.py` и новый owning test
`tests/time/test_write_chain.py` (proposed): same-graph CLOSED, actual Time caller
→ real assembler → apply, commit/replay/refusal stop/CAS/unknown/cancel. Никаких
правок Lifecycle и общего retention runtime по факту этой связки. Generator OUT.
Отдельный atomic mixed S/D/T пакет не подразумевается и не заменяется двумя
последовательными commit под названием атомарной операции.

Checklist preflight: reuse/actual symbols/typed boundaries и различие direct/CALL
предъявлены; готовые scoped PASS не переоткрыты. Time downstream named Q/node binding
и atomic mixed roster не приняты этим документом; это конкретные незакрытые границы.
Тесты в этом проходе не запускались, новые POJO/API/ноды/runtime не создавались.

| Участок | Текущий факт / evidence | Остаток |
|---|---|---|
| Artifacts/Snapshot C1–C6 | Координатор сообщил implemented + independent functional local PASS; actual `ArtifactStaging.verify_for_publication` существует в `backend/app/application/artifacts/staging/artifactStaging.py` | Не повторять implementation. Полная архитектурная приёмка отдельно, чат `01a25cad-cfd0-7e42-baf7-0c6b2b0f2903`; результат этой проверки здесь не присваивается |
| Time | Preparation registry 14/settings-only 11; отдельные downstream contracts/binding в snapshotTime, local write-chain G5 Scoped PASS | Capture producer/read_pinned и production wiring OPEN; local section → PatchSet/Snapshot закрыт; mixed отдельно |
| Общая запись | Четыре actual mock-ноды в `backend/tests/lifecycle/support/nodes/{writeChanges,patchSet,snapshot}`; вариант А собран с real assembler/SQLite apply и принят | Локальная сборка не остаток. Production mixed registration/DI и общий N5 остаются отдельными границами |
| PatchSet — owning реализация существует | `backend/app/dataModel/patch/request/patchSet.py`; `backend/app/application/patch/contracts/assembly.py::IPatchSetAssembly[Q,P]`; `assembly/patchSetAssembler.py::PatchSetAssembler[Q,P]`; `encoding/patchSetCodec.py` в том же application/patch. `assemble(request: Q) → P \| PatchSetAssemblyRefused`: pure all-or-nothing, strict named input/result с одинаковым closed section union, порядок sections сохраняется | Тестовая concrete DAG registration `engine.patch.mock_lifecycle.assemble_patch_set` v1 существует. Остаток — production mixed Q/P registration + DI и edges prepare success → assembly input → apply, НЕ реализация нового assembler |
| Lifecycle | Generic models/prepare/section/codec/handler/ports, mock participants/producers/evidence, 9 registrations и полная локальная цепочка варианта А — independent scoped PASS после P1/P2 | IN-остатка локального scope нет. Real specialization/storage/region migration — future scope. Общий C1–C6 механизм использован, не переимплементирован |
| Artifacts nodes | `prepareArtifactNode.py`, `stage/{beginArtifactStageNode,stageArtifactNode,recoverArtifactStageNode}.py` в app | Наличие классов не доказывает concrete production registration и producer CLOSED; `begin` stage attempt не равно `open_operation` |
| Physics | В `backend/app/application/physics/settings` есть input/capture/prepare/reporting. Scoped поиск numerical predecessor в Engine/Time/repair/tick/Hydrology путях не установил прежний producer → writer | BEFORE numerical slot не идентифицирован; не утверждать, что процесса никогда не было. Для восстановления именно legacy numerical процесса нужен root caller/воспроизводящий сценарий. Settings не замена Physics; локальный вариант А от этого независим |

Источники owning сверки: DAG чат `01a1d598-f2e7-7fc1-8c3a-f4386cbfa6a6`,
Lifecycle `01a1e936-4dfc-7d73-aede-dbfd4d988d81`, Time
`01a1a0ba-1bcf-7870-b23c-b0c27d874eca`, Physics `01a19b64-926e-7e33-a5f5-f27bde080068`.
Исторические N0–N5 ниже не заменяют actual inventory. Test-only evidence не N5.

### Before → DAG trace и причинный порядок

```text
Preparation caller: existing open_operation → own staging, если нужно → finish_preparation
  → prepared CLOSED operation (локальный вход; generator wiring позднее)

Вариант А до executor: preparation() напрямую вызывает mock producer → admissions
  → generic prepare_create → evidence builder; готовые changes/evidence → execute()

write_changes
  CALL prepare_changes
    → необходимые owning preparation CALL по typed dependencies
      Time: explicit PrepareAdvance → prepare_time_changes
        → CALL prepare_time_advance → refusal STOP либо CALL prepare_time_section
        [G5 Scoped PASS включая local downstream; external capture/read_pinned OPEN]
        либо existing settings preparation + section по сценарию
      Physics: pinned facts → compute [owning contract OPEN]
        → typed effects [OPEN] → DAG → public domain preparation [exact mapping OPEN]
      Lifecycle вариант А: готовые changes/evidence из direct preparation
        → CALL prepare_section [локальная сборка/приёмка завершены]
    → successful named assembly input
  CALL assemble_patch_set → named PatchSet либо assembly refusal
  CALL apply_snapshot → owning Snapshot result / declared fault / invocation failure
```

Это порядок крупных границ, НЕ глобальная очередь «Time → Physics → Lifecycle».
Основание Physics — `docs/tz_physics.md` §8.1: принцип причинных зависимостей,
но конкретная архитектурная модель рекомендована, event mapping OPEN, это не
доказательство actual legacy процесса. Связанные effects требуют совместной публикации; следующий
расчёт по изменённому состоянию идёт после подтверждённой публикации. Staged-read
до commit и bounded feedback не приняты. Exact относительный порядок clock advance,
Physics effects и конкретных Lifecycle transitions пока нельзя доказать: отсутствуют
typed causal inputs/outputs. Не заменять этот gap произвольным CALL-порядком.
Physics не вызывает чужие mutators, не создаёт PatchSet; Lifecycle не рассчитывает
физическую причину. Solver microsteps не становятся нодами.

Внутри единственного `apply_snapshot` сохраняется existing Snapshot алгоритм:
admission → immutable claim/exact terminal replay → stable unique full refs →
owning atomic protection/verification → publication UOW → expected/source/dependencies
(accepted H3) → all validate → remaining bases → apply/C2 → metadata →
held/intersection/handoff → CAS → terminal → confirmed commit. Это не новые CALL-ноды.

### Проверенные node cards: существующее, не выдуманная mixed specialization

Все пути ниже относительно backend. `E=Never` означает отсутствие declared business
Error, а не невозможность invocation failure. NodeId и ContractId различать.

| NodeId / ContractId / version | Named Input, producer → owning call / CALL | Output / Error и остановка |
|---|---|---|
| `prepare_time_advance` / `engine.time.prepare_time_advance` / 1 | Existing `PrepareAdvance` → owning `prepare_advance`; leaf | `PrepareTimeAdvanceOutput.value: TimeAdvanceProposal \| TimeAdvanceMustBePositive \| TimeRangeOverflow`; E=Never |
| `prepare_time_changes` / `engine.time.prepare_time_changes` / 1 | Existing `PrepareAdvance` → advance CALL → section CALL только после proposal; section operation_id/Q из original request | `PrepareTimeChangesOutput.value: TimeAdvanceSection \| TimeSectionContextMismatch \| TimeAdvanceMustBePositive \| TimeRangeOverflow`; E=Never; `TimeAdvanceCallerState(request, phase)` v1, JSON continuation |
| `prepare_time_section` / `engine.time.prepare_time_section` / 1 | `PrepareTimeSectionInput(request: PrepareTimeAdvanceSection)`; caller передаёт готовый owning request → `ITimeAdvancePipelineOpenPipeline.prepare_section(input.request)` | `PrepareTimeSectionOutput.value: TimeAdvanceSection \| TimeSectionContextMismatch`; E=Never. Mismatch не передавать в assembly как section |
| `prepare_time_settings_batch` / `engine.time.settings.prepare_time_settings_batch` / 2 | `PrepareTimeSettingsBatchInput(request: PrepareTimeSettingsBatch)` → settings `prepare_batch` | `.value: PreparedTimeSettingsChange \| SettingsBatchInputMismatch \| SettingsBatchRefused`; E=Never |
| `prepare_time_settings_section` / `engine.time.settings.prepare_time_settings_section` / 1 | `PrepareTimeSettingsSectionInput(request: PrepareTimeSettingsSection)` → settings `prepare_section`; successful prepared change + owning context формирует producer | `.value: WorldTimeSettingsSection \| SettingsSectionContextMismatch`; E=Never |
| `prepare_world_time_settings_changes` / `engine.time.settings.prepare_world_time_settings_changes` / 2 | `PrepareWorldTimeSettingsChangesInput(request: PrepareTimeSettingsBatch)`; tagged command → один из 8 existing leaf CALL либо batch CALL; `settings_preparation` key | `.value: PreparedTimeSettingsChange \| SettingsInvalid \| CalendarBudgetExceeded \| SettingsAnchorRequired \| SettingsInUse \| SettingsBatchInputMismatch \| SettingsBatchRefused`; E=`TimeSettingsNodeError`; continuation input, version 2 |
| `engine.write.mock_lifecycle.prepare_changes` / тот же ContractId / 1 | `MockPrepareChangesInput(section_request: PrepareLifecycleSectionAB, subject_section: TestDomainSectionA, assembly_context: MockAssemblyContext)` от write caller; CALL `engine.lifecycle.prepare_section` v1 | `MockPrepareChangesOutput.value: MockAssemblyInput \| LifecycleSectionRefused`; E=Never. На успехе existing context + sections `(subject_section, lifecycle_section)`; это mock roster, не production order |
| `engine.patch.mock_lifecycle.assemble_patch_set` / тот же ContractId / 1 | `MockAssemblePatchSetInput(request: MockAssemblyInput)` от prepare success → `IPatchSetAssembly[MockAssemblyInput, MockPatchSet].assemble(request)` | `MockAssemblePatchSetOutput.value: MockPatchSet \| PatchSetAssemblyRefused`; E=Never; refusal останавливает apply |
| `engine.snapshot.mock_lifecycle.apply_snapshot` / тот же ContractId / 1 | `MockApplySnapshotInput(patch_set: MockPatchSet)` от assemble success → existing `IWorldSnapshotApply.apply` с exact generic specialization | `MockApplySnapshotOutput.value: MockSnapshotApplyResult`; E=`SnapshotPublicNodeError \| SnapshotOperationCancelledNodeError` |
| `engine.write.mock_lifecycle.write_changes` / тот же ContractId / 1 | `MockWriteChangesInput(preparation: MockPrepareChangesInput)` → CALL keys prepare_changes → assemble_patch_set → apply_snapshot | `MockWriteChangesOutput.value: MockSnapshotApplyResult \| LifecycleSectionRefused \| PatchSetAssemblyRefused`; E как apply; continuation `MockWriteChangesState(stage, request)` v1 |

Exact common edges: `write.input.preparation → prepare.input`;
`prepare.output.value(success) → assemble.input.request`;
`assemble.output.value(success) → apply.input.patch_set`;
`apply.output.value → write.output.value`. MockAssemblyContext fields:
`format_version, operation_id, preparation_fingerprint, world_uid, timeline_id,
turn_id, expected_world, expected_players`. Их producer — caller; наличие полей
не доказывает authority/admission. Новый mixed context нельзя автоматически собрать
из test imports. Все четыре mock registrations version 1; leaf `register_python`,
parents `register_resumable`, существующий `PythonNodeExecutor`.

Mock в имени assemble-ноды обозначает concrete test section binding, не fake
PatchSet implementation: `tests/lifecycle/test_write_nodes.py` создаёт настоящий
`PatchSetAssembler(MockAssemblyInput, MockPatchSet)` и передаёт его в ноду через
`IPatchSetAssembly`. Отдельные orchestration tests используют spy; их не смешивать
с этим evidence. Owning сборка проверяет весь запрос до выдачи P, не пишет storage
и не публикует Snapshot. `tests/snapshotCore/contracts/test_patch_assembly.py` и
`test_patch_invariants.py` существуют; это inventory проверок, не новый PASS.

Time settings leaves используют существующие `Prepare*Input.request` и
`Prepare*Output.value` из `app/dataModel/engine/nodes/timeSettingsContracts.py`;
NodeId `prepare_hours_change`, `prepare_calendar_{create,update,select,remove}`,
`prepare_epoch_{create,update,remove}`, ContractId `engine.time.settings.<NodeId>`,
version 1. Каждый вызывает соответствующий один `pipeline.prepare_*`.
Полные owning result variants не расширять: брать actual named wrappers и contracts,
не общий catch-all union. Это reuse roster, не разрешение повторно реализовать 8 leaves.

Точные variants восьми singles (P=`PreparedTimeSettingsChange`, I=`SettingsInvalid`,
B=`CalendarBudgetExceeded`, A=`SettingsAnchorRequired`, U=`SettingsInUse`):
hours change P/I/B/A; calendar create P/I/B; update P/I/B/A; select P/I/B;
remove P/I/B/U; epoch create/update/remove P/I/B. Input.request — соответственно
`HoursChange`, `CalendarCreate/Update/Select/Remove`, `EpochCreate/Update/Remove`.
У всех восьми E=`TimeSettingsNodeError`. Caller producer — tagged command из
`PrepareTimeSettingsBatch.commands[0].command`, для нескольких commands parent
передаёт исходный request batch leaf; не создаёт предметный change заново.

Clock leaf получает уже prepared proposal внутри `PrepareTimeAdvanceSection`;
он НЕ читает clock и НЕ вызывает `prepare_advance`. Owning producer уже существует:
`app/application/time/changes/advancePipelineOpenPipeline.py::prepare_advance(
request: PrepareAdvance) → TimeAdvanceProposal | TimeAdvanceMustBePositive | TimeRangeOverflow`,
pure; factory `app/application/time/composition/factory.py::make_time_advance_pipeline`.
`PrepareAdvance(operation_id, base: TimeCapture, duration: TimeDuration)` получает
identity общей операции, capture выбранной исходной publication и явно заданную
caller длительность. Existing `TimeReader.read_pinned(WorldPublicationRef) →
TimeCapture | TimeStateUnavailable` даёт capture. Выбор publication и pinned/current
read принадлежит процессу; не вставлять скрытый current-read или default duration.
Успешный proposal без реконструкции → `PrepareTimeAdvanceSection.proposal`, та же
operation_id и expected_world берутся из original request.operation_id/base.publication
→ clock leaf request; чужой proposal не нормализуется, owning context check сохраняется.
Отказ capture/positive/range останавливает зависимую preparation; нулевой путь не
вызывает prepare_advance(0). Explicit-input invocation binding реализован и принят;
OPEN — внешний producer capture/duration/publication и последующий PatchSet/Snapshot
caller, НЕ этот Time API. Explicit typed local inputs достаточны без generator root.
Settings+advance опираются на одну исходную
publication: settings effective_at проверяется относительно исходного authoritative
clock; all validations предшествуют apply, sibling изменённый clock не читается.
Это не правило «сначала опубликовать время, потом Physics». Settings no-op сохраняет
`changed=(), history=()` без новой settings version.

Physics owning cards (callable существует; NodeId/version/registration пока НЕ назначены):

| Existing public operation | Named input → result | Producer / consumer / effects |
|---|---|---|
| `settings.input.validate_world_physics_settings_input` / `resolve_world_physics_settings_input_runtime` | `raw: object, ctx: ResolveContext` → `PhysicsSettingsInputResolved \| PhysicsSettingsInputRefused \| PhysicsSettingsAdmissionFailure` | Authored input + owning policy; `.settings → WorldPhysicsSettingsReplace.value`. Runtime-only accepted gravity fallback сохраняет `PhysicsGravityDefaultApplied`. Request reporting/logging, не запись мира |
| `settings.prepare.prepare_replace_world_physics_settings` | `request: WorldPhysicsSettingsReplace, current: WorldPhysicsSettingsView` → `PreparedPhysicsSettingsChange \| PhysicsSettingsChangeRefused \| PhysicsSettingsAdmissionFailure` | Public pinned-current reader и prepared-change publication consumer OPEN. Pure preparation |
| `settings.prepare.prepare_reset_world_physics_settings` | `request: WorldPhysicsSettingsReset, current: WorldPhysicsSettingsView` → тот же union | Не требует normalization authored value: owning default. Те же внешние OPEN |

`PhysicsSettingsBoundaryFault`, unexpected fault/cancellation не успешный fallback.
PreparedPhysicsSettingsChange не DomainSection/ArtifactRef/PatchSet; settings digest
не section fingerprint. Capture/admission/reporting helpers не CALL children.
Actual settings preparation не принимает Time, не вызывает Artifacts/Snapshot/Time.
Численный route требует Time-owned interval/duration + pinned domain facts, но его
exact method/DTO остаётся OPEN. `PreparedSectionDependency` (key+fingerprint),
`PublishedSectionDependency` (SectionStateRef) и DAG deps не взаимозаменяемы.
I0 Artifacts/Physics joint report подтверждает совместимость logging, не dataflow.

Owning evidence текущего прохода: Time сообщил 4/4 (`test_settings_parent`,
`test_public_apply`), дополнительный прогон прерван и не PASS; Physics сообщил
31/31 settings_policy/core/typing/logging. Это сообщения владельцев, не новый
запуск интеграционного чата и не mixed write acceptance.
Latest Time producer check отдельно: owning owner сообщил 2 tests OK (`test_prepare`,
`test_native_section_preparation_and_context_aggregation`); это preparation/packing,
не Engine wiring. Lifecycle latest уточнение снимает real-binding blocker варианта А;
исторические 57 tests/pyright сами не закрывали сквозные гарантии. Эта прежняя
OPEN-оценка superseded итогом 78 runtime PASS/P2 и независимой приёмкой выше.

Lifecycle mock cards и версии остаются в
`tests/lifecycle/support/nodes/lifecycle/registration.py`: Create/Replace/End/Reactivate
× A/B и Section AB, E=Never, pure refusals в Output.value. Real NodeIds/versions
ещё не назначены; test manifest IDs 94002/94005/94007/94008 не production allocation.

### CLOSED producer и negative transport

Existing public port — `app/application/artifacts/contracts/stagingPort.py::IArtifactStaging[R]`:
`open_operation(operation_id: EntityUid, world_uid: EntityUid, kind: OperationKind,
preparation_fingerprint: RevisionHex) → OperationLeaseRef`;
`finish_preparation(lease, refs: tuple[ArtifactRef,...]) → OperationRecord[R]`.
Producer обязан завершить собственные staged refs; borrowed-only `refs=()` допустим
лишь при пустом own held set. Prepared CLOSED остаётся разрешённым локальным входом.
Production preparation workflow binding этих existing вызовов ещё нужно предъявить;
не добавлять open/finish в Snapshot и не называть claim доказательством CLOSED.

Apply leaf: `SnapshotPublicError → SnapshotPublicNodeError(fault)`;
durable `SnapshotOperationCancelledError → SnapshotOperationCancelledNodeError(outcome)`.
Parents сохраняют `CallFailure.error`; `CallCancelled` — invocation cancellation;
`CallRuntimeFailure` — runtime failure. Raw exception/cause не обещан как lossless POJO.
Clean lease refusal не становится REJECTED/retry/cleanup/новым declared node Error.
Unknown commit не synthetic terminal и не разрешение повторять effect. Preparation
и assembly refusal запрещают зависимый CALL. Protection/staging durable effects
могут предшествовать publication rollback; их нельзя описывать как общий rollback.

### Reviewable handoff перед Engine runtime

| Пакет / owner | Файлы и дельта | Gate / acceptance |
|---|---|---|
| Time local write-chain — COMPLETED / G5 Scoped PASS | Existing preparation плюс writeTimeChangesNode/assembleTimePatchSetNode/applyTimeSnapshotNode и snapshotTime binding | Local prepare → assembly → apply закрыт, повторная реализация не нужна. Capture producer/read_pinned, production и joint mixed acceptance отдельно OPEN |
| Вариант А — Snapshot/joint executor `01a25b82-b529-7e31-bdc4-304a7c84db3b`; Lifecycle owning acceptance | Existing Lifecycle и `tests/lifecycle/support`, `test_sqlite_write_chain.py`, P1/P2 regression/typing | COMPLETED / independent scoped PASS: producers → admissions → prepare → evidence → section → real PatchSet assembler → Snapshot; shared transaction/atomic матрица/replay. Не назначать эту реализацию повторно |
| Physics owner, отдельный numerical trace | Existing settings файлы и проверенные Engine/repair/tick/Hydrology callers | BEFORE numerical producer не найден в scoped search; при восстановлении legacy требуется конкретный root caller/сценарий. §8.1 recommendation не создаёт метод/ноду. Не блокирует local variant A/Time/PatchSet |
| PatchSet owner — reuse; DAG/composition владеет подключением | Existing `app/dataModel/patch/request/{assembly,patchSet}.py`, `app/application/patch/contracts/assembly.py`, `assembly/patchSetAssembler.py`, `encoding/patchSetCodec.py` | Owning pure validation/assembly и codec уже реализованы; не переписывать и не переносить проверки в ноду. DAG/composition связывает exact named Q/P одного closed roster, existing assembler instance и success edges; refusal завершает цепочку до apply. Owning tests patch_assembly/patch_invariants + node integration, без объявления свежего PASS |
| Локальная DAG/composition — тот же Snapshot/joint executor | Вариант А: existing `tests/lifecycle/support/nodes/{writeChanges,patchSet,snapshot}` + owning composition/tests | COMPLETED / scoped PASS: direct preparation до executor; actual executor/CALL покрывает section → assembly → apply через existing parents. Production mixed closure остаётся OPEN; будущие app Engine edits требуют предварительной exact delta. Никакого app → tests; новый executor не нужен |
| Snapshot/Artifacts executors | Их existing runtime; shared integration tests редактирует Snapshot executor | Не повторять C1–C6. Подключать готовую composition к real SQLite через существующие публичные порты |

До реализации предъявить compile/binding trace: child registration и signature →
`InvocationCoordinator.accept` target membership/input/continuation → child executor →
exact result/error decode → resume. Проверить closure canonical manifest всех request,
section, issue, result, continuation типов; `TIME_SNAPSHOT_SCHEMA` не доказывает mixed
closure. Reuse EntityUid/OperationLeaseRef/RevisionHex и existing UID/logging owners;
новый id serializer, sink, event framework или correlation DTO не нужен.

Проверки локальной реализации: direct preparation → real executor/CALL section → assemble → real SQLite apply с
непустыми effects; persisted state и confirmed commit; exact replay без повторной
записи; preparation/assembly refusal без apply; CAS conflict без partial publication;
unknown commit/cancellation без ложного success; manifest round-trip и positive/negative
typing exact diagnostics. Spy COMMITTED и existing Time scoped PASS не закрывают N5.

Checklist текущего documentary preflight: scope/actual inventory/reuse и разделение
mock/production проверены; порядок крупных write CALL подтверждён actual mock кодом;
production numerical causal порядок и real mixed bindings остаются OPEN отдельно.
Вариант А принят независимо по owning checklist, включая локальную цепочку,
типизацию, native/wire, scoped ports и atomic evidence; эти gates не переоткрываются.
Три запрета DAG обязательны: branching только DAG, нет скрытого запуска и прямых
междоменных mutators; internal атомарный Snapshot algorithm не дробить на ноды.
Полная приёмка mixed цепочки НЕ пройдена. В этом проходе runtime тесты не запускались;
owning отчёты не выдаются за новый прогон. Delivery варианта А завершён:
сборка → shared scope → atomic/replay проверки → независимая scoped приёмка.
Дальнейший остаток общего плана: внешний Time capture producer/read_pinned wiring,
источники duration/publication и production wiring; exact Physics route; предложенная общая mixed
composition, её N5 и production wiring. Это отдельные границы, не повторное открытие
Lifecycle варианта А или общих C1–C6. PatchSet owning assembler готов и переиспользуется.
Time explicit-input caller закрыт. Следующий Physics trace: установить конкретный
root caller/сценарий → actual numerical producer → результат → writer consumer и
его относительные Time/publication зависимости. Scoped negative search не доказывает
отсутствие процесса вообще; без исходного caller не назначать новую ноду/solver
по примерам §8.1. Real region migration не выбрана и не добавляется в scope.

## Единая локальная цепочка и handoff — 2026-12-09

### ACCEPTED: точный пакет и implementation-go C1–C6

Источник решения: пользователь ответил «Ок» на точный пакет координатора в чате
`01a250e0-2661-7b62-b40e-c91e0ce46841`; координатор передал подтверждение в текущий
интеграционный чат 2026-12-09. Приняты valid live retention/pin/foreign hold →
current-operation acquisition без release original; physical protection не
подменяет Pack/Source admissibility. При exact current fence phase != APPLYING —
existing PublicationInfrastructureError как invalid invocation, не corruption;
changed fence — existing typed mismatch. Lease refusal переносится неизменным,
без REJECTED/retry/cleanup/нового node Error. Разрешена реализация C1–C6.

Единственный нормативный roster — [ТЗ protection](../../docs/tz_world_snapshot.md#artifacts-protection-и-verification-перед-публикацией),
owning delivery — [Artifacts exact freeze](artifacts-public-staging-dag.md#retention-only-verification--delivery-2026-12-09).
Artifacts owner синхронизировал acceptance в этих двух источниках; обе текущие
записи перечитаны и совпадают с принятым пакетом. Это scoped
решение, не runtime PASS, не весь ARCH-0, не N5 и не выбор production-секций E4.

Приоритет статусов: текущая запись заменяет прежние local G1 pending/G2 not-granted,
NOT READY из-за policy, просьбы принять тот же пакет и independent-preparation-only
ограничения ниже. Они являются историей preflight, а не текущими blockers.
E1/C1–C4 выполняет Artifacts; E2/C5 выполняет Snapshot после owning API/capability
handoff; E3/C6 — общая SQLite/typing проверка с прежним разделением файлов.
E2 может готовить независимые изменения сейчас, но не подменяет отсутствующий API
фиктивным protocol. Дополнительного пользовательского подтверждения не требуется.

Адресная сверка owning статусов на момент решения: Snapshot current retention
§строки 19–21 и admission/error boundary; Publication вступление и phase proposal;
Pack §Owning Pack уточнение G1 (строки 7–15); Source §preflight/current recommendation
ещё содержат «не принято» для этого physical/error пакета. В данной цепочке эти
метки SUPERSEDED настоящим решением и sole ТЗ, не основания остановить C1–C6.
Их владельцам требуется только статусная ссылка на принятое решение; независимые
Source/provenance, full-route и runtime-evidence OPEN сохраняются. Эти owning
файлы интеграционный аналитик не правит параллельно.

### План исполнения и делегирование — поручение пользователя 2026-12-09

Пользователь поручил применить implement-plan, затем зафиксировать план и
делегировать исполнителям. Это текущее поручение работы, имеющее приоритет над
историческим «runtime не поручен» ниже. Оно не выбирает отсутствующий concrete
production scenario; точная междоменная policy уже принята решением выше.
Повторного общего code-go не спрашивать: проверять только незакрытую конкретную
границу. Ноды не дублировать, Mock-типы не переносить в production.

| Шаг | Исполнитель и исключительная зона | Вход / результат / gate |
|---|---|---|
| E0. Актуализировать execution preflight | Оба существующих исполнителя, каждый в своей зоне; общий план ведёт интеграционный чат | Прочитать current owning sync/roster и actual diff. Снять устаревшие producer/phase research blockers. Предъявить точные оставшиеся contract gaps, file list и test matrix, не повторять общую архитектуру |
| E1. Owning atomic protection, C1–C4 | Artifacts runtime `01a25b82-956c-7c21-b49b-a8a3df566b5d`: contracts/staging, SQLite catalogStore/holderStore/holderEvents, owning artifact tests | IMPLEMENTATION AUTHORIZED. Existing ref/lease/result/carriers; один guard, admitted operation/catalog/chain reuse, registry verify. Scoped handoff release ДО standalone Busy. Реализовать принятую physical pin/foreign policy без временного fallback/флага; приёмка реализации после evidence |
| E2. Snapshot consumer, C5 | Snapshot consumer `01a25b82-b529-7e31-bdc4-304a7c84db3b`: snapshotArtifactVerifier/worldSnapshotService | Подключить owning API после E1 contract/capability handoff; до этого выполнить own preflight и exact test design без fake protocol. Stable full-ref dedup, strict success/failure correlation, only unavailable aggregation; claim/replay и publication order неизменны |
| E3. Shared composition и C6 | Тот же Snapshot consumer: snapshotCore/support/artifactApply.py, publicApply.py; time/publicApplyFixture.py; snapshotCore/contracts/test_receipt_facts.py; typing/snapshotCore/valid.py, invalid.py, currentResultBounds.py и joint tests | Единственный редактор shared files. Real SQLite CLOSED, operation/snapshot/retention cases, nonempty handoff, failure/rollback/unknown/cancel/replay, Time regression; Artifacts правит только свои тесты. Counters metadata/physical IO раздельно |
| E4. Production node binding | CURRENT 2026-12-10: общий write + Time + Lifecycle + Physics; owning trace задания уже выданы | Прежняя рекомендация выбора Time-only SUPERSEDED. См. CURRENT выше: exact owning gaps → mixed composition/registration/DI trace → предъявление пользователю ДО Engine runtime. Не поручать Artifacts писать DAG |
| E5. Приёмка | Координатор сводит отчёты E1–E3 и применимый node binding; независимая проверка по единому checklist | Ни один local suite/spy COMMITTED не заменяет real write evidence. Выводы отдельно: contracts, implementation, physical commit, production route. Full N5/generator OUT до соответствующего задания |

Зависимости: E0 можно выполнять одновременно в двух чатах; E2 runtime зависит
от E1 capability, E3 завершает совместную проверку. E4 не блокирует local E1–E3
и не подменяется тестовым сценарием. Production caller/generator позднее. Текущий
вход local capability — prepared CLOSED; open/finish не добавляются в Snapshot.

Нормативный roster один — docs/tz_world_snapshot.md §Artifacts protection.
Phase fault — existing invalid-invocation carrier, transport сохраняется; новой
системы ошибок нет. Physical pin/foreign acceptance закрыта решением выше;
выбор production секций остаётся отдельным node gate и не блокирует C1–C6.

Каждый исполнитель: implement-plan целиком, isolated apply_patch → review,
queued не блокирует; сохранять чужие правки. Итог — изменённые файлы, фактические
команды/результаты, ограничения и готовый handoff следующему шагу. Без server,
commit/push, новых агентов, DTO-дублей, UID/logging механизмов и чужих runtime edits.

### Проверка необходимости решений и отсутствия дублей — 2026-12-09

По запросу пользователя проверены actual ports, staging verify, holder acquire/
release/handoff, GC guard, lease errors и Snapshot/node propagation. Вывод:
**нужна недостающая атомарная композиция existing механизмов, а не новая система
удержаний, ошибок, UID или логирования**. Прежняя формулировка трёх самостоятельных
«архитектурных решений» ниже слишком широка: phase/error transport — применение
и сохранение existing контрактов, не проектирование новых механизмов.

| Проверенный пункт | Actual evidence и необходимая дельта |
|---|---|
| Atomic protection + verification | `backend/app/application/artifacts/staging/artifactStaging.py::verify` проверяет предъявленный holder под guard, но не приобретает current-operation hold. `backend/app/db/repositories/sqlite/artifacts/holderStore.py::acquire` пишет existing hold, но не выполняет весь publication admission/physical verification. Раздельные вызовы не дают гарантии единой UOW. Proposed методы соединяют existing guard, проверки, event writer и registry/backend verify; не копируют их алгоритмы |
| Protection lifetime | Existing `holderStore.py::release` проверяет CLOSED/drain, но не запрещает release в APPLYING. Поэтому одного atomic acquire недостаточно: scoped handoff release выделяется прежде standalone Busy. Это узкая необходимая дельта, не новый lifecycle или общий handoff refactor |
| Phase fault | Existing `read_operation_held` уже требует APPLYING и использует PublicationInfrastructureError. CLOSED сам phase не доказывает; existing `_lease` и OperationPhase переиспользуются. Нужен такой же guard precondition с согласованным смыслом invalid invocation, без нового enum/carrier; это не утверждение persisted corruption |
| Error transport | `SnapshotArtifactVerifier` ловит только ArtifactVerificationUnavailable, outer apply re-raises прочие execution failures; mock ApplySnapshotNode оборачивает только SnapshotPublicError/SnapshotOperationCancelledError. Сохранение этого поведения не требует новой системы transport, wrapper или declared business Error |
| Pin/foreign protection | PinHolder/OperationHolder и event writer уже существуют. Единственный содержательный policy выбор — допустить existing live pin/foreign hold как физическое основание acquisition current hold, не снимая original. Source admission и Pack provenance из hold не выводятся |

Раздельные existing verify/acquire не запрещены вообще: они просто не обещают
новую combined гарантию. Proposed API оправдан различием гарантии; реализация
должна переиспользовать underlying primitives, не вызывать второй public verify
внутри guard и не создавать второй writer/registry/cache. Existing full refs,
lease, VerifiedArtifactRef, failure POJO, EntityUid/runtime_uid и logging facade
сохраняются. Добавление зеркальных типов или параллельного механизма не обосновано.

Disposition G1 уточнён: не просить заново выбирать error framework/phase enum/
transport. Проверенная рекомендация — reuse existing поведения; оставшийся
policy выбор касается physical pin/foreign inputs. Exact freeze фиксирует этот
выбор и границы атомарной гарантии. Поручение «Запиши» сохраняет результат проверки,
не означает автоматического принятия policy либо runtime-go.

Evidence: статическое чтение actual кода/owning roster и existing scoped-held/
drain tests; поиск proposed методов в backend/app не нашёл реализации. По checklist
необходимость/reuse/ответственности/error transport проверены в указанном scope;
runtime, wire и negative typing нового пути OPEN до C1–C6. Новых тестов/кода нет,
тесты при этой проверке не запускались. Sole нормативный roster остаётся в ТЗ.

### Implement-plan preflight: текущие gates и историческое evidence

Предыдущий checked recommendation прошёл пользовательское принятие точного пакета
и scoped implementation-go выше. Оба runtime исполнителя выполняют C1–C6 по
зависимостям E1→E2→E3. Evidence реализации ещё требуется. Owning normative edits
выполняют владельцы, общий план их не заменяет.

| Gate / deliverable | Owner, файлы и проверяемое закрытие | Текущий статус |
|---|---|---|
| User scope | Prepared CLOSED operation, real SQLite composition; borrowed-only finish(empty) только при пустых own holds; generator caller позднее | ACCEPTED scope; не вопрос для повторного согласования |
| G0 document sync | Artifacts: protection § в `docs/tz_world_snapshot.md` и retention delivery; Snapshot: `snapshot-public-apply-atomic-trace.md`; Publication: `publication-preparation-completion-contract.md`; Pack/Source: owning policy plans. Убрать blanket producer blocker, отличить invocation fault от corruption, owner-confirmed от user-accepted | DONE для текущих local retention sections: результаты пяти owners и actual тексты перечитаны после sync 2026-12-09; не полная приёмка исторического ARCH-0 |
| G1 exact freeze | Координатор/пользователь: существующий roster, physical pin/foreign acquisition, correlation/lifetime и phase/error transport | ACCEPTED пользователем «Ок» на точный пакет; источник в верхней записи |
| G2 runtime scope | Реализация перечисленных C1–C6 по implement-plan | AUTHORIZED тем же scoped решением; runtime acceptance не заявлена |
| C1 | Artifacts runtime: stagingPort/holderPort, precise IArtifactWriteAdmission; ArtifactRef + OperationLeaseRef → VerifiedArtifactRef; typed port/import/foreign-graph negative checks | Поручено Artifacts; выполнение/evidence отслеживаются отдельно, ожидания G2 нет |
| C2–C4 | Artifacts runtime: catalogStore/holderStore/holderEvents/artifactStaging; scoped release до standalone Busy; owning `tests/snapshotCore/storage/artifacts/` | NOT IMPLEMENTED; guard/counts/rollback/races/RELEASE hydration evidence требуется |
| C5 | Snapshot consumer: worldSnapshotService/snapshotArtifactVerifier; exact request/success/failure correspondence и existing carriers | NOT IMPLEMENTED; зависит от C1 interface и C2–C4 capability, не generator |
| C6 | Snapshot consumer — shared fixtures/typing/joint tests из handoff; Artifacts — owning tests. Exact diagnostics, SQLite, replay, multiple unavailable, unknown/cancel, H3/Time | EVIDENCE OPEN; существующие тесты не feature PASS |
| Full route / N5 | Generator/initial/branch production caller и полный доменный CRUD | OUT локального среза; отдельные дальнейшие gates, не prerequisites C1–C6 |

**DAG acceptance checklist (план, не тестовый отчёт):**

| Обязательный критерий | Disposition и evidence / отказ |
|---|---|
| Запрет ветвящейся domain orchestration | Proposed protection — одна атомарная capability, не выбор следующей доменной операции; public generator orchestration OUT. Новый dispatcher/retry в service означает FAIL |
| Запрет скрытого запуска | Никаких новых workers/events/callback callers; существующий apply path сохранён. Полный production DAG route OPEN отдельно, без выдуманной ноды |
| Запрет прямых междоменных операций | Artifacts nested calls ограничены storage capability; Source/Pack public calls запрещены. Междоменное принятие этой exact границы — G1, не автоматический PASS от DI |
| 1. Каждый класс: ответственность/deps/effects/refusal | Local roster ниже дополняет protection roster существующими consumer/registry/backend/scope dependencies. При изменении конкретного binding исполнитель предъявляет его C6 evidence; весь исторический ARCH-0 не prerequisite. Изменение обязанности или неперечисленный новый effect — отказ до расширения scope |
| 2. Public/implementation и IO/Error | Public ref/lease/result/error без scope; protection context только внутри Artifacts, SQL row tuple private. Exact roster SoT + typed table ниже; freeze OPEN G1. Выдача scope/cache/token DAG — FAIL |
| 3. Неизменность порядка | Actual apply/steps trace ниже: claim/replay → verification → expected/dependencies/sources → all validate → bases → apply/C2 → metadata/held/handoff → CAS/terminal/commit. Scoped release extraction до Busy. Изменение H3/Time порядка — FAIL |
| 4. CRUD данных и настроек | Verify/read и physical acquire/update hold затронуты; content create/update/delete/settings CRUD не изменяются. Full Artifacts CRUD не принят и не приписывается срезу. Нельзя вводить fake no-op CRUD либо считать immutable исключением без решения |
| 5. Foreign dependencies по протоколу | Owners и Output→Input в таблице boundaries; Source/Pack semantic admission отдельно. Prepared operation локальный input; production supplier позже. Полный foreign route OPEN; конкретная local storage composition требует G1 и real SQLite C6 |
| 6. POJO/field/logic errors, отсутствие дублей | Reuse inventory ниже и нормативные imports; ArtifactRef, lease, holder/result/failure, PatchSet[S], SnapshotApplyResult[T] не зеркалируются. Field error path не создаётся для phase relation; full wire/forged-instance и generic evidence C1/C6 OPEN |

**Единый review checklist:** scope/источники — частичная локальная граница явно
ограничена; tests placement — owning подпапки, новых tests здесь нет; ответственность/
маршруты — по local roster, full-domain closure OUT; reuse/contract — exact freeze OPEN;
typing всей цепочки — S/D/T/R сохраняются в proposal, diagnostics OPEN;
ошибки/адреса — existing owning carriers, без synthetic field path;
агрегация — только независимые unavailable в producer order, execution faults
прерывают вызов; runtime/wire — C1/C6 OPEN; поведение/performance — checked causal
trace, новый путь не выполнен; доказательства — статические ссылки и прочитанные
existing tests, не самостоятельный runtime PASS. Примеры A–D checklist задают
критерии, но не подменяют новые tests. Любой OPEN обязательного local критерия
означает NOT READY к приёмке соответствующего среза по implement-plan.

Один точный пакет для eventual пользовательского решения после owning sync:
принять listed exact API/physical pin+foreign policy/context-error semantics при
неизменном Source admission, без production-caller prerequisite. Это не просьба
заново выбрать уже принятый scope и не автоматическое разрешение runtime.

**Итог после owning sync:** противоречий между current local sections по CLOSED,
physical-vs-semantic protection, exact holder correspondence и phase fault не
обнаружено. Прежние технические вопросы имеют проверенную рекомендацию; новых
POJO/owners или blanket research requests не требуется. Local contract package
готов к предъявлению на exact freeze; runtime NOT READY до G1/G2, реализация и
evidence C1–C6 отсутствуют. Full ARCH-0/read/completion/Source integration не приняты.

Consumer transport не требует нового механизма: сохраняется actual
`ArtifactLeaseRefused`/`PublicationInfrastructureError` как general invocation
failure через Snapshot и mock node, без расширения declared business Error, нового
wrapper и business terminal. Владельцы описали именно такую фактическую propagation;
в exact freeze фиксируется эта existing граница без обещания typed node payload.
Если нужен новый declared payload, это отдельная
публичная дельта OUT текущего пакета, а не скрытая часть C5.

Пакет координатору для одного вопроса пользователю: «Принимаем exact локальную
границу из protection roster: physical pin/foreign acquire без release originals,
existing phase invocation fault и неизменный general-failure transport, сохраняя
независимый Source admission и prepared CLOSED precondition?» Рекомендация — да.
Это решение требуется потому, что owning ТЗ прямо сохраняет exact policy PROPOSED,
а implement-plan запрещает реализовывать непринятую границу; повторного согласования
generator scope не требуется. G2 остаётся отдельным разрешением исполнителям.

#### Local class/dependency closure для этого изменения

Пути относительно backend/app. Это disposition существующих dependencies, не
поручение переписать их. Applicable implementation acceptance — C1–C6; full
inventory старого prepare/read/completion/ARCH-0 этим срезом не принимается.

| Класс / module | Разрешённая ответственность/deps/effects | Приёмка / признак отказа |
|---|---|---|
| ArtifactStagingService / application/artifacts/staging/artifactStaging.py | Новый метод соединяет holder context и existing registry.verify, strict ref/lease/result, confirmed exit | Один guard/backend verify, existing verify неизменен; nested public verify или lifecycle orchestration — FAIL |
| SqliteArtifactHolders / db/repositories/sqlite/artifacts/holderStore.py | Catalog/admission/owner chain, conditional acquire, validated scoped release; SQL только через existing access/events | Exact graph; owner validation до live filter; foreign public calls или release original — FAIL |
| SqliteArtifactCatalog / artifacts/catalogStore.py | Exact descriptor/storage/admission, phase return; existing checks сохраняются | Same-UOW row reuse; новый public token либо пропуск persisted validation — FAIL |
| SqliteArtifactHolderEvents / artifacts/holderEvents.py | Один event writer и chain validation; private append после validated latest | Sequence/predecessor/idempotency unchanged; stale chain после mutation или второй insert path — FAIL |
| ArtifactFormatRegistryBinding / application/artifacts/registry/artifactRegistry.py | Existing format/version admission и registered backend verify; не меняется | Unsupported и wrong ref сохраняют owning mapping; semantic Source/Pack orchestration — FAIL |
| ContentAddressedBlobBackend / storage/artifacts/blobBackend.py; existing ArtifactBackend binding | Existing физическая hash/size verification и bounded IO lifetime, без acquisition | Один physical pass; не подменять тестовым no-op. Новый format/SQL_ROWS registration OUT; каждый реально используемый binding покрывается C6 |
| SqliteArtifactScope / artifacts/access/artifactScope.py | Task-local guard/bind, borrowed scope без собственного второго commit | Non-reentrant, same graph; второй guard/BEGIN или scope в worker — FAIL |
| SqlitePublicationCommitStore / snapshotCore/commitScope.py; SqliteTransactionDriver / shared/transactions/transactionDriver.py | Existing serialized UOW, ACK commit/rollback, quarantine unknown; не меняются | Success после ACK; unknown не REJECTED. Scope correlation не lease authority |
| SqliteOperationStore / snapshotCore/operations/operationStore.py | Existing immutable claim/terminal/evidence authority; не меняется | Phase/error trace выше, no synthetic terminal/reclaim; изменение lifecycle ради guard — FAIL |
| SqliteArtifactAdmission, SqliteArtifactLeases, SqliteArtifactCancellation / artifacts/leaseAdmission.py, leaseStore.py, leaseCancellation.py | Existing preparation/lease/drain/cancel; preparation fixture выполняет их публичный путь | Empty finish только exact empty own set; обе cancel guards сохранены; hidden auto-finish — FAIL |
| SqliteOperationArtifacts / artifacts/operationArtifacts.py; SqliteSnapshotHistoryStore / snapshotCore/history/snapshotHistoryStore.py; ScopedSqliteAccess / shared/access/scopedAccess.py | Existing persisted refs/history/typed SQL для catalog/holder graph | Exact shared coordinator/registry; raw foreign repository или новый cache — FAIL |
| SnapshotArtifactVerifier / application/worldSnapshot/service/snapshotArtifactVerifier.py | Ref/lease→owning call; strict success/failure correspondence; only unavailable→existing diagnostic | Не держит guard/не выбирает holder; чужой ref/lease или wrong holder branch не business refusal |
| WorldSnapshotService / worldSnapshot/service/worldSnapshotService.py | Existing admission/claim/stable unique refs/collector/publication boundary | Удалить preliminary holders lookup; сохранить partial effects, replay и no synthetic retry |
| SnapshotAttemptSteps и existing expected/source/dependency/validation/base/section/metadata/CAS helpers / worldSnapshot/service и validation | Неизменные accepted responsibilities после verification, scoped held/handoff | Порядок из typed boundary table; C2 all-validate-before-apply; H3/Time unchanged. Вынос protected IO в handler — FAIL |
| SnapshotLifecycleLog, ArtifactLifecycleLog / owning logging modules | Existing facade/events, outcome после подтверждения; pure helpers не логируют | No new sink/event/false seal; UID/log audit выше |
| LifecycleFixture/SqliteBlobFixture, shared publicApply/artifactApply/Time fixture | Только tests composition existing real adapters и compatible doubles | Graph equality не ослабляется ради fixture; producer fixture не production caller |

POJO closure изменяемой границы — `ArtifactRef` (kind/format/version/hash/size/count),
`OperationLeaseRef` (operation/world/kind/preparation/fence), existing holder union,
`VerifiedArtifactRef` (ref/holder), `ArtifactVerificationFailure` (ref/holder/code),
`ArtifactLeaseFailure` (lease/requirement/code); exact modules в нормативном roster.
Snapshot reuse — PatchSet[S]/PublicationOwner/SnapshotApplyRelationIssue/result T;
новых полей, wire IDs, field-error schemas или семантических DTO не предлагается.
Unchanged late helpers не расширяются этой таблицей; новый effect потребует отдельной
проверки, а не молчаливой обязанности владельца чужого домена.

### Уточнённый recommended freeze: race, provenance, UID/logging

Дополнение после повторного чтения actual owners; заменяет технический OPEN
phase reasoning ниже конкретным предложением. Финальное принятие остаётся у
координатора/пользователя. Запрет дублирования не является абсолютным запретом
новой обоснованной ответственности; в этом срезе новых POJO/механизмов не требуется.

**Physical policy:** использовать existing `ArtifactHolderRef` union. При exact
current CLOSED/APPLYING lease, SEALED target и валидной live chain допускаются
retention, PinHolder и foreign OperationHolder как основание acquisition current
OperationHolder. Original hold не снимается. `holderEvents.chain` валидирует всю
последовательность и выдаёт latest per identity; `_hydrate` проверяет owners этих
latest rows, включая RELEASE, до фильтра live. Foreign operation требует `_load`,
проверки immutable binding и `0 < historical fence <= current owner fence`;
current lease нельзя использовать вместо foreign load. Pin hydration сейчас
создаёт PinHolder из validated pin_id: physical contract не обещает здесь проверку
Pack publication/provenance. Не добавлять Pack calls или зеркальный pin registry.
Pack-owned pin close/cleanup и holder release сериализованы writer transaction.
Release-first без иной protection даёт NOT_HELD; acquire-first сохраняет новый
current hold после cleanup original. Это причинное доказательство при existing
guard/BEGIN IMMEDIATE, не результат тестирования ещё отсутствующего метода.
Exact refs/proof/capture/revision неизменны; required closure непрерывно защищён
до и во время acquisition. Manifest pin не защищает автоматически every dependency.
Source admission не выводится из нового hold; full production route остаётся OUT.

**Reachable phase trace:** `snapshotCore/operations/operationStore.py::_event`
и SQL trigger `0001_initial.sql:2040` согласованно разрешают следующее:

| Состояние после committed claim | Достижимость и actual writer | Решение protection |
|---|---|---|
| APPLYING, тот же fence | Нет последующего lifecycle write; повторный claim отдаёт Busy, не нового owner | Продолжить после полного CLOSED admission |
| TERMINAL, тот же fence | `_save` через `record_terminal` или `record_refusal` может завершить claimed operation; refusal проверяет exact lease. Другой caller с тем же claim не исключён storage-контрактом | Отказать как утратившему применимость claimed-context, не как corruption и не повторять terminal |
| RECOVERY_REQUIRED, тот же fence | Допустимый переход `_event`/DDL; production writer этого перехода в Snapshot operation store поиском `backend/app` не найден. BakeStatus recovery — другой домен | Тот же отказ context; не считать допустимое persisted состояние corruption |
| READY/APPLYING с большим fence | Resume разрешён только через READY с fence+1; production resume writer здесь не найден | Existing `_lease` FENCE_MISMATCH раньше phase check, unchanged ArtifactLeaseRefused |
| PREPARING/READY с прежним fence после claim | Обратного перехода из APPLYING нет. При переданном вручную lease READY возможно без claim: новый API принимает lease, не claim receipt | Отказ context; malformed persisted chain отдельно infrastructure из `_load`, не выводить corruption из одного phase |

Actual cancel `leaseCancellation.py:41,61` отвергает APPLYING/RECOVERY_REQUIRED
до закрытия и после drain. Unknown commit в `snapshotCore/commitScope.py` quarantine
и UnknownCommitOutcome, не автоматический recovery-phase write. Guard держит
`conn.unit_of_work` и SQLite BEGIN IMMEDIATE (`shared/transactions/transactionDriver.py`)
до verify и confirmed exit: concurrent writer может выиграть ДО guard или ПОСЛЕ
него, но не менять phase в середине guarded проверки. Поздняя publication UOW
повторяет mutable checks; early successful hold не гарантирует будущий phase.

**Выбранный carrier:** existing `PublicationInfrastructureError` с узким смыслом
«publication protection requires an active claimed APPLYING context» после
успешного CLOSED admission. Он обозначает failure выполнения этого вызова,
не повреждение БД: законный concurrent terminal/recovery совместим с таким отказом.
`OperationBusyError` здесь не выбран: terminal уже не busy; `ArtifactLeaseRefused`
не имеет CLOSED phase code, а WRITABLE-only PHASE_NOT_WRITABLE неприменим.
Новое enum/phase-error DTO не требуется. Это адресная смысловая фиксация existing
owning proposal; race больше не основание откладывать выбор carrier.

Publication подтвердил это решение в owning ответе от 2026-12-09 (чат
`01a1ea8d-2bdb-7152-bb40-925c86c041d8`, turn `01a25bec-0158-77a1-83e1-81292ee0b1d2`):
обязательный concurrency outcome не найден; прежний вариант Busy для TERMINAL
отозван. Same-owner concurrent refusal технически возможен, но такой workflow
не найден и не принят. Поддержан existing PublicationInfrastructureError именно
как invalid claimed-context invocation, без нового carrier/runtime изменения.
Свежий Artifacts proof в owning плане §«Owning proof acquisition и phase»
сверен: pin hydration не authenticated Pack binding, original holds untouched,
same graph и standalone Busy обязательны. Owning ответы совместимы; осталось
принятие конкретного пакета координатором/пользователем, не ещё один запрос
исследовать error category.

Transport: protection rollback ACK → staging не переименовывает carrier →
SnapshotArtifactVerifier ловит только ArtifactVerificationUnavailable → outer
apply emit APPLY_FAILED и bare raise → actual mock ApplySnapshotNode ловит только
SnapshotPublicError/SnapshotOperationCancelledError → general invocation failure,
не declared node business Error. Ни synthetic terminal/refusal/retry, ни release.
Unknown rollback заменяет исходную ошибку UnknownCommitOutcome → APPLY_OUTCOME_UNKNOWN.
CancelledError сохраняет cancellation; его нельзя обещать как APPLY_FAILED через
`except Exception`. Already committed claim/previous acquired holds остаются.
Existing `test_claim_mapping.py` проверяет Busy, durable refusal и exact terminal
replay; `test_transition_drain.py`, `test_publication_drain_boundary.py` проверяют
writers/drain; это прочитанные тесты, не новый feature PASS или выполненный прогон.

**UID audit touched chain:** EntityUid из `dataModel/identity/uid.py` — strict
непустая строка без краевых пробелов, не UUID-only. OperationLeaseRef использует
его для operation/world, existing OperationKind, RevisionHex и positive strict
fence. ArtifactRef сохраняет kind/ArtifactFormatKey/FormatVersion/RevisionHex,
nbytes/row_count; uniqueness по полному ref. Holder/event IDs создаёт existing
`app.ids.deterministicIds.runtime_uid`, SQL admission — `_UID/_values`, сериализация
existing row adapters/POJO. Guard runtime UID — correlation, не operation authority;
его нельзя логировать как lease.operation_id. Новый alias/generator/serializer не нужен.

**Logging audit:** actual `SnapshotLifecycleLog` использует
`get_consumer_logger(LogConsumer.RUNTIME_SNAPSHOT_LOG)`; `core/logging/routes.py:152`
ведёт в `world_snapshot/snapshotLifecycle`, ARTIFACTS route:13 — в
`artifacts/artifactLifecycle`. Историческая отметка ТЗ об отсутствии Snapshot route
не описывает actual. Общий context/formatter добавляет request_id. Existing
SnapshotLogRecord несёт operation/world/request_fingerprint и optional target
context; ArtifactLogRecord — operation/world/preparation/request fingerprints/hash.
FENCE и full ref уже сохраняются в lease/ref/error operands; lifecycle POJO их
не содержит. Не выдавать это за полную field-level logging coverage: обязательный
fence/recovery trace в tz_logging относится к recovery delivery, который OUT.
В текущем verify-срезе новое событие/поле не обосновано: success verification не
является SEALED либо APPLY_COMMITTED. Сохраняются existing aggregate apply events,
COMMITTED только после commit ACK, replay — OPERATION_RECOVERED; лог не authority.
Pure validation/append helpers не получают IO emitter, новый sink/getLogger/event
на каждый ref не добавляется. Failure correlation доступна в existing typed carrier,
не обещается автоматический dump carrier в лог.

| Proposed responsibility | Existing reuse / отсутствие дубля |
|---|---|
| verify_for_publication | existing staging service + registry/backend verify; новый способ атомарной композиции, не второй verifier |
| protect_for_publication | existing holder adapter/union/catalog guard/lease/chain; не отдельная pin/provenance система |
| assert_publication_binding | existing IArtifactWriteAdmission и storage graph; нет нового admission protocol |
| phase return / validated append / scoped release | existing `_lease`, single holder event writer и handoff; только сохранение проверенного результата в lexical same-UOW lifetime, без cache/token |
| failure/success | existing VerifiedArtifactRef, ArtifactVerificationFailure, ArtifactLeaseRefused и PublicationInfrastructureError; нет зеркального result или error framework |
| UID/logging | existing EntityUid/RevisionHex/runtime_uid и owning log records/facade; нет альтернативного стандарта |

Checklist disposition: scope/reuse/типизированные operands/error separation/order —
статически проверены указанными symbols; race сценарии доказаны транзакционными
границами и разрешёнными transitions. Runtime/negative typing нового API ещё OPEN
до C1–C6; никаких заявлений wire/feature/full DAG PASS. Единственное пользовательское
решение для freeze — принять этот конкретный physical policy + context-error пакет;
исследовательского выбора между новыми механизмами больше не требуется.

Интеграционный trace по последним owning ответам Artifacts, Snapshot, Publication,
Pack и Source. Это предложение координатору/пользователю, не blanket acceptance,
не новое ТЗ и не разрешение изменения нод. Подробный delivery/roster остаётся в
[Artifacts](artifacts-public-staging-dag.md#retention-only-verification--delivery-2026-12-09).
Эта scope-коррекция имеет приоритет над историческим producer blocker ниже:
**локальная реализация принимает подготовленную operation с persisted CLOSED**.
Production generator caller — следующий технический пласт DAG, не prerequisite
protection/записи и не зависимость, замыкающая их в круг. Real SQLite composition
обязательна. Full production route, initial/branch/generator и N5 этим не принимаются.

### Последовательность и typed boundaries

Existing порядок проверен в `WorldSnapshotService.apply` и `SnapshotAttemptSteps`;
меняется только owning protection вызов вместо preliminary holders lookup.

```text
prepared CLOSED operation → PatchSet/header artifacts → admission/fingerprint
→ immutable claim / exact terminal replay → stable unique full refs
→ owning atomic protection + verification (каждый ref, confirmed exit)
→ publication UOW → expected → published dependencies → section sources (H3)
→ all validate → remaining bases → apply/C2 → metadata
→ read held → same-envelopes intersection → scoped handoff
→ CAS → terminal → confirmed commit → typed result
```

| Граница / actual owner и метод | Input → Output / ошибка | Authority, lifetime и effects |
|---|---|---|
| Preparation; existing `ArtifactStagingService.open_operation`, `finish_preparation` / `leaseAdmission.py` | `OperationLeaseRef`, `tuple[ArtifactRef,...]` → `OperationRecord[R]`; existing lease refusal/infra/unknown | CLOSED до claim; exact own held set. Borrowed-only `finish(lease, ())` лишь при действительно пустых own holds. Claim не обязан auto-open/finish. |
| Snapshot `snapshotRequestValidator.py::admit`, `snapshotPublicationAdmission.py::claim` | `PatchSet[S]` → checked request/fingerprint → `PublicationOwner \| T` | Immutable request binding; exact terminal replay возвращает T до protection IO. Claim не доказывает persisted admission или будущий phase/fence. |
| Snapshot `worldSnapshotService.py::apply`, `snapshotArtifactVerifier.py::verify` (cutover proposed) | Header `ArtifactRef` + claimed `OperationLeaseRef` → `VerifiedArtifactRef` | Stable uniqueness по полному ref в producer order. Success: exact ref + exact current OperationHolder либо owning SnapshotHolder; иной holder/correlation — infrastructure. Generic S/D/T/R не стираются. |
| Artifacts proposed `IArtifactStaging[R].verify_for_publication` → holder `protect_for_publication` | `ArtifactRef, OperationLeaseRef` → `VerifiedArtifactRef`; `ArtifactVerificationUnavailable`, `ArtifactLeaseRefused`, `PublicationInfrastructureError`, `UnknownCommitOutcome` | Один guard, CLOSED/current fence/phase, SEALED/catalog/storage/holder chains, acquisition при необходимости, registry.verify внутри context. Failure operand: exact ref + requested OperationHolder(input lease), а не внутренний выбранный holder. |
| Publication UOW; Snapshot expected/dependencies/source/validation/bases helpers | checked `PatchSet[S]`, `CommitReadScope` → `SnapshotValidationContext[S]`, `SectionSourceBinding`, bases `Mapping[SnapshotRef,SnapshotEnvelope]` | Scope correlation не authority. Expected → dependencies → sources → all validate → remaining bases сохраняется; H3/Time accepted order не меняется. Ошибки owning validators идут existing carriers, без нового error framework. |
| `SnapshotAttemptSteps._apply_to_target`, `_append_metadata_and_handoff` | `SnapshotValidationContext[S]`, sections → `SnapshotApplyContext[S]`, `tuple[SectionApplyReceipt,...]`, `tuple[SnapshotEnvelope,...]` | Apply/C2 прежде metadata; held read в том же writer scope; intersection именно опубликованных envelopes. Late mutable checks authoritative, ранний VerifiedArtifactRef их не заменяет. |
| `SnapshotPublicationCas.publish`, operation `record_terminal` | context → publication CAS; `T` terminal → confirmed result `T` | CAS после handoff, terminal до commit. Conflict/refusal записывается отдельной owning boundary только после confirmed rollback. Unknown outcome не выдаётся за rollback или REJECTED. |

Все application paths в таблице относительно `backend/app/application`;
SQLite — `backend/app/db/repositories/sqlite/artifacts`. Точные POJO/API объявления
остаются в owning roster, таблица не вводит новые сигнатуры или types.

**Negative paths и durable partial effects.** Только owning unavailable агрегируется
в producer order в `SnapshotApplyRelationIssue(ARTIFACT_UNAVAILABLE)` и REJECTED
после confirmed rollback. Wrong failure ref/holder — infrastructure с cause.
Clean lease missing/binding/fence/open сохраняет `ArtifactLeaseRefused` неизменным:
verification loop прекращается, publication handlers/refusal/terminal не вызываются.
Actual outer apply re-raises; mock node declared Error этот carrier не содержит:
сохранение general invocation failure не является расширением declared Error.
Claim уже durable, успешные protection UOW предыдущих refs тоже не откатываются
последующим отказом. Не обещать APPLYING при concurrent writer. Unknown rollback
перекрывает обычный refusal; IO/corruption/cancel не агрегируются, не запускают retry,
cleanup либо компенсацию. Empty refs не разрешают admission-less late 01A.

### Совместимые решения и оставшиеся точные решения

| Вопрос | Совместимое правило / рекомендация | Статус и владелец |
|---|---|---|
| CLOSED producer | Подготовленная operation — local precondition, real SQLite open/finish fixture доказывает composition. Production caller отдельно после capability | Scope resolved пользовательским уточнением; Publication runtime delta не доказана |
| Pin/foreign-only | Разрешить physical acquire current hold из valid live protection без release original. Exact refs/proof/capture/revision сохраняются; required dependencies непрерывно защищены; current authority и input correlation проверяются отдельно. Manifest pin не proof closure | Совместимый recommended G1 вариант; координатор/пользователь подтверждает policy. Pack/Source runtime не требуется только ради acquire |
| Foreign operation | Hydrate owner/history/fence всей chain, включая RELEASE до live filter; current lease не authority чужого owner | Обязательный Artifacts acceptance; нельзя оптимизировать пропуском hydration |
| Lease Error | Preserve actual raw refusal/general invocation failure; не вводить wrapper или новый declared node Error | Рекомендуемый current-slice disposition Snapshot; если требуется typed node payload, это отдельная согласуемая дельта |
| CLOSED, phase != APPLYING | Existing PublicationInfrastructureError как invalid claimed-context invocation; persisted corruption не выводится из phase | OWNER-CONFIRMED recommendation Publication/Artifacts; exact user freeze pending, не новый race research OPEN. WRITABLE-only PHASE_NOT_WRITABLE запрещён |
| Graph/reuse | Existing `IArtifactWriteAdmission`, graph dependencies identity, не catalog object identity; `_lease` возвращает phase при прежнем error order | Совместимое owning proposal; C1 typing/import/composition checks обязательны |

В scope не вводится Source workflow. Production pin→Source→Snapshot остаётся
непроверенным маршрутом, но не блокирует local capability. Нормативная дельта,
которую нужно согласовать адресно: phase classification и physical pin/foreign
policy в existing protection roster; остальные owning документы массово не менять.

### Исполнители, файлы и порядок без пересечения

1. **Artifacts runtime `01a25b82-956c-7c21-b49b-a8a3df566b5d`:** C1–C4;
   `application/artifacts/contracts/{stagingPort,holderPort}.py`,
   `staging/artifactStaging.py`, SQLite `{catalogStore,holderStore,holderEvents}.py`;
   owning tests `tests/snapshotCore/storage/artifacts/`, включая test_staging
   LifecycleFixture/SqliteBlobFixture. Existing append сохраняет самостоятельную
   integrity; private validated append только в lexical same-UOW lifetime до mutation.
   Сначала извлечь scoped handoff release, затем standalone Busy для
   APPLYING/RECOVERY_REQUIRED: иначе existing self.release ломает handoff.
   Обе existing cancel guards сохранить. Не выполнять широкий handoff refactor.
2. **Snapshot consumer `01a25b82-b529-7e31-bdc4-304a7c84db3b`:** C5 после C1
   interface freeze, C6 после owning capability; `worldSnapshot/service/`
   `{worldSnapshotService,snapshotArtifactVerifier}.py`. Единственный редактор shared
   fixtures `tests/snapshotCore/support/{artifactApply,publicApply}.py`,
   `tests/time/publicApplyFixture.py`, `tests/snapshotCore/contracts/test_receipt_facts.py`
   и `tests/typing/snapshotCore/{valid,invalid,currentResultBounds}.py` — этот исполнитель.
   Это назначение редактора Time fixture для данной интеграции, не перенос Time ownership.
   Он же владеет joint Snapshot/Time composition tests; Artifacts передаёт ожидаемый
   graph/port contract, но не правит эти файлы параллельно.
3. Acceptance: реальная SQLite retention/pin/foreign acquisition; release-first и
   acquire-first; invalid foreign historical fence/RELEASE; graph mismatch до IO;
   one physical verify/unique ref; counts logical reads/SQL отдельно; no duplicate
   `_find/_load` без mutation; affected refresh после mutation; late publication
   reread не удалять. Two unavailable в стабильном порядке, wrong correlation,
   raw lease propagation, unknown rollback, cancel, exact replay без IO, nonempty
   handoff и unchanged H3/Time. Positive/negative typing с exact diagnostics.
   Publication/Pack/Source runtime edits только по доказанной новой необходимости.

### Checklist и пределы evidence

Scope/reuse/order — статически сверены с owning ответами и actual apply/steps/verifier;
новых POJO, нод, публичного pipeline или второго event writer не предлагается.
Два первых запрета DAG не расширяются: генератор wiring OUT; третий требует сохранения
accepted storage capability boundary, не нового domain orchestration через callback.
Full DAG/CRUD/class-closure acceptance — OPEN, этот trace её не заменяет.
Error/typing/wire/aggregation/runtime/performance — требования и negative scenarios
выше, feature PASS до исполнения C1–C6 не заявляется. Tests placement: только owning
подпапки; новых тестов этим документом не создано. Проверенные checklist примеры
A–D не заменяют проверки нового cutover. Runtime tests в этом проходе не запускались.
Independent trace по переданному ID недоступен (`Invalid conversation`); его causal
map прочитана в owning плане, reported 24 tests не выдаются за собственный прогон.
Next: G0 current-section sync завершён; local class/contract closure предъявлен →
G1 exact freeze пользователем → отдельный G2 runtime-go → handoff и evidence.
Race carrier уже owner-confirmed recommendation, не повторный research OPEN.
Production wiring следует отдельно. Snapshot/Time scoped PASS сохраняется, N5 OPEN.

## Retention-only: история первой сверки — 2026-12-09

HISTORICAL STATUS RECORD. Текущий gate определяется implement-plan preflight выше.
Ниже сохранены evidence/impact references; прежние producer/object blockers
уточнены, не используются для остановки независимой local preparation.

Направление atomic protection+verification принято; exact API и consumer mapping
остаются на междоменной приёмке. SoT —
[Artifacts protection/verification](../../docs/tz_world_snapshot.md#artifacts-protection-и-verification-перед-публикацией),
actual таблица повторов и delivery —
[owning план](artifacts-public-staging-dag.md#retention-only-verification--delivery-2026-12-09).
Там разделены устранимые повторные reads/validation в одной UOW и необходимые
проверки после mutation или перехода в publication UOW. Повторный bytes/hash pass
на unique ref в actual trace не обнаружен; новый путь не должен его добавлять.
Public signatures здесь не дублируются. Exact policy и correspondence предъявлены
как owner-confirmed recommendation; user freeze и implementation evidence OPEN.
Полный independent trace получен: [причины, владельцы и порядок исправлений](artifacts-public-staging-dag.md#причинная-карта-независимого-trace--2026-12-09).
Successful claim не доказывает CLOSED; prepared CLOSED принят как local precondition,
production generator caller отложен. Historical object proposal заменён precise
IArtifactWriteAdmission в owning roster; повторно проектировать protocol не нужно.
Сначала решения этих границ и отдельный implementation-go; unused API не заменяет
обязательный Snapshot cutover. Existing regression 24 tests не означает feature PASS.
Runtime не менялся; Snapshot/Time scoped PASS и N5 gates этим update не меняются.

Domain impact зафиксирован адресно, API roster не дублируется:

| Домен | Owning место / требуемое действие |
|---|---|
| Artifacts | [Причинная карта и единственный delivery](artifacts-public-staging-dag.md#причинная-карта-независимого-trace--2026-12-09): protection/verification/reuse, scoped release прежде standalone Busy; нормативный алгоритм остаётся в ТЗ |
| Snapshot | [Consumer impact](snapshot-public-apply-atomic-trace.md#retention-protection-impact-на-consumer--2026-12-09): обязательный cutover и result/error correspondence после принятия границ |
| Publication | [Принятый local precondition](publication-preparation-completion-contract.md#artifact-bearing-apply-принятый-local-precondition--2026-12-09): актуальное решение CLOSED; прежний producer admission OPEN — historical/superseded |
| Pack | [Принятое physical acquisition и отдельный provenance gate](pack-pin-identity-mapping.md#retention-verification-принятое-physical-acquisition-и-отдельный-provenance-gate--2026-12-09): real executionPins producer, physical protection не разрешение публикации |
| Source | [Proof boundary](source-technical-debt.md#retention-verification-независимость-proof--2026-12-09): независимая provenance/admissibility; fields/codecs/IDs не меняются |
| Time | [Fixture compatibility](time-domain.md#retention-dependency-compatibility--2026-12-09): publicApplyFixture и dependency checks, без нового Time behavior |
| Lifecycle | `LifecycleFixture` в Artifacts test_staging — compatibility consumer holder/staging ports по owning inventory, не доказательство изменения Entity Lifecycle. Для Entity Lifecycle семантическая дельта не выявлена; existing scoped/mock acceptance не переоткрывается |
| PatchSet / Physics | В данном retention trace изменение не доказано. Полного no-impact evidence нет: статус не исследовано в этом срезе, не задание на правки или новый общий аудит |

G1 exact freeze и applicable local review closure предшествуют отдельному code-go;
production producer не prerequisite локальной capability.
Эта карта не добавляет доменные features, новые ноды или production readiness.

## Model architecture gate correction — 2026-12-09

Два P2 false positives исправлены в existing `test_models.py`: разрешены только
именованные pure imports Mapping, fields/is_dataclass и deepcopy; package init
может содержать единственный leading module docstring. IO dependencies, прочие
символы новых modules, wildcard/bare imports и executable package bodies не
разрешены. AST positive/negative examples проверяют обе стороны этой границы.
`tests.snapshotCore.contracts.test_models` + `test_registry`: **55 tests PASS**
(0.364s), команда из backend `.venv/Scripts/python.exe -m unittest tests.snapshotCore.contracts.test_models tests.snapshotCore.contracts.test_registry`.
Прежние пять failures по pure imports/docstring больше не являются текущим
baseline; исторические отчёты ниже не переименованы в успешные прогоны.
Runtime/ТЗ не менялись; это не общая repository приёмка.

## Time write-route принят; следующий gate — совместная проверка, 2026-12-09

Owning источник: [Time §44.1.1](time-domain.md#4411-остаток-полного-contract-trace--2026-12-09).
Пользователь принял Time write-срез. Прочитан финальный независимый отчёт
[ревью Time](codex://threads/01a25ab0-6f47-7542-92b0-ed3e00342230),
turn `01a25acc-caf2-78a0-bff3-ca07e78dd364`: **Scoped PASS — Time write-route и
SQL history row correction**, предыдущие OPEN этого ревью закрыты.
Actual сверены: `application/time/storage/commitBinding.py` (bound writer),
`application/time/encoding/historyCodec.py`, `db/repositories/sqlite/time/stateStore.py`,
`db/models/time/historyRows.py` и `db/migrations/0001_initial.sql` (deferred
state/history→snapshot FK, history table и immutable triggers). Все пути относительно
`backend/app`. Блокер отсутствия Time writer/history снят; повторная реализация не нужна.

Независимое evidence отчёта: **23 Time tests PASS** — public COMMITTED/reopen replay,
original patch/state, inherited source, rollback первой INSERT при отказе второй,
refusal/CAS injection, cancellation после commit acknowledgement, unknown и
scope revocation. Отдельно **58 checklist tests PASS**; два explicit Pyright
прогона Time runtime/composition и Snapshot service/validation/contracts —
**0 errors, 0 warnings**. Это отдельные прогоны, не суммарный счётчик и не новый
запуск автора данного status update.

Границы PASS: CAS injection и cancellation acknowledgement не доказывают полную
concurrency/drain race. Initial/retained/closed-lease данные предоставлены fixtures,
не production producers. Future read_history, initial/branch producer и
generator→Engine/N5 OUT. Retention-only protection, Time logging и Pack typing
ведутся отдельно и этим статусом не закрываются.

| Gate | Актуальный статус / следующий шаг |
|---|---|
| Локальный Snapshot/H3 | User-confirmed completion цикла ревью, источник ниже |
| Time writer/history/SQL row | User accepted + независимый scoped PASS указанного write-среза |
| Совместная Snapshot→Time→Publication проверка | Следующий отдельный gate: независимое ревью фактической общей composition, public apply/replay и границ atomicity evidence; поручение ревьюверу координируется отдельно |
| Retention-only / production producers / N5 | Не включены в PASS выше; прежние отдельные gates сохраняются |

Этот статус заменяет прежний blocker отсутствующего Time writer/history ниже,
но не объявляет отдельную совместную проверку уже завершённой.

## Snapshot P2 и H3 — принято к исправлению, 2026-12-08

Основание — [контракт Snapshot](../../docs/tz_world_snapshot.md#типизация-попытки-и-чтение-bases) и [граница admission PatchSet](../../docs/tz_patch_system.md#типизация-admission-patchset).

Статус 2026-12-09: завершение цикла ревью подтверждено пользователем в
[чате Snapshot/H3](codex://threads/01a24ce3-3b38-7853-9f42-996911bc14a0):
«Snapshot/H3 — цикл ревью — прошло ревью, остались шаги по плану?».
Это user-confirmed completion локального среза ниже. Точный финальный отчёт
независимого reviewer в этой сверке не получен; новый независимый PASS и его
test evidence не приписываются. Actual S-typed view/context и shared attempt
metadata reader в remaining bases проверены по коду; имеющееся component/public
evidence приведено ниже. Time positive joint commit, retention-only protect,
initial/branch producer и generator→Engine/N5 этим статусом не закрываются.

1. В SnapshotRequestValidator сузить owning reason для collector с сохранением точной проверки класса и порядка diagnostics.
2. Проследить S от PatchSet через AdmittedSectionView, context builder и attempt steps до dispatch. Сохранить identity и проверку модели при чтении секции. В двух тестовых композициях явно связать S/D/T и заменить открытые строки режима и стадии на enum.
3. Передать существующий SnapshotAttemptMetadataReader в загрузку оставшихся bases. Проверить повторное использование envelope, scope, порядок world/player, остановку после отказа validation и немедленную проверку receipt.
4. Запустить targeted runtime и explicit Pyright для implementation и composition, positive и адресные negative typing probes. Отдельно проверить реальное построение ArtifactStageWriter через authorized_stage_route и stage_attempt_store после исправления lease facade. Девять известных optional diagnostics catalog проверяются отдельно.
5. Передать diff и результаты на независимое ревью. Time writer/history/joint commit, retention-only atomic protect, CAS field identity и Generator→Engine/N5 ведутся отдельно.

## LeaseStore decomposition — actual 2026-12-08

External review P1 исправлен: facade снова сохраняет exact `_operations` и
`_access` refs для existing catalog.assert_write_admission / stage binding checks.
Удаление этих refs ломало ArtifactStageWriter construction; прежний gate48 не
покрывал authorized stage route. Existing authorized_stage_route +
stage_attempt_store:9 tests PASS13.463s. Explicit Pyright leaseStore,
stageAttemptStore, ArtifactStageWriter:0 errors. Включение catalogStore больше
не даёт missing facade attributes, но показывает 9 отдельных optional-narrowing
ошибок в `_lease` (136–158); общий green catalog typing не заявляется.

По прямому поручению пользователя SqliteArtifactLeases[R] сохранён как публичный
adapter/composition с прежним API и exact record_model. Внутренние владельцы:
`leaseAdmission.py::SqliteArtifactAdmission[R]` — open/close, writable admission,
finish_preparation и read-only recovery; `leaseWriter.py::SqliteArtifactWriter` —
локальный claim acquisition/release и shielded cleanup; `leaseCancellation.py::
SqliteArtifactCancellation[R]` — close transaction, drain вне transaction и
финальная release→terminal transaction. Catalog/writerClaims/stageExecutionDrain/
holderEvents переиспользуются; новые SQL, public ports и lifecycle transitions
не добавлены. Один catalog/scopes/access/operations/binding/full-stage drain
сохраняется. Оба APPLYING/RECOVERY_REQUIRED cancel guards и terminal-first replay
перенесены без изменения порядка. Writer использует AsyncGenerator[None,None].

Existing tests перенесли private hooks к admission/writer owners в
test_publication_drain_boundary, test_artifact_apply и test_transition_drain.
Baseline leases: 15 PASS18.746s. Первый combined gate выявил оставшиеся старые
test hooks `_admission`; исправлены, affected drain/transition:13 PASS77.790s.
Explicit Pyright четырёх runtime модулей:0 errors/0 warnings. Итоговый combined
gate:48 tests PASS185.779s (leases, publication_drain_boundary,
stage_attempt_cancellation, public artifact_apply, claim_mapping, transition_drain,
typing). Запуск из backend: `.venv/Scripts/python.exe -m unittest tests.snapshotCore.storage.artifacts.test_leases tests.snapshotCore.storage.artifacts.test_publication_drain_boundary tests.snapshotCore.storage.artifacts.test_stage_attempt_cancellation tests.snapshotCore.storage.publication.test_artifact_apply tests.snapshotCore.storage.publication.test_claim_mapping tests.snapshotCore.storage.publication.test_transition_drain tests.snapshotCore.contracts.test_typing`.
Эти данные не независимая приёмка декомпозиции.

Snapshot/H3 accepted source/context/order реализация остаётся готовой в прежнем
scope. Actual Time handler/accepted reader, closed composition и writer/history
реализованы; Time write-route принят в ограниченном scope, evidence и следующий
совместный gate указаны в сводке 2026-12-09 выше. Пользователь 2026-12-08 согласился с направлением
retention-only atomic protect+verify для финальной сверки точного контракта
координатором; новые API/standalone release semantics ещё не приняты этим ответом.

## Продолжение: artifact-bearing public apply и joint Time, 2026-12-07

Новое прямое поручение пользователя: «Нужно закрыть Time-интеграция и
artifact-bearing маршрут». Прежняя artifact-free граница ниже больше не
достаточна как итог. Time реализует отдельный owning исполнитель; Snapshot
продолжает свой public apply и protected artifact verification.

Реализована closed test composition `tests/snapshotCore/support/artifactApply.py`:
S=FakeSection, D=FakeTargetIssue, T=SnapshotTestResult; existing header.artifacts,
реальный stager.stage(bytes)/finish_preparation, SQL holders/history/transactions.
Operation-held ref проходит verify под existing GC guard, metadata retention
closure, непустой handoff, CAS, terminal, commit. Snapshot-held ref повторно
использует immutable published hold без копирования в staging; replay не проверяет
bytes и не читает target. Новые production union/Engine registration не добавлены.

Исправлен actual bug pretransaction verification: owning typed unavailable теперь
собирается в стабильном порядке и сохраняется как REJECTED только после confirmed
rollback publication scope; target reads/handlers не вызываются. IO/invariant/
unknown/cancellation не превращаются в ARTIFACT_UNAVAILABLE. Integration + прежний
public apply + typing gate: 15 tests PASS (67.897s); после добавления агрегации
unavailable и missing-hold/unsupported: 8 artifact-bearing tests PASS (52.618s).
Пересекающиеся запуски не суммировать; расширенные unknown/cancel проверки продолжаются.

Отдельно воспроизведена гонка cancel после verify: existing cancel снимал holds
живого APPLYING owner. Требование `docs/tz_world_snapshot.md:631–637` не позволяет
считать отсутствие marker доказательством quiescence. После согласования с
координатором в `SqliteArtifactLeases.cancel` добавлены existing OperationBusyError
guards APPLYING/RECOVERY_REQUIRED до _close и повторно перед release. Новых phases,
API или recovery нет; terminal return предшествует guards. Concurrent public test
проверяет оба окна (cancel после claim и claim между двумя cancel transactions),
сохранность holds/GC и terminal replay. Replay выявил стирание concrete result
при `OperationRecord.model_validate` в `ArtifactStagingService.cancel`: теперь
используется existing `ledger.result_binding.record_model`.
Concurrent regression + lease/staging suites: 32 tests PASS (47.659s), включая
pre-claim cancel/drain. Explicit Pyright runtime + artifact test composition/tests:
0 errors/0 warnings. Финальный artifact-bearing public suite: 10 tests PASS
(68.105s), включая unknown rollback, cancel после actual commit и обе гонки
durable cancel; повторяющиеся сценарии с предыдущими runs не суммируются.
Команда из backend: `.venv/Scripts/python.exe -m unittest tests.snapshotCore.storage.publication.test_artifact_apply`.
Эти fixes не означают принятия retention-only дельты ниже.

Поздняя регрессия existing `test_claim_mapping` после cancel guard исправлена:
прежний тест незаконно ожидал отмену после claim. Теперь отдельно проверяются
PREPARING/READY cancel и replay с отсутствующим request fingerprint, а также
APPLYING→busy с сохранением existing fingerprint, всей operation record и
реального staged hold/GC protection. Mismatched request/preparation bindings
по-прежнему проверяются как typed REJECTED без mutation. Existing-fingerprint
cancelled terminal не конструируется искусственно: текущий lifecycle не даёт
его без отдельного quiescence/recovery пути. Claim mapping + обе cancel race
windows: 4 tests PASS (15.805s); после явных type narrowings claim mapping:
3 tests PASS (7.285s), Pyright этого файла 0 errors/0 warnings. Broad93 gate
независимого reviewer здесь не повторялся и не объявляется заново зелёным.

Retention-only admission остаётся OPEN до согласования конкретной дельты:
existing holders() — наблюдение, mutable retention hold не lifetime proof;
existing acquire проверяет lease/nonterminal, но не CLOSED/APPLYING/sealed.
Координатору передан exact trace и рекомендуемая owning atomic protection+
verification дельта под общим GC guard. До решения её семантика не меняется;
operation/snapshot integration продолжается независимо. Это не итоговая приёмка
всего artifact-bearing маршрута.

Отдельно исправлено подтверждённое Pylance deprecated overload warning:
`SnapshotAttemptSteps._apply_to_target`, `SqlitePublicationCommitStore._transaction`
и `read_scope` аннотированы `AsyncGenerator[YieldType, None]` вместо AsyncIterator.
Источник warning: installed typeshed `contextlib.pyi:113–117`; runtime decorator,
consumer AbstractAsyncContextManager, rollback/cancellation body не изменялись.
Targeted Pyright для этих runtime файлов: 0 errors/0 warnings.

## Actual: ограниченная публичная сборка Snapshot, 2026-12-07

Статус ниже уточняет исторический preflight: `WorldSnapshotService.apply` реализован.
Прежние внутренние стадии перенесены в `SnapshotAttemptSteps[S,D,T]`; публичный
сервис получает обязательные `steps`, `commits`, `holders`, `verification`,
`expected_context`. Последний — внутренний Snapshot Protocol, реализованный
SQLite adapter; application не импортирует db. Новых DAG-нод и production
registration нет. Это implementation evidence ограниченного среза, не приёмка N5.

H3 typed binding/context принят пользователем; полный actual/target trace передан
координатору до runtime-правок, продолжение подтверждено. Реализованы strict
source records/faults, exact-publication resolver, attempt metadata cache,
required-source coverage и передача binding в validation context. Guard, source
и remaining bases используют validated envelope одного attempt по exact ref.
Это reuse на уровне application, не обещание одного физического SQL read:
внутренние SQLite integrity reads сохраняются. Published dependencies проверяют
full-ref membership выбранной world/player base, включая inherited refs.
Повреждённый DTO/canonical decode получает typed metadata fault; существующие
storage integrity/IO exceptions сохраняют инфраструктурный transport.

Принятая Artifacts delta реализована в existing `verify(ref, holder)`:
`ArtifactVerificationFailure(ref, holder, code)` и owning typed carrier;
success `VerifiedArtifactRef` неизменен. Snapshot mapping принимает только этот
carrier с совпадающими ref/holder. Missing read-open, known size/hash mismatch,
unsupported format отделены от permission/device/fsync/invariant/cancellation.
Retention-only atomic admission не добавлен.

Публичный apply экспонирован только тестовой closed composition
`tests/snapshotCore/support/publicApply.py`: S = `PublicTestSections`
(`ArtifactFreeSection | SecondArtifactFreeSection`), D = `FakeTargetIssue`,
T = `SnapshotTestResult` из existing concrete result binding fixture.
`ArtifactFreePatch` реально
отвергает непустой `header.artifacts` при structural admission до claim.
Реальные SQLite transaction/operation/history/publication/holders используются
с typed test handlers; production union, PatchHeader и Engine не менялись.
Artifact-bearing public apply, nonempty input-artifact protection/retention
этими тестами НЕ приняты; отдельные verification/handoff component tests не
являются доказательством этого пути.

Подтверждены public commit/replay без target reads, validation/apply refusal,
CAS conflict, immediate C2 stop, rollback до refusal persistence, unknown и
cancellation без ложного результата, source fault до handlers. Terminal пишется
после CAS внутри transaction; COMMITTED лог — после confirmed commit. Общий
logging facade направляет `app.snapshot` в `world_snapshot/snapshotLifecycle`;
replay даёт RECOVERED, сбой доставки лога не меняет durable result.

Проверки (пересекающиеся запуски не суммировать): public apply + claim mapping +
atomicity — 28 passed; section sources + attempt transaction + snapshot admission +
receipt facts + lifecycle validation — 38 passed; verification failure + staging —
18 passed; blob backend — 7 tests OK, 1 skipped. Typing gate passed; explicit
Pyright для public test composition/source context — 0 errors. Ранее широкий
запуск model architecture checks имел 5 subcase failures по existing imports
и docstring `__init__`; полного зелёного repository suite не заявляем.

Воспроизведение public evidence из `backend`:
`.venv/Scripts/python.exe -m unittest tests.snapshotCore.storage.publication.test_public_apply tests.snapshotCore.storage.publication.test_claim_mapping tests.snapshotCore.storage.publication.test_atomicity`.
Typing: `.venv/Scripts/python.exe -m unittest tests.snapshotCore.contracts.test_typing`;
fixture typing: `node ../node_modules/pyright/index.js tests/snapshotCore/support/publicApply.py tests/snapshotCore/contracts/test_source_context.py`.

Остаток: owning Time handler/reader/writer и совместные проверки — отдельный
исполнитель Time; initial producer, branch/attach и generator→Engine вне среза.
Artifact-bearing production registration ждёт owning protection решения.
Следующие исторические записи не отменяют этот actual status и не расширяют
объём подтверждённой интеграции.

## Публичная сборка Snapshot — разрешённый срез 2026-12-07

Пользователь разрешил: «Делай публичную сборку, только пока зона
отвественности ограничена, у нас нет полного пути в engine от генератора».
Это code-go реализации `IWorldSnapshotApply[S,T].apply(PatchSet[S]) -> T`
в existing `WorldSnapshotService` и его composition, а не generator→Engine
end-to-end, production root workflow или закрытие N5. Координация текущего
среза: чат `01a250e0-2661-7b62-b40e-c91e0ce46841` по поручению пользователя.
Разрешение приоритетнее прежнего запрета полного apply ниже, но не означает
принятия новых контрактов 01B/C/D. Принятые 01A и holder enum сохраняются.

Порядок остаётся из `docs/tz_world_snapshot.md` и общей карты: admission/
fingerprint → claim/exact replay до target reads → owning artifact verification/
protection → transaction → expected checks → source/dependency binding и
fingerprint → admitted view → все validate → remaining pinned bases →
apply/immediate C2 → metadata append → held → intersection → handoff → CAS →
record_terminal → confirmed commit → exact T. Refusal persistence — только
после confirmed rollback; unknown и invocation cancellation не превращаются
в business refusal/retry. Durable cancellation сохраняет отдельный carrier.

Existing компоненты для соединения: SnapshotPublicationAdmission,
SnapshotSectionValidation, SnapshotPinnedBaseReader, SnapshotSectionApplication,
SnapshotPublicationCas, общий SnapshotAttemptContextBuilder и existing helpers
WorldSnapshotService. IPublicationCommitStore/SqlitePublicationCommitStore владеет
transaction; IOperationStore[T] — claim/terminal/refusal; IArtifactHolders —
scoped held lookup/handoff. Эти внутренние стадии не становятся DAG-нодами.
Constructor должен сохранить общий concrete result binding, registry/codec и
одну transaction-bound базу всех участников; новый обходной API не разрешён.

Preflight: публичного apply в WorldSnapshotService пока нет. Для 01B сохраняются
принятые решения H3 и отдельно proposed DTO/signatures из
`snapshot-time-source-binding-h3.md`; AcceptedStateReader не подменяет полную
source binding цепочку. Для 01C существующие read/CAS ports не доказывают
branch ancestry: WorldPublicationRef прямо оставляет это publication guard.
Для 01D ArtifactStagingService.verify(ref, holder) уже реализован; existing
typed input path — DomainSection.patches → PatchData.header →
PatchHeader.artifacts: tuple[ArtifactRef, ...]. Новый producer API не требуется
по одному лишь отсутствию refs непосредственно на DomainSection.
Missing sealed/held в verify сейчас ValueError; нельзя blanket catch
смешивать с IO/invariant failures. Полнота declared roster/holder mapping, expected
verification failures и authoritative branch evidence предъявлены координатору
отдельно; новые междоменные контракты этим текстом не утверждаются.

Приёмка через публичный apply и реальные storage/transaction participants
выбранной closed test composition: committed/exact replay, validation/apply
refusals, CAS conflict, немедленная C2 остановка, empty/nonempty handoff,
rollback-before-refusal, unknown/cancel и exact S/D/T typing. Spy-only evidence
не заменяет физическую publication. На этой записи runtime ещё не изменён,
новые проверки не выполнены; Engine, generator, Pack/Source workflows OUT.

### Локальный компонент 01C — 2026-12-07

Реализован `db/repositories/sqlite/snapshotCore/expectedContext.py::
SqliteSnapshotExpectedContext(world: SqliteWorldPublicationStore,
players: IPlayerPublicationStore, history: ISnapshotHistoryStore)`:
`assign(PatchSet[S], scope: CommitReadScope) -> SnapshotAssignedTarget`.
Ответственность — read-only expected checks, ordered relation diagnostics,
проверка next turn по exact parent metadata и назначение refs/UTC stamp.
Критерий отказа — mismatch до allocation; missing/corrupt parent остаётся
infrastructure failure. Reads используют caller scope; commit/claim/handlers
не вызываются. SQLite-specific размещение сохраняет existing deferred branch/
attach в `worldPublicationValidation`; нового generic запрета веток нет.

`application/worldSnapshot/service/snapshotAssignedTarget.py` — frozen
application-only результат с world/player refs, CreatedAtUtc и immutable
mapping уже проверенной parent metadata для reuse в existing pinned-base reader.
Он не новый public port, не DAG DTO и не evidence принятого source binding.

`test_expected_context.py`: четыре real SQLite tests проверяют headless
allocation без writes, next turn/parent reuse, aggregation нескольких conflicts
до history lookup, отличие invalid turn от missing parent. Existing adapter при
чтении player дополнительно перечитывает world metadata для integrity; нулевой
повторный IO доказан только для полностью заполненного application bases cache,
не объявляется новой гарантией внутреннего SQL adapter.
Команда из backend: `.venv/Scripts/python.exe -B -m unittest
tests.snapshotCore.storage.publication.test_expected_context
tests.snapshotCore.contracts.test_typing -q` — 5 PASS, 9.125 s.
Explicit Pyright двух новых production modules — 0 errors. Первый runtime
запуск получил WinError 5 на temp DB; разрешённый повтор выявил неверный test
assertion (не учтён internal world read), исправлен только assertion/reuse check.

Публичный apply пока не соединён. H3 DTO/context и typed verification failure
остаются предложенными; retention-only admission не добавлен. Readiness boundary
должен быть проверен composition до регистрации публичного target: нельзя
предлагать универсальный apply с silent skip, fake ARTIFACT_UNAVAILABLE либо
runtime fallback вместо ещё неподдержанной protection/source цепочки.
Этот компонент и его tests не закрывают full apply или N5.

### Snapshot logging — отдельное исправление 2026-12-07

По поручению пользователя исправлен route existing `app.snapshot` consumer:
новый LogSink.SNAPSHOT = `world_snapshot/snapshotLifecycle`, route больше не
ведёт в core/runtime. SnapshotLifecycleLog получает logger через existing
get_consumer_logger; handlers/sinks сам не создаёт. Delivery exceptions,
включая UnknownLogConsumerError, не меняют уже полученный результат; malformed
typed event по-прежнему отклоняется до delivery.

Existing SnapshotPublicationAdmission подключает emitter после проверки claim:
owner → APPLY_STARTED/DEBUG, busy → OPERATION_BUSY/DEBUG, checked terminal T →
OPERATION_RECOVERED/INFO с fingerprint/world/snapshot correlation. Replay не
пишет APPLY_COMMITTED. Новых transaction или retry в logging нет.
COMMITTED/refusal/unknown/failure hooks полного apply остаются не подключены:
их нельзя писать из helper до подтверждённого выхода outer transaction.

`tests.snapshotCore.storage.publication.test_snapshot_logging` проверяет actual
SQLite claim/replay и actual shared JSON file sink, request_id/fingerprint,
уровни, отсутствие app.snapshot в runtime sink, неизменность terminal replay
при OSError/UnknownLogConsumerError и отсутствие повторной эмиссии.
Адресный прогон logging routes/consumers, snapshot admission, нового теста и
четырёх existing emitter tests: 45 PASS, 3.284 s; explicit Pyright четырёх
изменённых production modules: 0 errors. Более широкий прогон 80 tests FAILED:
пять subtest failures двух AST checks test_models в незатронутых
admissionReasons.py и artifacts/staging (imports collections.abc/dataclasses/
copy, docstring в __init__.py). Они не исправлялись и общий PASS не заявлен.
Это route + доступный admission lifecycle, не полная приёмка Snapshot logging.

## Незакрытые стыки Snapshot — 2026-12-06

Отдельный архитектурный техдолг DAG: [DAG-SNAPSHOT-01A–D](../../docs/tz_dag_contract_technical_debt.md).
Чтение holds, section source binding, expected-context/ref assignment и artifact
verification остаются OPEN. Ближайший отдельный пакет ограничен current-result
generic bounds; он не разрешает новые ports и реализацию полного apply.

## Принятие P1 Snapshot generic-bound — 2026-12-01

Пользователь принял ограниченный двухфайловый контрактный пакет. Статус на 2026-12-01: **реализован; локальная техническая и контрактная приёмка P1–P3 PASS** в пределах 13 mock-нод и двухфайловой дельты. Это не приёмка production/current-result chain.

### Итог локальной приёмки P1–P3 — 2026-12-01

Независимый ревьюер (чат 01a22e75-8075-7a83-b4d5-25388e87261f) подтвердил P1 actual covariance/bound/default, P2 классы/регистрации/CALL и owning SoT/обязательные критерии DAG для текущего пакета. Проверки: scoped positive pyright **0 errors**, negative fixture **4 ожидаемых rejection**, Lifecycle **65 PASS, 1.056s**, Publication current binding **8 PASS**. Эти результаты не суммируются с последующими адресными прогонами.

Остаток P3 по raw runtime/asyncio cancellation закрыт: [Engine test](../../backend/tests/lifecycle/test_write_changes_engine.py) проверяет JSON-restored root/child status, отсутствие terminal/error_index, identity/correlation/revision, attempts/no retry, diagnostic code/status и наличие cancellation source/reason. По [принятому уточнению §10 ТЗ](../../docs/tz_engine_node_context.md#10-диагностика-и-логирование) WARNING относится к публикуемому событию, не к локальному runner fact. Последний diff удаляет только ошибочный assertion WARNING; INFO не закрепляется. Координатор независимо прочитал actual assertions/diff и выполнил из backend `.venv/Scripts/python.exe -B -m unittest tests.lifecycle.test_write_changes_engine -q`: **1 test / 11 subcases PASS, 0.443s**. Engine diff пуст. Исполнитель отдельно подтвердил **2 PASS** existing logging tests (parent cancel и node cancellation), 0.025s; это evidence исполнителя, не новый независимый прогон координатора.

Mock COMMITTED, REJECTED, section/assembly refusal, declared fault/unknown/infrastructure, runtime failure, durable и invocation cancellation проверены в заявленном test-only маршруте. Остаток этой локальной приёмки закрыт; Time, N5, production commit и миграция остальных bounds ниже остаются OPEN. Технический PASS не расширяет пользовательский scope.

| Владелец / файл | Принятая дельта |
|---|---|
| Snapshot: [results/apply.py](../../backend/app/dataModel/worldSnapshot/results/apply.py) | Явный ковариантный TypeVar D_co с bound=BaseModel и сохранённым default=FieldPathError; SnapshotApplyResult(BaseModel, Generic[D_co]); diagnostics: tuple[D_co \| SnapshotApplyRelationIssue, ...]. Остальные поля, config и validators сохраняются |
| Snapshot: [contracts/applyPort.py](../../backend/app/application/worldSnapshot/contracts/applyPort.py) | IWorldSnapshotApply[S: DomainSection, T: SnapshotApplyResult[BaseModel]]; apply(PatchSet[S]) возвращает точный T |

Причина: bare SnapshotApplyResult в bound раскрывается с default FieldPathError и отвергает корректный MockSnapshotApplyResult[MockDiagnostic]. Только замена на BaseModel при инвариантном D недостаточна. Default не расширяется, concrete diagnostics не стираются. Engine, runtime алгоритм apply и persistence не меняются; Any/cast/ignore не являются исправлением.

Приёмка реализации: positive scoped pyright без ошибок, сохранённые negative rejections, actual schema/JSON/carrier и Lifecycle regression, проверка сохранения nominal guards Publication. Изолированная модель-кандидат Snapshot — предварительное evidence, не PASS actual реализации. Риск изменения generic metadata при переходе к explicit Generic проверяется отдельно. Статическая связь произвольной пары S–T этим контрактом не добавляется.

### Отдельный остаток для трассировки после исправления P1

Аналогичные bare bounds существуют в следующих потребителях. Их изменение необходимо для совместимости всей current-result цепочки, но **не включается автоматически в двухфайловый фикс ноды**. Production/current-result chain остаётся OPEN.

| Владелец | Потребители для последующей сверки |
|---|---|
| Snapshot | [WorldSnapshotService](../../backend/app/application/worldSnapshot/service/worldSnapshotService.py) |
| Publication | [PublicationResultBinding](../../backend/app/application/publication/contracts/resultBinding.py), [IOperationStore](../../backend/app/application/publication/contracts/operationStore.py), [OperationLedger](../../backend/app/application/publication/service/operationLedger.py) |
| Artifacts | [IArtifactLeases](../../backend/app/application/artifacts/storage/artifactLeases.py), [OperationRecord](../../backend/app/dataModel/artifacts/lifecycle/operation/record.py), [PublicationTerminal / PublicationBusy / OperationClaim](../../backend/app/dataModel/artifacts/lifecycle/operation/claim.py) |
| SQLite adapters соответствующих владельцев | [StoredTerminalCodec](../../backend/app/db/repositories/sqlite/snapshotCore/operations/terminalCodec.py), [SqlitePublicationEvidence](../../backend/app/db/repositories/sqlite/snapshotCore/operations/publicationEvidence.py), [SqliteOperationStore](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py), [SqliteArtifactLeases](../../backend/app/db/repositories/sqlite/artifacts/leaseStore.py), [SqliteStageAttemptStore](../../backend/app/db/repositories/sqlite/artifacts/stageAttemptStore.py) |

Порядок дальнейшего trace: после actual проверки двухфайлового исправления сверить concrete T от apply через result binding, operation record/claim, ledger/store до terminal codec и SQLite consumers. На каждом ребре предъявить точную необходимую bound-дельту и consumer impact; сохранить exact concrete result, closed diagnostics, nominal runtime guards и existing methods. Проверить положительные/отрицательные static cases и actual nominal binding/schema/JSON/persistence regression применимого сценария. Изолированные probes и mock COMMITTED не заменяют эту проверку. Миграция перечисленных потребителей требует отдельного согласованного scope, не разрешена этой записью.

## Актуализация плана нод — 2026-11-30

Документальная сверка actual по поручению пользователя. Код и тесты этим обновлением не меняются. Ниже зафиксированы уже полученные результаты; новое выполнение тестов этим обновлением не заявляется. Статусы не означают production приёмку.

| Семейство / граница | Actual и точный остаток | Владелец результата |
|---|---|---|
| Lifecycle | Девять mock leaf перенесены в tests/lifecycle/support/nodes/lifecycle/, отдельный файл/класс и registration. Старый nodeBindings.py удалён; A/B types и IDs сохранены | Разработчик нод |
| PatchSet | AssemblePatchSetNode перенесён в tests/lifecycle/support/nodes/patchSet/; MockPatchSet либо PatchSetAssemblyRefused сохранены | Ноды: перенос/проверки; owning assembly остаётся PatchSet |
| Snapshot | ApplySnapshotNode перенесён в tests/lifecycle/support/nodes/snapshot/; вызывает IWorldSnapshotApply[MockSectionUnion,MockSnapshotApplyResult]. Mock binding не production union | Ноды: binding/transport; Snapshot: exact public apply guarantees |
| prepare_changes / write_changes | Mock parents в tests/lifecycle/support/nodes/writeChanges. Помимо синхронного теста добавлен test_write_changes_engine.py с настоящим Engine и public-port spies; пределы evidence ниже | Разработчик нод: execution evidence по действующему маршруту |
| Source / Pack | Отдельный план семейств содержит existing и PROJECT public цели. Не подключаются к текущему write flow автоматически | Координатор: exact node cards; владельцы: готовность public methods |

**Порядок оставшихся работ:** (1) завершить runtime/static приёмку 12 Time нод; (2) провести отдельно согласуемый current-result trace, сверить G2/G4/G6 для конкретного следующего сценария с existing owning evidence; (3) выполнить N5 с реальными участниками этого сценария. Локальная приёмка mock-пакета P1–P3 закрыта выше. Production specialization/cutover — отдельный gate; mock типы не переносить в app. Любые изменения Engine сначала предъявить пользователю и согласовать.

### Сводка выполнения N0–N5

«Не закрыто» означает отсутствие полной приёмки, а не обязательно отсутствие кода. Эта сводка имеет приоритет над историческими статусами ниже; требования этапов не отменяются.

| Этап / ссылка на требования | Выполнено | Остаток / статус |
|---|---|---|
| [N0. Preflight](#n0-preflight-и-freeze) | Mock Lifecycle/PatchSet/Snapshot cards, структура и registrations конкретизированы | Частично: readiness остальных сценариев и production bindings отдельно |
| [N1. Lifecycle / Time clock](#n1-leaf-подготовки-lifecycle-и-time-clock) | 9 Lifecycle mock leaf: локальная приёмка PASS. Time clock leaf существует | Time: актуальная runtime/static приёмка OPEN |
| [N2. Settings leaf](#n2-leaf-настроек-time) | 8 single, batch и section leaf реализованы | Проверить все outcomes, batch→section mapping, indices/reason, no-op, отказ без зависимых CALL и типизацию. Приёмка OPEN |
| [N3. Assemble / Apply](#n3-leaf-сборки-и-применения) | Mock binding и заявленная outcome matrix: локальная приёмка PASS | Real transactional binding OPEN |
| [N4. Оркестраторы](#n4-оркестраторы-снизу-вверх) | Mock prepare/write: локальная приёмка PASS, включая COMMITTED и остановку зависимых CALL; settings parent реализован | Time parent runtime/static и production/mixed bindings OPEN |
| [N5. Сквозная приёмка](#n5-сквозная-приёмка-выбранных-сценариев) | Есть mock transport evidence, не physical commit | Не закрыто: Lifecycle 100 transitions/Replacement/mixed и all-equal retry/evidence/wrong payload; Time IC-1; settings single/batch/no-op; совместный settings+advance после G4/G6. Manifest closure/round-trip, C2, rollback/CAS/unknown/exact replay требуют evidence реальной цепочки |

### Evidence и его границы

- [Node tests](../../backend/tests/lifecycle/test_nodes.py): 9 input/output round-trips, Python exact-type negatives, wrong A/B и malformed JSON. [Wrappers](../../backend/tests/lifecycle/support/nodeContracts.py) используют отдельные Python/JSON schema по существующему подходу Snapshot: native JSON validation, exact checks, без ручной tuple conversion. Owning enum fix: [DomainEffect](../../backend/app/dataModel/lifecycle/evidence/effects.py), [regressions](../../backend/tests/lifecycle/test_effect_enum.py).
- [Engine trace](../../backend/tests/lifecycle/test_write_changes_engine.py): GraphCompiler/DAGExecutor/NodeRunner/MemoryExecutionStore, public-port spies. REJECTED, assembly refusal/no apply, declared apply error, assembly cancellation/no apply независимо проверены координатором. Команда из backend: `.venv/Scripts/python.exe -B -m unittest discover -s tests/lifecycle -t . -q` — **64 PASS, 0.723s**, вне sandbox. Sandbox запуск завис до выполнения тестов и был прерван. Engine diff при проверке пуст.
- Исторический COMMITTED evidence исполнителя: **64 PASS, 0.732s**. Последующая независимая проверка завершена; актуальный итог 11 subcases приведён в разделе локальной приёмки выше. COMMITTED выдаёт spy; это НЕ физическая запись Snapshot и НЕ production commit. Счётчики прогонов не суммировать.
- Layout: [реестр](dag-node-layout-register.md); mapping: [POJO-контракты](dag-write-node-pojo-contracts.md); Lifecycle: [карты](gen-dag-lifecycle-node-contracts.md); Time: [clock](gen-dag-time-local-node-contracts.md), [settings](gen-dag-time-settings-method-contracts.md). Остаток сверяется по actual, существующие owning проверки не реализовывать повторно.

### Статусы gates G0–G6

Точные требования и владельцы — [§3](#3-контрактные-gates-с-точной-областью).

| Gate | Статус |
|---|---|
| G0 | Выполнено для текущего mock-пакета; остальные сценарии отдельно |
| G1 | 9 Lifecycle mock bindings: локальная per-node/static/контрактная приёмка PASS |
| G2 | В плане остаётся OPEN; свежего подтверждения решения по allocations/manifest closure нет |
| G3 | Time settings реализованы; полная проверка соответствия frozen I/O/Error/CALL не закрыта |
| G4 | OPEN для совместного settings+advance: base/effective_at/dependencies/no-op |
| G5 | Mock Lifecycle реализован и локально проверен; остальные aggregate сценарии отдельно OPEN |
| G6 | Общая real integration приёмка codec/handlers/results/H2/C2 не закрыта; spies её не заменяют |

Критерии переноса: ровно один класс каждой ноды и одна регистрация ID, нет import-time registration и app→tests, дочерние вызовы только через CALL, прежний порядок и refusal short-circuit сохранены. Регистрационные модули не исполняют операции. Это перенос уже заданных классов, а не новый lifecycle domain/parent.

Для apply_snapshot разделены две проверки: Snapshot подтверждает актуальную публичную операцию/гарантии по своему owning-плану; координатор проверяет concrete node binding и lossless outcome mapping. Принятый Artifacts/Publication stage1 reader/guard пакет не надо повторно согласовывать, но его приёмка не равна приёмке полного apply. Нижняя карточка «остаток public target» — исторический статус, его нельзя использовать как доказательство актуального отсутствия реализации без сверки владельца.

Source/Pack остаются OUT этого write-среза. Их пооперационная актуализация — в gen-dag-cache-pack-source-families.md; никакого нового ребра в write_changes этим документом не назначается.

## Mock G5 implementation — 2026-11-25

Исполнитель предъявил tests/lifecycle/support/writeChangesContracts.py и две ноды в tests/lifecycle/support/nodes/writeChanges/ с отдельной registration.py. NodeId: engine.write.mock_lifecycle.prepare_changes / engine.write.mock_lifecycle.write_changes, ContractVersion 1. Scope — subject A + Lifecycle AB, порядок sections=(subject,lifecycle), без Time. Production app paths остаются target; app→tests imports запрещены.

Историческое owner evidence: import/AST PASS, 13 unique mock registrations и rejection duplicate, 4 прежних tests.lifecycle.test_write_nodes PASS. Теперь имеются и синхронный test_write_changes_orchestrators.py, и настоящий Engine trace; актуальные результаты и пределы приёмки приведены в верхнем разделе Evidence. Durable apply/full write flow PASS не заявлен.

## Актуальный статус Time — 2026-11-25

- Реализованы 12 нод: prepare_time_section, восемь single leaf настроек, prepare_time_settings_batch, prepare_time_settings_section и prepare_world_time_settings_changes. Файлы трёх новых нод и workflowContracts.py предъявлены исполнителем; owning batch/section API также реализованы по отчёту Time.
- Импорты после переноса исправлены. register_time_nodes() вызывает регистрацию time/timeSettings и успешно регистрирует ровно 12 уникальных NodeId. Это независимо проверенный PASS импортов и локальной регистрации, не production wiring или полная runtime-приёмка.
- Проверка: из backend выполнен импорт register_time_nodes/NodeRegistry, регистрация и чтение registry.ids(); получены все 12 ожидаемых IDs.
- Запуск `.venv/Scripts/python.exe -B -m unittest tests.time.test_settings_leaves` после исправления импортов не завершился за время проверки и был прерван. Итог исполнения неизвестен; ни PASS, ни установленная причина сбоя ему не приписываются. Прежний import failure устранён.
- По отчёту исполнителя parent реализован как ResumablePythonNode с engine CallTarget: single/batch выбор, без section CALL; batch/section leaf E=Never. Это implementation evidence, не независимая проверка всех ветвей. Runtime-тест новых нод с Time fixture не завершился и был прерван; Pyright недоступен по отчёту исполнителя. Runtime/static приёмка OPEN.
- Три Time read-ноды не реализованы и вне текущего write-среза. Семейство целиком не принято.

Остаток этого Time-среза: завершить runtime/static проверку нод, всех owning outcomes и parent CALL/cancellation/error transport. Наличие файлов, локальная регистрация и приёмка исполнения — отдельные статусы. Эта запись имеет приоритет над историческими общими OPEN/Target для указанных двенадцати нод ниже и в связанных планах. Общие prepare_changes/write_changes этим не реализованы и полный write flow не принят.

Уточнение структуры 2026-11-25: для каждого семейства один корневой каталог, допускающий внутренние группы операций. Time settings находятся в nodes/time/timeSettings/, а не в соседнем nodes/timeSettings/. То же правило применяется к Lifecycle/PatchSet/Snapshot/Artifacts/Cache/Pack/Source по таблице единых корней реестра. Одна нода — один .py файл — один класс; registration и POJO отдельно. Группировка папок не меняет CALL/родство или NodeId.

Размещение каждой описанной ноды, её POJO, регистрации и родительских связей: [единый реестр](dag-node-layout-register.md). Реестр различает существующие файлы и целевые пути; размещение не закрывает OPEN контрактов и не означает production wiring.

Concrete node cards и поимённые POJO/связи: [контракты нод записи](dag-write-node-pojo-contracts.md). Первое предъявленное ребро — assemble_patch_set → apply_snapshot в mock_lifecycle_world; concrete mock leaf и локальные bindings уже существуют. Статус каждого нового binding фиксируется отдельно, без общей пометки PROPOSED для реализованных файлов.

## Приоритет работы координатора — решение пользователя 2026-11-24

**Последнее уточнение пользователя, приоритет над прежним широким scope сверок:** ответственность DAG — связывание конкретных POJO входов и выходов нод и согласованная оркестрация этих CALL. Внутреннее устройство доменов, их helpers/storage/transaction/codec и внутренние межкомпонентные контракты не входят в работу DAG-координатора. Владельцы сами отвечают за выполнение своего публичного метода. Координатор запрашивает exact public Input/Output/Error, гарантии метода и статус их готовности, но не проектирует и не принимает внутреннюю реализацию. Старые записи об отдельных внутренних ревью — история, не расширение текущей ответственности.

На каждом ребре проверяются concrete producer Output → concrete consumer Input, mapping полей, сохранение типов/значений/identity по контракту, correlation и передача всех исходов. Если POJO несовместимы, владелец предъявляет публичную контрактную дельту; DAG не компенсирует её доменными вычислениями. Неготовность публичной операции отмечается как статус target соответствующей ноды, без переноса внутреннего backlog домена в план DAG.

Единица работы и отчёта — конкретная нода и её входящий/исходящий контракт. Для каждой ноды фиксируются: имя/NodeId и статус регистрации; семейство/роль; exact named Input с полями и источником каждого поля; exact Output/Error со всеми исходами; публичный owning метод для leaf либо CALL-контракты детей для orchestrator; Output→Input mapping следующего потребителя; конкретный остаток, владелец, evidence. Неназванные wrappers остаются OPEN, не заменяются догадкой или Any.

Статусы вести раздельно: контракт принят; public method реализован; node реализована; binding зарегистрирован; проверки выполнены. Прогресс домена не равен готовности ноды. Локальный PASS не равен закрытому маршруту. Последующее решение пользователя разрешает реализовывать ноды и сводить остаток контрактов в коде; прежний общий запрет зависимой реализации не применяется как blanket gate к этому поручению. Production activation и готовность полного маршрута не следуют автоматически из реализации отдельных нод.

Вход верхнего процесса — готовые typed inputs. Генератор/gameplay и их реализация OUT: новые задания, API и ноды им в рамках этого плана не выдаются. Внутренние доменные методы/transaction/retention helpers не становятся DAG-нодами или их Input-полями. Зависимость домена фиксируется только в привязке к невозможности выполнить конкретный заявленный Output/Error; owner закрывает её в своём плане. Самостоятельные новые domain workstreams из такой зависимости не выводятся.

### Текущая карточка: apply_snapshot

| Поле | Зафиксированная граница |
|---|---|
| Роль | Самостоятельный operation leaf семейства Snapshot; одна публичная операция |
| Вход | Проектный ApplySnapshotInput[S].patch_set:PatchSet[S]; named concrete specialization/registration freeze отдельно OPEN |
| Публичный вызов | await IWorldSnapshotApply[S,T].apply(input.patch_set) → T |
| Выход | Проектный ApplySnapshotOutput[T].value:T; concrete T задаётся принятой composition, не универсальный union всех доменов |
| Входящий producer | Успешный output assemble_patch_set; write_changes переносит exact PatchSet в input.patch_set |
| Исходящий consumer | write_changes возвращает concrete owning результат caller; нода не превращает receipt в committed |
| Отказы/faults | Business outcomes внутри T; SnapshotPublicError, durable SnapshotOperationCancelledError, invocation cancellation/unknown сохраняются раздельно. Exact engine Error mapping OPEN; новый carrier по предположению не создаётся |
| Нельзя помещать в ноду | Claim/transaction/handler dispatch, receipt checks, назначение refs, metadata/CAS, удержания/handoff, rollback/replay |
| Остаток public target | Полный apply ещё должен обеспечивать заявленные outcome/atomic guarantees; принятый admission→claim не равен полному apply |
| Адресная внутренняя зависимость target | Snapshot/Artifacts уточняют scoped held-refs/handoff в owning планах. Это не новая нода, не новый Input и не требование генератора/gameplay |
| Остаток DAG | Concrete Input/Output/NodeContract/NodeId binding и lossless Error mapping, затем проверка одного public call и передачи результата |

Эта карточка фиксирует текущую известную границу, не объявляет OPEN bindings согласованными. Следующий результат координатора — точные node-contract дельты этой карточки и связь assemble output → apply input, а не разбор внутренних алгоритмов Snapshot.

2026-11-21. Составлен по поручению пользователя «Делай план». Статус: план поставки с явными контрактными gates, не общая приёмка новых нод и не начало изменений кода. Отдельные разрешения реализации владельцам не отменяются. Выполненных шагов этим документом не заявлено.

## 1. Результат и границы

Цель — выполнить через типизированные ноды согласованный маршрут write_changes → prepare_changes → assemble_patch_set → apply_snapshot, вернуть owning результат без потери concrete diagnostics и не выполнять зависимые стадии после отказа. Leaf вызывает один публичный метод; родитель вызывает контракты детей через engine. Предметные алгоритмы и storage остаются у доменов.

IN: ready typed inputs, Time advance section, одиночная/batch preparation настроек Time и их section producer, Lifecycle вариант А, typed сборка sections, вызов Snapshot и transport результата. Lifecycle — только synthetic A/B в явно названной фикстуре mock_lifecycle_world. Ветви подключаются по сценарию, не обязательны одновременно. Не вводить общий production union всех доменов ради синтетического теста.

OUT: gameplay/генераторы/NPC, получение ready inputs выше процесса, read_world, Source/Pack/Artifacts новые DAG-ветви, миграции/production wiring, legacy compatibility, Lifecycle вариант Б/overlapping chains, bulk/checkpoint/restart. Cache не требуется вставлять в запись без конкретного принятого producer/consumer. Отсутствие OUT не блокирует этот план. Внутренний terminal replay Snapshot остаётся частью гарантии write, не отдельным read_world.

## 2. Источники и порядок

- Карта и карточки: [общая диаграмма](dag-multidomain-patch-publication-draft.md), её верхний актуальный раздел.
- [Lifecycle ноды](gen-dag-lifecycle-node-contracts.md), [binding/apply](entity-lifecycle-binding-apply-contract.md), [mock result](lifecycle-mock-result-manifest.md), [manifest](patch-set-lifecycle-mock-manifest-roster.md).
- [Time local nodes](gen-dag-time-local-node-contracts.md), [settings methods](gen-dag-time-settings-method-contracts.md), [Time S2–S4](time-domain.md).
- [Snapshot C2](snapshot-receipt-validation-c2.md), [facts/order](snapshot-receipt-facts-diagnostics.md), [H2](interdomain-refusal-transport-h2.md), [Snapshot H2](snapshot-refusal-transport-h2.md).
- Owning ТЗ: docs/tz_world_snapshot.md, docs/tz_entity_lifecycle.md; полный набор Time/PatchSet/engine SoT перед кодом получить из соответствующих owning-планов и прочитать. Этот документ не заменяет их алгоритмы.
- Обязательные правила: ../rules/dag-generator-interface.mdc и ../rules/interdomain-contract-coordination.mdc. Реализация через implement-plan; текущий запрос разрешает составление плана, не снимает GEN-NODE-JOINT-REVIEW.

Порядок исполнения неизменен: подготовить требуемые секции → собрать PatchSet → вызвать Snapshot. Settings single и batch — альтернативные маршруты; несколько команд обрабатывает один публичный Time batch через отдельный leaf. Не вызывать single leaf циклом и не подменять capture промежуточным after. Готовые Lifecycle transitions можно передать section producer без повторного prepare.

Внутри Snapshot: claim/exact replay → expected context/dependency/source binding → все validate → remaining bases → apply каждого handler и немедленная C2 проверка receipt → metadata/CAS/terminal/confirmed commit. DAG не воспроизводит эти стадии. Unknown не трактуется как rollback или разрешение нового apply.

## 3. Контрактные gates с точной областью

| Gate | Решение/артефакт для закрытия | Владелец | Что зависит; что не зависит |
|---|---|---|---|
| G0 | Актуальная инвентаризация code vs target, exact class/module и node registrations; не копировать устаревший engine | DAG, каждый owner | Любая реализация соответствующей ноды; документационная сверка доступна сейчас |
| G1 | Lifecycle 9 registrations: per-node приёмка существующей карты, exact Q/P и runtime target readiness | DAG/Lifecycle | Lifecycle leaf; новые settings контракты не prerequisite |
| G2 | Test allocation 94001–94062,94090–94091 и pair(1,94001): решение пользователя, manifest closure/identity | PatchSet/Snapshot/координатор | Persisted mock round-trip/integration; pure Lifecycle leaf не требует этих IDs |
| G3 | Settings single/batch/section NodeId, named engine I/O, declared errors/cancellation, family/CALL contracts | DAG/Time, пользователь | Settings ноды/parent; не блокирует принятые Time clock/Lifecycle leaf |
| G4 | Settings+advance exact common base/effective_at binding, dependencies, no-op states/retention и history policy | Time/Snapshot через координатора | Совместный apply и settings storage acceptance; pure preparation не требует storage реализации |
| G5 | Named aggregate write/prepare inputs/outputs, correlation, закрытые scenarios/unions, nested refusal transport | DAG/owners, пользователь | Реализация верхних orchestrators; leaf не требует готового parent |
| G6 | Settings native codec/key/version/IDs, handler/refusal/result binding, H2/C2 runtime readiness используемого сценария | Time/PatchSet/Snapshot/Publication | Реальный transactional integration; spies не закрывают этот gate |

Ни один OPEN не заменять Any/dict, fake error, callback в POJO или временным обходом публичной границы. Принятые Time pair(1,20150), no-legacy, Lifecycle D1–D7 и source вариант А не переоткрывать. G2 пока proposed, не автоматически accepted по появлению в таблице.

## 4. Обязательная карта классов и границ

Карта конкретных девяти Lifecycle классов/NodeId/I/O — верхняя таблица gen-dag-lifecycle-node-contracts.md, включена по ссылке без новой копии. Восемь single settings requests/methods/full unions — таблица gen-dag-time-settings-method-contracts.md. Полные concrete имена отсутствующих node-классов и wrappers фиксируются в G3/G5 ДО реализации: эта таблица задаёт обязанности, а не выдаёт неназванные классы за принятый контракт.

| Класс/роль | Допустимые зависимости и эффекты | Приёмка / причина отказа |
|---|---|---|
| Named node Input/Output | Owning request/value; транспортные инварианты, без IO | Exact closed types; FAIL копирование domain полей, открытый union/coercion |
| Lifecycle operation leaf и bindings | Один Lifecycle public pipeline; pure передача request/value | 9 exact registrations, один вызов; FAIL nested kind dispatch или повторная preparation |
| Time clock section leaf | ITimeAdvancePipelineOpenPipeline.prepare_section | Owning output целиком; FAIL Time predicates в ноде |
| 8 settings single leaf | Один закреплённый Time method | Все concrete исходы сохранены; FAIL потеря SettingsInUse/Anchor/Budget |
| Settings batch leaf | Один prepare_batch(PrepareTimeSettingsBatch) | Один вызов; FAIL цикл single public operations или own merge |
| Settings section leaf | Один prepare_section(PrepareTimeSettingsSection) | Success section/refusal без подмены; FAIL сборка native patch в DAG |
| prepare_world_time_settings_changes | CALL single либо batch leaf | Только выбор согласованного маршрута; FAIL локальная календарная логика |
| prepare_changes | CALL требуемых children, declared outputs/context | Возвращает полный typed sections набор либо отказ; FAIL silently skip обязательной секции |
| assemble_patch_set leaf | IPatchSetAssembly.assemble | Передаёт input и owning result; FAIL собственные validation/fingerprint/sorting |
| apply_snapshot leaf | IWorldSnapshotApply.apply | Возвращает exact T/fault по контракту; FAIL второй commit, retry по unknown |
| write_changes | CALL prepare → assemble → apply | Остановка зависимых стадий при отказе; FAIL прямой вызов domain internals |
| NodeContract/NodeRegistry/executor | Existing engine contract admission/CALL | Exact contract identity и output проверка; FAIL новый executor или direct child.execute |
| Owning pipelines/codec/handlers/service | Только принятые owning зависимости | Алгоритмы/IO проверяются в owning delivery; FAIL скрытые foreign public calls |

Для каждого нового concrete класса в implementation diff дополняется exact строка с module, responsibility, dependencies/effects, проверкой и причиной отказа. Отсутствующая строка блокирует приёмку этого класса, не компенсируется успешными тестами.

Lifecycle NodeContract[I,O,Never]: version 1, reads/calls/error_types пустые, остальные параметры — по принятой карте. Не переносить E=Never автоматически на Snapshot/settings: их error transport закрывает соответствующий gate. Owning business refusals остаются значениями; infrastructure/cancellation не превращаются в success/refusal без принятого mapping.

## 5. Шаги реализации и завершение каждого шага

### Обязательная граница оркестрации — поправка архитектурной сверки

Этот подраздел уточняет §4 и обязателен для N0–N5. Нода не получает предметную ответственность только потому, что проверка короткая или её удобно выполнить до CALL. Правило одного public call у leaf необходимо, но недостаточно: вложенная цепочка owning pipeline также проверяется на скрытую оркестрацию и foreign calls.

#### Разрешённые CALL и источники входов

| Caller | Разрешённый child / public target | Источник Input и использование Output | Запрещённый перенос логики |
|---|---|---|---|
| write_changes | prepare_changes → assemble_patch_set → apply_snapshot | Ready input/context → preparation; successful sections/context → assembly input; successful PatchSet → apply input; owning итог → caller | Не выбирает settings single/batch или Lifecycle transition route; не вызывает domain services, не разбирает sections/receipts |
| prepare_changes | prepare_time_section, prepare_world_time_settings_changes, settings section leaf, Lifecycle preparation/section leaf в выбранном сценарии | Typed входы и outputs передаются по заранее объявленным связям; settings prepared → section.change; Lifecycle prepared → section.changes | Не диспетчеризует восемь settings операций, не выполняет batch, не строит native patches, не решает validity/coverage/dependencies |
| prepare_world_time_settings_changes | Один concrete single leaf либо один batch leaf | Одна команда → leaf её объявленного concrete типа; несколько → один PrepareTimeSettingsBatch; success/refusal возвращается prepare_changes | Не вызывает settings section leaf/assembler/Snapshot; не сравнивает base, не вычисляет indices, budget, before/after/effective_at |
| Любой preparation/section leaf | Только закреплённый публичный owning method | input.request → method argument; полный owning result → output.value | Не вызывает другие ноды; не собирает request из hidden reads; не создаёт prepared/section вместо owner |
| assemble_patch_set | Только IPatchSetAssembly.assemble | Переданный PatchSetAssemblyInput → owning PatchSet/refusal | Не вызывает preparation или apply; не реализует проверки/codec/fingerprint |
| apply_snapshot | Только IWorldSnapshotApply.apply | Переданный PatchSet → exact owning result либо согласованный fault | Не вызывает handlers, не делает receipt validation/CAS/replay/rollback/commit самостоятельно |

Сценарий prepare_changes должен быть закрытым типизированным контрактом G5. Наличие ветвей задаётся его declared input, а не анализом предметного payload. Запрещены обнаружение новых доменов по содержимому объекта, plugin discovery во время исполнения, вложенный kind dispatch и универсальный execute(command). Допустимый выбор concrete single settings leaf находится только в settings orchestrator, а Lifecycle A/B binding фиксируется composition. Parent не воспроизводит внутренний маршрут child.

#### Сбор результатов не равен сборке PatchSet

prepare_changes сохраняет successful native sections в объявленные slots/коллекцию исходного сценария и возвращает их. Он может проверить завершение требуемых CALL по engine-контракту; это не проверка предметной полноты publication. Порядок переноса определяется frozen G5 mapping, не сортировкой по содержимому. Нельзя удалять no-op, дубли, пустые или «неподходящие» секции, сливать patches, вычислять SectionDependency или корректировать evidence.

write_changes только связывает этот результат с полями принятого PatchSetAssemblyInput. Создание транспортной оболочки разрешено; вычисление новых доменных значений — нет. Совместимость/уникальность секций, native admission и зависимости проверяет публичная операция PatchSet в пределах собственного контракта. Правила Time/Lifecycle не переносятся даже в assembler. После assembly результат PatchSet передаётся apply без исправлений.

#### Точный transport исходов

G3/G5 должны предъявить для каждого CALL named Input/Output/Error с модулем, полями, closed union, источником каждого поля, invocation correlation и явным mapping каждого owning исхода. До freeze это OPEN, не разрешение добавить Any/dict, строковый reason или общий synthetic domain refusal.

| Исход дочернего CALL | Обязанность родителя |
|---|---|
| Owning success | Передать payload следующему declared потребителю без пересоздания предметного результата |
| Owning refusal/conflict/unavailable, если допускается контрактом | Сохранить concrete payload, diagnostics/paths/order и корреляцию; не вызывать зависимый следующий этап |
| Structural input/output contract failure | Следовать engine failure transport; не подменять доменным отказом |
| Owning infrastructure fault | Только принятый lossless error mapping; без blanket catch/fallback |
| Cancellation / unknown outcome | Сохранить принятый исход; не выдавать rollback/committed и не запускать повторный apply |

Общий отказ подготовки не создаётся путём объединения diagnostics разных доменов без принятого aggregate-контракта. Parent не интерпретирует коды, не меняет категорию и не сокращает reason. Остановка зависимых стадий обязательна; политика продолжения независимых ветвей и порядок их отказов фиксируются в G5, не выдумываются реализацией.

#### Приёмка каждой ноды

Для каждой строки concrete node roster предъявить: (1) allowed CALL/public target; (2) exact Input→argument и result→Output/Error mapping; (3) список фактических imports/dependencies и nested calls; (4) источник порядка; (5) negative trace, доказывающий отсутствие следующей зависимой стадии при отказе. Code review ищет доменные predicates, работу с storage/codec, ручные patch/header/dependency constructions и копирование child dispatch. Наличие любого из них в ноде — FAIL, даже при успешных тестах.

Node-тесты используют заданные owning результаты и проверяют передачу/число вызовов/trace. Пример A,B,A,C→indices(1,3) вычисляется в Time-тесте; node-тест получает готовый SettingsBatchInputMismatch и проверяет неизменность indices, не воспроизводит алгоритм. Аналогично no-op/history/retention/coverage проверяются владельцами и сквозной интеграцией, не становятся implementation predicates ноды.

### N0. Preflight и freeze

- Сверить текущие files/registrations: implemented Cache — пример одной operation boundary, legacy engine не SoT новой архитектуры.
- Сопоставить каждую строку карт с actual public signature и полным nested trace; зафиксировать existing/target/missing.
- Закрыть только gates выбранного следующего шага, предъявить конкретные node cards пользователю по GEN-NODE-JOINT-REVIEW. Не объявлять весь план PASS при отсутствующих G3/G5.
- Зафиксировать actual пути implementation/test modules до создания файлов. Не создавать параллельные каталоги на основе guessed layout.

DoD: per-node контрактная таблица и выбранный ограниченный scope приняты; изменения только документов до этого момента.

### N1. Leaf подготовки Lifecycle и Time clock

После G0/G1 и готовности соответствующего owning public method реализовать thin leaf/binding и reuse Input.request/Output.value. Девять Lifecycle mock node-классов размещаются по одному в файле в backend/tests/lifecycle/support/nodes/lifecycle/, регистрация отдельно в registration.py этой папки; POJO остаются в backend/tests/lifecycle/support/nodeContracts.py. Точные пути заданы реестром. Existing nodeBindings.py — исходное размещение для переноса, не целевой общий implementation файл. Существующие классы переносить без дублирования реализации и изменения NodeId.

Проверки: A/B mismatch, open generic/foreign subtype, duplicate NodeId, contract identity; exact success и все owning refusal; call count=1, no writes, неверный output остановлен engine. Проверить static Never и runtime exception отдельно. DoD: per-node diff/acceptance и typed wiring, не только созданные файлы. G2/G4 не prerequisite pure leaf.

### N2. Leaf настроек Time

После G3 и готовности owning APIs реализовать 8 single leaf, batch leaf и section leaf по одному публичному вызову. Последовательный batch алгоритм реализует Time в своём плане, здесь его не повторять. Batch success PreparedTimeSettingsChange неизменно передать section request.change вместе с общим operation_id/expected_world.

Проверки: все конкретные single outcomes; batch base mismatch A,B,A,C → indices(1,3), отказ execution сохраняет исходный command_index/reason; никаких вызовов producer после отказа. Domain budget/command semantics тестируются Time; node тест проверяет передачу и отсутствие повторного вызова. No-op не удаляется DAG. DoD: все I/O и errors соответствуют frozen G3, пер-нода приёмка.

### N3. Leaf сборки и применения

Связать assemble_patch_set с public assembler, apply_snapshot — с public Snapshot. На уровне CALL допускаются contract spies для проверки передачи, явно без объявления transactional evidence. Реальная интеграция требует G2/G6 для выбранного scenario.

Проверки: входные sections не фильтруются/сортируются, section.domain_evidence сохраняется; assembly refusal не запускает apply; exact result T, fault/unknown/cancel не стираются. Replay/storage тесты не имитировать fake committed ответом. DoD: per-node accepted mapping и distinct результаты contract-only vs real integration.

### N4. Оркестраторы снизу вверх

После G5 и готовности выбранных leaf: prepare_world_time_settings_changes → prepare_changes → write_changes. Это порядок поставки классов, не новый runtime порядок. Runtime остаётся prepare → assemble → apply. Parent CALL использует engine contract, не execute ребёнка.

Settings parent: single→один single leaf; multiple→один batch leaf. prepare_changes вызывает section producer только на success. Lifecycle ready transitions могут миновать pure prepare, но не section producer. Aggregate carries exact owning refusal с корреляцией исходного вызова; schema/mapping должны быть frozen в G5, не runtime string dispatch. Независимую параллельность не добавлять без принятого порядка.

Проверки: recorded CALL trace для каждого сценария; отказ на каждой границе запрещает все зависимые CALL; ни missing section, ни частичный batch не публикуются. DoD: accepted trace + actual nested calls audit без доменных вычислений в parents.

### N5. Сквозная приёмка выбранных сценариев

После готовности реальных участников соответствующего сценария:

1. mock_lifecycle_world: synthetic A/B, 100 независимых transitions; отдельно Replacement с множеством участников; mixed и all-equal retry, evidence mapping, wrong payload при valid hash.
2. Time clock сценарий по существующему IC-1.
3. Settings single, ordered batch и no-op; совместный settings+advance только после G4/G6. Это отдельный scenario binding, не молчаливое расширение Lifecycle mock или Time root.

Проверить actual manifest merge/closure/round-trip, local→composition refusal preservation, C2 immediate check до следующего handler, rollback/CAS/unknown/exact terminal replay без повторного apply. Spy tests N1–N4 не заменяют эти проверки. Runtime faults не требуют legacy compatibility или production producers.

DoD: scope каждого PASS указан, пройдены обязательные checks репозитория и тесты затронутых границ; полный граф не объявляется готовым при исключённой IN-ветви. Не запускать backend, не коммитить/пушить в рамках этого плана.

## 6. Данные, no-op и identities

Готовые Lifecycle результаты живут в typed outputs/коллекции текущего вызова DAG до section producer; service accumulator/staging DB для их временного хранения не вводится. Один native patch/историческая операция на переход, Replacement не дробится. Section evidence переносится целиком с исходными индексами.

Settings batch base: эталон commands[0].base после structural admission; сравнивается весь operation_id/capture/clock/budget, несовпадения i>=1 собираются upfront. Это Time-owned predicate, не доказательство принятого persisted state. No-op: changed=(), new settings version отсутствует; history=() предложено Time, exact states/retention на Snapshot сверке G4. Не подменять states пустым tuple по догадке.

Mock composition classes — tests/lifecycle/support/snapshotContracts.py; subject diagnostic POJO — domainSections.py, поведение — subjectMock.py. Local MockLifecycleSectionRefused и MockSubjectSectionRefused проверяются registry и переносятся в MockSectionRefused с сохранением types/paths/order. Runtime-only carriers/node wrappers не получают wire IDs без serialization consumer. Перед implementation проверить, не изменился ли owning freeze.

## 7. Матрица обязательной приёмки

| Критерий | Где проверяется | Текущий статус |
|---|---|---|
| Три запрета DAG, direct caller/nested trace | §§2,4; N0/N4 | Предписаны; actual evidence после кода |
| Ответственность каждого concrete класса | §4 и per-node owning карты | 13 mock-нод: scoped PASS; G3 и остальные aggregate сценарии отдельно OPEN |
| Input/Output/Error, POJO ownership без дубликатов | §§3–4, owning tables | Mock transport и заявленная outcome/static приёмка PASS; Time и production/mixed aggregate bindings OPEN |
| Неизменный порядок/эффекты | §2, N4/N5 | Основной порядок принят; settings dependencies G4 OPEN |
| CRUD данных/настроек и междоменные зависимости | §1, G4/G6 и owning ТЗ | План покрывает подготовку/запись; не заявляет полный CRUD доменов |
| Контрактная валидация и failure transport | §4, N1–N5 | Mock Lifecycle runtime evidence есть (см. верхнюю сводку); полная матрица и остальные сценарии OPEN |
| Приёмка master+coordinator до кода новых нод | N0, G1/G3/G5 | По конкретной ноде, не автоматически из этого плана |

Общая реализационная приёмка OPEN. Закрытие одного gate снимает ограничение только с зависимых шагов. Актуальные статусы и следующий порядок указаны в верхней сводке N0–N5; повторно создавать реализованные ноды или объявлять production готовность по mock evidence нельзя.
