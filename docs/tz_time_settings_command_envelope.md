# Типизированная оболочка команд Time settings

Статус: PROPOSED, 2026-12-01. Это ТЗ, не delivery-plan и не разрешение реализации.
Требует сверки координатором `01a218a4-bfc5-7012-b18b-8ed986cc786d` и решения пользователя.
Owning источник: [Time](tz_time.md), раздел «Публичное управление записями Time».
Правила: [DAG](../.cursor/rules/dag-generator-interface.mdc),
[координация](../.cursor/rules/interdomain-contract-coordination.mdc).

## Архитектурный контракт

Предлагается один общий класс `CommandEnvelope[K, C]` в
`backend/app/dataModel/commandEnvelope.py`; владелец — общий слой dataModel.
`K` ограничен `StrEnum`, `C` — `BaseModel`; в публичных границах допустимы
только специализации с одним `Literal[EnumMember]` и одним concrete DTO.
Поля обязательны: `kind: K`, `command: C`. Defaults отсутствуют.
Класс наследует BaseModel; config: strict=True, frozen=True, extra="forbid",
revalidate_instances="always". Не наследовать CalendarRecord: общий тип не зависит от Time.
Неспециализированный тип, широкий enum и union payload не являются допустимыми
публичными контрактами. Общий тип не знает mapping, методов доменов, CALL, IO или Engine.

Инвентаризация: CalendarRecord в `world/calendar/scalars.py` уже задаёт такой config,
но принадлежит календарю. `planning/contracts/planEnvelope.py` содержит generic
PlanEnvelope/PlanBuildResult с planning-семантикой; snapshot metadata envelope
содержит snapshot-семантику. Они не являются оболочкой операции и не расширяются.
`annotationPolicy.py` содержит StrictOnWire/StrictEnumOnWire — metadata политики
импорта, а не runtime discriminated union и не механизм revalidation.
Новая оболочка использует существующие BaseModel/ConfigDict/Field, не вводит вторую
систему POJO. Для wire-аннотаций полей использовать StrictOnWire[K]/StrictOnWire[C];
это не заменяет Literal discriminator. Нового общего базового класса моделей нет.

Admission: Python принимает точную специализацию и точный concrete payload либо
структурный словарь для его валидации; tuple остаётся tuple, list не приводится.
Экземпляры чужого DTO и subclasses payload отвергаются до структурной нормализации,
даже если их поля равны ожидаемым. Экземпляр envelope иной специализации отвергается.
Проверку exact Python model identity реализует общий механизм относительно параметра C,
без списка Time-классов. Повторная валидация полей payload принадлежит его owning DTO:
config оболочки не распространяется автоматически на C и вложенные модели.
Для допуска специализации в публичный контракт владелец C обязан подтвердить
revalidate_instances="always" у C и всех достижимых вложенных Pydantic-моделей,
а также сохранение их owning field/relation validators при повторном admission.
Это условие приёмки публичной специализации, а не обещание generic bound BaseModel
или автоматической runtime-проверки всего графа конфигураций оболочкой.
Для допущенного графа моделей model_construct и model_copy(update=...) не дают
обхода admission: повреждённые экземпляры должны отвергаться при валидации envelope.
CalendarRecord уже задаёт revalidate_instances="always"; достижимые модели других
базовых классов всё равно требуют отдельной проверки владельцем Time.
Произвольный BaseModel без этой гарантии нельзя объявлять поддержанным публичным
payload. Не компенсировать несовместимость через model_dump, JSON roundtrip,
ручную нормализацию или обход owning validators. Общий тип не вводит собственный
рекурсивный валидатор доменных полей.
JSON принимает объект с обязательными kind и command; строковый kind выбирает
единственную специализацию, command проверяется как её concrete DTO.
JSON arrays в tuple-полях допускаются штатным strict JSON admission Pydantic;
Python list не допускается. Не применять предварительное json.loads + strict Python
validation вместо JSON admission. Immutable означает frozen модели; вложенные
изменяемые типы не становятся автоматически глубоко immutable.

Отсутствующий/неизвестный kind, лишние поля, null, неверный payload дают validation
error до исполнения. Python kind допускает точный enum member и его точное строковое
wire-значение, как Literal StrEnum; произвольные coercions запрещены.
Одинаковые JSON bytes Create/Update не доказывают происхождение DTO: операция
задаётся kind. Поэтому JSON с update-полями и kind=create валиден как create,
если поля удовлетворяют CalendarCreate; обещать обнаружить исходный Python тип нельзя.

## Owning Time union

Предлагаемый модуль `backend/app/dataModel/world/settings/timeOperations/command.py`:
enum `TimeSettingsCommandKind(StrEnum)` и alias `TimeSettingsCommand`.
Alias — Annotated[union восьми CommandEnvelope специализаций, Field(discriminator="kind")].
Каждая строка таблицы означает CommandEnvelope[Literal[TimeSettingsCommandKind.MEMBER], DTO].
Все DTO остаются из `timeOperations/changes.py`, без дополнительных полей.

| MEMBER | wire value | DTO |
|---|---|---|
| HOURS_CHANGE | hours_change | HoursChange |
| CALENDAR_CREATE | calendar_create | CalendarCreate |
| CALENDAR_UPDATE | calendar_update | CalendarUpdate |
| CALENDAR_SELECT | calendar_select | CalendarSelect |
| CALENDAR_REMOVE | calendar_remove | CalendarRemove |
| EPOCH_CREATE | epoch_create | EpochCreate |
| EPOCH_UPDATE | epoch_update | EpochUpdate |
| EPOCH_REMOVE | epoch_remove | EpochRemove |

`PrepareTimeSettingsBatch.commands: tuple[TimeSettingsCommand, ...] = Field(min_length=1)`.
Единственная декларация generic-класса; восемь соответствий обязательны, поля DTO
не дублируются. Enum без Literal-специализаций плюс untagged command union запрещён.
Schema commands.items содержит oneOf восьми вариантов и discriminator.propertyName=kind
с mapping всех восьми wire values. Каждый вариант требует kind и command.
Схематический JSON (C — полный JSON CalendarUpdate, не буквальный wire placeholder):
`{"commands":[{"kind":"calendar_update","command":C}]}`.
Для EpochUpdate аналогично `epoch_update`; пустой commands и прежние bare DTO отвергаются.

## Producer → consumer и ответственность

Существующие Python producers, найденные по PrepareTimeSettingsBatch: тесты
`backend/tests/time/settings/test_preparation.py` и `backend/tests/time/test_settings_parent.py`.
Их constructors должны явно оборачивать DTO соответствующим kind. Новых callers нет.
Перед реализационной приёмкой повторить поиск всех references/constructors, включая fixtures.
Не добавлять автоматический inference kind по форме словаря.

| Класс/группа | Ответственность, зависимости и критерий отказа |
|---|---|
| CommandEnvelope | Только строгая связь параметров и validation; зависит от Pydantic/typing/общей annotation policy. Отказ при Time imports, dispatcher, IO, принятии foreign model. |
| TimeSettingsCommandKind и alias | Time задаёт закрытые восемь пар. Отказ при лишней паре, неоднозначной schema или дублировании полей DTO. |
| Восемь DTO changes.py и SettingsPreparationBase | Существующие single inputs, coherent base; без изменений. Отказ при tag внутри DTO или ослаблении проверки publication. |
| PrepareTimeSettingsBatch | Непустая упорядоченная последовательность envelopes. Отказ при bare DTO/fallback/перестановке. |
| SettingsBatchInputMismatch | Сохраняет request и точные исходные indices; exact_indices сравнивает envelope.command.base. Отказ при потере identity после JSON или изменённых индексах. |
| SettingsBatchRefused | Только command_index и прежний reason union; batch не содержит. Отказ при расширении payload без основания. |
| ITimeSettingsBatchPipelineOpenPipeline, TimeSettingsBatchPipelineOpenPipeline | Публичная pure операция Time; unwrap, base checks, один CandidatePreparation и Work, последовательные внутренние алгоритмы. Отказ при reset бюджета, повторных публичных вызовах или IO. |
| CandidatePreparation, Work | Прежние рабочие настройки и cumulative budget одной операции; без изменений. Отказ при публикации intermediate settings или budget на каждую команду. |
| PrepareTimeSettingsBatchInput/Output | Транспорт request/result; транзитивно новая schema. Отказ при дополнительной логике или потере mismatch.request. |
| PrepareWorldTimeSettingsChangesInput/Output | Parent input/state и итог; без копирования Time алгоритмов. Отказ при потере envelope или изменении outcome union. |
| PrepareWorldTimeSettingsChangesNode | Только CALL routing и outcome forwarding; single unwrap в start/resume, many один batch CALL. Отказ при доменных проверках/алгоритмах, retry или различии target до/после restore. |
| PrepareTimeSettingsBatchNode | Прямой вызов Time batch pipeline; без собственных стадий. Отказ при обходе pipeline или доменном алгоритме в ноде. |
| Восемь single leaf nodes/DTO inputs/outputs | Прежние concrete inputs и публичные prepare-методы; без изменения. Отказ при переносе envelope в leaf contract. |

Публичная сигнатура в `application/worldData/timeSettings/preparation/batchPipelineOpenPipeline.py`
сохраняется у интерфейса и реализации:
`prepare_batch(self, request: PrepareTimeSettingsBatch) -> PreparedTimeSettingsChange | SettingsBatchInputMismatch | SettingsBatchRefused`.
Malformed input поднимает validation error; доменные отказы остаются значениями.
Base проверяется до алгоритмов; каждый следующий алгоритм получает рабочие settings
предыдущего, общий Work, исходный индекс. Успех возвращает прежний PreparedTimeSettingsChange.
Итоговые поля сохраняют точный источник: operation_id=base.operation_id,
expected=base.capture.source, before=base.capture.settings, after=context.settings,
effective_at=base.clock.point; base — исходная база первой команды после admission.
Внутренние hours_change/calendar_*/epoch_* — алгоритмы одной Time операции, не
самостоятельные DAG stages; порядок задаёт commands. Ссылка на owning порядок — tz_time.md.

Parent module: `application/engine/nodes/time/timeSettings/prepareWorldTimeSettingsChangesNode.py`.
Сохраняются сигнатуры:
`async start(self, input: PrepareWorldTimeSettingsChangesInput) -> NodeStep[PrepareWorldTimeSettingsChangesOutput, PrepareWorldTimeSettingsChangesInput]`;
`async resume(self, state: PrepareWorldTimeSettingsChangesInput, event: ResumeEvent) -> NodeStep[PrepareWorldTimeSettingsChangesOutput, PrepareWorldTimeSettingsChangesInput]`.
Сохраняется len(commands)==1. Для single извлекается commands[0].command;
existing isinstance→HOURS_CHANGE/CALENDAR_*/EPOCH_*_TARGET mapping и concrete leaf
Input(request=command) неизменны. State — полный исходный input с envelopes.
Для many сохраняются BATCH_TARGET и весь request; нет цикла single CALL.
CALL_KEY=settings_preparation, IDs и родство остаются. Resume повторяет тот же выбор
после JSON restore и вызывает event.get с тем же target. CallSuccess → Complete;
CallFailure → PythonNodeError; CallCancelled → asyncio.CancelledError;
CallRuntimeFailure → RuntimeError. Никаких retry/добавочных CALL.

Три запрета DAG соблюдаются: маршрут выбирает existing parent; batch leaf напрямую
вызывает public Time pipeline; Time возвращает proposal в DAG и не вызывает другие
домены. Generic тип не создаёт скрытого оркестратора. Публикация/Snapshot вне операции.
Состав семейства, стадии и их порядок не меняются. Любое нарушение таблицы или
отсутствующее доказательство означает OPEN/FAIL приёмки, не автоматический PASS.

## Совместимость и версии — принятое решение

Пользователь принял 2026-12-02 переход batch/parent NodeContract, continuation
и BATCH_TARGET на v2; single-ноды и section остаются v1. Сохраняется existing
whole-registry rejection. Checkpoints не удаляются, не мигрируют и не угадываются.
Production activation и operational судьба старых запусков не входят в решение.
Time проверяет alias до первой регистрации любой Time-ноды, включая прямой вход
register_time_settings_nodes, однократно на подключение. Owning типизированный
exception подключения содержит полный CommandContractCheckResult; обе registration
signatures сохраняют None. При schema отказе registry не изменяется.

Источник actual: `application/engine/nodes/time/timeSettings/registration.py`.
NodeContract имеет общую version для input/output, отдельной output version нет.

| ContractId (префикс engine.time.settings.) | Сейчас | Предлагается | Причина |
|---|---|---|---|
| prepare_time_settings_batch | 1 | 2 | Input.request.commands и Output.value.SettingsBatchInputMismatch.request |
| prepare_world_time_settings_changes | 1 | 2 | Input, output mismatch и изменённый BATCH_TARGET dependency |
| prepare_world_time_settings_changes.state | 1 | 2 | ContinuationContract хранит PrepareWorldTimeSettingsChangesInput |
| prepare_time_settings_section | 1 | 1 | Ни input, ни output не содержит batch |
| prepare_hours_change, prepare_calendar_create/update/select/remove, prepare_epoch_create/update/remove | 1 | 1 | Concrete single DTO/методы не меняются |

BATCH_TARGET.version требуется 2 одновременно с batch registration; остальные восемь
CallTarget.version остаются 1. SettingsBatchRefused и PreparedTimeSettingsChange не меняются.
Не вводить отдельный schema_version в каждый DTO.

Рекомендуемая политика: v2 не принимает untagged batch, v1 continuation не возобновляется
под v2 контрактом. Старые checkpoints не удалять и не переписывать автоматически.

**Actual масштаб отказа — весь восстанавливаемый checkpoint/session, а не только
Time invocation.** `application/engine/runtime/invocations/checkpointCodec.py`:
`CheckpointCodec.registry(plan)` перечисляет все `plan.registrations`, включая
continuation/input_wait identities. `decode` сначала сравнивает весь сохранённый
`graph.registry` с текущим registry; несовпадение даёт
`RestoreFailure("invalid invocation checkpoint")` с причиной
`ValueError("registered contracts changed")`, до обхода invocation records и
до lifecycle callbacks в restore. Поэтому bump Time-контракта отклоняет весь
checkpoint, если он входит в сохранённый registry плана, даже когда соответствующая
Time-нода не исполнялась и не имеет record. Не каждый registry обязательно содержит
Time: граница impact — состав конкретного plan.registrations, не все запуски системы.

Session JSON путь: `SessionFrame.restore` в
`application/engine/runtime/invocations/sessionFrame.py` сравнивает целиком
node→(contract_id, version) текущего registry и сохранённого contracts;
несовпадение даёт `ValueError("registered session contracts changed")` до
восстановления values. In-memory путь `ExecutionSnapshotService.restore` →
`ExecutionState.from_snapshot` → `DAGContext.from_snapshot` проверяет каждый
сохранённый binding и равенство наборов нод; отказ также не возвращает частично
восстановленную сессию. Это разные actual пути: session binding comparison сам
по себе не сравнивает continuation version, в отличие от invocation registry.

Приёмка масштаба: checkpoint/session с Time в registry, но без Time records,
отвергается после соответствующего NodeContract bump; checkpoint с неизменным
registry без Time не должен отвергаться только из-за этого bump. Отдельно проверить
invocation checkpoint с изменением только continuation version. Во всех случаях
отказа — отсутствие resume/lifecycle callbacks и частичного успешного результата.
Это описание existing guards, не предложение расширить отказ или менять Engine.

Повторный запуск возможен только с явно восстановленным намерением из trustworthy source
и по существующей процедуре владельца workflow; это не автоматический retry.
Legacy bytes сами по себе не дают миграцию Create/Update. Совместное обслуживание v1/v2,
изменение Engine codec/lifecycle/recovery и физическая миграция storage не входят в ТЗ.
Решение об operational судьбе имеющихся v1 запусков принимает пользователь до cutover.

## Проверяемая приёмка

Предлагаемые проверки реализации (сейчас не выполнялись):

1. Для всех восьми специализаций Python→JSON→JSON admission сохраняет exact concrete
   type и полное значение. Проверить single и mixed create/update порядок.
2. Empty/missing/unknown/null kind, extra fields, неправильный payload, чужой Python
   DTO, subclass, неверная envelope specialization отвергаются. Forged envelope и
   вложенный forged DTO повторно валидируются. Проверить model_copy(update=...).
   Проверить admission также для model_construct и повреждённой вложенной модели.
   Отдельно проверить граф revalidation допустимого payload. Контрольный payload
   с revalidate_instances="never" не проходит критерий допуска публичной специализации;
   его принятие обычным Pydantic generic само по себе не является runtime-ошибкой
   CommandEnvelope. Config оболочки не выдавать за доказательство проверки payload.
3. Strict JSON nested tuples восстанавливаются; Python lists/coercions отвергаются.
   Schema discriminator содержит ровно восемь mapping и обязательные поля без defaults.
4. Pyright принимает каждую правильную специализацию и batch. Negative fixtures
   проверяют неверный kind/DTO при создании принятой конкретной специализации,
   а также передачу несовместимой пары или широкого enum в TimeSettingsCommand
   и PrepareTimeSettingsBatch.commands. Общий CommandEnvelope[K, C] не знает
   Time mapping: произвольная специализация с независимыми K и C вне owning union
   не обязана быть статической ошибкой. Например, специализация с create-меткой
   и CalendarUpdate отвергается именно на границе TimeSettingsCommand/batch;
   её конструкцию вне этой границы не считать нарушением общего generic-контракта.
   Не использовать cast/Any/ignore для прохождения. Неспециализированный generic не
   должен попадать в публичные annotations; проверить это отдельно от inference конструктора.
5. Parent start→serialize state→restore→resume сохраняет target/key для всех восьми
   single и mixed many. Проверить actual Engine restore path дополнительно к direct steps;
   direct method tests не выдавать за полную Engine проверку.
6. Pure batch до/после restore даёт равный результат: missing CalendarUpdate key +
   CalendarSelect остаётся отказом, а не create; проверить эпохи, mismatch indices,
   cumulative budget, before/after и ранний отказ на том же исходном индексе.
7. Полный roundtrip mismatch output обоих workflows; refusal не получает request.
   Проверить success/refusal/error/cancel/runtime failure, отсутствие retry и лишних CALL.
8. v2 metadata и BATCH_TARGET согласованы; старый checkpoint не интерпретируется как
   v2, leaf versions прежние. Сверить фактическую existing version admission границу.

Реально выполненные probes — сведения owning Time чата, не новые проверки этого ТЗ:
generic Literal + discriminator сохранил восемь actual типов/значений и schema;
missing/unknown tag и foreign CalendarUpdate под create отвергались.
Parent cardinality исправление уже прошло pyright; direct restore tests нашли две
ошибки Update→Create. Полный restore route, static typing нового API, subclass/forged
матрица ещё не доказаны. Production damage не установлен. В этом чате выполнены
чтение actual и поиск consumers, runtime/tests не запускались и не изменялись.

## Границы и вопросы приёмки

OUT: новые ноды, universal dispatcher/Engine union, другие домены и массовая DTO
миграция, production activation, N5, physical persistence, backend start и commits.
Переиспользуемость означает независимый generic механизм, не подключение новых consumers.
Cardinality fix не откатывать. Single signatures не менять. ТЗ не разрешает код:
после отдельного решения пользователя применяется implement-plan без нового файла плана.

Координатору и пользователю предъявляются конкретные решения:

- Принять общий `dataModel/commandEnvelope.py`, exact admission и Time-owned enum/union?
- Принять version 2 для двух NodeContract и continuation, без leaf bump?
- Принять отказ автоматической миграции неоднозначных v1 payload/checkpoints и определить
  судьбу старых запусков перед cutover, если такие запуски существуют?

До ответов exact API и compatibility policy остаются PROPOSED; никакой приёмки общей
цепочки или разрешения правок engine/nodes этот документ сам по себе не даёт.
