# Time — owning architectural proposal

## Retention dependency compatibility — 2026-12-09

Impact ограничен `backend/tests/time/publicApplyFixture.py`: общая Snapshot/Artifacts
composition должна соответствовать уточнённым port/constructor checks после их
приёмки. Owner fixture — Time; типизация и реальный public apply regression входят
в C6 [owning retention delivery](artifacts-public-staging-dag.md#обязательная-совместимость-consumers-и-доказательства).
Ослаблять production graph checks ради doubles нельзя. Семантическая правка Time
runtime этим trace не выявлена и не поручена; существующий Time scoped PASS не
переоткрывается, N5 не закрывается. Producer/provenance G1 и code-go остаются отдельно.

**Actual Time integration, 2026-12-07:** owning trace предъявлен в чате исполнителя
до runtime-правок. Добавлены `results/commit.py` (relation issues/state faults),
`results/refusal.py` (concrete carrier), `storage/append.py` (H4 request/results);
existing `storage/read.py` сохраняет H3 source. После фактического отказа создания
каталога пользователь разрешил доступ; `application/time/integration` и `storage`
созданы. Реализованы TimeSectionHandler, TimeRefusalValidator, required
TimeAcceptedStateReader и typed ports. SqliteTimeStateReader различает decode и
identity faults в owning sites; strict JSON отвергает duplicates/non-finite.
TimePayloads перенесён из query adapter в statePort без второго определения.
Reader не разрешает Snapshot ancestry и не открывает scope; handler не управляет
transaction, codec и allocation. Snapshot runtime и logging не менялись.

Evidence из backend: `.venv/Scripts/python.exe -B -m unittest
tests.time.test_snapshot_handler tests.time.test_accepted_state_reader
tests.time.test_commit_contracts -v` — 11 PASS (real SQLite/borrowed scopes);
`tests.time.test_snapshot_read_source` отдельно — 4 PASS. Explicit Pyright
integration/storage, sqlite/timeStateReader и четырёх новых model-файлов — 0 errors.
`tests.time.test_integration_typing` — 1 PASS: positive port types и ровно четыре
ожидаемых negative diagnostics (file/line/rule), без принятия постороннего failure.
Проверены exact initial Q, inherited ref != head, missing/corrupt/foreign payload,
unsupported ref/key aggregation, closed scope, no-write validation, mixed refusal
и четыре refusal-contract violations. General test_time_core запуск был остановлен
без вывода; PASS ему не присваивается. Concrete writer/history codec/DDL, closed
Time result composition и совместный public apply/replay ещё OPEN; component tests
не заменяют их evidence. §44.1 codec/history diagnostics/FK ordering не приняты;
конкретный пакет предложен в чате исполнителя для координатора. Independent
acceptance не выполнена.

**Продолжение 2026-12-08:** координатор подтвердил accepted placement
`app/composition/snapshotTime/{contracts.py,binding.py}`. Реализованы closed
TimeSnapshotApplyResult, named TimePatchSet для actual PatchSetCodec, узкий
TimeSnapshotBinding(publication_binding) и отдельный composition manifest с
принятыми IDs31007/31139/31140/20150. Общий Engine union не вводился. Typed
owning fixture `tests/time/publicApplyFixture.py` соединяет actual Snapshot service,
Time handler, SQLite operation/terminal и Artifact adapters с одним Time binding;
test-only budgets явно заданы в fixture, production default не назначен.
`tests.time.test_public_apply -v` — 2 PASS: public apply сохраняет Time conflict,
reopen replay восстанавливает exact concrete operands без payload read; required
missing остаётся infrastructure fault без terminal refusal. Component writer
в этой проверке запрещён (ForbiddenWrite), успешный commit не симулируется.
Explicit Pyright composition/fixture/integration/storage/sqlite reader — 0 errors.
Snapshot owner подтвердил deferred FK direction и actual COMMIT failure→unknown;
координатор предъявил пользователю final history codec/fault/FK пакет. Новые
history/DDL дельты ждут этого решения; positive public advance/commit, writer
atomicity/cancel/unknown и independent acceptance не закрыты.

**Навигационный граф разработки:** [WORLD-PLAN-GRAPH-1](./world-generation-plan-dependency-graph.md) показывает межплановые зависимости Time, Snapshot, DAG, Physics и Spatial. Нормативные Time contracts, статусы этапов и пользовательская приёмка принадлежат этому owning-плану; граф не является runtime causal DAG и не подменяет Time freeze.

Исторический статус документальной итерации до разрешения разработки: SPECIFICATION CANDIDATE / USER REVIEW PENDING (§§29–35); accepted freeze и внешние integration gates не закрыты. Не CODE-READY, не пользовательская приёмка всего proposal. Только документы; production POJO, DDL, DAG nodes, publication и cutover запрещены текущим scope.

## Действующая граница Time и публичного управления записями (2026-11-09)

### Активные вопросы и порядок работы (2026-11-18)

По прямому поручению пользователя вопросы зафиксированы и взяты в контрактную проработку. Это не разрешение реализации/T5. Последние решения этого раздела имеют приоритет над историческими OPEN и предложениями ниже. Чужие owning-планы/код не изменяются; точные чужие контракты подтверждаются владельцами. Приёмка дизайна, реализация и тестовое evidence учитываются отдельно.

| ID | Статус / владелец | Работа и критерий закрытия |
|---|---|---|
| TIME-Q1 VERIFIED-READ | В РАБОТЕ — Artifacts/Publication, Time как consumer | Получить exact public class/path/method/Input/Output/Error, authority/protection и лимит; результат связывает exact ref с verified bytes. Проверить reuse до нового DTO. Нет прямого Time→Artifacts/Snapshot вызова. Storage read_verified сам по себе не закрывает public contract. Закрытие: owning ответ, согласованный контракт и Time decode mapping; runtime evidence отдельно. |
| TIME-Q2 REGISTER-AFTER-STAGE | OPEN — Publication/Artifacts | Зафиксировать новый ref-based registration input, связь с start identity и preparation lease/fence, exact holds, sealed→READY и replay/cleanup. Направление уже принято, signatures/hold protocol ещё нет. Stage success не означает READY. Закрытие: owning exact contract без storage знаний в Time, без второго ledger и без скрытого foreign pipeline. |
| TIME-Q3 ENCODING | В РАБОТЕ — Time | Завершить canonical dependency closure/IDs и exact encode/decode, проверить named DAG output reuse и связь decoded identity с binding. Key/version/BLOB/no-envelope уже приняты. Q1 определяет read input, Q2 — registration consumer. Независимый manifest inventory продолжается без ожидания всей интеграции. Закрытие: reviewable format/manifest и сигнатуры; round-trip после разрешения реализации. |
| TIME-Q4 WORLD-PREPARATION | OPEN — World | Exact public метод выдаёт existing PreparedInitialSettings без Time validator call; Time получает его через DAG и выполняет semantic/selected zero validation. Не создавать InitialSettingsCandidate. Закрытие: owning method/Input/Output/Error и disposition существующего прямого вызова; отдельные settings CRUD не заменять prepare. |
| TIME-Q5 RUNTIME-INTEGRATION | OPEN — общая запись/Time/Snapshot | Локальный prepare_section принят ниже. Остаток: общая operation identity/coherent capture, production union, registry/codec binding и актуальная Snapshot apply boundary. Не переоткрывать локальный контракт и не блокировать этими интеграциями ядро PatchSet. Закрытие: exact producer→assembler→consumer mapping и отдельная приёмка интеграции. |

Порядок контрактной работы: сначала Q1, затем связанные Q2/Q3; независимый Q3 inventory допустим параллельно ожиданию ответа. После этого Q4 и Q5 по их owning границам. Не назначать DAG NodeId и не менять write_changes→prepare_changes→assemble_patch_set→apply_snapshot. Принятые решения не выдавать повторно за вопросы пользователю.

**TIME-Q1 — получен owning ответ Artifacts, 2026-11-19; CONTRACT PROPOSED, НЕ CLOSED.** Чат Artifacts 01a1ea09-2ab4-7f71-9d96-7a29d70269d7 подтвердил reuse уже proposed общего `application/artifacts/read/artifactReadOpenPipeline.py::ArtifactReadOpenPipeline.read_verified(request:ArtifactReadInput)->ArtifactReadOutput`; interface — `application/artifacts/contracts/artifactReadOpenPipeline.py::IArtifactReadOpenPipeline`; DTO — `dataModel/artifacts/read/read.py`. Proposed input: ref:ArtifactRef, holder:ArtifactHolderRef, max_bytes:positive StrictInt. Output: request:ArtifactReadInput, payload:bytes. Отдельный VerifiedInitialStateBytes не нужен. Для initial чтения ref берётся из accepted binding, holder — planned PublicationHolder(binding.publication). Reader проверяет exact durable hold/seal/catalog и bounded hash/size под защитой до завершения IO, без Time decode/repair/latest. Cancellation требует drain до выхода из защиты. После чтения owned bytes доступны pure decode без нового storage read.

Остатки Q1 по ответу владельца: (a) Publication подтверждает lifetime/release exact publication hold для текущей и старой Q и внутреннюю допустимую проверку durable связи без foreign public calls; (b) owning mapping отсутствующего обязательного artifact/hold принятой Q в infrastructure error — не default/«clock отсутствует» и не классификация в DAG; (c) trusted верхний лимит/configuration и завершённый budget error с effective_limit. Proposed expected reader reasons: UNSUPPORTED_FORMAT, BUDGET_EXCEEDED, NOT_FOUND, UNSEALED, HOLD_MISSING, NOT_AUTHORIZED; полный Error freeze ещё не принят. Effective limit предложен как min(request.max_bytes, trusted_limit), численное значение не назначено. Reader DTO/PublicationHolder — planned, не готовый runtime port. Следующий адресный prerequisite — Publication authority/lifetime; запроса другим владельцам в этом проходе не отправлялось. Ответ не закрывает Q2 и не разрешает Time вызывать Snapshot/Artifacts.

#### Принятый локальный prepare_section

#### IC-1: Time handler и borrowed storage — пакет PROPOSED, 2026-11-20

**Review follow-up 2026-11-25:** оставшийся P2 исправлен локально и требует повторной независимой проверки. Native patch/section wrap admission сохраняет structural ValidationError и дополнительно проверяет каждый доступный typed operand независимо; operation equality пропускается только при невалидном operand. Internal changes/admission.py читает поле через FieldRef/bind_field и TypeAdapter исходной аннотации; не меняет shared Patch POJO. JSON-only восстановление immutable collections сохраняет JSON arrays после wrap materialization, Python strictness не ослабляется. Regression покрывает invalid proposal.operation_id одновременно с ordinal/version и negative ordinal одновременно с version/operation в Python/JSON. 8 targeted tests PASS; full suite/handler/storage/batch этим не закрыты.

**Review fixes 2026-11-22, локальный native producer/codec:** замечания P2 независимого review исправлены: TimeAdvancePatch агрегирует header violations с concrete paths; TimeAdvanceSection проверяет header отдельным field validator, поэтому отказ patches не скрывает независимые section-header issues. Для ordinal/artifacts добавлены owning admission codes INVALID_ORDINAL/ARTIFACTS_FORBIDDEN (без canonical IDs; наружу остаётся existing ValidationError mapping, не новый refusal transport). TimeSectionCodec constructor требует supported_versions ровно {TIME_ADVANCE_SECTION_FORMAT}. Regression воспроизводит три patch нарушения вместе с section version через construction/model_validate/model_validate_json и проверяет rejection codec bindings {2}/{1,2}. Targeted unittest: 8 PASS. Это исправление двух findings, не полная отрицательная матрица, не H2/H3/handler или production acceptance.

Поручение координатора: завершить Time-часть на готовых входах перед последующей сверкой Snapshot. Этот раздел — предложения для приёмки координатором и пользователем, НЕ CODE-GO и не закрытие IC-1. Принятые prepare_section/native shape/C1/manifest/шесть IDs не переоткрываются. Источник порядка — [реестр, сверка на готовых входах](interdomain-contract-register.md): write_changes → prepare_changes → assemble_patch_set → apply_snapshot. Происхождение operation/base/параметров и production union вынесены в [отдельный TODO](multidomain-write-input-preparation-todo.md). prepare_advance не обязательная стадия записи. Ниже пути относительно backend/app.

##### H1. Публичная граница и роли

**Разделение ответственности IC-1 — зафиксировано по поручению пользователя 2026-11-20.** Конкретные предложения H1–H6 остаются PROPOSED до координаторской и пользовательской приёмки; это распределение работ не даёт разрешения на код.

| Владелец | Что обязан довести до результата | Критерий завершения |
|---|---|---|
| Time — контрактная работа сейчас | Завершить handler validate/apply, concrete semantic diagnostics и infrastructure faults, exact read/append API, borrowed-scope lifetime и receipt provenance; предъявить координатору H2-CARRIER/H3-SOURCE и отразить согласованные решения в owning-плане | Полные совместимые Input/Output/Error и nested trace без foreign calls/фиктивных field paths; приёмка координатором и пользователем. Отправка пакета сама по себе не закрывает Time-часть |
| Time — реализация после отдельного разрешения | Реализовать принятый producer/native models, Time codec/manifest, handler и Time-owned SQL read/append/history в supplied transaction; проверить точность, валидацию, assigned refs, отсутствие ложного success при IO/cancellation | Фактические проверки из H6, полный manifest/round-trip и domain storage evidence; без собственного commit, rollback, replay-loop или публикации world clock |
| Междоменная координация — две границы выполнения | Получить owning решение по H2-CARRIER: перенос concrete relation diagnostics через общий refusal contract; по H3-SOURCE: проверенное соответствие exact publication фактическому Time source, включая inheritance/headless source, в borrowed scope | Названы owner, точный typed contract и mapping в Time; Time не назначает foreign context fields/union и не обходит gap прямым Snapshot read. Это вопросы исполнения при готовой базе, не происхождение caller inputs |
| Общая интеграция после согласования | Подключить contract+handler+codec с exact identity; передать готовую section через assembly в Snapshot; обеспечить C2 receipt checks, transaction lifecycle, общий commit/rollback/replay и сквозную атомарность | Проверен весь маршрут без изменения порядка, доменной логики в DAG и потери Time diagnostics; Time rows принимаются или откатываются вместе с остальными effects |

Форма native patch, разделение codec/handler, manifest shape и шесть IDs уже приняты; повторного выбора не требуют. Подготовка operation/base/параметров и production union — отдельный TODO, не блокер локальной контрактной работы. Координатор сначала проверяет и закрывает Time-пакет; дальнейшее согласование со Snapshot ведёт он в установленном пользователем порядке. Time самостоятельно Snapshot не опрашивает. Общая runtime readiness и code-go остаются отдельными решениями.

Existing DomainSectionHandler в application/patch/contracts/sectionHandler.py задаёт interface. Proposed concrete application/time/integration/snapshotHandler.py::TimeSectionHandler(DomainSectionHandler[TimeAdvanceSection]): property contract:SectionContract[TimeAdvanceSection]; async validate(section:TimeAdvanceSection, context:SnapshotValidationContext)->SectionAccepted|SectionRefused; async apply(section:TimeAdvanceSection, context:SnapshotApplyContext)->SectionApplyReceipt|SectionRefused. Exact тот же contract instance у handler/codec/registry. Именованные Input уже section + Snapshot-owned context; новый зеркальный HandlerInput не нужен. Handler — transaction participant, НЕ открытый pipeline и НЕ запускает чужие публичные операции. Snapshot dispatch через зарегистрированный handler предусмотрен самим dag-generator-interface.mdc (целевой lifecycle); это не право Time вызывать Snapshot, Artifacts или World. DAG напрямую вызывает публичные prepare_section/assembly/apply; внутренние storage helper-вызовы одной атомарной операции не становятся DAG-стадиями.

| Класс/группа | Роль, допустимые зависимости и эффекты | Проверяемая приёмка / признак отказа |
|---|---|---|
| Existing TimeAdvancePipelineOpenPipeline / ITimeAdvancePipelineOpenPipeline; planned PrepareTimeAdvanceSection, TimeAdvancePatch, TimeAdvanceSection, TimeSectionContextMismatch/TimeSectionFieldIssue | Принятый pure producer supplied proposal; только Time/shared POJO и validation helpers | Ровно одна native section, полный набор context issues; отказ при IO, повторном advance или выборе чужой операции |
| TimeSectionHandler | Проверка supplied context + принятого Time state, append и сбор receipt; DI contract, Time-owned reader/binding; без codec/transaction owner | validate без записей; apply только borrowed scope; отказ при foreign public call, commit, открытии собственного scope, fallback clock |
| Proposed ITimeAcceptedStateReader / TimeAcceptedStateReader, ITimeCommitBinding / TimeCommitBinding, IBoundTimeStateWriter / BoundTimeStateWriter | Внутренние Time-порты и concrete application/time/storage/statePort.py; reader зависит от Time storage adapter, binding от scoped adapter factory, writer от уже связанного adapter | exact Q/source/assigned targets, scope не выходит за вызов; отказ при latest lookup, самостоятельной транзакции, exposed SQL/connection в DAG |
| Existing SqliteTimeStateReader, TimePublicationRow, TimeSnapshotRow, ScopedSqliteAccess | db/repositories/sqlite/timeStateReader.py, db/models/timeStates.py: чтение Time rows под supplied scope; mapping строк в existing Time state POJO | Точный ref и decode; нынешнее None для unsupported version НЕ подходит новой commit boundary; не считать current reader готовым binding |
| Proposed db/repositories/sqlite/time/stateStore.py::SqliteTimeStateStore | Реализация Time read/append/history за портом, только Time-owned SQL и scoped access; layout требует отдельного implementation slice | Все записи в одной supplied transaction, проверка affected rows/identity; отказ при foreign SQL, commit/retry-loop или silent upsert |
| Existing SnapshotValidationContext, SnapshotApplyContext, CommitReadScope, CommitScope | Borrowed capability и назначенные Snapshot targets; не persisted POJO, не копируются в Time dataModel | assert_active перед доступом; scope/task/database проверяет adapter; нельзя сериализовать или сохранять capability |
| Existing TimeCapture, TimeClockState, StoredTimeState, PublicationTimeState, TimeAdvanceProposal; planned append/read records ниже | Immutable данные/инварианты; без IO, маршрутизации и allocation | Строгая revalidation; отказ при дублировании полей существующих моделей в mirror POJO |
| Proposed TimeCommitRelationIssue/TimeCommitFault и enums; TimeCommitInfrastructureError | Typed диагностика отношений и execution fault; никаких фиктивных field paths | Полный context, stable codes, aggregation; отказ при corruption как SectionRefused или маскировке cancellation |
| Existing SectionContract, SectionRegistry, SectionCodec; planned TimeSectionCodec | C1 composition/representation, не предметное применение | Same instance, шесть IDs, native decode; отдельный codec не внедряется в handler |
| Existing SectionAccepted/SectionRefused/SectionApplyReceipt, SectionStateRetention/SectionHistoryRetention, refs | Shared result/retention records; Snapshot owning C2 checks | Не подменяют commit proof; current refusal carrier gap H2 остаётся OPEN |

##### H2. Admission, semantic refusal и faults

Admission остаётся existing strict POJO/Pydantic ValidationError и C1 binding TypeError/ValueError; canonical representation — CanonicalEncodingError. Structural/native инварианты проверяются до handler algorithm. Zero/negative interval не допускаются existing TimeInterval/TimeAdvanceProposal: нет zero-ветки, no-op receipt и повторного вычисления duration/overflow. Принятые producer field codes остаются без изменения; следующие relation issues относятся к проверке исполнения на supplied Snapshot context, не заменяют producer errors.

PROPOSED dataModel/time/results/commit.py::TimeCommitIssueCode(StrEnum) и TimeCommitRelationIssue(TimeRecord): code:TimeCommitIssueCode, request:PrepareTimeAdvanceSection, observed:TimePoint|None. request переиспользует существующую planned модель (proposal, operation_id, expected_world), не новый mirror context. observed обязателен только для STATE_MISMATCH, для остальных кодов строго None. Это типизированная ошибка отношения, не FieldPathError; path отсутствует намеренно. Ниже перечислены проверяемые operands, а не выдуманные paths чужого carrier.

| Код | Отношение / категория |
|---|---|
| time.commit.operation_mismatch | proposal.operation_id против context.operation_id; REJECTED |
| time.commit.publication_mismatch | proposal.base.publication против context.expected_world, полное equality; CONFLICT |
| time.commit.timeline_mismatch | proposal.base.point.timeline_id против context.expected_world.active_timeline_id; CONFLICT |
| time.commit.state_mismatch | proposal.base.point против фактически прочитанного observed в exact expected_world; CONFLICT |

Один collector ValidatorAggregationHelper((TimeCommitRelationIssue,)) на validation stage, стабильный порядок operation → publication → timeline → state. Сначала все три дешёвые независимые проверки. State read допускается только после согласованности publication/timeline и admission started world; при их нарушении state comparison зависим и пропускается. При одном operation mismatch независимое exact-state сравнение допустимо. Если есть REJECTED issue, итоговая категория REJECTED, иначе CONFLICT; все найденные relation issues сохраняются. Нельзя читать latest, чтобы создать observed publication: stale current head проверяет Snapshot, Time сравнивает только supplied/защищённую базу. TimeStateUnavailable для обычного query не используется как отказ от отсутствующего обязательного committed state.

**OPEN H2-CARRIER (вопрос координатору):** existing dataModel/patch/results/sectionResult.py::SectionRefused.diagnostics принимает только tuple[FieldPathError,...]. TimeCommitRelationIssue туда несовместим. Existing SnapshotApplyRelationIssue принадлежит Snapshot admission и не содержит Time operands; использовать его как Time clock diagnostic нельзя. Требуется owning решение общего carrier о переносе concrete domain relation issues без потери типа/данных. Подтвердить такой transport перед реализацией handler; Time не меняет foreign union, не создаёт второй SectionRefused, не подставляет фиктивный path и не превращает штатный конфликт в исключение для обхода. Пока решения нет, return mapping semantic issues → SectionRefused OPEN, вся Time handler boundary не PASS.

PROPOSED dataModel/time/results/commit.py::TimeCommitFaultCode(StrEnum), TimeCommitFault(TimeRecord): code:TimeCommitFaultCode, publication:WorldPublicationRef, state_ref:SectionStateRef|None, target:WorldSnapshotRef|None. Для REQUIRED_STATE_MISSING/STORED_STATE_CORRUPT/SOURCE_BINDING_MISMATCH/UNSUPPORTED_STATE_VERSION state_ref равен разрешённому source ref либо None для publication-bound source, target=None. Для TARGET_COLLISION/APPEND_PROVENANCE_MISMATCH target обязателен, state_ref равен ожидаемому assigned state ref. Это диагностика внутреннего хранилища, не mirror state и не semantic result. Codes: time.commit.required_state_missing, time.commit.stored_state_corrupt, time.commit.source_binding_mismatch, time.commit.unsupported_state_version, time.commit.target_collision, time.commit.append_provenance_mismatch. Каждый код означает соответственно missing mandatory row, невалидный payload, несовпадение source identity, неподдерживаемый persisted format, занятый assigned target, неверные append refs. Не использовать произвольную строку вместо enum.

PROPOSED application/time/integration/errors.py::TimeCommitInfrastructureError(PublicationInfrastructureError), constructor(issues:tuple[TimeCommitFault,...]) с непустым tuple; cause сохраняется для decode/DB errors. Fault collector принимает только TimeCommitFault; независимые identity/version нарушения одного доступного payload агрегируются до дальнейшего использования. Corrupt decode блокирует зависящие проверки полей; продолжение записи запрещено. Missing required source не default/CONFLICT; занятый assigned target даже с равными bytes не превращается в успешный handler retry. Общий operation replay принадлежит Snapshot/Publication до повторного append. Нарушение scope capability, SQL IO и cancellation не являются бизнес-отказами: owning infrastructure/cancellation распространяются без blanket catch. Нельзя обещать агрегировать ошибки после потерянной IO/scope capability. C2 error carrier остаётся Snapshot/IC-4.

##### H2-T. Адресный ответ Time H2-2/H2-5 — PROPOSED, 2026-11-20

**Последнее решение пользователя 2026-11-21 — H2 БЕЗ LEGACY, ACCEPTED.** По [общему H2-плану](interdomain-refusal-transport-h2.md) текущий Snapshot маршрут использует одну целевую concrete result model TimeSnapshotApplyResult (ID20150) для новой записи и replay. Прежняя W/R compatibility policy и требования поддерживать old root20124/legacy manifests/readers/roster/corpus помечены SUPERSEDED; два независимых набора W/R только ради legacy не нужны. Нет OldSnapshotApplyResult union, old→new adapters, fallback и migration ради совместимости. Это ограничение H2 terminal representations, не изменение иных legacy/cutover работ Time-плана.

Downstream требование Time: replay текущей операции сохраняет concrete diagnostic types, operands, category/order и operation identity без повторного handler/state read. Неподдерживаемый сохранённый root/format — явная infrastructure incompatibility, не missing terminal, не повод повторить операцию и не business refusal. Нужны strict expected root, полный bounded decode и budgets; root-dispatch API не требуется только для выбора legacy reader, необходимость отдельного helper пересматривают owners. Pack/Gameplay/Cancelled остаются отдельными актуальными operation kinds и этим решением не удаляются.

Time diagnostics/TimeRefusalValidator и назначения31007/31139/31140/20150 неизменны; прежние IDs не переназначаются. Runtime-only TimeSectionRefused/validator errors без IDs. Открыты финальные упрощённые signatures/binding текущей модели, exact current format/root pair и сверка всего маршрута; legacy roster/corpus больше не gate. Удаление данных, код и миграции не разрешены; H2 целиком не принят. Исторические противоположные W/R/dispatch/read-compatibility положения ниже имеют статус SUPERSEDED в затронутой части.

**H2 — синхронизация принятия 2026-11-21.** По [решению пользователя в общем H2-плане](interdomain-refusal-transport-h2.md) ACCEPTED: TimeCommitIssueCode ENUM31007, PrepareTimeAdvanceSection RECORD31139, TimeCommitRelationIssue RECORD31140; W=TimeSnapshotApplyResult RECORD20150. Вариант 31108/31109 снят. Шесть native Time IDs и старые20124/20128/20131 не переназначаются. TimeSectionRefused и validator errors runtime-only, без IDs. Прежние MISSING/PROPOSED назначения ниже заменены этим решением; actual registrations/round-trip ещё не доказаны.

**SUPERSEDED — историческое W/R решение:** поддержка старого Snapshot root20124 и legacy diagnostic roster отменена последующим решением БЕЗ LEGACY выше. Сохранение прежних IDs не означает поддержку прежнего Snapshot representation. Current root20150 принят; exact current format/root pair ещё требует freeze. Pack/Gameplay/Cancelled не исключаются.

Приняты encoding границы: composition задаёт DecodeLimits, encoding проверяет их до чтения (также public helper). Budgets — strict positive int без bool, collection bounds 0≤minimum≤maximum, field limits соответствуют моделям, противоречивые дубликаты запрещены. Configuration type/value failures — TypeError/ValueError; malformed bytes/tag/length и превышение корректного бюджета — CanonicalEncodingError. Один shared parser: root extraction проверяет размер/внешнюю RECORD оболочку/границы/positive canonical ID и budgets прочитанной части, но не подтверждает nested payload. Историческая стадия выбора reader по извлечённому root для legacy SUPERSEDED. Текущий путь требует row/size → checksum → проверку поддерживаемого format и strict expected root при полном bounded decode → row/body identity/category и owning operation checks; отдельный root-extraction API не обязателен только ради legacy. Нет пробных decode/fallback/копии parser; Publication сохраняет cause как infrastructure fault, не business refusal.

Publication — инфраструктурная часть Snapshot, не отдельный предметный домен. Классификация внутреннего operation store не разрешает произвольные foreign public pipelines: exact capability/nested calls и signatures ещё сверяются. Оставшиеся H2 gates: final signatures/configuration/node output, encoding API review, новая exact current format/root pair и упрощённый binding; реализация/миграции не разрешены. Принятый локальный H3 и Time validator responsibility не переоткрываются.

**H2 IDs ACCEPTED пользователем 2026-11-21:** TimeCommitIssueCode=31007, PrepareTimeAdvanceSection=31139, TimeCommitRelationIssue=31140. Предыдущие proposed статусы этих номеров в §43 заменены решением; runtime registrations/merge ещё не выполнены. TimeSectionRefused и validator errors остаются runtime-only. [Полное решение H2](interdomain-refusal-transport-h2.md).

**Решения пользователя 2026-11-20 — ACCEPTED в узкой части H2:** (1) TimeSectionRefused сохраняет только структуру и общие инварианты carrier; проверки общего request, отсутствия повторных codes, порядка diagnostics и соответствия category набору причин выполняет Time-owned validator перед возвратом handler. Семантические инварианты отдельного TimeCommitRelationIssue остаются в его owning модели. Registry/Snapshot эти predicates не копируют. Exact имя/метод validator предъявляет Time отдельно. (2) Локальная IC-1 composition переиспользует TimeSectionRefused; второй TimeSnapshotSectionRefused не создаётся. Это не отменяет отдельный Snapshot result model. Решение не выбирает путь/владельца composition, canonical IDs, terminal compatibility и не закрывает H2 целиком; код не разрешён. Эта запись заменяет историческое назначение cross-issue проверок самому TimeSectionRefused ниже.

Источник общей постановки: [interdomain-refusal-transport-h2.md](interdomain-refusal-transport-h2.md). Только owning Time предложение, не приёмка общего carrier/terminal и не реализация. Принятый локальный H3 на готовых SQL-данных не переоткрывается. Existing SectionRefused пока не generic и принимает FieldPathError; нижеследующая специализация зависит от принятия/реализации H2-1, не объявляется actual Python API.

**Модель и роли.** dataModel/time/results/commit.py сохраняет единственные proposed TimeCommitIssueCode и TimeCommitRelationIssue(code,request:PrepareTimeAdvanceSection,observed:TimePoint|None) из H2; новый mirror operands не вводится. Enum содержит ровно OPERATION_MISMATCH=time.commit.operation_mismatch, PUBLICATION_MISMATCH=time.commit.publication_mismatch, TIMELINE_MISMATCH=time.commit.timeline_mismatch, STATE_MISMATCH=time.commit.state_mismatch. Issue — concrete frozen strict TimeRecord, extra=forbid, revalidate_instances=always; данных исполнения, IO, lookup и scope в нём нет. request — existing planned dataModel/time/changes/section.py::PrepareTimeAdvanceSection с proposal:TimeAdvanceProposal, operation_id:EntityUid, expected_world:WorldPublicationRef. Он допускает supplied-context mismatch; перенос context-equality validator внутрь request уничтожил бы возможность представить отказ и запрещён. observed None кроме STATE_MISMATCH; при STATE_MISMATCH обязателен фактический TimePoint в world/active timeline request.expected_world. Не создавать вторую TimePublicationConflict/TimeAppendConflict с тем же назначением: эти existing/planned pair-results остаются local inputs; issue — стабильная диагностика для переноса отказа, сохраняющая request и код.

| Код | Полные operands из issue (path как поле ошибки отсутствует) | Инвариант issue / category |
|---|---|---|
| OPERATION_MISMATCH | request.proposal.operation_id; request.operation_id | Различны; observed=None; REJECTED |
| PUBLICATION_MISMATCH | request.proposal.base.publication; request.expected_world, оба полные records | Различны; observed=None; CONFLICT |
| TIMELINE_MISMATCH | request.proposal.base.point.timeline_id; request.expected_world.active_timeline_id | Различны; observed=None; CONFLICT |
| STATE_MISMATCH | request.proposal.base.point; observed, оба полные TimePoint; request.expected_world удостоверяет Q сравнения | Точки различны; base.publication==expected_world и scopes согласованы с Q; CONFLICT |

После structural admission owning model validator проверяет соответствующий коду invariant без чтения текущего state. Нельзя создать пустое «сообщение об ошибке» или issue для равных operands. Строковый message, synthetic field path, opaque dict не нужны: display — вне переносимого семантического payload. Общий registry/result/terminal не вычисляет эти отношения заново: допускает concrete Time model и её owning validation. Наличие proposal.interval в nested request — reuse исходного POJO, не новый расчёт duration и не зависимость от native patch header.

**Именованный refusal:** proposed dataModel/time/results/refusal.py::TimeSectionRefused(SectionRefused[TimeCommitRelationIssue]). Это именованная concrete специализация единого общего carrier, а не параллельный Time-only carrier framework. Поля наследуются: category:SnapshotApplyOutcomeKind; diagnostics:tuple[TimeCommitRelationIssue,...], min_length=1. Только exact TimeCommitRelationIssue, закрытый набор одного concrete diagnostic class. Base generics и BaseModel/Any/dict не допустимые runtime результаты. Carrier проверяет только структуру и общие инварианты: непустой tuple, concrete diagnostic types, category не COMMITTED. Общий request, повторы codes, порядок и согласованность category проверяет TimeRefusalValidator ниже; отдельных cross-issue model validators в carrier нет. Невозможный/чужой result — execution contract fault, не дополнительная business diagnostic.

**Handler mapping, PROPOSED после H2-1:** application/time/integration/snapshotHandler.py::TimeSectionHandler(DomainSectionHandler[TimeAdvanceSection,TimeCommitRelationIssue]); property refusal_model возвращает type[TimeSectionRefused] (точный общий construction API подтверждает PatchSet); property contract остаётся прежней. async validate(section,context)->SectionAccepted|TimeSectionRefused; async apply(section,context)->SectionApplyReceipt|TimeSectionRefused. Один ValidatorAggregationHelper((TimeCommitRelationIssue,)) на stage; collect operation/publication/timeline, затем независимый state comparison при валидной Q/timeline. При непустом tuple построить TimeSectionRefused, вызвать TimeRefusalValidator.validate(refusal,expected_request), затем вернуть тот же refusal; при пустом — SectionAccepted/продолжить apply. Это обязательно и для validate, и для каждого refusal return в apply, включая TimeAppendConflict. TimeAppendConflict даёт один STATE_MISMATCH с observed из writer result; его expected обязан равняться исходному proposal.base.point, иначе это нарушение writer contract, не исправляемая диагностика. Никаких conflict exceptions для обхода carrier. H3 source fault имеет принятый приоритет до semantic validation; missing/corrupt state, cancellation, C2/IO faults не входят в diagnostics.

Registry переносит diagnostics tuple и category в согласованный composition carrier без изменения порядка/concrete типов/operands. Time не назначает production union и foreign root. Требование к последующим этапам: Snapshot возвращает те же данные после подтверждённого rollback, terminal сохраняет и replay восстанавливает их без нового read/validate/handler invocation. Exact generic API, composition ownership и terminal compatibility остаются H2-1/3/4/6, не утверждаются Time.

**Transitive canonical closure локального TimeSectionRefused:** 9 concrete records + 3 enums для объявленного graph ниже. Это inventory по моделям/предложенным полям, не выполненный runtime traversal новых классов. Для terminal SnapshotApplyResult composition корня нужны дополнительные owning registrations, они не входят в это число.

**Exact owning validator — PROPOSED после принятого разделения обязанностей.** application/time/integration/refusalValidator.py::TimeRefusalValidator; sync instance method validate(refusal:TimeSectionRefused, expected_request:PrepareTimeAdvanceSection)->None. Входы — существующие planned POJO, новая оболочка Input/Output не создаётся. expected_request строится handler из исходного section.patches[0].proposal и SnapshotValidationContext.operation_id/expected_world (в apply — context.validation), не берётся из первого diagnostic. Validator — внутренний pure алгоритм Time, не public OpenPipeline, без IO/DI foreign ports, не вызывается DAG/registry/Snapshot отдельно. TimeSectionHandler получает экземпляр в своём internal composition; никакой factory foreign API этим не меняется.

После exact-type/structural admission и owning revalidation отдельных issue validator проверяет четыре независимые группы в стабильном порядке: (1) каждый diagnostic.request полностью равен expected_request — это одновременно общий request и принадлежность текущему handler invocation; (2) codes уникальны; (3) ранги operation/publication/timeline/state не убывают, строгую уникальность обеспечивает отдельная проверка (2); (4) category==REJECTED при наличии OPERATION_MISMATCH, иначе CONFLICT. Допустимый mixed operation+state сохраняется целиком. Validator не сортирует, не дедуплицирует, не исправляет category и не запускает повторную semantic validation состояния. Успех None означает отсутствие нарушений; handler возвращает исходный refusal, не новый carrier.

Exact Error: proposed application/time/integration/errors.py::TimeRefusalContractError(PublicationInfrastructureError), constructor(refusal:TimeSectionRefused, expected_request:PrepareTimeAdvanceSection, violations:tuple[TimeRefusalContractCode,...]). violations непустой, уникальные коды в указанном порядке; это execution contract fault ошибочного результата handler, НЕ бизнес-конфликт и не persisted refusal. Proposed enum в dataModel/time/results/refusal.py::TimeRefusalContractCode: REQUEST_MISMATCH=time.refusal.request_mismatch, DUPLICATE_CODE=time.refusal.duplicate_code, ORDER_MISMATCH=time.refusal.order_mismatch, CATEGORY_MISMATCH=time.refusal.category_mismatch. Одна запись кода на нарушенную группу; исходный refusal/expected_request сохраняют все operands без дополнительного wrapper POJO. Все независимые группы собираются до raise. Type/admission failure до этих проверок — existing TypeError/ValidationError с cause, также execution failure; невозможный structural вход не маскируется бизнес-отказом. Новая exception/enum не входят в canonical business-outcome closure и не требуют ID ради этой внутренней проверки.

Место вызова: validate — сразу после формирования непустого TimeSectionRefused и непосредственно до его return; apply — перед возвратом отказа precondition checks и перед возвратом отказа из TimeAppendConflict. Путь SectionAccepted/SectionApplyReceipt validator отказов не вызывает. Infrastructure faults, cancellation, unknown не перехватываются для преобразования в refusal. Последующие registry/Snapshot проверяют собственные contract boundaries и concrete типы, но не копируют четыре Time predicates; terminal/replay не вызывают TimeRefusalValidator. Предлагаемые проверки реализации: один отказ одновременно с чужим request, повтором code, нарушением порядка и неверной category → все четыре violations; отсутствие возврата faulty refusal; валидный mixed отказ возвращается неизменным; оба handler refusal paths защищены. Код/тесты не выполнены; exact validator API ждёт приёмки, H2 остаётся OPEN.

| Owner | ID / статус |
|---|---|
| WorldPublicationRef, WorldSnapshotRef | ACTUAL registered 20103, 20101 в application/artifacts/encoding/coreManifest.py |
| SnapshotChainKind, SnapshotApplyOutcomeKind | ACTUAL registered ENUM 20001, 20002 там же |
| TimePoint, TimeInterval, TimeCapture, TimeAdvanceProposal | ACCEPTED assigned 31100, 31102, 31103, 31104; соответствующие классы existing, Time manifest registrations ещё отсутствуют |
| PrepareTimeAdvanceSection | ACCEPTED ID31139 (2026-11-21), RECORD; runtime registration ещё не подтверждена. Embedding в persisted diagnostic делает registration обязательной |
| TimeCommitRelationIssue | ACCEPTED ID31140 (2026-11-21), RECORD; runtime registration ещё не подтверждена |
| TimeSectionRefused | Runtime-only concrete carrier; ID не требуется в принятом terminal path |
| TimeCommitIssueCode | ACCEPTED ID31007 (2026-11-21), ENUM; runtime registration ещё не подтверждена |

Полный graph: TimeSectionRefused→category enum и diagnostics→issue(code enum, request, observed TimePoint|None); request→proposal и expected_world; proposal→operation UID, TimeCapture и TimeInterval; capture→WorldPublicationRef и TimePoint; interval→два TimePoint; publication.snapshot_head→WorldSnapshotRef|None→SnapshotChainKind. EntityUid/RevisionHex/scalars/None/tuple сериализуются existing scalar механизмом; TimeRecord/TimeScope, parameterized SectionRefused, generic D и type aliases отдельными nested records не становятся. TimeDuration, TimeClockState, TimeAdvancePatch/Section, TimeCommitFault, field-path diagnostics и calendar POJO не достижимы из этого отказа. Шесть native IDs автоматически не регистрируют новые enum/issue/request/refusal.

В принятом terminal направлении сохраняются diagnostics внутри concrete Snapshot result, НЕ TimeSectionRefused record. Минимальная Time diagnostic добавка — три принятые identities: PrepareTimeAdvanceSection31139, TimeCommitRelationIssue31140, TimeCommitIssueCode31007. Runtime-only refusal/validator errors IDs не получают. Existing SectionRefused20131 и SnapshotApplyResult20124 не переопределяются новыми specializations; W=TimeSnapshotApplyResult20150, exact новая format/root pair ещё OPEN. Возможная будущая самостоятельная сериализация carrier потребует отдельного consumer/решения и не входит в этот путь.

**H2-5, evidence и совместимость.** Existing db/repositories/sqlite/snapshotCore/operations/terminalCodec.py::StoredTerminalCodec фиксирует root SnapshotApplyResult, format_version=1, exact allowed encode types; decode проверяет checksum, operation_id/category и известный outcome_kind. Existing SnapshotApplyResult diagnostics не принимает Time issue. Добавление одних manifest entries цепочку не замыкает. Поиск backend/app не нашёл реализаций TimeCommitIssueCode/TimeCommitRelationIssue/TimeSectionRefused/PrepareTimeAdvanceSection; persisted БД/backup не обследованы. Нельзя заключить отсутствие сохранённых отказов, назначить bump/миграцию или пообещать старый replay. Требование Time к H2-4/5: явный supported concrete root+manifest по сохраняемому формату; при отсутствующем/чужом type ID, неизвестном enum и несовместимой composition — owning representation/infrastructure failure, без стирания diagnostics или повторного handler. Требование обратной совместимости SUPERSEDED решением БЕЗ LEGACY; owners определяют только целевой format/root и явный отказ неподдерживаемому terminal, без трактовки его как отсутствующего.

**Статус:** PASS полноты локального предложения operands/category/aggregation и source inventory; OPEN общий generic carrier binding,  end-to-end persistence/replay. Текущий carrier не совместим (FAIL попытки runtime использования до H2 изменений). Все роли локальны: issue/refusal — данные и инварианты, handler — Time checks, registry — проверка типа/перенос, Snapshot — transaction/result, terminal — representation, DAG — оркестрация. Не меняются порядок/H3/C2/native IDs; public producer ошибки полей не добавляются в handler refusal. Implementation evidence отсутствует: multi-issue round-trip, category/order/operands equality, foreign-type rejection, rollback→terminal→exact replay, current-representation fixtures; код/DDL/тесты не выполнялись. Общий H2-план не редактируется.

##### H3. Exact accepted-state read и привязка принятого состояния секции

**Поправка порядка H3 принята пользователем 2026-11-20.** Snapshot разрешает необходимые привязки в общей transaction после expected-context checks до handler.validate, сохраняет прочитанную metadata в текущей попытке; после всех успешных validations дочитывает остальные C2 bases без повторных reads до первого apply. Time по binding читает свои payload в borrowed scope. Source infrastructure fault может предшествовать semantic refusal. Отдельная persisted projection не создаётся; exact binding/ошибки и Time consumer mapping ещё требуют завершения. Приоритет над историческими OPEN выбора порядка ниже; H2 и реализация не принимаются этой записью.

**Уточнение пользователя 2026-11-20:** `source binding` / исторический ID H3-SOURCE означает привязку принятого состояния секции, не домен Source. В рассматриваемом предложении Snapshot разрешает адрес Time-состояния exact Q, включая наследование либо initial publication binding; Time читает собственные данные в supplied transaction. Домен Source в этой цепочке не участвует, зависимости от его публичного контракта не установлено. Уточнение не является приёмкой proposed DTO/методов, изменением порядка C2-R1 или закрытием H3.

PROPOSED dataModel/time/storage/read.py::TimeAcceptedStateRead(TimeRecord){publication:WorldPublicationRef}. async TimeAcceptedStateReader.read(request:TimeAcceptedStateRead, scope:CommitReadScope)->TimeCapture; интерфейс ITimeAcceptedStateReader с той же сигнатурой. Ошибки — admission либо TimeCommitInfrastructureError; None/TimeStateUnavailable не являются результатом этого required read. Публичный query TimeReader не меняется. TimeCapture переиспользуется как результат exact point+publication, не создаётся новый AcceptedClockResult.

Mapping validate: request.publication=context.expected_world, scope=context.read_scope. Mapping apply: request.publication=context.validation.expected_world, scope=context.scope.read_scope. Capture.publication обязана совпасть с request.publication; point относится к её world/active timeline. Вложенные существующие payload-входы reader: SqliteTimeStateReader.read_section(ref,scope)->StoredTimeState|None и read_binding(publication,scope)->PublicationTimeState|None. Их None для обязательного source поднимается в REQUIRED_STATE_MISSING, повреждённый payload — STORED_STATE_CORRUPT; unsupported ref version отделяется до вызова existing reader, который пока возвращает None. Чтение не создаёт строки и не держит scope после возврата.

**OPEN H3-SOURCE (точный вопрос координатору):** кто и каким согласованным binding передаёт Time достоверное соответствие exact Q → SectionStateRef либо initial publication binding в том же borrowed scope? Q.snapshot_head может не содержать Time section: последнее состояние наследуется от предка. Нельзя сконструировать SectionStateRef(snapshot=Q.snapshot_head) по предположению. Для публикации до первого snapshot нужен exact initial publication-bound источник, а не fake snapshot/zero fallback. Existing application/time/reads/snapshotSource.py::SnapshotTimeReadSource вызывает foreign AcceptedStateReader.resolve_publication и открывает собственные scopes; его нельзя внедрить в handler как готовое решение. Proposed read(request,scope) задаёт обязательный контракт, но его binding OPEN: запретить под ним скрытый Snapshot call/foreign SQL. Рекомендуемое направление для согласования — supplying owner разрешает source в своей boundary и передаёт typed binding transaction participant; точный owner/context field не назначается Time. Не объявлять metadata/proposal.base доказательством accepted state. Если общий execution context не может дать binding, координатор должен выбрать другое совместимое владение before code-go. Этот вопрос не возвращает в IC-1 происхождение caller base: речь о проверке storage в apply transaction.

##### H3-C. Consumer mapping на предложение Snapshot — PROPOSED, 2026-11-20

**H3 — решения пользователя 2026-11-20 ACCEPTED:** (1) initial binding ограничен exact Q: source_publication == query_publication, поиск initial-предка не входит в контракт; (2) source передаётся через Time-owned TimeStateAppend, ITimeCommitBinding.bind(scope) сохраняется без source-параметра; (3) преобразование/rebind между timeline не вводится, требуется уже существующее корректное состояние целевого timeline, его наличие для branch-point пути ещё нужно подтвердить; (4) гарантия защиты данных и формат initial row должны быть определены до закрытия дизайна, implementation evidence проверяется отдельно. Эта запись имеет приоритет над прежними несовместимыми proposed формулировками ниже. H3 пока OPEN по указанным гарантиям; H2 и code-go не принимаются.

Дополнение получено через координатора после принятия порядка H3. Foreign формы SnapshotSectionSource(query_publication:WorldPublicationRef,state_ref:SectionStateRef) | InitialSectionSource(query_publication:WorldPublicationRef,source_publication:WorldPublicationRef,section_key:SectionKey), context.section_sources пока PROPOSED, не actual imports. Time не создаёт их копий, alias-DTO или своего resolver. Exact owning modules/discriminator/collection API должен назвать Snapshot. Этот подраздел заменяет прежний publication-only request и вопрос «кто разрешает адрес»: resolver owner — Snapshot, оставшийся вопрос — точный frozen binding/guarantees. Домен Source не участвует.

**Предлагаемая единственная Time модель:** dataModel/time/storage/read.py::TimeAcceptedStateRead(publication:WorldPublicationRef, source:SnapshotSectionSource|InitialSectionSource). Метод TimeAcceptedStateReader.read(request,scope:CommitReadScope)->TimeCapture сохраняется. В validate handler выбирает ровно один binding time_clock из context.section_sources, publication=context.expected_world, scope=context.read_scope. В apply используется тот же binding из context.validation.section_sources, publication=context.validation.expected_world, scope=context.scope.read_scope. Отсутствие/дублирование обязательного binding — execution contract fault, не clock unavailable/semantic refusal. Не выбирать первый подходящий элемент и не делать fallback с snapshot на initial.

| Входная форма | Проверки Time и owning SQL read | Результат / provenance |
|---|---|---|
| SnapshotSectionSource | source.query_publication==request.publication (полное equality); state_ref.section_key==CLOCK_SECTION, world snapshot kind, format_version==CLOCK_FORMAT; exact read_section(source.state_ref,scope), decoded StoredTimeState.ref==source.state_ref | Q=request.publication — публикация запроса; source.state_ref — адрес фактической, возможно унаследованной записи. Не требовать source.snapshot==Q.snapshot_head и не заменять ref новым head. Capture(publication=Q,point=decoded.state.point) допустим после проверки world/active timeline |
| InitialSectionSource | source.source_publication==source.query_publication==request.publication (полное equality); section_key==CLOCK_SECTION; exact read_binding(request.publication,scope), decoded PublicationTimeState.publication==request.publication | Только exact Q; поиск initial-предка и source_publication!=Q запрещены. Capture(publication=Q,point=decoded.state.point), без fake snapshot/zero default/rebind |

Shape достаточен для адресации same-timeline inherited snapshot и exact-Q initial Time rows: state_ref содержит snapshot/key/version, initial форма содержит точный publication owner/key. Сам POJO не удостоверяет ancestry, retention или lifetime. До закрытия H3 Snapshot должен закрепить гарантию, что это authoritative accepted source именно для Q в текущей transaction после expected-context checks, и что source доступен до завершения validate/apply. Time не проверяет цепь Snapshot SQL и не вызывает Snapshot public resolver. Time проверяет собственные decoded payload/ref и scope, сохраняет cause инфраструктурных ошибок. Missing mandatory row/corruption/version mismatch остаются H2 faults; отсутствие binding должно отклоняться owning context admission до Time либо передаваться как execution fault по согласованному mapping. Это не H2 business refusal.

**Writer reuse:** принята передача через единственный TimeStateAppend поля source:SnapshotSectionSource|InitialSectionSource (тот же экземпляр/значение из section_sources); ITimeCommitBinding.bind(scope) остаётся без source-параметра; других полей не копировать. Writer строит TimeAcceptedStateRead(publication=request.patch.proposal.base.publication,source=request.source) и использует supplied scope.read_scope. Полное equality этой publication с context.expected_world проверено handler до append, source.query_publication повторно проверяется reader. Новый resolver/foreign call не нужен. Metadata binding переиспользуется, а payload read для writer precondition остаётся Time-owned повторной проверкой; правило metadata reuse не запрещает этот payload read. source никогда не заменяется context.next_publication: target только для записи назначенного нового state/history. Scope/cancellation/retry ограничения H4 сохраняются. Вне вызова scope и binding как runtime authority не кэшируются; persisted history содержит исходный patch, не transaction source DTO.

**Настоящие остатки H3 для координатора/Snapshot:**

1. Exact foreign module/type declarations, immutable discriminated union и typed section_sources lookup/уникальность time_clock; где гарантируется присутствие обязательного binding в validation/apply contexts. Time не назначает foreign поля сверх полученного предложения.
2. Snapshot должен закрепить physical protection accepted источника на всём validate/apply lifetime, включая same-timeline snapshot inheritance. Initial — только exact Q. Cross-timeline rebind запрещён: нужен уже существующий корректный state целевого timeline; наличие такого state на branch point подтверждает Snapshot. Time не создаёт его при чтении и не переписывает point.timeline_id. Неподходящий source — SOURCE_BINDING_MISMATCH execution fault, не semantic conflict/fallback.
3. Owning initial row format/decoder/version policy предъявлены в H3-D ниже как PROPOSED. Поля Snapshot DTO автоматически не расширяются; дизайн и implementation evidence принимаются отдельно.
4. Exact resolver/admission faults для missing/duplicate/wrong-query/wrong-key/несогласованной source provenance и mapping в общий execution fault; не путать с отсутствием физического Time payload, которое классифицирует Time. Source-resolution fault по принятому порядку может возникнуть раньше любых Time semantic issues; агрегация H2 начинается только после полученного пригодного context.

Статус: consumer mapping предъявлен, H3 не закрыт; H2-CARRIER отдельно OPEN. Snapshot C2 implementation/public transport не проектируется Time. После owner freeze необходимо синхронизировать H3/H4 signatures и тесты: inherited same-timeline source, отказ initial source !=Q, wrong Q/ref, missing/duplicate, source/target separation, отказ cross-timeline source без rebind, writer reuse/cancellation. Реализации и тестовых запусков в этом уточнении нет.

##### H3-D. Owning initial row format — ACCEPTED для локального H3

**H3 — локальный дизайн на готовых SQL-данных ACCEPTED пользователем 2026-11-20.** Приняты row-only SQL защита (§6 Snapshot H3: append-only ограничения, одна BEGIN IMMEDIATE transaction, owning completion/cancellation/unknown lifetime) и fixed-schema v1 initial row (Time H3-D: JSON PublicationTimeState, strict decode, без silent upgrades/нового поля binding). Обязательное условие: exact Q имеет корректное фактическое Time-состояние активного timeline; Time проверяет запись, missing → REQUIRED_STATE_MISSING, без fallback/zero/rebind. Создание initial/branch-point binding и atomic visibility Q вместе с ним вынесены в [TODO верхнего процесса](multidomain-write-input-preparation-todo.md); отсутствие producer не блокирует локальный H3, но блокирует готовность соответствующего сценария. Совместимость producer с initial artifact/start protocol отдельно OPEN; SQL защита не распространяется на artifact bytes. Эта запись приоритетнее исторических PROPOSED/OPEN по данным пунктам ниже. Закрытие локального дизайна H3 не означает runtime readiness, code-go, приёмку H2 или всего IC-1.

Actual inventory: db/models/timeStates.py::TimePublicationRow(publication_id:str,payload:str), table time_publication_states, PK publication_id. Existing db/repositories/sqlite/timeStateReader.py::SqliteTimeStateReader.read_binding(publication,scope) выбирает exact row по publication_id и декодирует payload через PublicationTimeState.model_validate_json; сравнивает полное publication equality. В row и payload нет version discriminator. Это не initial artifact time.initial_state.canonical и не его manifest/version; те контракты не меняются.

Предлагается закрепить текущую owning SQL row schema как фиксированный initial-row формат v1 без нового envelope/DTO/version поля. Identity v1 — schema/binding TimePublicationRow текущей версии storage, не CLOCK_FORMAT/section format и не ArtifactRef. Payload — JSON ровно existing PublicationTimeState: корень publication и state; publication содержит world_uid, publication_id, pack_hash, snapshot_head, active_timeline_id, gameplay_started; state содержит point с world_uid, timeline_id, seconds, nanoseconds. Scalar/nullable правила и UUID JSON representation берутся из existing owner models, без второго hand-written validator. seconds/nanoseconds — integer JSON tokens, без float/string coercion, оба компонента сохраняются. Writer сериализует existing POJO через model_dump_json; порядок JSON keys не identity и canonical byte equality не требуется.

Exact decoder operation остаётся внутренним алгоритмом SqliteTimeStateReader.read_binding, не отдельным public pipeline. Structural decode — PublicationTimeState.model_validate_json(payload,strict=True), затем совпадение decoded publication с exact Q и point world/active timeline с Q. Значения времени не исправлять и не rebinding. Missing required row → TimeCommitInfrastructureError(REQUIRED_STATE_MISSING); malformed JSON/shape/unknown extra fields/невалидные ranges/нарушение persisted POJO invariants → STORED_STATE_CORRUPT с ValidationError cause; валидный payload чужой Q → SOURCE_BINDING_MISMATCH. Existing reader уже поднимает общий PublicationInfrastructureError, но конкретные H2 faults и strict/duplicate-key проверки ещё не реализованы.

Version policy: storage binding допускает только эту фиксированную schema v1. При явно установленной несовместимой schema/version конфигурации — UNSUPPORTED_STATE_VERSION до payload use, без попытки decode как v1. Нельзя определить скрытую «версию» произвольного JSON без discriminator: payload другой формы здесь malformed, не доказанно v2. Поле version, добавленное внутрь payload, — неизвестное extra поле и corruption, а не новый поддерживаемый envelope. Будущая эволюция требует отдельного owning storage/migration решения до записи нового формата; silent read-upgrade, распознавание версии по shape и смешение форматов в таблице запрещены. Global migration/version metadata владельца storage не изобретается в этом slice. Если понадобится сосуществование версий, данная fixed-schema policy должна быть пересогласована; сейчас дополнительное поле InitialSectionSource не требуется.

Для однозначности JSON proposed decoder отвергает duplicate object keys и non-finite tokens до model validation (локальный strict JSON parse, без выдачи dict в публичный контракт); model validation затем выполняется над исходным JSON. Это требование к реализации, не утверждение свойства текущего Pydantic reader. Отдельные будущие проверки: exact-Q initial round-trip включая nanos/I64 boundaries; чужая publication/timeline; malformed/truncated/duplicate keys/extra version; float/string seconds; unsupported known storage schema; отсутствие required row. Формат сам по себе не доказывает существование initial row, её защиту или branch-point target state.

**Достаточность Time consumer:** при accepted exact-Q initial, Snapshot-owned защищённом binding и наличии корректного target-timeline payload предложенных полей достаточно для owning SQL read и TimeCapture. Mapping не требует нового поля Snapshot DTO, initial ancestor lookup или rebind. Physical protection и branch-point existence ещё подтверждает Snapshot; формат H3-D требует приёмки. H3 и Time в целом не закрыты; H2 отдельно OPEN, code-go отсутствует.

##### H4. Append, версии и cancellation

PROPOSED dataModel/time/storage/append.py использует ранее planned имена, а не вторую параллельную модель:

- TimeStateAppend(TimeRecord): operation_id:EntityUid, snapshot:WorldSnapshotRef, patch:TimeAdvancePatch, next_publication:WorldPublicationRef, source:SnapshotSectionSource|InitialSectionSource. Это уточнение единственного ранее planned request: proposal заменён на patch, отдельного дублирующего proposal-поля нет; next_publication и принятый source добавлены; bind(scope) source не получает. operation_id==patch.proposal.operation_id==patch.header.ref.operation_id; snapshot world/timeline==patch.proposal.interval.end scope; next_publication.snapshot_head==snapshot, world/active timeline совпадают, gameplay_started=True. Context target сохраняет pack согласно existing SnapshotApplyContext. Request не содержит scope/connection.
- TimeStateAppended(TimeRecord): state_ref:SectionStateRef, history_ref:SectionHistoryRef. Ранее planned shape сохранён. Для выбранного ниже row-only варианта artifact fields не добавляются.
- TimeAppendConflict(TimeRecord): expected:TimePoint, observed:TimePoint — ранее planned typed result. Это локальная гонка/несоответствие base при повторной проверке writer, не missing/corruption. Handler превращает его в STATE_MISMATCH relation issue с supplied request; transport зависит от H2-CARRIER.

async IBoundTimeStateWriter.append(request:TimeStateAppend)->TimeStateAppended|TimeAppendConflict; concrete BoundTimeStateWriter. ITimeCommitBinding.bind(scope:CommitScope)->IBoundTimeStateWriter; concrete TimeCommitBinding, согласованный с existing IDomainCommitBinding. Scope assert_active до каждого доступа; bind не создаёт transaction. Writer использует тот же ITimeAcceptedStateReader и повторяет проверку exact base point под scope.read_scope до append. Проверка assigned request — admission; невыполнение обещанного storage contract — fault. TimeStateAppend.operation_id/context.validation.operation_id, snapshot/context.world_snapshot, patch/section.patches[0], next_publication/context.next_publication передаются без allocation и реконструкции identity.

**Решение пользователя 2026-12-07: для clock history закреплён вариант H4.** В текущем контракте section содержит ровно один patch; history payload — исходный **TimeAdvancePatch целиком (header + proposal)**, а не TimeAdvanceSection. Старое описание clock history через concrete section удалено из §44. Решение относится к Time clock; формат history настроек этим не меняется. Междоменная сверка storage через DAG-координатора и разрешение реализации остаются отдельными условиями.

- Владелец payload и SQL-записи — Time. Источник без реконструкции: section.patches[0] → TimeStateAppend.patch → history payload. Сохраняются исходные PatchRef, header, proposal, operation_id, base и interval. Нового TimeHistoryRecord и копий полей нет.
- History хранится в Time-owned SQL row как canonical bytes корня TimeAdvancePatch. Контрактная константа TIME_ADVANCE_HISTORY_FORMAT=1 размещается в dataModel/time/storage/append.py; она обозначает storage history format, а не section/state format. Используются принятые canonical owners patch; новый numeric type ID не требуется. Exact codec/root binding, checksum и SQL layout ещё требуют реализации и проверки; число 1 не разрешает чтение другого корневого типа под тем же форматом.
- SectionHistoryRef(snapshot=request.snapshot, section_key=CLOCK_SECTION, format_version=TIME_ADVANCE_HISTORY_FORMAT) адресует новую history-запись. Operation и world/timeline проверяются по assigned snapshot, исходному patch и next_publication; next_publication.snapshot_head == request.snapshot. Snapshot назначает эти identities, Time их не выделяет заново.
- State хранится отдельно: existing StoredTimeState(ref, TimeClockState(point=request.patch.proposal.interval.end)), CLOCK_FORMAT=1 и существующий JSON row формат. SectionStateRef использует request.snapshot и CLOCK_SECTION. Canonical history не меняет state codec и не означает приёмку state canonical ID31106. Чтение clock разрешает точный state ref; history не проигрывается для вычисления текущего времени.
- State/history append выполняются в одном supplied CommitScope. TimeStateAppended(state_ref, history_ref) — transaction-local acknowledgement после обеих записей, не подтверждение принятия времени. Snapshot сохраняет metadata/receipt и публикует результат общей транзакции. Time не пишет publication head/World row и не выполняет commit, rollback или retry.
- Storage row-only: ArtifactRef отсутствуют, поэтому соответствующие retention artifacts=(). Записи immutable, без UPDATE/REPLACE и cleanup в этом срезе. Будущий cleanup требует отдельного согласования Snapshot retention closure. Missing/corrupt/unsupported history не подменяется state, пустой history или повторным advance; точный fault mapping проверяется на storage boundary.

На момент фиксации текущая TimeSnapshotRow существует, history row/writer отсутствуют. Выбор payload закрыт; exact physical layout, codec binding, FK ordering и runtime evidence не объявляются готовыми.

Оба append выполняются в supplied transaction; при конфликте проверок запись не начинается. При IO ошибке после первой записи результат не возвращается: exception → transaction owner rollback. При cancellation не продолжать detached background write, дождаться завершения/drain начатой adapter IO до отдачи scope владельцу и повторно поднять cancellation. Конкретная поддержка drain scoped SQL adapter остаётся implementation evidence, не собственный coordinator/cleanup transaction внутри Time. Bound writer не кэшируется между вызовами и не используется после scope lifetime. Retry-loop/commit/rollback/новая transaction запрещены. Append не вызывается повторно ради выяснения неизвестного commit outcome.

##### H5. Positive trace и receipt provenance

1. Принятый producer выдаёт section с одним strictly positive patch. DAG передаёт section в PatchSetAssemblyInput.sections без изменения; assembly → Snapshot.apply, без нового NodeId/стадии.
2. Registry admission проверяет concrete section/contract. Time handler validate агрегирует H2, читает exact accepted state согласно H3 и сравнивает с patch.proposal.base.point. Ошибки останавливают зависимый append. SectionAccepted не является разрешением commit.
3. Snapshot назначает context.world_snapshot и context.next_publication (existing fields). Apply повторяет необходимые проверки на context.validation и вызывает bound writer с единственным TimeStateAppend(operation_id=context.validation.operation_id,snapshot=context.world_snapshot,patch=section.patches[0],next_publication=context.next_publication,source=<единственный time_clock binding из context.validation.section_sources>).
4. Writer проверяет base и пишет Time state/history. Возвращает refs только фактически записанных rows. Handler проверяет exact ref equality с assigned snapshot/key/owning version; несовпадение — APPEND_PROVENANCE_MISMATCH, не исправление ref. State/history refs могут быть сконструированы из assigned values, но успех подтверждается записями в этой transaction, а не одной конструкцией POJO.
5. SectionApplyReceipt(section_key=CLOCK_SECTION, states=(SectionStateRetention(state=result.state_ref,artifacts=()),), history=(SectionHistoryRetention(history=result.history_ref,artifacts=()),), changed=(section.patches[0].header.ref,)). changed не реконструируется. Пустые closures обоснованы только предложенным row-only storage без ArtifactRef в state/history graph; publication pack_hash — scalar identity, не artifact retention. При выборе artifact storage этот receipt contract нужно пересогласовать, не сохранять empty tuple автоматически.
6. Receipt до commit. Snapshot C2 проверяет соответствие входным refs/assigned targets; Time не проектирует его validator/transport. Любой отказ другой секции/CAS/cancellation откатывает Time rows вместе с общей записью. Только committed SnapshotApplyResult объявляет мировое время принятым; неизвестный commit остаётся owning recovery outcome.

##### H6. Матрица приёмки и evidence

| Критерий dag-generator-interface.mdc | Статус этого пакета / источник |
|---|---|
| Три запрета DAG: без route branching pipeline, скрытой оркестрации, foreign public calls | PASS предложенного маршрута H1/H5; H3 binding OPEN, existing SnapshotTimeReadSource нельзя использовать (FAIL такого reuse). Snapshot handler dispatch — предусмотренная правилом transaction participation, не новая операция Time→Snapshot |
| Ответственность каждого класса, зависимости/эффекты/критерии отказа | Предъявлены H1–H4; PASS полноты локального описания, не implementation acceptance |
| Public contract vs internals, nested calls | H1/H3/H4; semantic refusal mapping и accepted source binding OPEN. Whole IC-1 acceptance не выдаётся |
| Неизменный порядок | PASS: реестр готовых входов и H5; нет обязательного prepare_advance, дополнительных nodes или перестановки |
| CRUD данных: create/read/update/delete отдельно | Slice append/read предъявлен; update immutable accepted row и delete/release этим slice не реализуются и не объявляются закрытыми. Whole-domain CRUD acceptance OPEN, не подменять handler портом публичный DAG CRUD |
| CRUD настроек: create/read/update/delete отдельно | В этом positive clock slice нет чтения/изменения календарных настроек; World owning CRUD остаётся отдельной границей. Ни одна из четырёх операций не объявляется принятой данным пакетом |
| Междоменная зависимость / CRUD протокол | Inventory existing source/callers выполнен; H3-SOURCE предъявлен координатору, новых foreign contracts не назначено. OPEN до owning решения; самостоятельного опроса Snapshot нет |
| POJO и ошибки полей/отношений | Reuse existing Time/shared records и planned append names указан; concrete relation/fault records H2 PROPOSED. Field paths не выдумываются. Existing SectionRefused несовместим — OPEN H2-CARRIER; без его решения FAIL попытки реализации proposed result mapping |
| Публичный контракт и runtime readiness | Принятый producer/C1/IDs не переоткрыты. Handler/storage/row-only/history version/error roster PROPOSED; код и миграции не разрешены |

Пакет решений для пользователя после координаторской сверки: (а) H1/H2 роли и классификация/агрегация, (б) H3/H4 exact read/append API с patch вместо дублирования proposal и borrowed lifetime, (в) row-only state/history и отдельная history version1, (г) H5 provenance/receipt. Настоящие внешние вопросы перед принятием всего Time execution: H2-CARRIER и H3-SOURCE. Это не повторные вопросы о шести IDs, upstream producers или полном production union. Snapshot C2 остаётся IC-4 и рассматривается после Time по порученному порядку.

Implementation evidence отдельно, ещё НЕ выполнено: concrete native models/codec/полный manifest merge, malformed+multi-issue tests, exact base inheritance и headless source tests, Time writer/history SQL layout и row round-trip, wrong assigned target/ref/version, required missing vs corrupt cases, affected rows/occupied target, no foreign calls, scope expiration/task guards, cancellation/drain, rollback после частичного append/отказа другой секции, same input PatchRef в receipt и commit/replay integration. В этом проходе выполнено только чтение планов/правил/actual interfaces/reader/models и документальный inventory; тесты/сервер/DDL не запускались.

**Граница IC-1, решение пользователя 2026-11-20:** происхождение operation_id, исходного состояния и параметров изменения относится к [отдельному TODO-плану подготовки входов Time и других доменов](multidomain-write-input-preparation-todo.md). Здесь рассматривается запись при готовых входах, включая требования к ним и поведение при несовпадении. Отсутствие верхней цепочки X-ID/X-BASE не блокирует приёмку локального IC-1; prepare_advance не назначается обязательным внутренним шагом записи. Это уточнение приоритетнее исторических формулировок интеграционных блокеров ниже.

**Owning сверка IC-1 IDs, 2026-11-20:** подтверждено соответствие принятому manifest `PATCH_CORE_SCHEMA` плюс ровно шесть Time records: TimePoint=31100, TimeInterval=31102, TimeCapture=31103, TimeAdvanceProposal=31104, TimeAdvanceSection=31105, TimeAdvancePatch=31107. Пять прежних значений сохранены; 31107 назначен новому native patch. Shared entries переиспользуются без новых identities. Поиск этих номеров по backend и документации не выявил реализационных регистраций или конфликтующих использований; concrete Time manifest пока отсутствует. Это локальное source inventory, не подтверждение глобального registry и не проверка persisted данных: хранилища не обследовались, round-trip/merge tests не запускались. Подтверждение PatchSet получено: PASS в области общего patch manifest и подключения native sections. По [реестру контрактов](interdomain-contract-register.md) и [TIME-PATCH-1](patch-set-external-contracts.md#canonical-ids-решение-пользователя-и-подтверждение-patchset--2026-11-20), шесть IDs не пересекаются с PATCH_CORE_SCHEMA (62 entries), а merge четырёх existing Time records проверен владельцем (66 entries). Полный concrete manifest с TimeAdvancePatch и TimeAdvanceSection ещё не проверен; заглушки не использовались. Это evidence PatchSet, не повторный запуск Time. Отдельный глобальный владелец резерваций не установлен; повторное подтверждение PatchSet не требуется. TimeDuration=31101, TimeClockState=31106 и календарные IDs этим решением не приняты. Реализация, миграции и runtime binding не разрешены; прежние пометки proposed/неназначенного ID для этих шести records ниже исторические.

**IC-1 canonical IDs — приняты пользователем 2026-11-20:** TimePoint=31100, TimeInterval=31102, TimeCapture=31103, TimeAdvanceProposal=31104, TimeAdvanceSection=31105, TimeAdvancePatch=31107. Эта запись заменяет прежний статус proposed/неназначенного ID для этих шести типов ниже и в §43. Owning-проверка PatchSet закрыта в области PATCH_CORE_SCHEMA и подключения секций; глобальная резервация не заявляется. Merge collision/reachable-type проверки обязательны при реализации. Код, миграции и production binding этим решением не разрешены; остальные ID §43 не принимаются автоматически.

**IC-1 representation — форма codec/manifest ACCEPTED пользователем 2026-11-19.** `application/time/encoding/sectionCodec.py::TimeSectionCodec(SectionCodec[TimeAdvanceSection])` принимает `contract: SectionContract[TimeAdvanceSection]`, возвращает тот же экземпляр через property contract и предоставляет `encode(section:TimeAdvanceSection)->bytes`, `decode(payload:bytes, version:FormatVersion)->TimeAdvanceSection`. Pure canonical representation с проверкой concrete root, native invariants и совпадения supplied version с header; representation failures — existing CanonicalEncodingError с cause, не SectionRefused. Registry сохраняет отдельно принятый C1 mapping ошибок binding/admission. Handler не содержит и не вызывает codec.

Принят состав manifest: PATCH_CORE_SCHEMA плюс шесть concrete Time records — TimePoint, TimeInterval, TimeCapture, TimeAdvanceProposal, TimeAdvancePatch, TimeAdvanceSection. Shared headers/publication/dependency/artifact types переиспользуются; duration/calendar/request DTO и базовые классы не добавляются ради этого codec. SectionContract: CLOCK_SECTION=time_clock, concrete TimeAdvanceSection, supported_versions=frozenset({1}), merged manifest; registry.register(contract,handler,codec), обе contract properties имеют exact identity. **Шесть IDs ACCEPTED, подтверждение PatchSet PASS** в указанной выше области. Полный concrete manifest и runtime binding ещё не проверены. Приёмка формы не резервирует номера, не разрешает миграцию/реализацию и не закрывает production handler/composition, X-ID/X-BASE или общий union.

**IC-1 / TIME-PATCH-1 — native дельта принята пользователем 2026-11-19 в чате координатора DAG.** Вместо прежнего DomainSection[TimeAdvanceProposal] используется TimeAdvanceSection(DomainSection[TimeAdvancePatch]) с одним patch. Новый TimeAdvancePatch(PatchData) наследует header и содержит existing proposal без копирования его полей. Time формирует PatchRef(operation_id=request.operation_id, section_key=CLOCK_SECTION=time_clock, ordinal=0), PatchHeader с отдельной TIME_ADVANCE_PATCH_FORMAT=1 и пустыми depends_on/artifacts. Native модель проверяет эти ограничения и proposal.operation_id == header.ref.operation_id также при прямом создании/revalidation/decode. Existing TimeAdvanceProposal/prepare_advance и именованный Input/expected refusals prepare_section не меняются. Для successful positive advance changed=(input_patch.header.ref,), без реконструкции адреса; актуальные states/history по C2. Исторические без-header формулировки ниже заменены этой принятой границей. Форма codec/manifest и шесть type IDs приняты; полная concrete manifest verification, production composition и runtime evidence OPEN; это не code-go. [Реестр IC-1](interdomain-contract-register.md#ic-1--time-native-section).

**Implementation evidence 2026-11-22, разрешение пользователя через координатора:** добавлен prepare_section в existing interface/class advancePipelineOpenPipeline; changes/section.py содержит request/native patch/section, results/section.py — owning field issues/refusal. application/time/encoding/{manifest,sectionCodec}.py реализуют merged PATCH_CORE_SCHEMA+шесть принятых Time records и отдельный TimeSectionCodec. Targeted unittest: 8 PASS (новый producer/native/codec regression и 7 WorldOperationTests): два context mismatches и их порядок/пути, отсутствие повторного advance, direct revalidation, JSON/native canonical round-trip, corrupt bytes/unsupported version. Это локальный implementation evidence, не production registry/handler/H2/H3 acceptance. Остались собственная реализация handler/borrowed storage/H2 validator, расширенная malformed/manifest verification и settings S2–S4; отсутствие DAG wrappers не блокирует pure APIs. Новые numeric IDs не назначены, activation отсутствует.

Подтверждение пользователя передано владельцем общей записи 2026-11-18 (чат 01a1ef35-3287-7a12-89e2-76273eaa043d после явного «Передай»). **LOCAL CONTRACT ACCEPTED, NOT IMPLEMENTED.**

- Existing module `application/time/changes/advancePipelineOpenPipeline.py`: concrete TimeAdvancePipelineOpenPipeline и interface ITimeAdvancePipelineOpenPipeline дополняются `prepare_section(request:PrepareTimeAdvanceSection) -> TimeAdvanceSection | TimeSectionContextMismatch`.
- `dataModel/time/changes/section.py`: PrepareTimeAdvanceSection(proposal:TimeAdvanceProposal, operation_id:EntityUid, expected_world:WorldPublicationRef). Поля proposal не копируются. Input проверяет структуру вложенных POJO; supplied-context равенства проверяет метод.
- `dataModel/time/results/section.py`: TimeSectionIssueCode, concrete TimeSectionFieldIssue(FieldPathError[TimeSectionIssueCode]), TimeSectionContextMismatch(issues:tuple[TimeSectionFieldIssue,...], min_length=1). Коды OPERATION_MISMATCH=`time.section.operation_mismatch`, PUBLICATION_MISMATCH=`time.section.publication_mismatch`; checked paths относительно request: proposal.operation_id и proposal.base.publication. Порядок независимых проверок operation→publication, ValidatorAggregationHelper и FieldRef/bind_field; полный publication equality. Отказ содержит все найденные context issues.
- Concrete TimeAdvanceSection в section.py наследует DomainSection[TimeAdvanceProposal], patches имеет min_length=max_length=1. SectionHeader переиспользуется. Key — existing CLOCK_SECTION=time_clock; отдельная owning константа TIME_ADVANCE_SECTION_FORMAT=1; depends_on строго пуст. Не путать section version с CLOCK_FORMAT или initial artifact version.
- После успешного structural admission model after-validator агрегирует key→version→dependencies. Коды owning issues INVALID_KEY=`time.section.invalid_key`, UNSUPPORTED_VERSION=`time.section.unsupported_version`, DEPENDENCIES_FORBIDDEN=`time.section.dependencies_forbidden`; paths header.key/header.format_version/header.depends_on. Локальный mapping в InitErrorDetails(type="value_error", loc=checked path, input=actual field, ctx={"error":ValueError(message)}) и ValidationError.from_exception_data. Новый transport/adapter не создаётся; сохранение enum-code в wire admission не обещается. Structural/invariant errors не преобразуются в TimeSectionContextMismatch.
- Инварианты действуют при обычном создании/model_validate/model_validate_json и concrete canonical decode. model_construct/unchecked copy не являются admission. Existing common Pydantic/field error transport переиспользуется.
- Операция pure: без IO/reads/повторного advance/UID/fingerprint/staging/publication/rebase. Готовая native section передаётся неизменной; готовую section повторно не готовят. Актуальность accepted base проверяется на Snapshot acceptance, producer удостоверяет только supplied context.

Историческое «DAG собирает TimeAdvanceSection» ниже заменено этим публичным producer: DAG не конструирует header/dependencies и не выполняет предметные проверки. Сборка общего PatchSet получает уже готовую section. Внешние Q5, реализация и evidence не приняты этим локальным решением.

#### Актуальная staging/registration граница

Позднее решение пользователя, переданное владельцем Artifacts: staging — отдельная публичная атомарная операция через DAG; INITIAL-REGISTER переводится с bytes на сохранённый ref. **Направление принято; exact signatures/hold protocol OPEN (Q2).** Time остаётся pure, encoding завершается до public stage; bytes передаются без транспортной копии в пределах согласованного in-memory пути. Stage выдаёт sealed ArtifactRef. Registrar не получает raw Time POJO, не вызывает Time/World, не дублирует staging. Time не знает lease/scopes/retention. Старое требование registrar(payload:bytes) ниже историческое и не действует после этого решения. Public read Q1 остаётся самостоятельным контрактом; stage его не закрывает.

### Initial start: актуальные решения и owning read-контракты (2026-11-17)

Документальная детализация по поручению пользователя «3. Сделай». Реализация не выполнялась; новые методы ниже — target design для review, не runtime evidence. Приоритет над историческими предложениями initial binding: public междоменные вызовы выполняет DAG; Snapshot не вызывает Time/World acceptance/writers даже через internal/DI/callback. Time/readers не вызывают Snapshot/World/Artifacts. Конкретные DAG nodes и маршруты не определяются.

**Уже принятые решения:** Snapshot owning-план START-ID, INITIAL-REGISTER, TIME-ZERO, WORLD-INITIAL-POJO, READ-INITIAL-BINDING и reference-based start. Используется существующий `PreparedInitialSettings(operation_id, world_uid, settings, captured_utc)`; `InitialSettingsCandidate` отклонён, не создавать class/alias/re-export. Единственный Time success/serialized payload — proposed `InitialTimeStatePayload(start_identity, clock:TimeClockState, settings:PreparedInitialSettings)`. Successful prepare гарантирует selected zero projection; result roster: payload | InitialTimeInputMismatch | SettingsInvalid | CalendarBudgetExceeded. InitialCalendarProjectionFailed отозван. Дополнительные proof/token и Time.prepare_registered не требуются: semantic preparation/encoding — Time, durable registration — отдельный публичный registrar. Принятие дизайна не означает, что новые типы уже есть в коде.

**WORLD→DAG→TIME — вариант А принят пользователем 2026-11-17.** Владелец настроек формирует существующий `PreparedInitialSettings` через свой публичный метод. Он применяет owning defaults и сохраняет переданный captured UTC; DAG передаёт готовый результат публичному Time preparation, не собирает WorldTimeSettings по полям, не применяет defaults и не читает SQL. Time проверяет identity, календарную семантику и selected zero projection. Прямой вызов Time CalendarValidator из World preparation не входит в принятую целевую границу. Подготовка не означает запись или принятие настроек; публичные методы чтения/записи/удаления настроек остаются отдельным обязательным контрактом владельца, prepare_initial их не заменяет. Решение фиксирует распределение ответственности; exact World method contract и изменение существующей реализации остаются работой владельца. Новый DTO с полями PreparedInitialSettings не вводится. Выбор canonical encoding варианта этим решением не принят.

#### Initial payload encoding: подробный inventory (2026-11-17)

**Статус: INVENTORY COMPLETED; NO-ENVELOPE и FORMAT KEY/VERSION ACCEPTED; CANONICAL MANIFEST FREEZE OPEN.** Пользователь отдельно принял 2026-11-17 формат без дополнительного envelope, затем после уточнения у Artifacts — ключ `time.initial_state.canonical`, версию `1`, kind BLOB. Это отдельные решения от варианта А World→DAG→Time. Canonical IDs ещё не назначены; полный payload не проверен round-trip. Приняты границы сериализации и identity формата, не готовность реализации или окончательного manifest.

**Фактически выполненная проверка:** прочитаны `backend/app/encoding/canonicalCodec.py`, `backend/app/dataModel/encoding/schemaManifest.py`, `backend/app/application/artifacts/contracts/formatBackend.py`, `backend/app/application/artifacts/registry/artifactRegistry.py`, `backend/app/dataModel/artifacts/references.py`, Snapshot registration proposal и существующие Time/World POJO. Read-only Python probe из backend через `.venv/Scripts/python.exe` рекурсивно обошёл model_fields от PreparedInitialSettings и TimeClockState, раскрыл TypeAliasType, generic/union/Annotated/Literal аргументы и enum literals. Получено **34 concrete owner types: 29 records и 5 enums**. Обход типов включает не только STANDARD example, но и альтернативы unions правил/predicates. Он не доказывает runtime round-trip каждого варианта.

##### Состав существующей части payload

Все пути в таблице относительно `backend/app/dataModel/`. Это inventory существующих владельцев, не предложение их копий в wire/encoding namespace.

| Путь | Concrete records | Число |
|---|---|---:|
| time/storage/state.py | TimeClockState | 1 |
| time/values/point.py | TimePoint | 1 |
| world/settings/timeOperations/initial.py | PreparedInitialSettings | 1 |
| world/settings/timeSettings.py | WorldTimeSettings | 1 |
| world/calendar/catalogs/periods.py | CalendarPeriodRegistry, PeriodEntry | 2 |
| world/calendar/catalogs/seasons.py | CalendarSeasonRegistry, SeasonEntry | 2 |
| world/calendar/catalogs/spans.py | CalendarSpanRegistry, SpanEntry | 2 |
| world/calendar/catalogs/weekdays.py | CalendarWeekdayRegistry, WeekdayEntry | 2 |
| world/calendar/dates/anchor.py | CalendarAnchor, CalendarOrigin | 2 |
| world/calendar/dates/clock.py | CalendarClockTime | 1 |
| world/calendar/dates/date.py | CalendarDate | 1 |
| world/calendar/definitions/definition.py | CalendarDefinition, CalendarEntry | 2 |
| world/calendar/definitions/registry.py | WorldCalendarRegistry | 1 |
| world/calendar/epochs/epoch.py | WorldCalendarEpoch | 1 |
| world/calendar/epochs/registry.py | WorldCalendarEpochRegistry | 1 |
| world/calendar/rules/edits.py | CalendarSpan, InsertSpanRule, ReplaceSpanRule, RemoveSpanRule | 4 |
| world/calendar/rules/predicates.py | CalendarCondition, AlwaysPredicate, YearModuloPredicate, YearRangePredicate | 4 |

Пять enums из `world/calendar/enums/rules.py`: CalendarEditKind, CalendarNumbering, CalendarPredicateKind, CalendarSpanRole, CalendarWeekMode. Literal-discriminator fields используют эти существующие enum types; их нельзя пропускать при составлении canonical manifest.

TimeScope как базовый класс TimePoint не становится отдельным вложенным record только из-за наследования. Computed свойства point.scope/coordinate не входят в model_fields. InitialTimeFacts, preparation budget, validation errors и CalendarProjection также не входят в предложенный serialized payload; не добавлять их регистрации по одному лишь участию в подготовке.

**Пока отсутствуют в backend/app:** concrete InitialTimeStatePayload и GameplayStartIdentity. Их design описан в owning-планах; этот inventory не подменяет их implementation. Полный manifest будет включать payload, identity и все реально вложенные типы identity, с reuse существующих регистраций. Поэтому число 34 — нижняя проверенная часть, а не окончательный размер manifest.

Поиск Time/calendar/settings owners в просмотренных canonical manifests/codecs и файлах регистраций не обнаружил готового manifest этой группы. Это результат локального inventory, не резервирование глобального диапазона IDs. Перед freeze требуется повторный поиск регистраций каждого concrete owner и занятых IDs по актуальному дереву с учётом параллельных изменений. `WorldTimeSettings.SCHEMA_ID = SCH-WORLD-TIME-SETTINGS-V1` — существующий идентификатор модели; он не заменяет RegisteredTypeEntry.type_id, ArtifactFormatKey или artifact format_version.

##### Проверенные возможности и ограничения

1. Canonical codec использует TLV, explicit registered type identity для records/enums и имена полей в порядке модели. Decode проверяет missing/duplicate/extra/reordered fields. Manifest требует уникальных type_id и python_type. Нельзя регистрировать тот же owner под новым ID в конкурирующем manifest вместо reuse принятой identity.
2. TimeRecord/CalendarRecord уже frozen/strict/extra=forbid/revalidate_instances=always. Это соответствует базовым требованиям codec; полный encode/decode всех их вложений ещё не проверен. Изменение schema/model fields после freeze влияет на canonical layout.
3. RegistryKey является подклассом str; existing encoder обрабатывает его как строку, а owning POJO validation при decode восстанавливает типизированное поле. Отдельные RegistryKey wire records/копии календарных POJO не нужны. Сохранение типа/значения после round-trip должно быть проверено, а не объявлено доказанным чтением ветки encoder.
4. Integer encoding использует sign+magnitude произвольной длины. Сам codec не заставляет переводить seconds/nanos или календарные годы во float. Граничные значения времени, nanos и большие годы остаются обязательными round-trip checks.
5. `ArtifactFormatContract` для BLOB требует **content_model=bytes**, запрещает row_count. Регистрация InitialTimeStatePayload как BLOB content_model противоречит existing contract. Owning Time encode должен завершиться до передачи bytes public stage; registrar получает сохранённый ref согласно более позднему решению. Общий BLOB backend не становится Time decoder/semantic validator.
6. ArtifactRef уже содержит kind, format_key, format_version, content_hash, nbytes, row_count. Для BLOB row_count=None. Registry проверяет key/kind/supported_versions; its decode signature уже `(payload:bytes, version:FormatVersion)`. Формат/версия artifact и canonical type IDs решают разные задачи; generic TLV encoding не является собственной версией Time payload.
7. Проверка checksum/size подтверждает bytes, но не semantic preparation. Принятый method-level success и штатная передача DAG обеспечивают semantic guarantee; дополнительный proof/token не вводится. Decoder обеспечивает формат/структуру и coherence согласно freeze, не повторяет preparation/defaults/now.

##### Принятая граница формата — без дополнительного envelope

**ACCEPTED 2026-11-17:** единственный InitialTimeStatePayload кодируется в canonical bytes без дополнительного domain envelope. Ключ формата и версия передаются существующим ArtifactRef; Time decoder получает bytes и версию явно. Time владеет payload codec и manifest, переиспользует World schemas и Snapshot start identity. Shared registrar владеет persistence/descriptor integrity/retention, сохраняет bytes и не вызывает Time codec или календарный decoder. Публичные операции Time encode/decode получают данные от DAG, не читают World/Snapshot/Artifacts сами. Не добавлять envelope с дублированием версии в рамках этого решения.

Предлагаемые файлы: `application/time/encoding/initialStateCodec.py` и `application/time/encoding/initialStateManifest.py`; payload owner — `dataModel/time/storage/initialState.py`. Это карта будущих файлов; сами файлы не созданы. Перед реализацией сверить folder composition и существующие новые регистрации. Не копировать 34 существующих типа в новые DTO.

Внешний decoder должен получать bytes и поддерживаемый формат/version; прежняя краткая `decode(bytes)` не является завершённым внешним version admission contract. Exact signature, проверка format_key на owning boundary и transport codec failures фиксируются вместе с format freeze. Unsupported format даёт явный отказ; dual-read/legacy adapters не подразумеваются. Повреждённые persisted bytes после verified read остаются infrastructure failure, а не clock fallback. Альтернативный envelope с собственной версией потребовал бы отдельного основания и проверки согласованности с ArtifactRef; такого основания inventory не обнаружил.

##### Owning review Artifacts и принятие identity формата (2026-11-17)

По прямому поручению пользователя получен статический ответ владельца в чате `Artifacts` (01a1ea09-2ab4-7f71-9d96-7a29d70269d7). Он подтвердил совместимость предложенного ключа/версии с existing ArtifactFormatContract[bytes] и отсутствие existing декларации exact key в проверенных backend/планах/ТЗ. После предъявления ответа пользователь подтвердил «Ок».

**Принято:** format_key=`time.initial_state.canonical`; format_version=`1`; kind=`ArtifactKind.BLOB`; supported_versions для первой реализации — `{1}`; row_count=None. Единственная owning декларация key/version располагается в Time dataModel; composition binding, registrar admission и decoder переиспользуют её без копий литералов. Декларация сама по себе не регистрирует формат в ArtifactFormatRegistryBinding. Версии Snapshot metadata/terminal и CLOCK_FORMAT не меняются этим решением.

**Условия Artifacts:** bytes-only binding принимает и возвращает исходные bytes, проверяет тип, согласованный размерный бюджет и поддерживаемую версию. Не вызывает Time encode/decode, validator или другой доменный pipeline. Existing Pack manifest_format вызывает semantic decoder: его реализацию нельзя копировать в initial Time binding при принятом запрете foreign calls.

**Незакрытый public read:** `ReadableBlobBackend.read_verified(ref, *, max_bytes) -> bytes` уже существует как storage-port проверки hash/size. `VerifiedArtifactRef(ref, holder)` не содержит bytes и не является capability. Общего public verified-read результата для initial Time payload в проверенных Artifacts/Publication модулях не найдено; Pack-specific VerifiedManifestBytes не переиспользуется. Требуется owning public Input/Output/Error с exact registration/ref, допустимой protection/authority, kind/key/version и bounded hash/size, возвращающий связанные ref+bytes. Новый DTO до проверки reuse не назначается. Storage read_verified не заменяет проверку registration/retention authority.

**Registrar/staging boundary — историческая редакция:** прежний INITIAL-REGISTER принимал payload:bytes. Эта форма заменена направлением public stage→saved ref→registrar (актуальный раздел 2026-11-18 выше). Exact новый input и lifecycle binding остаются Q2; нельзя считать их готовыми простой заменой типа поля. Registration/PublicationHolder lifecycle требует реализации и runtime evidence; format identity и отсутствие envelope/proof/token сохраняются.

##### Gates до FORMAT FROZEN и реализации

1. Сверить актуальный exact GameplayStartIdentity и весь dependency closure; подтвердить ownership и reuse каждого record/enum. Дополнить inventory после появления concrete types без выдумывания foreign fields.
2. Format key/version/kind приняты выше; предъявить полный canonical manifest с проверенными IDs и единственную декларацию accepted format identity. IDs не выбирать скрыто при реализации и не менять Snapshot envelope/terminal/CLOCK_FORMAT из-за появления нового artifact format.
3. Согласовать Time encode/decode boundary с принятым InitialStateRegistrationInput и verified-read результатом: какие именно bytes/format передаются, как проверяются exact ref/hash/size и связываются decoded payload/accepted binding. Registrar не должен делать foreign Time вызовы.
4. После разрешения реализации проверить round-trip STANDARD и AUTHORED, все три Edit variants, все три Predicate variants, пустые и непустые epochs/seasons/weekdays, enum literals и RegistryKey, часы 1–3 и дробные начала периодов, ненулевые anchors, отрицательные seconds и nanos, большие календарные годы. Валидные fixture значения берутся из owning POJO/контрактов; не расширять Time диапазон ради codec.
5. Проверить deterministic bytes, manifest composition collisions, отсутствие регистрации nested owner, повреждённые/truncated bytes, чужой root record, неизвестный type ID, лишние/переставленные поля и неподдерживаемую версию. Immutable identity/bytes mismatch проверяется в соответствующем artifact/registration contract, не подменяется успешным decode.
6. Отдельно подтвердить semantic preparation/selected zero projection и сохранность captured UTC/anchors; codec round-trip не заменяет эти проверки. Полный Snapshot start/rollback/retention/replay остаётся evidence владельца Snapshot/shared core.

**Evidence boundary:** выполнены чтение исходников, локальный поиск регистраций и read-only traversal 34 concrete types. Round-trip, golden bytes, typing и end-to-end registration/start в этом inventory не запускались. Нет созданных codec/manifest/DTO, новых IDs, DDL, DAG nodes или runtime activation. Все gates выше остаются незакрытыми до фактической проверки, даже если вариант формата будет принят отдельно.

#### TIME-Q1: одна публичная Time-операция после protected read (2026-11-19)

**ACCEPTED архитектурное направление:** пользователь выбрал вариант 2 в чате назначенного координатора Between domain operations (01a1ef35-3287-7a12-89e2-76273eaa043d) и поручил передать подробный контракт Time. Три публичные операции под управлением DAG: Snapshot exact initial binding → Artifacts protected verified read → одна Time-операция получения initial TimeCapture. Отдельный DAG-вызов codec.decode в этом сценарии исключён; decode — локальный алгоритм Time reader. Кодек остаётся Time-owned и не удаляется. Новые NodeId/родство/семейства не назначаются. Процесс записи и принятый prepare_section не меняются.

**Exact API ниже — PROPOSED для координатора/пользователя, не автоматически ACCEPTED этим направлением.** Existing success TimeCapture переиспользуется. В `dataModel/time/reads/initial.py` proposed `InitialTimeRead(TimeRecord)` содержит только `binding:AcceptedInitialStateBinding` и `artifact_read:ArtifactReadOutput`. Это композиция owning POJO без копирования ref/bytes/publication/identity. ArtifactReadOutput пока foreign proposal с request+payload; exact import и финальная форма остаются внешним prerequisite, Time не создаёт копию.

Concrete public `application/time/reads/initialStateReader.py::TimeInitialStateReader.read(self, request:InitialTimeRead) -> TimeCapture | InitialTimeReadRejected`. Метод sync/pure; owning codec задаётся Time composition. Предыдущая proposed сигнатура read(binding,payload) для initial Time capture заменена этой. Settings reader не принимается автоматически этим решением.

Внутренний порядок: typed admission → независимые проверки exact read ref и format → owning decode → независимые проверки decoded payload/binding coherence → existing TimeCapture(publication=binding.publication, point=payload.clock.point). Не допускаются IO, живые hold/authority checks, foreign public calls, повторный physical hash/size, fingerprints, latest/repair/rebase, выбор следующей операции и повторная preparation/selected zero projection. Captured UTC/anchors не пересчитываются.

**До decode:** весь `artifact_read.request.ref` равен `binding.prepared_initial.artifact`; прочитанный ref имеет BLOB, key time.initial_state.canonical и version 1 из единственной Time декларации. Неверная пара двух корректных результатов — owning refusal, не разрешение декодировать другой artifact. Codec получает artifact_read.payload и версию именно прочитанного ref. Method-level источник verified read и binding обязателен; DTO/holder не bearer capability.

**После decode:** payload.start_identity полностью равен binding.prepared_initial.start_identity; clock.point.world_uid равен Q.world_uid; clock.point.timeline_id равен Q.active_timeline_id; clock.coordinate=(0,0); settings.operation_id равен payload.start_identity.operation_id; settings.world_uid равен clock.point.world_uid. Q — binding.publication. Initial admissibility Q и связь Q со своей reference гарантирует owning AcceptedInitialStateBinding, не новый Time SQL read. Не выдумывать дополнительные foreign identity fields. Если часть coherence закрепляется invariant самого payload, её нарушение относится к schema failure decode и не проверяется второй раз reader-ом; exact распределение закрепить при payload schema freeze.

**Proposed Error POJO — `dataModel/time/results/initialRead.py`:** InitialTimeReadIssueCode(StrEnum), concrete InitialTimeReadFieldIssue(FieldPathError[InitialTimeReadIssueCode]), InitialTimeReadRejected(TimeRecord) с непустым issues:tuple[InitialTimeReadFieldIssue,...]. До decode diagnostics имеют root InitialTimeRead и следующие стабильные code/path:

| Enum member / wire code | Checked path |
|---|---|
| ARTIFACT_MISMATCH / time.initial_read.artifact_mismatch | artifact_read.request.ref |
| UNSUPPORTED_KIND / time.initial_read.unsupported_kind | artifact_read.request.ref.kind |
| UNSUPPORTED_FORMAT / time.initial_read.unsupported_format | artifact_read.request.ref.format_key |
| UNSUPPORTED_VERSION / time.initial_read.unsupported_version | artifact_read.request.ref.format_version |

Все четыре проверки независимы, собираются в указанном порядке existing ValidatorAggregationHelper + FieldRef/bind_field + checked paths. При непустом наборе возвращается InitialTimeReadRejected, codec не вызывается. Malformed input остаётся standard typed/Pydantic admission, не сворачивается в этот refusal.

**Proposed exceptions — `application/time/reads/initialReadErrors.py`:** InitialTimePayloadCorruptError(PublicationInfrastructureError) и InitialTimeStateMismatchError(PublicationInfrastructureError). Первый поднимается только из пойманного на owning decode CanonicalEncodingError с сохранённым cause: malformed canonical bytes, wrong root и schema validation failure. Отдельный mirror error POJO без дополнительных данных не создаётся. Второй содержит проверенный непустой tuple InitialTimeReadFieldIssue для structurally decoded, но несогласованного persisted payload. Root checked paths здесь InitialTimeStatePayload, а не InitialTimeRead:

| Enum member / wire code | Checked path |
|---|---|
| START_IDENTITY_MISMATCH / time.initial_read.start_identity_mismatch | start_identity |
| CLOCK_WORLD_MISMATCH / time.initial_read.clock_world_mismatch | clock.point.world_uid |
| CLOCK_TIMELINE_MISMATCH / time.initial_read.clock_timeline_mismatch | clock.point.timeline_id |
| CLOCK_NOT_ZERO / time.initial_read.clock_not_zero | clock.point |
| SETTINGS_OPERATION_MISMATCH / time.initial_read.settings_operation_mismatch | settings.operation_id |
| SETTINGS_WORLD_MISMATCH / time.initial_read.settings_world_mismatch | settings.world_uid |

Порядок агрегации — порядок таблицы, все доступные независимые проверки до отказа. Наличие root в ValidatedFieldPath позволяет не добавлять decoded payload в request ради диагностики. Неизвестные programming faults не ловятся blanket catch. Corruption/semantic mismatch не превращаются в TimeStateUnavailable, отсутствие часов, несинхронизированное время или fallback zero. Upper node error wrapper остаётся DAG binding, не алгоритм классификации в ноде.

**Scope/lifetime:** только exact initial/start Q, включая старую Q при сохранённых owning гарантиях; не current read runtime publication и не автоматически coherent base общей записи. При Snapshot binding=None dependent Artifacts/Time не запускаются; общий absence result ещё принадлежит DAG binding. TimeCapture относится к Q и не обещает current head, живой hold или полномочия на следующее storage read. После возврата owned immutable bytes pure decode не требует продолжения физического IO hold. Кто допускается к read, race lookup→admission, release старой Q и drain/cancellation остаются Publication/Artifacts OPEN.

**Статусы:** объединение decode+reader и трёхоперационная граница ACCEPTED; exact input/error roster/public signature — PROPOSED; foreign ArtifactReadOutput/authority/lifetime/read policy — OPEN; concrete initial payload schema/manifest — Time OPEN; итоговый absence/error binding — DAG OPEN. Этот раздел фиксирует ответ владельца без объявления всего маршрута принятым или реализованным. Междоменные согласования проходят назначенного координатора согласно interdomain-contract-coordination.mdc. Код/тесты не выполнялись.

#### Историческая редакция exact initial-only чтения (2026-11-17)

Для Time capture сигнатура с decoded payload и отдельный DAG decode ниже заменены решением 2026-11-19 выше. Остальные reuse/initial version сведения сохраняют силу только в непротиворечащей части; World settings reader остаётся отдельным предложением владельцу, не дополнительной принятой операцией трёхшагового Time read.

Входной контракт Snapshot уже принят: `IWorldSnapshotRead.read_initial_binding(SnapshotPublicationReadInput) -> SnapshotInitialBindingReadResult(request, binding|None)`. Binding — `AcceptedInitialStateBinding(publication:WorldPublicationRef, prepared_initial:PreparedInitialTimeStateRef)`. Это exact initial Q, включая старую Q после последующих runtime publications. None у неinitial Q не даёт разрешения читать initial clock как её текущее время. Потерянная обязательная связь initial Q — infrastructure failure.

**Проверка reuse:** существующие `CurrentTimeRead`, `HistoricalTimeRead`, `TimeSettingsRead`, `HistoricalTimeSettingsRead` содержат только адрес источника; они не переносят уже полученный binding/payload. Их переопределение изменило бы current/historical semantics. Для новой pure-проекции используются два явных типизированных аргумента; одинаковые ReadInitialTime/ReadInitialTimeSettings DTO не создаются.

| Публичный метод (proposed) | Вход | Успех | Путь класса |
|---|---|---|---|
| TimeInitialStateReader.read | binding:AcceptedInitialStateBinding, payload:InitialTimeStatePayload | existing TimeCapture(publication=binding.publication, point=payload.clock.point) | backend/app/application/time/reads/initialStateReader.py |
| WorldInitialSettingsReader.read | binding:AcceptedInitialStateBinding, payload:InitialTimeStatePayload | existing TimeSettingsCapture | backend/app/application/worldData/timeSettings/initialSettingsReader.py |

World-метод — запрошенный consumer-контракт владельцу World, не разрешение Time реализовать чужой класс. Если владелец изменит класс/путь, согласуется одна карта без второго settings reader с той же ролью.

Предусловие обоих методов: binding получен из successful Snapshot read; payload — owning decode точных bytes artifact из binding.prepared_initial.artifact после общего verified read с publication protection. Связь bytes/ref проверяется hash/size/format, а не равенством world/operation. DAG передаёт соответствующие результаты; методы не скачивают bytes и не считают конструктор binding доказательством происхождения. Public verified-read/transport и encoding freeze остаются внешними prerequisites; raw caller POJO не заменяет этот путь.

Оба метода проверяют полное равенство payload.start_identity и binding.prepared_initial.start_identity; соответствие Q.world_uid/active_timeline_id payload clock и settings world; settings.operation_id — start operation; clock.coordinate=(0,0); Q.gameplay_started=True и Q.snapshot_head=None. Проверки согласованности не вызывают semantic preparation повторно и не заменяют digest verification. Их успешный результат не утверждает, что Q является current head.

WorldInitialSettingsReader строит `TimeSettingsCapture(source=Q, settings=payload.settings.settings, versions=tuple(CalendarVersionRef(calendar_key=entry.definition.system_calendar, publication=Q) for entry in payload.settings.settings.calendars.entries))`. Это initial versions: все принадлежат фактической Q, порядок registry сохраняется. Существующий capture validator проверяет покрытие ключей и world, но не равенство всех version.publication source; initial метод обязан обеспечить более сильное условие. Anchors/captured UTC не пересчитываются. captured UTC остаётся в payload, новый capture field не добавляется.

**Ошибка методов:** reuse existing `PublicationInfrastructureError` для несовместимости accepted binding и decoded persisted payload; типизированный return union с новым InitialStateBindingMismatch не вводится. Это нарушение принятого immutable состояния/связывания результатов, а не expected calendar validation refusal. Decode failure после verified bytes также infrastructure на границе persisted read, исходный CanonicalEncodingError сохраняется как cause. Missing artifact/unsupported format не дают fallback, clock zero по умолчанию или успешный TimeCapture. Точный public transport infrastructure errors должен следовать принятой общей политике, а не новому Time result wrapper.

**Границы классов:** Time reader только проверяет binding coherence и проецирует clock; World reader только проверяет coherence и проецирует settings/initial versions. Ни один не выбирает дальнейшие операции, не инициирует IO/commit/repair, не захватывает now и не декодирует чужой формат. Отдельный existing WorldCalendarResolver.resolve_at может потреблять полученный capture по публичному вызову. Runtime current/historical reads остаются отдельным scope; существующий SnapshotTimeReadSource с прямыми Snapshot вызовами не объявляется соответствующим новой границе и не меняется этим документальным шагом.

**Приёмка будущей реализации:** success на exact initial Q; та же Q читается после появления нового head; mismatch start identity/world/timeline/operation отвергается; nonzero clock/noninitial publication отвергаются; подмена bytes с теми же identity отвергается на verified read; повреждённый payload не превращается в default; versions всех календарей принадлежат Q; authored anchors неизменны; все foreign public calls выполняются вне readers. Эти проверки пока не запускались.

**Оставшиеся работы:** exact публичный World preparation contract и приведение реализации к принятой границе варианта А; выбор и freeze owning canonical format/manifest Time и согласование с registrar; физическая реализация Snapshot/shared registration/binding/retention и общий ARCH-0 gate. Уже принятые распределение World→DAG→Time, zero projection, registration lifecycle, initial binding read и отказ дублирующему POJO не переоткрываются.

### Ответ владельца Time по temporal provenance (Physics P3.27, предложение к совместной приёмке)

Для опубликованного времени гарантию даёт успешное чтение TimeReader через SnapshotTimeReadSource и scoped clock payload. CurrentTimeRead(expected) проверяет текущую publication и активную timeline; read_pinned(publication) читает именно закреплённую publication без проверки latest. В обоих случаях observed = TimeCapture.point, source = TimeCapture.publication. HistoricalTimeRead(snapshot) даёт observed = HistoricalTimeCapture.point и source = HistoricalTimeCapture.snapshot. Snapshot head унаследованной ветки может принадлежать другой timeline. [Реализация чтения](../../backend/app/application/time/reads/snapshotSource.py)

**Предлагаемый общий контракт.** Time возвращает immutable temporal observation в одном из четырёх вариантов. Для первых двух DAG может уже сегодня перенести факты из результата чтения. Новые типы и методы ниже — proposal.

| Вариант | Содержание и producer |
|---|---|
| PublicationObservation | publication:WorldPublicationRef, observed:TimePoint — проекция успешного current/pinned read. Требование актуальности определяется выбранным методом чтения. |
| SnapshotObservation | snapshot:WorldSnapshotRef, observed:TimePoint — проекция успешного historical read. |
| InitialObservation | basis_uid:EntityUid, basis_revision:RevisionHex, observed:TimePoint — результат предлагаемого Time.read_initial_observation(basis_uid, expected_revision), читающего у владельца исходного базиса запись с точными world/timeline/point. Missing, revision conflict или отсутствие назначенного scope дают отказ. Публичный источник такого базиса пока OPEN; ручная сборка из UID и желаемой точки не удовлетворяет контракту. |
| DerivedObservation | parent_id:RevisionHex, interval:TimeInterval, step_uid:EntityUid, observed:TimePoint — результат предлагаемой чистой Time.derive_observation(parent, interval, step_uid). Обязательны interval.start == parent.observed, общий scope и ordered endpoints. При успехе observed = interval.end. При несовпадении начала или scope — типизированный отказ. |

У каждого варианта observation_id:RevisionHex — канонический digest тега и всех перечисленных полей; для DerivedObservation parent_id берётся из входного parent. Источник root читается доверенным producer; цепочка передаётся через результаты доверенных вызовов либо восстанавливается по удержанным записям с проверкой digest и происхождения root. Сама контрольная сумма произвольного пользовательского payload не удостоверяет принятие. Формат кодирования и retention для восстановления после потери цепочки требуют freeze до реализации.

**Предлагаем разрешить resume без публикации clock на C.at.** Из проверенного observation в t0 и предыдущего интервала [t0,t1] Time выводит DerivedObservation в t1. Внешний владелец acceptance привязывает именно этот observation_id к принятому continuation, его UID/lineage и совместимому canonical basis. DAG берёт эту пару из trusted acceptance и через interval/elapsed готовит следующий интервал от t1. Обязательны accepted.at == observation.observed == next.start и соответствие принятой привязки по observation_id и basis. Два результата в одной координате могут принадлежать разным цепочкам. Для zero resume на той же точке повторно используется прежнее observation. Кандидат C, отдельный C.at или TimeAdvanceProposal сами по себе не разрешают resume. При отсутствии accepted binding или доверенного корня этот путь остаётся недоступным; подстановка current clock с прежним временем запрещена. Реализация derived и binding accepted continuation пока OPEN. Commit на каждый вычислительный шаг в этом предложении не требуется.

### Общие публичные контракты Time и пример потребления через DAG (2026-11-09)

**Статус.** Реализованы значения и операции Time из §§10–11. Приняты владельцы: DAG выбирает одну из четырёх операций Physics; Time владеет точной арифметикой; Physics вычисляет результат модели; Snapshot принимает общую группу изменений. Ниже предложение владельца Time в ответ на [Physics P3.24–25](physics-spatial-dynamics.md). Поля Physics и представление provenance требуют совместной приёмки. Прежние упоминания обязательного TimeCapture для Physics в §§12, 14, 16 читать с этим уточнением.

**Контракт Time для любого потребителя.** Операции add, interval и elapsed работают с общими TimePoint, TimeInterval и TimeDuration. prepare_advance — отдельная операция подготовки изменения часов мира. Состав входа потребителя, имена его полей, выбор режима вычисления и continuation определяет его владелец.

**Пример потребления (предложение для Physics P3.25).** Поля header.interval, header.duration и header.sources.temporal в таблицах ниже относятся исключительно к проекту входа Physics. DAG может передать в них общий интервал, длительность из elapsed именно этого интервала и свидетельство источника начальной точки. Для этого хватает существующих арифметических операций Time.

| Реализованная публичная операция Time | Input → Output / Error | Передача через DAG |
|---|---|---|
| TimeArithmetic.interval | MakeIntervalInput(start:TimePoint, end:TimePoint) → IntervalResult(interval) либо TimeScopeMismatch, TimeIntervalReversed | interval из success → header.interval. Для zero обе точки равны исходной observation. Для positive с заданными endpoints требуется end > start. |
| TimeArithmetic.add | AddDurationInput(point:TimePoint, duration:TimeDuration) → PointResult(point) либо TimeRangeOverflow | Для вычислительного positive без запроса продвижения мира DAG может получить end из известной длительности и затем вызвать interval(start,end). |
| TimeAdvancePipelineOpenPipeline.prepare_advance | PrepareAdvance(operation_id:EntityUid, base:TimeCapture, duration:TimeDuration) → TimeAdvanceProposal(operation_id,base,interval) либо TimeAdvanceMustBePositive, TimeRangeOverflow | Только когда DAG также готовит positive advance мира: proposal.interval → header.interval; proposal остаётся в группе подготовки действия. |
| TimeArithmetic.elapsed | TimeInterval → DurationResult(duration) либо TimeRangeOverflow | duration из success → header.duration. При отказе DAG завершает подготовку данного Physics-входа. Равные точки дают (0,0); даже корректный интервал между крайними точками может переполнить диапазон duration. |

| Операция, уже выбранная DAG | Временные входы | Проверки на границе Physics |
|---|---|---|
| zero initialise | interval(p,p), elapsed=(0,0), источник p; initial conditions модели | Равные endpoints, нулевая длительность, совместимые источник, scope, группа и модель. |
| zero resume | То же + принятый continuation C | Дополнительно C.at == p и совместимость accepted lineage, basis/revisions и модели по D1–D5. Удерживается тот же C. |
| positive initialise | interval(start,end), elapsed>0, источник start; initial conditions | Строгий порядок endpoints, положительная согласованная длительность, допустимые входные факты модели. |
| positive resume | То же + принятый C | Дополнительно C.at == start и совместимость accepted lineage, basis/revisions и модели. При mismatch — отказ выбранной операции. |

**Проверка согласованности.** Time.elapsed производит нормализованную пару секунд/наносекунд. Physics admission проверяет полученные факты без IO: общий world/timeline, observation == start, знак extent для выбранной операции и точное целочисленное равенство `(end.seconds-start.seconds)*10⁹ + end.nanoseconds-start.nanoseconds == duration.seconds*10⁹ + duration.nanoseconds`. Сравнение выдерживает полный диапазон endpoints; численные подшаги модели не определяют end.

**Общий факт provenance (предложение для любых потребителей).** Для уже существующих источников форма `TemporalObservation(source: WorldPublicationRef | WorldSnapshotRef, observed: TimePoint)`. Это отдельный immutable факт чтения. Его поля описывают только точку и закреплённый источник. Формирование PhysicsSourceBindings относится к потребителю. DAG переносит пары (capture.publication, capture.point) и (historical.snapshot, historical.point) из доверенного чтения. Для publication сверяются world и подтверждённая timeline наблюдения; при унаследованном snapshot_head timeline head может отличаться. Для snapshot сверяются world и timeline самого ref. Источник должен соответствовать закреплённой версии остальных входных фактов по PhysicsSourceBindings; применимость и ancestry подтверждает владелец источника. Совпадение числовой координаты не удостоверяет её происхождение.

Для вычисления до gameplay либо на внешнем базисе допустима подготовка interval/elapsed из предоставленной source owner точки. Обязательство владельца — предоставить immutable identity/revision базиса, реальный scope и observation на этом базисе. Если его нельзя выразить указанными refs, concrete вариант source и его trusted producer остаются OPEN для этого binding. Фиктивная publication, произвольная timeline и получение latest неприемлемы. Physics проверяет coherence переданных данных; решение о gameplay и разрешение перехода остаются у внешнего владельца.

**Принятие.** Physics получает окно вычисления и provenance его начала. Положительный end может быть будущей точкой. Успешные prepare_advance и Physics compute дают кандидатов. При игровом действии DAG передаёт согласованные секции в общий PatchSet; подтверждением принятия является SnapshotApplyResult категории COMMITTED с назначенными refs. При conflict, отказе или отмене вычисленный end сам по себе не меняет часы и не превращает candidate continuation в accepted.

**Сверка реализации.** Сигнатуры взяты из dataModel/time/{values,reads,operations,changes} и application/time/{pure,changes}. В backend/app найдены определение и диагностика proposal; production-передача этого временного header в четыре Physics compute операции не обнаружена. Карта описывает доменный обмен и не назначает регистрации нод.

По уточнению мастера календарные настройки конкретного мира входят в домен Time. Time предоставляет публичные операции чтения, записи (создания и изменения) и удаления своих записей, включая настройки. Домен выполняет SQL через собственные репозитории. DAG выбирает публичную операцию; доступ к SQL и доменным writers инкапсулирован внутри домена. Для игрового действия сохраняется общая транзакция Snapshot (§§37, 44).

**Поправка к ревью.** Основание P1 о прямом междоменном вызове снято. Выбор origin и вызовы projector/validator внутри одной операции настроек являются шагами её доменного алгоритма. Требование вынести эти шаги в отдельные CALL отозвано. Приёмка по-прежнему требует проверки публичных контрактов, ответственности классов, допустимых эффектов и порядка действий. Следующий результат плана — инвентарь «вид записи × чтение/создание/изменение/удаление» с входами, результатами, отказами, transaction scope и статусом реализации. Наличие prepare_* подтверждает подготовку кандидата; фактическое сохранение и удаление проверяются через публичный контракт и повторное чтение.

### Публичные методы Time для записей и настроек

#### SETTINGS-CONTRACT-2026-11-21: owning ответ координатору — PROPOSED API, установленный ownership

**Ownership evidence и исправление собственного ревью.** Явное уточнение пользователя «календарные настройки конкретного мира входят в домен Time» и следующая «Поправка к ревью» выше внесены commit767b7de0a от 2026-11-09 (git blame). Они прямо снимают требование выносить внутренние projector/validator в DAG. WorldTimeSettings/World* классы и worldData пути обозначают существующее размещение и scope мира, не отдельного владельца этих операций. Более поздний вариант А от 2026-11-17 касается конкретной initial границы PreparedInitialSettings→Time initial preparation и сохраняется как согласованная последовательность; он не объявляет все восемь runtime settings операций внешним доменом. REVIEW-FIX-2026-11-21 в части ownership, обязательного разрыва внутренних settings calls и structural-only replacement SUPERSEDED как ошибочное обобщение агента. Ни пользовательское ownership, ни четыре принятые самостоятельные Time leaf не переоткрываются. Часть REVIEW-FIX о запрете prepare→Snapshot.apply остаётся действующей. Новые интерфейсы, producer/batch и engine binding ниже требуют координаторской и пользовательской приёмки.

**Одиночные операции — предложенный target сохраняет existing signatures.** Пути ниже от backend/app; методы sync, IO не выполняют. H=application/worldData/timeSettings/preparation/hoursPipelineOpenPipeline.py::WorldHoursSettingsPipelineOpenPipeline; C=…/calendarPipelineOpenPipeline.py::WorldCalendarSettingsPipelineOpenPipeline; E=…/epochPipelineOpenPipeline.py::WorldEpochSettingsPipelineOpenPipeline. Имена/пути сохраняются, перенос в application/time не назначается. Input owners — dataModel/world/settings/timeOperations/changes.py; results — …/results.py; CalendarBudgetExceeded — dataModel/world/calendar/projection/errors.py. Общий success P=PreparedTimeSettingsChange; I=SettingsInvalid; B=CalendarBudgetExceeded; A=SettingsAnchorRequired; U=SettingsInUse (сокращения только этой таблицы, не новые aliases/classes).

| Public method | Input | Полный result union | Ответственность / алгоритм |
|---|---|---|---|
| H.prepare_hours_change | HoursChange | P / I / B / A | Ключи и уникальность replacements; обход calendars в capture order; explicit origin либо owning projection; проверка часа; anchors на effective_at; полная validation |
| C.prepare_calendar_create | CalendarCreate | P / I / B | Отказ duplicate key; добавление целой entry; validation |
| C.prepare_calendar_update | CalendarUpdate | P / I / B / A | Resolve/project прежней версии до обработки explicit replacement; coherence anchor; новый кандидат и validation |
| C.prepare_calendar_select | CalendarSelect | P / I / B | Выбор существующего key через проверку полного кандидата |
| C.prepare_calendar_remove | CalendarRemove | P / I / B / U | Existing distinct replacement, запрет ссылок эпох; удалить запись, сменить selected при необходимости |
| E.prepare_epoch_create | EpochCreate | P / I / B | Отказ duplicate epoch; добавить record; validation |
| E.prepare_epoch_update | EpochUpdate | P / I / B | Требовать existing epoch, заменить целый record; validation |
| E.prepare_epoch_remove | EpochRemove | P / I / B | Требовать existing epoch, удалить record; validation |

Все запросы содержат existing SettingsPreparationBase(operation_id,capture:TimeSettingsCapture,clock:TimeCapture,budget:CalendarBudget), clock.publication==capture.source. HoursChange дополнительно hours_per_day/anchors; CalendarCreate/Update — entry; CalendarSelect — calendar; CalendarRemove — calendar/replacement; EpochCreate/Update — epoch record, EpochRemove — epoch key. P(operation_id,expected,before,after,effective_at) берёт expected=capture.source, before=capture.settings, effective_at=clock.point. Это существующие POJO, не новые копии. SettingsInvalid содержит concrete CalendarFieldIssue, A(calendar,current), U(calendar), B(budget). Strict request/admission failures — Pydantic ValidationError, не successful P; runtime fault/cancellation не переклассифицируются в business results.

Вложенные WorldCalendarResolver.resolve_at, CalendarProjector.project и CalendarValidator.validate являются Time-owned локальными алгоритмами этой одной операции. H/C зависят от validator+projector, E только от validator; shared candidate helper собирает и валидирует кандидат. DAG выбирает одну settings операцию, не её календарные внутренние стадии; loops/условия вычисления origin не orchestration. Запрещены Snapshot.apply, foreign public calls, SQL/now/новый capture в prepare. Логирование только §47; existing shared/candidate.py эмитит TimeOperationLog внутри projected — disposition единственной observing boundary и исключение дублирующих событий проверить при интеграции, не объявлять закрытым наличием тестов. Приёмка классов H/C/E: свои typed inputs, соответствующий union, порядок из таблицы, отсутствие IO/public operation dispatch; нарушение любого условия — FAIL. Scope storage/handlers и public records CRUD отдельно: prepare не подтверждает запись.

#### S2. Producer native settings section — PROPOSED, найден реальный representation gap

**Приёмка локального pure S2–S4, 2026-11-25:** пользователь сообщил «Ревью пройдено» после исправления P2 revalidation восьми single requests и P3 invariants SettingsSectionContextMismatch. Локальное ревью реализации batch/section producer и связанных POJO пройдено; эти два findings закрыты в данном scope. Evidence реализации: 18 targeted tests PASS, diff --check чистый. Исторические PROPOSED/ожидание повторного review ниже не определяют текущий статус этого pure scope. Это не приёмка settings canonical IDs/codec, handler/G4, SQL/storage, DAG registrations или runtime activation и не закрытие отдельного clock IC-1/H2/H3.

**S2–S4 review fixes, 2026-11-25:** P2 single admission исправлен во всех восьми existing публичных prepare_*: concrete request.model_validate(strict=True) выполняется до CandidatePreparation/алгоритма. Regression повреждает оба budget поля через unchecked copy, проверяет оба structural paths и отсутствие algorithm call для каждого метода. P3 SettingsSectionContextMismatch теперь проверяет уникальность и порядок operation/publication/scope и equality request всех issues при construction/revalidation/JSON; отдельный issue сохраняет свою relation validation. Публичные поля/сигнатуры не меняются. 18 targeted tests PASS; diff --check выполнен. Закрытие findings независимым review и полная integration acceptance не заявляются.

**S2–S4 implementation evidence, 2026-11-25.** По повторному прямому поручению пользователя реализованы pure public methods и owning POJO. S3: application/worldData/timeSettings/preparation/batchPipelineOpenPipeline.py::TimeSettingsBatchPipelineOpenPipeline.prepare_batch(PrepareTimeSettingsBatch) → PreparedTimeSettingsChange | SettingsBatchInputMismatch | SettingsBatchRefused; Protocol рядом, POJO в dataModel/world/settings/timeOperations/batch.py. S2: preparation/sectionPipelineOpenPipeline.py::TimeSettingsSectionPipelineOpenPipeline.prepare_section(PrepareTimeSettingsSection) → WorldTimeSettingsSection | SettingsSectionContextMismatch; Protocol рядом, request/section в timePublication/section.py, native patch и единственная SETTINGS_SECTION declaration в timePublication/patch.py, concrete errors в timePublication/errors.py. Ни сериализационные IDs, ни manifest регистрации settings не назначены; наличие native POJO не закрывает durable representation.

**Локальная карта реализации:** восемь existing public single methods сохраняют signatures и делегируют внутренним функциям preparation/algorithms/{hours,calendar,epoch}.py; batch вызывает эти же внутренние функции, не public pipelines. shared/context.py::CandidatePreparation отвечает за рабочий settings candidate, проекцию/валидацию и сборку результата от исходного base; work request-local. Calendar validation принимает optional internal Work без reset; standalone calls создают собственный Work как раньше. Для неопубликованного candidate переиспользуется internal coordinate_origin(entry,index,hours_per_day,point) в existing application/time/calendar/projection.py; он возвращает CalendarOrigin и вычисленные ordinal/offset, не publication-bound CalendarProjection и не fake refs. Отдельный публичный CalendarCoordinateProjector этим не вводится. Native admission helper timePublication/native.py собирает доступные owning CalendarFieldIssue и структурные ошибки; это internal mapping в ValidationError, не новый transport. Все public requests revalidated до execution; business refusal сохранён; fault/cancellation пробрасываются; IO/retry/now/foreign calls отсутствуют.

**Проверка:** 17 targeted unittest PASS (7 settings-preparation regressions, 7 existing WorldOperationTests, calendar round-trip/hours и clock native regression). Проверены create→select→update, смена суток по рабочему candidate, epoch reference/remove ordering, сохранение исходного before, все mismatched base indices до исполнения, накопительный budget exhaustion на втором command, отсутствие public dispatch, admission пустого/unchecked запроса, propagation fault/cancel, три context issues, no-op candidate, native Python/JSON admission и одновременные structural+semantic header errors. Pyright не запущен: в backend/.venv отсутствует модуль pyright; установка не выполнялась. Full suite/production acceptance не заявляются. Folder WARN: preparation теперь 7 immediate файлов; algorithms отдельная cohesive leaf из 4 файлов, timePublication 5 файлов, shared 3 файла. Согласование DAG wrappers, settings canonical IDs/codec, G4 authoritative reads/handler/no-op retention и registry activation остаются отдельными OPEN; не считать ими заблокированными уже работающие pure APIs.

**Решение пользователя 2026-11-21 — семантика принята для согласования со Snapshot через DAG-координатора.** Ответ «Ок» на три предложенных варианта закрепляет: (1) при совместной settings/advance операции настройки применяются на исходной точке времени, обе секции проверяют одну исходную publication, точная длительность advance не зависит от календарных настроек; (2) before==after не удаляется из общей операции, expected version проверяется, новая версия настроек не создаётся, settings receipt сообщает changed=false; (3) несколько команд подготавливаются одной последовательной Time-owned batch-операцией. Это решение заменяет ниже OPEN выбора этих трёх семантик, но не означает принятие всех новых signatures/POJO и готовность реализации. Междоменная сверка остаётся OPEN: exact проверки общего base/effective_at, порядок validate/apply и section dependencies; представление неизменённого state/history в Snapshot receipt; batch engine mapping. Пустые dependencies в proposal S2 не считать утверждённым решением совместной публикации. Реализация запрошена пользователем; зависимые части начинают после обязательной контрактной сверки, runtime activation не разрешена.

Existing PreparedTimeSettingsChange не PatchData. Поэтому исторический §37 DomainSection[PreparedTimeSettingsChange] несовместим с native bound и SUPERSEDED в этой части, как ранее исправленный TimeAdvanceProposal. Proposed единственный dataModel/world/settings/timePublication/patch.py::WorldTimeSettingsPatch(PatchData){change:PreparedTimeSettingsChange}; новый wrapper наследует header, не копирует before/after/identity. Planned WorldTimeSettingsSection в …/section.py сохраняет имя, становится DomainSection[WorldTimeSettingsPatch] с ровно одним patch. Эти классы/producer не найдены в actual backend inventory; не выдавать proposal за готовую реализацию.

Proposed application/worldData/timeSettings/preparation/sectionPipelineOpenPipeline.py::TimeSettingsSectionPipelineOpenPipeline и ITimeSettingsSectionPipelineOpenPipeline в том же модуле: prepare_section(request:PrepareTimeSettingsSection)->WorldTimeSettingsSection|SettingsSectionContextMismatch. Proposed Input …/timePublication/section.py::PrepareTimeSettingsSection(change:PreparedTimeSettingsChange,operation_id:EntityUid,expected_world:WorldPublicationRef). Метод pure: сверяет change.operation_id с supplied operation_id, change.expected с expected_world, scope effective_at с started expected world/active timeline; не повторяет календарную preparation и не читает state. Все независимые context mismatches агрегируются до выдачи section.

Proposed …/timePublication/errors.py::SettingsSectionIssueCode = operation_mismatch/publication_mismatch/scope_mismatch с stable values time.settings_section.operation_mismatch, time.settings_section.publication_mismatch, time.settings_section.scope_mismatch. SettingsSectionRelationIssue(CalendarRecord){code:SettingsSectionIssueCode,request:PrepareTimeSettingsSection}; SettingsSectionContextMismatch(CalendarRecord){issues:tuple[SettingsSectionRelationIssue,...],min1}; tuple order operation/publication/scope, concrete relation diagnostics без фиктивных field paths, ValidatorAggregationHelper. Model invariants отдельного issue соответствуют operands. Это producer refusal, не H2 TimeCommitRelationIssue и не Snapshot terminal carrier. IDs не нужны без согласованного persistence consumer.

Producer формирует PatchRef(operation_id=request.operation_id,section_key=SETTINGS_SECTION,ordinal=0), patch format WORLD_TIME_SETTINGS_PATCH_FORMAT=1, depends_on=(), artifacts=(); section header key=SETTINGS_SECTION, section format WORLD_TIME_SETTINGS_SECTION_FORMAT=1, depends_on=(). SETTINGS_SECTION — единственная proposed owning SectionKey(world_time_settings), declaration …/section.py, collision audit до freeze. Native admission/revalidation/decode проверяет ключи/versions/ordinal/cardinality/пустые dependencies+artifacts и equality header operation с change.operation_id. Prepared before/after strict revalidated, никаких model_construct/copy в обход admission. before является ожидаемым состоянием, не acceptance proof; handler сравнивает actual base в общей transaction. settings codec отдельно от handler по C1, manifest closure/key/version/новый patch ID ещё OPEN; старые proposed31136/31137 не считаются runtime registrations, принятые Time IDs не меняются.

Mapping: одиночный P или итоговый batch P→PrepareTimeSettingsSection.change; operation_id/expected_world из уже supplied общего write context; success section→PatchSetAssemblyInput.sections неизменной; assembly→Snapshot.apply. Нет вызова producer из DAG assembler internals, двойной подготовки или Snapshot.apply внутри settings pipeline. При одновременном clock advance settings effective_at остаётся исходной clock.point; policy их согласованного применения/section dependencies требует owning согласования, пустые dependencies не объявляют всякую совместную композицию готовой. Результат изменения мира возвращает только Snapshot. Runtime settings handler/refusal/receipt+storage должны пройти собственную сверку, наличие этого producer их не закрывает.

#### S3. Несколько команд — отдельная атомарная preparation, PROPOSED

Implementation status уточняется evidence S2–S4 выше: pure API уже реализован, исторические «не найден»/«PROPOSED» ниже не отменяют actual код; полная интеграционная приёмка не заявлена. Дополнительный folder WARN по actual inventory: timeOperations содержит 6 immediate файлов после batch.py; перенос согласованных публичных путей не выполнялся автоматически.

**Уточнение для координатора после сверки actual SectionApplyReceipt (2026-11-21).** Пользовательское «changed=false» обозначает отсутствие изменённых patches, а не новый boolean field: existing dataModel/patch/results/sectionResult.py::SectionApplyReceipt.changed имеет тип tuple[PatchRef,...], no-op возвращает changed=(). Предлагаемая Time policy history=(): no-op не меняет календарные данные и не создаёт событие календарной истории; факт выполнения операции учитывается общим publication ledger, не дублируется фиктивной settings history. Новая settings state/version не создаётся. Exact states retention для прежней версии согласуется со Snapshot; пустой changed/history не позволяет пропустить expected/base validation и не подтверждает commit. Это Time proposal, а не перенос Lifecycle policy. Все section validate читают одну исходную publication до любых apply; settings apply не вычисляет результат из уже изменённого sibling clock. Receipt/history и dependencies остаются на междоменной приёмке.

**Exact batch Output→Input для координаторской сверки.** Публичная сигнатура и поля Input/Error приведены далее в S3; success — существующий PreparedTimeSettingsChange без обёртки/копии. Рекомендуемый mapping для уже предложенного prepare_world_time_settings_changes: одиночная команда → соответствующий existing operation leaf; несколько команд → один вызов TimeSettingsBatchPipelineOpenPipeline.prepare_batch с PrepareTimeSettingsBatch(commands=исходный ordered tuple). Последовательный dispatch восьми public методов не выполняется. Для batch вызывающая operation leaf и её NodeId/family определяются координатором и пользователем, здесь не назначаются. Success передаётся в PrepareTimeSettingsSection.change без merge; operation_id/expected_world берутся из общего write context. SettingsBatchInputMismatch и SettingsBatchRefused возвращаются целиком в owning engine error mapping; producer/assembly после отказа не запускаются. Admission ValidationError, configuration TypeError/ValueError, fault и cancellation не превращаются в business refusal и не запускают retry. Engine wrappers остаются OPEN, зеркальные domain POJO для них не вводятся. Это предложение mapping, не создание нод и не утверждение нового маршрута.

Рекомендуемый вариант — одна Time-owned batch-операция вместо независимых восьми leaf на одном capture. Proposed application/worldData/timeSettings/preparation/batchPipelineOpenPipeline.py::TimeSettingsBatchPipelineOpenPipeline.prepare_batch(request:PrepareTimeSettingsBatch)->PreparedTimeSettingsChange|SettingsBatchInputMismatch|SettingsBatchRefused (sync). Интерфейс ITimeSettingsBatchPipelineOpenPipeline рядом. Это новый contract, не молчаливое изменение принятых одиночных методов. Меняет предложенный coordinator batch маршрут и требует отдельного пользовательского решения; восемь operation leaf остаются для одиночных команд, четыре самостоятельные Time leaf не меняются. Не назначать/регистрировать NodeId или выполнять batch через скрытую последовательность публичных prepare_*.

Proposed dataModel/world/settings/timeOperations/batch.py::PrepareTimeSettingsBatch(CalendarRecord){commands:tuple[HoursChange|CalendarCreate|CalendarUpdate|CalendarSelect|CalendarRemove|EpochCreate|EpochUpdate|EpochRemove,...],min1}. Reuse восьми existing request models; callbacks/method names/dict/новые зеркальные command payload не вводятся. Полное equality base всех команд (operation,capture,clock,budget) обязательно: один accepted источник, один effective_at. Base первой команды — reference только после непустого structural admission. SettingsBatchInputMismatch(CalendarRecord){request:PrepareTimeSettingsBatch,indices:tuple[nonnegative StrictInt,...],min1} перечисляет все отличающиеся base indices в порядке входа; это relation refusal до вычисления. SettingsBatchRefused(CalendarRecord){command_index:nonnegative StrictInt,reason:SettingsInvalid|CalendarBudgetExceeded|SettingsAnchorRequired|SettingsInUse} указывает первый исполнявшийся неуспешный command, сохраняет исходный concrete reason. Поле reason не BaseModel/Any; outer index не вписывается в чужой CalendarFieldIssue.path. Эти wrappers нужны для batch semantics/index, не копии settings/result. Общий отказ пустой/повреждённой команды — admission, не fake indexed result.

Команды выполняются в переданном порядке, без сортировки/параллельности/last-wins. Внутренний owning алгоритм применяет каждую к рабочему immutable WorldTimeSettings; последующая видит предыдущий кандидат. Состояние рабочее, не accepted capture: нельзя создавать TimeSettingsCapture/CalendarVersionRef, будто промежуточный after опубликован. Shared вычислительные helpers принимают явный working settings и неизменный clock point; для projection промежуточного кандидата требуется внутренний coordinate algorithm, а не поддельный publication-bound CalendarProjectionInput. Переиспользовать уже proposed CalendarCoordinateProjector из initial preparation после общего review, не вводить второй алгоритм. Extract/reuse helpers — отдельный implementation prerequisite: existing публичные single-method pipelines не вызываются batch как маршрутизируемые операции.

Каждый успешный промежуточный кандидат проходит полную semantic validation. Первый execution refusal прекращает зависимые следующие команды; независимая structural/base validation всего batch собрана ранее. Пример create→select разрешён; delete_epoch→delete_calendar разрешён при устранении ссылки; обратный порядок отказывает. Два update одного key выполняются последовательно; duplicate create отказывает; delete→update отсутствующего key отказывает. Финал возвращает один existing PreparedTimeSettingsChange: before=исходный capture.settings, after=последний валидный working candidate, operation/expected/effective_at исходные. Ни partial P, ни частичных sections/SQL нет; ровно одна section S2 после success. Identity/no-op before==after допустим как prepared result, но semantic policy записи no-op и changed settings receipt отдельно OPEN; нельзя молча объявить committed или пропустить Snapshot.

#### S4. Budgets, retry/cancellation и критерии

#### S4-A. Карта ответственности и критериев допуска к реализации

**Implementation evidence 2026-11-21, узкий срез typed diagnostic construction:** shared/candidate.issue теперь принимает CheckedPath вместо request+строкового пути; все его callers H/C/E/projected строят путь через FieldRef (bind_field выполняет CheckedPath.field). Existing тип/код/сообщения отказов сохранены. WorldOperationTests: 7 PASS, включая regression четырёх refusal paths, вложенного entry.anchor, immutable base и запрета последующей validation. Это не закрывает остальные пункты карты: единый selector для чтения значения/пути, классификацию origin по typed paths, aggregation и кандидатную revalidation проверять отдельно. Два широких unittest прогона без результата прерваны; full Time suite PASS не заявляется. Публичные batch/section API, DAG и storage не изменялись.

Scope: runtime settings preparation, её календарные зависимости, proposed batch/section и граница acceptance. Это карта проверки, не PASS реализации. Existing означает найденный код, proposed — только проект. Initial/branch lifecycle, activation, transport и concrete DAG nodes не входят в этот implementation-срез. Полные публичные Input/Output/Error одиночных методов — таблица SETTINGS-CONTRACT; batch — S3; producer — S2. Пути от backend/app. Отсутствие хотя бы одного evidence ниже означает OPEN, выявленное нарушение — FAIL; тесты не заменяют проверку callers и зависимостей.

| Класс / метод, статус и размещение | Единственная ответственность; допустимые зависимости и эффекты | Проверяемый PASS | Конкретный FAIL |
|---|---|---|---|
| WorldHoursSettingsPipelineOpenPipeline.prepare_hours_change; existing, application/worldData/timeSettings/preparation/hoursPipelineOpenPipeline.py | Подготовить изменение длины суток; owning validator/projector и локальные helpers, без IO | Проверены ключи replacements; calendars обходятся в capture order; explicit origin либо проекция; anchors сохраняют точные seconds/nanoseconds effective_at; весь кандидат валиден; before неизменён | Чтение нового capture/UTC, SQL, публикация, потеря наносекунд, произвольная смена порядка |
| WorldCalendarSettingsPipelineOpenPipeline.prepare_calendar_create; existing, preparation/calendarPipelineOpenPipeline.py | Подготовить добавление одной CalendarEntry | Duplicate key отказывает; остальные entries и исходный capture неизменны; кандидат полностью проверен | Upsert вместо create, частичный dict или запись в хранилище |
| Тот же класс, prepare_calendar_update | Подготовить замену одной entry, используя owning projection/validation | Сначала проекция старой версии, затем проверка replacement anchor, включая explicit; implicit origin сохраняет дату; SettingsAnchorRequired только при предусмотренной причине | Перестановка стадий, подмена любой ошибки на AnchorRequired, fabricated version |
| Тот же класс, prepare_calendar_select | Подготовить выбранный calendar key | Несуществующий key даёт typed отказ полной validation; другие настройки неизменны | Создание отсутствующего календаря, default вместо отказа |
| Тот же класс, prepare_calendar_remove | Подготовить удаление entry и необходимую замену selected | Existing distinct replacement; epoch references дают SettingsInUse; новая версия не содержит key, исходная содержит | Каскадное удаление эпох без команды, удаление истории, dangling references |
| WorldEpochSettingsPipelineOpenPipeline.prepare_epoch_create/update/remove; existing, preparation/epochPipelineOpenPipeline.py | Подготовить одну операцию с эпохой; validator и локальные helpers | Create отвергает duplicate; update/remove требуют existing key; полный candidate валиден; прочие records неизменны | Update создаёт запись, удаление календаря как побочный эффект, IO |
| shared/candidate.py::prepare; existing internal function | Проверить готовый candidate и собрать existing PreparedTimeSettingsChange; validator | expected/before/effective_at взяты из исходного base; refusal сохраняет все concrete issues или budget; успех только после validation | Выбор пользовательской операции, повторный read, commit, успешный P после отказа |
| shared/candidate.py::projected; existing internal function | Получить проекцию supplied base/key; локальные resolver/projector | Source/version соответствуют capture; concrete error mapping проверен; exception/cancellation не подавляются | Fresh/latest lookup, fake capture, управление batch/public stages; logging дублирует observing boundary §47 |
| shared/candidate.py::issue; existing internal function | Сформировать owning field diagnostic | Concrete CalendarFieldIssue и typed FieldRef/bind_field задают значение/путь одним источником; независимые issues агрегируются | Свободный строковый path, generic BaseModel error, ранний отказ скрывает независимые ошибки |
| WorldCalendarResolver.resolve_at; existing, timeSettings/reader.py | Выбрать entry/version в supplied capture; без IO | Membership, source и version соответствуют тому же capture | Independent latest read, создание evidence для неопубликованного кандидата |
| CalendarValidator.validate и validation.py::validated_indexes/_validate_definition; existing, application/time/calendar | Проверить семантику полного settings; CalendarIndex/Work, локальная aggregation | Все доступные независимые issues собраны в стабильном порядке; budget exhaustion явный; CalendarValidated содержит проверенный input | Fallback/default при semantic error, запись настроек, скрытый reset общего batch budget |
| CalendarProjector.project/resolve; existing, application/time/calendar/projection.py | Чистое преобразование supplied version и координат; CalendarIndex/Work | Scope/source проверены, точность и диапазон сохранены, round-trip допустимых значений, budget отказ явный | Получение settings из хранилища, advance мирового clock, выбор DAG-маршрута |
| Work.from_budget, rules.year_shape/matches; CalendarIndex.ordinal/locate/astronomical/label; Region.count; existing internal calendar classes/functions | Учёт ресурсов и календарный алгоритм; только значения/локальные вычисления | Один mutable Work принадлежит одному вычислению, не сохраняется в POJO/global; лимиты гранично проверены; счётчики batch не сбрасываются между командами; отрицательные годы/ordinal проверены | Shared mutable state между запросами, budget как world setting, перебор всей временной дистанции, ложный success при исчерпании |
| TimeSettingsBatchPipelineOpenPipeline.prepare_batch; proposed, путь S3 | Одна атомарная подготовка ordered commands к одному candidate; internal алгоритмы и общий Work | Полная base equality до исполнения; исходные индексы; следующая команда видит working candidate; первый dependent refusal прекращает исполнение; один итоговый P; бюджет cumulative | Вызов публичных prepare_* по dispatcher, merge в DAG, fake capture/version, partial success, reset бюджета |
| CalendarCoordinateProjector; proposed reuse initial design | Проекция неопубликованного candidate без publication evidence | До кода предъявлен единый exact internal input/result и доказано reuse календарного алгоритма; внешние project/resolve сохраняют контракт | Второй дублирующий алгоритм или маскировка candidate под CalendarProjectionInput; отсутствие exact контракта означает OPEN |
| TimeSettingsSectionPipelineOpenPipeline.prepare_section; proposed, S2 | Проверить отношение candidate к write context и упаковать native section | operation/publication/scope mismatches агрегируются в указанном порядке; один patch; unchanged payload; native header invariants проверены | Повторная settings preparation, SQL, Snapshot.apply, пропуск mismatch, чужие ошибки вместо owning relation issues |
| WorldTimeSettingsSectionHandler.validate/apply; proposed, timeSettings/integration/sectionHandler.py | Проверить accepted base и выполнить доменную запись под borrowed Snapshot scope | Все validate читают исходную publication до apply; writer связан с supplied scope; no-op changed=(); history/retention по принятому owner-контракту; rollback всех effects проверен | Собственный commit, target publication из догадки, чтение изменённого sibling как base, codec внутри handler |
| IWorldSettingsStateReader.read / IBoundWorldSettingsWriter.append / IWorldSettingsCommitBinding.bind; proposed, storage/statePort.py | Scoped read, append и binding соответственно; SQL только внутри доменных adapters | Тот же scope, assigned refs, before проверен против accepted state; транзакционный rollback/repeat-read evidence | Writer открывает отдельную транзакцию, DAG получает SQL/connection, изменение исторической строки |
| Settings section codec; proposed, exact класс/manifest до implementation freeze | Только encode/decode concrete native section и version validation | Round-trip, foreign root/version rejection, manifest closure; отдельный объект от handler | Commit/read в codec, handler.encode/decode, неподтверждённые numeric IDs; exact API отсутствует — OPEN |
| Existing factory.py constructors; composition | Собрать явные typed dependencies, не выполнить операцию | Возвращают нужный concrete public объект, не вызывают prepare/read/apply | Service locator/универсальный execute, скрытые defaults или workflow |
| DAG parent / operation leaf; внешний owner, только proposed mapping | Parent выбирает согласованный маршрут; leaf делает один public call | Exact Output→Input, полный refusal transport, producer не вызывается после отказа | Календарный расчёт, candidate merge, доступ к SQL, придуманные Time-agent NodeId |

**POJO gate.** Existing changes.py содержит восемь requests и SettingsPreparationBase; results.py — PreparedTimeSettingsChange и existing refusals. Они остаются единственной схемой соответствующих данных. Новые S2 wrapper/relations и S3 batch/indexed refusals допускаются только для дополнительных header/context/index semantics, не копирования existing полей. Для каждого нового POJO нужны strict admission, owning модуль, список полей, invariants, concrete error class и audit reachable types. Field errors — CalendarFieldIssue с typed path; relation errors не получают фиктивный field path. Admission не доказывает подлинность publication. Work — внутреннее состояние вычисления, не public POJO и не новая настройка.

**Evidence и текущие ограничения.** Прочитаны существующие H/C/E pipelines, shared candidate, validator и перечень calendar методов; таблица не утверждает полное ревью алгоритма CalendarIndex. Найдены отдельные обязательные проверки до рефакторинга: candidate.issue принимает string path; update классифицирует origin issues через срез строкового пути; projected эмитит логи внутри helper; candidates строятся через model_copy(update=...). Это наблюдения, а не разрешение молча менять публичные ошибки/порядок: проверить typed selectors, единственную observing boundary и полную revalidation candidate. До evidence критерий соответствующей строки OPEN. S3 exact coordinate-helper контракт, cumulative accounting, S2 admission и Snapshot no-op retention также OPEN. Запреты DAG и междоменных calls проверяются статически по imports/callers и spies отсутствующих побочных вызовов; поведение — meaningful regressions с несколькими независимыми errors, зависимыми commands, budget границами и immutable before. Public single-operation regression обязан сохранить result/error/order; изменения семантики сначала согласуются. Полный PASS возможен только после этих проверок, отдельно от интеграционной приёмки.

**Batch index convention (уточнение S3 для freeze wrapper).** Все indices и command_index — zero-based позиции в исходном commands, без фильтрации, сортировки или перенумерации. После structural admission непустого tuple эталон — commands[0].base. SettingsBatchInputMismatch.indices содержит ровно все i от 1 до len(commands)-1, для которых commands[i].base != commands[0].base, по возрастанию, без дубликатов; индекс 0 не включается. Сравнивается полный typed base (operation_id, capture, clock, budget), не только publication. Эталон — детерминированная convention сравнения, не доказательство доверенности первой команды. Проверка всех base заканчивается до выполнения первой команды; при mismatch preparation не начинается. SettingsBatchRefused.command_index указывает позицию первой команды, отказавшей при последовательном выполнении; concrete reason сохраняется без изменения, producer/assembly не вызываются. При одинаковых base SettingsBatchInputMismatch не создаётся. Пример: bases A,B,A,C дают indices=(1,3); одинаковые A,A,A — без mismatch. Эта convention уточняет существующий S3, не меняет принятый порядок.

CalendarBudget(max_rule_checks:Pos,max_year_patterns:Pos) — existing runtime execution input, не поля WorldTimeSettings/календаря. Значения задаёт caller/application composition; owning CalendarBudget structural validation проверяет корректность; Time algorithm расходует budget, исчерпание возвращает CalendarBudgetExceeded, не default. Неверный typed request/budget — Pydantic ValidationError; неверная configuration dependency типа — TypeError, неверное configuration значение — ValueError до запуска. Не записывать budget как настройку мира и не менять его при retry автоматически.

Для proposed batch budget общий на весь вызов: equality base.budget всех команд, cumulative rule_checks и year_patterns, без reset на каждой команде. Исчерпание относится к конкретному command_index. Для single операций сохраняется owning смысл существующего CalendarBudget, изменение текущего учёта молча не выполняется. Shared internal budget accounting для batch — implementation prerequisite; публичный POJO budget не мутируется и счётчики не выдаются за settings. Численные defaults/new limits этим пакетом не назначаются.

Prepare/section/batch детерминированы при одинаковых immutable inputs, без writes; повтор не принимает мир. Sync API не обещает preemptive interruption Python вычислений; cancellation до/после вызова и существующие checkpoints не подавляются, точная Engine cancellation boundary согласуется до runtime acceptance. Внутреннего retry-loop и fresh capture нет. Snapshot owning operation identity/replay относится к общей записи; failure stage не превращается в успешный partial batch.

**Матрица приёмки:** ownership — подтверждён explicit user source, REVIEW-FIX foreign-call finding для внутренних settings алгоритмов FAIL/отозван; одиночные signatures — PASS inventory, proposed target на reuse; S2 — OPEN пользовательская приёмка native wrapper/producer/error/manifest; S3 — OPEN выбор новой batch операции и её влияния на proposed orchestrator; S4 — PASS разделения owners в предложении, implementation accounting/cancellation OPEN. Классы H/C/E/producer/batch имеют одну preparation ответственность, IO отсутствует, данные POJO typed; перенос subject merge в DAG/подмена capture/вложенный Snapshot.apply — FAIL. Полный CRUD и integration не принимаются prepare-методами. На стороне координатора нужны freeze family/engine wrappers, write-flow mappings и общая приёмка; read_world/gameplay/legacy не добавляются.

**Evidence этого прохода:** прочитаны gen-dag-time-settings-method-contracts.md, существующие changes/results/read/budget POJO, три pipeline и shared candidate helper; git blame ownership; поиск backend не нашёл native settings patch/section/batch producer. Код/DDL/tests не выполнялись. WARN до будущих добавлений: preparation сейчас 5 immediate файлов (init+initial/hours/calendar/epoch); section+batch доведут до7. Перед реализацией согласовать размещение по связности; paths здесь reviewable proposal, не повод молча создать перегруженную папку. Новые numeric canonical IDs не назначались.

**REVIEW-FIX-2026-11-21 — исправленный вывод.** Settings producer не вызывает Snapshot.apply. Требование разорвать внутренние вызовы validator/projector отозвано как ошибка ревью: runtime settings operations принадлежат Time, несмотря на World в именах и путях. Действующая карта — SETTINGS-CONTRACT и S2–S4 выше. Отдельный initial маршрут PreparedInitialSettings→DAG→Time initial preparation сохраняется. Новые публичные части проходят DAG-координатора и решение пользователя; существующие настройки и восемь методов подготовки не отозваны.

**Оставшийся implementation-шаг — OPEN, не выполнен:** после приёмки реализовать native settings producer S2 и отдельно принятые части S3–S4. Существующие admission/settings.py, preparation/shared/candidate.py, hours/calendar/epoch pipelines сохраняют внутренние Time-owned алгоритмы; принудительный caller cutover через DAG для них не требуется. resolve_world_time_settings сохраняет structural resolution и semantic validation. Для initial отдельно выполнить принятый вариант А с существующим PreparedInitialSettings. DoD: exact Input/Output/Error и consumer trace, сохранённые порядок и ошибки одиночных операций, отсутствие foreign public calls, проверенные candidate/section/transaction границы. Подготовка не закрывает durable CRUD; runtime readiness не заявляется.

**Композиция папок — WARN, не блокер:** dataModel/time/results имеет 2 immediate файла; planned section.py/commit.py/refusal.py/initialRead.py доводят число до 6. Для application/time/encoding совокупная карта sectionCodec/stateCodec/manifest/initialStateCodec/initialStateManifest/__init__.py также содержит 6 файлов. Предупреждение передано пользователю при ревью. До добавления пересчитать actual inventory и проверить связность групп (арифметика, commit, initial read/encoding); старые counts §6/§41 не считать окончательными. Этот review fix не назначает новые пути и не переносит файлы автоматически.

**Актуальная граница после ревью, 2026-11-21.** DAG вызывает выбранную публичную Time settings preparation; validation/projection внутри неё остаются доменным алгоритмом. Затем DAG вызывает producer owning section → публичную assembly → публичный Snapshot.apply. Producer не применяет PatchSet и не подтверждает commit. SQL пишет доменный handler под borrowed scope Snapshot. Exact proposed producer приведён в S2; его приёмка, handler/codec и интеграция остаются OPEN. Новые concrete DAG nodes не назначаются. Пути далее от backend/app.

**Чтение, существующие классы.** Все методы таблицы асинхронные.

| Класс и файл | Метод и конкретный результат |
|---|---|
| TimeReader, `application/time/reads/reader.py` | `read_current(CurrentTimeRead) → TimeCapture \| TimePublicationConflict \| TimeInactiveTimeline \| TimeStateUnavailable` |
| тот же | `read_pinned(WorldPublicationRef) → TimeCapture \| TimeStateUnavailable` |
| тот же | `read_historical(HistoricalTimeRead) → HistoricalTimeCapture \| TimeStateUnavailable` |
| WorldTimeSettingsReader, `application/worldData/timeSettings/reader.py` | `read_current(TimeSettingsRead) → TimeSettingsCapture \| SettingsConflict \| SettingsNotFound` |
| тот же | `read_historical(HistoricalTimeSettingsRead) → HistoricalTimeSettingsCapture \| SettingsNotFound \| SettingsSnapshotNotFound` |

Settings capture возвращает полные WorldTimeSettings и versions. Для отдельного календаря вызывающий выбирает ключ из capture.settings.calendars через entry_for, для эпохи — из capture.settings.epochs. Обе операции читают из той же версии. Для календарных месяцев, сезонов, дней недели, частей суток, правил и anchor единица записи — CalendarEntry целиком через update_calendar.

<details><summary>SUPERSEDED: предложение TimeSettingsWriteOpenPipeline с вложенным Snapshot.apply</summary>

**Исторический proposal, не действующий публичный контракт.** Публичный класс `TimeSettingsWriteOpenPipeline`, файл `application/worldData/timeSettings/writes/settingsWriteOpenPipeline.py`; интерфейс `ITimeSettingsWriteOpenPipeline` в том же модуле. Все методы ниже async. Для типизированного запроса используется frozen strict `SettingsWrite[C](change: C, publication: SettingsWritePublication)`, файл `dataModel/world/settings/timePublication/writeRequest.py`. Закрытые специализации C по строкам таблицы. Существующие типы change определены в `dataModel/world/settings/timeOperations/changes.py`. У каждого есть base:SettingsPreparationBase с operation_id, capture, clock и budget.

| Метод класса | Тип запроса | Дополнительные поля change | Результат |
|---|---|---|---|
| set_hours_per_day | SettingsWrite[HoursChange] | hours_per_day:Pos, anchors:tuple[CalendarAnchorReplacement,...] | W либо SettingsAnchorRequired |
| create_calendar | SettingsWrite[CalendarCreate] | entry:CalendarEntry | W |
| update_calendar | SettingsWrite[CalendarUpdate] | entry:CalendarEntry | W либо SettingsAnchorRequired |
| select_calendar | SettingsWrite[CalendarSelect] | calendar:Key[WorldCalendarRegistry] | W |
| delete_calendar | SettingsWrite[CalendarRemove] | calendar и replacement:Key[WorldCalendarRegistry] | W либо SettingsInUse |
| create_epoch | SettingsWrite[EpochCreate] | epoch:WorldCalendarEpoch | W |
| update_epoch | SettingsWrite[EpochUpdate] | epoch:WorldCalendarEpoch | W |
| delete_epoch | SettingsWrite[EpochRemove] | epoch:Key[WorldCalendarEpochRegistry] | W |

W — сокращение таблицы для точного union `SnapshotApplyResult | SettingsInvalid | CalendarBudgetExceeded`. SettingsInvalid и SettingsAnchorRequired/SettingsInUse — отказы подготовки до SQL. `SettingsWritePublication(turn_id: positive strict int, expected_players: tuple[PlayerHeadExpectation,...], preparation_fingerprint: RevisionHex, format_version: FormatVersion)` размещается рядом с SettingsWrite. Эти поля приходят от владельца runtime-контекста. operation_id и expected_world берутся из change.base, world_uid/timeline_id из его проверенного capture/clock. Правила версии и ключа секции задаёт зарегистрированный контракт §37.

Публичный метод записи отвечает за один запрос изменения настроек. Домен подготавливает PreparedTimeSettingsChange и предоставляет секцию WorldTimeSettingsSection. Транзакционный binding одиночной записи применяет PatchSet[WorldTimeSettingsSection] через штатный IWorldSnapshotApply.apply. Доменный section handler пишет SQL в полученном CommitScope, Snapshot ведёт ledger и завершает транзакцию. Публичный метод возвращает SnapshotApplyResult после завершения apply. Критерий успешной записи — category=COMMITTED и committed:SnapshotCommitRefs с publication и world_snapshot. CONFLICT/REJECTED содержат diagnostics. При неизвестном исходе действует recovery по прежнему operation_id и fingerprint. Входные POJO не содержат connection, repository, CommitScope или callback.

</details>

**Одиночное изменение и составное действие.** DAG передаёт готовые owning sections в assembly и вызывает Snapshot.apply один раз. Settings preparation возвращает PreparedTimeSettingsChange, отдельный producer S2 — секцию; каждый может вернуть свой typed refusal. Snapshot возвращает terminal result после общей transaction. Одиночный вызов не является исключением из запрета foreign public calls. prepare_advance не обязательный шаг записи: IC-1 принимает готовый proposal. Исторические SettingsWrite/SettingsWritePublication не реализовывать как обходной writer. Восемь пользовательских операций сохраняются; отозван только возврат SnapshotApplyResult из доменного producer. Durable CRUD остаётся OPEN.

**Жизненный цикл часов и настроек.** Создание корневых часов и начальных настроек происходит один раз в операции старта мира через initial bindings §§20, 34, 37. Часы активной ветки продвигаются через `TimeAdvancePipelineOpenPipeline.prepare_advance(PrepareAdvance)` в `application/time/changes/advancePipelineOpenPipeline.py` и принятие TimeAdvanceSection. Произвольное удаление часов и всего WorldTimeSettings противоречит инварианту активной ветки (§§10, 30). Удаление календаря/эпохи изменяет следующую версию; удаление последнего календаря отклоняется. Физическая очистка исторических строк принадлежит retention lifecycle §44.

**Приёмка.** Для каждого сценария записи через DAG проверить success через повторное read_current по committed.publication и read_historical на старом snapshot. Для delete проверить отсутствие ключа в новой версии и его наличие в старой. Для конфликтующего base, повтора operation_id и rollback всей группы проверить SQL и terminal outcome. До этих проверок статус durable CRUD остаётся OPEN.

<details><summary>История ревью и предложений GEN до уточнения границы Time. Статусы и маршруты ниже отражают прежнюю трактовку.</summary>

## Блокеры архитектурной приёмки (2026-11-09)

**Статус плана и реализации — BLOCKED.** Для повторной приёмки закрыть все четыре пункта. Основание — [обязательные критерии приёмки плана любого домена](../rules/dag-generator-interface.mdc#обязательная-приёмка-плана-любого-домена).

1. **P1 · Прямые вызовы World → Time (§§31, 36.3, 38).** World admission вызывает `CalendarValidator.validate`, а World preparation вызывает публичные `project` и `validate` через DI. Условие снятия — план и фактические callers показывают возврат результата World в DAG, прямой вызов DAG → Time и передачу типизированного результата следующей операции. Проверить также вложенные вызовы из общих helpers. [Admission](../../backend/app/application/worldData/timeSettings/admission/settings.py) · [Preparation](../../backend/app/application/worldData/timeSettings/preparation/shared/candidate.py)
2. **P1 · Выбор маршрута и скрытый запуск (§§30, 36, 47).** В `prepare_hours_change` наличие replacement origin определяет запуск цепочки `resolve_at → project`. Вложенный `projected` также эмитит события Time при отказе, отмене и fault. Условие снятия — для входов с replacement и без него проследить выбор ветви в DAG, прямых callers каждой публичной операции и единственную точку эмиссии по §47. [Hours pipeline](../../backend/app/application/worldData/timeSettings/preparation/hoursPipelineOpenPipeline.py) · [Вложенная цепочка](../../backend/app/application/worldData/timeSettings/preparation/shared/candidate.py)
3. **P2 · Граница контракта и реализации (§§11, 30, 38).** Фабрики World settings принимают конкретные `CalendarValidator` и `CalendarProjector` и возвращают конкретные реализации пайплайнов. Условие снятия — для каждой операции сверить владельца, caller, публичные Input/Output/Error и реализацию за контрактом. Проверить, что замена внутреннего алгоритма сохраняет контракт caller. [Фабрики World settings](../../backend/app/application/worldData/timeSettings/factory.py)
4. **P2 · Ответственность классов и утверждённый порядок (§§8, 30, 31, 38).** Карта файлов не даёт индивидуальных критериев приёмки и признаков нарушения для каждого задействованного класса, включая `Region` и `CalendarIndex`. Для смены длины суток и обновления календаря отсутствует согласованный маршрут вложенных операций. Условие снятия — дополнить карту ролями, зависимостями, эффектами и проверками по каждому классу. Указать источник утверждённого порядка, типы передаваемых фактов и условия запуска стадий, затем сверить с ним обе фактические цепочки. [Календарный индекс](../../backend/app/application/time/calendar/ordinal.py) · [Обновление календаря](../../backend/app/application/worldData/timeSettings/preparation/calendarPipelineOpenPipeline.py)

Локальная проверка `prepare_advance` подтверждает чистую подготовку proposal. Для сквозной приёмки требуется свидетельство прямого production-вызова из DAG.

### Утверждённые маршруты перед исправлением (§§30, 36, 38)

Мастер подтвердил порядок 2026-11-09, включая обязательную проекцию старой версии при обновлении определения с явным anchor. Эта таблица задаёт целевой порядок и уточняет §§30, 36 и 38 в части владельца вложенных вызовов. Владелец выбора каждой следующей публичной операции — DAG.

| Операция | Порядок вызовов и передаваемые данные |
|---|---|
| Приём полного документа | World выполняет structural admission по ResolveContext и возвращает WorldTimeSettings либо диагностику. DAG передаёт настройки и budget в Time.validate. При CalendarValidated DAG выдаёт проверенные настройки. При CalendarInvalid DAG передаёт issues исходной границе отчёта с тем же контекстом. CalendarBudgetExceeded возвращается вызывающему. |
| Смена длины суток | World проверяет ключи и уникальность replacements. DAG обходит календари в порядке исходного capture. Для явной замены используется переданный origin. Для остальных ключей DAG вызывает World.resolve_at, затем Time.project на base.clock.point. World проверяет допустимость полученного часа и возвращает origin либо SettingsAnchorRequired до обработки следующего календаря. После сбора origins World строит полный кандидат. |
| Обновление календаря | DAG вызывает World.resolve_at и Time.project для изменяемого ключа **до** проверки replacement, включая случай явного anchor. World проверяет координату явной замены либо переносит спроецированный origin на effective_at и строит кандидат. Это сохраняет приоритет отказов действующего метода. |
| Общий конец подготовки | DAG передаёт полный кандидат в Time.validate. World получает результат той же проверки и исходный base. Успех даёт PreparedTimeSettingsChange. Ошибки дают SettingsInvalid, а при update с переносом origin и исключительно ошибках этого origin — SettingsAnchorRequired. Бюджет и отмена передаются по принятому контракту. Принятие proposal принадлежит отдельному вызову Snapshot. |

При разделении стадий DAG должен переносить вместе operation_id, исходные capture/version, effective_at и кандидат. Критерий для новых POJO — отказ при подмене результата проекции или валидации данными другой операции, версии или кандидата. Логирование вызова Time выполняет его наблюдающая граница по §47.

| Класс или группа | Ответственность и проверка | Признак нарушения |
|---|---|---|
| WorldCalendarResolver | Выбирает CalendarVersionRef из заданного capture. Проверить current и historical на одном ключе. | Скрытое чтение latest или запуск Time.project. |
| CalendarProjector, CalendarValidator | Чистые операции Time над заданными World POJO и budget. Проверить раздельные исходы каждой операции. | Запись настроек или запуск World CRUD. |
| Region | Считает дни внутри одной области по её префиксам. Проверить физические и недельные дни на границе области. | Выбор версии календаря или операции DAG. |
| CalendarIndex | Строит индекс из определения в пределах Work, переводит ordinal и дату. Проверить round-trip на отрицательных и положительных годах и исчерпание budget. | Чтение публикации или применение настроек мира. |
| WorldHoursSettingsPipelineOpenPipeline, WorldCalendarSettingsPipelineOpenPipeline | Формируют World-кандидат из явно переданных фактов. Для обеих ветвей проверить координату anchor, source и отсутствие записи. | Вложенный вызов Time или эмиссия событий Time. |
| WorldEpochSettingsPipelineOpenPipeline, WorldInitialTimeSettingsPipelineOpenPipeline | Подготавливают соответственно изменение эпох и начальные настройки по входным POJO. Проверить принадлежность ключей и явный captured_utc. | Самостоятельный вызов Time.validate либо получение текущего времени из системных часов. |

**Сверка типов после утверждения порядка.** Для admission структурная стадия World принимает полный wire-документ и ResolveContext, возвращает WorldTimeSettings либо существующий UnresolvedModelError. Затем DAG формирует ValidateCalendarInput(settings, budget). CalendarValidated несёт проверенные settings, CalendarInvalid — issues для исходного ResolveContext, CalendarBudgetExceeded — исчерпанный бюджет. DAG возвращает settings вызывающему только после CalendarValidated. Существующий resolve_world_time_settings объединяет эти стадии. При переходе его одношаговый публичный контракт и callers должны быть заменены вместе, чтобы существующий вызов не получил структурно корректные, но семантически недопустимые настройки.

Для изменения настроек SettingsPreparationBase уже содержит operation_id, capture, clock и budget. CalendarProjection содержит point и CalendarVersionRef, но source операции находится в CalendarProjectionInput.resolved. CalendarInvalid содержит только issues. Следовательно, передачу этих результатов между стадиями нужно привязать к исходным входам в контракте DAG. Одна проверка совпадения point не обнаружит подмену версии, а одни issues не идентифицируют отклонённый кандидат.

Приёмочные сценарии маршрута: (1) смена часов с явной заменой — ноль проекций для соответствующего ключа; (2) без замены — ровно одна проекция от base.clock на этот ключ; (3) обновление с явным anchor и отказом старой проекции — отказ проекции до проверки anchor; (4) результат другой операции, версии или кандидата — отказ до формирования proposal. Для каждого сценария требуется проверка последовательности фактических публичных вызовов и кратности событий §47.

**Рабочий контракт для проектирования bindings.** Кандидат до проверки имеет отдельный тип `WorldSettingsCandidate(base: SettingsPreparationBase, after: WorldTimeSettings)`. Его производит World; только стадия завершения создаёт PreparedTimeSettingsChange. Для проверки DAG передаёт Time существующий ValidateCalendarInput с after и base.budget. На возврате успеха World проверяет равенство CalendarValidated.settings и candidate.after. Идентичность invocation для одинаковых по значению входов и принадлежность отказа CalendarInvalid к конкретному вызову проверяет DAG по связи input/output. Присваивание operation_id к уже полученному результату в World такой гарантии не даёт.

Для проекции DAG сохраняет CalendarProjectionInput рядом с результатом того же вызова. При передаче их в World проверяются capture == base.clock, point == base.clock.point, resolved.source == base.capture.source и совпадение calendar/version с записью этого ключа в base.capture. Успешная проекция должна совпадать с переданным входом по point и version. Для ветви replacement World получает исходный CalendarAnchorReplacement. Такое разделение позволяет сохранить оба утверждённых маршрута без передачи project/validate как вызываемых зависимостей в World.

**Проверка связывания CALL в DAG (2026-11-09).** Для маршрута через CALL использовать штатный адрес дочернего вызова. Внутри execution координатор записывает caller_invocation_id, caller_step и call_key при dispatch, а при resume собирает результаты только детей этого родителя и завершившегося шага. CallResults.get(key, target) проверяет ключ, объявленный target и тип возвращённого значения. При replay той же группы координатор проверяет набор ключей, continuation, target и сериализованный input. [Координатор](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py) · [Контракт возврата](../../backend/app/application/engine/contracts/invocation/resumeEvent.py)

| Класс | Ответственность, зависимости и эффект | Проверка и критерий отказа |
|---|---|---|
| CallRequest, CallGroup | Задают типизированные input и target с ключом, уникальным внутри группы. Создание формирует данные dispatch. | Два запроса с одним ключом отклоняются до запуска. Равные payload допустимы при разных ключах. |
| InvocationCoordinator, InvocationRecord | Координатор назначает invocation_id и записывает родителя, шаг, ключ и вход в запись исполнения. При resume связывает terminal каждого ребёнка с его ключом. | При двух ключах и одинаковом входе записи различны; идентичный replay использует прежние записи. Нарушение — выдача terminal из другого родителя или шага. |
| ReturnedCall, CallResults | Хранят адресованный результат завершившегося шага и выдают его по объявленной паре key/target. | Отсутствующий key, другой target и несовместимый тип должны отклоняться. Binding обязан запросить ключ именно той операции, результат которой передаёт. |
| CalendarProjectionInput, CalendarProjection | Первый хранит pinned source, версию и точку, второй — вычисленные дату, время, точку и version ref. Оба передаются как данные. | Для World completion проверить соответствие base, календаря, точки и версии по условиям выше. Отказ при смешении источников. |
| ValidateCalendarInput, CalendarValidated, CalendarInvalid, CalendarBudgetExceeded | Контракт чистой проверки кандидата и бюджета. Success несёт settings, invalid — issues, exhausted — budget. | Передать результат того же вызова. Ошибка бюджета, доменный отказ и успешная валидация должны оставаться различимыми. |

Доказательство уровня engine: прошли test_bad_group_and_incompatible_restore и test_join_and_fencing; отдельная проба InvocationCoordinator.accept на одинаковом target и payload дала ключам first/second разные invocation_id, повторный dispatch сохранил оба ID. Это проверяет адресацию. При двух существующих ключах одного target выбор неверного ключа самим binding типобезопасен; нужен отдельный тест Time binding с различимыми исходами и проверкой соответствия operation_id. CalendarInvalid — CalendarRecord; CallFailure принимает объявленный NodeError. При определении GEN-контракта требуется явно зафиксировать представление доменного отказа (например, вариант типизированного output) и возврат в исходный ResolveContext.

### Контракты World-стадий и возврата из GEN CALL (проект для приёмки, 2026-11-09)

Ниже даны предлагаемые доменные сигнатуры для утверждённых маршрутов admission, hours change и calendar update. Все новые записи строгие, frozen, extra-forbid. Имена операций обозначают публичные методы владельца. Состав нод, их карточки, соответствие операциям, регистрации и связи определяются только при совместном проектировании GEN с мастером.

**Общие данные.** World во всех стадиях использует исходный SettingsPreparationBase. Для успешной проекции DAG передаёт World запись `ProjectedAtBase(input: CalendarProjectionInput, output: CalendarProjection)`. World проверяет совпадения capture, source, point, calendar и version, перечисленные выше. Для самой стадии завершения `CheckedCandidate(candidate: WorldSettingsCandidate, input: ValidateCalendarInput, outcome: CalendarValidated | CalendarInvalid)` требует input.settings == candidate.after, input.budget == candidate.base.budget и для успеха outcome.settings == candidate.after. Принадлежность результата именно этому CALL проверяется в GEN до сборки записи. Нарушение связности входов возвращает SettingsInvalid с путём к несовместимому полю.

| Стадия и владелец | Вход → результат | Что проверяется или передаётся дальше |
|---|---|---|
| World.admit_settings | Полный JSON-документ и исходный ResolveContext → WorldTimeSettings; структурный отказ UnresolvedModelError | Общий resolver применяет политику validate/runtime ровно один раз. ResolveContext принадлежит вызывающей границе. Через CALL проходит immutable документ либо уже допущенный POJO; изменяемый report в checkpoint не передаётся. |
| World.check_hours_change | HoursChange → HoursChange либо SettingsInvalid | Проверить уникальность anchor replacements и наличие всех ключей до первого resolve_at. Порядок обхода задаётся capture.settings.calendars.entries. |
| World.resolve_at, Time.project | ResolveCalendarAt → ResolvedCalendarAt либо SettingsInvalid; затем CalendarProjectionInput → исходы §29.4 | DAG строит второй вход из первого успеха, base.clock и base.budget. При отказе resolve_at проекция не запускается. |
| World.origin_for_changed_hours | `ProjectedHoursInput(change: HoursChange, projection: ProjectedAtBase)` → CalendarAnchorReplacement либо SettingsAnchorRequired либо SettingsInvalid | Проверить связность с change.base и отсутствие явной замены для этого ключа. Час вне новых суток даёт SettingsAnchorRequired до следующего ключа. Иначе вернуть ключ и CalendarOrigin из проекции. |
| World.build_hours_candidate | `HoursCandidateInput(change: HoursChange, origins: tuple[CalendarAnchorReplacement,...])` → WorldSettingsCandidate либо SettingsInvalid | DAG передаёт ровно один origin на календарь в порядке capture; явные замены равны исходным. World проверяет покрытие и привязывает origins к base.clock.point с наносекундной точностью. |
| World.build_update_candidate | `UpdateCandidateInput(change: CalendarUpdate, previous: ProjectedAtBase)` → WorldSettingsCandidate либо SettingsInvalid | previous обязателен для обеих ветвей. Только после успешной проекции World проверяет явный anchor либо переносит прежние дату и время. Candidate.base == change.base. |
| Time.validate | ValidateCalendarInput → CalendarValidated либо CalendarInvalid либо CalendarBudgetExceeded | Для admission проверяются settings первой стадии. Для обеих операций изменения проверяется полный candidate.after. Исчерпание бюджета завершает маршрут. |
| World.finish_hours_change | CheckedCandidate → PreparedTimeSettingsChange либо SettingsInvalid | При успехе operation_id, expected, before и effective_at берутся только из candidate.base. При отказе сохраняются типизированные issues. |
| World.finish_calendar_update | `FinishUpdateInput(update: UpdateCandidateInput, checked: CheckedCandidate)` → PreparedTimeSettingsChange либо SettingsInvalid либо SettingsAnchorRequired | Проверить равенство base и ключ изменённой записи. Только при переносе прежнего origin и отказах исключительно по origin изменённой записи вернуть SettingsAnchorRequired с update.previous.output.time. Смешанные причины сохраняются в SettingsInvalid. |

**Требование к передаче результата.** При передаче через GEN должны сохраняться конкретный тип доменного исхода, его данные и принадлежность исходному вызову. Перечень исходов задаётся публичной операцией Time или World. Выбор транспорта и формы контракта ноды принадлежит совместной приёмке GEN с мастером.

**Сверка существующего движка.** На регистрации из tests/dag_typing/invocations/test_world_calls.py два CALL с одинаковыми target и input завершены в обратном порядке. Попытка finish с identity соседнего вызова отклонена как stale RETURN attempt. После encode/decode checkpoint, ready и event оба результата прочитаны по исходным ключам: first → CallFailure, second → CallCancelled. Проверен механизм движка на тестовых исходах.

**Граница отчёта после восстановления.** ResolveContext хранит режим, validate_only, collect_only, location, schema_id и изменяемый ResolveReport. В просмотренном production-коде engine/API отсутствует привязка контекста World settings к восстановленному CALL. Для живого запроса отчёт принадлежит исходной границе admission. Для возобновления после рестарта остаётся согласовать с владельцем этой границы хранение политики запроса, адрес получателя и защиту от повторной доставки диагностики. Одного успешного decode terminal для этого недостаточно.

**Возврат.** Перед dispatch родительская continuation сохраняет исходный запрос, стадию, ожидаемый CallKey и, для обхода, индекс календаря. При resume DAG читает CallResults.get по сохранённому ключу и объявленному target. На CallSuccess он разбирает конкретный kind. При admission CalendarInvalid.issues передаются в исходный отчёт по его ResolveContext. При изменении настроек CalendarInvalid из проекции даёт SettingsInvalid с теми же issues; source/scope mismatch и overflow идут в SettingsInvalid с причиной и путём к связанному входу. Budget передаётся неизменным. CallCancelled и CallRuntimeFailure обрабатываются существующим lifecycle движка. Для одинаковых входов с разными ключами binding-тест должен намеренно переставить ответы и показать, что payload из чужого слота не попадёт в World completion.

**Порядок поставки.** Сначала сверить предложенные типы и перенос контекста отчёта с владельцем GEN, затем дополнить карту классов конкретного binding и его карточку. До cutover проверить все исходы по таблице, включая смешанную диагностику и отмену. Публичный старый путь мигрируется вместе со всеми callers. Доказательством снятия P1 служит трасса реальных вызовов из DAG по обеим ветвям. Четыре блокера остаются открыты.

</details>

## Выполнение изолированного core (2026-11-03)

### Ревью политики данных Time / World settings (2026-11-05)

Основание — [error-contracts-1, O05 и EC-11](error-contracts-1.md), [общая политика данных](../../docs/tz_runtime_world_edit_policy.md) и уточнение мастера о двух режимах. Это ревью текущего поведения; миграция диагностики и подключение runtime resolver предстоят.

| Вход | validate | runtime — целевой контракт |
|---|---|---|
| Допустимое значение или отсутствующее поле со штатным default | Принять по POJO | То же значение. Например, отсутствующие hours_per_day → 24 и from_minute → 0 без WarningError. |
| Явное недопустимое значение | Вернуть типизированную диагностику с кодом и путём | Общая граница пишет WarningError и применяет объявленный для этого случая fallback. Например, для ошибочной минуты нужно явно разрешить fallback 0; один DefaultWhenMissing такого разрешения не даёт. |
| У обязательного поля или ссылки нет допустимого fallback | Вернуть точную причину | Записать WarningError и оставить зависимую операцию unresolved. Для авторского календаря требуется явный origin. |

**Реализовано после ревью.** Для полного WorldTimeSettings публичная граница resolve_world_time_settings использует ResolveContext, общий resolver и CalendarValidator. Явные ошибки hours_per_day/from_minute в runtime разрешены в POJO defaults (24/0), с WarningError; validate возвращает структурированные ошибки. Остальные поля требуют валидного значения. После замены выполняется полная семантическая проверка. CalendarFieldIssue содержит enum-код и ValidatedFieldPath; независимые календарные проверки используют ValidatorAggregationHelper. Проверены парные входы и число событий. Подключение к production binding остаётся отдельным этапом.

Проверка 2026-11-05: 29 тестов Time и 14 адресных тестов jsonValidation resolve прошли; Pyright по Time, World settings и изменённому общему resolver — 0 ошибок и предупреждений.

**Исходные находки ревью до исправления.**

1. Подтверждён сбой validate при неизвестном selected: CalendarValidator конструирует базовый FieldPathError и выбрасывает TypeError вместо CalendarInvalid. Та же конструкция есть в WorldCalendarResolver и preparation/shared/candidate. Потребитель prepare_calendar_update индексирует path как tuple, хотя теперь это ValidatedFieldPath. Нужны конкретная доменная ошибка с enum-кодом и проверяемым путём по контракту общего carrier.
2. CalendarValidator прекращает проверку на первом InvalidCalendar. Для validate требуется накопить независимые ошибки, например в двух календарях. Производные проверки следует пропускать, если для них не разрешены исходные поля.
3. Для настроек Time найден общий sink WarningError в jsonValidation, но не подтверждена связка resolver → зарегистрированная причина → fallback → итоговый WorldTimeSettings. В текущих POJO defaults описывают отсутствие поля. До реализации нужна полевая матрица допустимых замен для явных ошибок. Проверять парой входов в обоих режимах: код/путь, фактическое значение и ровно одно runtime-событие. Чистая арифметика и prepare_advance продолжают возвращать свои доменные исходы.

**Результат функциональной проверки изолированного ядра.** Изолированные T3-A, T3-C, подготовка T4 и операции World settings проверены по §§10–11, 29–33, 36 и 38. Все 25 тестов Time прошли. Pyright по dataModel/time, dataModel/world, application/time и application/worldData/timeSettings — 0 ошибок и предупреждений.

Time предоставляет арифметику, календарную валидацию, project/resolve и чистый prepare_advance с типизированными результатами и отказами. World владеет настройками и их подготовкой. Чтение делегируется закреплённым source ports. Проверка импортов не выявила прямых зависимостей этих пакетов от DAG engine, БД, логгера, Physics или actionCore.

Для §32 обе операции project/resolve сверены с независимым посуточным перечислением в годах −25…25 при сочетании YEAR_RANGE, модулей 3 и 5 и RESET_AT_YEAR. Проверены оба лимита бюджета, неизвестный дискриминатор правила на JSON-входе и CalendarTimeOverflow при выходе на 1 нс за каждую границу TimePoint.

Политика STANDARD для суток в 1–3 часа согласована и реализована согласно таблице в ТЗ Time. PeriodEntry.from_minute задаёт минуту начала с default 0 при отсутствии. Открыты внешние контракты §§45–47. Приёмка изолированного core не закрывает T5: production read, атомарное принятие Time и effects, retry/restore/branch, emitter и cutover требуют отдельных интеграционных проверок.

**Уточнение T5 от 2026-11-05.** DAG собирает Time proposal и последствия того же действия от общей исходной публикации в один `PatchSet` и вызывает публичный `IWorldSnapshotApply.apply`. Snapshot владеет общей транзакцией, записью секций и CAS. Отказ секции или конфликт головы откатывает всю группу. Для обычного продвижения передача назначенной публикации через `SnapshotApplyContext.next_publication` уже реализована в Snapshot. По Time остаются интеграция секции и проверка атомарности на доменных таблицах (§44). Порядок записи и проверки внешних ключей относится к реализации этой транзакции.

**Решение о частях суток, 2026-11-05.** Части суток принадлежат календарю World и настраиваются как N+1 записи существующего CalendarPeriodRegistry. Для обычного 24-часового мира принят земной набор по умолчанию. Сезонное изменение соотношения дня и ночи по дню внутри сезона выделено в будущее расширение. Действующий projector использует фиксированные from_hour. [ТЗ Time](../../docs/tz_time.md#части-суток)

Отложенный шаг: реализовать настраиваемую мастером мира зависимость границ периодов от дня внутри сезона. Приёмка — два мира могут задать разное поведение на одной календарной дате; историческая проекция использует настройку своей версии. До реализации согласовать типизированный контракт World и правила вычисления Time.

<details><summary>История проверок отдельных срезов</summary>

По запросу мастера реализованы T3-A, pure T3-C и подготовка T4. Действующее ТЗ — [tz_time.md](../../docs/tz_time.md). Ранние запреты кода относятся к документальной итерации. T2-TZ синхронизирован для шкалы, авторских календарей, владения World и публичных операций. Ordinal 0 — первый день астрономического года 0, modulo использует year − offset. Для STANDARD приняты четверти суток при H ≥ 4; прежний единственный Day в §33 заменён.
Прямые API (§§10–11, 20, 29–30, 36, 38) проверены для арифметики, advance, bind/rebind, календарной валидации, project/resolve, World resolver и восьми операций подготовки настроек. Time/World readers делегируют закреплённым source ports. Фабрики соединяют зависимости; Time готовит только proposal, World проверяет candidate, выбор операций остаётся у DAG.
Проверки: 14 unittest ядра, compileall, Pyright по четырём пакетам (0 ошибок). Отдельно 7 существующих тестов canonical encoding. Чтение проверено с тестовыми источниками. T5/интеграция ожидают контрактов §45; registration и emitter §47 остаются интеграционными. prepare_initial проверен для AUTHORED и STANDARD: русские подписи, понедельник, обычные сезоны по месяцам и четыре периода. Перевод по языку пользователя вне Time. Для STANDARD с 1–3 часами политика отдельно OPEN (SettingsInvalid).

T4, дополнение §§20/34: реализован `PublicationTimeState(publication, state)`. Headless publication и унаследованный head покрыты тестом, как и отказы для другого мира, неактивной ветки и незапущенного gameplay. 15 тестов Time прошли, Pyright на dataModel/time и application/time без ошибок. Production-чтение под CommitReadScope остаётся открытым.

T5, состояние на 2026-11-03 до реализации assigned publication: передача publication обработчику была открыта. Актуальный статус обычного продвижения приведён выше в уточнении от 2026-11-05. Контракт ветвления рассматривается отдельно в §34.

T3-C, §29.3: календарный индекс рассчитывает период отдельно в каждой области YEAR_RANGE. Проверена проекция разовой вставки с modulus 10^30 при бюджете в три класса годов; при двух классах возвращается CalendarBudgetExceeded. Прогон Time: 16 тестов, Pyright для application/time и dataModel/time без ошибок.

T3-C, матрица §32: проверена повторяющаяся дата при реформе календаря. На двух заданных версиях World resolver и Time projector возвращают разные точные координаты для одной даты и времени; исторический capture с текущей версией даёт CalendarSourceMismatch. Проверка изолирована от записи Snapshot. Все 17 тестов Time прошли.

T3-C, матрица §32: проверены обе границы для нестандартной длины суток с ненулевым начальным часом. Через prepare_initial → resolve_at → project → resolve прибавление одной секунды даёт следующий день 00:00:00 при H=10 и тот же день 24:00:00 при H=30. Обратное преобразование в обоих случаях возвращает точную координату +1 s. Все 18 тестов Time прошли.

T3-C, §32: конфликт REMOVE_SPAN/REPLACE_SPAN после удаления цели проверен через CalendarValidator и World prepare_calendar_update. Исправлен пропущенный сегмент definition в диагностике. Оба отказа указывают на конфликтующее правило, исходные настройки сохранены. Прошли 19 тестов Time, Pyright по application/time и worldData/timeSettings без ошибок.

T3-C / World preparation, §32: сокращение авторских суток с 24 до 12 часов проверено при 18:00:00.123456789. Без замены возвращён SettingsAnchorRequired; повтор с явным origin подготовил изменение на той же физической координате с сохранением наносекунд. Исходная версия календаря сохранена. Прошли 20 тестов Time.

T2-TZ / §32: на входе PrepareInitialSettings проверены отсутствующая и явно null дата авторского календаря при переданном captured_utc. Обе формы отклонены с диагностикой поля anchor.origin.date. После восстановления явной даты тот же запрос проходит prepare_initial и сохраняет авторские настройки. Прошёл 21 тест Time.

T3-C, §32: REPLACE_SPAN с YEAR_RANGE [17,17] удлиняет 30-дневный месяц на один день. Через resolve/project проверены точная координата 31-го дня, переход на первый день года 18 и CalendarInvalid для 31-го дня в годах 16 и 18. Прошли 22 теста Time.

</details>

<details><summary>Изменённые файлы ядра</summary>

Документы: `docs/tz_time.md`, `docs/project_data_storage_tz.md`, `.cursor/plans/time-domain.md`. В перечисленных пакетах добавлены также файлы `__init__.py`.

- `backend/app/dataModel/time/` — `changes/advance.py`, `operations/arithmetic.py`, `operations/conversion.py`, `operations/lifecycle.py`, `reads/capture.py`, `reads/request.py`, `results/errors.py`, `storage/initial.py`, `storage/state.py`, `values/duration.py`, `values/interval.py`, `values/point.py`.
- `backend/app/application/time/` — `calendar/ordinal.py`, `calendar/projection.py`, `calendar/rules.py`, `calendar/validation.py`, `changes/advancePipelineOpenPipeline.py`, `changes/lifecycle.py`, `composition/factory.py`, `pure/arithmetic.py`, `pure/conversions.py`, `reads/reader.py`, `reads/sourcePort.py`.
- `backend/app/dataModel/world/` — `calendar/catalogs/periods.py`, `calendar/catalogs/seasons.py`, `calendar/catalogs/spans.py`, `calendar/catalogs/weekdays.py`, `calendar/dates/anchor.py`, `calendar/dates/clock.py`, `calendar/dates/date.py`, `calendar/definitions/definition.py`, `calendar/definitions/registry.py`, `calendar/enums/rules.py`, `calendar/epochs/epoch.py`, `calendar/epochs/registry.py`, `calendar/projection/errors.py`, `calendar/projection/request.py`, `calendar/projection/result.py`, `calendar/rules/edits.py`, `calendar/rules/predicates.py`, `calendar/scalars.py`, `settings/standard/gregorian.py`, `settings/timeOperations/changes.py`, `settings/timeOperations/initial.py`, `settings/timeOperations/read.py`, `settings/timeOperations/results.py`, `settings/timeSettings.py`.
- `backend/app/application/worldData/timeSettings/` — `factory.py`, `preparation/calendarPipelineOpenPipeline.py`, `preparation/epochPipelineOpenPipeline.py`, `preparation/hoursPipelineOpenPipeline.py`, `preparation/initialPipelineOpenPipeline.py`, `preparation/shared/candidate.py`, `reader.py`, `sourcePort.py`.
- `backend/tests/time/` — `test_time_core.py`.

</details>

## Актуальность разделов и границы готовности

Принятые решения — §1 и §26. Календарная архитектура — N+1 данные мира над закрытыми engine enums (§23); обязательный шаг ТЗ — T2-TZ (§24), его кандидат предъявлен в §§29–33; статус приёмки — §35. §§15 и 19 — исторические варианты календарной схемы, **SUPERSEDED как целевой enum/POJO/API freeze**; их алгоритмические идеи можно переиспользовать после T2-TZ. Нельзя реализовывать старый Gregorian/Periodic union по этим разделам.

Core value/read/advance contracts — §§10–11; write/lifecycle детализация — §§18/20/22 с указанными OPEN. Обязательное logging-integration требование к future runtime — §47 (TIME-LOG); пользователь согласовал контракт событий и маршрут в §47.1–2. Публичная подготовка: **ITimeAdvancePipelineOpenPipeline / TimeAdvancePipelineOpenPipeline.prepare_advance**. Единая candidate file map — §31 с дополнением storage §34; исторические counts не являются разрешением реализации.

Порядок: core design/freeze → отдельно разрешённая изолированная реализация core → migration/debt → production cutover. ActionCore DEFERRED. Реализация техдолга не блокирует core; документальная инвентаризация обязательна. Текущий verdict: **SPECIFICATION CANDIDATE, NOT CODE-READY** до пользовательской приёмки и закрытия требуемых integration gates; не из-за неисполненного техдолга. Runtime proofs не выполнялись. Итоговый rule audit — §25; его наличие не означает PASS.

## Базовая политика runtime/worldEdit

SoT: [tz_runtime_world_edit_policy.md](../../docs/tz_runtime_world_edit_policy.md), [tz_json_validation.md](../../docs/tz_json_validation.md). Все применяемые настройки задаются owning POJO: поля, типы, defaults, missing/null/empty policies, ограничения и model invariants — единственный источник истины. Общий `jsonValidation.resolve` использует эти контракты; Time не вводит собственный policy engine. `facade`/`worldRow` и consumers — тонкие bindings без повторных defaults.

Проверено по `dataModel/annotationPolicy.py`: `DefaultWhenMissing` применяет schema default только при отсутствии, supplied invalid остаётся unresolved. Отсутствие настройки, explicit null, пустой объект и invalid value нельзя объединять `value or default`. Patch сначала сохраняет missing/null semantics и выполняет merge, затем валидирует полное состояние. Runtime unresolved идёт в существующий diagnostic/log sink как WarningError и блокирует зависимую операцию без ложного успеха; worldEdit получает ту же диагностику. Exact Time consumer binding общего result/log API ещё OPEN.

Import preview — существующий `validate_only=true` того же pipeline без writes, version allocation и изменяющих задач; отдельный Time validate endpoint не проектировать. Обычный apply повторно проверяет актуальный source. Штатный default календаря/часов — не error fallback и не runtime публикация. Порядок CRUD/принятия изменений по-прежнему у DAG/Snapshot.

## 1. Зафиксированные решения пользователя (2026-11-02)

- Owner текущего времени — мир. Пока игрок не ходит, время стоит. Ход служит причинным основанием продвижения, но соответствие одного хода длительности ещё требует exact contract.
- Мир и персонаж уже архитектурно разделены. Не пересматривать это решение. Течение времени отражается на возрасте/истории через соответствующих owners; Time не применяет gameplay effects.
- Нужен запас на большие диапазоны и будущие перемотки.
- Принято представление: signed int64 секунды + наносекундный остаток 0..999999999. Точный wire/storage contract и overflow validation ещё требуют детализации.
- Пользователь разрешил заменить старое правило «1 тик = 1 час» более подходящей моделью настраиваемого мира. Число часов в сутках — настройка мира; новая формулировка единиц и миграция legacy per-tick consumers ещё OPEN. Старое ТЗ остаётся историческим baseline, не доказательством выполненного cutover.
- Каждое игровое действие тратит положительное время; действия различаются интервалами. Actions/actionCore — отдельный домен: Time не классифицирует действия, не определяет их стоимость и не содержит action rules. DAG получает длительность от соответствующего владельца и передаёт Time типизированные временные факты. Exact actionCore foreign contract OPEN. Zero interval остаётся допустимым математическим/техническим случаем (например, Physics zero path), но не бесплатным игровым действием.
- Последующее указание пользователя: actionCore прорабатывается позже; его foreign contracts намеренно остаются OPEN. Не проектировать их внутри текущего Time scope. Это prerequisite будущей gameplay integration, не блокер приёмки core Time POJO/арифметики/подготовки. Time API принимает готовую TimeDuration без зависимости от класса actionCore.
- Последующее решение пользователя: реализация техдолга допускается после core. Исследование legacy и фиксация disposition нужны для проектирования, но удаление/переключение legacy consumers не являются prerequisite изолированного core. Core contract freeze и безопасные границы обязательны; runtime cutover требует закрытия связанных обходных путей (§26). Текущий scope по-прежнему только документы, не разрешение писать core сейчас.
- История версий календаря сохраняется через существующий механизм версионирования; отдельный calendar version store не вводится. Exact World/Snapshot reference binding ещё OPEN.
- Явное решение пользователя: `World.calendar: dict` и связанный legacy путь хранения/обработки подлежат удалению при реализации перехода. Это не контракт и не поддерживаемый параллельный API. Цель — World-owned POJO, общий resolver и согласованный versioned storage binding. Текущий документ не удаляет production поле/DDL, поскольку implementation вне scope.
- Интерфейс обязан отображать точное время МИРА и отдельно номер хода. «Ход N» не заменяет время даже при отсутствии пользовательского календаря. Time не владеет интерфейсом, номером хода или его продвижением. Согласованную передачу этих данных потребителю организует DAG по public contracts владельцев. Настройки возвращения/отображения времени требуют exact consumer contract; они не изменяют authoritative clock и не допускают потери его точности. Выбор календаря и размещение presentation settings ещё OPEN.
- Если пользовательский календарь мира не задан, мир использует обычный календарь (решение пользователя). Это штатное world-owned значение по умолчанию, а не отсутствие календарной проекции или показ elapsed seconds вместо даты. Time получает разрешённое определение календаря от владельца мира, не выбирает fallback самостоятельно. Обычный календарь — григорианский; при отсутствии стартовой даты/времени используются текущие дата и время (принято пользователем). Некорректный заданный календарь нельзя молча заменять обычным.
- Календари, стартовая дата и календарные эпохи принадлежат миру. Календари любого вида задаются настройками и описанием, расширяемость N+1 по правилу движка. Длительность суток — настройка мира.
- Уточнение пользователя: N+1 — произвольные данные мира, ссылающиеся на закрытые типы enum движка. Не создавать enum на каждый авторский календарь/месяц/эпоху; закрыты семантические виды правил, а не пользовательские записи. Периодический календарь не принимается как ограничение всей архитектуры (§23).
- Если количество часов в сутках отсутствует, применяется 24. Default объявляется один раз в world-owned settings POJO через общую field policy. Пользователь требует POJO-first для всех применяемых настроек, не только этого поля. Time получает разрешённые typed settings, не читает raw World.calendar и не подставляет локально 24.
- Явное требование пользователя: настройки времени и календарей имеют публичные типизированные контракты и используются через DAG. Owner этих операций — World; Time не присваивает settings CRUD. Цепочка внешнего доступа: app/api → engine DAG → согласованная нода → публичная операция World. Это обязательная часть settings contract freeze, не только Time projection API (§28).
- Основной путь: пользователь задаёт настройки календаря; точные преобразования выполняются по валидированным настройкам. Отдельный маршрут через LLM — только архитектурная возможность вне текущего scope. Его результат также обязан проходить ту же валидацию настроек; он не обходит доменные проверки и не является частью Time. Проектирование и реализация этого маршрута сейчас не требуются.
- Поддержать и заранее заданные эпохи, и эпохи, добавляемые во время игры вследствие событий (например, новое летоисчисление после падения короля). Time не наблюдает события и не объявляет эпохи. DAG организует явную операцию владельца мира; Time получает принятые факты для преобразований.
- Все межоперационные/междоменные выборы и причинный порядок — DAG. Time owns временную семантику, validation и чистые преобразования. Snapshot сохраняет commit/restore/branch. Physics получает time facts и не пишет clock.

### Уточнение единиц, старта и исторического отображения

- Принято: час = 60 минут, минута = 60 секунд; эти величины не настраиваются. Мир настраивает только количество часов в сутках (default 24). Физическая секунда не меняется при смене календаря.
- Принято: исторические события по умолчанию отображаются по версии календаря, действовавшей в соответствующий момент. Не пересчитывать автоматически исторические подписи по текущим settings; источником версии служит существующее версионирование, не новый Time store.
- Предлагаемый initialization binding: внешний caller захватывает wall-clock один раз и передаёт typed факт в подготовку world settings. Для стандартного календаря owning POJO объявляет policy отсутствующего start_date; общий resolver/binding применяет её по переданному факту, без скрытого now() в default_factory. Явно заданный старт сохраняется. Повтор принятия той же операции использует тот же captured input; read/restore не вычисляет старт заново. Это детализация для freeze, не готовый production port.
- Принято пользователем: текущие начальные дата/время берутся по Гринвичу +0 (UTC+00:00), независимо от timezone пользователя или сервера. Текущие реальные дата/время используются только для начального значения, не означают дальнейшего течения simulation clock без действий игрока. Принято пользователем: для пользовательского календаря стартовая дата обязательна и задаётся явно. Её отсутствие — ошибка валидации owning POJO через общий resolver, без подстановки текущей григорианской даты. Invalid date не исправляется молча.

## 2. Решения, ещё НЕ принятые

- Representation принята в §1; wire encoding больших integers, допустимые operation bounds и exact errors остаются OPEN.
- Замена hourly tick baseline разрешена в §1. Exact новая семантика legacy current_tick и per-tick rates, migration mapping требуют отдельной спецификации; нельзя молча переинтерпретировать сохранённые значения.
- Несколько календарей N+1 и сохранение истории версий приняты. Точная привязка эпохи к моменту, revision binding и API выбора отображения — предложения детализации, а не принятые public POJO.
- No-calendar означает отсутствие пользовательской настройки: используется обычный календарь (§1). Григорианский default и текущий старт приняты; OPEN: exact initialization/capture contract; отсутствие даты и elapsed-only UI больше не предлагаются.
- Поддержка календаря любого вида не доказывается перечнем обычных месяцев/сезонов. Требуется исследовать выразительность настроек, роль описания и поведение при недостаточных правилах. Нельзя молча вычислять точную дату из неоднозначного prose.

## 3. Первичный source / implementation ledger

Исследован HEAD 4a5f29b7 и рабочая копия. Чужое незавершённое изменение `.cursor/plans/gen-dag-node-dependency.md` §18 прочитано и сохранено: world-wide exclusivity изменяющих bake, эквивалентные запросы join, неэквивалентные BakeConflict без очереди. Оно не разрешает автоматически применять тот же lifecycle к Time.

Поиск owning-плана по filenames и упоминаниям Time/time-domain в `.cursor/plans` отдельного плана не обнаружил; создан этот файл. Отрицательные результаты поиска ограничены просмотренными путями/терминами.

| Источник | Факт / текущее evidence | Статус |
|---|---|---|
| `docs/project_data_storage_tz.md:910` | 1 мировой тик = час; бой в секундах | Исторический baseline; пользователь разрешил replacement (§1), exact migration OPEN, выполнение не заявлено |
| Тот же файл :427–432 | round_seconds 4..12, default 6; копируется в combat_state | Требование; runtime conversion не установлена |
| Тот же файл :1032 против :2008–2010 | World owner против session owner; no-calendar связывает current_tick с turn_id | Owner уточнён пользователем; время и номер хода раздельны, «Ход N» не замена времени (§1); legacy migration OPEN |
| Тот же файл :1960–2026 | start_date, months/seasons/epochs/time_of_day; формула часа не включает start_date | Сохранённое ТЗ; требуется точная offset-семантика |
| `backend/app/db/models/world.py` | current_tick:int=0; calendar и combat_settings — dict | Legacy evidence, не typed Time API; calendar dict — REMOVE по решению пользователя, не retain target |
| `backend/app/db/migrations/0001_initial.sql` | worlds.current_tick INTEGER DEFAULT 0; calendar TEXT; combat round_seconds INTEGER | Legacy DDL, дробного clock здесь не установлено |
| `backend/app/db/repositories/iWorldRepository.py` и `sqlite/worldRepository.py` | increment_tick(world_uid:str)->int; UPDATE + отдельный commit + SELECT | Прямой writer вне предполагаемого acceptance boundary; application caller поиском не найден, не доказано отсутствие всех callers |
| `sqlite/base.py` | save всех полей, insert/upsert; commit вне ambient transaction | Косвенные writers, нельзя ограничиться increment_tick |
| `application/worldData/registries/worldService.py` | update защищает только world_uid/created_at; create/import/upsert используют World; _save пишет repository | Generic mutation surface требует отдельного migration gate |
| `application/worldBundle/entity/sections.py` | WorldSectionHandler export asdict(World), import через WorldService | Clock/calendar входят в generic bundle surface |
| `application/worldBundle/deriveWorldUid.py` | current_tick исключён из fingerprint определения мира, calendar не исключён | Это не защита записи clock; import/copy требует отдельного gate |
| `application/patch/contracts/sectionHandler.py` | typed validate/apply/encode/decode; apply не commit | Reuse seam, не готовый Time handler |
| `application/worldSnapshot/contracts/applyPort.py` | IWorldSnapshotApply.apply(PatchSet)->SnapshotApplyResult | Единственный proposed runtime publication route; готовность Time acceptance не доказана |
| `dataModel/worldSnapshot/identity/publication.py`, `refs.py` | WorldPublicationRef содержит head/active timeline; WorldSnapshotRef содержит world/timeline/snapshot IDs | Реальные foreign types; не следует смешивать identity с elapsed time |
| Поиск calendar/round_seconds/conversions в backend Python | Calendar/combat duration converter не установлен; UTC envelope parsing относится к wall-clock metadata | Ограниченное negative evidence, не глобальное доказательство |
| `docs/tz_lazy_simulation.md` | elapsed batches, last_tick, frozen far, потребности/ресурсы/weather | Требования сохранены; scheduling вне Time; runtime выполнение не доказано |
| `docs/tz_world_snapshot.md`, `docs/tz_patch_system.md`, owning World plan | active timeline, immutable history, atomic acceptance, restore/branch | Внешний owning contract; legacy blob-текст не заменяет target pack+overlay |
| `physics-spatial-dynamics.md` последние P2/F решения | Time external; capture=start для resume; DAG выбирает public pipeline; numerical substeps принадлежат Physics | Сохранить, exact foreign specialization OPEN |
| `gen-dag-node-dependency.md` | invocation/CALL/RETURN не тождественны родству; public typed operations; актуальные read/preparation requirements | Concrete Time caller bindings OPEN; новые рёбра этим планом не вводятся |

## 4. Внешние наработки календарей

- Fantasy Calendar: настраиваемые месяцы, вставные дни/месяцы вне недельного цикла — https://helpdocs.fantasy-calendar.com/topic/months/ и https://helpdocs.fantasy-calendar.com/topic/leap_days/ . Предметный reference, не доказательство произвольности и достаточного численного диапазона.
- ICU: Calendar abstraction и реализации незападных календарей — https://unicode-org.github.io/icu/userguide/datetime/calendar/ . Reference разделения преобразований, не выбранная dependency.
- Noda Time: разделение instant/duration/calendar полезно, но custom calendars не поддерживаются — https://staging.nodatime.org/3.3.x/userguide/design . Не предлагать как готовый пользовательский calendar engine.

## 5. Проверка согласованности (2026-11-02)

Проверены весь текущий Time-план, правила `layer-boundaries`, `folder-composition`, `contract-creation`, `pojo-world-row-wire`, `dataModel-no-hardcode`, `documentation-layout` и существующие identity/publication POJO. Это document review, не runtime proof.

| Находка | Вердикт / действие |
|---|---|
| N+1 уже принят, но несколько отображений перечислены как целиком OPEN | Исправлен статус в §2; exact API остаётся OPEN |
| Нет этапов и зависимостей | Добавлен §8; нельзя трактовать source ledger как implementation sequence |
| Нет карты классов, файлов, фабрик и imports | Добавлен proposal §6; новые production файлы не создаются |
| Нет exact POJO / public API | Core proposal добавлен в §§10–11/18; календарные contracts остаются BLOCKED до T2-TZ |
| Историческая трактовка calendar ownership | SUPERSEDED пользовательским уточнением: настройки конкретного мира и операции над ними принадлежат Time; World* имена/пути сохраняются. См. SETTINGS-CONTRACT-2026-11-21 |
| `SeasonKey` содержит только winter/spring/summer/autumn | Нельзя использовать его как закрытый enum произвольных сезонов N+1. Foreign World calendar keys и Climate mapping OPEN; существующий enum не менять этим планом |
| Историческое «сессия/current_tick=turn_id» конфликтует с решениями | World owner, раздельные время/номер хода и обычный календарь при отсутствии настройки приняты; точная миграция legacy поля и initialization binding ещё OPEN |
| «Любой календарь» не обеспечен схемой старого ТЗ | Expressiveness gate: неодинаковые месяцы, вставные дни, собственные сутки и эпохи; недостаточные настройки возвращают unresolved, а не выдуманную дату |

## 6. Предлагаемое размещение архитектуры, классов и POJO

Все пути ниже — **проект**, не существующие реализации и не разрешение на код. Архитектура и execution map пока хранятся только в этом owning-плане. Будущее доменное ТЗ `docs/tz_time.md` — отдельное предложение после приёмки; сейчас его не создавать. Не создавать документы в папках production.

**Статус карты:** core строки актуализированы по §§10/18/20; календарные строки ниже — SUPERSEDED навигация, целевые пути уточняет T2-TZ/TZ-6. Не использовать её как единый final file freeze.

Корень путей — `backend/app/`. `dataModel/time`, `dataModel/world`, `application/time` на момент проверки отсутствуют. World calendar paths ниже требуют согласования владельца World; отсутствие папки не даёт Time ownership календаря.

| Путь | Классы / ответственность | Imports |
|---|---|---|
| `dataModel/time/values/point.py` | TimePoint: шкала world/timeline + точная координата; не календарная дата | identity/uid; собственные scalar types |
| `dataModel/time/values/duration.py` | TimeDuration: неотрицательная длительность; принятые seconds+nanos, proposed bounds §10 | Только validation primitives |
| `dataModel/time/values/interval.py` | TimeInterval: start/end одной шкалы, end>=start | point, duration |
| `dataModel/time/reads/capture.py` | TimeCapture/HistoricalTimeCapture: согласованные clock facts + provenance; не набор независимых latest reads | values, существующие WorldPublicationRef/WorldSnapshotRef |
| `dataModel/time/reads/request.py` | CurrentTimeRead, HistoricalTimeRead — отдельные requests | WorldPublicationRef, WorldSnapshotRef |
| `dataModel/time/changes/advance.py` | PrepareAdvance, TimeAdvanceProposal: candidate, не accepted clock | values, reads/capture, EntityUid |
| `dataModel/time/results/errors.py` | Конкретные core refusal POJO перечислены в §10; mapping общей диагностики OPEN | Только dataModel; не exceptions из application |
| `dataModel/world/calendar/definition.py` | WorldCalendarDefinition: настройки/описание, не Time entity | World keys/rules; не application/time |
| `dataModel/world/calendar/epoch.py` | WorldCalendarEpoch: world-owned именованная эпоха, anchor | calendar keys, TimePoint; semantics anchor OPEN |
| `dataModel/world/calendar/registry.py` | WorldCalendarRegistry: N+1 definitions | definition; existing RegistryKey mechanism |
| `dataModel/world/calendar/projection.py` | CalendarProjectionRequest/CalendarProjection: перенос определений и результата без повторной схемы календаря в Time | definition, epoch, TimePoint; exact result OPEN |
| `dataModel/world/settings/timeSettings.py` | WorldTimeSettings: world-owned часы в сутках; proposed hours_per_day — DefaultWhenMissing positive strict integer, default 24. Единственный источник поля; calendar definitions не дублируют настройку | annotationPolicy, constrained primitives; точный SCHEMA_ID/wire binding OPEN |
| `application/time/pure/arithmetic.py` | TimeArithmetic: add/elapsed/compare/interval, без clock read | dataModel/time/values |
| `application/time/pure/conversions.py` | TimeConversions: seconds/hours; стоимость и число раундов вычисляет actionCore/Combat, не Time | dataModel/time; никаких Combat imports |
| `application/time/pure/calendarProjection.py` | CalendarProjector: чистый алгоритм по валидированному world definition | dataModel/world/calendar + time/values |
| `application/time/reads/reader.py` | TimeReader: отдельные current/historical reads согласованного источника | capture/request, внедрённый read port |
| `application/time/reads/sourcePort.py` | ITimeReadSource: coherent source seam, без собственного store/publication | exact request/capture; source consistency contract OPEN |
| `application/time/changes/advancePipelineOpenPipeline.py` | ITimeAdvancePipelineOpenPipeline / TimeAdvancePipelineOpenPipeline: фиксированный pipeline validation → proposal, без чужого CRUD/commit | time POJO, pure arithmetic |
| `application/time/integration/snapshotHandler.py` | TimeSectionHandler: Time validation/append в чужом commit scope (§10 TimeAdvanceSection) | DomainSectionHandler + TimeAdvanceSection (§10); registry/receipt binding OPEN (§18) |
| `application/time/composition/factory.py` | make_time_reader(source), make_time_advance_pipeline(); явный DI, не service locator/dispatcher | Только указанные классы/ports |

**Исторический count первоначальной карты, не итоговый freeze:** число непосредственных файлов (с планируемым `__init__.py`): time/values 4; reads POJO 3; changes POJO 2; results 2; world/calendar 5; world/settings 2; application/time/pure 4; reads 3; changes 2; integration 2; composition 2. Новые промежуточные package folders — по одному `__init__.py`. Ни одна предложенная папка не превышает 5; при уточнении errors/rules/section schemas пересчитать до добавления, не наполнять эти папки без проверки.

Направление: `DAG → public application operations → dataModel`; `Physics → dataModel/time` только через подготовленный Input. `dataModel/world/calendar → dataModel/time/values` допустимо для anchors; обратного импорта из time/values в World calendar нет. Calendar projection request размещён у World именно для предотвращения цикла. TimeCapture не содержит calendar settings/ref: DAG получает их отдельным World read на той же публикации. Это исключает обратный импорт Time → World из capture. `Snapshot → TimeSectionHandler` через binding, handler не вызывает Snapshot.apply. World CRUD вызывает чистую validation явно через согласованный binding, без Time-вызова World CRUD. DAG composition POJO живут в `dataModel/engine/nodes/<group>/`, переиспользуют вложенные domain POJO и не дублируют поля.

DB rows остаются в `db/models/`, DDL в `db/migrations/0001_initial.sql`; это storage representation, не публичный POJO. Новая persistence схема сейчас не выбрана. Mapping/normalization не дублируются в DAG, routes и repositories. Runtime authoritative time должен читаться из принятого publication-bound или snapshot-bound состояния (§20), а не независимо из stale World row.

Calendar legacy removal gate: заменить `World.calendar: dict`, его raw consumers и generic import/export/update bypass на owning POJO + validated boundary; согласовать replacement SQL/wire representation и удалить старое поле/колонку либо заменить их типизированной проекцией в едином cutover. Старый произвольный JSON blob не сохраняется как второй authoritative источник. Физический JSON encoding нового POJO, если выбран World owner, не означает сохранение legacy dict-контракта. Проверить callers, WorldSlice, bundle roundtrip и version history до удаления; не добавлять dual-read/error fallback на старый dict. Это обязательный будущий этап, не выполненная миграция.

### POJO settings integration gate

Evidence: `WorldClimateScalars` показывает SCHEMA_ID/field policies/POJO wire helpers; `WorldEnvironmentSettings` — world-owned typed nested settings; `application/jsonValidation/worldSlices.py` — существующий WorldSlice registry. В поиске calendar/hours_per_day в dataModel и этом registry готовый settings contract не найден; legacy dict не признан достаточным. Это references механизма, не разрешение копировать legacy Any, error fallbacks или закрытый набор сезонов.

До реализации World owner должен принять exact WorldSlice binding calendar/settings, policy каждого поля и migration старого `calendar.hours_per_day` в единственный source. Single JSON slice использует штатный registry mapping; если выбраны несколько SQL-колонок — wire keys выводятся из POJO и проверяются startup column assertion. Не заводить второй список wire keys в Time/facade/DAG. SCHEMA_ID, RegistryKey для N+1 refs и typed diagnostics используют существующие механизмы.

Default 24 применяется при missing hours_per_day; 0/negative/неверный тип не заменяются 24. Предложенный strict positive integer ещё требует freeze exact schema; null не трактуется как missing без явной принятой policy. Обычный calendar default также определяется owning POJO/canonical factory, не literals в проекторе. Только для стандартного григорианского календаря отсутствующий start_date заполняется из однократно захваченных текущих даты/времени UTC+00:00 на initialization boundary; пользовательский календарь требует явной стартовой даты; pure POJO/Time не вызывают now(). Настройки presentation, если вводятся, тоже должны иметь свой owning POJO, а не kwargs/dict в Time.

Каскад настроек автоматически не вводится. Если World owner объявит наследование, использовать существующие Cascade/FieldRef/extend и проверки по `cascade-pojo.mdc`; локальные or-цепочки запрещены. Проверки перед будущим cutover: missing→24, invalid→unresolved, patch omission сохраняет предыдущее значение, import/runtime используют одинаковые ограничения, preview без writes, source revision согласована с capture. Это будущие proofs, не выполненные тесты.

## 7. Результат проверки POJO и applicability

Production Time POJO по поиску class Time/Duration/Calendar/Epoch в `dataModel`/`ids` не установлены. Проверены reuse candidates: `EntityUid`, `WorldPublicationRef`, `WorldSnapshotRef`; calendar/combat storage остаётся нетипизированным legacy. Это ограниченное evidence, не доказательство отсутствия всех возможных aliases.

Карта §6 уточнена предложенными схемами §10. Для закрытия API freeze по каждому контракту проверяются: поля/strict constraints; конкретные success/error POJO и полностью перечисленные unions; caller requirement; publication/source/timeline consistency; idempotency; legacy disposition. Foreign types OPEN блокируют только зависимые операции/integration; actionCore DEFERRED не блокирует core. Заглушки Any/object/dict/BaseModel запрещены. Свободное описание — текст, но calendar IDs/keys/rule kinds не свободные строки. Структурная validation находится у POJO, чистая временная семантика — Time; IO/current revision checks — application read/acceptance boundary.

| Сущность | Применимость операций |
|---|---|
| TimePoint/Duration/Interval | Создание/validation immutable values, conversions; persistence CRUD не применим. Update/delete methods ради симметрии запрещены |
| World clock | Read; prepare positive advance. Create только при initial world/timeline binding, exact owner seam OPEN. Arbitrary update/delete clock запрещены; rollback только Snapshot restore/branch |
| TimeCapture | Read immutable coherent facts; нет update/delete или самостоятельной публикации |
| TimeAdvanceProposal | Prepare immutable candidate; не accepted state. Нет Time accept/commit. Retry acceptance/operation status у Snapshot, не дополнительный Time operation store |
| Calendar/epoch | World-owned public CRUD/preparation. Нужны отдельные create/read/update/delete applicability и retention rules от World; Time CRUD этих сущностей запрещён |
| Timeline / snapshot | Snapshot ownership; Time не создаёт и не удаляет ветки |

## 8. Последовательность и зависимости

Это атомарные **документальные** этапы; каждый завершается проверяемым дополнением owning-плана. Никакой шаг не разрешает implementation.

| Этап | Prerequisites | Результат / gate |
|---|---|---|
| T0 Baseline audit | Исходные источники и working-tree evidence | Закрыть ledger всех consumers/writers; отдельно факты, конфликты, negative evidence |
| T1 Representation decision | T0; ответы пользователя | Принятые units/range/precision, hourly baseline, turn separation и no-calendar policy |
| T2 World calendar contract proposal | T0; принятые N+1/ownership | Exact World foreign keys/definition/revision/projection, эпохи, update semantics; без чужих правок |
| T2-TZ Calendar specification freeze | T2; решение N+1 §23 | Обязательное полное закрытие календарных enum/POJO/API по §24, без deferred calendar schema |
| T3-A Core values и arithmetic API | T1 | Exact point/duration/interval/conversions/errors и core file/import map; независимо от календарной grammar |
| T3-C Calendar projection API | T2-TZ; T3-A | Exact projection/validation I/O/E и calendar file/import map |
| T4 Coherent reads и preparation | T3-A; Snapshot publication/ref contracts | Capture, current/historical reads, proposal/base expectations; запрет mixed-source facts |
| T5 Acceptance/handoff | T4; совместный Snapshot contract proposal | Atomic time+effects, operation identity, unknown outcome/retry/concurrent advances/cancellation/restore/branch |
| T6 Сквозное review всего proposal | T3-C; T4; T5 | Все walkthrough исходного запроса, exact public API inventory, закрытые unions, counts/import cycles, legacy gates |
| T-RULE Agent-rule audit | T6; T2-TZ; актуальная consolidated map | Проверка всего плана по §25, findings устранены или явно блокируют затронутый scope |
| T7 Пользовательская приёмка | T-RULE; явный список внешних deferred contracts | Архитектурный verdict. Даже PASS не разрешает код автоматически |

T0 и уточнение внешних seam можно исследовать независимо. После T1 T3-A независим от T2/T2-TZ; чтение Snapshot contracts и consumer requirements Physics/GEN можно вести параллельно документально. Полный Physics/GEN/Snapshot DONE не prerequisites дизайна. Недостающий конкретный контракт блокирует только соответствующий freeze/integration, не всё исследование. Production integration позднее потребует готовности нужного acceptance seam и явного разрешения на implementation.

Обязательный T6 набор: zero/positive, бой меньше часа, несколько действий внутри часа, Physics resume capture=start, смена календаря/no-calendar, concurrent advances, retry unknown commit, restore/branch, inactive timeline, cancellation. Для каждого нужны input/base → chosen DAG operations → proposal → acceptance/refusal → повторное чтение. Документальные walkthrough приведены в §12; runtime proofs ещё не выполнены.

## 9. Остаток исследования / stop boundary

Исходный checklist: полный ledger требований/consumers и writers; exact public Input/Output/Error и CRUD applicability; files/classes/factories/import directions; coherent capture и Snapshot acceptance; retries/concurrency/unknown outcome/cancellation; restore/branch/inactive timeline; walkthrough; этапы и внешние contracts. Core proposal и walkthrough добавлены в §§10–12; актуальные gates — §§24–26; ранние verdict ниже являются промежуточной историей.

Промежуточный verdict этого checklist: PARTIAL RESEARCH; актуальный статус см. в начале плана и §§24–26. Отсутствие реализации не означает отмену старого ТЗ. Незакрытые foreign types отмечать OPEN, не заменять Any/object/dict. Review PASS не заменяет приёмку пользователя. Меняется только этот owning-план; внешние документы и graph edges — лишь предложения с evidence.

## 10. Explicit proposed Time POJO (актуальная детализация карты §6)

Все контракты этого раздела — proposal для приёмки, не production declarations. POJO strict/frozen/extra-forbid, вложенные коллекции immutable tuples, bool не принимается вместо int. Structural validation использует существующий механизм проекта; expected temporal refusals перечислены ниже. Не добавлять generic payload или универсальный request dispatcher.

Scalar notation: I64 = strict integer [-2^63,2^63−1]; U63 = strict integer [0,2^63−1]; Nano = strict integer [0,999999999]; PositiveCount = strict integer >=1. EntityUid и RevisionHex — существующие типы, не новые aliases строк. Единицы секунды/минуты/часа фиксированы: 1/60/3600 секунд. В wire большие integers требуют согласованного codec; до этого запрет транзита через JS Number. Математика выполняется с проверкой конечного результата; overflow — явный refusal, не wrap/clamp.

Пути таблицы относительно `backend/app/dataModel/time/`.

| Файл / POJO | Exact proposed fields / invariant |
|---|---|
| `values/point.py`: TimePoint | world_uid:EntityUid; timeline_id:EntityUid; seconds:I64; nanoseconds:Nano. Координата от origin simulation шкалы, не Unix timestamp. Для отрицательных координат нормализованная пара: −0.5s = seconds −1, nanos 500000000 |
| `values/duration.py`: TimeDuration | seconds:U63; nanoseconds:Nano. Zero допустим как математическое значение. Максимальная разность крайних TimePoint может не поместиться — explicit overflow |
| `values/interval.py`: TimeInterval | start:TimePoint; end:TimePoint. Одинаковые world/timeline, end>=start; интервал [start,end), zero пустой. Длительность выводится, не хранится вторым независимо изменяемым полем |
| `reads/capture.py`: TimeCapture | publication:WorldPublicationRef; point:TimePoint. Только current active capture: world совпадает, gameplay_started=True, active_timeline_id=point.timeline_id; snapshot_head может быть закреплённым parent другой ветки, ancestry проверяет source port |
| `reads/capture.py`: HistoricalTimeCapture | snapshot:WorldSnapshotRef; point:TimePoint. World/timeline совпадают; подтверждённый immutable snapshot state. Нельзя передать вместо TimeCapture для продвижения |
| `reads/request.py`: CurrentTimeRead | expected:WorldPublicationRef. Чтение ровно этой publication с проверкой актуальности; не скрытый latest lookup. DAG получает expectation через public Snapshot/World read |
| `reads/request.py`: HistoricalTimeRead | snapshot:WorldSnapshotRef. Не переключает active timeline |
| `changes/advance.py`: PrepareAdvance | operation_id:EntityUid; base:TimeCapture; duration:TimeDuration. Duration>0; нет action kind, combat settings, turn_id, foreign effects |
| `changes/advance.py`: TimeAdvanceProposal | operation_id:EntityUid; base:TimeCapture; interval:TimeInterval. interval.start=base.point, end>start; end вычислен из duration. Не receipt, не proof текущей актуальности base |
| `changes/section.py`: TimeAdvanceSection | Конкретная специализация DomainSection[TimeAdvanceProposal]: header:SectionHeader; patches:tuple[TimeAdvanceProposal,...], ровно один proposal на acceptance группу. SectionKey/format version registration OPEN. Никакого union с чужими domain sections в Time |
| `operations/arithmetic.py`: AddDurationInput | point:TimePoint; duration:TimeDuration |
| `operations/arithmetic.py`: ComparePointsInput | left:TimePoint; right:TimePoint |
| `operations/arithmetic.py`: MakeIntervalInput | start:TimePoint; end:TimePoint |
| `operations/arithmetic.py`: PointResult / IntervalResult / DurationResult | соответственно point:TimePoint / interval:TimeInterval / duration:TimeDuration |
| `operations/arithmetic.py`: ComparisonResult | order:TimeOrder; TimeOrder — закрытый enum BEFORE/EQUAL/AFTER в том же файле. Cross-world/timeline comparison возвращает отказ, не ordering |
| `operations/conversion.py`: SecondsInput / HoursInput | соответственно seconds:U63,nanoseconds:Nano / hours:U63. Exact целые часы; дробные значения передаются seconds+nanos, не float |

Ошибки — конкретные POJO в `results/errors.py`:

- TimeScopeMismatch(left:TimePoint, right:TimePoint).
- TimeRangeOverflow(operation:TimeArithmeticKind), где enum ADD/DIFFERENCE/HOURS_TO_DURATION.
- TimeIntervalReversed(start:TimePoint, end:TimePoint).
- TimeAdvanceMustBePositive(duration:TimeDuration).
- TimePublicationConflict(expected:WorldPublicationRef, observed:WorldPublicationRef).
- TimeInactiveTimeline(requested:EntityUid, active:EntityUid | None).
- TimeStateUnavailable(world_uid:EntityUid, reason:TimeUnavailableReason); enum WORLD_MISSING/CLOCK_UNINITIALIZED/SNAPSHOT_MISSING/SOURCE_UNRESOLVED.

Все поля errors перечислены; user-facing сообщения строятся из typed диагностики внешним consumer. Malformed POJO — стандартный structural admission отказ проекта, не экземпляр доменного success. Cancellation распространяется как cancellation, не TimeStateUnavailable. Нарушение storage guarantee — infrastructure fault, не fabricated domain refusal. Exact mapping в общую диагностику проекта OPEN; не создавать второй log/policy engine.

**Дополнение file map:** operations/arithmetic.py и operations/conversion.py — два новых модуля + init = 3; changes/section.py доводит changes до 3 файлов с init. В values/point.py располагаются только point/его scalar constraints, в duration.py — duration constraints. Число файлов остальных папок §6 не меняется; число классов внутри файла не означает отдельный файл на каждый wrapper. Перед кодом проверить лимиты размера классов и модулей по exact реализации.

## 11. Публичные операции, вызываемые DAG

Каждая строка — отдельная typed операция. Обозначение `→ A | B` перечисляет конкретные допустимые POJO, а не generic Result. Время не читает actionCore, не зовёт World CRUD и не вызывает Snapshot.apply. Pure операции могут также вызываться доменным caller для арифметики, но не выбирают следующий шаг.

| Public method / exact I→O или E | Caller requirement | Boundary / consistency / idempotency |
|---|---|---|
| TimeArithmetic.add(AddDurationInput) → PointResult \| TimeRangeOverflow | DAG: конец заданной длительности; Physics: time facts | Pure, никаких reads/writes; сохраняет scope; одинаковый input даёт одинаковый output |
| TimeArithmetic.compare(ComparePointsInput) → ComparisonResult \| TimeScopeMismatch | DAG/consumers: порядок моментов | Pure, сравнение только внутри одной ветки; calendar epoch не timeline identity |
| TimeArithmetic.interval(MakeIntervalInput) → IntervalResult \| TimeScopeMismatch \| TimeIntervalReversed | DAG: coherent start/end для Physics/lazy consumers | Pure, [start,end); zero допускается |
| TimeArithmetic.elapsed(TimeInterval) → DurationResult \| TimeRangeOverflow | Physics, путешествие, отдых, needs/resources/weather через DAG | Pure, не считает эффекты и не выбирает cadence |
| TimeConversions.from_seconds(SecondsInput) → DurationResult | DAG получает уже рассчитанные секунды от owner действия/боя | Pure exact conversion, constraints на admission; без round_seconds default/проверок Combat |
| TimeConversions.from_hours(HoursInput) → DurationResult \| TimeRangeOverflow | Legacy world-hour consumers при миграции | Pure, 3600 seconds/hour; не reinterpret turn_id |
| async TimeReader.read_current(CurrentTimeRead) → TimeCapture \| TimePublicationConflict \| TimeInactiveTimeline \| TimeStateUnavailable | DAG: старт advance, Physics resume, интерфейс | Один coherent read под expected publication; активная ветка; repeat при том же base стабилен, после публикации conflict |
| async TimeReader.read_historical(HistoricalTimeRead) → HistoricalTimeCapture \| TimeStateUnavailable | DAG: история/restore preparation/lazy evidence | Immutable snapshot read; inactive history разрешена; не делает restore; идентичный retained snapshot даёт те же facts |
| TimeAdvancePipelineOpenPipeline.prepare_advance(PrepareAdvance) → TimeAdvanceProposal \| TimeAdvanceMustBePositive \| TimeRangeOverflow | DAG с готовой положительной TimeDuration; actionCore producer binding DEFERRED | Pure preparation на supplied capture; никаких writes. Одинаковый input → тот же candidate. Актуальность base повторно проверяет acceptance boundary |

Owner всех операций таблицы — Time. Files/imports: классы и factory §6; request/result imports — §10; arithmetic/conversions не импортируют repositories/World/Physics/engine. `make_time_reader(source:ITimeReadSource)->TimeReader`; `make_time_advance_pipeline()->ITimeAdvancePipelineOpenPipeline` — composition-only, не DAG business operation. ITimeReadSource имеет те же две отдельные read signatures, гарантирует provenance и coherent state; реализация поверх Snapshot read OPEN, не SQL latest fallback. Публичного TimeService.execute(kind,request) нет.

Legacy/gates для каждой группы: arithmetic/conversions — новые публичные операции, legacy formulas retain до миграции callers; gate T3-A. Reads — replace чтение raw World.current_tick, retain legacy до coherent Snapshot source; gate T4. Prepare — replace прямой increment_tick только после T5 и блокировки косвенных generic writers; до этого ни один writer не удаляется этим документом. Generic import/export retain до World-approved migration/fingerprint policy. Нельзя считать отсутствие найденного increment_tick caller основанием убрать generic writes.

### Foreign public contracts — отдельно от Time API

| Owner / обязательный seam | POJO / exact status | DAG применение / gate |
|---|---|---|
| World settings/calendar read | WorldTimeSettings и WorldCalendarDefinition/Registry/Epoch, пути §6; exact calendar rules/keys/revision reference OPEN | Читать по той же publication/snapshot что clock; default Gregorian/24 и explicit custom start применяются через owning POJO. Нельзя подставить dict для закрытия Time API |
| Time pure calendar projection | CalendarProjector.project(CalendarProjectionRequest) → CalendarProjection; exact поля и concrete refusal union OPEN до World calendar schema | Request/result placement `dataModel/world/calendar/projection.py`; чистое преобразование, без lookup/default/CRUD. Это явный незакрытый публичный контракт, а не реализуемый порт |
| World create/update calendar/epoch | Immutable prepared World change, foreign exact Input/Output/Error OPEN | DAG вызывает World. Create/read допустимы; update создаёт новую version; delete ранее использованной версии запрещён retention. Удаление текущего назначения/неиспользованного definition требует World policy, не Time метода |
| World/Snapshot initial clock | Initialization prepared change + timeline binding OPEN | Create clock при инициализации; once-captured UTC start передаётся явно. Не добавлять arbitrary Time.create/set_clock до принятия foreign seam |
| Snapshot apply | Existing IWorldSnapshotApply.apply(PatchSet[S]) → SnapshotApplyResult | TimeAdvanceSection concrete; общий heterogeneous S с другими effects закрывает owning caller, не Time. Точный aggregate union OPEN до перечня effect owners |
| actionCore | Длительность действия и causal execution evidence — foreign exact POJO OPEN | DAG передаёт Time только Duration, не action inputs. Проверка «все effects действия включены» не у Time |
| Turn/UI owner | Номер хода и display configuration — foreign exact POJO OPEN | DAG собирает отдельную композицию Time capture + turn data + календарная проекция; все согласованы по принятой публикации. Time не генерирует turn counter |

### Snapshot acceptance boundary

DAG подготавливает Time proposal и эффекты других owners от одного captured base, собирает общий PatchSet. Time handler проверяет start/base/end, operation_id и active timeline в supplied acceptance context; append выполняется только в общем commit scope без собственного commit. Snapshot выполняет CAS publication/head и принимает всю группу или ничего. Связанные effects и continuation должны принадлежать тому же интервалу/base; сбор и полнота причинной группы — DAG/соответствующие owners, не Time dispatcher.

Snapshot сохраняет operation identity + fingerprint и outcome атомарно с принятой публикацией. Это required foreign guarantee, не доказанная готовность backend: совпадающий retry возвращает accepted refs без второго advance; тот же ID с другим payload отвергается. Unknown commit требует узнать durable outcome либо повторить тот же запрос по existing idempotent contract; новый operation ID до разрешения outcome запрещён. Существующие status/recovery APIs Publication уточнены в §14.1; Time integration/error mapping остаются OPEN. Candidate hash/Time proposal не acceptance receipt.

Два advance от одного base: только один проходит CAS; второй получает conflict и требует нового capture/явного DAG пересчёта effects, не автоматического прибавления к новому clock. Cancellation до commit оставляет world неизменным; во время/после commit caller разрешает outcome через Snapshot. Time не откатывает принятые данные. Restore/branch принадлежат Snapshot: clock и версии settings восстанавливаются согласованно, новая ветка получает новую timeline identity. Inactive timeline нельзя advance. Restore в прошлое не отрицательный duration и не update существующей истории. Same-timeline historical compare — арифметика; cross-timeline сравнение отказывает даже при равной координате, ancestry обрабатывается внешним owner.

## 12. Документальные walkthrough / proof obligations

| Сценарий | Предлагаемый сквозной результат |
|---|---|
| Zero interval | DAG строит start=end для технического Physics zero path; Time.elapsed=0; prepare advance с zero отвергается. Бесплатного игрового действия не возникает |
| Positive interval | actionCore выдаёт duration; DAG capture→add/interval→domain effects→prepare→Snapshot apply. Clock/end видимы только после acceptance |
| Бой 6 секунд | Combat использует скопированный round_seconds, DAG получает 6s. Time не проверяет боевые настройки. End=start+6s; округления до часа нет |
| Несколько действий внутри часа | Последовательные accepted intervals 6s,12s,30s дают 48s; каждый следующий capture от предыдущего acceptance. Turn sequence не выражает 48s |
| Physics resume | DAG передаёт capture.point=interval.start, compatible accepted continuation от того же base; Physics checks остаются Physics. Для исторического continuation нельзя подменить start текущим latest clock |
| Смена календаря | World prepared settings version принимается Snapshot; simulation seconds не меняются только из-за смены отображения. История читает соответствующую snapshot/version, не latest settings |
| Без настройки календаря | World resolver создаёт обычный Gregorian definition; hours missing→24; initial start missing→once captured UTC+0. UI получает дату/точное время и отдельный turn. Ошибочный custom calendar не заменяется default |
| Два concurrent advance | Одинаковый base, разные IDs: первый accepted, второй conflict, без частичных domain effects |
| Retry unknown commit | Тот же ID/fingerprint; Snapshot outcome accepted возвращает прежние refs. Если outcome ещё неизвестен, не создавать новый advance и не утверждать failure |
| Restore в прошлое / branch | Snapshot читает clock/settings на выбранной точке; новая ветка получает отдельный timeline ID; history сохраняется. DAG передаёт новый capture; старая continuation проходит отдельную owner validation |
| Inactive timeline | Историческое чтение допускается; current read/acceptance advance для inactive отказывает; Time не переключает active timeline |
| Cancellation | До acceptance — только локальные proposals; при неизвестном commit — recovery тем же ID. После accepted clock не вычитается обратно |

Будущие runtime proofs: exact nanosecond roundtrip и signed range boundaries; coherent capture при конкуренции; replay dedup после crash; clock/effects/continuation atomicity при сбое; pinned branch ancestry; restore calendar revision; отсутствие hidden writers; cancellation before/during/after commit. Таблица — design walkthrough, не свидетельство пройденных tests.

## 13. Промежуточный verdict (история; актуальные gates §§24–26)

Исправлены: открытый статус уже принятых defaults, смешение calendar settings с TimeCapture, потенциальное присвоение Time боевых conversions/rules, отсутствие public operation inventory. Добавлены явные local POJO fields, закрытые result/error alternatives для core API, файлы и consumer boundaries. Результат: **CORE API PROPOSAL PRESENT; FOREIGN CONTRACT FREEZE OPEN; NOT CODE-READY**.

Блокеры полной архитектурной приёмки: выразительная World calendar schema и projection I/O/E; coherent Snapshot source implementation contract; initialization и heterogeneous acceptance/status/recovery bindings; actionCore/turn consumer contracts; complete legacy migration ledger. Эти блокеры не требуют полного Physics/GEN/Snapshot DONE. Следующая работа документальная по T2/T4/T5, затем T6/T7; review не заменяет приёмку пользователя. Никакие POJO, ports, DDL или DAG nodes этим обновлением не реализованы. Последующая детализация и актуальный остаток — §§19–21.

## 14. Дополнительное исследование внешних seams и migration ledger

Этот раздел уточняет статусы §§3/11/13 по повторному чтению исходников, не объявляет внешние owners DONE.

### 14.1. Publication/recovery — существующие точные контракты

`application/publication/service/operationLedger.py` уже предоставляет:

- `read(operation_id:EntityUid) -> OperationRecord | None`;
- `recover(operation_id:EntityUid) -> OperationRecord`;
- `cancel(operation_id:EntityUid, fence:int) -> OperationRecord` (positive fence).

Это application seam Publication, а не предлагаемые методы Time. `IOperationStore.record_terminal(scope:CommitScope, outcome)` документирует запись в той же transaction; `record_refusal` допускается после подтверждённого rollback и запрещён при unknown COMMIT. В `SqliteOperationStore` проверяются единый coordinator/access, phases/fence и terminal evidence. Конкретный operation kind для Time-containing runtime PatchSet — существующий SNAPSHOT_APPLY, отдельный TIME_ADVANCE не нужен.

`OperationRecord.terminal` — существующий закрытый union `SnapshotApplyResult | PackActivationResult | GameplayStarted | OperationCancelled | None`. Для runtime advance ожидается SNAPSHOT_APPLY и SnapshotApplyResult либо cancellation; несовпадение kind/fingerprint — contract fault, не новый advance. None/нет записи не доказывает rollback: сначала разрешается судьба отправленного запроса. Recovery caller использует тот же ID и существующий ledger, не вызывает storage напрямую. Exact public error translation ledger → DAG ещё OPEN; внутренние exceptions не скрывать как Time refusal.

`ISnapshotHistoryStore.read(ref, scope)` читает metadata, а не готовое Time state. `IWorldPublicationStore.read(world_uid, scope)` и CommitReadScope дают building blocks согласованного чтения. **Исправление статуса:** read/recover application API существует; отсутствует проверенный Time state binding к нему, а не весь механизм recovery.

### 14.2. Coherent source proposal

Current read: TimeReader делегирует ITimeReadSource; Snapshot integration открывает один read scope, проверяет expected publication, разрешает accepted Time state из pinned head/base и ancestry, выдаёт TimeCapture. Domain state adapter не делает дополнительный latest SQL query вне scope. Historical read фиксирует snapshot ref, читает immutable metadata + Time state; current active check не применяется. Domain state serialization/retention binding остаётся внешним OPEN: нельзя восстановить clock только по metadata.turn_id.

Для calendar read World получает тот же expected publication или historical snapshot ref. Отдельные read calls допустимы при immutable pinned version: если current publication ушла, явно conflict; не возвращать смешанный набор. DAG связывает clock/settings/turn data по publication/snapshot identity. При branch parent другого timeline Time point в новом active capture должен быть явно rebound к новой timeline без изменения coordinate; это Snapshot-owned branch transition, не Time.compare cross-branch.

Initial state: World creation фиксирует accepted settings/start anchor один раз; gameplay-start binding сохраняет Time coordinate zero для новой root timeline атомарно с GameplayStarted. Исходный `GameplayStarted` допускает head=None и не создаёт snapshot tick — нельзя обходить его искусственным turn 1. Требуется extension к initial domain state binding у World/Snapshot; конкретный порт не найден и остаётся OPEN. Branch initialization использует координату branch point, не zero и не новый wall-clock старт.

### 14.3. Writers / consumers / disposition

| Evidence | Retain / replace / gate |
|---|---|
| World.current_tick; increment_tick interface/SQLite UPDATE+commit | Retain до cutover; заменить authoritative clock на accepted Time state. Legacy import значение N интерпретировать как N×3600s **только при подтверждённой версии legacy schema**, не для произвольного нового wire |
| WorldService.create/update/import/_save, BaseRepository.save/upsert; WorldSectionHandler asdict/import | Закрыть обход runtime Time через generic world writes; settings CRUD остаётся World. Snapshot/history import должен сохранять clock provenance, definition import не вправе незаметно заменить live clock. Exact mode/field restrictions принимает World owner |
| deriveWorldUid исключает current_tick | Новое runtime clock также не включать в definition identity. Не копировать список исключений без согласованного wire contract |
| Regions `stateChange/progress.py`, `consumer.py`, `contracts.py`, RegionState.last_eval_tick | Реальная elapsed-time цепочка: progress использует target.strength×elapsed_ticks/(inertia+weight); consumer обновляет last_eval_tick и child state. Явный TODO о Time/LOD. Replace integer elapsed contract на согласованные duration/evaluation facts; formula/inertia/residual ownership остаётся Regions |
| Regions `declaredRegionEdit.py` передаёт elapsed_ticks=0 | Это edit/evaluation, не бесплатное игровое действие; сохранить zero technical semantics. Не запрещать все zero consumers из-за action rule |
| storage TZ needs increment_per_tick, rest/sleep_requirement_ticks | Legacy rates/durations retain до consumer migration. Предложение: сохранить численное значение как rate per 3600s либо duration×3600s по owning schema version; дробные интервалы и остатки обрабатывает Needs/Rest, не Time |
| storage TZ travel_ticks, craft/regeneration | Длительность задаёт actionCore/соответствующий gameplay owner; Time только conversion. Нельзя floor короткое путешествие до нуля |
| storage TZ :2555 interior transitions без временной стоимости | Конфликт с принятым «все действия тратят время». Предложить владельцу Actions различить logical link и игровое действие перехода; Time не назначает произвольную цену |
| storage TZ remaining_ticks/weather_duration; lazy near/medium/far | Weather и lazy owners принимают elapsed interval, рассчитывают overdue events/cadence/residual. Time не запускает N/M scheduling и не обновляет ресурсы |
| Combat round_seconds 4..12/default6/copy at start | Retain нормативный контракт Combat; snapshot copied setting определяет длительность, не latest World settings. Time seconds converter не знает раундов |
| Physics latest capture=start, SI, zero/resume | Передавать TimeInterval/TimeCapture напрямую, без Physics clock aliases. Solver substeps могут быть float numerical internals, но accepted end точный и не округляется из последнего substep |
| SQL turns.turn_id TEXT против world_snapshots.turn_id INTEGER | Разные реальные сущности! Chat turn UID нельзя показывать/передавать как snapshot ordinal автоматически. Public UI turn-number contract требует владельца chat/GEN; Time не выбирает один из счётчиков |

Поиск current_tick/increment_tick/calendar conversions и elapsed_ticks выполнялся по backend/app Python, generic writers прочитаны отдельно. Не охвачены любые динамические SQL/внешние клиенты: перед cutover обязателен write audit на runtime boundary; negative evidence не равняется отсутствию writers. Runtime потребители needs/travel/weather по этому исследованию не признаны реализованными только по наличию ТЗ.

## 15. Исторический Calendar proposal — SUPERSEDED для freeze (§23/T2-TZ)

### 15.1. Выразительность и граница обещаний

Фиксированная схема «одинаковое число дней в каждом месяце» недостаточна. Предлагается data-driven календарь с именованными единицами, упорядоченными периодами, условными вставками и epoch anchors. Prose хранит описание, но не исполняется как код/LLM. Невозможно честно объявить любую мыслимую систему покрытой конечным непроверенным списком rules: неизвестное правило должно давать UnsupportedCalendarRule, не fallback Gregorian. Пользовательская цель «любой вид через настройки» сохраняется; exact grammar и доказательство выразительности — предмет World contract acceptance.

Для review предлагаются две конкретные формы: GregorianCalendarDefinition и RuleCalendarDefinition. Это union конкретных POJO, не `CustomCalendar(payload:dict)` и не произвольный исполняемый script. Gregorian — встроенный алгоритм с proleptic правилами; conventions year zero/до нашей эры требуют отдельной фиксации, не заимствуются молча из datetime (диапазон Python datetime недостаточен).

### 15.2. Exact outer POJO и явно незакрытый rules contract

Предлагаемая композиция папок World calendar (заменяет плоскую карту §6, пока только документ): `identity/refs.py`, `definitions/gregorian.py`, `definitions/ruleCalendar.py`, `definitions/registry.py`, `epochs/epoch.py`, `projection/request.py`, `projection/result.py`, `projection/errors.py`; в каждой leaf папке вместе с init соответственно 2/4/2/4 файла. В корне calendar только init. Settings/timeSettings.py остаётся отдельно. Импорты definitions→identity, epochs→identity+TimePoint, projection→definitions+epochs+Time values; обратных импортов в Time values нет.

| Proposed World-owned POJO | Поля / OPEN seam |
|---|---|
| CalendarVersionRef (`identity/refs.py`) | calendar_key:RegistryKey[WorldCalendarRegistry]; publication:WorldPublicationRef. Предложение использовать уже принятую world publication как version witness, не вводить счётчик версий. Historical resolution через snapshot metadata; точный existing source-revision binding требует World approval |
| GregorianCalendarDefinition | calendar_key:RegistryKey[WorldCalendarRegistry]; description:str; формат имени/описания — разрешённый prose, не идентификатор. Gregorian algorithm fixed; start anchor и world hours передаются отдельно |
| RuleCalendarDefinition | calendar_key:RegistryKey[WorldCalendarRegistry]; description:str; rules:CalendarRuleSet. **CalendarRuleSet OPEN foreign World type**, ни dict/Any, ни непроверенный union не подставлять. Эта форма пока не freeze-ready |
| WorldCalendarRegistry | entries:tuple[GregorianCalendarDefinition \| RuleCalendarDefinition,...], непустая N+1 коллекция, уникальные keys; selected:RegistryKey[WorldCalendarRegistry]. RegistryKey self-reference использует существующий registry механизм, не custom lookup |
| WorldCalendarEpoch | epoch_key:RegistryKey[WorldCalendarEpochRegistry]; calendar_key:RegistryKey[WorldCalendarRegistry]; anchor:TimePoint; label:str; description:str. Epoch numbering rules OPEN у World, не timeline identity. WorldCalendarEpochRegistry — отдельный foreign registry contract OPEN; proposed файл epochs/registry.py (leaf epochs с init итого 3 файла) |
| CalendarProjectionRequest | point:TimePoint; capture:TimeCapture \| HistoricalTimeCapture; settings:WorldTimeSettings; calendar:GregorianCalendarDefinition \| RuleCalendarDefinition; version:CalendarVersionRef; anchor:CalendarStartAnchor. **CalendarStartAnchor OPEN**: точная start-date форма зависит от rules; request equality point/capture и provenance обязательна |
| CalendarProjection | point:TimePoint; version:CalendarVersionRef; date:CalendarDate; time_of_day:CalendarTimeOfDay. **CalendarDate/CalendarTimeOfDay OPEN foreign World POJO**, должны покрывать intercalary/epoch/custom periods; нельзя выдавать year/month/day тройку за универсальный тип |

Prose str в предлагаемых World fields разрешается только как текст описания/подписи; при переносе в доменное ТЗ перечислить эти исключения политики contract-creation. Exact calendar error POJO proposal: CalendarSourceMismatch(expected:WorldPublicationRef, actual:WorldPublicationRef), CalendarPointMismatch(expected:TimePoint, actual:TimePoint), CalendarProjectionOutOfRange(point:TimePoint), UnsupportedCalendarRule(calendar_key:RegistryKey[WorldCalendarRegistry]). Structural rule/start errors используют owning field/model diagnostics общего resolver.

**Историческая signature; требует замены в T2-TZ, не active freeze:** `CalendarProjector.project(CalendarProjectionRequest) -> CalendarProjection | CalendarSourceMismatch | CalendarPointMismatch | CalendarProjectionOutOfRange | UnsupportedCalendarRule`. Чистый Time algorithm, World-owned definitions. Все alternatives перечислены, но поля foreign types выше OPEN: **не готово к production typing**. Полная schema без World design не выдумывается. DAG явно читает настройки нужной версии, затем вызывает выбранное преобразование; projector не читает World и не выбирает новые public операции.

### 15.3. Calendar CRUD requirements к World

Create definition/epoch — prepared World change; read current/historical — обязательно pinned revision; update — новая immutable version. Delete используемой исторической версии запрещён; removal текущего назначения допустим лишь с выбранной заменой и сохранением истории. Для единственного календаря «удалить и остаться без разрешённого календаря» запрещено: требуется явная World operation переключения на canonical Gregorian. Time не имеет этих методов. Exact World preparation I/O/E остаются OPEN foreign contracts; текущий generic dict WorldService не считать их реализацией.

Принято пользователем: изменение hours_per_day создаёт новую версию календарных настроек с anchor в момент изменения. Текущая отображаемая дата и время сохраняются, если допустимы по новым настройкам; иначе требуется явно заданная валидная календарная привязка. Например, 24→30 часов допускает сохранение 18:00; 24→12 при 18:00 требует явной новой привязки, без modulo/clamp. SI-момент мира и прошедшая длительность не меняются. Дальнейшая проекция использует новую версию/anchor, исторические события — действовавшую тогда версию. Проверка и подготовка изменения принадлежат World с чистыми Time conversions; принятие — Snapshot. Не пересчитывать историю от origin по новым hours/day.

## 16. Конкретные внешние изменения на согласование

Другие файлы **не изменены**. Предлагаются:

1. `project_data_storage_tz.md` «Система времени» / «Два масштаба»: заменить session ownership и равенство current_tick=turn_id; описать seconds+nanos, fixed 3600s/hour, configurable hours/day default24; Gregorian current UTC start/custom explicit start. Evidence: принятые решения §1 и World storage.
2. Там же rest/needs/travel/weather: явно версионировать migration tick-based quantities; не менять formula units скрытно. Interior travel zero wording отправить actionCore owner (§14.3).
3. `tz_world_snapshot.md` / owning World plan: initial Time state при gameplay start без snapshot tick, domain state read по scope, atomic Time+effects и branch rebinding; reuse existing OperationLedger. Не добавлять второй Time publisher.
4. Physics owning plan: заменить placeholders TPoint/TInterval/TCapture конкретными Time POJO после их приёмки; сохранить capture=start и accepted continuation provenance. До acceptance только requirement, без импортов.
5. GEN owning plan: требования данных `public publication read → Time current capture`, `actionCore duration → Time prepare`, `same-base domain effects + Time section → Snapshot apply`, `accepted refs → current UI reads`. Это логические зависимости proposal, **не новые NodeIds, child edges или CALL/RETURN bindings**. Exact invocation lifetime/operation ID reuse согласовать у GEN, существующее родство не менять.
6. World calendar owner: N+1 rules/schema/provenance и POJO-policy registration по §15; конкретные files — предложение, не молчаливое создание нового owning-плана.

## 17. Промежуточный пакет приёмки (уточнён §§23–26)

**Verdict: архитектурный proposal исследован и предъявлен; implementation запрещена текущим scope.** Core Time API/file map и responsibilities конкретизированы. Нет основания объявить весь design frozen или старые ТЗ выполненными: foreign calendar rules/start/date schemas, World CRUD preparation и initial/domain-state bindings остаются явно OPEN с владельцами и требуемыми входами/выходами. Runtime proofs остаются будущими тестами, даже при принятии proposal.

На приёмку:

- A1: core POJO/API §§10–11, интервалы [start,end), cross-timeline comparison refusal, без Action/Calendar CRUD в Time.
- A2: pinned captures и atomic Snapshot acceptance, reuse OperationLedger, initialization без искусственного snapshot turn (§14).
- A3: direction/files §6/§15 и bounded calendar proposal; grammar полнота не заявлена, World foreign types остаются blockers соответствующих calendar operations.
- A4 **ПРИНЯТО пользователем:** изменение hours/day через новую version/anchor; допустимые текущие дата и время сохраняются, иначе требуется явная привязка; история и физический момент сохраняются (§15.3). Это принятие поведения, не всех production bindings.
- A5: migration policy и внешние contract requests §§14/16; exact chat turn display binding не приравнивается автоматически к snapshot turn ordinal.

Последовательность будущих документальных работ: принять core решения независимо от calendar grammar; World schema freeze и Snapshot Time binding разрабатываются независимо; затем закрыть exact calendar projection и initialization contracts; интеграционные GEN/Physics bindings только после принятия используемых APIs. Полного DONE соседних проектов ждать не требуется. Ни принятие отдельных пунктов, ни review PASS не разрешает код/cutover без отдельного задания пользователя.

## 18. Уточнение write contract: подготовка, append, принятие

Проверены existing `DomainSectionHandler`, `SnapshotApplyContext`, `IDomainCommitBinding`, `IPublicationCommitStore`, `SectionApplyReceipt`, `SectionStateRef`, `SectionHistoryRef`. Transaction owner port прямо запрещено внедрять domain handlers. Receipt содержит refs, но не свидетельствует о durable commit. Ниже конкретизируется proposal storage seam; DDL/код не создаются.

### 18.1. State и storage POJO

Файлы относительно `backend/app/`:

- `dataModel/time/storage/state.py`: **TimeClockState(point:TimePoint)** — authoritative значение, без календаря, action, turn number или wall-clock. **StoredTimeState(ref:SectionStateRef, state:TimeClockState)** — immutable accepted-state reference; ref.snapshot только WorldSnapshotRef и его world/timeline совпадают с point. Ограничение проверяется моделью, не вводит новый SnapshotRef union.
- `dataModel/time/storage/append.py`: **TimeStateAppend** и **TimeStateAppended** — единственные формы и invariants определены в **H4 «Append, версии и cancellation»**. Используется исходный patch с assigned target publication и source; отдельного поля proposal в request нет. Результат — transaction-local acknowledgement, не public accepted receipt. Этот перечень модулей не вводит вторую декларацию контракта.
- **TimeAppendConflict(expected:TimePoint, observed:TimePoint)** в том же append.py. Дублирование ref с другим payload — infrastructure integrity fault, не «успешный retry».

Time storage directory: state.py, append.py, init = 3 файла. Domain state encoding содержит оба integer компонента без float, schema version задаётся existing FormatVersion. Конкретный canonical manifest ID/SectionKey резервирует существующий registry при implementation freeze; не использовать случайный строковый key.

### 18.2. Внутренний порт Time, не публичный DAG API

`application/time/storage/statePort.py`:

- **ITimeStateReader.read(ref:SectionStateRef, scope:CommitReadScope) → StoredTimeState | None**. Читает ровно ref, не latest. Неподходящий section/world-kind отвергается структурной проверкой; отсутствие required state преобразуется read boundary в TimeStateUnavailable, не zero default.
- **async IBoundTimeStateWriter.append(request:TimeStateAppend) → TimeStateAppended | TimeAppendConflict** — сигнатура и поведение по H4. Writer уже связан с CommitScope. Не имеет commit/rollback/transaction методов и не пишет текущий World row. Проверяет accepted start в supplied base и сохраняет immutable state/history в той же transaction.
- **ITimeCommitBinding.bind(scope:CommitScope) → IBoundTimeStateWriter** — конкретизация существующего IDomainCommitBinding, не новый transaction coordinator.

Storage application folder: statePort.py + init = 2. Concrete backend adapter path предлагается `db/repositories/sqlite/time/stateStore.py` (+init = 2); exact SQL layout и append/history read implementation OPEN. При выборе другого утверждённого domain storage путь пересматривается, scope guarantees сохраняются. Mapping слой импортирует Time POJO, Time pure не импортирует db.

### 18.3. Section handler — exact existing interface specialization

**TimeSectionHandler(DomainSectionHandler[TimeAdvanceSection])**, файл §6:

- `validate(section:TimeAdvanceSection, context:SnapshotValidationContext) → SectionAccepted | SectionRefused`;
- `apply(section:TimeAdvanceSection, context:SnapshotApplyContext) → SectionApplyReceipt | SectionRefused`;
- `encode(section:TimeAdvanceSection) → bytes`;
- `decode(payload:bytes, version:FormatVersion) → TimeAdvanceSection`.

Validate проверяет operation_id, expected_world, active timeline, captured start и положительный interval; читает через context.read_scope. Apply получает writer через bind(context.scope), повторяет необходимые актуальные preconditions и append под назначенным context.world_snapshot. На конфликт — SectionRefused(category=CONFLICT, typed FieldPathError diagnostics). На успешный append — SectionApplyReceipt с state/history refs для Time section. Construction changed:PatchRef конкретизирована в §34.3 через existing PatchOrdinal=0; receipt не является acceptance proof. Сопоставление Time errors с FieldPathError — в handler boundary, через общий механизм, не по message parsing.

Snapshot записывает receipt/history и operation terminal вместе с остальными effects и публикацией. Только committed SnapshotApplyResult позволяет DAG объявить новое время принятым. Storage append не выдаётся пользователю как successful advance. CAS failure/отказ любого другого handler отменяет append общей transaction. Storage не retry-loop и не scheduler.

### 18.4. Публичная boundary DAG остаётся прежней

`prepare_advance(PrepareAdvance) → TimeAdvanceProposal | TimeAdvanceMustBePositive | TimeRangeOverflow` — единственный runtime Time advance preparation contract. DAG собирает TimeAdvanceSection в typed PatchSet и вызывает Snapshot.apply. DAG не получает IBoundTimeStateWriter/CommitScope и не вызывает handler.apply напрямую. Domain-local validation и арифметика допустимы внутри prepare; чужие CRUD/сбор action effects запрещены.

Initialization и branch **не маскировать** runtime append с выдуманным snapshot. Headless gameplay-start state и branch rebind требуют собственных existing World/Snapshot lifecycle bindings; shape их storage source refs пока OPEN. Restore выбирает existing immutable state, а не вызывает Time.set_clock. Этот пункт остаётся отдельным integration gate, а не неявным дополнительным writer.

### 18.5. Принятое правило смены часов в сутках

Пользователь принял правило §15.3: сохранить текущие отображаемые дату/время при допустимости; иначе запросить явную новую календарную привязку. Owning POJO/общая validation проверяют candidate в новых настройках; невалидное изменение не публикуется. Технические transaction/ref bindings продолжают прорабатываться по правилам проекта. Данное решение не означает приёмку всего плана или разрешение implementation.

## 19. Исторический periodic/Gregorian вариант — SUPERSEDED для freeze (§23/T2-TZ)

Повторно проверены `dataModel/registryKey.py` (RegistryKey[R], REF-W membership), `WorldSnapshotMetadata` (state refs могут ссылаться на прошлые snapshots), owning Snapshot map (`GameplayStart` — целевой pregame CAS service, отдельного production файла в проверенной выборке не найдено). Нельзя путать карту плана с существующей реализацией. В working tree обнаружено внешнее изменение `world-generation-plan-dependency-graph.md`; оно не редактируется.

### 19.1. Конкретная базовая grammar

Для замены неопределённого CalendarRuleSet предлагается **PeriodicCalendarRules**: конечный повторяемый цикл лет, каждый год состоит из упорядоченных именованных spans. Такой формат описывает произвольные длины месяцев, недели, дополнительные дни вне недели, високосные месяцы/годы. Gregorian остаётся отдельным built-in алгоритмом, не таблицей 400×365 дней. Это конкретный первый grammar proposal, **не доказательство выполнения требования любого календаря**: нерегулярные бесконечные правила/астрономические наблюдения требуют расширения typed grammar после review, не prose execution.

Типы World-owned, frozen/strict, поля коллекций tuple. `Count` — strict int>=1, `Index` — strict int>=0, `Year` — strict integer (не ограничивать диапазоном datetime). Ссылки на именованные записи — RegistryKey соответствующего ниже реестра; labels/description — явно разрешённый prose str.

| POJO | Exact proposed fields |
|---|---|
| CalendarSpanEntry | system_span:RegistryKey[CalendarSpanRegistry]; label:str; description:str |
| CalendarWeekdayEntry | system_weekday:RegistryKey[CalendarWeekdayRegistry]; label:str |
| CalendarSeasonEntry | system_season:RegistryKey[CalendarSeasonRegistry]; label:str |
| CalendarPeriodEntry | system_period:RegistryKey[CalendarPeriodRegistry]; label:str; from_hour:Index |
| CalendarSpanRegistry / CalendarWeekdayRegistry / CalendarSeasonRegistry / CalendarPeriodRegistry | Каждый содержит entries:tuple своего Entry,…; keys уникальны. Span registry непустой, weekday/season registry могут быть пусты; periods непусты и содержат from_hour=0 |
| CalendarSpanOccurrence | span:RegistryKey[CalendarSpanRegistry]; days:Count; participates_in_week:bool; season:RegistryKey[CalendarSeasonRegistry] \| None |
| CalendarYearPattern | spans:tuple[CalendarSpanOccurrence,...], непустой; одинаковый span key в одном year pattern не повторяется |
| PeriodicCalendarRules | cycle_start_year:Year; cycle:tuple[CalendarYearPattern,...], непустой; spans:CalendarSpanRegistry; weekdays:CalendarWeekdayRegistry; seasons:CalendarSeasonRegistry; periods:CalendarPeriodRegistry; week_anchor_day:strict int; week_anchor_weekday:RegistryKey[CalendarWeekdayRegistry] \| None |

Year pattern выбирается Euclidean modulo `(year-cycle_start_year) mod len(cycle)`, включая отрицательные годы. Число дней в полном цикле положительно. Отсутствие weekdays требует week_anchor_weekday=None; непустая неделя требует валидный anchor key. Week count пропускает spans с participates_in_week=False, такие даты имеют weekday=None. Membership, periods < hours_per_day, unique starts и season references проверяются общим resolver по полному resolved World input, не новым policy engine. Epoch — подпись/система нумерации поверх координаты; не меняет длину секунд и не переключает timeline.

`RuleCalendarDefinition.rules` в этом конкретном proposal имеет тип **PeriodicCalendarRules**, а не общий CalendarRuleSet. Union определений остаётся ровно `GregorianCalendarDefinition | RuleCalendarDefinition`. Unsupported grammar не передаётся в runtime как opaque payload. Добавление новых видов требует явного concrete POJO + алгоритма/validation + расширения union, а N+1 entries внутри существующей grammar не требует добавления enum/кода на каждый календарь.

### 19.2. Date, anchor и projection

Предлагается заменить открытые CalendarDate/CalendarTimeOfDay из §15 следующими конкретными типами:

- **GregorianDate(year:Year, month:strict int[1,12], day:strict int[1,31])**, model validator Gregorian day/month/leap validity. Proposal использует astronomical year numbering (year 0 существует) для вычисления; display era convention остаётся World formatting. Это proposed convention для приёмки, не ранее принятое решение пользователя.
- **RuleCalendarDate(year:Year, span:RegistryKey[CalendarSpanRegistry], day:Count)**; validity зависит от selected year pattern, проверяет pure projection validator.
- **CalendarClockTime(hour:Index, minute:strict int[0,59], second:strict int[0,59], nanoseconds:Nano)**; hour<hours_per_day.
- **CalendarStartAnchor(point:TimePoint, date:GregorianDate | RuleCalendarDate, time:CalendarClockTime)**. Date variant обязан соответствовать definition; не silent conversion. Branch anchor rebinding меняет только timeline identity point через согласованный lifecycle, не date/coordinate.
- **CalendarTimeOfDay(period:RegistryKey[CalendarPeriodRegistry] | None)**. Gregorian builtin periods должны быть объявлены canonical World POJO, а не hardcoded в projector; если эти подписи не настроены для Gregorian, None не означает отсутствие точного clock time.
- **CalendarProjection(point:TimePoint, version:CalendarVersionRef, date:GregorianDate | RuleCalendarDate, time:CalendarClockTime, time_of_day:CalendarTimeOfDay, weekday:RegistryKey[CalendarWeekdayRegistry] | None, season:RegistryKey[CalendarSeasonRegistry] | None)**. Gregorian weekday/season mapping в World canonical definitions требует отдельного binding, не использования Climate SeasonKey как универсального реестра.

CalendarProjectionRequest сохраняет поля §15.2, с конкретными anchor/date/rules выше. Epoch formatting не прячется в projector: отдельный pure **project_epoch(EpochProjectionRequest) → EpochProjection | CalendarPointMismatch | CalendarProjectionOutOfRange**. `EpochProjectionRequest(projection:CalendarProjection, epoch:WorldCalendarEpoch, epoch_anchor_date:GregorianDate | RuleCalendarDate)`; `EpochProjection(epoch_key:RegistryKey[WorldCalendarEpochRegistry], elapsed_calendar_years:strict int)`. Разность календарных лет — только координатное значение; никакого автоматического «нулевой год = первый» в Time. Exact alternate numbering/epoch display rules остаются World proposal, API не считает label арифметикой.

Offset алгоритм: перевести anchor date в integer day ordinal выбранной системы; добавить `(point−anchor.point)` к time-of-day в наносекундах; Euclidean divmod на `hours_per_day×3600×10^9`; прибавить day delta к ordinal; выполнить обратную календарную проекцию. Period берётся из уже resolved periods по resulting hour. Start hour участвует в вычислении — исправляет пробел старой формулы current_tick % hours/day. Циклический календарь использует division по длине цикла и prefix sums внутри bounded pattern; не перебирать миллиарды лет. Gregorian — integer civil-date arithmetic, без datetime range limit. Arithmetic budgets/maximum authored collection sizes требуют policy World, не молчаливого truncation.

### 19.3. Карта дополнительных файлов

World calendar root по-прежнему только init. Новые leaf folders:

- `rules/periodic.py`: PeriodicCalendarRules, CalendarYearPattern, CalendarSpanOccurrence; init → 2 файла.
- `catalogs/spans.py`, `catalogs/weekdays.py`, `catalogs/seasons.py`, `catalogs/periods.py`: соответствующие Entry+Registry; init → 5.
- `dates/date.py`, `dates/clock.py`, `dates/anchor.py`: date union, clock time, start anchor; init → 4.
- В existing proposed `epochs/epoch.py` добавить epoch request/result; epochs/registry.py содержит WorldCalendarEpochRegistry(entries:tuple[WorldCalendarEpoch,...]) с unique key. Итого epochs с init = 3.
- projection/result.py содержит CalendarProjection/CalendarTimeOfDay; число файлов projection остаётся 4. Definitions/ruleCalendar.py импортирует rules/periodic, references и не application.

Public CalendarProjector использует эти данные; calendar pure algorithms при необходимости выделяются в `application/time/calendar/gregorian.py`, `periodic.py`, `projection.py`, `epochs.py` + init = 5. Это **заменяет** прежний `pure/calendarProjection.py`, а не создаёт второй projector. Arithmetic/conversions остаются в pure (2 модуля+init=3). Factory связывает выбранные fixed pure operations, не выбирает DAG workflow. Dispatch по конкретному календарному представлению внутри чистого преобразования — интерпретация данных одной операции, не вызов чужого CRUD/межоперационная orchestration.

## 20. Lifecycle payload proposal и границы реализации

### 20.1. Отделить координату от timeline binding

Runtime TimePoint сохраняет world/timeline. Initial world start ещё может не иметь active timeline: поэтому settings anchor до gameplay-start не должен требовать фиктивного timeline ID. Предлагаемый **CalendarOrigin(date:GregorianDate | RuleCalendarDate, time:CalendarClockTime)** хранится у World как определение даты при simulation coordinate zero. Gameplay start связывает origin с настоящим timeline; CalendarStartAnchor создаётся из origin + bound TimePoint. Таким образом §19 CalendarStartAnchor — runtime/resolved binding, а не обязательный authored field при создании мира. Файл dates/anchor.py содержит оба POJO, новых файлов не требуется.

**InitialTimeFacts(world_uid:EntityUid, seconds:Literal[0], nanoseconds:Literal[0])** — proposed Time POJO в storage/initial.py; только seconds=0,nanoseconds=0 для новой root timeline. **BindInitialTime(world_uid:EntityUid, timeline_id:EntityUid, initial:InitialTimeFacts)** → **TimeClockState** — pure fixed operation `TimeLifecycle.bind_initial`, проверяет world equality; не создаёт timeline. **RebindBranchTime(source:StoredTimeState, target_timeline_id:EntityUid)** → **TimeClockState** — pure fixed operation того же класса; сохраняет world/coordinate, назначает timeline, не доказывает ancestry/разрешение branch. DAG/Snapshot supplies validated branch context. Ошибки world/same-target misuse — shared structural validation; authorization/provenance нельзя подменить pure type check.

Файлы: dataModel/time/storage/initial.py (storage теперь 4 с init), dataModel/time/operations/lifecycle.py (operations теперь 4 с init), application/time/changes/lifecycle.py (changes теперь 3 с init). Authoritative headless state должен храниться в domain storage под publication binding существующего GameplayStart, а не под выдуманным SectionStateRef. **PublicationTimeState(publication:WorldPublicationRef, state:TimeClockState)** — proposed read value в storage/state.py; only started publication, совпадение world/active timeline. Предлагаемый read-source state union закрыт: `StoredTimeState | PublicationTimeState`. Foreign lifecycle storage write capability к GameplayStart/branch остаётся integration proposal, не дополнение SnapshotApplyContext без согласования owner.

### 20.2. Почему не утверждается готовый restore/branch writer

Existing SectionStateRef привязан к SnapshotRef, тогда как GameplayStarted имеет snapshot_head=None; это реальная несовместимость, найденная по POJO. Initial storage нельзя реализовать простым переиспользованием TimeStateAppend. Owner Snapshot должен принять publication-bound domain state retention и atomic binding с GameplayStart/branch. Это точный prerequisite, а не причина заводить Time.commit или отдельный journal.

Restore existing timeline читает StoredTimeState и versioned World settings; новая ветка использует pure rebind и сохраняет publication-bound состояние в общем branch transaction. First accepted snapshot переносит ссылку на новый Time state обычным section writer. Прежние refs удерживаются existing holder/retention механизмом. Time не выбирает target snapshot, не авторизует путешествие во времени и не вычисляет последствия для персонажа.

## 21. Промежуточный итог детализации (calendar выводы заменены §23/T2-TZ)

§19 исторически предлагал заполнение placeholders для periodic/Gregorian scope, но после §23 не закрывает target schemas. §20 конкретизирует root/branch data flow. Названия и поля date/clock/anchor/basic rules из §19 сохраняются только как исторические candidates; их target freeze выполняет T2-TZ. Pure lifecycle inputs остаются proposal §20. **Не закрыты и не замаскированы**: World calendar grammar/epoch conventions, publication-bound state lifecycle binding и actual chat turn-number API. Core Time реализовать сейчас нельзя в рамках документального задания; календарные gaps блокируют только зависимый scope, а не автоматически всю арифметику.

Предлагаемый порядок приёмки: core arithmetic/read/advance отдельно; calendar grammar и numbering conventions обязательно закрыть в T2-TZ; Snapshot owner принимает headless/branch state binding; затем согласовываются exact callers и migration. Проработка не требует полного DONE соседних доменов. Runtime tests/DDL/production ports отсутствуют намеренно; документальная конкретизация не равняется implementation или принятию пользователем.

## 22. Финальная consistency-проверка: зависимости и исправления proposal

ActionCore отложен пользователем: все ранние записи «actionCore OPEN» читаются как deferred integration requirement, а не незавершённая обязанность текущего Time design. Новые action request/result классы не вводятся. Повторный поиск action/turn contracts в backend/app не установил готового actionCore API; этот negative result не переоткрывает отложенную задачу.

### 22.1. Версия календаря — не текущая публикация

В §§15/19 предложенный CalendarVersionRef содержит publication, в которой принято определение. Эта публикация может быть старше capture; требование равенства этих refs было бы ошибочным. Исправленная семантика: **WorldCalendarRead** доказывает, что выбранная definition version действовала на запрошенном snapshot/publication. Proposed World-owned **ResolvedCalendarAt(source:WorldPublicationRef, version:CalendarVersionRef, settings:WorldTimeSettings, definition:GregorianCalendarDefinition | RuleCalendarDefinition, anchor:CalendarStartAnchor)**; source совпадает с current capture.publication. Для истории нужен отдельный **ResolvedHistoricalCalendarAt(source:WorldSnapshotRef, version:CalendarVersionRef, settings:WorldTimeSettings, definition:GregorianCalendarDefinition | RuleCalendarDefinition, anchor:CalendarStartAnchor)**. Version publication не обязана равняться source. World reader проверяет lineage/version validity, Time pure projection проверяет соответствие supplied source/capture и definition/anchor.

Эти POJO предлагаются в `dataModel/world/calendar/projection/request.py`. CalendarProjectionRequest заменяет расплющенные settings/calendar/version/anchor на `resolved:ResolvedCalendarAt | ResolvedHistoricalCalendarAt`, сохраняя point и capture. Current/historical variants обязаны совпадать; конкретный union перечислен. CalendarSourceMismatch из §15 требует расширения source полей на **WorldPublicationRef | WorldSnapshotRef** (ровно эти два POJO), не object. CalendarPointMismatch остаётся без изменения. Immutable version reuse не требует новой календарной версии на каждом advance.

### 22.2. Проверка схемы lifecycle

§20 fixed lifecycle operations — **pure binding helpers для внешнего lifecycle**, не дополнительные CRUD Time. StoredTimeState/PublicationTimeState — два способа ссылаться на состояние одного clock, не два независимых clocks. Snapshot metadata может наследовать state ref прошлой публикации; reader не требует ref.snapshot=current head. Он проверяет, что ref разрешён metadata/ancestry, а не извлекает latest напрямую.

InitialTimeFacts.seconds/nanoseconds в §20 заданы **Literal[0] / Literal[0]** для root; это не произвольный clock setter. Публичный clock reset из этих полей не следует. Branch rebind изменяет timeline identity только при утверждённом внешнем transition. Calendar epoch key не используется вместо timeline_id.

### 22.3. Номер хода: evidence и отделение от Time

В `0001_initial.sql` turns — «один ход игрока, создаётся только при успехе»; поля turn_id TEXT PK, session_id, player_input, game_tick INTEGER nullable, created_at. WorldSnapshotMetadata.turn_id — strict int>=1 и порядок цепочки. Ни TEXT UID, ни nullable game_tick не являются готовым public UI ordinal contract. Предложение владельцу chat/GEN: **DisplayedTurn(number:strict int>=0, source:WorldPublicationRef)**, получение из accepted game-turn semantics; не назначать самостоятельно count SQL rows или snapshot ordinal. Exact owner API остаётся integration OPEN; Time UI facts доступны независимо, но UI «время + номер хода» нельзя объявить интегрированным до принятия этого binding.

### 22.4. Принятые решения против непринимаемых автоматически proposals

Принято пользователем: time units/representation; World ownership; Gregorian+UTC default start/custom explicit start; hours/day default24; immutable history; положительная цена действий; versioned hours/day change с сохранением допустимой даты; actionCore deferred. Periodic-only grammar как предел календарей отвергнута пользователем (§23). Не принято автоматически: astronomical year zero, конкретные file/API names, publication-bound initial storage protocol. Эти предложения требуют итоговой приёмки, но не реализации до неё.

Заявка «любой календарь через настройки» сохраняется целевой. Историческая periodic grammar — reuse candidate одного вида правила, не целевая архитектурная основа и не закрытие schema (§23). Расширение grammar принадлежит World-defined POJO + pure Time algorithms и требует concrete typed alternatives; plugin registry/исполняемый пользовательский код/LLM fallback не добавляются. Неизвестный authored rule отвергается schema admission; UnsupportedCalendarRule применяется к известной version/capability, которую данный projector не поддерживает, не переносит неизвестный raw payload через строгий POJO.

### 22.5. Итоговые gates

| Gate | Статус / зависимость |
|---|---|
| Core Time proposal | Предъявлен: values, arithmetic, capture, preparation, section/storage boundaries; требуется пользовательская приёмка |
| Calendar proposal | N+1/closed-enum архитектура принята; старый periodic union SUPERSEDED; полный enum/POJO/API freeze выполняется T2-TZ |
| Snapshot integration | Contract proposal предъявлен; headless/branch state retention binding — внешний freeze prerequisite, не новый Time publisher |
| ActionCore | DEFERRED / OPEN по прямому указанию пользователя; не блокирует core proposal |
| UI turn contract | OPEN у chat/GEN; существующий TEXT UID не подменяет номер |
| Legacy audit | Независимое статическое ревью получено: [техдолг TIME-DEBT-01…06](./time-domain-review-debt.md). Generic writers, Regions и legacy требования требуют адресной миграции; lifecycle integration остаётся OPEN. Coverage limitations сохранены; runtime proofs не выполнялись |
| TIME-LOG / общий logging facade | Обязателен для будущей production-интеграции (§47); контракт событий и маршрут согласованы. Регистрация и runtime-проверки предстоят на интеграции. Изолированное ядро разрабатывается независимо |
| Production/runtime proofs | NOT STARTED, вне текущего scope |

Следующий допустимый шаг — пользовательская приёмка core proposal и адресные решения по calendar conventions/внешним lifecycle seams. Не создавать новые POJO, DDL, граф или runtime activation на основании этого документа. Повторные технические проверки не должны переоткрывать принятые решения или превращать отложенный actionCore в требование текущего scope.

## 23. N+1 календарей по существующему паттерну движка

**Нормативное уточнение пользователя; имеет приоритет над ограничивающими формулировками §§19/21/22.** Пользователь не принял periodic-only первую версию. PeriodicCalendarRules остаётся примером конкретного правила, а не единственным видом custom calendar и не новым owning фундаментом, который затем придётся заменять.

### Проверенные эталоны

- `dataModel/terrain/terrainRegistryEntry.py`: `system_terrain:RegistryKey[WorldTerrainRegistry]` задаёт world-authored identity; `fill_roles` ссылается на закрытый `TerrainFillRole`; `eligibility` содержит typed EligibilityRule. Пользовательские имена terrain не превращаются в enum members.
- `dataModel/terrain/eligibilityRule.py` + `enums/eligibilityOp.py`: данные rules задаются миром, `op:StrictEnumOnWire[EligibilityOp]` выбирает закрытую семантику GTE/LTE/IN_RANGE/FLAG; model validator проверяет применимость lo/hi. Это прямой пример «настраиваемые данные → engine enum → проверяемая семантика».
- `dataModel/registryKey.py` и `WorldTerrainRegistry`: nominal key + membership в owning registry + canonical entries. Нельзя копировать существующие legacy str/Any из соседних полей эталона; переиспользуется механизм, а не его технический долг.

### Применение к календарям

1. WorldCalendarRegistry — N+1 записи с `RegistryKey[WorldCalendarRegistry]`, произвольными названиями, описаниями и typed настройками. Gregorian — canonical запись/настройка, а не основание делить весь мир на Gregorian и единственный periodic custom.
2. Календарь содержит композицию concrete rule POJO. Каждое rule имеет discriminator `Literal[CalendarRuleKind.<member>]`, где CalendarRuleKind — закрытый enum движка. Payload каждого вида имеет собственные поля/constraints, а общий union перечисляет все поддерживаемые POJO. Ни `kind:str`, ни arbitrary payload, ни открытый runtime plugin/LLM interpretation не допускаются.
3. Месяцы, сезоны, периоды, эпохи — world entries/RegistryKey refs. Их тип/роль, где нужна алгоритмическая семантика, указывает на соответствующий закрытый enum. Enum не содержит month_1/«эльфийский календарь»/имена эпох.
4. Engine описывает конечные виды правил (их полный состав ещё предстоит freeze): структура счёта, повторение, условные вставки/исключения, реформа/anchor, нумерация эпох. Конкретные условия и величины задаются типизированными данными мира. Эти названия — категории для инвентаризации, **не принятый enum или готовый union**.
5. Time интерпретирует принятые rule POJO одной чистой операции projection/validation. World owns authored данные, registry membership/defaults/versioning. DAG явно предоставляет необходимые внешние факты; календарное правило не вызывает scheduler, Events, World CRUD или LLM.
6. Новая авторская запись, использующая существующие enum semantics, проходит import/roundtrip без изменений кода. Новая вычислительная семантика требует engine enum member + concrete POJO/validator/algorithm и явного version/capability gate. Нельзя обещать новую семантику только новым названием записи.

### Disposition прежнего calendar proposal

`GregorianCalendarDefinition | RuleCalendarDefinition(PeriodicCalendarRules)` как **полный публичный union — REDESIGN REQUIRED**, не целевой freeze. Periodic/Gregorian algorithms и date arithmetic сохраняются reuse candidates. Закрытие CalendarProjectionRequest/CalendarProjection зависит от полноценной композиционной схемы правил, а не выдаётся за выполненное §19. Core TimePoint/Duration/Interval/advance и Snapshot boundaries от этой смены не зависят.

Следующий calendar design gate: инвентаризировать существующие engine enums на применимость; предъявить полный closed CalendarRuleKind, concrete POJO union, правила совместимости/порядка и неоднозначности; проверить Gregorian, неравные месяцы, вставные дни/месяцы, непериодические исключения и реформы, эпоху от принятого события. Документировать каждый неподдержанный случай, не скрывая его behind unsupported payload. Этот gate — текущая документальная работа, не разрешение реализовывать периодическое ограничение раньше остальных.

## 24. T2-TZ — обязательный шаг полного календарного ТЗ

**Добавлен по прямому запросу пользователя. Статус SPECIFICATION PROPOSAL предъявлен в §§29–33; accepted calendar freeze BLOCKED до приёмки и закрытия integration prerequisites.** Это не optional follow-up и не задача «уточнить при реализации». Полное ТЗ подготавливается разделом этого owning-плана: текущее ограничение «менять только Time-план» сохраняется. После отдельного разрешения нормативный текст можно перенести в `docs/tz_time.md`/World owning ТЗ без дублирования SoT; сейчас новые документы не создаются.

Цель: полностью закрыть вопрос N+1 календарей как world-authored данных поверх закрытых engine enums. Periodic-only MVP вместо этого результата запрещён. Предварительные §§15/19 не являются утверждённой схемой.

### Атомарные документальные подшаги

| ID | Prerequisites | Один проверяемый результат |
|---|---|---|
| TZ-1 | T0, §23 | Инвентарь требований и существующих registry/enum механизмов: reuse/new/deprecate с путями и evidence; перечень календарных сценариев и неопределённостей |
| TZ-2 | TZ-1 | Нормативная семантика календаря: composition/order правил, ordinal/anchor, эпохи/нумерация, реформы/исключения, неоднозначность и допустимые зависимости от явных фактов |
| TZ-3 | TZ-2 | Полный closed engine enum catalog: конкретные members, смысл, файл/owner, неизвестные значения/version compatibility; ни одного «категории уточним позже» |
| TZ-4 | TZ-3 | Exact World-owned N+1 POJO catalog: каждое поле/тип/required/null/default/constraints/refs, concrete discriminated unions, SCHEMA_ID/wire/serialization/version; explicit Gregorian canonical data |
| TZ-5 | TZ-4 | Exact публичный projection/validation API: Input/Output/Error, producer/consumer, coherent source/version, pure semantics, обратное преобразование и ambiguity policy; CRUD requirements World без присвоения их Time |
| TZ-6 | TZ-5 | Единая актуальная class/factory/file/import map с counts; старые альтернативные карты помечены SUPERSEDED у места использования, без второго active определения |
| TZ-7 | TZ-6 | Документальная verification matrix и соответствие правилам; zero unresolved calendar-local contracts; пакет пользовательской приёмки |

### Обязательные критерии завершения

- Любые новые имена/записи, использующие поддержанные engine semantics, задаются данными мира и проходят общий POJO/REF-W механизм; новый авторский календарь не требует нового enum member.
- Все вычислительные виды правил — закрытые enum + concrete POJO; нет raw payload, Any/object/dict, произвольных имён callbacks, пользовательского executable code или скрытого LLM fallback.
- Схема покрывает согласованные виды календарных правил, включая периодические и непериодические конструкции. Граница выразительности описана явно; непокрытый пользовательский requirement блокирует DONE до решения пользователя, а не автоматически переносится «на потом».
- Exact positive/negative примеры: Gregorian вековые leap exceptions; 10/30-часовые сутки; неодинаковые месяцы; вставные дни вне недели; вставной месяц; непериодическая датированная реформа; эпоха от принятого события; большие/отрицательные координаты; неизвестный enum/registry ref; конфликт правил; отсутствующая custom start; hours/day change с недопустимым текущим часом.
- Каждому примеру предъявить input settings, ожидаемую дату/ошибку, правила validation и основания детерминизма; отдельно roundtrip и неоднозначные даты. Это документальные доказательства; runtime tests только после разрешения кода.
- Нельзя скрыто ограничить range datetime или пересчитывать годы циклом до заданного момента; описать алгоритмы, overflow и complexity/budgets без изменения точности.
- World owns settings/versions, Time — pure semantics, DAG — передача фактов/операций, Snapshot — acceptance. Events/Actions/Physics не импортируются внутрь calendar projector ради lookup.
- Полностью закрыты calendar-local enum/POJO/API/files; внешние deferred actionCore контракты не мешают этому DoD. Snapshot integration может оставаться отдельным gate, но требуемый от него exact seam обязан быть сформулирован.

DONE только после документального review и явной пользовательской приёмки ТЗ. До этого никакие calendar POJO/tests/fixtures/DDL не реализуются. Даже DONE не разрешает production cutover.

## 25. T-RULE — аудит соответствия плана правилам агента

### Проверенные источники и текущий результат

Проверены применимые правила; ссылки ниже — нормативные источники, а не декларация PASS будущего кода. Root AGENTS.md ранее не найден; это не отменяет `.cursor/rules`. При следующем freeze повторить discovery вложенных инструкций для фактически выбранных paths.

| Правило | Проверка плана / verdict |
|---|---|
| [code-gates](../rules/code-gates.mdc) | Документальный scope соблюдён. **BLOCKED для реализации:** календарные enum/POJO/API не frozen; новый T2-TZ закрывает обязательный gate. Нельзя считать весь план compliant для исполнения |
| [contract-creation](../rules/contract-creation.mdc), [type-kind-str-fields](../rules/type-kind-str-fields.mdc) | RegistryKey/closed enum pattern принят; **OPEN** exact calendar enum и unions. В TZ-3/4 обязательна инвентаризация reuse и всех prose-str исключений |
| [dataModel-no-hardcode](../rules/dataModel-no-hardcode.mdc), [pojo-world-row-wire](../rules/pojo-world-row-wire.mdc), [json-validation-architecture](../rules/json-validation-architecture.mdc) | World POJO defaults, общий resolver/WorldSlice закреплены. **OPEN** exact replacement wire/schema для удаляемого calendar dict, не выбирать при кодировании |
| [runtime-world-edit-policy](../rules/runtime-world-edit-policy.mdc) | Есть начальный раздел, missing ≠ invalid, preview без writes, общий diagnostic path. Exact reason/action/log binding ещё integration gate, не готовый runtime proof |
| [layer-boundaries](../rules/layer-boundaries.mdc), [class-size-limit](../rules/class-size-limit.mdc) | Ownership и запрет скрытого CRUD соблюдены на уровне намерения. Требуется финальная проверка каждого pipeline/helper/error path по consolidated map. Размеры production classes пока неприменимы: код не создавался |
| [folder-composition](../rules/folder-composition.mdc) | Предложенные leaf folders имеют до 5 файлов с init. **OPEN** единая пересчитанная карта после §23 redesign; исторические counts не доказывают final compliance |
| [documentation-layout](../rules/documentation-layout.mdc) | PASS текущей правки: изменён только owning plan; ТЗ-шаг пока пишет сюда по прямому ограничению пользователя |
| [legacy-folder](../rules/legacy-folder.mdc), [refactor-safety](../rules/refactor-safety.mdc) | **PARTIAL:** исследованные writers/callers есть, но не все строки ledger имеют clickable definition/caller links и complete disposition. До T7 это обязательно исправить; global negative search не substitute |
| [dag-generator-interface](../rules/dag-generator-interface.mdc), [frozen-node-contracts](../rules/frozen-node-contracts.mdc) | Конкретные ноды/родство не менялись. Добавляется явный target HTTP path ниже; без принятых GEN bindings runtime activation BLOCKED |
| [project-context](../rules/project-context.mdc), [database-migrations](../rules/database-migrations.mdc) | Код/DDL/server/commits не затронуты. Future DDL только 0001_initial.sql + model sync; новые migration files не предлагать |

### Исправления, внесённые этим аудитом

1. T2-TZ стал обязательным predecessor календарной части T3 и T-RULE; больше нельзя перейти от списка идей к POJO реализации.
2. Обязательный target внешнего API: **app/api → engine DAG → согласованная нода → public Time operation**. HTTP route не вызывает writer/prepare+commit самостоятельно. DAG не делает HTTP self-call. API route paths/NodeIds не вводятся до совместной GEN-приёмки. После cutover прежний обход удаляется, а не сохраняется debug fallback.
3. Подготовка advance описана как fixed pipeline. Для соответствия принятому именованию public pipelines предлагается freeze rename: **ITimeAdvancePipelineOpenPipeline / TimeAdvancePipelineOpenPipeline.prepare_advance(PrepareAdvance)**, файл `application/time/changes/advancePipelineOpenPipeline.py`; прежние имя preparer и метод prepare — **SUPERSEDED proposal names**, не production rename; активное имя в §§6/11 приведено к Pipeline. Factory `make_time_advance_pipeline()->ITimeAdvancePipelineOpenPipeline`. Pure arithmetic/reads не переименовывать Pipeline ради симметрии. Остальные I/O/E сохраняются.
4. Все карты §§6/15/19 читаются как история proposal до TZ-6: никакой код не должен выбирать между ними. TZ-6 обязан заменить их одной active map и снабдить point-of-use supersession, иначе T-RULE FAIL.

### DoD окончательной проверки всего плана

Reviewer читает весь план, не только последний appendix. Для каждого шага: prerequisite graph без циклов; один атомарный результат; exact ownership/file/signature; POJO/enum freeze; legacy definition+caller links+disposition+cutover gate; folder counts; отсутствие hidden orchestration; evidence/status. Отдельно проверяет сохранение принятых решений пользователя и отсутствие их повторного OPEN. По каждому правилу — PASS/FAIL/NOT APPLICABLE с обоснованием; для каждой FAIL — исправление и повторная проверка. Внешний deferred actionCore обозначается DEFERRED, не FAIL core Time.

**Текущий честный verdict: документальный scope соблюдён, полное соответствие плана execution-gates пока НЕ достигнуто.** Добавление этого checklist не исправляет автоматически findings. Calendar freeze блокирует календарный core; core file-map/contract gaps и документальный linked legacy inventory блокируют приёмку соответствующего core slice. Реализация самой legacy migration не является prerequisite core (§26). Нельзя объявить «план полностью соответствует правилам» до их фактического закрытия. Review PASS не заменяет пользовательскую приёмку.

## 26. Core сначала, реализация техдолга после core

**Принято пользователем.** Этот раздел уточняет зависимости предыдущих gates; не отменяет исследование legacy и не объявляет production cutover выполненным.

| Этап | Обязательный prerequisite | Что не обязано быть реализовано заранее |
|---|---|---|
| Core design / приёмка | Exact используемые Time POJO/enum/API, ownership/file map, известные legacy seams/disposition; T2-TZ для календарной части | Перевод legacy consumers, удаление World.calendar dict/increment_tick, обновление старых per-tick правил |
| Изолированная реализация core — только после отдельного разрешения | Принятый core plan и contracts; тестовые bindings не выдают фиктивную готовность production | ActionCore и полная миграция существующих callers; полного DONE Physics/GEN/Snapshot не требуется |
| Реализация migration/debt | Готовый проверенный core + принятые replacement bindings | Не требует повторно реализовывать core; каждый consumer мигрируется отдельным атомарным срезом |
| Runtime integration / cutover | Нужные Snapshot/GEN contracts, атомарность, миграция writers и consumers затронутого flow, удаление обходов, tests | Несвязанный техдолг других flows не блокирует автоматически |

**Что относится к отложенному техдолгу:** удаление raw World.calendar и его import/update/export bypass; замена increment_tick; migration Regions elapsed_ticks/last_eval_tick; перевод legacy needs/rest/travel/weather rates; отключение прежних routes/callers после готовности согласованной замены. До их среза legacy остаётся существующим поведением и явно помечается unmigrated, но новый core не зависит от raw dict или прямого commit.

**Что не переносится под видом техдолга:** неизвестные поля/enum/API core; смешение ответственности; отсутствующая валидация настроек; неподтверждённая точность; скрытый writer/dispatcher в новом core; fake Snapshot refs; неутверждённая календарная grammar, которую использует реализуемый календарный модуль. Эти gaps закрываются до соответствующего core кода.

Linked legacy inventory — документальная обязанность до приёмки плана, а не требование предварительно переписать legacy. T-RULE проверяет core и migration readiness раздельно: допустим verdict **CORE READY / MIGRATION PENDING**, когда core contract gates действительно закрыты. Сейчас такого verdict для всего core ещё нет из-за T2-TZ и core consolidated-map gaps; проверенные независимые части могут предъявляться отдельно. Нельзя запрещать core только потому, что migration ещё не выполнена; нельзя включать production flow с оставшимся обходом только потому, что core готов.


## 27. Финальная редакционная проверка противоречий

Проверен план целиком с учётом уточнений пользователя и внесённых внешним ревью ссылок на `time-domain-review-debt.md`. Чужие findings и файлы сохранены. Исправления внесены в исходные формулировки, а не только новым приоритетным appendix:

- Единое активное имя подготовки: ITimeAdvancePipelineOpenPipeline / TimeAdvancePipelineOpenPipeline.prepare_advance, advancePipelineOpenPipeline.py, make_time_advance_pipeline; старые имена не используются в текущем API inventory.
- Gregorian/Periodic полный union и его file maps помечены SUPERSEDED у места описания. N+1/closed-enum composition и обязательный T2-TZ остаются единственным целевым направлением. Частные algorithms — candidates, не второе активное ТЗ.
- T3 разделён на T3-A и T3-C: reads/advance зависят от core arithmetic, а не от календарной grammar. Общее review всего proposal ждёт обе части; отдельный core slice может пройти свой T-RULE/приёмку независимо.
- ActionCore DEFERRED; миграция legacy выполняется после core. Нужные собственные core contracts/документальный inventory не названы техдолгом, который можно отложить за код.
- Initial root coordinate — Literal[0] seconds/nanos. При отсутствии snapshot используется publication-bound accepted state, не фиктивный snapshot ID.
- Ошибки core перечислены в §10; строка первоначальной карты больше не объявляет весь error catalog отсутствующим. Calendar errors остаются частью T2-TZ.
- Ранние verdict и folder counts обозначены промежуточными; общий актуальный статус вынесен в начало. Не заявлены полный freeze, T-RULE PASS или runtime readiness.

Оставшиеся OPEN — реальные задачи, а не конкурирующие решения: T2-TZ, окончательная core file/import map, initial/branch acceptance binding, UI turn binding. ActionCore — отдельно отложен. Техдолг — отдельный последующий migration scope. Проверка формулировок не закрывает эти задачи и не разрешает implementation.

## 28. Публичные settings contracts через DAG — обязательное требование

Уточнено пользователем: публичные контракты нужны **для самих настроек**, не только для арифметики, calendar projection и advance clock. Владение остаётся World. Существующий WorldService с dict payload не выполняет требование.

Обязательный inventory для T2-TZ/TZ-5:

| World-owned public operation | Применимость / смысл |
|---|---|
| Read current time settings | Получить WorldTimeSettings и применимые calendar bindings на expected publication; без независимого latest/fallback |
| Read historical time settings | Получить настройки и версии, действовавшие на заданном snapshot; не менять active timeline |
| Prepare initial time settings | Создать настройки при инициализации мира: owning POJO defaults, explicit custom start, supplied once-captured UTC для standard start |
| Prepare update time settings | Изменить разрешённые поля, включая hours_per_day; сохранить допустимую дату/время либо потребовать explicit anchor; новая version без изменения physical clock |
| Read calendar registry / definition / epoch | Typed N+1 записи и refs на согласованной версии, не raw JSON |
| Prepare create/update calendar и epoch | Создание world entries; update создаёт новую версию; события/выбор момента передаёт DAG, World не наблюдает их самостоятельно |
| Prepare select calendar | Изменение выбранного календаря через owning World operation, без изменения clock |
| Prepare remove calendar assignment/entry | Только допустимые World policy удаления с сохранением retained history и разрешённого выбранного календаря; exact applicability/отказы freeze в ТЗ |

Standalone delete WorldTimeSettings, удаление удерживаемой исторической версии, generic set arbitrary field и прямой commit настроек запрещены. Restore/branch не заменяются CRUD настроек. Сброс на default, если нужен, должен быть явной typed update operation, а не невалидным/пустым payload с молчаливым исправлением.

Для **каждой** строки TZ-5 обязан предъявить exact public interface/method/file, Input/Output/Error POJO и полный union, source/publication/version guards, idempotency, validation/default policy, preparation/acceptance boundary, DAG caller requirement, legacy disposition и gate. Этот inventory пока не exact API и не закрывает freeze одним перечислением названий. Placement: owning World application operations и World dataModel; конкретные пути закрываются TZ-6, не выбираются при реализации.

Внешний API, включая будущий editor/debug, направляет выполнение через DAG; DAG вызывает World public operations непосредственно, без HTTP self-call. DAG явно связывает World settings result с Time input. Ни TimeReader, ни CalendarProjector не вызывают World settings CRUD скрытно. Изменения принимаются согласованным World/Publication lifecycle; runtime changes — через общий Snapshot acceptance. Route не реализует собственный validate→write→publish pipeline. Preview использует тот же согласованный DAG-путь и общую POJO validation без writes.

**Gate:** calendar/settings core contract freeze неполон без этого public settings inventory с exact signatures. Отложенная реализация legacy migration не отменяет требования сначала описать новую public boundary. Конкретные NodeIds, CALL/RETURN и HTTP routes по этому разделу не создаются и требуют отдельной GEN-приёмки.

## 29. T2-TZ — цельный кандидат нормативного контракта

**Статус: SPECIFICATION PROPOSAL, требуется пользовательская приёмка.** Этот раздел заменяет календарные варианты §§15/19/22, не меняет core Time values. Вводит закрытую композиционную grammar, а не enum имён календарей. Не утверждается математическая возможность описать произвольную неизвестную вычислительную семантику: новые engine operations требуют нового concrete enum/POJO; произвольные данные мира в рамках operations не требуют изменения кода. Это применение принятого N+1, не periodic-only ограничение.

### 29.1. Типы и enums

Общие constraints: Int — strict integer arbitrary precision для календарных индексов; Nat>=0; Pos>=1; Text — str только display/description. Runtime seconds/nanos сохраняют bounds §10. N+1 keys — RegistryKey owning registry, snake_case, membership через общий REF-W. Все models frozen/extra-forbid; payload defaults только из owning POJO; tuples immutable. Schema identity — `SCH-WORLD-TIME-SETTINGS-V1`; format version=1 (предложение namespace, проверка collision при общей registry registration до кода).

Закрытые enums (новые, engine-owned, `dataModel/world/calendar/enums/rules.py`):

- CalendarPredicateKind: ALWAYS, YEAR_MODULO, YEAR_RANGE.
- CalendarEditKind: INSERT_SPAN, REPLACE_SPAN, REMOVE_SPAN.
- CalendarWeekMode: CONTINUOUS, RESET_AT_YEAR.
- CalendarNumbering: ASTRONOMICAL, NO_YEAR_ZERO.
- CalendarSpanRole: MONTH, INTERCALARY.

Каждый tagged POJO имеет `kind:Literal[соответствующий enum member]`. Unknown member — structural rejection, не fallback. Имена календарей/месяцев/сезонов не входят в эти enums. Canonical Gregorian — данные правил ниже, а не второй public definition class.

### 29.2. POJO grammar и однозначный порядок

В этой таблице каждое поле обязательно, если default/nullable явно не указан. Own registry keys помечены сокращением Key[R]=RegistryKey[R]. Реестры содержат `entries:tuple[Entry,...]`, unique system keys; CalendarRegistry непустой, остальные могут быть пусты только при отсутствии соответствующих refs. Реестры: WorldCalendarRegistry, CalendarSpanRegistry, CalendarWeekdayRegistry, CalendarSeasonRegistry, CalendarPeriodRegistry, WorldCalendarEpochRegistry.

| POJO | Поля |
|---|---|
| SpanEntry | system_span:Key[CalendarSpanRegistry]; display_span:Text; role:CalendarSpanRole |
| WeekdayEntry / SeasonEntry | system_weekday:Key[CalendarWeekdayRegistry], display_weekday:Text / system_season:Key[CalendarSeasonRegistry], display_season:Text |
| PeriodEntry | system_period:Key[CalendarPeriodRegistry]; display_period:Text; from_hour:Nat; from_minute:DefaultWhenMissing[int 0..59]=0 |
| CalendarSpan | span:Key[CalendarSpanRegistry]; days:Pos; counts_in_week:bool; season:Key[CalendarSeasonRegistry] \| None |
| AlwaysPredicate | kind=ALWAYS |
| YearModuloPredicate | kind=YEAR_MODULO; modulus:Pos; residue:Nat (<modulus); offset:Int |
| YearRangePredicate | kind=YEAR_RANGE; first:Int; last:Int; first<=last |
| CalendarCondition | all_of:tuple[AlwaysPredicate \| YearModuloPredicate \| YearRangePredicate,...]; none_of:tuple[AlwaysPredicate \| YearModuloPredicate \| YearRangePredicate,...]. all_of empty=True, none_of empty=True; no opaque expressions |
| InsertSpanRule | kind=INSERT_SPAN; condition:CalendarCondition; after:Key[CalendarSpanRegistry] \| None; value:CalendarSpan. after=None означает начало года |
| ReplaceSpanRule | kind=REPLACE_SPAN; condition:CalendarCondition; value:CalendarSpan. Заменяется occurrence с value.span |
| RemoveSpanRule | kind=REMOVE_SPAN; condition:CalendarCondition; span:Key[CalendarSpanRegistry] |
| CalendarDefinition | system_calendar:Key[WorldCalendarRegistry]; display_calendar:Text; description:Text; numbering:CalendarNumbering; spans:CalendarSpanRegistry; weekdays:CalendarWeekdayRegistry; seasons:CalendarSeasonRegistry; periods:CalendarPeriodRegistry; base_year:tuple[CalendarSpan,...]; rules:tuple[InsertSpanRule \| ReplaceSpanRule \| RemoveSpanRule,...]; week_mode:CalendarWeekMode; week_anchor_ordinal:Int; week_anchor_index:Nat |
| CalendarDate | year:Int; span:Key[CalendarSpanRegistry]; day:Pos |
| CalendarClockTime | hour:Nat; minute:strict int[0,59]; second:strict int[0,59]; nanoseconds:Nano |
| CalendarOrigin | date:CalendarDate; time:CalendarClockTime |
| CalendarAnchor | coordinate_seconds:I64; coordinate_nanoseconds:Nano; origin:CalendarOrigin. Не требует timeline до gameplay; scope задаётся versioned World binding |
| CalendarEntry | definition:CalendarDefinition; anchor:CalendarAnchor |
| WorldTimeSettings | hours_per_day:DefaultWhenMissing[Pos]=24; calendars:WorldCalendarRegistry; selected:Key[WorldCalendarRegistry]; epochs:WorldCalendarEpochRegistry |
| WorldCalendarEpoch | system_epoch:Key[WorldCalendarEpochRegistry]; display_epoch:Text; description:Text; calendar:Key[WorldCalendarRegistry]; start_seconds:I64; start_nanoseconds:Nano; start_year_label:Int |

WorldCalendarRegistry entries — CalendarEntry, identity projection — entry.definition.system_calendar. Поля description/display разрешены prose, никакой код из них не исполняется. CalendarDefinition — единственный public definition type. GregorianDate/RuleCalendarDate/PeriodicCalendarRules и их union не используются целевым API.

Порядок: взять base_year, применить подходящие rules в порядке tuple. У replace/remove цель обязана существовать, у insert — отсутствовать; after обязан существовать. Повторный ключ occurrence запрещён, длина итогового года положительна. Не исправлять конфликт приоритетом из имени/key. Order tuple — authored часть семантики и fingerprint. Modulo применяется к внутреннему astronomical year после конверсии numbering; для NO_YEAR_ZERO внешнее 0 invalid, отрицательное y преобразуется в y+1. Изменять numbering допустимо только новой версией/anchor.

Calendar spans и годы не обязаны быть периодическими: YEAR_RANGE разрешает разовые и ограниченные исторические exceptions, сочетание range+modulo — временные правила. Реформа даты — новая версия с anchor, не разрушительная перепись старого алгоритма. Эпоха от события задаётся явно принятым моментом World operation; Time не читает Events. Future неизвестная дата события не становится исполняемым calendar rule.

### 29.3. Validation, defaults, bounds

World resolver проверяет registry membership, уникальность periods/from_hour, from_hour<hours/day и наличие периода 0, clock hour<hours/day, day<=resulting span.days, validity selected/epoch refs. Empty weekdays: все weekday outputs=None, anchor index=0. Nonempty weekdays: anchor index<len. INTERCALARY не навязывает counts_in_week: автор задаёт явно.

Проверка rules охватывает все классы годов: boundaries YEAR_RANGE разделяют шкалу на конечные области; внутри области истинность modulo периодична с LCM модулей. Анализ/расчёт должны иметь явный execution budget, передаваемый caller, а не обрезать правила. **CalendarBudget(max_rule_checks:Pos, max_year_patterns:Pos)** — application request data, не world setting. Недостаток budget → CalendarBudgetExceeded; не принятие непроверенного объекта. Большой LCM может потребовать больше budget или улучшения алгоритма; это прозрачный отказ по ресурсу, не изменение календаря. Количество прошедших лет не перебирается: prefix sums + циклы/области; signed arithmetic и floor division поддерживают отрицательные годы.

Gregorian canonical settings: 12 span entries с conventional lengths, February replace 29 при year%4=0 AND NOT year%100=0, затем February replace29 при year%400=0; numbering NO_YEAR_ZERO, weekdays Monday…Sunday, continuous week. Canonical epoch/season/period display entries — World data; их точные подписи и canonical anchor weekday подлежат fixture-spec freeze, не literals алгоритма. **Это оставшийся конкретный gap canonical data**, не разрешение агенту выбрать значения в коде.

Отсутствующие standard settings готовятся fixed World initializer из supplied UTC instant и canonical POJO. Custom creation требует explicit origin. JSON null не missing. JSON codec I64 components — decimal strings на внешней transport boundary, strict ints внутри application/canonical codec; единственное место conversion — согласованный transport codec, не domain coerce. Wire choice — proposal для приёмки API owner, не изменение текущих routes.

### 29.4. Pure projection API

CalendarVersionRef(calendar_key:Key[WorldCalendarRegistry], publication:WorldPublicationRef) сохраняется. **ResolvedCalendarAt(source:WorldPublicationRef | WorldSnapshotRef, version:CalendarVersionRef, settings:WorldTimeSettings)** — World reader гарантирует applicability version и выбранного calendar. Union source ровно два названных POJO; World-owned version evidence, не календарный latest lookup.

**CalendarProjectionInput(point:TimePoint, capture:TimeCapture | HistoricalTimeCapture, calendar:Key[WorldCalendarRegistry], resolved:ResolvedCalendarAt, budget:CalendarBudget)**.
**CalendarProjection(point:TimePoint, version:CalendarVersionRef, date:CalendarDate, time:CalendarClockTime, weekday:Key[CalendarWeekdayRegistry] | None, season:Key[CalendarSeasonRegistry] | None, period:Key[CalendarPeriodRegistry], epoch:Key[WorldCalendarEpochRegistry] | None, epoch_year:Int | None)**. Epoch selection — последняя applicable start этого calendar в supplied version, равные starts запрещены; до первого epoch обе nullable fields=None. Epoch year = date year − projected epoch-start year + start_year_label с numbering conversion, label convention не меняет физический год.

Ошибки, конкретные POJO: **CalendarSourceMismatch(expected:WorldPublicationRef | WorldSnapshotRef, actual:WorldPublicationRef | WorldSnapshotRef)**; **CalendarScopeMismatch(expected:TimeScope, actual:TimeScope)**; **CalendarBudgetExceeded(budget:CalendarBudget)**; **CalendarInvalid(issues:tuple[FieldPathError,...])** непустой; **CalendarTimeOverflow(operation:CalendarConversionKind)**, где закрытый enum CalendarConversionKind=PROJECT/RESOLVE (enums/rules.py).

`CalendarProjector.project(CalendarProjectionInput) → CalendarProjection | CalendarSourceMismatch | CalendarScopeMismatch | CalendarBudgetExceeded | CalendarInvalid | CalendarTimeOverflow`.

Обратная операция: **CalendarResolveInput(resolved:ResolvedCalendarAt, calendar:Key[WorldCalendarRegistry], date:CalendarDate, time:CalendarClockTime, scope:TimeScope, budget:CalendarBudget)**; **TimeScope(world_uid:EntityUid,timeline_id:EntityUid)** — отдельный value POJO в dataModel/time/values/point.py, не фиктивный TimePoint с игнорируемой координатой. `CalendarProjector.resolve(CalendarResolveInput) → PointResult | CalendarSourceMismatch | CalendarInvalid | CalendarBudgetExceeded | CalendarTimeOverflow`. Scope обязан совпадать с world и выбранной timeline source; при несовпадении CalendarInvalid с field-path диагностикой. Вход закреплён на **одной версии**, поэтому ambiguous dates разных реформ не угадываются: caller выбирает version. Выбор применимой исторической версии — World read, не reverse projector.

## 30. Публичные settings contracts — exact proposal

Все операции настроек Time-owned, зовутся DAG; World* в именах обозначает scope мира. Scope read/apply не открывается в HTTP. Value outputs reusable без копии схемы. Preconditions повторно проверяются при acceptance; preparation не пишет. Исходный WorldTimeSettings приходит из coherent WorldTimeSettingsReader, не caller-authored proof. Актуальные existing signatures и proposed дополнения приведены в SETTINGS-CONTRACT-2026-11-21 и S2–S4.

Общие POJO:

- **TimeSettingsRead(expected:WorldPublicationRef)**; **HistoricalTimeSettingsRead(snapshot:WorldSnapshotRef)**.
- **TimeSettingsCapture(source:WorldPublicationRef, settings:WorldTimeSettings, versions:tuple[CalendarVersionRef,...])**; **HistoricalTimeSettingsCapture(source:WorldSnapshotRef, settings:WorldTimeSettings, versions:tuple[CalendarVersionRef,...])**. Ровно одна version на каждый calendar key; world совпадает, применимость подтверждает World reader. Без versions нельзя построить ResolvedCalendarAt достоверно.
- **SettingsPreparationBase(operation_id:EntityUid, capture:TimeSettingsCapture, clock:TimeCapture, budget:CalendarBudget)**; publication equality обязательно, clock scope active.
- **PreparedTimeSettingsChange(operation_id:EntityUid, expected:WorldPublicationRef, before:WorldTimeSettings, after:WorldTimeSettings, effective_at:TimePoint)**. Proposal полного typed settings state, не arbitrary world replacement; fingerprint включает все поля.
- **SettingsConflict(expected:WorldPublicationRef, observed:WorldPublicationRef)**; **SettingsNotFound(world_uid:EntityUid)**; **SettingsInvalid(issues:tuple[FieldPathError,...])** nonempty; **SettingsAnchorRequired(calendar:Key[WorldCalendarRegistry], current:CalendarClockTime)**; **SettingsInUse(calendar:Key[WorldCalendarRegistry])**.

| Operation / request POJO fields | Exact result alternatives |
|---|---|
| read_current(TimeSettingsRead) | TimeSettingsCapture \| SettingsConflict \| SettingsNotFound |
| read_historical(HistoricalTimeSettingsRead) | HistoricalTimeSettingsCapture \| SettingsNotFound \| SettingsSnapshotNotFound |
| prepare_hours_change(HoursChange(base:SettingsPreparationBase,hours_per_day:Pos,anchors:tuple[CalendarAnchorReplacement,...])) | PreparedTimeSettingsChange \| SettingsInvalid \| SettingsAnchorRequired \| CalendarBudgetExceeded |
| prepare_calendar_create(CalendarCreate(base:SettingsPreparationBase,entry:CalendarEntry)) | PreparedTimeSettingsChange \| SettingsInvalid \| CalendarBudgetExceeded |
| prepare_calendar_update(CalendarUpdate(base:SettingsPreparationBase,entry:CalendarEntry)) | PreparedTimeSettingsChange \| SettingsInvalid \| SettingsAnchorRequired \| CalendarBudgetExceeded |
| prepare_calendar_select(CalendarSelect(base:SettingsPreparationBase,calendar:Key[WorldCalendarRegistry])) | PreparedTimeSettingsChange \| SettingsInvalid \| CalendarBudgetExceeded |
| prepare_calendar_remove(CalendarRemove(base:SettingsPreparationBase,calendar:Key[WorldCalendarRegistry],replacement:Key[WorldCalendarRegistry])) | PreparedTimeSettingsChange \| SettingsInvalid \| SettingsInUse \| CalendarBudgetExceeded |
| prepare_epoch_create(EpochCreate(base:SettingsPreparationBase,epoch:WorldCalendarEpoch)) | PreparedTimeSettingsChange \| SettingsInvalid \| CalendarBudgetExceeded |
| prepare_epoch_update(EpochUpdate(base:SettingsPreparationBase,epoch:WorldCalendarEpoch)) | PreparedTimeSettingsChange \| SettingsInvalid \| CalendarBudgetExceeded |
| prepare_epoch_remove(EpochRemove(base:SettingsPreparationBase,epoch:Key[WorldCalendarEpochRegistry])) | PreparedTimeSettingsChange \| SettingsInvalid \| CalendarBudgetExceeded |

**CalendarAnchorReplacement(calendar:Key[WorldCalendarRegistry], origin:CalendarOrigin)** — anchor coordinate берётся из base.clock; duplicates forbidden. hours change затрагивает все calendars: valid projected origins сохраняются, invalid требуют explicit replacement. Calendar update проверяет origin по новым rules. Selected calendar removal требует отличную существующую replacement; last entry не удаляется, сначала явно создать canonical replacement. Delete означает removal из **новой версии**, не deletion retained history. Epoch removal тоже не удаляет старые версии. SettingsInUse — current remaining refs в candidate, а не запрет самого versioned removal из-за истории.

Create/update различны: create при существующем key — SettingsInvalid, update при отсутствующем — SettingsInvalid. Reads отдельных entries выполняются pure registry accessor на capture, не hidden DB query. Default reset — явное update/create canonical POJO, нет общего reset kwargs. Нет delete всего WorldTimeSettings.

Initialization определяется только §33: PrepareInitialSettings содержит tagged authored input и budget. Прежняя resolved-only сигнатура удалена из активной таблицы; её нельзя использовать как альтернативный API.

Owner World public interface **IWorldTimeSettings**: методы таблицы; реализации fixed preparation pipelines не выбирают другие операции. Прежняя aggregate factory **SUPERSEDED**: активные отдельные factories и dependencies перечислены в §38; persistence читатель использует Snapshot scopes. Preparation methods synchronous/pure; reads async. Classes/paths в §31. Initial/root publication и acceptance World settings change используют World/Snapshot handler, не Time.advance. Exact heterogeneous section union принадлежит caller; этот API не вводит его произвольно.


## 31. Единая candidate file map и порядок freeze

Корень `backend/app`. Эта карта заменяет competing calendar maps. Каждый leaf включает init; counts в скобках. Новые имена пока proposal, не пользовательская приёмка.

- `dataModel/time/values`: point.py, duration.py, interval.py (4); `reads`: capture.py, request.py (3); `operations`: arithmetic.py, conversion.py, lifecycle.py (4); `changes`: advance.py, section.py (3); `results`: errors.py (2); `storage`: state.py, append.py, initial.py (4). Ответственности core — §§10/18/20.
- `dataModel/world/calendar/enums/rules.py` (2): все enums §29.1.
- `dataModel/world/calendar/catalogs`: spans.py, weekdays.py, seasons.py, periods.py (5): Entry+Registry из §29.2.
- `dataModel/world/calendar/rules`: predicates.py, edits.py (3): concrete tagged POJO; condition в predicates.py.
- `dataModel/world/calendar/definitions`: definition.py, registry.py (3): CalendarDefinition/CalendarEntry и WorldCalendarRegistry.
- `dataModel/world/calendar/dates`: date.py, clock.py, anchor.py (4): CalendarDate, CalendarClockTime, CalendarOrigin/CalendarAnchor/CalendarAnchorReplacement.
- `dataModel/world/calendar/epochs`: epoch.py, registry.py (3): WorldCalendarEpoch/Registry.
- `dataModel/world/calendar/projection`: request.py, result.py, errors.py (4): все §29.4, CalendarBudget в request.py. ResolvedCalendarAt/version ref в request.py; values не импортируют projection.
- `dataModel/world/settings/timeSettings.py` (2): WorldTimeSettings + SCHEMA_ID/policies.
- `dataModel/world/settings/timeOperations`: read.py, changes.py, results.py, initial.py (5): §30 requests/captures/results; SettingsPreparationBase в changes.py. Не создавать registry schemas здесь повторно.
- `application/time/pure`: arithmetic.py, conversions.py (3); `calendar`: projection.py, ordinal.py, rules.py, validation.py (5); `reads`: reader.py, sourcePort.py (3); `changes`: advancePipelineOpenPipeline.py, lifecycle.py (3); `integration`: snapshotHandler.py (2); `storage`: statePort.py (2); `composition`: factory.py (2).
- `application/worldData/timeSettings`: interface.py, reader.py, sourcePort.py, factory.py (5); `preparation`: calendarPipelineOpenPipeline.py, epochPipelineOpenPipeline.py, hoursPipelineOpenPipeline.py, initialPipelineOpenPipeline.py (5). Методы объединены по одному владельцу данных, каждый public pipeline фиксирует одну операцию, не универсальный dispatcher.
- `db/repositories/sqlite/time/stateStore.py` (2): future Time state adapter; фактический SQL layout/World settings adapter freeze — prerequisite storage implementation, не выбор во время кодирования.

Imports: dataModel только dataModel/primitives; World calendar → Time values допустимо для capture/projection, Time values → World запрещено. Time pure calendar imports World POJO; World preparation использует pure Time checks через явный binding, не Time CRUD. Registry TYPE_CHECKING разрывает entry↔registry цикл по existing pattern. Snapshot binds domain handlers, handlers не импортируют transaction owner. API/GEN конкретные файлы не вводятся до принятия node/transport contract.

Все leaf counts <=5. Parent package folders — один init, вложенные папки не считаются непосредственными файлами. Производственные line counts неприменимы до кода; декомпозиция по ответственности обязательна при достижении лимита, не новый giant CalendarService.

## 32. Verification matrix и T-RULE результат этой итерации

### Документальные примеры

| Input | Expected |
|---|---|
| Gregorian 1900, year modulo rules | February=28: делимость на 100 исключает leap; на 400 не делится |
| Gregorian 2000 | February=29: правило 400 применимо |
| Base month 30 дней + YEAR_RANGE [17,17] replace days31 | Только year17 получает 31 день, period-only предположения нет |
| INSERT_SPAN intercalary days1/counts_in_week=False | День существует в ordinal/date, weekday=None, следующая недельная дата не сдвинута этим днём |
| 10h/day, anchor day1 09:59:59, +1s | day2 00:00:00 |
| 30h/day, anchor day1 23:59:59, +1s | day1 24:00:00 |
| remove отсутствующего span / replace неверной цели | CalendarInvalid, без частично применённых rules |
| Unknown enum / отсутствующий selected key | Общая schema/REF-W диагностика, без Gregorian fallback |
| Custom calendar missing start | Initial admission отказ, не server now |
| hours24→12 at18:00 без anchor | SettingsAnchorRequired, clock/settings не публикуются |
| Historical reform labels повторяются | Resolve требует конкретную version; latest не выбирается молча |
| Action/epoch event | DAG supplies accepted anchor facts; Time не вызывает action/event owner |

Большие диапазоны, ordinal roundtrip, сложные LCM и все отрицательные годы требуют runtime property/boundary tests после разрешения реализации; сейчас это proof obligations, не PASS.

### Rule audit — честная граница закрытия

N+1/enum semantics, конкретная базовая grammar, settings API inventory и candidate file map теперь предъявлены с typed fields/unions. Документальное требование не использовать Any/dict placeholders соблюдено в новых schemas. Code/server/DDL/nodes не менялись; actionCore deferred; техдолг не перенесён в prerequisites реализации независимого core.

**Обнаруженные остаточные FAIL, не скрывать статусом DONE:**

1. Exact authored initial-input schema (missing Gregorian/custom explicit origin), canonical display/period/weekday fixture specification и full initial operation errors требуют завершения; текущий resolved-only PrepareInitialSettings не выражает default policy полностью.
2. Snapshot headless/branch state storage acceptance и World settings handler/receipt bindings остаются внешними exact-contract prerequisites integration; existing ports недостаточны для объявления ready implementation.
3. Proposed closed grammar требует пользовательской приёмки expressiveness; отрицательные годы/era numbering не были ранее приняты. Без этого нельзя объявить T2-TZ DONE.
4. CalendarRange/epochs projection tests отсутствуют по scope; это будущий runtime gate, не причина писать тестовый код сейчас.

T2-TZ: **SPEC DRAFT PRODUCED, NOT ACCEPTED**. T-RULE: **REVIEWED WITH OPEN FINDINGS**, не PASS всему плану. Нельзя заменить эти findings обещанием «агент разберётся при кодировании». Остаточные пункты конкретны и не относятся к отложенному actionCore или legacy техдолгу.

## 33. Закрытие initial-input specification (уточняет §30 и finding 32.1)

Дополнительный закрытый enum **CalendarInitializationKind: STANDARD, AUTHORED**, в enums/rules.py. Две concrete формы initial input:

- **StandardTimeSettingsInput(kind:Literal[STANDARD], hours_per_day:DefaultWhenMissing[Pos]=24, origin:DefaultWhenMissing[CalendarOrigin | None]=None)**. None — явно допустимый sentinel capture-current-UTC для стандартного календаря, не invalid-value fallback.
- **AuthoredTimeSettingsInput(kind:Literal[AUTHORED], settings:WorldTimeSettings)**. Все CalendarEntry.anchor/origin обязательны; ошибки/null не заменяются стандартными значениями.
- **PrepareInitialSettings(operation_id:EntityUid, world_uid:EntityUid, input:StandardTimeSettingsInput | AuthoredTimeSettingsInput, captured_utc:CreatedAtUtc, budget:CalendarBudget)**. CreatedAtUtc — existing metadata type, ограничивает только реальный wall-clock input; вычисляемая calendar date не ограничена datetime.
- **PreparedInitialSettings(operation_id:EntityUid, world_uid:EntityUid, settings:WorldTimeSettings, captured_utc:CreatedAtUtc)**, как §30.
- **InitialAnchorRequired(hours_per_day:Pos, captured_hour:Nat)** — отдельный World refusal: при стандартном calendar с сокращёнными сутками UTC hour может оказаться недопустимым. Не применять modulo к текущему часу; caller задаёт явный origin.

`WorldInitialTimeSettingsPipelineOpenPipeline.prepare_initial(PrepareInitialSettings) → PreparedInitialSettings | SettingsInvalid | InitialAnchorRequired | CalendarBudgetExceeded`. Fixed pipeline разрешает только штатный missing/default через объявленную owning policy, затем общий validation; не создаёт мир/timeline и не читает wall-clock. Runtime raw wire admission — общий resolver, не самописный parse внутри pipeline. Optional origin касается только STANDARD; не ослабляет обязательный custom start. Records в timeOperations/initial.py, implementation в preparation/initialPipelineOpenPipeline.py, counts не меняются.

Историческое предложение: defaults подписей, сезонов и периодов заменены решениями раздела выполнения и docs/tz_time.md. Canonical data proposal для freeze: system_calendar=`gregorian`; spans january…december с display January…December, role MONTH и lengths 31/28/31/30/31/30/31/31/30/31/30/31; counts_in_week=True; seasons registry пустой и span.season=None (нет незаказанного hemisphere/climate решения); periods registry содержит одну запись system_period=`day`, display_period=`Day`, from_hour=0; weekdays monday…sunday с English display names; numbering NO_YEAR_ZERO; week anchor — Gregorian 1970-01-01 ordinal, index3 (Thursday при Monday index0). Display names — canonical World data, локализация может заменить их; пользовательский календарь не наследует эти names автоматически. Epoch registry по умолчанию пустой; исторические эпохи автор задаёт N+1. Эти конкретные defaults являются **предложением к приёмке**, не ранее принятым продуктовым решением. Они не вводятся в code/fixtures этим заданием.

Нормализованный settings fingerprint строится existing canonical codec, не JSON repr/hash внутри Time. Повтор initial operation использует тот же captured UTC и input; изменение данных под тем же operation ID — отказ external publication ledger. Transport-generated новые IDs/захват now на retry запрещены контрактом orchestration, но не проверяются pure initializer как durable state.

Finding 32.1 закрыт **на уровне schema proposal** этим разделом; accepted freeze требует пользовательской приёмки. Остаточные findings 32.2/32.3 сохранены: это external integration и решения по предлагаемой grammar/defaults, а не недописанные полевые заглушки initial-input.

## 34. Exact proposal: publication-bound Time lifecycle storage

Повторно проверены `IWorldPublicationStore.compare_append`, `IWorldPublicationInitializer.initialize`, `CommitScope/CommitReadScope` и `WorldPublicationRef`. Existing initializer создаёт публикацию, не Time state; доступен только lifecycle owner. Новые внутренние binding contracts ниже расширяют его domain-state integration, но не дают Time право открывать transaction или менять publication head.

### 34.1. Конкретные POJO и внутренние методы

В `dataModel/time/storage/lifecycle.py` (storage leaf: state/append/initial/lifecycle + init = 5):

- **InitialClockBinding(operation_id:EntityUid, expected:WorldPublicationRef, target:WorldPublicationRef, state:TimeClockState)**. expected.gameplay_started=False; target.gameplay_started=True, head=None; world одинаков; target.active_timeline_id=state.point.timeline_id; state coordinate=0. Target publication ID отличается от expected.
- **BranchClockBinding(operation_id:EntityUid, expected:WorldPublicationRef, target:WorldPublicationRef, source:StoredTimeState, state:TimeClockState)**. target.gameplay_started=True, target.snapshot_head не None, expected/target/source/state принадлежат одному world; target.publication_id!=expected.publication_id. Target active timeline отличается от source.ref.snapshot.timeline_id; target.head — выбранный Snapshot branch point; совпадение world; state coordinate=source.state.point coordinate, timeline=target active. Source state ref может быть унаследованным предшественником branch point, поэтому equality source snapshot=target.head **не требуется**; ancestry/effective state проверяет Snapshot reader.
- **ClockBindingStored(publication:WorldPublicationRef)** — acknowledgement записи в scope, не accepted result.
- **ClockBindingConflict(expected:WorldPublicationRef, observed:WorldPublicationRef)** — actual precondition conflict; durable outcome не утверждает.

В `application/time/storage/lifecyclePort.py` (statePort/lifecyclePort + init = 3):

**IBoundTimeLifecycleWriter**:

- `append_initial(InitialClockBinding) → ClockBindingStored | ClockBindingConflict`;
- `append_branch(BranchClockBinding) → ClockBindingStored | ClockBindingConflict`.

**ITimeLifecycleBinding.bind(scope:CommitScope) → IBoundTimeLifecycleWriter** — синхронная конкретизация existing IDomainCommitBinding. Только append/read методы async; внешнее scope остаётся единственным transaction owner. Writer append-only; target publication ref + world уникально адресуют domain clock binding. Повтор в одной transaction с тем же payload не создаёт вторую запись; несовпадающий payload под тем же target — integrity fault. Cross-request idempotency выполняет Publication ledger, не Time writer.

**ITimePublicationStateReader.read(publication:WorldPublicationRef, scope:CommitReadScope) → PublicationTimeState | None**, в том же lifecyclePort.py. Читает именно domain binding указанной публикации, не current/latest и не fallback к World.current_tick. Кандидат, не прошедший общий commit, не доступен внешнему read scope. SQL encoding/таблицы остаются задачей отдельного storage implementation slice по 0001+model sync, но внешний контракт не зависит от их имён.

### 34.2. Fixed внешние lifecycle flows

**Initial:** DAG передаёт PreparedInitialSettings и operation identity внешнему World/gameplay-start API. Snapshot/Publication owner открывает commit scope, повторно проверяет expected, назначает target publication/timeline, применяет World settings binding, вызывает Time append_initial, CAS compare_append и record_terminal(GameplayStarted) в том же scope. Отказ любого участника отменяет всё. Time не вызывает World writer или compare_append. Core Time tests используют contract adapter, не имитацию принятия всей игры.

**Branch:** Snapshot выбирает retained branch point и его effective state/settings, проверяет ancestry/authorization, назначает новую timeline/target publication, вызывает pure rebind и Time append_branch в общей transaction; World settings branch projection связывается с сохранённой версией. CAS head и terminal branch outcome принадлежат Snapshot. **Existing OperationKind не содержит branch**: branch public request/result/ledger-kind extension должен быть утверждён Snapshot owner; этот Time binding не добавляет его молча и не выдаёт GameplayStarted за branch receipt. Это конкретный внешний dependency, не недописанная Time storage signature.

**Restore существующей ветки:** Snapshot переключает active publication на retained выбранную точку, read разрешает effective Time state через metadata. Если target head timeline совпадает с state timeline, rebind не нужен. Если нужно продолжить альтернативную историю — branch flow. Time.set_clock отсутствует.

**Advance после initial/branch:** TimeReader сначала получает expected publication под pinned scope. При head=None читает publication-bound state. При head другого timeline (закреплённая branch point) читает принятый branch binding, не возвращает точку с чужой timeline. При обычном head читает Time state ref из snapshot metadata. Все три случая — fixed read resolution по принятому storage layout, не выбор gameplay operation. First accepted advance пишет snapshot-bound Time state; old initial/branch binding удерживается общим retention, не удаляется при первом read.

### 34.3. Receipt и ошибки runtime advance

В §18 ранее OPEN changed PatchRef конкретизируется: один TimeAdvanceSection содержит один proposal, поэтому `PatchRef(operation_id=proposal.operation_id, section_key=handler.contract.key, ordinal=0)`; ordinal использует existing PatchOrdinal (>=0). SectionApplyReceipt.changed содержит ровно этот ref, state_refs/history_refs — назначенные refs нового snapshot, retained_artifacts=() при row-only storage. Если backend выберет artifact storage, exact artifact refs должны быть добавлены в отдельном согласованном slice, не скрыты empty tuple. Receipt по-прежнему не commit proof.

Contract/fault boundary: malformed binding → structural admission; stale expected → ClockBindingConflict; отсутствующий required retained state/битая ancestry → infrastructure integrity failure; отсутствие optional initial record до gameplay → TimeStateUnavailable(CLOCK_UNINITIALIZED). Cancel/unknown commit не переводить в domain refusal. Snapshot recovery выполняет существующий OperationLedger; Time не создаёт recovery coroutine/retry loop.

## 35. Итог проверки документа и пакет приёмки

T2-TZ: exact schema/API candidate §§29–33 предъявлен; T-RULE проверен повторно с §34. Оставшиеся вопросы теперь разделены:

| Категория | Итог |
|---|---|
| Core values/advance | Typed contracts, errors, scope, idempotency boundary и storage seams предъявлены; нужны приёмка и отдельное разрешение реализации |
| Calendar/settings | Конкретный закрытый enum/POJO/API candidate предъявлен; требуется пользовательская приёмка grammar и canonical defaults. Это не принятие «любых неизвестных алгоритмов» |
| Initial/branch Time binding | Точные внутренние Input/Output/ports §34; Snapshot branch public lifecycle/ledger-kind extension — явно внешний integration prerequisite |
| ActionCore | DEFERRED по указанию пользователя |
| UI номер хода | External chat/GEN contract, без присвоения Time; сохраняется requirement отображения вместе с точным world time |
| Legacy | [TIME-DEBT-01…06](./time-domain-review-debt.md), реализация после core; документальный evidence не превращён в требование сначала мигрировать код |
| Неприменимые сейчас проверки | Runtime concurrency/durability/typing/fixtures/SQL tests не запускались, поскольку код не создаётся |

Для rule audit exact storage binding отдельно от production SQL layout: последний не выбирается внутри core implementation и требует собственного согласованного storage slice. Ссылки на существующие interfaces: [publicationStore](../../backend/app/application/worldSnapshot/storage/publicationStore.py), [commitScope](../../backend/app/application/worldSnapshot/contracts/commitScope.py), [OperationLedger](../../backend/app/application/publication/service/operationLedger.py), [SectionApplyReceipt](../../backend/app/dataModel/patch/results/sectionResult.py), [PatchRef](../../backend/app/dataModel/patch/changes/header.py). Legacy audit с определениями/callers/disposition — linked debt ledger; coverage limits сохранены.

**Verdict: specification candidate ready for user review, NOT implementation approval.** Полный blanket PASS не выставляется: календарные новые решения ещё не приняты, внешние Snapshot branch/UI contracts не закрыты. Отложенные внешние contracts не блокируют review независимого Time core. Предложенный порядок: принять core; принять/скорректировать calendar settings candidate; отдельно согласовать Snapshot integration; реализовывать только явно разрешённые slices; migration после core.

На пользовательскую приёмку, без повторного открытия уже принятых решений: (1) закрытый набор календарных operators §29 и модель версий/anchors; (2) canonical numbering/display/period defaults §33; (3) exact public settings API §30/33; (4) Time lifecycle/storage contract §34. Согласие на продолжение исследования не считается принятием этих конкретных choices.

## 36. Аудит точности POJO и явности contract bindings

### 36.1. Исправленные неточности

| Находка | Исправление / влияние |
|---|---|
| Reverse API использовал scope:TimePoint с игнорируемой координатой | В §29.4 введён TimeScope(world_uid,timeline_id); value-only identity в том же point.py. Не передавать фиктивный нулевой момент |
| CalendarTimeOverflow требовал point, которого при overflow результата ещё нет | Поле заменено operation:CalendarConversionKind(PROJECT/RESOLVE), enum и файл указаны; input остаётся известен caller |
| SettingsCapture не содержал calendar version provenance, хотя следующий Input его требовал | Оба capture в §30 содержат versions:tuple[CalendarVersionRef,...]; world/coverage/unique invariants обязательны |
| Старый PrepareInitialSettings конкурировал с tagged Input §33 | Удалена прежняя signature из активного §30; один Input с STANDARD/AUTHORED |
| Все lifecycle методы были названы async, включая bind | bind синхронный как existing IDomainCommitBinding; IO read/append async |
| BranchClockBinding не фиксировал started/head/world coherence | Дополнены обязательные target/expected/state invariants в §34.1 |

### 36.2. Явные producers, consumers и source guards

**ITimeReadSource** — producer TimeCapture/HistoricalTimeCapture; возвращает read outcomes §11. **IWorldTimeSettingsSource** — ранее лишь имя: теперь фиксируются два async метода `read_current(TimeSettingsRead) → TimeSettingsCapture | SettingsConflict | SettingsNotFound` и `read_historical(HistoricalTimeSettingsRead) → HistoricalTimeSettingsCapture | SettingsNotFound | SettingsSnapshotNotFound`. Port в application/worldData/timeSettings/sourcePort.py. Domain public reader делегирует ему pinned IO; не создаёт default settings при missing stored state. SettingsNotFound относится к отсутствующему world/settings; отсутствующий retained snapshot требует отдельного **SettingsSnapshotNotFound(snapshot:WorldSnapshotRef)** в results.py и добавляется только в historical result union (как порта, так и public API).

**WorldCalendarResolver.resolve_at** — pure boundary, явный producer ResolvedCalendarAt вместо неописанного преобразования DAG. Input **ResolveCalendarAt(capture:TimeSettingsCapture | HistoricalTimeSettingsCapture, calendar:Key[WorldCalendarRegistry])**; output **ResolvedCalendarAt | SettingsInvalid**. Проверяет membership, выбирает соответствующий version из capture. Ни independent latest read, ни конструирование версии по current publication. Класс в application/worldData/timeSettings/reader.py, Input в timeOperations/read.py; число файлов не меняется. Внешний DAG вызывает его явно либо переиспользует опубликованный результат; Time projector не вызывает resolver скрытно.

Current source проверяется по capture.publication, historical — по capture.snapshot, типы source/capture должны соответствовать. ResolvedCalendarAt.version.calendar_key=input.calendar, version publication принадлежит тому же world; применимость версии на source гарантирует World reader, не модель с произвольным publication ref. Pure projection проверяет согласованность supplied values, **не доказывает подлинность refs**. Application acceptance повторно читает trusted base под CommitReadScope; от клиента не принимается POJO как доказательство принятого состояния.

Projection Input.point не обязан равняться capture.point: можно чисто проектировать конец ещё не принятого интервала. Обязательны одинаковые world/timeline и явно переданная версия; output не сообщает, что future point принят. Capture=start остаётся требованием соответствующего Physics Input, не универсальным правилом календарной проекции. Для исторического отображения по действовавшей версии DAG получает historical capture на нужном snapshot, а не выбирает current settings по одной numeric coordinate. В этой операции CalendarPointMismatch означает **scope mismatch**; во избежание ложного equality переименовать в **CalendarScopeMismatch(expected:TimeScope, actual:TimeScope)** в active §29.4.

### 36.3. Явная validation операция вместо скрытой зависимости

CalendarBudget уже присутствует в preparation, но standalone typed validation не был описан. Proposed public pure **CalendarValidator.validate(ValidateCalendarInput) → CalendarValidated | CalendarInvalid | CalendarBudgetExceeded**. Input **ValidateCalendarInput(settings:WorldTimeSettings,budget:CalendarBudget)**, success **CalendarValidated(settings:WorldTimeSettings)**; models в calendar/projection/request.py/result.py, class в application/time/calendar/validation.py. Это deep calendar semantic validation, не новый field-policy resolver. World owning resolver выполняет structural/REF-W policies; fixed preparation pipeline явно вызывает pure calendar validation как внутренний алгоритм своей операции. Не маршрутизировать весь World CRUD через validator и не добавлять retry/fallback.

Этот вызов может исчерпать budget у любой settings preparation, если она валидирует полный candidate. Поэтому **CalendarBudgetExceeded входит в result union всех prepare_* settings операций §30**, включая select/remove/epoch. Structural errors → SettingsInvalid через явное преобразование CalendarInvalid.issues; не по тексту exception. Scope/provenance mismatch у SettingsPreparationBase — structural/coherence admission, stale durable publication — external acceptance conflict. Snapshot refused не маскируется successful PreparedTimeSettingsChange.

### 36.4. Неполноты, которые нельзя объявить исправленными именованием

- CalendarVersionRef привязан к publication; readonly POJO не делает version действительной. Source ports должны получить actual implementation proof при integration; нужны rejection tests forged/stale refs.
- Settings acceptance остаётся Time-owned: PreparedTimeSettingsChange — подготовка, не применённая настройка. Section/storage binding предложен в §37 и S2, с внешним prerequisite next_publication от Snapshot; это доменная запись внутри общей транзакции, пока не доказанная production integration. Public preparation API можно принимать отдельно; production settings mutation нельзя.
- InitialClockBinding/BranchClockBinding требуют внешнего gameplay/branch authorization и assigned refs. Их поля не заменяют Snapshot guard; branch external ledger/result contract остаётся OPEN.
- Generic IWorldTimeSettings из §30 — интерфейс операций, не описанная универсальная dispatcher implementation. Фабрика требует явных bindings каждой фиксированной операции; конструирование всех pipelines по одному reader без dependencies не считать достаточной DI map. Pure/domain factory signatures уточнены в §38; handler encoding integration остаётся отдельным prerequisite.
- Default/nullable policies пока указаны полностью только у settings initial boundary; перед accepted freeze каждого authored leaf §29 требуется полевая policy matrix (StrictOnWire/DefaultWhenMissing и missing/null/empty), без догадок из Python optional. Отсутствие default означает required, но это должно быть отражено в owning annotations. Полевая matrix добавлена в §39; это не разрешение defaults в consumers.

Verdict данного review: конкретные data-flow ошибки исправлены, неявные source/validation bindings раскрыты; **полный POJO/contract freeze ещё не PASS** из-за перечисленных точных gaps. Review не подменяет пользовательскую приёмку и не даёт права закрывать World/Snapshot foreign contracts вымышленными типами.

## 37. World settings acceptance — точный предложенный binding

Этот раздел — Time-owned proposal для настроек конкретного мира, согласуемый через DAG-координатора с владельцем Snapshot. Не означает наличия production handler. Использует existing DomainSectionHandler, SectionApplyReceipt, CommitScope и IDomainCommitBinding; не вводит отдельный commit. Producer и native patch уточнены в S2; codec отделяется от handler по принятому C1.

### 37.1. Runtime section/state

`dataModel/world/settings/timePublication/section.py`: proposed **WorldTimeSettingsSection(DomainSection[WorldTimeSettingsPatch])**, ровно один patch. WorldTimeSettingsPatch(PatchData) содержит existing PreparedTimeSettingsChange в поле change (S2). Прежний DomainSection[PreparedTimeSettingsChange] недопустим: кандидат не наследует PatchData. Existing SectionHeader, proposed SectionKey world_time_settings и format_version=1; ключи и версии задаются owning declarations, не literals consumers. Collision и canonical manifest freeze остаются отдельными integration gates. Time clock section сохраняет отдельный принятый контракт.

`timePublication/state.py`: **StoredWorldTimeSettings(ref:SectionStateRef, settings:WorldTimeSettings, versions:tuple[CalendarVersionRef,...])**. Ref только WorldSnapshotRef; section key соответствует handler; versions покрывают все calendar keys ровно один раз. Version witness включает часы/epoch/anchor, влияющие на projection; изменение часов обновляет версии всех calendars. Для неизменённых calendars при частичном update version сохраняется. Принятую version publication назначает Snapshot acceptance, не preparation.

`timePublication/append.py`: **WorldSettingsAppend(operation_id:EntityUid, snapshot:WorldSnapshotRef, target:WorldPublicationRef, proposal:PreparedTimeSettingsChange)**; **WorldSettingsAppended(state_ref:SectionStateRef, history_ref:SectionHistoryRef)**; **WorldSettingsAppendConflict(expected:WorldPublicationRef, observed:WorldPublicationRef)**. Target snapshot_head=snapshot, same world, operation IDs совпадают. PreparedTimeSettingsChange.before сравнивается с фактическим pinned accepted settings; поддельный before не является CAS evidence.

`application/worldData/timeSettings/storage/statePort.py`:

- async **IWorldSettingsStateReader.read(ref:SectionStateRef, scope:CommitReadScope) → StoredWorldTimeSettings | None**;
- async **IBoundWorldSettingsWriter.append(WorldSettingsAppend) → WorldSettingsAppended | WorldSettingsAppendConflict**;
- sync **IWorldSettingsCommitBinding.bind(scope:CommitScope) → IBoundWorldSettingsWriter**.

`application/worldData/timeSettings/integration/sectionHandler.py`: **WorldTimeSettingsSectionHandler** specializes DomainSectionHandler[WorldTimeSettingsSection]. Exact validate/apply/encode/decode signatures — existing interface с этим concrete S. Validate читает accepted settings и Time state через explicit scoped ports, проверяет expected/base/effective_at и candidate. Apply использует assigned snapshot/target publication context и bound writer; receipt.changed содержит PatchRef(operation_id,contract.key,0), state/history refs, artifacts=() только для row-only backend. Writer не коммитит; Snapshot атомарно принимает World settings и прочие effects.

**Внешний context prerequisite:** existing SnapshotApplyContext не содержит target WorldPublicationRef. Нужно либо передать его явно в typed World handler binding, либо расширить общий context владельцем Snapshot. Предлагается конкретное расширение **SnapshotApplyContext.next_publication:WorldPublicationRef**, согласованное с assigned world_snapshot и expected_world. Это requirement к owner, не объявление уже существующего поля. До его принятия этот handler integration BLOCKED; нельзя reconstruct target publication ID внутри домена.

### 37.2. Headless settings binding

`timePublication/lifecycle.py`: **InitialSettingsBinding(operation_id:EntityUid, expected:WorldPublicationRef, target:WorldPublicationRef, prepared:PreparedInitialSettings)** и **BranchSettingsBinding(operation_id:EntityUid, expected:WorldPublicationRef, target:WorldPublicationRef, source:HistoricalTimeSettingsCapture)**. Same-world/operation checks; target started; initial head=None; branch target.head=source.source и target.active_timeline_id новая ветка. Snapshot подтверждает ancestry. **PublicationWorldSettings(publication:WorldPublicationRef, settings:WorldTimeSettings, versions:tuple[CalendarVersionRef,...])** — read state для headless/pinned-parent publication.

`storage/lifecyclePort.py`: **IBoundWorldSettingsLifecycleWriter.append_initial(InitialSettingsBinding)** и **append_branch(BranchSettingsBinding)**, оба async → **WorldSettingsBindingStored(publication:WorldPublicationRef) | WorldSettingsAppendConflict**; **IWorldSettingsLifecycleBinding.bind(CommitScope) → IBoundWorldSettingsLifecycleWriter** sync; **IWorldSettingsPublicationReader.read(WorldPublicationRef,CommitReadScope) → PublicationWorldSettings | None** async. WorldSettingsBindingStored объявлен в timePublication/lifecycle.py. Source settings immutable, branch не пересчитывает origin/now. Контракт target.ref назначает lifecycle owner. Root facts/settings clock пишутся вместе в общем scope (§34).

Отказ validation → existing SectionRefused с typed FieldPathError; budget exhaustion → явный отказ до append, не частичная запись. **Acceptance budget** — обязательный CalendarBudget, внедрённый в handler factory, не persisted setting и не неограниченный default. Claimed operation outcome/retry остаётся Publication ledger. Calendar clock не сдвигается при settings-only change.

File counts: timePublication section/state/append/lifecycle + init = 5; application storage statePort/lifecyclePort + init = 3; integration sectionHandler + init = 2. Все paths World-owned. Concrete SQL schema/adapter freeze отдельно до storage реализации; runtime state не хранится в legacy calendar dict.

## 38. Явная DI-композиция без универсального dispatcher

Фабрика `make_world_time_settings(reader)->IWorldTimeSettings` из §30 **SUPERSEDED**: скрывала необходимые pure dependencies. IWorldTimeSettings остаётся инвентарём typed методов, не обязательной mega-facade. DAG composition получает отдельные конкретные операции:

| Factory (sync) | Результат / методы |
|---|---|
| make_time_reader(source:ITimeReadSource) | TimeReader; read_current/read_historical §11 |
| make_time_advance_pipeline() | ITimeAdvancePipelineOpenPipeline; prepare_advance §11, pure |
| make_calendar_projector() | CalendarProjector; project/resolve §29.4, pure |
| make_calendar_validator() | CalendarValidator; validate §36.3, pure |
| make_world_settings_reader(source:IWorldTimeSettingsSource) | WorldTimeSettingsReader; две read signatures §36.2 |
| make_calendar_settings_pipeline(validator:CalendarValidator,projector:CalendarProjector) | WorldCalendarSettingsPipelineOpenPipeline; prepare_calendar_create/update/select/remove, exact requests/results §30 |
| make_epoch_settings_pipeline(validator:CalendarValidator) | WorldEpochSettingsPipelineOpenPipeline; prepare_epoch_create/update/remove §30 |
| make_hours_settings_pipeline(validator:CalendarValidator,projector:CalendarProjector) | WorldHoursSettingsPipelineOpenPipeline; prepare_hours_change §30 |
| make_initial_settings_pipeline(validator:CalendarValidator) | WorldInitialTimeSettingsPipelineOpenPipeline; prepare_initial §33 |

Каждый метод — фиксированная public operation; несколько методов одного typed класса не разрешают execute(kind,payload) и взаимные вызовы чужих CRUD. Общие pure validation/calculation helpers допустимы. Канонические defaults — owning POJO factory, не factory DI defaults. WorldCalendarResolver.resolve_at — pure static operation reader.py, не требует service lookup. Factories находятся в существующих proposed composition/factory.py (Time) и timeSettings/factory.py (World), counts не меняются.

Handler DI — отдельная integration factory, не DAG operation. **make_time_section_handler(contract:SectionContract[TimeAdvanceSection], reader:ITimeStateReader, publication_reader:ITimePublicationStateReader, binding:ITimeCommitBinding) → TimeSectionHandler**; publication reader обязателен для состояния до первого snapshot. **make_world_settings_section_handler(contract:SectionContract[WorldTimeSettingsSection], reader:IWorldSettingsStateReader, publication_reader:IWorldSettingsPublicationReader, clock_reader:ITimeStateReader, clock_publication_reader:ITimePublicationStateReader, binding:IWorldSettingsCommitBinding, validator:CalendarValidator, projector:CalendarProjector, budget:CalendarBudget) → WorldTimeSettingsSectionHandler**. Все зависимости типизированы; reader'ы работают только под supplied scope. Кодирование использует existing canonical codec через явный encoding binding, **его точная сигнатура остаётся encoding integration prerequisite**, не скрытый global import. Handler contract manifest/version обязан быть зарегистрирован до активации; class existence не доказывает codec readiness.

## 39. Полевая policy matrix календарного authored input

Матрица относится к **всем** полям §29.2/§33, не оставляет неявных defaults. Поля runtime request/result/capture/receipt не являются authored settings: они strict required, extra-forbid; nullable только там, где явно указан None. Wire enum operations tagged concrete Literal, enum constraints сохраняются.

| Группа полей | Missing / null / empty / policy |
|---|---|
| WorldTimeSettings.hours_per_day; StandardTimeSettingsInput.hours_per_day | Missing→24, null invalid, strict positive int; DefaultWhenMissing |
| StandardTimeSettingsInput.origin | Missing/explicit null→штатный capture-current sentinel; DefaultWhenMissing[CalendarOrigin|None]=None. Только STANDARD |
| Все остальные поля settings/definitions/entries/rules/origins/epochs и AuthoredTimeSettingsInput.settings | StrictOnWire; missing invalid. Никаких defaults из предполагаемого «обычного» календаря |
| CalendarSpan.season; InsertSpanRule.after | Required nullable: missing invalid, null означает нет сезона / вставку в начало. Non-null RegistryKey membership обязательно |
| Enum поля numbering/week_mode/role; initialization.kind и rule/predicate.kind | Required, strict closed value; null/unknown invalid; Literal-discriminator с enum member, не arbitrary str |
| description | Required Text; пустая строка допустима как отсутствие описания, null invalid |
| display_* | Required Text непустой после проверки whitespace; null/empty invalid; не использовать label как key |
| system_* и refs | Required typed RegistryKey, непустой snake_case; null только у двух явно nullable полей выше; actual membership REF-W |
| calendars.entries / definition.base_year / spans.entries / periods.entries | Required nonempty tuples; null invalid; unique IDs/occurrences |
| weekdays.entries / seasons.entries / epochs.entries / rules / condition.all_of / condition.none_of | Required tuples; empty допустимо по §29 semantics, null invalid |
| Integer/boolean fields | Required strict type/range, null invalid; bool не int; никакого numeric-string coerce в domain |

Registry wrappers имеют единственное required entries, не root-list с неявным преобразованием. CalendarEntry.definition/anchor required, origin.date/time required; `AuthoredTimeSettingsInput` не принимает missing custom start. WorldTimeSettings.selected обязан существовать. Registry tuple ordering сохраняется для правил/месяцев/недели; no sort по именам во время normalize. Unknown extra fields отвергаются; N+1 означает новые **entries**, не непредусмотренные поля payload.

Для patch preparation omission не означает reset/default: runtime Update requests содержат полный typed entry или конкретный scalar change (§30). Generic JSON patch должен быть разрешён World boundary в полный validated candidate до этих операций. Нет скрытого partial dict в Time API. Serialized I64 transport policy §29.3 не распространяется автоматически на calendar arbitrary Int — **для всех целочисленных transport fields** требуется единый lossless codec policy; предлагается decimal-string wire для integer quantities, JSON numbers для bounded enum-independent small fields только по explicit schema. До transport freeze нельзя считать HTTP контракт закрытым этим Python POJO.

## 40. Результат уточнения трёх блоков

На уровне proposal закрыты: World settings section/state/lifecycle schemas и scoped acceptance ports (§37), pure/domain DI map (§38), authored missing/null/empty/default matrix (§39). Матрица не выдаёт новые defaults за принятые пользователем. Поддельные capture/refs не становятся trusted через constructor; acceptance readers подтверждают их под scope.

Оставшиеся **явные integration prerequisites**, а не неявное применение POJO: SnapshotApplyContext.next_publication owner approval; branch public outcome/operation kind; canonical codec binding/schema IDs; lossless transport encoding; concrete SQL storage slice. Их нельзя изобрести внутри core реализации. ActionCore по-прежнему deferred, legacy migration после core. **Blanket CODE-READY/PASS не выставляется**, но эти зависимости теперь названы на уровне конкретных полей/портов и не скрыты в DI/defaults.

## 41. Encoding bindings без отдельного механизма Time

Evidence: [canonicalCodec.py](../../backend/app/application/encoding/canonicalCodec.py) уже кодирует integer как sign+magnitude произвольной длины, проверяет frozen models и registered concrete types; [schemaManifest.py](../../backend/app/dataModel/encoding/schemaManifest.py) задаёт explicit type identities; [SnapshotEnvelopeCodec](../../backend/app/application/worldSnapshot/encoding/snapshotCodec.py) показывает reuse canonical encode/decode и проверку version/type. SnapshotEnvelopeCodec кодирует metadata, не Time payload: его нельзя использовать как domain state codec.

### 41.1. Exact proposed domain codecs

Новые concrete wrappers используют existing canonical functions; новый сериализатор не создаётся. Ошибки всех wrappers — existing CanonicalEncodingError для invalid/noncanonical bytes, unsupported version/root type; cancellation не перехватывается. Никаких object/Any в public domain signatures.

| Класс / файл относительно backend/app | Методы |
|---|---|
| TimeSectionCodec / application/time/encoding/sectionCodec.py | encode(TimeAdvanceSection)→bytes; decode(payload:bytes,version:FormatVersion)→TimeAdvanceSection |
| TimeStateCodec / application/time/encoding/stateCodec.py | encode(TimeClockState)→bytes; decode(payload:bytes,version:FormatVersion)→TimeClockState |
| WorldTimeSettingsSectionCodec / application/worldData/timeSettings/encoding/sectionCodec.py | encode(WorldTimeSettingsSection)→bytes; decode(payload:bytes,version:FormatVersion)→WorldTimeSettingsSection |
| WorldTimeSettingsStateCodec / application/worldData/timeSettings/encoding/stateCodec.py | encode(WorldTimeSettings)→bytes; decode(payload:bytes,version:FormatVersion)→WorldTimeSettings |

Each constructor `(manifest:CanonicalSchemaManifest)`; supported version ровно 1, не default coercion. После decode — exact root type и owning POJO structural validation, затем semantic validation на соответствующей boundary с typed dependencies/budget. Byte equality re-encode проверяется existing canonical mechanism/owner wrapper; не доверять произвольному pickle/import-by-name.

Manifest files: application/time/encoding/manifest.py и application/worldData/timeSettings/encoding/manifest.py. Обе encoding leaf папки sectionCodec/stateCodec/manifest/init = 4 файла. Time manifest включает transitive Time values/capture/proposal/section + существующие shared identity/publication records. World manifest включает World settings/rules/enums и transitive Time/shared records. Merge через existing merge_manifests, не копировать shared entries с новыми IDs. Manifest должен закрыть все reachable serialized types, включая enum discriminators. Schema IDs и numeric type IDs — разные сущности.

**Handler factory уточнение §38:** make_time_section_handler получает обязательный `codec:TimeSectionCodec`; make_world_settings_section_handler — `codec:WorldTimeSettingsSectionCodec`. Handler.encode/decode делегируют только этому codec. State codecs внедряются в concrete storage adapters при их freeze. SectionContract.manifest обязан совпадать с merged codec manifest по identities; mismatch останавливает composition до запуска DAG.

Numeric type-id reservation не закрывается подстановкой диапазона наугад. Отдельный атомарный encoding registry шаг должен предъявить полный список type→ID и проверить collisions по всем manifests до codec implementation. Изолированная pure arithmetic не зависит от этой registration; persisted/public serialized operations зависят. Это точная граница readiness, а не скрытый TODO в codec constructor.

### 41.2. Transport contract, отдельный от canonical storage

Все application/calendar integers остаются strict int. Для **новых** Time/settings JSON DTO предлагается единая однозначная policy: все integer quantity/index/year/budget fields — canonical decimal strings; enums — строковые enum values; bool — JSON bool; tuple — JSON array; refs — структурированные DTO existing owners. Negative zero, leading plus, leading zeros кроме `0`, exponent/fraction и whitespace отвергаются. Bounds проверяет owning POJO после lossless parse. Existing shared refs не переопределяются целиком этим правилом: их transport schema переиспользуется владельцем API.

Это **новый DTO proposal**, не молчаливое изменение existing world import number encoding. Existing endpoints/URLs требуют API-1 compatibility review; старый импорт сначала проходит явно версионированный adapter/migration contract. Новый codec не обходит общий settings resolver и не создаёт raw dict public API. Конкретные endpoint DTO и adapters принадлежат app/api, фиксируются после GEN invocation binding; Time/domain signatures не получают FastAPI/HTTP dependencies.

Проверки будущего encoding slice: min/max I64; arbitrary календарный year больше JS safe integer; nanosecond roundtrip; strict zero/negative-zero; unknown enum/version; manifest collision/missing type; capture/proposal fingerprint stability; decoded payload не trusted acceptance evidence. Это ещё не выполненные runtime tests.

## 42. Актуальные gates после encoding review

На уровне документа определены точные codec classes, signatures, injection и reuse shared serialization. Техдолг остаётся после core. Следующие внешние/регистрационные задачи не превращаются в новый Time механизм:

1. Encoding IDs: отдельный проверенный manifest reservation до serialized core implementation.
2. Snapshot: owner принимает next_publication context и branch outcome/operation-kind contract; внутренние Time/World payloads уже описаны.
3. API/GEN: lossless DTO compatibility и exact node invocation принимаются совместно; никаких concrete nodes/routes в этом задании.
4. Storage: отдельный DDL/model/adapter freeze по текущим правилам до storage реализации.

User acceptance остаётся отдельным gate для предложенных calendar grammar/defaults/API. Текущий документ — reviewable specification, а не доказательство полной production готовности. Новые enum/POJO definitions и runtime registration не создавались.

## 43. Encoding reservation proposal

### H2-IDS: owning range audit 2026-11-20, назначения ACCEPTED 2026-11-21

По заданию координатора из interdomain-refusal-transport-h2.md (H2-IDS), минимальная новая persisted Time closure для diagnostics внутри Snapshot write result W — ровно PrepareTimeAdvanceSection (RECORD), TimeCommitRelationIssue (RECORD), TimeCommitIssueCode (ENUM). Прежние раздельные W/R ради legacy SUPERSEDED; запись/replay текущего маршрута используют одну целевую concrete result model ID20150 с closed diagnostics. Exact current format/root pair ещё OPEN; legacy diagnostic roster не gate. Этот Time audit не выбирает W/R, root dispatch, migration или compatibility. TimeSectionRefused и validator exception/enum runtime-only в рассматриваемом пути: IDs им не назначаются. Историческое условное обсуждение сериализации локального refusal не добавляет его в текущий persisted graph.

| Accepted ID | Concrete owner / owning module | Основание выбора |
|---|---|---|
| 31007 | TimeCommitIssueCode / dataModel/time/results/commit.py | Следующий кандидат после полного предложенного enum allocation CalendarPredicateKind…CalendarConversionKind 31000–31006 |
| 31139 | PrepareTimeAdvanceSection / dataModel/time/changes/section.py | После полного proposed record allocation §43 до CalendarVersionRef=31138; не занимает прежние native/state/calendar slots |
| 31140 | TimeCommitRelationIssue / dataModel/time/results/commit.py | Следующий свободный по локальному audit record slot после request |

Проверена вся существующая таблица §43: enums31000–31006; records31100–31106 (включая не принятые автоматически TimeDuration31101 и TimeClockState31106); отдельно принятый TimeAdvancePatch31107; calendar/settings records31110–31138. Принятые шесть native IDs 31100/31102/31103/31104/31105/31107 неизменны. Неиспользованные 31108–31109 не заполняются этим предложением. Calendar allocation учитывается даже там, где оно пока только proposal, чтобы не создавать конкурирующую истину. Новые initial payload/settings owners вне этой таблицы ещё требуют своего inventory; им эти номера не присваиваются.

**Фактическое evidence до вставки этой записи:** rg по backend, .cursor/plans, docs, .agents не нашёл 31007/31139/31140; дополнительный whole-workspace rg --hidden по словам этих номеров с исключениями .git, node_modules, .venv и lockfiles также без совпадений. Поиск 310xx–312xx в backend/app *Manifest.py/*manifest.py не обнаружил регистраций этого диапазона. Read-only Python probe импортировал актуальные PATCH_CORE_SCHEMA (62 entries) и SNAPSHOT_CORE_SCHEMA (66 entries): пересечение каждого с {31007,31139,31140} пустое. Это реальные import/inventory checks, НЕ merge новых concrete owners: три класса ещё не реализованы, заглушки не создавались. Regex absence не доказывает отсутствие вычисляемых/dynamic IDs, глобальной внешней резервации или persisted данных; DB/backup не обследованы. Числа свободны относительно проверенных источников, не глобально зарезервированы. Назначения впоследствии приняты пользователем 2026-11-21 по общему H2-плану; исторические числа evidence не выдаются за новый runtime audit.

**Полная достижимость Time diagnostic, без нового result root:** TimeCommitRelationIssue→TimeCommitIssueCode + PrepareTimeAdvanceSection + observed TimePoint|None; request→TimeAdvanceProposal + expected_world WorldPublicationRef; proposal→TimeCapture + TimeInterval; capture→WorldPublicationRef + TimePoint; interval→TimePoint; publication.snapshot_head→WorldSnapshotRef|None→SnapshotChainKind. Existing registered shared owners: WorldPublicationRef20103, WorldSnapshotRef20101, SnapshotChainKind20001; category SnapshotApplyOutcomeKind20002 остаётся в shared result. Existing Time classes с ACCEPTED assigned IDs: TimePoint31100, TimeInterval31102, TimeCapture31103, TimeAdvanceProposal31104, их runtime manifest binding ещё требуется. EntityUid — scalar string alias, не отдельный record/UUID; RevisionHex/scalars/tuple/None также без новых identities. Совокупно closure самого issue: 8 records + 2 enums; category и W root относятся к enclosing result. TimeAdvancePatch/Section, TimeDuration/ClockState, fault exceptions и refusal carrier не входят в graph diagnostic.

**Решение 2026-11-21:** три mapping приняты, W identity20150 принята отдельно; прежние shared/native IDs и20124/20128/20131 неизменны. Current format/root pair ещё OPEN; legacy roster/corpus больше не gate. Runtime merge/round-trip/foreign-type rejection/exact current replay остаются implementation evidence после разрешения. H2-SIG/DISPATCH/REP и H2 целиком не закрыты, H3 не переоткрывается. Общий H2-план не редактировался.

Поиск числовых литералов 31000–31199 в backend/app, plans и docs не дал совпадений на момент проверки. Это ограниченное collision evidence, не глобальное резервирование registry. Предлагаются следующие **стабильные** IDs для persisted roots и их transitive dependencies; номера не вычислять из позиции класса в списке при реализации.

| ID | Concrete type |
|---|---|
| 31000–31006 | По порядку: CalendarPredicateKind=31000, CalendarEditKind=31001, CalendarWeekMode=31002, CalendarNumbering=31003, CalendarSpanRole=31004, CalendarInitializationKind=31005, CalendarConversionKind=31006 |
| 31100–31106 | TimePoint=31100, TimeDuration=31101, TimeInterval=31102, TimeCapture=31103, TimeAdvanceProposal=31104, TimeAdvanceSection=31105, TimeClockState=31106 |
| 31110–31117 | SpanEntry=31110, CalendarSpanRegistry=31111, WeekdayEntry=31112, CalendarWeekdayRegistry=31113, SeasonEntry=31114, CalendarSeasonRegistry=31115, PeriodEntry=31116, CalendarPeriodRegistry=31117 |
| 31118–31125 | CalendarSpan=31118, AlwaysPredicate=31119, YearModuloPredicate=31120, YearRangePredicate=31121, CalendarCondition=31122, InsertSpanRule=31123, ReplaceSpanRule=31124, RemoveSpanRule=31125 |
| 31126–31135 | CalendarDefinition=31126, CalendarEntry=31127, WorldCalendarRegistry=31128, CalendarDate=31129, CalendarClockTime=31130, CalendarOrigin=31131, CalendarAnchor=31132, WorldCalendarEpoch=31133, WorldCalendarEpochRegistry=31134, WorldTimeSettings=31135 |
| 31136–31138 | PreparedTimeSettingsChange=31136, WorldTimeSettingsSection=31137, CalendarVersionRef=31138 |

Existing shared WorldPublicationRef/WorldSnapshotRef/SectionHeader and their dependencies retain existing IDs; no re-registration under 31xxx. IDs 31000–31006 ENUM, listed 311xx RECORD. Admission-only requests/results без durable encoding не требуют ID только потому, что являются POJO; при persist в DAG runtime owning registry отдельно должен перечислить их, не сериализовать незарегистрированное значение. State rows versions tuple сериализуется с manifest, содержащим CalendarVersionRef и shared refs. Merge-manifest collision и missing reachable type проверки обязательны до codec implementation. Зарезервированные номера считаются предложенными до принятия common registry owner.

## 44. Storage design candidate — без DDL реализации

### Адресное завершение контракта, 2026-12-09

Пользователь поручил сначала закрыть вопросы existing плана, затем реализовать
Time integration. Actual: handler/required reader/closed composition существуют;
handler сохраняет новые generic методы с SnapshotValidationContext[AttemptSection]
и SnapshotApplyContext[AttemptSection]. Concrete writer/history codec/history row
не обнаружены. Ниже фиксируется пакет перед runtime, а не ложная отметка реализации.

**Уже сверено владельцем Snapshot и координатором:** state snapshot FK и history
composite (world_uid,snapshot_id) FK становятся DEFERRABLE INITIALLY DEFERRED;
operation FK остаётся immediate. Сохраняется порядок domain state/history →
Snapshot metadata → CAS → terminal → общий commit. Нет глобального PRAGMA,
новой transaction, перестановки стадий или отдельного commit. Actual driver при
ошибке COMMIT выдаёт UnknownCommitOutcome, quarantine/revoke; это не доказанный
rollback. Initial/branch producer, logging и retention вне этого изменения.

**Точная оставшаяся дельта для окончательного решения пользователя:**

- `application/time/encoding/historyCodec.py::TimeHistoryCodec(limits:DecodeLimits)`:
  `encode(patch:TimeAdvancePatch)->bytes`, `decode(payload:bytes)->TimeAdvancePatch`.
  Reuse TIME_SECTION_SCHEMA/root31107, encode/content_digest, decode_bounded и
  validate_decode_limits. Encode проверяет обратное bounded чтение. Limits задаёт
  composition явно; production default не назначается. Формат history1 уже выбран.
- `read_history(ref:SectionHistoryRef, expected_operation_id:EntityUid,
  scope:CommitReadScope)->TimeAdvancePatch` — Time storage read, без own scope.
  Expected operation означает origin exact history.snapshot из authoritative
  WorldSnapshotMetadata.operation_id, не операцию читающей транзакции/текущего head.
- `results/history.py::TimeHistoryFaultCode`: REQUIRED_HISTORY_MISSING,
  UNSUPPORTED_HISTORY_VERSION, HISTORY_CHECKSUM_MISMATCH, STORED_HISTORY_CORRUPT;
  wire соответственно time.history.required_history_missing,
  time.history.unsupported_history_version, time.history.checksum_mismatch,
  time.history.stored_history_corrupt.
  `TimeHistoryFault(TimeRecord){code,history_ref:SectionHistoryRef,
  expected_operation_id:EntityUid}` — required world history address.
- Отдельный `TimeHistoryProvenanceMismatch(TimeRecord){history_ref:SectionHistoryRef,
  expected_operation_id:EntityUid,stored_operation_id:EntityUid,
  stored_world_uid:EntityUid,patch:TimeAdvancePatch}` сохраняет actual operands.
  Требует хотя бы одного несовпадения row operation/world либо patch operation/end
  world/timeline с ожидаемыми origin/ref; не копирует поля proposal, не field error.
- `TimeHistoryInfrastructureError(PublicationInfrastructureError)` принимает
  непустой exact tuple двух owning diagnostic classes через existing collector;
  runtime-only, без новых IDs. Version → checksum exact bytes → bounded decode —
  зависимые проверки: после отказа следующая не запускается. После decode все
  независимые provenance отношения представлены одним полным mismatch record.
  Только CanonicalEncodingError в exact decode site оборачивается как corruption;
  IO/scope/cancel/unknown распространяются. Занятый assigned target остаётся
  TimeCommitFaultCode.TARGET_COLLISION, без upsert/retry.

После решения: TimeCommitBinding.bind(scope) → BoundTimeStateWriter.append(request)
повторно читает source/base через existing required reader; несовпадение возвращает
TimeAppendConflict до записей. SqliteTimeStateStore пишет existing JSON state и
canonical original patch history в supplied scope; TimeStateAppended только после
обеих записей. Handler проверяет assigned refs и возвращает existing receipt.
Codec владеет representation, adapter — row/version/checksum/provenance, writer —
Time precondition/append, Snapshot — transaction/CAS/terminal. Чужие публичные
операции/SQL и самостоятельная оркестрация запрещены; generic context сохраняется.

Критерии реализации: positive PUBLIC apply/reopen replay без append, initial и
inherited source, failure второй записи с rollback первой, collision/CAS/refusal,
checksum/version/provenance, commit failure unknown без ложного terminal,
cancel/drain/revocation и точные typing cases. Component PASS не заменяет joint
evidence и независимую приёмку. Пакет codec/fault signatures выше ещё не отмечен
принятым: общего implementation go недостаточно для неизвестных exact contracts.

Проверены existing WorldPublicationRow/WorldSnapshotRow и composite owner FKs в 0001_initial.sql. Domain storage использует immutable записи и ссылки, а не UPDATE worlds.calendar/current_tick. Ниже **предлагаемые таблицы**, код SQL не создаётся.

Предлагаемый layout history rows (`time_snapshot_history`, `world_time_settings_snapshot_history`): ключ snapshot_id TEXT PK; world_uid TEXT; operation_id TEXT; format_version INTEGER>0; payload BLOB canonical; checksum TEXT 64 lowercase hex. Composite FK (world_uid,snapshot_id)→world_snapshots, (world_uid,operation_id)→publication_operations; NOT NULL везде. Clock history payload — **TimeAdvancePatch**, согласно решению H4 от 2026-12-07; settings history payload — WorldTimeSettingsSection (прежний candidate, этим решением не принимается). Snapshot+operation ownership сверяется с metadata row; append в едином CommitScope. Для clock state действует существующий JSON row формат StoredTimeState из H4, без попутной миграции в canonical BLOB. World settings state candidate — WorldTimeSettings и отдельный versions BLOB (canonical tuple[CalendarVersionRef,...]); его physical layout и codec согласуются отдельно.

Clock publication binding использует существующий `time_publication_states`: TimePublicationRow(publication_id, payload), payload — JSON PublicationTimeState(publication, state), fixed-schema v1 согласно H3-D. Это state binding, не history; canonical patch, checksum/format columns history и предложенные composite FK не переносятся на него автоматически. Clock snapshot state использует существующий TimeSnapshotRow и StoredTimeState согласно H4. Создание initial/branch bindings и их атомарная видимость относятся к отдельному lifecycle-контракту; history append их не создаёт.

World settings publication binding (`world_time_settings_publication_states`) остаётся отдельным design candidate: настройки WorldTimeSettings, версии календарей и связь с target publication требуют своего exact row/codec-контракта. Формат clock history его не определяет. Привязка timeline проверяется по соответствующему owning state/publication; shadow clock не вводится.

Для текущего Time row-only среза state/history/publication bindings append-only: UPDATE/REPLACE и cleanup запрещены. Time не предоставляет delete API. Будущий cleanup требует отдельного принятого Snapshot retention-контракта для всей reachable publication/snapshot closure; одной проверки локальных refs недостаточно. Этот текст не разрешает cleanup World settings.

Порядок ссылок в transaction: coordinator сохраняет assigned parent metadata/publication row до domain binding либо использует согласованные deferred FK; нельзя делать преждевременный отдельный commit ради FK. Конкретный вариант должен быть принят Snapshot storage owner, поскольку compare_append ранее выполнялся после append; этот план не утверждает текущий порядок совместимым без изменения. Atomicity proof включает rollback обеих записей и unknown commit outcome. Это integration constraint, не скрытая операция домена.

Clock state row-модели остаются существующими `db/models/timeStates.py::TimeSnapshotRow/TimePublicationRow`; параллельные TimeSnapshotStateRow/TimePublicationStateRow не вводятся. Для новой history proposed `db/models/time/historyRows.py::TimeSnapshotHistoryRow`; поля соответствуют history layout выше. World settings row-модели и `db/repositories/sqlite/worldTimeSettings/stateStore.py` остаются отдельными candidates. Time writer adapter proposed `db/repositories/sqlite/time/stateStore.py` переиспользует existing scoped access/commit coordinator и existing Time state reader; отдельные connections запрещены. Exact размещение и folder limits проверяются перед реализацией, переименование существующих state-моделей этим срезом не требуется.

Этот layout — частично конкретизированный candidate, не production proof. Payload clock history выбран пользователем; exact codec/checksum/error binding и FK ordering остаются OPEN. До реализации storage slice требуется их согласование и DDL/model sync в 0001_initial.sql. Cleanup hooks в текущий срез не входят. Нет отдельной 0002 migration; legacy migration отдельным этапом после core.

### 44.1. Трейс зависимостей clock history (2026-12-07)

Это трасса существующих и предложенных контрактов, не новые DAG-ноды и не изменение порядка общей операции.

| Переход | Владелец и передаваемые данные | Условие / оставшаяся зависимость |
|---|---|---|
| prepare_advance → prepare_section | Time: TimeAdvanceProposal → TimeAdvanceSection с единственным TimeAdvancePatch | Pure preparation; section ещё не accepted world time |
| Section → PatchSet → Snapshot.apply | DAG передаёт owning section; Snapshot получает общий PatchSet | Сохраняются исходные patch identity и порядок; отдельный Time publisher отсутствует |
| Snapshot validate → Time validate | Snapshot предоставляет pinned source/read scope; Time сверяет patch.base с accepted state | H3 source binding; все validate до apply, без чтения уже изменённого sibling state |
| Snapshot apply context → bound writer | Snapshot назначает snapshot S, next_publication Q и CommitScope; Time формирует TimeStateAppend с исходным patch и source | Q.head=S; writer повторяет необходимые base checks; exact H4 request, не allocation identities внутри Time |
| Writer → state row + history row | Time: StoredTimeState с interval.end; canonical TimeAdvancePatch отдельно | Один scope; history codec/root/version/checksum OPEN; FK ordering со Snapshot OPEN; конфликт до записи, fault/cancellation не дают успешный acknowledgement |
| Обе записи → TimeStateAppended → SectionApplyReceipt | Time возвращает state_ref/history_ref; handler сохраняет исходный patch.header.ref в changed | Receipt использует SectionStateRetention/SectionHistoryRetention, artifacts=() только для row-only; acknowledgement не commit proof |
| Receipt → metadata/retention + terminal + publication | Snapshot владеет общей атомарностью, CAS, rollback и operation replay | Нельзя заранее коммитить строки ради FK; отказ любого участника отменяет общую запись; unknown commit разрешает владелец операции |
| Последующее clock read | Snapshot разрешает точный state ref или publication binding; Time reader декодирует соответствующий state | History не является fallback или источником replay clock. Отдельный history read/codec admission ещё требует exact контракта |

Зависимости допуска к реализации history: (1) Time фиксирует codec API/root TimeAdvancePatch, version/checksum и negative admission; (2) Time фиксирует точный history fault carrier/code mapping, не переиспользуя state-specific коды по сходству названий; (3) Snapshot storage owner подтверждает порядок FK и удержание обеих rows в общей transaction; (4) DAG-координатор сверяет output→input и общую цепочку. После этого проверяются round-trip исходного patch, wrong owner/version/checksum, отказ второй записи с rollback первой, cancellation/drain и отсутствие повторного append при operation replay. Это будущие проверки, не выполненный PASS.

H2 state faults и TimeAppendConflict сохраняют свои смыслы: missing/corrupt required state — infrastructure fault, различие проверенного base — typed conflict. Missing/corrupt/unsupported history не превращаются в business refusal, пустую history или успешный retry; exact history diagnostics пока OPEN. No-op настроек и headless settings continuity относятся к S2–S4 и не являются prerequisite positive clock history append. Initial/branch producer нужен для соответствующего source-сценария, а не для локального append на уже корректных pinned данных.

#### 44.1.1. Остаток полного contract trace — 2026-12-09

**Уточнение после ответов TIME IMPL и междоменного координатора:** по поручению
пользователя контракт закреплён в
[Time ТЗ](../../docs/tz_time.md#контракт-записи-clock-state-и-history).
Нормативное уточнение ТЗ имеет приоритет над предварительным пакетом и OPEN
ниже: writer/store boundary, collision, bounded decode и provenance operands
закрыты на уровне контракта, не реализации. В частности, blanket decode→corruption
заменён HISTORY_DECODE_REJECTED, добавлен stored_snapshot_id. Внешний consumer
read_history не найден; его подключение и exact input-address error carrier
остаются отдельными OPEN, не блокируют writer/positive public apply.
Deferred FK/order уже подтверждены. Author implementation/evidence приведены ниже;
независимая приёмка этим статусом не объявляется.

##### Реализация write-участка и авторские проверки — 2026-12-09

**Приёмка write-среза, 2026-12-09:** пользователь принял код. Независимый
ревьювер в чате `01a25ab0-6f47-7542-92b0-ed3e00342230` завершил оставшиеся
архитектурные OPEN и выдал scoped PASS для Time write-route и SQL history row
correction: подтверждённых дефектов/блокеров нет. Независимо выполнены 23 Time
tests; дополнительно 58 tests примеров checklist B–D; explicit Pyright Time
runtime/composition и Snapshot service/validation/contracts — оба 0 errors,
0 warnings. Это отдельные прогоны, не сводный счётчик. Порядок, вложенные
helpers/callbacks, typing, ошибки/aggregation и границы ответственности проверены.
CAS injection и cancellation acknowledgement не доказывают полную concurrency/
drain race. Initial/retained/closed-lease данные — fixtures; future read_history,
production initial/branch producer и generator→Engine/N5 остаются вне PASS.
Предыдущие формулировки «author only/следующий gate — независимая приёмка» ниже
сохранены как история этапов; для данного write-среза этот gate теперь закрыт.

**Correction SQL row typing, 2026-12-09:** TimeSnapshotHistoryRow теперь strict/frozen
Pydantic dataclass: IDs EntityUid, version FormatVersion (positive, не Literal[1]),
payload bytes, checksum RevisionHex. Reuse checksum обоснован existing
`content_digest` (SHA-256) и `shared/validation/blobIntegrity._checked_blob`,
который уже принимает RevisionHex для checksum тех же bytes. Новый digest type,
mapper или raw/typed row-дубль не введены; SQL layout/bytes неизменны.
Producer создаёт проверенную row; to_row/_serialize передают обычные str/int/bytes
в SQLite. from_row/_deserialize вызывают strict constructor; ScopedSqliteAccess
сохраняет ValidationError как cause PublicationInfrastructureError для invalid
row shape. Payload checksum equality, supported version и provenance не являются
структурными checks row: version=2 и well-formed чужой digest сохраняются.
Будущий history reader должен выполнить owning version/checksum/provenance mapping;
он по-прежнему не реализован и этим исправлением не считается принятым.
Collision проверяет наличие history key через SELECT 1, без admission чужого
payload, поэтому занятый target не превращается в ошибку декодирования строки.

Проверки correction из backend: `.venv/Scripts/python.exe -B -m unittest tests.time.test_history_row tests.time.test_public_writer tests.time.test_writer_scope tests.time.test_integration_typing -v` — 6 PASS. После добавления exact row field assert_type и двух negative constructor cases harness `tests.time.test_integration_typing` отдельно PASS (7 exact diagnostics). Explicit Pyright historyRows/stateStore — 0 errors. Runtime negatives включают invalid IDs/type/version/checksum; реальные SQLite SELECT проверяют admission/cause; public writer проверяет actual INSERT/reopen/DDL model sync. Это авторская проверка локальной correction, не независимая приёмка общего read_history.

Реализованы `storage/commitBinding.py::TimeCommitBinding/BoundTimeStateWriter`,
внутренний `ITimeStateStore`, `encoding/historyCodec.py::TimeHistoryCodec`,
`sqlite/time/stateStore.py::SqliteTimeStateStore`, `models/time/historyRows.py`
и DDL `time_snapshot_history` в 0001. Existing state FK deferred; history snapshot
FK deferred, operation FK immediate, immutable triggers. Нового initial producer,
read_history consumer или отдельной транзакции Time нет.

Ответственность проверена по actual: binding только связывает scope/dependencies;
writer revalidate/re-read/base conflict; codec original patch representation и
bounded round-trip; store operation authority, target collision, две INSERT;
Snapshot сохраняет C2/metadata/handoff/CAS/terminal/commit. Handler/порядок
Snapshot не переписаны. `HISTORY_DECODE_REJECTED` переносится с history ref,
expected origin и cause через `TimeHistoryInfrastructureError`, без объявления
любого decode failure corruption. Read-specific version/checksum/provenance
diagnostics и read_history API не реализованы: это отдельный отложенный read-срез.

Author evidence (не independent acceptance):
- Полная команда из backend: `.venv/Scripts/python.exe -B -m unittest tests.time.test_history_codec tests.time.test_writer_scope tests.time.test_commit_contracts tests.time.test_accepted_state_reader tests.time.test_snapshot_handler tests.time.test_public_apply tests.time.test_public_writer tests.time.test_public_writer_outcomes tests.time.test_integration_typing -v` — 20 PASS на момент запуска.
- После добавления apply-refusal/CAS fault injection: `tests.time.test_public_writer_outcomes` — 3 PASS. После DDL/model sync и negative read-scope typing: `tests.time.test_public_writer tests.time.test_integration_typing` — 3 PASS. Это пересекающиеся проверки, числа не суммировать; полная команда после этих дополнений не повторялась.
- Explicit project Pyright для statePort/commitBinding/historyErrors/historyCodec/history row/store/history diagnostic и concrete fixture/positive typing — 0 errors. Positive/negative harness проверяет точные 5 expected diagnostics, включая недопустимость CommitReadScope для append.
- Real PUBLIC apply: COMMITTED, exact original patch history + checksum, state=end, reopen terminal replay без повторной INSERT, последующий snapshot source и inherited source != head. Prepared initial/retained metadata/closed-lease fixtures — не production producer и не generator→Engine/N5.
- Реальная вторая INSERT abort откатывает первую; real deferred missing-parent COMMIT даёт UnknownCommitOutcome/quarantine/revocation. Fresh connection не видит partial Time rows. Operation mismatch, collision, budget fault и cancellation до commit отдельно проверены через borrowed writer.
- Public fault injection: drift при append → typed refusal; CAS seam после обеих реальных INSERT → durable conflict без Time rows; rollback acknowledgement failure → unknown без terminal; cancellation acknowledgement после actual COMMIT → CancelledError, reopen/replay восстанавливает COMMITTED. Инъекции названы отдельно от положительного маршрута без spy COMMITTED.

Следующий gate — независимая приёмка write-среза; future read_history checksum/
version/provenance route и его внешний caller остаются OPEN по ТЗ. Logging hooks
новых `BoundTimeStateWriter.append`/`SqliteTimeStateStore.append` относятся к
отдельному logging owner, не добавлены попутно.

По поручению пользователя сохранены результаты полного trace из чата Time.
Ниже исторические OPEN до указанного уточнения, не повторный выбор
уже согласованного порядка DAG/Snapshot и не отметка implementation acceptance.

Прослеженный маршрут: admitted TimeAdvanceSection/P → Snapshot admission/claim
или terminal replay → expected guards → exact Q/source → все validations →
Time apply с назначенными S/Qnext/O → bind(scope), повторный required payload read
→ state JSON + canonical original patch history → acknowledgement → exact receipt
→ immediate C2 → metadata/handoff → CAS → terminal → confirmed completion.
Snapshot определяет Q→source и ancestry; Time не вызывает foreign resolver.
Inherited state ref может отличаться от head; history принадлежит exact snapshot.
TimeStateAppended/receipt не означают commit. Generic AttemptSection в validation/
apply contexts сохраняется. Initial fixtures не означают production producer.

| OPEN | Что требуется предъявить для закрытия |
|---|---|
| Writer → storage adapter | Точные typed сигнатуры записи обеих rows и распределение precondition, collision check, encode и INSERT между BoundTimeStateWriter и SqliteTimeStateStore; один borrowed scope, отсутствие собственного commit/retry |
| History read caller | Конкретный caller, получающий authoritative metadata exact history.snapshot и передающий её operation_id как expected origin в том же borrowed scope; не current head и не scope.operation_id. Time не добывает origin чужим публичным вызовом/SQL |
| History address admission | Явные input/error правила для wrong section key, player snapshot, unsupported ref version и несовпадения ref/row version; порядок относительно IO/format/checksum/decode |
| Decode budget failure | Точный mapping превышения budgets: existing decode_bounded выдаёт CanonicalEncodingError также для budget limits. Не объявлять любое такое исключение доказанным повреждением bytes; configuration error отделить от payload failure |
| Полнота provenance operands | Дополнить mapping случая returned row.snapshot_id != requested ref.snapshot.snapshot_id: предложенный mismatch сейчас сохраняет row operation/world и patch, но не actual row snapshot_id. Не терять typed expected/actual identity |
| Write failure classification | Exact site/условия TARGET_COLLISION против остальных SQL IntegrityError; blanket преобразование SQL failures в collision запрещено |

Порядок отказов history: admission/scope → exact row → supported format → checksum
exact bytes → bounded decode → provenance. Version/checksum/decode зависимы;
после отказа следующая стадия не запускается. После decode все доступные
независимые row/patch provenance отношения проверяются без потери operands.
History read возвращает original TimeAdvancePatch, не вычисляет clock replay.

Уже подтверждённые условия не переоткрывать: deferred state/history→snapshot FK,
immediate operation FK, прежний порядок записи. Actual COMMIT error означает
UnknownCommitOutcome/quarantine/revoke, не подтверждённый rollback. Отсутствие
durable partials проверяется новым соединением, без подмены returned unknown.

Порядок дальнейшей работы: закрыть шесть адресных пунктов в этом owning плане,
предъявить реальные междоменные дельты координатору, реализовать согласованный
writer/history, затем component и positive PUBLIC apply evidence. Текущие
public tests доказывают refusal/replay, не successful advance/commit; независимая
приёмка и generator→Engine/N5 этим trace не объявлены выполненными.

### Time caller/DAG binding — узкая proposal, 2026-12-11

**Freeze 2026-12-11:** DAG owner подтвердил карточку; пользователь ответил «Ок»
в координаторском чате. Две node cards, continuation и нижеследующий scope
приняты к реализации. Исторические proposal/ожидание verdict ниже заменены этим
решением. Checkpoint проверяет равенство registry snapshot, не его fingerprint.
Existing registrations сохраняются; read_pinned/producer/assembly/apply OUT.

**Author implementation 2026-12-11:** обе ноды, outputs/state/phase и регистрации
реализованы по freeze. Existing section leaf и Engine core не менялись.
register_time_nodes теперь14 registrations вместо12; settings-only11 сохранены.
Responsibility: parent только dispatch/result routing/transport оболочки;
prepare_advance/prepare_section остаются owning leaf public calls. Factory DI
проверен в explicit test composition, production capture producer не добавлялся.
Evidence из backend: `tests.time.test_advance_caller tests.time.test_contract_registration tests.time.test_settings_leaves` —5PASS; после добавления resume/operand tests `tests.time.test_advance_caller` —3PASS; `tests.time.test_integration_typing` —1PASS, exact8negative diagnostics. Прогоны пересекаются, числа не суммировать. Explicit Pyright четырёх runtime/model файлов —0errors.
Real DAGExecutor/CALL доказаны для success/zero/overflow; refusal graph содержит
parent+advance без section. JSON checkpoint restore проверен для ADVANCE/SECTION
success path. Direct resume tests отдельно: wrong key/target/output, cancellation,
runtime failure и чужой proposal operation/Q→existing owning section mismatch.
Direct tests не выдаются за дополнительные executor/checkpoint сценарии.
Независимая приёмка этого нового caller ещё не выполнена; checkpoint отказов и
adversarial persisted graph здесь не заявлены дополнительно проверенными.

**Evidence correction 2026-12-11:** замечание о pause/resume отказов закрыто
авторским `test_refusals_continue_after_paused_checkpoint`. ADVANCE: checkpoint
WAITING_CALLS без terminal → fresh store/executor → реальные zero/overflow
отказы; section не вызван и отсутствует в graph. SECTION: foreign operation/Q
proposal инъецирован advance leaf ДО pause; после restore реальный section owner
производит mismatch. Проверены exact concrete type и полное значение refusal,
единственный вызов ожидаемого child после restore, отсутствие повторного advance.
`.venv/Scripts/python.exe -B -m unittest tests.time.test_advance_caller -v` —4PASS
(в новом тесте4сценария). Runtime не менялся. Это закрывает прежнее ограничение
checkpoint refusal evidence, но не заявляет adversarial checkpoint acceptance.

**Transport preflight (proposal, не runtime freeze):** actual
`runtime/invocations/invocationCoordinator.encode` сериализует model_dump_json
с round_trip=True; CheckpointCodec сохраняет InvocationGraph JSON, затем
проверяет exact registry contract/version, input_type, continuation.state_type
и output_type через model_validate_json. Это не canonical manifest transport:
новые numeric schema/root IDs не требуются. Proposed continuation ContractId
`engine.time.prepare_time_changes.state`, version1; оба новых node contract v1,
existing section contract v1 без изменений. Registry fingerprint изменится при
добавлении нод: несовместимый checkpoint отклоняется existing RestoreFailure,
не мигрируется и не удаляется. Новая closed explicit-input composition должна
проверяться отдельно от registry уже сохранённых запусков.

Existing аналог — PrepareWorldTimeSettingsChangesNode и его ContinuationContract
в timeSettings/registration.py. Его input/state нельзя использовать: они содержат
settings batch. Existing PrepareTimeSectionOutput нельзя расширять/inherit с
более широким value union: это изменит чужой output contract. Reuse PrepareAdvance
как input обоих новых nodes устраняет два лишних wrappers. TimeRecord даёт
strict/frozen/extra-forbid/revalidate-always для двух новых outputs и state.
Новый phase enum локален этому continuation; settings branch selection по типу
command не обозначает стадии advance/section и не подходит для reuse.

Exact runtime mapping: start возвращает Call(advance, ADVANCE_TARGET, input,
state(request=input,phase=ADVANCE)); resume получает CallResults и использует
get(key,target) по phase. get проверяет target/output/error type и отвергает
чужой target через TypeError, отсутствующий key через KeyError. Coordinator
формирует event только из children(parent,step_index-1); checkpoint проверяет
caller invocation/step/key, duplicate dispatch и declared CALL. Эти checks
переиспользуются, новые correlation heuristics не вводятся. Неверный ResumeEvent
и unsupported result — runtime TypeError. CallCancelled → CancelledError;
CallRuntimeFailure → RuntimeError по existing Time parent pattern (не owning
business refusal). CallFailure недопустим при error_types=(): existing get
отклоняет undeclared error. Never означает отсутствие declared NodeError,
а не невозможность runtime failure. Business refusals живут в typed output.

На success advance parent НЕ заменяет operation/publication значениями из
proposal: PrepareTimeAdvanceSection(proposal=result.output.value,
operation_id=state.request.operation_id,expected_world=state.request.base.publication).
Сравнение этих operands принадлежит existing prepare_section: mismatch должен
вернуться TimeSectionContextMismatch. Parent не создаёт mismatch и не исправляет
proposal. SECTION resume переносит owning result в PrepareTimeChangesOutput.
Тест обязан отдельно проверить чужой proposal operation/Q через section owner,
не только happy path, и checkpoint restore на обеих phase с exact refusals.
Внешняя дельта ограничена двумя node registrations, их I/O и continuation
contract выше. Engine core, canonical manifests и domain методы не меняются.

Статус: proposal для междоменной сверки, runtime не изменён. Исходная карта
gen-dag-time-local-node-contracts исключала advance preparation; эта дельта
добавляет только explicit-capture маршрут. Existing prepare_time_section с
calls=() сохраняется. read_pinned/current/historical и новые producers OUT.

Actual: PrepareAdvance(operation_id,base:TimeCapture,duration:TimeDuration),
prepare_advance и factory make_time_advance_pipeline уже существуют. NodeId/
ContractId — строковые owning NewType, не canonical numeric IDs. Поиск existing
prepare_time_advance/prepare_time_changes не нашёл занятых имён; это не allocation
approval. Existing register_time_nodes регистрирует section leaf и settings.

Предлагаемые node cards:
- PrepareTimeAdvanceNode: NodeId prepare_time_advance, ContractId
  engine.time.prepare_time_advance, version1; Input=existing PrepareAdvance;
  Output=PrepareTimeAdvanceOutput(value:TimeAdvanceProposal |
  TimeAdvanceMustBePositive | TimeRangeOverflow), Error=Never, reads=(),calls=().
  Один вызов injected ITimeAdvancePipelineOpenPipeline.prepare_advance, без IO.
- PrepareTimeChangesNode: NodeId prepare_time_changes, ContractId
  engine.time.prepare_time_changes, version1; Input=existing PrepareAdvance;
  Output=PrepareTimeChangesOutput(value:TimeAdvanceSection |
  TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow).
  Error=Never, reads=(), calls=(advance target, existing section target).
  ResumablePythonNode: start CALL advance с исходным request; owning отказ
  завершает parent без section CALL. Success связывает proposal с исходными
  operation_id и base.publication в existing PrepareTimeAdvanceSection и
  PrepareTimeSectionInput; следующий CALL existing prepare_time_section.
  Section output переносится целиком. Никакой арифметики/валидности в parent.
  Continuation=TimeAdvanceCallerState(request:PrepareAdvance,
  phase:TimeAdvanceCallerPhase[ADVANCE,SECTION]); phase нужна для exact
  CallKey/CallTarget correlation двух resume, не для domain decisions.
  CallKeys advance/section; cancellation распространяется, runtime failure
  остаётся runtime failure, не бизнес-отказ и не retry.

Новые output wrappers нужны для engine BaseModel output с закрытыми owning
union; domain inputs не дублируются. Новая parent-нода нужна для двух engine
CALL, leaf — для одного публичного prepare_advance. PrepareTimeChangesOutput
является результатом этого узкого caller, не общей mixed assembly моделью.
DI: existing make_time_advance_pipeline внедряется в advance и section leaf;
parent не получает domain services. register_python/register_resumable и
PythonNodeExecutor переиспользуются; Engine core не меняется.

Предлагаемый roster после approval: application/engine/nodes/time/
prepareTimeAdvanceNode.py, prepareTimeChangesNode.py, registration.py;
dataModel/engine/nodes/time/advanceCaller.py (outputs/phase/state);
tests/time/test_advance_caller.py и owning typing fixtures; этот план для статуса.
Нормативная карта/реестр обновляются только после согласования. Transport preflight
завершён выше: checkpoint использует JSON, canonical numeric IDs и изменения
manifest не требуются; exact error/correlation mapping описан по existing
resumable pattern. Ожидается owning DAG verdict и междоменный freeze предложенных
node/continuation contracts; до этого runtime не меняется.

Evidence target: real executor/CALL advance→section, точное сохранение
operation/capture/Q/duration; zero-duration и overflow дают owning refusal
без section execution; section mismatch переносится без подмены; cancelled/
runtime child outcomes не success. Direct preparation fixture не считается
исполнением DAG. Snapshot apply, storage, N5, initial/branch, Physics OUT.

## 45. Межвладельческий handoff без новых DAG nodes

Snapshot owner получает конкретный change request: next_publication в SnapshotApplyContext (§37), target validation и durable branch result/OperationKind extension (§34), FK ordering (§44). Time не определяет весь branch action protocol: player transfer/authorization/holders принадлежат внешним владельцам, и эти поля нельзя заменить пустым tuple ради закрытого union. До принятия external extension branch integration остаётся BLOCKED; pure rebind/core не блокируются.

API/GEN owner получает inventory §11/30/33, lossless transport policy §41 и обязательные source refs. Нужны concrete invocation mapping и DTOs для выбранных операций; существующие NodeIds/родство/CALL не назначаются автоматически. Пользователь явно запретил concrete nodes в этом scope, поэтому их отсутствие — stop boundary, не забытая часть реализации. Production API нельзя объявить готовым только по наличию Python interface.

**Пакет для пользовательского review теперь включает:** календарное ТЗ, public settings API, Time/World acceptance proposals, DI, полевые политики, codec type-ID proposal и storage row layout. Remaining gates — пользовательская приёмка и принятие конкретных изменений внешними owners; runtime implementation/verification не выполнялись. Прежние формулировки «type IDs/storage layout ещё не предъявлены» уточняются §§43–44: теперь они предложены, но не утверждены.

## 46. Приёмка архитектурных пунктов и граница core / integration

**Явная приёмка пользователя:**

1. Time не публикует изменения самостоятельно; DAG собирает Time proposal и domain effects, Snapshot принимает атомарно.
2. Публичные операции World time/calendar settings выполняются через DAG; typed POJO, версии, миграция удаляемого World.calendar dict.
3. Предложенная календарная модель N+1 над закрытыми engine enums: ALWAYS/YEAR_MODULO/YEAR_RANGE, INSERT/REPLACE/REMOVE_SPAN, CONTINUOUS/RESET_AT_YEAR, ASTRONOMICAL/NO_YEAR_ZERO, MONTH/INTERCALARY; версии/anchors для реформ. Принятие относится к предъявленной модели, не обещанию любой неизвестной вычислительной семантики.
4. Immutable snapshot-bound и publication-bound Time/settings state/history, общая transaction boundary без отдельного Time publisher/journal.

**Уточнение пользователя:** зависимости других доменов не блокируют разработку ядра. Они блокируют только использующий их integration/cutover slice. Ранние blanket формулировки «нужна приёмка календарной модели/архитектуры 1–4» заменены этой записью. Приёмка этих пунктов не означает автоматического утверждения всех числовых type IDs, DTO деталей или SQL constraints и не является просьбой начать код в текущем документальном scope.

| Область | Допустимая readiness boundary |
|---|---|
| Core Time values/arithmetic/intervals/conversions | Можно готовить к изолированной реализации по принятым собственным контрактам; не ждать Snapshot/GEN/actionCore DONE |
| Calendar rules/validation/projection и World settings pure preparation | Принята архитектурная модель; разработка независима от production storage и concrete DAG nodes. Собственные точные I/O/E и policies обязательны |
| Domain public interfaces и contract adapters | Разрабатываются против явных ports; test doubles не выдают себя за готовую external integration |
| Snapshot next_publication/branch lifecycle/FK ordering | Внешние prerequisites соответствующих persistence/integration операций, не blanket blocker core |
| API/GEN DTO/invocation/node bindings | Внешние integration prerequisites; не блокируют pure core/domain operations |
| Numeric codec IDs и concrete storage layout | Отдельный encoding/storage slice; его freeze нужен до реализации именно этого slice |
| Legacy debt и actionCore | Debt после core; actionCore DEFERRED, как уже принято |

Итог: **архитектурные пункты 1–4 приняты; core и external integration имеют раздельные gates**. Возможные собственные противоречия схем core надо исправлять до затронутого кода, но нельзя использовать внешнюю незавершённость как причину откладывать независимое ядро. Production готовность и runtime proofs этим решением не объявляются.

## 47. TIME-LOG — обязательное логирование через общий фасад проекта (2026-11-03)

**Пользователь согласовал архитектурный контракт §47.1–2. Реализация и интеграционные проверки предстоят.** Источник политики sinks/маршрутов — [tz_logging.md](../../docs/tz_logging.md) L1–L8 и существующий [loggingConfig.py](../../backend/app/core/loggingConfig.py). Этот пункт не объявляет TIME CODE-READY и не разрешает менять production.

1. **Один механизм.** Application-owned Time operations эмитят события исключительно через общий `loggingConfig` (штатный JSON formatter/router, профиль server). Целевой домен лога — `time`, сервис — согласованный application producer, а не отдельный файл на каждый арифметический helper/класс/календарь. Перед runtime-включением зарегистрировать согласованный в §47.1 маршрут в существующих `_PREFIX_ROUTES`/`SERVER_SINKS` и каталог консьюмеров `tz_logging.md`. Попадание в fallback `core/runtime` не является выполненным Time sink contract. Запрещены собственные handlers/formatters, второй logging framework, `print`, `app.log` и обход общего фасада.
2. **Границы событий.** Отдельный Time application producer логирует существенные этапы/результаты подготовки advance и отказы по Time-owned причинам (несогласованная timeline/source/revision, invalid interval, overflow, недопустимая календарная операция), cancellation и непредвиденные faults — с разным typed status/severity. Чистые value/arithmetic/projector операции возвращают typed result/error и не становятся побочными лог-писателями. Успешная `prepare_advance` означает только candidate, а не принятый ход/clock; факт Snapshot COMMIT эмитит Snapshot owner, DAG execution — DAG owner. Штатный default календаря/часов не превращается в warning.
3. **Данные и недублирование.** Типы событий, поля, уровни и место эмиссии согласованы в §47.1–2. Корреляция — общий `request_id` и доступные `world_uid`, `timeline_id`, `operation_id`, source/ref/revision, границы интервала и machine-readable refusal code; отсутствующие ID не выдумываются. Не копировать raw calendar definition, приватные данные, целые Time POJO/patch payload и high-cardinality numerical state. Уже зарегистрированные `jsonValidation/resolve` WarningError, DAG и Snapshot события не логировать повторно от имени Time.
4. **Нагрузка и отказоустойчивость.** Никакого per-tick/per-value/per-cell storm в stdout; частые подробности только на согласованном DEBUG/bounded уровне по L7–L8. Сбой доставки лога не изменяет typed outcome, не подменяет cancellation/refusal и не запускает повторную запись/advance.
5. **До runtime cutover** зарегистрировать согласованный маршрут в общем фасаде и каталоге sinks. Выполнить проверки §47.3.

### 47.1. Согласованный маршрут и владелец записи

В профиле server единственный emitter `TimeOperationLog.emit(TimeLogRecord) → None` пишет в logger `app.time.operations`. Согласованная запись в `_PREFIX_ROUTES` — `("app.time.operations","time","operations")`, в `SERVER_SINKS` — `("time","operations")`. Файл — `backend/logs/time/operations.log`. Нужны обе регистрации: по текущему `_DomainFileRouter._keys_for` неизвестный префикс попадает в runtime, известная пара вне allowlist отбрасывается. Образцы единственного emitter и typed admission — `application/worldSnapshot/logging/snapshotLog.py` и `application/engine/diagnostics/dagLog.py`.

Дополнение §31 (корень `backend/app`): `dataModel/time/diagnostics/events.py` — закрытые enums и frozen strict POJO ниже; `application/time/logging/timeOperationLog.py` — emitter, отображение activity → общий LogLevel и явная проекция разрешённых полей в JSON. Обе папки с `__init__.py`. При runtime wiring вызывающая application-граница конкретной DAG binding передаёт исход наблюдаемого вызова в Time emitter ровно один раз. Факт выбирается по фактическому результату или исключению. Binding не вызывает дополнительные доменные операции. Импорты идут от binding к emitter и typed outcomes, от emitter к diagnostics и общему logging. Ядро и DAG engine не импортируют logging Time. Без binding чистый прямой вызов не эмитит. Публичного DAG CRUD для логов и изменения сигнатур §11/§29 нет.

### 47.2. Матрица событий и форма POJO

Для исходных пяти bindings: `TimeLogRecord = TimeCandidateLog | TimeRefusalLog | TimeCancelledLog | TimeFaultLog`. Поле `activity` каждого варианта фиксировано соответствующим значением закрытого enum из таблицы. Исходные значения `TimeLogOperation`: PREPARE_ADVANCE, READ_CURRENT, READ_HISTORICAL, PROJECT, RESOLVE. Их существующие POJO и правила корреляции описаны ниже; согласованное расширение для handler вынесено в §47.2.1 и требует отдельной конкретизации typed log-контракта. Настройки пишет World через собственные контракты.

| POJO / activity | Уровень | Момент эмиссии и дополнительные поля |
|---|---|---|
| TimeCandidateLog / ADVANCE_PREPARED | DEBUG | Только PREPARE_ADVANCE вернул TimeAdvanceProposal. Обязательные start_seconds:I64, start_nanoseconds:Nano, end_seconds:I64, end_nanoseconds:Nano из interval. |
| TimeRefusalLog / OPERATION_REFUSED | WARNING | Операция вернула один из перечисленных ниже typed отказов. Единственное дополнительное поле code:TimeRefusalCode. |
| TimeCancelledLog / OPERATION_CANCELLED | DEBUG | Binding получил cancellation в ходе вызова до результата. Распространяет исходную cancellation. Дополнительных полей нет. |
| TimeFaultLog / OPERATION_FAILED | ERROR | При исполнении возник непредвиденный fault. Binding сохраняет исходное исключение. Дополнительных полей нет. |

Общие поля четырёх POJO помимо activity/operation: world_uid:EntityUid, timeline_id:EntityUid | None, operation_id:EntityUid | None, publication_id:EntityUid | None, snapshot:WorldSnapshotRef | None. Источник для prepare — base.publication/base.point и обязательный input.operation_id; для current read — expected; для historical — запрошенный snapshot; для project — capture; для resolve — закреплённый source из resolved и переданный scope. Для current source сохраняются publication_id и snapshot_head (если есть); timeline берётся от активной ветки, поскольку head может быть унаследован. Для historical source сохраняется snapshot без publication_id. operation_id присутствует только у prepare. Общий formatter добавляет request_id из context и ts wall-clock; эти поля не входят в Time POJO. Полный capture, календарь, текст исключения и пользовательские payload не сериализуются.

`TimeRefusalCode` — закрытый enum. В таблице позиционное соответствие доменного типа и значения; ни одна строка не расширяет error union операции.

| Операция | Типы отказа | Значения code в том же порядке |
|---|---|---|
| PREPARE_ADVANCE | TimeAdvanceMustBePositive, TimeRangeOverflow | ADVANCE_NONPOSITIVE, RANGE_OVERFLOW |
| READ_CURRENT | TimePublicationConflict, TimeInactiveTimeline, TimeStateUnavailable | PUBLICATION_CONFLICT, INACTIVE_TIMELINE, STATE_UNAVAILABLE |
| READ_HISTORICAL | TimeStateUnavailable | STATE_UNAVAILABLE |
| PROJECT | CalendarSourceMismatch, CalendarScopeMismatch, CalendarBudgetExceeded, CalendarInvalid, CalendarTimeOverflow | CALENDAR_SOURCE_MISMATCH, CALENDAR_SCOPE_MISMATCH, CALENDAR_BUDGET, CALENDAR_INVALID, CALENDAR_OVERFLOW |
| RESOLVE | CalendarSourceMismatch, CalendarInvalid, CalendarBudgetExceeded, CalendarTimeOverflow | CALENDAR_SOURCE_MISMATCH, CALENDAR_INVALID, CALENDAR_BUDGET, CALENDAR_OVERFLOW |

При обычном чтении, успешной проекции и штатном выборе default записей нет. Структурный отказ до вызова принадлежит admission. Если тот же отказ уже эмитирован общим resolver, binding не эмитит вторую запись. После возврата candidate отмена DAG и unknown commit принадлежат соответствующим owners. Повторная подготовка может дать новую диагностическую запись той же operation_id; лог не используется для дедупликации или восстановления.

### 47.2.1. Validate/apply — согласованная матрица 2026-12-08

Пользователь подтвердил матрицу после разбора runtime-сценариев. Область: application/time/integration/snapshotHandler.py::TimeSectionHandler.validate/apply. Решение задаёт наблюдение существующего поведения, не разрешает менять state/history или семантику операции. Exact новые log POJO/методы emitter остаются OPEN до отдельной конкретизации; эта запись не означает готовность runtime binding.

**AS IS:** validate проверяет готовый proposal и accepted state, возвращает SectionAccepted либо TimeSectionRefused. Apply повторно вызывает validate, затем bound writer и возвращает SectionApplyReceipt либо TimeSectionRefused. Возможны TimeCommitInfrastructureError, другие infrastructure/unexpected faults и cancellation. Внутренний acceptedStateReader.read не является READ_CURRENT. Существующие logging DTO не поддерживают эти операции и разрешают operation_id только у PREPARE_ADVANCE.

Согласованные новые значения операций: VALIDATE_SECTION и APPLY_SECTION. Используется общий Time emitter/маршрут §47.1; отдельный logger не вводится.

| Исход внешнего validate/apply | Activity | Уровень и данные |
|---|---|---|
| SectionAccepted / SectionApplyReceipt | Нет новой записи | Receipt не commit proof; ADVANCE_PREPARED здесь не эмитится |
| TimeSectionRefused | OPERATION_REFUSED | WARNING; упорядоченные existing TimeCommitIssueCode из diagnostics, без выбора только первой причины и без полного request/proposal |
| Cancellation | OPERATION_CANCELLED | DEBUG; исходная отмена распространяется |
| TimeCommitInfrastructureError | OPERATION_FAILED | ERROR; existing TimeCommitFaultCode сохраняются в исходном порядке; исходное исключение распространяется |
| Другой infrastructure/unexpected fault | OPERATION_FAILED | ERROR; без выдуманного domain code или parsing текста; исходное исключение распространяется |

Typed correlation: operation_id из validation context; world/active timeline и исходная publication из expected_world. Для apply целевые WorldSnapshotRef и WorldPublicationRef берутся отдельно из world_snapshot/next_publication; исходная и целевая публикации не смешиваются в одном поле. Имена и exact формы новых log-контекстов/вариантов, admission и перенос enum tuples требуется закрепить до реализации; старый одиночный TimeRefusalCode не заменяет список TimeCommitIssueCode. Request ID и wall-clock остаются общим formatter context.

**AS BEFORE — обязательное сохранение поведения:** исходные результаты и diagnostics, порядок проверок и writer calls, повторная validation внутри apply, exception/cancellation, отсутствие нового retry/fallback и неизменность state/history. При устаревшем base/чужой timeline операция отказывает; подстановка default времени запрещена. Повреждённое/отсутствующее обязательное состояние и IO failure не становятся business refusal. Сбой логирования не меняет outcome.

Наблюдается только внешняя граница handler-вызова: validate внутри apply не эмитит вторую запись того же исхода. Отдельный вызов validate наблюдается как VALIDATE_SECTION, внешний apply — как APPLY_SECTION. Commit, rollback, replay и unknown outcome остаются Snapshot-owned lifecycle событиями, Time их не дублирует. Отказ, обнаруженный Snapshot до вызова Time, не создаёт фиктивного Time события.

Будущие проверки: отказ validate; отказ повторной validation внутри apply без writer; конфликт writer; infrastructure fault; cancellation; одна запись на внешний вызов; правильные source/target correlation; отсутствие success/commit событий от Time; неизменность outcomes и порядка эффектов при отказе emitter. Проверки не запускались этой документальной фиксацией.

### 47.2.2. Exact typed handler logging — proposal 2026-12-08

Эта конкретизация предъявляется для контрактной приёмки; матрица §47.2.1 согласована, новые типы ниже пока не реализованы. Не расширяет public Time/Snapshot result/error union. Общие log enum остаются в existing `dataModel/time/diagnostics/events.py`: добавить TimeLogOperation.VALIDATE_SECTION="validate_section" и APPLY_SECTION="apply_section". Новые контексты/события — `dataModel/time/diagnostics/sectionEvents.py`, владелец Time. Existing пять bindings и их wire shape сохраняются.

**Контексты.** `SectionObservationContext(TimeRecord)` содержит обязательные поля world_uid:EntityUid, timeline_id:EntityUid, operation_id:EntityUid, publication_id:EntityUid, source_snapshot:WorldSnapshotRef | None. None допускается только для отсутствующего source head; поле не пропускается. `ValidateSectionLogContext(SectionObservationContext)` добавляет operation:Literal[TimeLogOperation.VALIDATE_SECTION]. `ApplySectionLogContext(SectionObservationContext)` добавляет operation:Literal[TimeLogOperation.APPLY_SECTION], target_snapshot:WorldSnapshotRef, target_publication_id:EntityUid. Все поля обязательны, defaults отсутствуют. `TimeSectionLogContext` — discriminated union этих двух concrete типов по operation; общий базовый класс на публичной границе не принимается.

Mapping из validation=context для validate, context.validation для apply: world_uid/publication_id/source_snapshot из validation.expected_world; timeline_id=validation.expected_world.active_timeline_id; operation_id=validation.operation_id. Apply target_snapshot=context.world_snapshot, target_publication_id=context.next_publication.publication_id. Это корреляция ожидаемого контекста операции, а не неподтверждённых данных proposal. Перед emission проверяется уже существующая согласованность assigned target context, новые domain checks не добавляются. Source snapshot может принадлежать inherited timeline: admission требует совпадения world, но не навязывает равенство source_snapshot.timeline_id активной timeline. Target snapshot обязан совпадать по world/timeline. Полные contexts со scope, proposal, capture, pack payload и исключения не сериализуются. Request ID/wall-clock добавляет общий formatter.

**События.** Три новые модели наследуют TimeRecord; каждая содержит context:TimeSectionLogContext и обязательный activity:Literal соответствующего existing TimeLogActivity без default:

| Модель | Activity | Дополнительные поля |
|---|---|---|
| TimeSectionRefusalLog | OPERATION_REFUSED | codes:tuple[TimeCommitIssueCode,...], min_length=1 |
| TimeSectionCancelledLog | OPERATION_CANCELLED | Нет |
| TimeSectionFaultLog | OPERATION_FAILED | codes:tuple[TimeCommitFaultCode,...]; пустой tuple допустим только для fault без этого owning carrier |

`TimeSectionLogRecord` — discriminated union этих трёх моделей по activity. Не добавлять их в existing TimeLogRecord с тем же discriminator: одинаковые activity в двух разных ветках сделали бы union неоднозначным. Это специализированные observation payload для section outcomes, не копии доменных errors. TimeCommitIssueCode и TimeCommitFaultCode импортируются из existing results/commit.py; нового набора строковых кодов нет. Проекция codes сохраняет порядок и повторения исходных diagnostics/issues: deduplication, сортировка и выбор первой причины запрещены. Strict/frozen/extra forbid/revalidate_instances — existing TimeRecord; Python tuple и exact enum members, strict JSON enum values/arrays, проверка вложенного context при revalidation. Malformed log record — ошибка admission лог-контракта, не новый domain refusal.

**Emitter.** Existing `application/time/logging/timeOperationLog.py::TimeOperationLog` остаётся единственным writer в общий consumer TIME_OPERATIONS. Добавляемые методы (все возвращают None):

- `emit_section(self, record: TimeSectionLogRecord) -> None`: exact concrete admission, mapping activity→existing LogLevel WARNING/DEBUG/ERROR, общий consumer logger; не выбирает доменные операции.
- `emit_section_refused(self, context: TimeSectionLogContext, refusal: TimeSectionRefused) -> None`: revalidation owning refusal, codes из refusal.diagnostics, один TimeSectionRefusalLog.
- `emit_section_cancelled(self, context: TimeSectionLogContext) -> None`: один TimeSectionCancelledLog.
- `emit_section_fault(self, context: TimeSectionLogContext, faults: tuple[TimeCommitFault,...]) -> None`: concrete revalidation каждого supplied fault; codes в исходном порядке. Handler передаёт error.issues только для TimeCommitInfrastructureError, для остальных faults — явный (). Emitter не принимает exception и не анализирует его текст.

Граница наблюдения принадлежит application integration, не storage reader/writer и не pure core. Внешние validate/apply формируют respective context и эмитят только свой outcome. Чтобы apply не логировал вложенный validate повторно, при реализации требуется отдельный внутренний ненаблюдаемый алгоритм проверки, используемый обоими entrypoints; последовательность/число domain checks и повторная проверка в apply сохраняются. Не использовать глобальный флаг, изменение exception, динамический suppression по operation_id или дополнительный retry. Публичные validate/apply signatures и Snapshot interfaces не меняются.

Admission/конфигурация logger проверяются при composition до domain effects. В обработке уже полученного domain outcome сбой наблюдения не должен заменить исходный refusal, exception/cancellation или receipt; конкретный безопасный observer binding и его соответствие общей logging policy проверяются перед кодом. Scope не удерживается logger. Не логировать cancellation после выхода Time как собственную отмену: это ответственность вызывающего владельца.

Приёмка требует: schema/JSON round-trip каждого context/event, exact Python enum и forged nested context rejection, непустой refusal codes и сохранение нескольких причин/повторов; type checks методов emitter и owning codes; source/target mapping включая inherited head; characterization validate/apply до/после binding (результат, диагностика, порядок read/write); отказ внутренней validation даёт одну APPLY_SECTION запись и ноль writer calls; exception/cancellation сохраняются при отказе emitter. Нужна сверка с владельцем logging и DAG-координатором; этот proposal не объявляет code-go или междоменный PASS.

### 47.3. Порядок приёмки и будущих проверок

1. Архитектурная приёмка §47.1–2 завершена пользователем. Изолированный core можно разрабатывать независимо. Изменение общего каталога sinks — отдельная предложенная правка владельцу `docs/tz_logging.md`.
2. После появления конкретных bindings проверить регистрационные пары и server routing на фактическом JSON-файле, строгую схему каждого варианта, correlation и уровень. Проверить каждую пару operation/code, чтение унаследованного head и исторического snapshot. Проверить отсутствие payload и лишней записи для default и pure вызова.
3. На интеграции проверить две конкурентные подготовки и повтор после неизвестного commit: число candidate-записей соответствует наблюдаемым завершившимся подготовкам при включённом DEBUG и исправном sink, число публикаций определяется только Snapshot. При cancellation, исключении или сбое emitter результат либо исключение исходной операции сохраняется. Нагрузочная проверка подтверждает отсутствие per-tick эмиссии и DEBUG storm в stdout. Это будущие runtime proofs; маршрут и emitter согласованы на уровне архитектуры.

## 48. Внешние зависимости production-интеграции T4/T5 (2026-11-03)

Владелец внешних контрактов и критерии их проверки указаны в [Snapshot, «Контракты Snapshot для интеграции Time»](./world-domain-patches-snapshots.md). Production-чтение T4 прошло интеграционную проверку. T5 и branch остаются открыты.

Проект [SN-TIME-READ](./sn-time-read.md) задаёт семантику read_current(expected=P) и read_pinned(P). Результаты проверки значений P/Q и исторического snapshot приведены в [отчёте T4](./time-t4-read-report.md).

Исправления P1 и P2 проверены в [независимом ревью T4 на 8d6e6785](./time-t4-read-verification.md).

- **T4, current/historical read.** Требуется SN-TIME-READ и реализация Time state reader. Чтение привязано к уже принятому состоянию. Целевая публикация будущей записи и операция создания ветки этому пути не требуются.
- **T5, runtime apply.** Требуется SN-TIME-APPLY и применимый Time/World handler в общем CommitScope. Target publication назначает Snapshot. Принятие подтверждается общим результатом commit. Pure prepare_advance доступен независимо.
- **Restore/branch.** SN-TIME-BRANCH требуется именно для создания и восстановления результата новой ветки. Чтение существующей исторической точки использует SN-TIME-READ.

Зависимости относятся к соответствующим production-путям. У изолированного core и чистой арифметики остаются собственные условия приёмки §46.


## Инвариант миграции диагностики: runtime не меняется (2026-11-06)

**Прямое требование пользователя, обязательное для error/logging треков этого домена:** новые типы ошибок, доменные адаптеры, collectors, события и logging integrations не должны переписывать текущую логику runtime. Условия fallback и продолжения обработки не меняются.

- Сохраняются существующие условия допустимости default/None, fallback и выбора альтернативного результата, продолжения batch/независимых проверок, отказа и распространения исключения. Нельзя ужесточать или ослаблять их из-за нового типа диагностики, severity, наличия лога или удобства нового адаптера.
- Сохраняются вычисленные значения/UID, порядок и условия доменных действий, права на запись, commit/rollback, cancellation и retry. Диагностика отражает фактический исход; не становится новой причиной выбора исхода.
- В POJO/import-цепочках переиспользуются ResolveContext/ResolveReport: blocking issues и continuations не смешиваются; collect_only меняет только эмиссию, а validate_only сохраняет принятую политику соответствующего режима. Разрешённое runtime-продолжение не превращается в blocking error после миграции.
- До переключения producer закрепить characterization текущих сценариев: обычный успех, штатный default/None, разрешённый fallback/continuation, blocking отказ и независимая последующая обработка. После переключения сопоставить значения, эффекты и outcome; допустимы только согласованные изменения формы/доставки диагностики. Изменение диагностики в fingerprint проверяется отдельно и не оправдывает изменение доменного payload/маршрута.
- Исправление сломанного конструктора диагностики должно восстановить уже предусмотренную ветвь, а не сохранять случайный TypeError как доменную политику. Где текущая поломка мешает получить результат, evidence берётся из утверждённого доменного контракта, фактов до сбоя и адресных тестов; новый fallback не придумывается.
- Если для реализации требуется изменить runtime-условие, это **отдельный явно согласуемый поведенческий срез**: зафиксировать расхождение и остановить зависимую правку. Не вносить его попутно под названием error migration или logging. Отрицательная проверка нового диагностического контракта не расширяет область перехвата операционных ошибок.

Приёмка каждого затронутого шага включает evidence сохранения runtime-семантики. Это ограничение миграции ошибок и логов, а не запрет ранее согласованной самостоятельной функциональной разработки домена. Статус реализации и пользовательская приёмка этим пунктом не изменяются.
