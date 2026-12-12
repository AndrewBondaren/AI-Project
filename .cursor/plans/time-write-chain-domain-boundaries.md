# Time → PatchSet → Snapshot: границы и план поставки

## G5 — независимая локальная приёмка завершена, 2026-12-12

Reviewer `01a26765-4d8f-7432-9c00-68eb8719f42d` выдал **scoped PASS G1–G4**: локальная Time write-цепочка и mock reuse приняты; подтверждённых дефектов в проверенной дельте не обнаружено. Проверены actual код/diff, регистрации, вложенные вызовы, единый checklist с примерами A–D, три запрета DAG, типизация Q/P/T/errors, сохранение original operands, порядок CALL, restore и SQLite evidence.

Независимые прогоны reviewer: Time chain/transport/SQLite/outcomes/typing/registration/PatchSet — **24 OK**; mock orchestration/Engine и примеры A–D — **75 OK**; Lifecycle nodes Pyright — **0 ошибок**; explicit Time runtime/contracts/fixture Pyright — **0 ошибок**. Exact negative harness прошёл. Эти числа не суммируются между собой или с авторскими прогонами ниже. Первый SQLite запуск с `PermissionError [WinError 5]` повторён с разрешённым доступом и прошёл.

Этот verdict supersedes все исторические pending/OPEN формулировки ниже о G0 freeze, реализации G1–G4 и ожидании G5 **только для данного локального среза**. Production capture/DI/wiring, mixed Time+Lifecycle, Physics и общий N5 остаются OUT. Произвольная concurrency и отдельный stale-Q race не доказаны. Приёмка не распространяется на репозиторий целиком или посторонние изменения рабочего дерева.

## Execution handoff 2026-12-12 — G0 frozen, G1 delivered

### G2–G4 implementation evidence — 2026-12-12

Реализованы согласованные Q, перенос carriers, три Time-ноды и explicit registration. Builder `make_time_apply_graph` возвращает тот же staging; прежний `make_time_apply` делегирует и сохраняет tuple2 API. G2–G4 предъявлены по авторским проверкам и затем получили scoped PASS G5, зафиксированный выше. Никаких server/commit/push, core/storage/schema изменений, production capture/DI или mixed маршрута.

Фактическая проверка ответственности: `WriteTimeChangesNode.start/resume` выполняет только CALL, transport branching и accepted original-operand mapping в validated Q. Preparation/advance/section остаются existing Time; `AssembleTimePatchSetNode.execute` — один `IPatchSetAssembly.assemble`; `ApplyTimeSnapshotNode.execute` — один `IWorldSnapshotApply.apply`, только два узких public exception mappings. Ноды не импортируют nodeBinding, storage или concrete domain implementations. `nodeContracts` не импортирует nodes/services. Подмена реализации домена при неизменном public контракте не меняет parent. Три DAG запрета/порядок сохранены в этом срезе; общая domain/production приёмка не заявляется.

Новые evidence-файлы: `tests/time/test_write_chain.py` (real CALL, original operands, два агрегированных owning diagnostics с exact codes/Q path roots, Python/JSON nonempty-Q refusal, executor restart трёх стадий и refusal/unknown/cancel после restart); `test_write_chain_transport.py` (raw busy/unknown/infra/cancel без remap, public/durable carriers, preparation stop и wrong target/result); `test_write_chain_sqlite.py` (same-graph object identity, public open/finish, real state/history/terminal commit, reopen root replay без repeated readiness/effects); `test_write_chain_outcomes.py` (injected CAS rollback, rollback failure→unknown, postcommit cancellation и replay). CAS injection не объявляется доказательством произвольной concurrency; отдельно stale-Q race не добавлялся. Existing owning suites сохраняют свои более широкие гарантии.

Команды и результаты (из backend, если не оговорено; overlap не суммируется):

- `.venv/Scripts/python.exe -B -m unittest tests.lifecycle.test_write_changes_orchestrators tests.lifecycle.test_write_changes_engine tests.snapshotCore.contracts.test_patch_assembly` — 18 OK после G2.
- `.venv/Scripts/python.exe -B -m unittest tests.time.test_write_chain tests.time.test_write_chain_transport tests.time.test_write_chain_sqlite tests.time.test_write_chain_outcomes tests.time.test_integration_typing tests.time.test_advance_caller tests.time.test_contract_registration tests.snapshotCore.contracts.test_patch_assembly` — 24 OK.
- После расширения restart cases: `.venv/Scripts/python.exe -B -m unittest tests.time.test_write_chain` — 3 OK.
- `.venv/Scripts/python.exe -B -m unittest discover -s tests/lifecycle -t .` — 81 OK после переноса carriers.
- `.venv/Scripts/python.exe -B -m unittest tests.time.test_public_writer tests.time.test_public_writer_outcomes tests.time.test_public_apply` — 7 OK после fixture delegation.
- Из root: `node node_modules/pyright/index.js --project backend/tests/lifecycle/pyrightconfig.nodes.json` — 0 errors.
- Из root: `node node_modules/pyright/index.js --project backend/tests/time/pyrightconfig.integration-positive.json backend/app/composition/snapshotTime/nodeContracts.py backend/app/composition/snapshotTime/nodeBinding.py backend/app/composition/snapshotTime/contracts.py backend/app/application/engine/nodes/time/writeTimeChangesNode.py backend/app/application/engine/nodes/snapshot/applyTimeSnapshotNode.py backend/app/application/engine/nodes/patchSet/assembleTimePatchSetNode.py backend/tests/time/publicApplyFixture.py` — 0 errors. Existing integration typing harness проверил positive и exact negative diagnostics, включая неверные Q/P/parent inputs.

Первый SQLite запуск был заблокирован `PermissionError [WinError 5]` при создании временной БД; повтор с разрешённым доступом прошёл. Это sandbox failure, не продуктовый отказ. После каждого isolated apply_patch запрошен review (`queued`); этот ответ не подтверждает фактическую отрисовку панели пользователю.

Координатор `01a250e0-2661-7b62-b40e-c91e0ce46841` сверил exact downstream карточку в рамках принятого поручения реализации. Эта запись supersedes ниже исторические OPEN G0 и proposed paths только в указанном scope; независимый G5 завершён scoped PASS выше.

- `app/composition/snapshotTime/contracts.py`: `TimePatchSetAssemblyInput(PatchSetAssemblyInput[TimeAdvanceSection])`, без полей/validators.
- `app/composition/snapshotTime/nodeContracts.py`: `TimeWriteChangesInput(request: PrepareAdvance, assembly_input: TimePatchSetAssemblyInput)` с field validator пустых initial sections; `TimeAssemblePatchSetOutput(value: TimePatchSet | PatchSetAssemblyRefused)`; `TimeWriteChangesOutput(value: TimeSnapshotApplyResult | PatchSetAssemblyRefused | TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow)`; `TimeWriteChangesState(stage: Literal['prepare', 'assemble', 'apply'], request: TimeWriteChangesInput)`. Все модели strict/frozen/extra-forbid/revalidate-always. Placement согласован рядом с closed Q/P/T, без обратного dataModel→composition импорта. Модели не импортируют nodes/services/binding.
- Leaf `application/engine/nodes/patchSet/assembleTimePatchSetNode.py`: direct Q → `IPatchSetAssembly.assemble` → assembly output, errors Never. Leaf `nodes/snapshot/applyTimeSnapshotNode.py`: direct P → `IWorldSnapshotApply.apply` → existing T, без wrapper результата. Parent `nodes/time/writeTimeChangesNode.py`: только CALL prepare→assemble→apply, original восемь operands и validated полный Q после section success. Отказы прекращают downstream.
- NodeId=ContractId: `engine.patch.time.assemble_patch_set`, `engine.snapshot.time.apply_snapshot`, `engine.write.time.write_changes`, v1. Continuation `engine.write.time.write_changes.state`, v1. Existing prepare target `prepare_time_changes` / `engine.time.prepare_time_changes`, v1. Регистрация `composition/snapshotTime/nodeBinding.py`; targets объявляются без импорта binding из nodes.
- MOVE двух existing carriers в `app/dataModel/engine/nodes/snapshot/errors.py`, без изменения payload. Consumers: `tests/lifecycle/support/writeNodeContracts.py`, `support/nodes/snapshot/{applySnapshotNode,registration}.py`, `support/nodes/writeChanges/{writeChangesNode,registration}.py`, `test_write_changes_orchestrators.py`, `test_write_changes_engine.py`. Parent/apply declared errors только эти carriers; raw unknown/busy/lease/infra/invocation cancellation не становятся business refusal.
- G4: `tests/time/publicApplyFixture.py` — одна construction implementation, builder возвращает existing service/operations/staging, tuple2 helper delegates. Explicit same-graph open_operation→finish_preparation(empty held set) перед root executor; replay без repeated readiness. Fresh root может повторить pure preparation CALL. Evidence в `tests/time/test_write_chain.py` и при необходимости отдельных тестовых модулях checkpoint/SQLite; typing — existing integration fixtures/configs/harness.

G1 handoff от исполнителя `01a26736-aa0a-7223-887a-ba0ef4213082`: MockAssemblyContext удалён; initial Q sections=(); validated original operands + subject/Lifecycle. Parent/input/state и PREPARE_TARGET v2, leaf v1. Его прогоны: Lifecycle discover 81 OK; адресные orchestration/Engine/PatchSet 18 OK; nodes Pyright 0 errors (overlap не суммируется). Restore actual checkpoint codec трёх стадий и v1 rejection проверены; отдельный restart executor каждой стадии не заявлен. Авторское evidence, не независимая приёмка.

Проверенные роли preflight: parent управляет порядком/transport, preparation алгоритм остаётся existing Time pipeline, assembly relations — PatchSetAssembler, apply/transaction — Snapshot и owning storage. Новых доменных проверок, foreign domain calls, второго executor/transaction в нодах нет в проектируемом срезе; фактическая проверка кода и evidence остаются G2–G5.

Дата: 2026-12-12. Статус: owning-ответы получены; схема Time binding принята в указанной ниже границе, устранение mock-дублирования включено в текущую задачу. Полный exact node/transport freeze и runtime-приёмка ещё не объявлены.

## Принятый Time binding — 2026-12-12

Пользователь подтвердил следующую цепочку отдельным сообщением с её точной схемой. Это принятие использования named Q как промежуточного orchestration operand, отдельно от исправления existing mock ниже.

```text
Caller передаёт PrepareAdvance + именованный assembly input Q с sections=()
  → CALL существующей подготовки Time
  → только при успешной TimeAdvanceSection:
      обычный validated constructor того же named Q,
      восемь исходных полей + sections=(готовая Time-секция,)
  → existing assembler → TimePatchSet → existing apply
```

Все восемь operands заданы явно, без defaults/latest и без подмены значениями proposal. Named Time Q — специализация existing PatchSetAssemblyInput[TimeAdvanceSection] без новых полей/validators; точное имя/размещение и node bindings оформляются в последующем пакете связывания. PatchSetData и flat schema не меняются, отдельный context DTO не вводится.

Начальный Q содержит явно пустой tuple. Непустой начальный Q нельзя молча затереть или дополнить: его обработка должна быть явно закреплена parent input-контрактом. Parent хранит исходные operands и стадию; до успешной Time preparation assembler не вызывается. Preparation refusal/cancel/fault останавливает dependent CALL; assembly refusal исключает apply. JSON restore обязан сохранять эти гарантии. Общая допустимость пустого тика в PatchSet не меняется: промежуточный Q не является заменой Time advance.

Принятие этой цепочки не объявляет готовыми runtime bindings, CLOSED preparation wiring, совместную приёмку или mixed Time+Lifecycle. Новые версии/NodeId и exact transport сверяются отдельно; новый storage/Engine core/recovery не вводится. Предыдущие формулировки «использование Q до подготовки не принято» superseded только в этой части.

## Уточнение текущего scope — 2026-12-12

После расследования MockAssemblyContext пользователь поручил: «Давай, но я бы сделал в рамках текущей задачи». Устранение его восьмиполевого дублирования включено в текущую задачу, не выносится в отдельный отложенный долг. Это точечное уточнение имеет приоритет над исключением изменений existing mock из первоначального исследовательского этапа; прочие OUT ниже сохраняются.

Установлено владельцами PatchSet/DAG: context введён commit dfe66508 от 2026-11-25 для сохранения operands через CALL; отдельная validation policy и обоснование копирования не найдены. Existing named MockAssemblyInput с явно пустыми sections был доступен до этого коммита. Прямое нарушение запрета nested context в публичном PatchSet не доказано; локальный runtime PASS не отменяется.

Направление текущей коррекции: переиспользовать existing MockAssemblyInput вместо отдельного объявления восьми полей; после успешной подготовки создать полный Q обычным валидируемым конструктором. PatchSetData, различие validation-ролей Q/P и flat canonical schema сохраняются. Не переносить MockAssemblyContext в production и не создавать Time-копию.

До правки кода DAG-владелец предъявляет exact изменение parent input/state, обязательное поведение при непустом начальном Q, consumer roster, contract/continuation versions и совместимость сохранённых checkpoint. Это согласование конкретной миграции, не повторный выбор общего направления. Пустой готовый PatchSet уже разрешён для пустого тика; в данном маршруте parent не передаёт промежуточный Q assembler до успешной подготовки секций. Отказ/cancel/fault не допускает следующих CALL.

Критерии коррекции: нет повторного объявления восьми полей; сохранены original operands, порядок subject/Lifecycle sections и owning diagnostics; initial nonempty Q не затирается молча; real CALL/refusal/JSON restore проверены; старый несовместимый checkpoint обрабатывается existing Engine policy, без нового migration/recovery механизма. Требуются implement-plan и независимое ревью. Реализация и PASS этой коррекции пока не заявлены; связывание новой Time-цепочки остаётся следующим этапом.

## Поручение и предел этапа

Пользователь: «Запиши в отдельный файл, нужно сформулировать конкретные вопросы которые погрузят домены в контекст и уточнить контракты. Чтобы они обозначили свои границы из текущей реализации. Запрещено расширять скоуп. Потом будет связывать».

Первоначальный этап — установить границы по actual реализации — завершён ответами владельцев. По последующему поручению пользователя «Зафиксировать задачу нужно по implement plan» документ дополнен планом поставки ниже. Вопросы сохраняются как основание сверки; нормативные контракты остаются в owning источниках. Первоначальный запрет реализации относится к исследовательскому этапу и не заменяет gates плана поставки.

IN: одна Time-публикация с explicit входами; существующая подготовка Time-секции, сборка TimePatchSet, существующий Snapshot.apply и preparation CLOSED в той же локальной composition. Исследуются типы, вызовы, владение проверками, ошибки, lifetime и минимальные границы адаптации.

OUT: runtime-правки, новые регистрации/NodeId, перенос классов, создание POJO, Engine core, storage/schema/codec redesign, read_pinned/capture producer, generator, Physics, mixed Time+Lifecycle, production wiring, новый recovery/retry и повторная реализация принятых компонентов. Найденные побочные проблемы лишь перечислить отдельно; не чинить и не превращать в prerequisite.

## Общий контекст для каждого владельца

```text
explicit PrepareAdvance + данные контекста сборки
  → existing prepare_time_changes: CALL advance → CALL section
  → TimeAdvanceSection
  → existing PatchSetAssembler[Q, TimePatchSet]
  → TimePatchSet
  → existing Snapshot.apply
  → TimeSnapshotApplyResult после подтверждённого завершения
```

Это схема исследуемого соединения, не утверждение о готовой общей DAG-цепочке. Time caller принят локально; downstream bindings ещё предложения. Lifecycle mock доказывает свой закрытый маршрут и служит источником reuse, но не может быть переименован в Time посредством DI. Два отдельных commit не являются mixed atomic evidence.

Подготовка operation через existing staging — отдельное предусловие apply. Точное место относительно pure preparation/assembly требуется подтвердить; схема не назначает новый порядок. Snapshot не должен автоматически открывать/закрывать preparation.

Исходные источники: [общая карта](dag-write-nodes-implementation.md), [Time](time-domain.md), [локальные Time-ноды](gen-dag-time-local-node-contracts.md), [Patch ТЗ](../../docs/tz_patch_system.md), [Snapshot ТЗ](../../docs/tz_world_snapshot.md). Actual код имеет приоритет перед устаревшими статусами в планах; расхождение назвать, а не исправлять контракт по предположению.

## Формат обязательного ответа

Для каждого ID вопроса: EXISTING / PROPOSED / OPEN; ссылка `файл:символ:строка`; точная сигнатура Input → Output/Error; producer/consumer; какие проверки/эффекты принадлежат владельцу и какие не принадлежат. Для отказов указать значение/exception, момент возникновения и допустимость продолжения; для IO — scope/transaction owner/lifetime. Привести существующее evidence и его пределы, не называть чужой или исторический прогон новым PASS.

Если необходима дельта — только точная недостающая граница, почему existing контракт не подходит и что можно переиспользовать. Не создавать альтернативную архитектуру. Если решения нет в коде/ТЗ, писать OPEN с конкретным отсутствующим operand, а не назначать default, latest, новый ID или политику.

Владельцы отвечают за свои гарантии; не утверждают чужую семантику. Ответы сначала возвращаются координатору. Этот этап не разрешает правки кода или чужих документов.

## T — Time / closed composition

T1. Подтвердить exact выход принятого prepare_time_changes, его refusal union и источник operation/Q. Какие гарантии готовой TimeAdvanceSection уже обеспечены Time, а какие остаются у assembly/apply? Сослаться на actual parent и public prepare_section.

T2. Подтвердить existing S=TimeAdvanceSection, D=TimeCommitRelationIssue, P=TimePatchSet, T=TimeSnapshotApplyResult и их binding/codec/manifest. Какие значения нельзя расширять ради assembly refusal? Почему отказ сборки не является Time commit diagnostic или persisted terminal?

T3. Нужна ли named Q-specialization PatchSetAssemblyInput[TimeAdvanceSection] по actual ModelIdentity/assembler admission? Подтвердить отсутствие готового Q и отсутствие новых полей/validators. Имя TimePatchSetAssemblyInput остаётся предложением; проверить необходимость JSON/canonical регистрации раздельно, без автоматического numeric ID.

T4. Какие exact входы должен предоставить explicit caller для assembly сверх section? Не выводить их из proposal. Что происходит при несоответствии operation/Q между preparation и assembly context и кто уже владеет этой проверкой?

## P — PatchSet / assembly

P1. Проследить Q → PatchSetAssembler.assemble → P | PatchSetAssemblyRefused. Какие structural ошибки идут TypeError/ValidationError, какие relation errors возвращаются как refusal? Как сохраняются aggregation, порядок diagnostics и owning paths?

P2. Проверить shared PatchSetData и actual MockAssemblyContext. Есть ли existing production-owned тип контекста без sections? Если нет, указать владельца этих полей и допустимость reuse/переноса existing контракта; не создавать Time-копию и не объявлять перенос уже принятым. Должны ли input и result сохранять разные validation роли?

P3. Какие гарантии assembler даёт consumer: exact concrete P, порядок/identity sections, отсутствие IO и all-or-nothing? Какие publication/current-head/source проверки assembler НЕ выполняет и не должен получать?

## S — Snapshot

S1. Подтвердить IWorldSnapshotApply и actual apply для существующего Time binding: admission/claim/replay → verification → transaction/expected/source/validate → apply/C2 → metadata/handoff → CAS → terminal → confirmed commit. Указать фактические исключения и отказные ветки, не проектировать новую orchestration.

S2. Перечислить exact public result/exception transport до DAG leaf: SnapshotPublicError, durable cancellation, invocation cancellation, unknown, raw lease/infrastructure failures. Что leaf вправе завернуть существующим carrier, а что должно выйти unchanged? Не превращать invocation fault в REJECTED.

S3. Проверить existing SnapshotPublicNodeError и SnapshotOperationCancelledNodeError в test-support. Какие данные/типы они несут; есть ли уже application-owned эквивалент? Указать владельца возможного переноса, consumers и сохранение контрактов. Новый дублирующий carrier не предлагать.

S4. Подтвердить что assembler P передаётся в apply без реконструкции, Snapshot не делает staging preparation и terminal replay не повторяет domain effects. Отделить reuse текущей гарантии от ещё отсутствующего DAG evidence.

## A — Artifacts и U — Publication

A1. Через какие existing public methods explicit local caller получает CLOSED preparation для row-only Time с artifacts=()? Указать open_operation/finish_preparation operands, lease и возвращаемый status; пустой список не означает admission-less путь.

A2. Как доказать same graph staging/holders/leases/catalog/operations/commit scopes в actual make_time_apply? Какие identity checks уже существуют? Fixture скрывает staging: достаточно ли предоставить существующий экземпляр без второго graph, нового сервиса и private runtime access?

A3. Что сохраняется при cancellation/failure между preparation и apply? Что нельзя освобождать автоматически? Сослаться на существующие правила, не добавлять cleanup/recovery. Verification и handoff уже приняты — их не перепроектировать.

U1. Кто назначает operation_id/preparation_fingerprint и обеспечивает согласованность с request? Что claim доказывает и чего не доказывает относительно CLOSED? Какие проверки живут у Publication, какие у Artifacts?

U2. Как exact replay взаимодействует с внешней preparation: требуется ли повторный open/finish и почему? Указать существующий допустимый путь, не вводить второй claim или синтетический terminal. Какая часть результата возвращается только после подтверждённого commit/rollback?

## D — DAG / orchestration

D1. Найти existing reusable assemble/apply/write nodes и показать их concrete I/O. Почему mock bindings нельзя просто перенастроить DI? Есть ли actual generic механизм, позволяющий обойтись без новых реализаций leaf? Разделить wrapper-код и domain business logic.

D2. Для предполагаемых трёх ролей (write parent, assemble leaf, apply leaf) указать только обязанности и гарантии: один public вызов leaf; parent только CALL; stop на preparation/assembly refusal; отсутствие скрытых read/IO/transaction. Exact регистрации остаются proposal до последующего связывания.

D3. Какие данные действительно нужны continuation? Как existing Engine обеспечивает target/key/phase/caller correlation, JSON restore, cancellation/runtime failure и declared errors? Что переносится целиком, что не должно попасть в business output? Не создавать собственный retry/checkpoint/error framework.

D4. Совместно с P/S подтвердить owning размещение контекста сборки и error carriers до предложения новых DTO. Какие оболочки необходимы из-за NodeContract, а какие дублируют existing inputs? Не расширять existing section output для удобства parent.

## C — Composition / joint integration

C1. Предъявить actual construction graph make_time_apply и перечень existing экземпляров/типов, требуемых будущей проводке. Подтвердить reuse одного graph и concrete binding. Предложение graph-builder, возвращающего staging наряду с service/operations, оценить как fixture exposure, не как новый production API.

C2. Определить минимальное evidence будущего соединения: real executor CALL, отказ до следующего этапа, exact P→apply, shared transaction, commit/replay, rollback/unknown/cancel. Какие сценарии уже покрыты owning suites, какие нужны именно для новой связи? Не повторять полную C1–C6 приёмку и не выдавать direct method test за DAG trace.

## Сведение после ответов

Ответы T/P/S/A/U/D/C получены. Принятое использование Q и включение mock-коррекции зафиксированы выше. Остальные exact решения принимаются по gates ниже; вопросы сами по себе не являются принятием предложений.

Условие завершения текущего этапа: каждый вопрос получил доказательный ответ либо конкретный OPEN; нет скопированных механизмов/POJO, скрытых defaults, расширенного scope или необоснованного PASS. Недостающие сведения фиксируются адресно; готовые принятые компоненты не переоткрываются.

## План поставки по implement-plan — 2026-12-12

### Цель, статус и SoT

Результат задачи: убрать необоснованное объявление восьми полей из existing mock binding и связать принятую explicit-input Time-цепочку с existing assembly/apply, сохранив owning семантику. Сейчас оформляется план; runtime-реализация этим документальным проходом не выполняется. **Полная приёмка плана OPEN по G0:** конкретные версии/транспорт миграции и новые downstream node contracts ещё требуют сверки. Этот статус не отменяет принятую схему и прежние локальные PASS.

Перед первой runtime-правкой исполнитель читает целиком этот план, [implement-plan](../../.agents/skills/implement-plan/SKILL.md), owning ТЗ и правила review/DAG. Источники семантики: [Patch ТЗ](../../docs/tz_patch_system.md) §«Граница DAG и домена PatchSet» и пустой тик; [Patch architecture](patch-set-domain-architecture.md) §3.1; [Snapshot ТЗ](../../docs/tz_world_snapshot.md) apply/operation/preparation; [Time план](time-domain.md) принятый caller и [Time node contracts](gen-dag-time-local-node-contracts.md). План задаёт поставку, не переопределяет ТЗ. Расхождение блокирует только зависимую дельту до owning решения.

Уже готово, не писать заново: Time advance/section caller и public API; PatchSetAssembler и инварианты; Snapshot apply/H3; Time writer/history; Publication replay/transaction; Artifacts preparation/protection C1–C6; Lifecycle local mock runtime. Изменения в них допустимы только как явно перечисленный контрактный consumer cutover, не алгоритмический рефакторинг.

### Scope поставки и неприкосновенные границы

IN: existing mock context→Q migration; named Time Q без новых полей; согласованный перенос двух reusable NodeError оболочек; минимальные Time assembly/apply/write bindings; exposure existing staging в test fixture; новые boundary tests и owning статусы.

OUT сохраняется для PatchSetData/core predicates/flat canonical schema, domain algorithms, SQL/storage/manifest redesign, Engine core, новых context DTO/универсальных frameworks, production DI/API/generator, capture producer/read_pinned, Physics, mixed Time+Lifecycle, нового retry/recovery. Старый mock и новая Time-проводка — два проверяемых маршрута, не один mixed commit.

### Ответственность, контракты и условия отказа

| Компонент / владелец | Контракт, зависимости и effects | Критерий / основание отказа |
|---|---|---|
| MockPrepareChangesInput, MockWriteChangesInput/State; DAG | Existing test input/state используют named MockAssemblyInput вместо копии полей; данные, без IO | Exact input/continuation mapping и версии приняты в G0; отказ при второй schema восьми полей или silent overwrite секций |
| Mock PrepareChangesNode / WriteChangesNode; DAG | Existing CALL section, затем prepare/assemble/apply; validated создание полного Q | Порядок subject→Lifecycle сохранён; отказ при domain validation/новом service в parent |
| TimePatchSetAssemblyInput (имя proposal); Time composition/PatchSet | Named child PatchSetAssemblyInput[TimeAdvanceSection]; все поля inherited | Exact Q/P admission; отказ при новых fields/validators, расширении S/D/T или обходе ModelIdentity |
| PrepareTimeChangesNode и Time public API; Time | Existing PrepareAdvance→section либо owning refusal, без IO | Reuse без изменения; отсутствие downstream после refusal |
| PatchSetAssembler / PatchSetAssemblyValidator; PatchSet | IPatchSetAssembly[Q,P].assemble(Q)→P либо PatchSetAssemblyRefused; pure owning invariants/aggregation | Отказ при IO, изменении порядка/operands или переносе проверок в DAG |
| Предлагаемые assemble/apply leaf; DAG | Один public assemble либо await IWorldSnapshotApply.apply; direct owning input/result где допустимо | Exact cards в G0; не добавлять необязательный apply output wrapper; отказ при второй business implementation |
| Предлагаемый Time write parent; DAG | CALL existing Time preparation→assembly→apply; state только необходимые данные/phase | После success создать полный Q; отказ при premature empty assembly, services, арифметике, скрытом IO/cleanup |
| SnapshotPublicNodeError / SnapshotOperationCancelledNodeError; DAG, payload Snapshot | Перемещение существующих классов из test-support с обновлением consumers | Те же fault/outcome; отказ при дублирующих carrier или broad exception mapping |
| WorldSnapshotService / SnapshotAttemptSteps; Snapshot | apply(PatchSet[S])→T; claim/replay→verify→transaction→guards/source/validate→apply/C2→metadata/handoff→CAS→terminal→commit | Алгоритм не менять; refusal после rollback, unknown/cancel не success/REJECTED |
| ArtifactStagingService / SqliteArtifactAdmission; Artifacts | open_operation→finish_preparation, те же graph/lease; confirmed CLOSED до claim | Empty refs только exact empty held set; отказ при SQL-faked readiness, втором graph, auto-staging в Snapshot |
| SqliteOperationStore; Publication | Identity binding/claim/terminal/replay, собственные принятые UOW | Claim не доказательство CLOSED; повтор apply без повторного finish; отказ при новом journal/retry |
| make_time_apply и proposed fixture builder; joint owner | Собирает existing graph, возвращает уже созданный staging дополнительно | Одна construction implementation, старые callers не ломаются; произвольный injected writer не считать same-graph без evidence |
| Engine registry/coordinator/checkpoint; DAG | Existing declared CALL, correlation и JSON restore | Не менять core; несовместимость по existing policy, без migration/delete нового вида |

Structural Q ошибки остаются ValidationError/TypeError (construction ModelIdentityError отдельно), relation failures — PatchSetAssemblyRefused до apply. Time refusals не становятся assembly diagnostics; assembly refusal не добавляется в persisted T. Apply leaf переносит только два existing public exception carrier; busy/lease/unknown/infrastructure/cancel не маскирует. Значения и типы сохраняются; Python identity через JSON/revalidation не обещается.

### Слои, исполнители и файлы

Все пути ниже относительно backend/, если не указано иначе. Proposed paths не являются утверждённым размещением до G0. На каждом файле один runtime-исполнитель; координатор не пишет код. Владельцы анализируют границы, implementation назначается отдельно по принятому roster.

| Шаг | Ответственный и работа | Файлы / gate выхода |
|---|---|---|
| G0 — exact contract freeze, OPEN | DAG + PatchSet + Time/Snapshot сверяют уже принятое направление, coordinator сводит; пользователь принимает изменяемые public node contracts | Exact input/state/versions/mock migration roster; Time Q name/path; NodeError move path/import roster; новые NodeId/I/O/CALL/continuation/DI; parent nonempty-Q failure и preparation placement. До этого зависимый runtime не начинать |
| G1 — mock reuse | Отдельно назначенный mock/joint исполнитель; убрать MockAssemblyContext после готовности замены, обновить consumers | tests/lifecycle/support/writeChangesContracts.py; nodes/writeChanges/prepareChangesNode.py, writeChangesNode.py, registration.py; существующие tests/fixtures/imports найденные rg в G0. Core не менять. Exit: old symbol отсутствует, validated Q mapping, runtime+typing+restore gates PASS |
| G2 — reusable границы | Отдельно назначенный composition/DAG исполнитель после G0 и G1 | app/composition/snapshotTime/contracts.py; existing test-support error definitions/imports→один принятый application-owned module. Новый Time Q и перенос carrier, без новых payload/schema fields. Exit: consumers/typing/JSON regression PASS |
| G3 — минимальные Time nodes | DAG implementation после G2; только принятый file roster | Proposed application/engine/nodes/patchSet/assembleTimePatchSetNode.py, nodes/snapshot/applyTimeSnapshotNode.py, nodes/time/writeTimeChangesNode.py; composition/snapshotTime/nodeBinding.py; минимальный dataModel node input/output/state module. Имена/версии остаются G0, не назначать на ходу. Exit: real CALL и stop/restore tests PASS |
| G4 — локальная composition и joint evidence | Joint исполнитель после G3 | tests/time/publicApplyFixture.py; proposed tests/time/test_write_chain.py и existing owning typing fixtures. Existing staging exposure, explicit CLOSED setup, настоящий SQLite apply. Exit: гарантийная матрица ниже |
| G5 — независимая приёмка | Видимый независимый reviewer; единый checklist + DAG критерии | Actual code/trace/tests; fixes через соответствующего исполнителя; update owning/general plans только после verdict. Авторские tests не независимый PASS |

G0 обязан завершить точный roster всех затронутых классов и imports: таблица выше не разрешает скрытую дополнительную модель или consumer. Порядок G1→G4 — порядок поставки, не новый runtime-порядок. Подтверждённая preparation — отдельная durable граница до claim, не часть rollback apply. Точное размещение её caller относительно pure подготовки/сборки фиксируется в G0 без скрытого сервиса; replay не повторяет finish.

### Проверяемая приёмка

1. Mock: пустой исходный Q admission; непустой вход явно отвергается по принятому G0 контракту; все восемь operands сохранены; final sections ровно subject/Lifecycle в прежнем порядке. Отказ section исключает assemble/apply. Strict JSON input/state round-trip и restore проверены, включая несовместимую прежнюю версию по existing Engine policy.
2. Time: actual executor prepare→assemble→apply; preparation refusal исключает оба downstream; assembly refusal исключает apply. Несколько независимых relation ошибок сохраняют ordering/typed paths. Промежуточный empty Q не публикует пустой тик вместо Time advance.
3. Transport: exact Q/P/T/declared carriers, wrong result/target и cancel/runtime paths, обе/все согласованные фазы restore, no undeclared catch/retry. Direct resume cases отмечать отдельно от executor/checkpoint evidence.
4. SQLite: same graph open/finish до claim; реальные Time state/history+metadata+terminal; confirmed commit; reopen exact replay без повторных эффектов и finish; отказ/CAS rollback без partial rows; unknown/cancel без ложного success/refusal. Stale-Q, injected CAS и postcommit cancellation — разные сценарии, не доказательство произвольной concurrency.
5. Reuse: отсутствие MockAssemblyContext/TimeAssemblyContext-копии и второго error carrier; PatchSetData объявляет те же девять полей; прежний wire/typed paths и consumer imports сохранены. Numeric canonical IDs не добавлять ради JSON checkpoint.
6. Независимый checklist: scope, все классы/вложенные вызовы, три DAG запрета, типизация всей цепочки, errors/aggregation, strict/native/wire, поведение/evidence. Пропуск mandatory сведений — OPEN/FAIL, не автоматический PASS. CRUD не расширяется: existing assemble/apply и preparation достаточны для этого среза; producer/production вне scope.

Базовые команды из backend: `.venv/Scripts/python.exe -B -m unittest discover -s tests/lifecycle -t .`; адресные `tests.time.test_advance_caller`, `tests.time.test_contract_registration`, `tests.time.test_integration_typing`, `tests.snapshotCore.contracts.test_patch_assembly` плюс согласованный joint test. Из корня: `node node_modules/pyright/index.js --project backend/tests/lifecycle/pyrightconfig.nodes.json` и Time positive/negative configs по existing harness. Exact команды/ожидаемые diagnostics уточнить по final roster до запуска; новые тесты не объявлять существующими. Записать каждый run отдельно, overlap не суммировать.

При runtime-работе соблюдать isolated apply_patch, запрос diff после каждого патча (`queued` не блокирует), не запускать server/commit/push. Ошибка sandbox не считается продуктовым FAIL/PASS. Итог каждого слоя: фактически изменённые файлы, команды/results, ограничения, оставшиеся gates. Сейчас изменён только этот документ; тесты нового соединения не запускались.
