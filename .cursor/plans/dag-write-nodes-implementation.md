# Реализация нод записи: Time, настройки Time, Lifecycle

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
| E4. Production node binding | Пока не назначен: зависит от выбора конкретного состава секций пользователем | Рекомендован Time-only с reuse app/composition/snapshotTime/contracts.py::TimePatchSet/TimeSnapshotApplyResult. Это рекомендация, НЕ выбранный сценарий. После выбора — exact node cards/IDs/Input/Output/Error/CALL mapping через координатора, затем отдельная node implementation task. Не поручать Artifacts писать DAG |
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
| Publication | [Producer admission OPEN](publication-preparation-completion-contract.md#artifact-bearing-apply-producer-admission-open--2026-12-09): определить гарантию CLOSED; необходимость runtime изменения пока не доказана |
| Pack | [Pin policy OPEN](pack-pin-identity-mapping.md#retention-verification-provenance-impact-open--2026-12-09): real executionPins producer, physical protection не разрешение публикации |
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
