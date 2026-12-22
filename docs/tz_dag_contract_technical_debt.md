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

<details>
<summary>Закрыто · DAG-TYPING-ERROR-01 и DAG-TYPING-LIVE-01, приёмка Engine F2</summary>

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

</details>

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

<details>
<summary>Закрыто · DAG-TX-VALUES-01 и DAG-TX-VALUES-02</summary>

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

</details>

## Итоги последнего ревью TX-VALUES

**FAIL · Engine · повторное ревью [среза 2C](../.cursor/plans/dag-engine-value-preservation.md#план-исправления-tx-values) поверх `3982274f`.** Открыты девять функциональных дефектов и отдельные архитектурные замечания. Ниже приведены актуальные статусы и результаты последней проверки. Исходные воспроизведения сохранены для истории. Приёмка G0, физический режим B и атомарное хранение свидетельств вне проверки.

| Группа | CLOSED | OPEN |
|---|---|---|
| 01–16 | 01–02, 04–13, 15–16 | 03 → [18](#dag-tx-values-18), 14 → [22](#dag-tx-values-22) |
| [Ответственность классов и методов](#dag-tx-values-srp) | SRP-01–06 | SRP-07–11 |
| 17–26 | 17, 19–21, 23–24, 26 | P1 · [18](#dag-tx-values-18), [25](#dag-tx-values-25). P2 · [22](#dag-tx-values-22) |
| Новые записи | — | P1 · [27](#dag-tx-values-27), [29](#dag-tx-values-29), [30](#dag-tx-values-30), [31](#dag-tx-values-31), [32](#dag-tx-values-32). P2 · [28](#dag-tx-values-28) |

Стрелка связывает открытый критерий с новым воспроизведением. При подсчёте дефектов каждую такую пару учитывать один раз. Новая запись означает первое документирование сценария. Происхождение дефекта отмечено отдельно.

**Повторная проверка.** Из backend через `python -B -m unittest` запущено 280 методов в invocations, execution, integration.test_types и [примерах A–D](../.cursor/rules/review-checklist.mdc). Прошли 278, включая [положительный Pyright и точную сверку 82 диагностик](../backend/tests/dag_typing/integration/test_types.py#L60). Два метода проверки типизации не смогли создать временные каталоги в корне проекта (WinError 5, три ошибки с учётом подслучаев). Дополнительные пробы выполнены в памяти через Engine.

**Независимая архитектурная проверка.** В адресных запусках из backend через `.venv/Scripts/python.exe -B -m unittest` прошли 103 проверки (пять модулей invocations.calls, сверка диагностик DAG Pyright и примеры A–D). Дополнительно прошли 16 тестов [ожиданий](../backend/tests/dag_typing/invocations/test_input_wait.py#L64) и [stop intent](../backend/tests/dag_typing/invocations/test_execution_stop_intent.py#L85). Наборы пересекаются с предыдущим прогоном. Записи 29–32 основаны на отдельных пробах в памяти. Исходные критерии SRP-02 для RETURN и SRP-03 для разбора wire выполнены. Остаточные проблемы WAIT и формирования ответов учтены в [31](#dag-tx-values-31) и [SRP-10](#dag-tx-values-srp).

**Предыдущее ревью.** [Архитектурная проверка](codex://threads/01a2991a-bcb9-7691-9506-11be25656aec) и [функциональная проверка](codex://threads/01a2991a-9b48-7ba1-bd31-cdad7b2fe357) до исправлений дали следующие результаты.

**Архитектурное ревью.** В адресном прогоне `python -B -m unittest` из backend прошли 175 тестов, включая [примеры A–D](../.cursor/rules/review-checklist.mdc), положительный набор Pyright и [точную сверку 81 ожидаемой диагностики](../backend/tests/dag_typing/integration/test_types.py#L60). В расширенном прогоне из 269 тестов упали `test_second_readiness_check` и `test_slow_effect_retains_one_second_lease`. В прогоне из 251 теста упал `test_slow_effect_retains_lease`. Все три прошли при отдельном повторе. Устойчивость расширенного прогона OPEN. Связь таймаута и потери lease с изменениями TX-VALUES не установлена.

**Функциональное ревью.** Из backend через `.venv/Scripts/python.exe -B -m unittest` выполнено 234 теста. Прошли 117 проверок исполнения, 67 проверок контрактов и типизации, включая примеры A–D и точную сверку 81 диагностики Pyright, и 49 из 50 проверок восстановления и взаимодействия. [Тест секундной аренды SQLite](../backend/tests/dag_typing/invocations/test_world_calls.py#L1103) завершился с `OwnershipConflict: lease`, при отдельном повторе прошёл. Причина нестабильности остаётся открытой. Наборы двух ревью пересекаются.

## DAG-TX-VALUES-03

**OPEN · P1 · Engine. Обычный resume получает результаты незавершённой группы.**

**Последнее ревью.** Ранние READY/RUNNING при наличии незавершённых детей отклоняются. В обычном режиме потеря записи ребёнка уменьшает проверяемый состав группы и допускает преждевременный resume. Остаётся [18](#dag-tx-values-18).

Записи 03–08 основаны на независимом ревью рабочего дерева относительно `75d0bf46`. Пробы выполнены в памяти. Регрессия выявлена в 05, остальные дефекты существовали до правок. Записи 01–02 остаются закрытыми в ранее проверенных границах. Физический режим B, атомарное хранение свидетельств и общая приёмка G0 в этот срез не входят.

По [ТЗ Engine §6.1](tz_engine_node_context.md#L103) родитель получает результаты после завершения всей группы. В checkpoint [Group](../backend/tests/dag_typing/invocations/test_world_calls.py#L155) с тремя запущенными детьми перевели родителя в `READY` и увеличили `step_index` на один. Без `ProtectedValues` [decode](../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L85) пропустил такое состояние. При одном worker [event](../backend/app/application/engine/runtime/invocations/calls/returns.py#L66) выдал три `CallRuntimeFailure`. Тестовый обработчик `resume` вернул `Complete`, и в checkpoint остались родитель `SUCCEEDED` и три ребёнка `READY`.

**Критерий закрытия.** Для родителя в `READY` и `RUNNING` восстановление отклоняет преждевременный переход через `RestoreFailure` до вызова `resume`. Проверить обычный и [защищённый](../backend/app/application/engine/runtime/invocations/protectedValues.py#L172) пути, а также успешное возобновление после последнего настоящего RETURN.

## DAG-TX-VALUES-04

**CLOSED · P1 · Engine. Проверка лимита при восстановлении зависит от стадии исполнения.**

**Последнее ревью.** [Проверки восстановления](../backend/tests/dag_typing/invocations/calls/test_admission.py#L85) подтверждают отказ по лимиту до квитанции, lifecycle, записи и предметных эффектов на прямом и активном маршрутах.

Проверка [лимита числа invocation](../.cursor/plans/dag-invocations-bake-admission.md#L49) для уже выделенных записей выполняется при [создании координатора](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L52). [ActiveCheckpoint.resume](../backend/app/application/engine/runtime/invocations/recovery/activeCheckpoint.py#L42) может передать управление в [PassExecution.run](../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py#L55) до этой проверки.

В `MemoryExecutionStore` сохранили четыре записи группы и возобновили исполнение на новом Engine с `invocation_limit=3`. В `WAITING_CALLS` до отказа revision выросла с 3 до 4. На стадии `EFFECTS` [apply_effects](../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py#L125) вызван один раз, revision выросла с 15 до 18, возвращён успех. Отдельно при [прямом run_invocation](../backend/app/application/engine/runtime/dag/dagExecutor.py#L109) для завершённого графа `validate_restored` вызван один раз до отказа по лимиту.

**Критерий закрытия.** При превышении лимита отклонять рабочее восстановление до вызова lifecycle, изменения checkpoint и предметных эффектов. На обеих стадиях и прямом входе проверить неизменность blob и revision, отсутствие вызовов при лимите 3 и штатный проход при лимите 4. Сохранить отдельные правила повторной выдачи готового ответа.

## DAG-TX-VALUES-05

**CLOSED · P2 · Engine. Регрессия агрегации ошибок ключа, состояния и входа CALL.**

**Последнее ревью.** [Неполный запрос](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L181) и [неполная группа](#dag-tx-values-20) сохраняют независимые диагностики и индексы до записи.

**До исправления · FAIL частично.** [Проверка группы](../backend/app/application/engine/contracts/invocation/nodeStep.py#L75) и [admit_call](../backend/app/application/engine/runtime/validation/transactionStepIssue.py#L66) сохраняют `RequestIndex` и ошибки состояния и входов при пустом или повторном ключе. Остался случай неполного экземпляра. У первого `CallRequest` удалили поле `key`, второму передали неверный вход, группе — неверное состояние. В обоих режимах чтение `request.key` выбросило `AttributeError`. Диагностики STATE и INPUT потеряны, checkpoint не изменился.

**Дополнение к приёмке.** Проверить наличие обязательных полей до обращения к ним. На неполном запросе сохранить адрес элемента 0, ошибку состояния группы и ошибку входа элемента 1 в принятом канале. Пропускать только зависимые проверки. Подтвердить отсутствие кодирования и публикации при отказе. [Существующие проверки группы](../backend/tests/dag_typing/invocations/calls/test_admission.py#L210).

В [submit](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L86) отказ [validate_requests](../backend/app/application/engine/contracts/invocation/nodeStep.py#L68) прерывает проверку до [admit_call](../backend/app/application/engine/runtime/invocations/protectedValues.py#L133). В защищённый `finish` передали подкласс `Call` с пропущенным `__post_init__`, объявленной целью `COUNT`, входом `Text` вместо точного `Payload` и неполным `PipelineState`. С ключом `count` получены `STATE/schema_mismatch` и `INPUT/schema_mismatch`. С пустым ключом осталась только ошибка Pydantic `string_too_short`. Дети в обоих случаях не опубликованы.

**Критерий закрытия.** По [правилу агрегации](../.agents/skills/implement-plan/SKILL.md#агрегация-ошибок-валидации) сохранить ошибку ключа и обе независимые типизированные диагностики в стабильном порядке. Проверить коды, адреса и отсутствие публикации для одиночного CALL и группы, включая ошибки разных запросов.

## DAG-TX-VALUES-06

**CLOSED · P2 · Engine. Прямой accept пропускает обязательные переходы попытки.**

**Последнее ревью.** [Проверка попытки](../backend/tests/dag_typing/invocations/calls/test_admission.py#L275) исключает первый CALL без запуска и Complete при WAITING_CALLS. Точный повтор допустим.

В обоих режимах [accept](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L279) сразу после `create` без `begin` опубликовал [группу](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L95). Родитель перешёл в `WAITING_CALLS` с `attempt_counter=0`, три ребёнка доступны через `ready()`, восстановление прошло успешно. В отдельной пробе после штатного dispatch прямой `accept(Complete(...))` завершил ожидающего родителя. Обычный граф восстановился, защищённый обнаружил противоречие лишь после изменения записи. Штатный scheduler вызывает `finish`.

**Критерий закрытия.** Соблюдать [переходы попытки и правила повтора](../.cursor/plans/dag-invocations-bake-admission.md#L30). Оба недопустимых исхода отклонять до изменения графа, свидетельств и живых ссылок. Сохранить идемпотентность повтора уже принятого dispatch.

## DAG-TX-VALUES-07

**CLOSED · P1 · Engine. Отделённая запись позволяет получить живой объект из соседнего PlanInstance.** Первоначальная оценка прямого доступа к слоту была P2.

**Последнее ревью.** [Проверки слота](../backend/tests/dag_typing/invocations/calls/test_admission.py#L295) и [представления зависимостей](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L64) отклоняют копию потребителя и чужую привязку до чтения. Подлинные потребители получают собственные ссылки и адреса DependencyRead.

**Повторная сверка · остаток P1 · чтение из соседнего PlanInstance.** [InvocationSlots](../backend/app/application/engine/runtime/invocations/calls/slots.py#L37) отклоняет отделённую запись при прямой записи и чтении живой ссылки. Однако [InvocationCoordinator.view](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L320) передаёт непроверенного потребителя в [dependencies.view](../backend/app/application/engine/runtime/dag/workflow/dependencies.py#L56). Проверка слота подтверждает только выбранного производителя.

На `Group` с тремя ромбами зависимостей при `identity_required=True` копии `call-1/merge` передали `dependency_bindings` от `call-6/merge` того же execution. При `graph.owns(copy) == False` вызов `view(copy).require(...)` вернул живой объект `call-6/left` по `is`. Воспроизведено прямым вызовом с ProtectedValues и без него. Достижимость через штатный scheduler не установлена.

**Дополнение к приёмке.** До построения представления проверить принадлежность потребителя и [локальность его зависимостей](../.cursor/plans/dag-invocations-bake-admission.md#L34). Отклонить отделённую запись и межэкземплярную привязку до выдачи объекта. Для подлинных соседей проверить раздельные identity, ссылки и DependencyRead. Сохранить [публикацию после повторного decode](../backend/app/application/engine/runtime/dag/workflow/phase.py#L41) при отключённой идентичности.

После `begin(root)` вызов [encode_slot](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L86) с `root.model_copy()` и `Text(text="foreign")` записал [свидетельство TERMINAL](../backend/app/application/engine/runtime/invocations/protectedValues.py#L239). Настоящий `finish` с `Text(text="correct")` получил `conflicting protected replay`, затем `ready()` получил `missing protected slot`. В отдельной пробе без защиты при `identity_required=True` [payload](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L99) через [LivePayloads.require](../backend/app/application/engine/runtime/invocations/calls/livePayloads.py#L53) вернул исходный объект по копии записи с чужим `execution_id`. Воспроизведено прямыми вызовами координатора. Путь через штатный scheduler не установлен.

**Критерий закрытия.** Проверить [принадлежность и адрес производителя](../.cursor/plans/dag-engine-value-preservation.md#L34) до изменения свидетельств и выдачи живой ссылки. После отклонения чужой записи настоящая попытка завершается с исходными данными. Сохранить штатную проверку временных копий при подготовке группы и записи объявленной ошибки.

## DAG-TX-VALUES-08

**CLOSED · P3 · Engine. Нехватка мест для корня и зависимостей делает ProtectedValues непригодным для повтора.**

**Последнее ревью.** [Повтор создания](../backend/tests/dag_typing/invocations/calls/test_admission.py#L322) с тем же свидетельством успешен при лимите 5 после отказа при 4. Второй принятый старт запрещён.

В [create](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L66) вызов [ProtectedValues.start](../backend/app/application/engine/runtime/invocations/protectedValues.py#L112) предшествует [выделению замыкания зависимостей](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L33). Для `Transform` с ромбом зависимостей нужны пять записей. При лимите 4 создание завершилось ошибкой `invocation limit exceeded`. Повтор с тем же объектом свидетельств и лимитом 5 получил `protected values require a fresh execution`, хотя первое исполнение не было опубликовано.

**Критерий закрытия.** После отказа из-за недостаточной вместимости повторное создание с тем же объектом свидетельств и точным лимитом проходит успешно. Проверить пять уникальных записей, отсутствие следов частичной регистрации и сохранение запрета повторного старта уже принятого исполнения.

## DAG-TX-VALUES-09

**CLOSED · P1 · Engine. Владелец переходов при join и отказе зависимости.** [Правило единственного writer](../.cursor/plans/dag-invocations-bake-admission.md#L55) · [границы оркестратора](../.cursor/rules/class-size-limit.mdc).

**Последнее ревью.** [ready](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L288) применяет решение join через общий `_open_attempt`. [Два прохода и восстановление](../backend/tests/dag_typing/invocations/calls/test_pass.py#L31) подтверждают новую попытку и ревизию при сохранении истории. Повтор ready не меняет адрес. Состав группы проверяется отдельно в [03](#dag-tx-values-03).

**Повторная сверка · FAIL частично.** [join.pending](../backend/app/application/engine/runtime/invocations/calls/join.py#L41) определяет готовность и причину отказа. [Координатор](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L295) применяет переход с переносом ссылок. [prerequisite_diagnostic](../backend/app/application/engine/runtime/invocations/calls/returns.py#L23) принимает время и уровень из плана. [Проверка первого прохода](../backend/tests/dag_typing/invocations/calls/test_admission.py#L338) подтверждает однократный переход, сброс счётчика шага, уровень, время и исходные объекты.

**Остаток P1 · прежний дефект адреса попытки.** Через `DAGEngine.run` выполнили два прохода `source → left` с `skip_on_replan=False` у обеих нод. В проходе 0 обе успешны. В проходе 1 при revision 2 производитель отказал. Диагностики SUCCESS и FAILED у `left` получили одинаковые `root/left`, attempt 1 и revision 1. [ready](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L308) увеличивает только нулевой счётчик и сохраняет старую ревизию. В отдельной пробе оба режима приняли такой checkpoint при восстановлении.

**Дополнение к приёмке.** Для запуска и технического завершения без запуска согласованно назначать [адрес попытки](tz_engine_node_context.md#L93). Проверить новый ключ результата и активную ревизию отказа, неизменность прежнего успеха в истории, совпадение identity записи, диагностики и восстановленного результата. Исключить повторное увеличение попытки при повторе `ready()`.

[Архитектурное ревью](codex://threads/01a2991a-bcb9-7691-9506-11be25656aec) по [запросу Engine](codex://threads/01a293a7-5700-7842-8d8a-6ca8805f56b6) подтвердило [03](#dag-tx-values-03) на одиночном CALL, [04](#dag-tx-values-04) на прямом входе до отказа по лимиту, [06](#dag-tx-values-06) при первом dispatch и [07](#dag-tx-values-07) на двух execution с одинаковыми локальными адресами и wire. Для 07 проверить также [повторное декодирование в workflow](../backend/app/application/engine/runtime/dag/dagExecutor.py#L303) при отключённой идентичности. Записи 09–10 фиксируют отдельные нарушения границ ответственности в том же рабочем дереве.

[returns.ready](../backend/app/application/engine/runtime/invocations/calls/returns.py#L27) ищет готовые записи, распространяет отказы зависимостей, меняет шаг, попытку и статус, переносит живые ссылки и создаёт диагностику по системным часам. В текущем изменении сюда перенесён переход из `InvocationCoordinator._advance`. Правила изменения адреса теперь разделены с [begin](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L198).

**Критерий закрытия.** Обход графа определяет готовность и причину отказа. Координатор владеет применением перехода вместе с переносом живых ссылок. Формирование диагностики отделено от обхода и использует переданный источник времени. Проверить однократное продвижение шага, сброс `step_attempts`, адрес технической ошибки при отказе зависимости, уровень диагностики и сохранение исходных входов по `is`. Общий инвариант завершения группы CALL из [03](#dag-tx-values-03) проверяется независимо от наличия свидетельств. ProtectedValues подтверждает исходные адреса и варианты RETURN.

**Смежный прежний долг.** [next_pass](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L158) совмещает расчёт транзитивной инвалидации со сбросом записей. [DAGExecutor._run_workflow_phase](../backend/app/application/engine/runtime/dag/dagExecutor.py#L280) совмещает запуск workflow с восстановлением попыток каталога, преобразованием статусов и публикацией O/E. При разделении этих обязанностей проверить неизменность состава повторно используемых результатов, идентичности попыток и порядка публикации.

## DAG-TX-VALUES-10

**CLOSED · P1 · Engine. Допуск и публикация CALL распределены между dispatch и координатором.** [Порядок переходов и фиксации](../.cursor/plans/dag-invocations-bake-admission.md#L53).

**Последнее ревью.** [Подготовка и проверка повтора](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L85) отделены от [публикации](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L232). [Матрица CALL и группы](../backend/tests/dag_typing/invocations/calls/test_admission.py#L366) прошла с защитой и без неё при обеих политиках идентичности. Блокер [15](#dag-tx-values-15) снят.

[submit](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L77) проверяет декларации и повтор, копирует координатор с общим LivePayloads, вызывает [record_effect](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L269) с `retain=False`, вручную переносит семь полей родителя и публикует ссылки. В текущем изменении эта схема распространена на обычный режим. Проверенные отказы посередине группы сохраняют исходный граф.

Связанные проверки допуска приведены в [06](#dag-tx-values-06) и [05](#dag-tx-values-05). На группе с обходом проверок конструктора, неверным состоянием и двумя неверными входами [admit_call](../backend/app/application/engine/runtime/invocations/protectedValues.py#L133) вернул три TransactionStepIssue в порядке STATE, INPUT, INPUT. Два отказа INPUT не различают запросы. При дополнительном пустом ключе новая проверка [validate_requests](../backend/app/application/engine/contracts/invocation/nodeStep.py#L68) в [submit](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L86) оставила только первую ValidationError. В обоих случаях checkpoint не изменился. При проверке группы различать отказы по типизированному адресу запроса даже при пустом или повторном ключе.

**Критерий закрытия.** Первый dispatch возможен только из действующей попытки. Повтор принятой группы при WAITING_CALLS сохраняет исходные ссылки. Подготовка группы и проверка повтора отделены от единого применения эффекта координатором. При отказе на любом запросе неизменны родитель, дети, диагностика, чтения, свидетельства и живые ссылки. Проверить CALL и CallGroup в обоих режимах при обоих значениях `identity_required`.

## Повторная архитектурная сверка TX-VALUES

**Итог FAIL · Engine.** [Независимое ревью](codex://threads/01a2991a-bcb9-7691-9506-11be25656aec) рабочего дерева поверх `3982274f` охватывает [срез 2C](../.cursor/plans/dag-engine-value-preservation.md#план-исправления-tx-values). Пробы выполнены в памяти. Прошли 169 тестов, включая примеры A–D, проверку 81 ожидаемой диагностики Pyright и 24 теста Python-уровня. Это результат проверки на момент ревью. Статусы приёмки записей сохранены. G0, физический режим B и атомарное хранение свидетельств за пределами сверки.

| Запись | Локальный результат и граница повторной проверки |
|---|---|
| [03](#dag-tx-values-03) | PASS. [Общий барьер](../backend/app/application/engine/runtime/invocations/calls/join.py#L15) блокирует преждевременный READY/RUNNING и утрату continuation. [Тесты](../backend/tests/dag_typing/invocations/calls/test_admission.py#L53) проверяют отсутствие повторного старта и раннего resume. Сохранить законный join и принятый ввод. |
| [04](#dag-tx-values-04) | PASS по вместимости. [Прямой вход](../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L35), [активное восстановление](../backend/app/application/engine/runtime/invocations/recovery/activeCheckpoint.py#L41) и [ввод](../backend/app/application/engine/runtime/invocations/interaction/executionInteraction.py#L40) проверяют лимит до соответствующих эффектов. Несовместимая ревизия рассматривается в [14](#dag-tx-values-14). |
| [05](#dag-tx-values-05), [07](#dag-tx-values-07), [09](#dag-tx-values-09) | FAIL частично. В исходных записях приведены оставшиеся сценарии и дополнительные критерии. |
| [06](#dag-tx-values-06) | PASS. [Допуск шага](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L266) запрещает первый CALL без попытки и Complete в WAITING_CALLS. [Идемпотентный повтор сохранён](../backend/tests/dag_typing/invocations/calls/test_admission.py#L275). |
| [08](#dag-tx-values-08) | PASS. [Создание графа](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L59) публикует свидетельства после успешного выделения. [Проверен повтор с лимитом 5 после отказа при 4](../backend/tests/dag_typing/invocations/calls/test_admission.py#L322) и запрет второго принятого старта. |
| [10](#dag-tx-values-10) | PASS по публикации. [prepare и проверка повтора](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L84) отделены от [применения эффекта](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L236). [CALL и группа](../backend/tests/dag_typing/invocations/calls/test_admission.py#L366) проверены в обоих режимах с обеими политиками идентичности, включая отказ последнего запроса. |

**Смежный долг 09.** [next_pass](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L125) передаёт расчёт инвалидации [графу](../backend/app/dataModel/engine/dag/invocations/record.py#L173). [Проверены](../backend/tests/dag_typing/invocations/calls/test_pass.py#L25) отказ без частичного изменения прохода, повтор с точным лимитом, сохранение identity переиспользованных результатов и порядок зависимостей. Остался дефект адреса в 09. Вместо прежнего `_run_workflow_phase` [phase.run](../backend/app/application/engine/runtime/dag/workflow/phase.py#L25) связывает допуск, scheduler, зависимости и публикацию. [Приоритет отмены](../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py#L13) корректен для полученных исходов, [проверены обе перестановки при двух workers](../backend/tests/dag_typing/invocations/calls/test_pass.py#L138). Незавершённый набор исходов описан в 11.

## DAG-TX-VALUES-11

**CLOSED · P1 · Engine. При одном worker отказ зависимости оставляет независимого соседа без попытки.** [ТЗ Engine §§7.3, 8](tz_engine_node_context.md#L219).

**Последнее ревью.** [Независимый сосед](../backend/tests/dag_typing/invocations/calls/test_pass.py#L246) завершается после восстановления. [Барьер](#dag-tx-values-17) исключает запуск следующего уровня при остановке.

В одном уровне `left` завершался ошибкой, `right` — отменой, корень зависел от обоих. При двух workers запустились оба, решение CANCEL. При одном запустился только `left`. После распространения отказа на корень [has_pending_work](../backend/app/dataModel/engine/dag/invocations/record.py#L202) завершил [цикл scheduler](../backend/app/application/engine/runtime/dag/workflow/scheduler.py#L25). В checkpoint остались FAILED, READY с attempt 0 и FAILED соответственно. [Публикация](../backend/app/application/engine/runtime/dag/workflow/publication.py#L70) получила ValidationError при построении ExecutionIdentity для `right`. Прежнее условие остановки перенесено в модель графа. Новая ветка переиспользованного успешного корня этот случай не покрывает.

**Критерий закрытия.** Граф предоставляет состояния и зависимости. Scheduler определяет завершение обязательной работы, публикация получает согласованный набор попыток. При одном и двух workers в обеих перестановках выполнить независимого соседа, сохранить оба исхода и приоритет CANCEL, не запускать зависимый корень. Проверить также успешного соседа, восстановление между завершениями, отсутствие фиктивной попытки и повторных эффектов.

## DAG-TX-VALUES-12

**CLOSED · P2 · Engine. Новая проверка цели отвергает собственную зарегистрированную декларацию.** [Правило проверки цели](../.cursor/plans/dag-invocations-bake-admission.md#L49).

**Последнее ревью.** Прошли проверки [идентификаторов StrEnum](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L116) и [подкласса tuple](#dag-tx-values-21) при регистрации и вызове.

[CallTarget.__post_init__](../backend/app/application/engine/contracts/invocation/callTarget.py#L47) допускает `NodeId` из `StrEnum` и сохраняет исходный экземпляр. [TargetSignature.matches](../backend/app/application/engine/contracts/invocation/callTarget.py#L25) требует точный `str`. Для `COUNT` со значением перечисления `"count"` регистрация и компиляция прошли, `candidate.matches(candidate)` вернул False, `run_invocation` завершился с TARGET/undeclared_target.

**Критерий закрытия.** Согласовать представление идентификаторов при создании, регистрации, dispatch и RETURN. Любая допущенная декларация совпадает сама с собой. Проверить node_id, contract_id и version, эквивалентную цель и [отказ поддельной цели с переопределённым равенством](../backend/tests/dag_typing/invocations/calls/test_admission.py#L181).

## DAG-TX-VALUES-13

**CLOSED · P2 · Engine. Подмена ключа при выборе результата CALL.** [ТЗ Engine §6.1](tz_engine_node_context.md#L103).

**Последнее ревью.** [Проверка поиска](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L28) подтверждает нормализацию сохранённого и переданного ключей до сравнения. Переопределённое равенство не вызывается.

[CallResults.get](../backend/app/application/engine/contracts/invocation/resumeEvent.py#L46) сравнивает `entry.key == key` с участием переданного строкового подкласса. В группе с одной целью и разными исходами обычный `ok` вернул CallSuccess. Подкласс строки с `__eq__`, возвращающим True, для `ok` и для отсутствующего ключа вернул CallFailure первого элемента. Воспроизведено в обоих режимах. Дефект предшествует усилению проверки цели.

**Критерий закрытия.** Установить единые правила допуска и сопоставления CallKey без вызова предоставленного равенства. Проверить исходы по каждому ключу при перестановке группы, отказ для отсутствующего ключа и чужой цели, сохранение типизированного результата и адреса технической ошибки.

## DAG-TX-VALUES-14

**OPEN · P2 · Engine. Внешний lifecycle вызывается до завершения допуска маршрута.** Прежнее смешение обязанностей кодека и восстановления.

**Последнее ревью.** [Маршрут](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L44) и [чужая привязка](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L114) отклоняются до lifecycle. Повреждённое поле `domain_reads` проверяется позже. Остаётся [22](#dag-tx-values-22).

[CheckpointCodec.restore](../backend/app/application/engine/runtime/invocations/checkpointCodec.py#L35) разбирает данные и вызывает `validate_restored`. [admission.claimed](../backend/app/application/engine/runtime/dag/workflow/admission.py#L63) сверяет execution, revision, root и вход позднее. При повторном `run_invocation` с другой revision завершённой группы вызван один lifecycle, затем получен RestoreFailure. Checkpoint не изменился. Аналогичный порядок сверить в [ActiveCheckpoint.resume](../backend/app/application/engine/runtime/invocations/recovery/activeCheckpoint.py#L41).

**Критерий закрытия.** Владелец допуска проверяет совместимость рабочего маршрута до внешнего lifecycle. Кодек отвечает за разбор и проверку фактических данных. Проверить отсутствие вызовов при несовместимой привязке, неизменность записи, штатный вызов при совместимой и [отдельные пути завершения остановки и выдачи](../.cursor/plans/dag-transactional-python-node.md#414-остановка-и-выдача-ответа-без-рабочего-плана).

## Повторная функциональная проверка TX-VALUES

**Итог FAIL · Engine.** В рабочем дереве поверх `3982274f` прошли 188 тестов, включая примеры A–D. Отдельные пробы в памяти подтвердили шесть дефектов. Четыре дополняют открытые записи, ещё два описаны в [15](#dag-tx-values-15) и [16](#dag-tx-values-16). Границы проверки не включают G0, физический режим B и атомарное хранение свидетельств.

| Запись | Дополнительное воспроизведение |
|---|---|
| [05](#dag-tx-values-05) | В обоих режимах удаление `key` у **второго** запроса группы при неверном состоянии приводит к `AttributeError` в [чтении ключа](../backend/app/application/engine/contracts/invocation/nodeStep.py#L101). Проверить совместную выдачу STATE и ошибки запроса с индексом 1. |
| [09](#dag-tx-values-09) | При повторном выполнении обеих нод отказ `source` на ревизии 2 оставляет у `left` тот же `result_key`, что у прежнего успеха. [Переход без запуска](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L308) сохраняет попытку 1 и ревизию 1. Случай с переиспользованием `left` выделен в [16](#dag-tx-values-16). |
| [11](#dag-tx-values-11) | В [сценарии отказа и отмены](../backend/tests/dag_typing/invocations/calls/test_pass.py#L138) проверены обе перестановки. При двух workers получен CANCEL, при одном [публикация identity](../backend/app/application/engine/runtime/dag/workflow/publication.py#L71) завершается с `ValidationError` из-за попытки 0 у соседа в READY. |
| [12](#dag-tx-values-12) | Регрессия воспроизведена также для `version=ContractVersion(Version.V1)`, где `Version` — `StrEnum` со значением `"1"`. Компиляция проходит, [проверка версии](../backend/app/application/engine/contracts/invocation/callTarget.py#L30) отвергает ту же цель с `TARGET/undeclared_target`. |

## DAG-TX-VALUES-15

**CLOSED · P1 · Engine. После допуска CALL выполняется необъявленная цель.**

**Последнее ревью.** [Допуск](../backend/app/application/engine/runtime/validation/transactionStepIssue.py#L83) сохраняет проверенную декларацию в Dispatch. [Запуск](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L95), [группа и повтор](../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L130) используют однократное чтение цели. Необъявленный Pipeline не запускается.

[admit_call](../backend/app/application/engine/runtime/validation/transactionStepIssue.py#L83) сопоставляет `request.target` с декларацией. [Выделение ребёнка](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L54) и [проверка повтора](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L79) заново читают цель из пользовательского объекта.

**Воспроизведение.** Подкласс `Call` при первых двух чтениях `target` через `__getattribute__` возвращает объявленную `COUNT`, затем `replace(COUNT, node_id=Pipeline.id)`. Первый `Pipeline.start` выдаёт этот CALL с ключом `count` и входом `Payload()`, второй — `Complete(Text(text="undeclared"))`. При `run_invocation` с одним worker и лимитом 6 вызов `Pipeline.start` повторился, `call-1/pipeline` получил SUCCEEDED. [Сборка RETURN](../backend/app/application/engine/runtime/invocations/calls/returns.py#L77) завершилась с `RuntimeError: coroutine raised StopIteration`. Корень остался RUNNING, декодирование checkpoint отвергло сохранённый CALL. При прямом входе в координатор подмена воспроизводится в обоих режимах со сменой цели после первого чтения.

**Критерий закрытия.** Проверка, выделение ребёнка, кодирование входа и повтор используют одну проверенную декларацию. При смене значения допустимы только исполнение проверенной цели или типизированный отказ до публикации. Проверить одиночный CALL, последний элемент группы и повтор в обоих режимах. Исключить запуск необъявленной ноды, частичные эффекты и невосстановимый checkpoint. Сохранить отказ для поддельного равенства и поддержку допустимых версий из [12](#dag-tx-values-12).

## DAG-TX-VALUES-16

**CLOSED · P2 · Engine. При отказе нового прохода наружу возвращается сообщение об успехе прошлого прохода.** Прежний выбор диагностики проявился на новом пути переиспользования успешного корня.

**Последнее ревью.** [Выбор причины](../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py#L35) учитывает попытку, проход и статус. [Первый ответ и повторное открытие](../backend/tests/dag_typing/invocations/calls/test_pass.py#L144) возвращают текущий отказ с переиспользованием корня и без него.

**Воспроизведение.** В [тесте повторного использования корня](../backend/tests/dag_typing/invocations/calls/test_pass.py#L105) оставить `Source(skip_on_replan=False)` и `Left(deps=(Source.id,), skip_on_replan=True)`, задать `interaction=Session("a")`. Первый проход успешен. Во втором `Source.execute` выбрасывает `RuntimeError`, у записи появляется `execute: RuntimeError`. [Обработчик FAIL](../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py#L85) сохраняет последнюю диагностику переиспользованного `left` в `graph.failure`. И `DAGEngine.run`, и `resume` возвращают `Failed(diagnostic='completed')`.

**Критерий закрытия.** Выдавать и сохранять причину отказа текущего прохода с привязкой к фактически отказавшей попытке. Проверить совпадение причины при первом ответе и после восстановления, неизменность прежнего успешного результата и его диагностики, отсутствие повторного запуска корня. Отдельно сохранить успешный сценарий переиспользования и проверить случай без него по [09](#dag-tx-values-09).

## DAG-TX-VALUES-SRP

**OPEN · P2 · Engine. Ответственность классов и методов. Закрыты шесть исходных пунктов. Открыты пять новых.** Каждая строка закрывается независимо по [правилу декомпозиции](../.cursor/rules/class-size-limit.mdc#L25) и [единственному владельцу переходов](../.cursor/plans/dag-invocations-bake-admission.md#L55). Разделение планирования и модели графа проверяется в [11](#dag-tx-values-11), допуска и lifecycle — в [14](#dag-tx-values-14).

| ID и статус | Последнее ревью | Граница и проверка закрытия |
|---|---|---|
| SRP-01 · **CLOSED** | [transition.stage](../backend/app/application/engine/runtime/invocations/transition.py#L12) изолирует изменения графа и свидетельств. [InvocationSlots](../backend/app/application/engine/runtime/invocations/calls/slots.py#L24) отвечает за допуск и перенос значений. Проверены отказ группы, повтор и смена прохода. | Отделить подготовку перехода графа от доступа к слоту. При отказе CALL или смены прохода сохранить граф, свидетельства и исходные ссылки. При успехе публиковать изменения согласованно. |
| SRP-02 · **CLOSED** | [Подготовка RETURN](../backend/app/application/engine/runtime/invocations/calls/returns.py#L63) отделена от [применения перехода](../backend/app/application/engine/runtime/invocations/transition.py#L20). Отказ до переноса чтений подтверждён в [19](#dag-tx-values-19). | Владелец слота готовит точный вариант E и свидетельство. Координатор применяет результат. Проверить retry, диапазон индекса, точный класс E и подлинную попытку после отказа. |
| SRP-03 · **CLOSED** | [InputWaitCoordinator](../backend/app/application/engine/runtime/invocations/inputWaitCoordinator.py#L33) делегирует разбор данных waitCodec, допуск waitAdmission и проверку восстановления waitValidation. Проверки ввода и восстановления прошли. | Разделить кодирование, допуск ожидания, проверку сохранённых данных и применение перехода. Проверить повтор квитанции, отказ доступа без записи, восстановление принятого ввода и однократное открытие join после отмены. |
| SRP-04 · **CLOSED** | В Engine флаг waiting_for_input изменяет только [invocationTransitions](../backend/app/application/engine/invocationTransitions.py#L7). Проверки отмены, приёма ввода и stop intent прошли. | Сосредоточить применение переходов у владельца состояния. Сохранить проверку прав, CAS, отдельную отмену ребёнка, гонку с приёмом ввода, запрет изменений после stop intent и идемпотентность допустимых повторов. |
| SRP-05 · **CLOSED** | [StepContext и AttemptInput](../backend/app/application/engine/runtime/dag/workflow/stepContext.py#L11) разделяют сборку контекста и фиксацию входа. [StepEffect.from_outcome](../backend/app/application/engine/runtime/invocations/stepEffect.py#L24) преобразует исход. Проверки исполнения и защищённых переходов прошли. | Отделить подготовку контекста, решение о фиксации входа и преобразование результата от порядка запуска. Проверить отказ до пользовательского кода, сохранение I/O/E/S, чтений, отмены и gate для обоих типов Python-нод. |
| SRP-06 · **CLOSED** | [levelAdmission](../backend/app/application/engine/runtime/dag/levelAdmission.py#L21) выбирает reuse, [_run_level](../backend/app/application/engine/runtime/dag/dagExecutor.py#L177) управляет задачами и отменой, [levelPublication](../backend/app/application/engine/runtime/dag/levelPublication.py#L26) фиксирует результат. Тесты обычного Python-уровня прошли. Отдельный маршрут workflow описан в [17](#dag-tx-values-17). | Разделить выбор повторного использования, управление задачами и фиксацию уровня. Сохранить порядок открытия попыток, неизменные представления чтения, барьер, приоритет отмены, публикацию успехов соседей и типизированные ошибки. [Проверки уровня](../backend/tests/dag_typing/execution/test_level.py). |
| SRP-07 · **OPEN** | [Allocation](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L19) выделяет адреса и зависимости, а children также связывает обратный адрес CALL и записывает вход через slots.write. | Разделить выделение адресов и подготовку входа CALL. Проверить отказ последнего входа без публикации детей и точный replay. |
| SRP-08 · **OPEN** | [InvocationCoordinator](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L30) совмещает проверку восстановления в конструкторе, выбор reusable в rerun, привязку внешних результатов и применение переходов. | Проверять допуск восстановления и выбор reuse отдельно от применения. Сохранить единственного владельца записи, проверить [29](#dag-tx-values-29) и [31](#dag-tx-values-31). |
| SRP-09 · **OPEN** | [DAGExecutor.run_python_phase](../backend/app/application/engine/runtime/dag/dagExecutor.py#L136) совмещает выбор маршрута, preflight регистрации и политику актуальности. Ранний выход в workflow обходит инвалидацию, см. [30](#dag-tx-values-30). | Отделить проверку допуска и актуальности от запуска. Сверить обе ветви на одинаковых входах и сохранить правила отмены. |
| SRP-10 · **OPEN** | [InputWaitCoordinator.event и waiting](../backend/app/application/engine/runtime/invocations/inputWaitCoordinator.py#L33) формируют событие resume и публичный список PendingInput. Состав каждого ответа меняется независимо от применения переходов open, accept и restore. | Отделить формирование ответов от управления переходами. Проверить выдачу только активных ожиданий, повтор квитанции, восстановление принятого ввода и отмену ребёнка. |
| SRP-11 · **OPEN** | Правило конфликта gates продублировано в [decide_python_level](../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py#L21) и [gate_conflict](../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py#L51). Оба независимо сравнивают количество с единицей. Расхождение решений сейчас не обнаружено. | Оставить одно определение конфликта. Проверить согласованность снимка и барьера при нуле, одном и двух gates с учётом приоритета CANCEL и FAIL. |

**Дополнительная проверка при декомпозиции.** В [admit_call](../backend/app/application/engine/runtime/validation/transactionStepIssue.py#L66) модуль диагностики также разрешает цель и собирает Dispatch. Строка `schema_mismatch` задана [здесь](../backend/app/application/engine/runtime/validation/transactionStepIssue.py#L57) и в [ContractValidator](../backend/app/application/engine/runtime/validation/contractValidator.py#L55). Сверить владельца локальных кодов отдельно от внешних ValidationResult. [Обычный уровень](../backend/app/application/engine/runtime/dag/dagExecutor.py#L196) и [workflow](../backend/app/application/engine/runtime/dag/workflow/scheduler.py#L33) реализуют защиту ожидания при отмене отдельно. При изменении одной реализации проверять обе. Эти наблюдения не доказывают новых функциональных отказов.

## DAG-TX-VALUES-17

**CLOSED · P1 · Engine. Workflow запускает следующий уровень после отказа предыдущего.** В проверенном сценарии подтверждена регрессия [барьера уровней](tz_engine_node_context.md#L219) относительно `3982274f`. Связано с [11](#dag-tx-values-11).

**Последнее ревью.** [Проверка барьера](../backend/tests/dag_typing/invocations/calls/test_workflow_barrier.py#L22) при одном и двух workers, перестановке соседей и повторном открытии подтверждает сохранение успеха соседа. При FAIL, CANCEL и REPLAN у source нет попыток.

При одном worker на первом уровне left завершился FAILED, right — SUCCEEDED. На втором уровне source зависел только от right, на третьем merge зависел от left и source. Обычный executor остановился после left и right. [Scheduler workflow](../backend/app/application/engine/runtime/dag/workflow/scheduler.py#L34) запустил и source. В checkpoint он SUCCEEDED с попыткой 1. В traces его нет, поскольку [публикация](../backend/app/application/engine/runtime/dag/workflow/publication.py#L84) приняла решение FAIL по первому уровню уже после исполнения графа.

**Сравнение версий.** На `3982274f` с двумя workers выполнились только left и right, source остался READY. С одним worker базовая версия остановилась на ValidationError из [11](#dag-tx-values-11) после left. В рабочем дереве при одном и двух workers выполнились left, right и source. В обоих случаях пользовательский код source мог произвести эффект за пределами завершённого уровня. Проверить также остановку при REPLAN.

**Критерий закрытия.** Дождаться всех обязательных соседей текущего уровня. Допускать следующий только при CONTINUE. Проверить один и два workers, перестановку соседей, FAIL и CANCEL, повтор после восстановления. Исключить запуск и сохранение успеха source при остановке на первом уровне. Сохранить результат right.

## DAG-TX-VALUES-18

**OPEN · P1 · Engine. Потеря записи ребёнка сокращает состав группы при восстановлении.** Дополнительный случай [03](#dag-tx-values-03) по [ТЗ §6.1](tz_engine_node_context.md#L103).

**Последнее ревью.** Повторно подтверждено на повреждённом checkpoint. После удаления третьего ребёнка обычный decode, ready и event допустили только два результата. Защищённый decode вернул RestoreFailure.

В пробе из checkpoint группы с тремя детьми после завершения первых двух удалили запись третьего. [group_complete](../backend/app/dataModel/engine/dag/invocations/record.py#L229) проверил только оставшихся детей. Обычный decode принял граф, ready открыл родителя. Тестовый resume получил CallFailure и CallCancelled без третьего результата и завершил родителя успешно. При наличии [свидетельств](../backend/app/application/engine/runtime/invocations/protectedValues.py#L145) восстановление отклонено. Проверен повреждённый checkpoint. Потеря записи при штатном сохранении не установлена.

**Критерий закрытия.** До открытия join сверять фактическое участие детей с исходным составом принятого CALL. Проверить отсутствие, замену и лишнюю запись в обоих режимах. При несовпадении получить RestoreFailure до resume. Полная группа открывает родителя ровно один раз. Изменение формата checkpoint требует отдельного согласования.

## DAG-TX-VALUES-19

**CLOSED · P1 · Engine. Отклонённая E оставляет чтения в принятой попытке.** Прежний порядок применения эффекта в [SRP-02](#dag-tx-values-srp). [Проверка точного варианта](../.cursor/plans/dag-engine-value-preservation.md#L16).

**Последнее ревью.** [Проверка отказа и retry](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L29) подтвердила неизменность checkpoint и свидетельств. После принятой E у второй попытки нет чтений отклонённого исхода.

В защищённом вызове ребёнка передали StepEffect с неподдерживаемым подклассом TestNodeError и DomainReadEvidence. [finish](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L193) вызвал _record_effect до [declared_error](../backend/app/application/engine/runtime/invocations/calls/returns.py#L34). После отказа `undeclared protected error variant` байты графа изменились. При повторе с допустимой E без чтений в записи осталось чтение отклонённого исхода. При отключённой обязательной идентичности защищённый decode принял эту запись.

**Критерий закрытия.** Проверить вариант E и подготовить полный исход до изменения графа. При отказе сохранить исходные чтения, диагностики, слоты, свидетельства и ссылки. Проверить успешное завершение той же попытки корректной E без следов отказа, retry и восстановление.

## DAG-TX-VALUES-20

**CLOSED · P2 · Engine. Неполный CallGroup прерывает агрегацию до допуска.** Дополнительный случай [05](#dag-tx-values-05) по [правилу агрегации](../.agents/skills/implement-plan/SKILL.md#агрегация-ошибок-валидации).

**Последнее ревью.** [Оба режима](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L59) сохраняют независимые ошибки при отсутствии state или requests. Проверены порядок, индексы, отсутствие записи слота и неизменность checkpoint.

При отсутствии state и неверном входе второго запроса либо отсутствии requests и неверном состоянии [prepare](../backend/app/application/engine/runtime/invocations/calls/dispatch.py#L92) выбросил AttributeError до входа в admit_call. В обоих режимах отсутствует диагностика независимой ошибки, checkpoint не изменился.

**Критерий закрытия.** Безопасно допустить обязательные поля группы. Передавать ошибку отсутствующего поля и все доступные независимые ошибки через принятый типизированный канал в стабильном порядке. Проверить индекс второго входа, отсутствие кодирования и публикации в обоих режимах.

## DAG-TX-VALUES-21

**CLOSED · P2 · Engine. Зарегистрированная цель с подклассом tuple в error_types не совпадает сама с собой.** Другой вариант регрессии [12](#dag-tx-values-12).

**Последнее ревью.** [Проверка регистрации и dispatch](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L81) подтвердила нормализацию error_types в tuple, симметричное сопоставление и успешное завершение Group.

[NodeContract](../backend/app/application/engine/contracts/nodeContract.py#L49) принимает подкласс tuple. Для COUNT с пустым экземпляром такого подкласса регистрация и компиляция прошли. [TargetSignature.matches](../backend/app/application/engine/contracts/invocation/callTarget.py#L32) требует точный tuple. Сравнение цели с самой собой вернуло False, вызов завершился TARGET/undeclared_target с индексом 0.

**Критерий закрытия.** Согласовать представление error_types до регистрации. Проверить пустой и непустой наборы, порядок и точные классы E, совпадение принятой цели с собой и эквивалентной декларацией при CALL и RETURN. Исключить сравнение через пользовательское равенство.

## DAG-TX-VALUES-22

**OPEN · P2 · Engine. Внешний lifecycle вызывается до допуска prior_outputs.** Прежний порядок проверки входных привязок, связан с [14](#dag-tx-values-14).

**Последнее ревью.** [Чужая identity в конце партии](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L114) отклоняется до lifecycle. В том же сценарии передали второй результат через `model_copy(update={"domain_reads": ("wrong",)})`. [Предварительная проверка](../backend/app/application/engine/runtime/dag/workflow/dependencies.py#L44) пропустила повреждённый экземпляр для READY. [claimed](../backend/app/application/engine/runtime/dag/workflow/admission.py#L82) вызвал validate_restored один раз, затем [stage_bindings](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L126) выбросил ValidationError. Revision осталась 0. В отдельной пробе bind_published оставил запись READY с terminal равным `{}` и attempt_counter равным 1. Отдельный случай повторного чтения уже проверенного значения описан в [29](#dag-tx-values-29).

**Дополнение к закрытию.** При повреждённом domain_reads в последнем элементе проверить RestoreFailure до lifecycle, неизменность всего живого графа, ссылок, blob и revision.

При повторном run_invocation завершённой Group передали её собственный результат как prior_outputs. [claimed](../backend/app/application/engine/runtime/dag/workflow/admission.py#L78) вызвал validate_restored один раз. Затем [bind_published](../backend/app/application/engine/runtime/dag/dagExecutor.py#L86) получил RestoreFailure, поскольку результат не принадлежит зависимости предыдущей фазы.

**Критерий закрытия.** Проверить все переданные привязки до внешнего lifecycle и применения результатов. Для чужой записи и неверного последнего элемента исключить вызовы lifecycle, частичную публикацию, изменение blob и revision. Для совместимого набора сохранить штатный вызов и исходные результаты.

## DAG-TX-VALUES-23

**CLOSED · P2 · Engine. Два чтения Complete.output расходятся при записи живой ссылки и checkpoint.** Прежний дефект прямого accept по [гарантии сохранности значения](../.cursor/plans/dag-engine-value-preservation.md#L5).

**Последнее ревью.** [Прямой accept](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L152) читает output один раз. Проверены живая ссылка, восстановление и отсутствие публикации при отклонении значения.

[InvocationCoordinator._apply_step](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L270) дважды читает output. Подкласс Complete последовательно вернул Text со значениями first и other. При identity_required=True оба режима записали first и выставили SUCCEEDED. Обычный payload вернул other, защищённый получил RestoreFailure. Проверено прямым вызовом. [NodeRunner.run_resumable](../backend/app/application/engine/runtime/execution/nodeRunner.py#L108) пересобирает Complete. Воспроизведение через штатный запуск не установлено.

**Критерий закрытия.** Использовать единственный проверенный экземпляр для кодирования, свидетельства и живой ссылки. Проверить однократное чтение, идентичность объекта, совпадение значения после восстановления и отсутствие публикации SUCCEEDED при отказе допуска.

## DAG-TX-VALUES-24

**CLOSED · P1 · Engine. Повторная отмена родителя прерывает очистку ноды.** Воспроизведено также на `3982274f`. [ТЗ Engine §§7.3, 8](tz_engine_node_context.md#L219).

**Последнее ревью.** [Повторная отмена workflow](../backend/tests/dag_typing/invocations/calls/test_workflow_barrier.py#L54) дождалась освобождения ресурса. Успех соседа и отмена второй ноды сохранились после восстановления.

**Воспроизведение.** В `run_python_phase` с одной нодой дождаться входа в execute, отменить родительскую задачу, дождаться входа ноды в асинхронный finally и повторно отменить родителя до разрешения очистки. [Scheduler](../backend/app/application/engine/runtime/dag/workflow/scheduler.py#L62) ожидает незавершённые задачи через gather без защиты от повторной отмены. Очистка прервана, родитель завершён, traces пусты, checkpoint остался RUNNING. В [обычном DAG](../backend/app/application/engine/runtime/dag/dagExecutor.py#L201) родитель дождался очистки, сохранён один trace и принято решение CANCEL.

**Критерий закрытия.** Повторная отмена не должна прерывать уже начавшуюся очистку. Проверить ожидание до освобождения ресурса, отсутствие повторной отмены детей, сохранение завершённых успехов соседей и согласованность результата отмены с данными восстановления. Перенести [сценарий отмены уровня](../backend/tests/dag_typing/execution/test_level.py#L214) на workflow с invocation_root.

## DAG-TX-VALUES-25

**OPEN · P1 · Engine. Workflow игнорирует явный запрос пересчёта rerun.** Воспроизведено также на `3982274f`. [ТЗ Engine §7.3](tz_engine_node_context.md#L221).

**Последнее ревью.** [Явный rerun](../backend/tests/dag_typing/invocations/calls/test_workflow_barrier.py#L95) теперь запускает пересчёт. Нарушен [срок инвалидации](tz_engine_node_context.md#L195). После успеха Left, Right и читающего их Merge повторили run_python_phase с `rerun=(Left.id,)`. Внутри второго Left.execute каталог current_outputs ещё содержал left:1, merge:1 и right:1. После завершения получены left:2, merge:2 и right:1. [Сброс графа](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L145) предшествует запуску, а [открытие попытки каталога](../backend/app/application/engine/runtime/dag/workflow/publication.py#L71) происходит только при публикации. Для закрытия проверить отсутствие старых left и merge уже при подготовке представлений и доступность right. Повтор после отказа учтён отдельно в [27](#dag-tx-values-27).

**Воспроизведение.** Дважды вызвать `run_python_phase` для одного execution, состояния и прохода с единственной нодой `source`. Во второй вызов передать `rerun=(Source.id,)`. [DAGExecutor](../backend/app/application/engine/runtime/dag/dagExecutor.py#L143) проверяет наличие ноды в плане, затем вызывает [workflow.phase.run](../backend/app/application/engine/runtime/dag/workflow/phase.py#L25) без параметра rerun. В workflow execute вызван один раз, попытка 1 включена в reused_outputs. В обычном DAG зафиксированы два вызова и попытка 2. Потребитель рискует получить устаревший результат.

**Критерий закрытия.** Явный пересчёт открывает новую попытку и инвалидирует зависящие от прежнего результата чтения до построения представлений. Проверить цепочку с потребителем и независимым соседом, новую identity и сохранение штатного переиспользования без rerun.

## DAG-TX-VALUES-26

**CLOSED · P2 · Engine. Проверка сохранённых ожиданий теряет тип адреса invocation.** Дефект типизации перенесён из InputWaitCoordinator при разделении обязанностей. Основание — [типизация всей цепочки](../.cursor/rules/review-checklist.mdc).

**Последнее ревью.** [WaitStep и pending](../backend/app/application/engine/runtime/invocations/interaction/waitValidation.py#L11) используют InvocationId и Ordinal для соответствующих частей адреса. Положительная проверка и точная сверка отрицательных диагностик Pyright прошли.

[SavedWait](../backend/app/dataModel/engine/dag/invocations/inputWait.py#L40) задаёт `invocation_id` через InvocationIdValue, а `step_index` через Ordinal. В [completed_join](../backend/app/application/engine/runtime/invocations/interaction/waitValidation.py#L11) коллекции pending и steps объявлены как `set[str]` и `set[tuple[str, int]]`. В такую коллекцию можно по ошибке передать WaitId вместо [InvocationId](../backend/app/dataModel/engine/dag/identity.py#L11) без статической диагностики. Фактическая подмена при исполнении не установлена.

**Критерий закрытия.** Сохранить типы владельца адреса при сборе ожидающих invocation и пар «вызов, шаг». Проверить положительный сценарий и точную диагностику Pyright при подстановке чужого идентификатора. Сохранить проверку повторного шага, принятого ввода и отменённого ребёнка.

## DAG-TX-VALUES-29

**OPEN · P1 · Engine. Повторное чтение prior_outputs расходится с checkpoint и допускает частичную публикацию.** См. [сохранность значения](../.cursor/plans/dag-engine-value-preservation.md#L18). В [22](#dag-tx-values-22) повреждены метаданные. Здесь при первом чтении данные допустимы.

**Воспроизведение.** Для двух зависимостей предыдущей фазы включить identity_required. Как в [пробе Complete.output](../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L152), у подкласса OutputRecord подставить свойство output с последовательными ответами Payload() и Text(text="different"). [prior_binding](../backend/app/application/engine/runtime/dag/workflow/dependencies.py#L62) кодирует первый объект. [stage_bindings](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L116) после yield снова читает output для живой ссылки. Между чтениями в [claimed](../backend/app/application/engine/runtime/dag/workflow/admission.py#L82) выполняется внешний lifecycle. В прямой пробе bind_published зафиксировано два чтения, terminal равен `{}`, live payload содержит text="different".

При исключении ValueError на втором чтении последнего результата обе записи пакета уже имели статус SUCCEEDED. Проба подтверждает частичное применение в памяти. Запись повреждённого checkpoint в хранилище не установлена.

**Критерий закрытия.** Сохранить единственный проверенный экземпляр и проверенные метаданные до публикации всего пакета. Проверить однократное чтение, идентичность живой ссылки, совпадение с восстановленным значением и отсутствие изменений графа, ссылок, свидетельств, blob и revision при отказе последнего элемента или lifecycle.

## DAG-TX-VALUES-30

**OPEN · P1 · Engine. Workflow переиспользует результат без подтверждения доменного чтения.** [ТЗ §7.2](tz_engine_node_context.md#L205). В отличие от [25](#dag-tx-values-25), явный rerun не запрашивается.

**Первоначальное воспроизведение.** У Python-ноды с invocation_root вызвать в prepare_input `view.record_domain_read("probe", None)`. Дважды выполнить run_python_phase на одном ExecutionState без подтверждений. Оба запуска вернули CONTINUE. Во втором reused_outputs содержал root/source с attempt=1. Сейчас [тест отдельных фаз](../backend/tests/dag_typing/invocations/calls/test_workflow_barrier.py#L179) проходит. Восстановление через `DAGEngine.run → прерывание → resume` остаётся открытым. Оба исхода и дополнительные критерии закрытия приведены в [RT-01](tz_dag_duplication_technical_debt.md#rt-01).

**Критерий закрытия.** При включённой инвалидации проверить None, отсутствие подтверждения, несовпадение и совпадение ревизий на обычном и workflow-маршрутах. До построения представлений снять устаревший результат и фактических потребителей. Сохранить независимого соседа и штатное переиспользование подтверждённого результата.

## DAG-TX-VALUES-31

**OPEN · P1 · Engine. Отклонённый WAIT оставляет чтения в попытке.** Аналог [19](#dag-tx-values-19) в отдельной ветке. [Граница проверки ожиданий](../.cursor/plans/dag-engine-value-preservation.md#L9).

**Воспроизведение.** Открыть защищённую попытку Group. Передать finish эффект с WaitInput и DomainReadEvidence(domain="ignored", revision=None). [_apply_step](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L276) вызывает _record_effect до проверки допуска ожидания. [append_history](../backend/app/application/engine/runtime/invocations/transition.py#L14) изменяет исходную запись. После `RestoreFailure: protected input wait requires external evidence` в record.domain_reads осталось чтение ignored.

**Критерий закрытия.** Сохранить отказ защищённого маршрута без изменения истории, слотов, ожиданий, живых ссылок и свидетельств. Проверить также отказ обычного WAIT из-за неверного контракта или прав, затем корректное завершение той же попытки без следов отказа. Разрешение WAIT внутри физической транзакции не требуется.

## DAG-TX-VALUES-32

**OPEN · P1 · Engine для защищённой цепочки. Значение принятого ввода может отличаться от авторизованного.** [Требование сохранности ожидания](../.cursor/plans/dag-engine-value-preservation.md#L21).

**Воспроизведение.** Передать в [waitCodec.encode](../backend/app/application/engine/runtime/invocations/interaction/waitCodec.py#L14) неизменяемую Pydantic-модель с number=1 и сериализатором поля, возвращающим n + 1. Декодирование успешно вернуло number=2. [prepare_input](../backend/app/application/engine/runtime/invocations/interaction/waitAdmission.py#L49) передаёт в authorize исходный объект, сохраняет сериализованный payload, а [event](../backend/app/application/engine/runtime/invocations/inputWaitCoordinator.py#L33) читает его из AcceptedInput. Изменение значения воспроизведено на кодеке. Достижимость для конкретного production DTO режима B не установлена.

**Критерий закрытия.** Проверить равенство исходного, авторизованного, сохранённого и восстановленного значения до выдачи квитанции. При потере значения исключить запись и открытие resume. Проверить также intermediate при первичной и повторной выдаче Waiting, допустимый round-trip, привязку к владельцу и ревизии и идемпотентный повтор.

## DAG-TX-VALUES-27

**OPEN · P1 · Engine. После успешного повторного запуска производителя потребитель сохраняет отказ из-за зависимости.** Сценарий доступен после добавления workflow rerun в [25](#dag-tx-values-25). Алгоритм инвалидации по чтениям существовал ранее. См. [актуальность результатов](tz_engine_node_context.md#L195).

**Воспроизведение.** В [графе Left, Right, Merge](../backend/tests/dag_typing/invocations/calls/test_workflow_barrier.py#L95) Left.execute выбрасывает исключение только на втором вызове. После успешной фазы дважды выполнить `run_python_phase` с `rerun=(Left.id,)` на том же состоянии. Первый пересчёт даёт FAIL у Left и Merge на попытке 2. Во втором Left успешно завершает попытку 3, но Merge остаётся FAILED на попытке 2. Фаза снова возвращает FAIL.

[ready](../backend/app/application/engine/runtime/invocations/invocationCoordinator.py#L302) завершает Merge до исполнения из-за отказа зависимости. После [сброса](../backend/app/application/engine/runtime/invocations/transition.py#L29) чтений у Merge нет. [invalidated](../backend/app/dataModel/engine/dag/invocations/record.py#L173) при следующем пересчёте не включает его в набор затронутых записей.

**Критерий закрытия.** Уточнить правило повтора для потребителя, пропущенного из-за отказа зависимости. Проверить, что после устранения причины прежний отказ не блокирует фазу, Merge читает актуальные результаты Left и Right, а независимый Right сохраняет попытку 1. Отдельно проверить повторное открытие checkpoint и сохранение зависимостей только по порядку.

## DAG-TX-VALUES-28

**OPEN · P2 · Engine. Повторная публикация FAIL оставляет открытую попытку каталога.** Порядок открытия и проверки попытки существовал в `3982274f` до выделения модуля публикации. См. [контракт попытки](tz_engine_node_context.md#L199).

**Воспроизведение.** Одна Source с invocation_root, execute выбрасывает RuntimeError. На одном ExecutionState в том же проходе первый run_python_phase возвращает FAIL. Второй вход без rerun завершается `RestoreFailure: root catalog attempt differs from durable graph`. Третий вход с `rerun=(Source.id,)` завершается в [prior_outputs](../backend/app/application/engine/runtime/dag/workflow/dependencies.py#L19) с `RuntimeError: cannot capture a catalog with open attempts` до исполнения ноды.

[Публикация](../backend/app/application/engine/runtime/dag/workflow/publication.py#L68) распознаёт повтор по текущим успешным результатам. Для сохранённого FAIL [_open_attempt](../backend/app/application/engine/runtime/dag/workflow/publication.py#L25) открывает следующую попытку и при несовпадении identity оставляет её открытой.

**Критерий закрытия.** Проверить повтор того же FAIL без создания лишней попытки и потери диагностики. При реальном несовпадении identity отказ должен оставлять каталог доступным для capture. Последующий явный rerun на том же состоянии должен исполнить новую попытку. Проверить также восстановление на новом ExecutionState.
