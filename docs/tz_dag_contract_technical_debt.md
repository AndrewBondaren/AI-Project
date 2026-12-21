# Междоменные контрактные долги DAG

## DAG-PACK-UUID-01 — store identity и immutable transport (IMPLEMENTED; independent acceptance OPEN, 2026-12-12)

**Адресная execution-дельта (2026-12-12).** Пользователь через текущего координатора
`01a250e0-2661-7b62-b40e-c91e0ce46841` разрешил минимальную коррекцию:
`immutableValue.py` допускает только `type(value) is UUID`. Это решение заменяет
ниже исторический OPEN выбора способа; runtime_uid, store identity, DTO и canonical
IDs остаются прежними. Порядок: validator → owning validation/Engine tests →
точечные Cache/Planning/cascade/Engine и pin/stop/close regression gates → evidence.
Файлы: shared validator, `tests/validation/test_immutable_uuid.py`,
`tests/dag_typing/invocations/test_uuid_transport.py`, этот раздел реестра.
Validator отвечает только за immutable admission (отказ ValueError на unsupported
или mutable values); InvocationCoordinator — за проверку зарегистрированного типа,
admission и JSON transport; Memory/SQLite stores — за namespace; ManifestPinRead —
за существующие typed pin fields. Проверяем exact UUID, nested records, mutable
UUID subclass rejection, сохранение всех pin fields через CALL/checkpoint/restore,
durable identity и foreign rejection existing consumers. Изменение любой иной
runtime-семантики или ответственности этих классов означает отказ данного scope.
Новых публичных CRUD/POJO/errors и pipeline нет: три запрета DAG соблюдаются без
новых маршрутов, ветвлений или междоменных вызовов; доменные операции в coordinator
не добавляются. Тестовый transport probe не является production Pack node/binding.
Независимая приёмка и production Pack lifecycle остаются отдельными OPEN.

Первоначально зафиксировано по прямому поручению пользователя в Pack: оформить техдолг и вернуть
междоменному оркестратору. Адресат этого пакета — «Междоменный оркестратор»,
`01a250e0-2661-7b62-b40e-c91e0ce46841`. Первоначальная фиксация не разрешала runtime-правки;
последующее code-go и его границы указаны выше.

**Actual producer.** Общий [runtime_uid](../backend/app/ids/deterministicIds.py:136)
возвращает `str(uuid4())`; пользователь подтвердил корректность этого метода генерации.
Engine преобразует результат в `UUID` в двух owning местах:

- [MemoryExecutionStore.__init__](../backend/app/application/engine/runtime/invocations/memoryExecutionStore.py:21): `self._store_id = UUID(runtime_uid())`.
- [SQLiteExecutionStore._ensure_identity](../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py:32): сохраняет строку через INSERT OR IGNORE в dag_store_identity и возвращает `UUID` прочитанной строки. Existing identity сохраняется при повторном открытии store.

Оба принадлежат Engine/execution storage; DB-размещение SQLite-адаптера не меняет
владельца семантики. Публичный `ExecutionStore.get_store_id() -> UUID` передаёт
identity в `ExecutionPins.bind`. Pack не генерирует store_id; его
[ManifestPinRead.store_id](../backend/app/dataModel/worldPack/read/pinnedManifest.py:18)
также объявлен UUID. Это внутренний namespace store, не UID сущности мира.

**Наблюдаемый разрыв.** [InvocationCoordinator.encode](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py:85)
вызывает общий [validate_immutable](../backend/app/dataModel/validation/immutableValue.py)
до JSON serialization. До коррекции validator не допускал UUID и выдавал
`ValueError("unsupported or mutable cached value")`. В этом чате воспроизведены
успешный JSON round-trip ManifestPinRead (равен исходному record) и указанный отказ
validate_immutable на том же record. Это не дефект устройства union: его варианты,
discriminators и семантика принадлежат домену. Общий validator проверяет значение,
используется также вне Pack и не должен расширяться локальным обходом в DAG.

**Владельцы / принятое решение.** Engine/execution lifecycle отвечает за тип store identity
и оба преобразования; Pack — за потребляющий контракт и pin identity checks.
Принято сохранить owning identity-контракт и допустить exact UUID в shared validator.
Общий генератор runtime_uid не менять. Не конвертировать UUID в строку внутри DAG
wrapper, не создавать mirror DTO и не ослаблять owning admission ради transport.

**Критерии закрытия:** принято exact решение о типе на всей цепочке memory/SQLite
store → ExecutionStore → pin/stop/close contracts → Engine CALL/restore; сохранены
durable namespace и rejection foreign identity, проверены JSON round-trip и immutable
admission, реальный CALL/restore read-запросов, negative checks общего validator.
Решение не разрешает новое pin lifecycle и не присваивает runtime PASS остальным
операциям Pack. Batch JSON round-trip — отдельный дефект, этим долгом не закрывается.

**Author evidence, 2026-12-12.** Runtime diff: только импорт UUID и ранний возврат
при `type(value) is UUID`; остальные ветки validator не изменены. Этот допуск действует
для всех shared consumers, но не заменяет их schema/identity admission. Mutable UUID
subclass, opaque/mutable values остаются rejected; existing cascade tests проверяют
private mutable state и циклы. CALL probe использует actual ManifestPinRead без mirror
DTO, actual graph.root и store UUID; сравнивает все поля input/continuation/result,
не подменяет original pin owner child invocation ID. Memory restore использует тот же
store (memory не durable); SQLite закрывается и открывается заново, UUID сохраняется.
Existing stop/pin/close suites проверяют foreign store/execution/revision rejection.

Команды из `backend` (результаты отдельных gates, без суммирования повторов):

```powershell
.venv/Scripts/python.exe -B -m unittest tests.validation.test_immutable_uuid tests.dag_typing.invocations.test_uuid_transport
# PASS: 4 tests, 2.565s
.venv/Scripts/python.exe -B -m unittest tests.dag_typing.invocations.test_execution_stop_intent tests.spatial_pack.test_pin_canonical_registration tests.cache.test_service tests.planning.providers.test_planning_service tests.geo1.contracts.cascade.resolved.test_context tests.dag_typing.invocations.test_world_calls
# PASS: 68 tests, 65.353s
.venv/Scripts/python.exe -B -m unittest tests.spatial_pack.test_execution_pins tests.spatial_pack.test_pinned_manifest_reader
# PASS: 12 tests, 62.900s, approved execution outside sandbox
```

Последнему gate предшествовал общий запуск 80 tests с 11 errors в
`tempfile.mkstemp`: FileNotFoundError [Errno 2] на длинном sandbox Temp/artifacts пути.
Адресный `-f tests.spatial_pack.test_execution_pins` подтвердил ту же ошибку среды;
повтор вне sandbox прошёл. Это не product FAIL. Из корня проекта:

```powershell
node node_modules/pyright/index.js -p backend/tests/dag_typing/typing/pyrightconfig.json backend/app/dataModel/validation/immutableValue.py backend/tests/validation/test_immutable_uuid.py backend/tests/dag_typing/invocations/test_uuid_transport.py
# PASS: 0 errors, 0 warnings, 0 informations (только перечисленные файлы)
```

Author PASS не independent review: независимая приёмка реализации OPEN. Production
Pack nodes, acquire/root/drain composition, batch JSON и остальные Pack operations
этими тестами не принимаются. Сервер не запускался; commit/push не выполнялись.

### Независимая проверка DAG-PACK-UUID-01 — 2026-12-12

Источник: видимый review-чат `01a26b39-e548-78b0-a942-c1fbb2069e5c`;
пользователь затем поручил «Зафиксируй полный разбор багов». Эта запись сохраняет
результат проверки и отдельные долги ниже, не разрешает исправление Engine.
Заголовок и author evidence выше отражают состояние до независимого ревью;
актуальный локальный вердикт: **exact UUID correction — independent review PASS**.
На момент проверки UUID типизация Engine не прошла, причины отдельно в DAG-TYPING-ERROR-01
и DAG-TYPING-LIVE-01. Пользовательская приёмка всего DAG/Pack этим не объявляется.

Новых дефектов в четырёх файлах UUID-среза не обнаружено. Runtime delta — только
импорт UUID и `type(value) is UUID`; остальные scalar/subclass/recursive branches
сохранены. Независимый probe загрузил validator из HEAD в память без правки файлов:
один и тот же ManifestPinRead проходит JSON round-trip, старый validator отвергает
его с `unsupported or mutable cached value`, рабочий validator допускает.
Проверены exact UUID, вложенные frozen records/tuple/frozenset, отказ mutable UUID
subclass, opaque/mutable values; existing cascade regression покрывает private
mutable state и циклы. Новые тесты не обходят проверки через Any/cast/ignore/model_construct.

Тестовый PinCaller передаёт actual ManifestPinRead через CallTarget с конкретными
Input/Output и Never error; EchoPin возвращает тот же owning payload. Actual Engine
сохраняет WAITING_CALLS, восстанавливает input/continuation, завершает CALL и RETURN.
Сравнение полных records проверяет все семь полей и original root invocation_id,
отличный от child invocation_id. Memory использует тот же store; SQLite закрывается
и открывается заново с прежним durable UUID. Это transport probe, не Pack read node,
не acquire/root/drain lifecycle и не доказательство живого pin после restore.
Existing pin/stop/close tests отдельно проверяют foreign store/execution/revision.

Независимые команды из `backend` и фактические результаты (не суммировать прогоны):

```powershell
.venv/Scripts/python.exe -B -m unittest tests.validation.test_immutable_uuid tests.dag_typing.invocations.test_uuid_transport
# PASS: 4 tests, 3.482s
.venv/Scripts/python.exe -B -m unittest tests.dag_typing.invocations.test_execution_stop_intent tests.spatial_pack.test_pin_canonical_registration tests.cache.test_service tests.planning.providers.test_planning_service tests.geo1.contracts.cascade.resolved.test_context tests.dag_typing.invocations.test_world_calls
# PASS: 68 tests, 51.653s
.venv/Scripts/python.exe -B -m unittest -f tests.spatial_pack.test_execution_pins tests.spatial_pack.test_pinned_manifest_reader
# Sandbox: 1 test, setup ERROR в tempfile.mkstemp: FileNotFoundError [Errno 2], длинный sandbox Temp/artifacts путь
.venv/Scripts/python.exe -B -m unittest tests.spatial_pack.test_execution_pins tests.spatial_pack.test_pinned_manifest_reader
# Разрешённый повтор вне sandbox: PASS, 12 tests, 60.990s
```

Из корня проекта:

```powershell
node node_modules/pyright/index.js -p backend/tests/dag_typing/typing/pyrightconfig.json backend/app/dataModel/validation/immutableValue.py backend/tests/validation/test_immutable_uuid.py backend/tests/dag_typing/invocations/test_uuid_transport.py backend/app/db/repositories/sqlite/dagExecutions/executionStore.py backend/app/dataModel/worldPack/read/pinnedManifest.py backend/app/db/repositories/sqlite/worldPack/executionPins.py backend/app/db/repositories/sqlite/worldPack/pinnedManifestGuard.py
# 0 errors, 0 warnings, 0 informations
node node_modules/pyright/index.js -p backend/tests/dag_typing/typing/pyrightconfig.json
# 5 errors, 0 warnings, 0 informations; exit 1 при отдельном запуске
```

Первый Pyright gate ограничен перечисленными файлами и настройками existing config;
он не доказывает strict typing всех транзитивных consumers. Полный gate того же
config выявляет точные diagnostics из двух записей ниже. Runtime тесты этого не отменяют.
Повтор полного gate при фиксации разбора снова дал те же пять diagnostics;
HEAD на момент фиксации — `a3a246a45db6f6bd875598d9a20de1bb0d6c843c`.
Ревью проводилось на общем dirty worktree: остальные Source/Pack изменения не
приписаны автору UUID. По проверке diff файлы двух typing-находок совпадали с HEAD;
это existing debt, не регрессия добавленных трёх строк validator.

Единый checklist: scope/источники узкой дельты, размещение тестов, ответственность,
reuse, сохранение error semantics, runtime/wire, адресные эксплуатационные проверки
и воспроизводимость — PASS в описанных границах. Новая агрегация ошибок/адресов — N/A.
При проверке UUID типизация не прошла из-за ERROR и LIVE. Обе записи закрыты
13 декабря в разделе Engine F2 ниже. Полная архитектурная приёмка Pack/DAG — OPEN вне этого среза:
широкие исторические планы pin/bake прочитаны частично и PASS им не присвоен.
Production Pack nodes, public lifecycle binding, batch JSON, Source materialized
read, all-read policy, generator/Physics не проверялись и этим долгом не закрываются.

## DAG-TYPING-ERROR-01 — потеря owning error type в payload helper (P2, CLOSED, 2026-12-13)

Независимая приёмка PASS, см. Engine F2 ниже. Далее описано исходное состояние 2026-12-12.

**Классификация и владелец.** Подтверждённый existing дефект статического контракта
Engine invocation transport. Нарушено требование [единого checklist, типизация всей
цепочки](../.cursor/rules/review-checklist.mdc): generic-связь ожидаемого типа с
результатом должна сохраняться в helper и return type. Pack и UUID validator не
владеют устранением этого разрыва. Runtime-потеря содержимого ошибки не доказана.

**Причина и actual trace.** [InvocationCoordinator.payload](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py:75)
принимает `expected: type[BaseModel]` и возвращает `BaseModel`. Зарегистрированный
конкретный тип ошибки из `error_types` на этой границе статически стирается:

```text
registered error_types: tuple[type[E], ...], E: NodeError
  → payload(..., expected=registered_error_type) → BaseModel
  → event: CallFailure[E: NodeError] → ReturnedCall
  → либо workflow identity-required branch: catalog.close_error(..., error, contract)
```

В live-ветке helper проверяет wire, expected class и attempt/revision/step; JSON-ветка
вызывает `expected.model_validate_json`. Наличие runtime admission не восстанавливает
потерянную связь статических типов и не разрешает закрыть долг cast/ignore/Any.

**Сценарии и последствия.** При возврате declared child error метод
[event](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py:325)
передаёт BaseModel в CallFailure, bound которого требует NodeError. Затем Unknown
попадает в result и аргумент ReturnedCall. В identity-required workflow ветка
[dagExecutor](../backend/app/application/engine/runtime/dag/dagExecutor.py:353)
получает BaseModel из helper; объединение с JSON-веткой имеет тип BaseModel | NodeError
и не удовлетворяет `catalog.close_error`. Это блокирует полный typing gate и
доказательство сохранения error type; ошибка исполнения этих веток не воспроизведена.
UUID echo-тест с Never error не покрывает declared-error transport.

| Actual location | Точная диагностика Pyright |
|---|---|
| invocationCoordinator.py:325:38 | reportArgumentType: BaseModel не совместим с E@CallFailure, bound NodeError |
| invocationCoordinator.py:325:17 | reportUnknownVariableType: result имеет частично неизвестный тип CallFailure[Unknown] |
| invocationCoordinator.py:328:65 | reportUnknownArgumentType: аргумент result для ReturnedCall содержит CallFailure[Unknown] |
| dagExecutor.py:357:65 | reportArgumentType: BaseModel \| NodeError не совместим с E@close_error, bound NodeError |

**Граница допустимого будущего исправления.** Требуется сохранить связь concrete
expected model → result в обеих ветках helper и до consumers, сохранив existing
registry, live identity guards, JSON validation, error carriers и CALL correlation.
Порядок реализации определён ниже в разделе «Engine F2». Нельзя заменить
owning error строкой/словарём, ослабить bound или скрыть ошибки анализатора.

**Критерии закрытия.** (1) Positive static assertions на concrete error/input/output
для helper и consumers; (2) negative typing на чужой error с проверкой ожидаемых
строк/правил diagnostics; (3) отсутствие четырёх diagnostics выше без подавлений;
(4) адресный declared-error CALL/restore и live identity-required error path с
сохранением типа, payload, correlation и отказом на foreign/stale identity;
(5) existing transport/stop regressions и независимое ревью. Общий Pyright gate
не объявлять зелёным, пока не разрешена и DAG-TYPING-LIVE-01.

## DAG-TYPING-LIVE-01 — possibly-unbound live в cleanup (CLOSED, 2026-12-13)

Независимая приёмка PASS, см. Engine F2 ниже. Далее описано исходное состояние 2026-12-12.

**Классификация.** Подтверждена диагностика анализатора, runtime-баг НЕ подтверждён;
приоритет runtime-дефекта не назначен. Владелец — Engine, метод
[DAGExecutor._run_workflow_phase](../backend/app/application/engine/runtime/dag/dagExecutor.py:270).
Источник требования — пункты «типизация всей цепочки», «поведение и эксплуатация»
единого checklist; finally должен безопасно завершать owning lifecycle.

**Actual код и evidence.** `live: list[tuple[InvocationCoordinator, Claim]] = []`
на строке 286 — первая инструкция внутри try. Finally на строке 366 читает
`if live`, затем clear_live/release и end_phase. Pyright выдаёт ровно:
`dagExecutor.py:366:16 — reportPossiblyUnboundVariable: "live" is possibly unbound`.
Она воспроизводится общей командой выше; это пятая диагностика, независимая от
четырёх diagnostics о payload error type. Обычный путь до присваивания с await
или отдельным вызываемым helper внутри try не найден; поэтому нельзя утверждать,
что нормальная отмена или ошибка store обязательно приводит к UnboundLocalError.

**Риск, требующий проверки.** Если cleanup реально достижим без binding live,
чтение local переменной может замаскировать исходное исключение и прервать
последующий end_phase. Это условный сценарий, не воспроизведённое последствие.
Возможное ограничение анализа annotated assignment в try также остаётся гипотезой.

**Критерии закрытия.** Установить точную причину diagnostics: предъявить достижимый
runtime reproducer либо обоснование ограничения анализатора на минимальном примере.
При разрешённой коррекции обеспечить определённость cleanup state на всех входах
в finally, сохранив порядок ownership/release/end_phase и исходные исключения;
проверить адресные exception/cancellation paths. Устранить диагностику без
ignore/cast/Any и повторить общий typing gate. До расследования не записывать
runtime FAIL и не объявлять hypothetical утечку claim доказанной.

## Engine F2 — план исправления DAG-TYPING-ERROR-01 и DAG-TYPING-LIVE-01

**2026-12-13 · CLOSED · независимая приёмка PASS.** [Исполнитель](codex://threads/01a26be2-ce9d-75d0-bf2d-1792a13b5c5e)
сохранил тип результата в [payload](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py:75)
и перенёс инициализацию [live](../backend/app/application/engine/runtime/dag/dagExecutor.py:285)
перед try. [Независимый ревьюер](codex://threads/01a26b39-e548-78b0-a942-c1fbb2069e5c)
подтвердил обе правки и закрыл P3 в [test_types.py](../backend/tests/dag_typing/integration/test_types.py:28).
Обработка результата внутри subTest сохраняет исходную ошибку при сбое подготовки
или запуска проверки. Открытых замечаний по F2 нет.

Ревьюер проверил шесть сценариев отказа, три теста типизации и 50 runtime-тестов.
Координатор повторил команду Pyright из п. 3 и получил 0 ошибок, 0 предупреждений,
0 информационных сообщений. Приёмка ограничена Engine F2.

Исходный план от 2026-12-12 выполнен.

1. В `InvocationCoordinator.payload[T: BaseModel](..., expected: type[T]) -> T`
   сохранить связь ожидаемой модели с результатом для live и JSON. Сохранить
   проверки типа, wire, attempt, revision и step. Проверить передачу declared
   error через `event → CallFailure → ReturnedCall` и `catalog.close_error`.
2. В `DAGExecutor._run_workflow_phase` проверить причину пятой диагностики
   на минимальном примере. Перенести инициализацию `live` сразу после
   `begin_phase`, перед `try`. Сохранить порядок clear_live, release и
   end_phase, передачу исключений и отмены. Runtime-сбой пока не воспроизведён.
3. Расширить существующие проверки типизации и invocation только для критериев
   двух записей выше. Включить восстановление declared error из checkpoint,
   сохранение идентичности live error и отказ на чужую или устаревшую identity.
   Проверить cleanup при исключении и отмене. Из корня выполнить
   `node node_modules/pyright/index.js -p backend/tests/dag_typing/typing/pyrightconfig.json`.
   Требуются ноль диагностик основного запуска и точные ожидаемые ошибки
   отрицательных примеров в отдельной проверке.

Границы правки runtime — только два указанных метода. Сохранить формат
checkpoint, контракты нод, существующие модели ошибок и правила CALL.
Исключены подавления диагностик, обходы через Any или cast, изменения
Pack, Source, UUID и конфигурации анализатора.

## DAG-SNAPSHOT-01 — публичная цепочка apply (OPEN, 2026-12-06)

Зафиксировано по поручению пользователя отдельно от ближайшей миграции generic bounds.
Это реестр архитектурных контрактных разрывов, не разрешение реализации новых API.
Координатор: Between domain operations, 01a218a4-bfc5-7012-b18b-8ed986cc786d.
Owning источник: [Snapshot.apply и порядок проверок](tz_world_snapshot.md#snapshotapply-результаты-и-порядок-проверок).
Порядок работ: [основной план нод](../.cursor/plans/dag-write-nodes-implementation.md).

Actual trace: apply-нода вызывает IWorldSnapshotApply.apply; WorldSnapshotService
содержит внутренние этапы, но публичный apply и application composition caller
не найдены. Тесты соединяют этапы самостоятельно. Component PASS не закрывает
публичную цепочку и не разрешает перенос транзакционной оркестрации в DAG.

| ID / статус | Незакрытый контракт | Владельцы и граница ответственности | Критерий закрытия |
|---|---|---|---|
| DAG-SNAPSHOT-01A / IMPLEMENTED, приёмка реализации OPEN | Контракт принят 2026-12-07; read_operation_held(scope, lease) реализован в IArtifactHolders/SqliteArtifactHolders, существующий Snapshot helper подключён. Только staged CLOSED/APPLYING | Artifacts владеет holds/read admission; Snapshot потребляет exact refs при handoff; DAG не читает storage | Локальный trace append → held lookup → closure intersection → handoff проверен; 62 runtime tests PASS и typing PASS, без объявления full apply. Контракт, границы и evidence: [scoped-held plan](../.cursor/plans/artifacts-scoped-held-refs-contract.md). Независимое ревью и пользовательская приёмка реализации остаются OPEN |
| DAG-SNAPSHOT-01B / OPEN | Section source binding и metadata текущей попытки: proposed SectionSourceRequest/Binding/resolver не реализованы | Snapshot владеет attempt context и source binding; владельцы источников — своим internal read port. AcceptedStateReader не является автоматически заменой полного binding | Приняты operands и source-required policy для конкретного сценария; exact reads в том же scope до validate, reuse metadata, полный refusal/fault trace. Не переносить политику Time на Lifecycle |
| DAG-SNAPSHOT-01C / OPEN | Expected heads/gameplay/pack/timeline/turn guard и назначение snapshot refs не соединены в публичный apply | Snapshot владеет порядком и проверкой контекста; existing storage ports — authoritative reads/CAS | Exact constructor/composition зависимости, согласованный порядок и отказы до handlers, корректные branch/turn правила и assigned refs. Foreign timeline сам по себе не доказывает допустимую ветку |
| DAG-SNAPSHOT-01D / OPEN | Извлечение/проверка artifact refs и защита holds до publication transaction | Snapshot задаёт operands из принятого запроса; Artifacts владеет integrity/format/admission/holds | Полный producer → owning verification → protected refs → consumer trace и negatives. catalog.read/is_sealed/is_held по отдельности не доказывают integrity и формат |

Общий gate закрытия: exact contracts и class responsibilities приняты через
координатора и пользователя; реализован existing public apply с transaction owner,
expected/source checks, validate, pinned bases, apply/C2, metadata/handoff, CAS,
terminal и confirmed commit в порядке ТЗ. Replay предшествует target reads;
refusal persistence только после confirmed rollback; unknown не превращается в retry.
Нельзя закрыть долг заглушкой, пустым source binding, чтением latest вместо exact,
прямым вызовом публичных Source/Pack/Cache pipelines или новым Engine механизмом.

## Ближайший отдельный пакет — только current-result bounds

Пользователь поручил продолжить без расширения scope. Миграция существующих
generic declarations R/T: SnapshotApplyResult → SnapshotApplyResult[BaseModel]
не закрывает DAG-SNAPSHOT-01A–D и не включает реализацию apply.
Inventory: WorldSnapshotService; PublicationResultBinding, IOperationStore,
OperationLedger; IArtifactLeases, OperationRecord, PublicationTerminal,
PublicationBusy, OperationClaim; StoredTerminalCodec, SqlitePublicationEvidence,
SqliteOperationStore, SqliteArtifactLeases, SqliteStageAttemptStore.
Сохранить exact concrete T, default результата, поля, методы, nominal guards,
wire IDs и transaction semantics. Проверить positive/negative typing,
concrete schema/JSON, binding и terminal persistence/replay.
OUT: новые public ports из таблицы, новые ноды/workflows, Source/Pack/Cache
реализация, Stage2/recovery, Engine transport/lifecycle, activation/N5.

## DAG-TX-VALUES-01

**CLOSED · P1 · Engine. Подмена исхода CALL без терминального POJO.** [План исправления TX-VALUES](../.cursor/plans/dag-engine-value-preservation.md#план-исправления-tx-values) · [обсуждение и повторное ревью](codex://threads/01a293a7-5700-7842-8d8a-6ca8805f56b6).

По [ТЗ Engine §6.1](tz_engine_node_context.md#L103) родитель получает результат после завершения всей группы. [Защита 2C](../.cursor/plans/dag-engine-value-preservation.md#L7) сохраняет конкретный вариант результата. До исправления при пустом `terminal` координатор выбирал вариант по текущему статусу ребёнка без сверки с исходным завершением.

На локальном checkpoint с прежним свидетельством воспроизведены две подмены. При `CANCELLED → FAILED` родитель получил `CallRuntimeFailure` вместо `CallCancelled`, и [Group.resume](../backend/tests/dag_typing/invocations/test_world_calls.py#L162) завершился ошибкой вместо `joined`. При `RUNNING → CANCELLED` родитель вышел из ожидания до завершения ребёнка. Пробы не затрагивали БД.

**Критерий закрытия.** Обе подмены и изменение адреса диагностируемой попытки отклоняются до допуска родителя к исполнению. Подлинные отмена и техническая ошибка сохраняют свой вариант при передаче и восстановлении.

**Проверено локально · независимое ревью PASS.** [ProtectedValues](../backend/app/application/engine/runtime/invocations/protectedValues.py#L196) сохраняет свидетельство в том же терминальном слоте при отмене и технической ошибке, включая сбой зависимости. [Восстановление](../backend/app/application/engine/runtime/invocations/protectedValues.py#L145), [готовность и выдача результата](../backend/app/application/engine/runtime/invocations/calls/returns.py#L28) проверяют привязку. [Регрессии](../backend/tests/dag_typing/invocations/test_protected_transitions.py#L39) охватывают подмену статуса, попытки и ревизии.

## DAG-TX-VALUES-02

**CLOSED · Engine. Замена живого состояния при повторном dispatch.** [План исправления TX-VALUES](../.cursor/plans/dag-engine-value-preservation.md#план-исправления-tx-values) · [обсуждение и повторное ревью](codex://threads/01a293a7-5700-7842-8d8a-6ca8805f56b6).

При `identity_required=True` два прямых вызова [accept](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L269) для одного шага с равными, но разными экземплярами состояния группы оставляли первые входы детей. Координатор менял ссылку на `continuation`, и `resume` получал второй экземпляр. Повтор через штатный планировщик не установлен.

**Критерий закрытия.** Повтор принятого dispatch сохраняет первый экземпляр состояния и входов детей до конца живой передачи. Это вывод из [правила повторного dispatch](../.cursor/plans/dag-invocations-bake-admission.md#L32) и [различия живой передачи и восстановления](../.cursor/plans/dag-engine-value-preservation.md#L30). Сохранение Python-идентичности после перезапуска не требуется.

**Проверено локально · независимое ревью PASS.** [Повтор группы](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L88) проходит сверку и завершается без перезаписи состояния или входов. [Регрессии](../backend/tests/dag_typing/invocations/test_protected_transitions.py#L118) проверяют отклонение чужой ревизии, неизменность checkpoint при конфликте и передачу первого экземпляра в `resume`.
