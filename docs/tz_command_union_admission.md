# Общий механизм идентичности команд и локальная проводка

Статус: PROPOSED / OPEN, редакция 3, 2026-12-01. ТЗ, не delivery-plan.
Переписано по требованию пользователя: общая реализация принадлежит архитектуре,
конкретная декларация и проводка — месту применения, по устройству каскада.
Runtime/test/config правки не разрешены. Time fix независим и не ждёт этого ТЗ.
Координатор: `01a218a4-bfc5-7012-b18b-8ed986cc786d`. Независимый reviewer не
заменяет координатора и решение пользователя. Пути ниже относительно корня.

## Проверенный архитектурный образец

| Actual каскад | Ответственность | Предлагаемый аналог |
|---|---|---|
| `backend/app/dataModel/cascade/cascadeSpec.py`: Cascade/Channel/Link | Общий язык деклараций | Общий CommandEnvelope и правила его конкретизации |
| `backend/app/dataModel/locations/context/locationContext.py`, cascadeParams.py | Доменные параметры и ось | Owning enum и Literal specialization union |
| `backend/app/application/cascade/contextResolver.py`: extend | Общая реализация по декларациям | Общий envelope admission через Pydantic |
| `backend/app/application/cascade/locationScope.py`: settlement_context/district_context | Конкретные POJO/Link/rng и вызов на границе | Consumer выбирает конкретные корни и вызывает общий verifier |
| `backend/app/dataModel/cascade/cascadeVerify.py`: verify_cascade_contract | Общая проверка деклараций | Общая проверка identity и закрытости вариантов |

Аналогия относится к разделению обязанностей. Каскад не используется для команд.
Actual contextResolver имеет доменные callable bindings и import LocationContext:
не выдавать его за полностью изолированное ядро. Командному механизму bindings
методов не нужны: он не исполняет команды. Найденные вызовы cascade verifier в
contract tests не доказывают обязательный production admission всех callers.

## Actual защиты и конкретный пробел

| Проверенный источник | Гарантия и предел |
|---|---|
| `backend/app/application/engine/contracts/nodeContract.py` | __post_init__ проверяет I/O classes, identity/version, reads/calls/errors; не wire branch identity |
| `backend/app/application/engine/registration/nodeRegistry.py` | _register проверяет binding/node/id, затем пишет NodeRegistration; recursive schema identity check отсутствует |
| `backend/app/application/engine/runtime/validation/contractValidator.py` | Ready instance, immutable, nested validation; parse_json доверяет выбору Pydantic. Уже декодированный Create не выдаёт потерянный Update |
| `backend/app/application/engine/contracts/invocation/continuationContract.py`, inputWait.py | Дополнительные state/input/intermediate корни |
| `backend/app/dataModel/annotationPolicy.py` | StrictOnWire/EnumWire и раскрытие aliases — import policy, не discriminator |
| `backend/app/application/publication/contracts/resultBinding.py` | Recursive closed terminal schema/manifest check, Any/TypeVar/aliases/Annotated/models/dataclasses. Это canonical membership, не JSON union identity |
| `backend/app/encoding/canonicalCodec.py`, `backend/app/dataModel/encoding/schemaManifest.py` | Canonical type ids не добавляют identity в JSON |
| `backend/tests/validation/test_contract_hygiene.py` | AST bare str в *_kind/*_type; commands без tag не выявляет |
| `backend/tests/dag_typing/registry/test_validation.py` | Ready/JSON/forged/immutable, schema-before-semantics; не universal roundtrip proof |
| `backend/app/application/engine/runtime/dag/context/catalogSnapshot.py` | Id/version/class checks; lookup не выполняет schema revalidation |

Actual `backend/app/dataModel/world/settings/timeOperations/batch.py` содержит
untagged union8. SettingsBatchInputMismatch.request повторно содержит batch;
SettingsBatchRefused.reason — некомандный union. Переданный контекст сообщает
pure probe Update→Create/refusal→success; здесь probe не запускался. Production
damage не доказан. Engine не является источником отсутствующего wire identity.

## Общая декларация и runtime поведение

Используется один предложенный в [Time ТЗ](tz_time_settings_command_envelope.md)
`backend/app/dataModel/commandEnvelope.py::CommandEnvelope[K, C]`.
Второго envelope не создавать; Time документ не изменять.
Владелец — архитектура dataModel. K: StrEnum, C: BaseModel.
Обязательные поля без defaults: kind: StrictOnWire[K], command: StrictOnWire[C].
Config: strict/frozen/extra=forbid/revalidate_instances=always.
Публичная специализация: один Literal enum member и один concrete DTO.
Домен объявляет свой enum и Annotated[union специализаций,
Field(discriminator="kind")]. Этот alias — единственный tag→DTO mapping;
отдельный registry/table с теми же парами запрещён.

Общий runtime алгоритм находится в валидаторах envelope, вызываемых штатным
Pydantic admission, включая вложенные поля. Публичные операции — унаследованные
model_validate(obj, ...) -> Self, model_validate_json(json_data, ...) -> Self
и сериализация. Второго codec, factory, dispatcher или execute нет.
Python admission для выбранной конкретной специализации допускает:

| Вход | Допуск |
|---|---|
| Внешняя оболочка: экземпляр точной специализации | Повторная валидация; identity не заменяет проверку полей |
| Внешняя оболочка: структурный dict с kind и command | Валидация в выбранную специализацию; на owning union kind выбирает ветвь |
| command: экземпляр точного C | Повторная валидация owning DTO |
| command: структурный dict | Валидация полей в C по его owning validators |
| Внешняя оболочка: другая специализация, её subclass или чужой BaseModel | Отказ до преобразования модели в dict |
| command: чужой DTO или subclass C, даже с одинаковыми полями | Отказ до structural normalization |

Exact identity относится к входам-экземплярам моделей, а не запрещает структурные
dict. Произвольные Mapping/объекты с атрибутами не являются дополнительным
публичным способом ввода. Не применять model_dump/vars/JSON roundtrip к чужому
DTO, чтобы обойти identity check. Kind обязателен: точный enum member или его
точное строковое Literal wire-значение, без inference по command.
Missing/unknown/null kind, лишние поля и invalid command отвергаются.
JSON kind выбирает DTO; словарь с полями, допустимыми для двух DTO, интерпретируется
согласно явному kind, его предполагаемое происхождение не восстанавливается.
Приёмка: проверить обе допустимые формы оболочки и command, сочетание dict
оболочки с exact C, foreign/subclass в том же dict и неправильную специализацию;
допустимые формы дают одинаковые тип/значения, запрещённые — ValidationError.
Strict JSON arrays→tuple допустимы; Python list coercion запрещён.
Forged/model_copy не должны обходить проверки. Config оболочки не доказывает
revalidation всего payload graph: CommandContractVerifier._check_payload_graph
обязан проверить C и все достижимые вложенные BaseModel на
revalidate_instances="always". Отсутствие/never/subclass-instances — отказ
PAYLOAD_REVALIDATION_REQUIRED до допуска специализации. Проверка относится к
payload envelope, не навязывается всем некомандным моделям. Непрозрачная custom
schema не даёт PASS; owning fixtures отдельно проверяют validators/serializers.
Value error — существующий Pydantic ValidationError. Single DTO не меняются.

## Общая проверка деклараций

Предлагается `backend/app/application/commandContracts/commandContractVerifier.py`
с классом `CommandContractVerifier` и публичным методом
`verify(self, request: CommandContractCheck) -> CommandContractCheckResult`.
Владелец — архитектура application. Нет импортов Engine/Time/publication/DB.
Внутренний `_visit` — частный обход одной проверки, не новый traversal framework.

Metadata POJO в `backend/app/dataModel/commandContracts/check.py`:

- CommandContractRoot: name: StrictStr, model: type[BaseModel]. Model — concrete
  Python class; это metadata, не сохраняемый wire payload.
- CommandContractCheck: roots: tuple[CommandContractRoot, ...], непустой tuple
  с уникальными именами. Порядок задаёт порядок diagnostic roots.
- CommandContractCheckResult: issues: tuple[CommandContractIssue, ...]; computed
  ok равен отсутствию issues, независимого status нет.
- CommandContractIssue в issues.py: code: CommandContractIssueCode,
  root: StrictStr, schema_path: tuple[StrictStr, ...], message: StrictStr.
  Code — StrEnum: OPEN_TYPE, UNTAGGED_RECORD_UNION, INVALID_DISCRIMINATOR,
  INVALID_ENVELOPE, UNSUPPORTED_SCHEMA, PAYLOAD_REVALIDATION_REQUIRED.
  Path: field/items/branch position.

Все модели frozen/strict/extra=forbid/revalidate_instances=always.
Issue описывает отношение типов схемы, не ошибку поля runtime значения.
Существующие FieldPathError/ValidatedFieldPath и WireShapeIssue описывают другие
границы; их reuse здесь потребовал бы фиктивного field path или import code.
Новый schema issue не дублирует их семантику. Сбор — существующий
ValidatorAggregationHelper с exact admitted tuple (CommandContractIssue,).
Не менять существующие owning diagnostics Engine и не переносить их в этом ТЗ.

Verifier не реконструирует instances и не запускает domain validators на samples.
Использует Pydantic resolved fields/FieldInfo/compiled schema и существующее
раскрытие wire aliases. PublicationResultBinding traversal не копируется:
он требует canonical manifest membership, а здесь другая гарантия. Пробел,
обосновывающий узкий новый обход: в проверенных слоях нет общего verifier
JSON variant identity. Не заявляется исчерпывающий аудит всех validation модулей.

## Защита от забытого marker

Один Command marker недостаточен: его можно забыть. В переданных корнях verifier
независимо от marker проверяет каждый union с двумя или более JSON-object
альтернативами: обязательное общее wire поле, непересекающиеся Literal значения,
явный Pydantic discriminator. CommandEnvelope дополнительно требует один enum
member на специализацию и один закрытый concrete payload. Обычным tagged results
envelope не нужен; несколько непересекающихся Literal у одной result ветви допустимы.

Цена: ограничение касается и некомандных object unions в проверяемом корне.
По одинаковым структурным объявлениям нельзя восстановить доменное намерение.
Это предложение пользователю, не уже утверждённая глобальная политика.
Scalar unions, Optional одного record, shape-disjoint record/scalar допустимы.
Nullable/scalar branches не освобождают несколько object branches от проверки.
Any/BaseModel/open generic/object-shaped mapping/custom opaque schema не дают
обхода: OPEN_TYPE/UNSUPPORTED_SCHEMA. Unknown form не проходит молча.

Обход включает model fields, RootModel, container values/items, union branches.
Aliases раскрываются с generic substitution; Annotated/FieldInfo сохраняются.
Не полагаться на имя commands. Visited key — concrete specialization; active
stack останавливает циклы, остальные поля проверяются. Recursive resolved model
допустим; unresolved ref/alias cycle — отказ. Wire serialization/validation aliases
discriminator должны совпадать; default tag не заменяет required field.
Callable discriminator/непрозрачная custom schema — UNSUPPORTED_SCHEMA.
После ошибки собрать независимые ошибки других полей/корней в стабильном порядке.

Proof ограничен declared branch selection. Ошибочная semantic пара tag→DTO
может быть structurally корректной: её проверяют owning fixtures. JSON kind=create
с общими create/update полями валиден как create; исходный DTO узнать невозможно.

## Локальное подключение Engine

Отдельно согласуемый Engine delta:
`backend/app/application/engine/registration/nodeContractAdmission.py::NodeContractAdmission`.
Метод `validate[I: BaseModel, O: BaseModel, E: NodeError](self,
contract: NodeContract[I, O, E]) -> CommandContractCheckResult`.
Он строит request и вызывает общий verifier. Локальный адаптер не обходит типы,
не проверяет discriminator и не содержит domain mapping.

Порядок корней: input_type, output_type, error_types в объявленном порядке,
continuation.state_type, input_wait.input_type/intermediate_type. Declared
reads/calls также подлежат admission: reads[i].ref.output_type;
calls[i].input_type, output_type, error_types[j]. Сравнение target binding
остаётся в существующем GraphCompiler._validate_graph; verifier не заменяет его.

Порядок _register: existing node/binding/id checks → NodeContractAdmission →
запись NodeRegistration. При отказе registry неизменен, executor/node не создаются.
Локальный `NodeContractAdmissionError(TypeError)` в том же Engine модуле содержит
result: CommandContractCheckResult. Это registration fault, не domain NodeError
и не retryable LLM error. Runtime ContractValidator сохраняет прежнее поведение;
новый общий traversal внутрь него не добавляется.

Решение пользователя: схемы проверяются однократно при подключении контрактов,
до первого исполнения. Они неизменны в течение runtime приложения. Cold admission
работает без values/IO. _register проверяет только добавляемый контракт, не весь
накопленный registry. Compilation и restore используют уже принятые bindings;
повторный schema traversal на этих путях запрещён. Проверки graph relationships,
совместимости id/version и поступающих значений остаются самостоятельными.
Не вводить persisted approval, новый version protocol или checkpoint migration.
Другие consumers подключают свои корни тем же общим verifier, без Engine imports.
Один экземпляр verifier на runtime composition хранит успешные результаты для
конкретных schema types/specializations и контекста правила (обычный root либо
envelope payload). Общие вложенные схемы повторно не обходятся. Ошибки не
кэшируются, чтобы не терять root/path диагностик; незавершённый cyclic visit не
считается успехом. Id/version не заменяет identity конкретного типа.

## Ответственность и проверяемый отказ

| Класс/группа | Владелец и обязанность | Приёмка отклоняется при |
|---|---|---|
| CommandEnvelope | Архитектура dataModel: общее value admission | Domain imports, dispatcher, IO, foreign DTO admission |
| Owning enum/alias/DTO | Домен: meaning/mapping; single DTO прежние | Второй mapping, непроверенная semantic пара |
| Root/Check | Архитектура: metadata roots | Engine dependency, неуникальные имена |
| IssueCode/Issue/CheckResult | Архитектура: schema diagnostics | Подмена runtime field errors, противоречивый status |
| CommandContractVerifier | Архитектура application: общий schema алгоритм | Domain knowledge, effects, permissive unknown form |
| ValidatorAggregationHelper | Existing validation: сбор готовых issues | Новая семантика или несогласованный порядок |
| NodeContractAdmission/AdmissionError | Engine: локальные корни и refusal | Копирование алгоритма, потеря typed issues |
| NodeRegistry/NodeContract/ContinuationContract/InputWaitContract | Engine: declarations и binding admission | Пропущенный корень, запись до success |
| Runtime ContractValidator/CatalogSnapshot | Existing value/identity guards | Старые checks выданы за новую гарантию |
| PublicationResultBinding/CanonicalCodec | Existing publication/encoding без изменений | Manifest навязан JSON consumers |

Новые операции pure; CRUD хранения/настроек не нужны. Public API не раскрывает
_visit/Pydantic internals/domain algorithms. Порядок: metadata admission →
existing value admission → existing execution. DAG сохраняет ветвление;
прямых междоменных вызовов и скрытой оркестрации нет. Доменных стадий не добавлять.
Утверждённый Time порядок из tz_time.md/Time proposal не меняется.

## Сводная таблица размещения, методов и приёмки ответственности

Пути этой таблицы относительно `backend/app/`. Новые имена — точный proposal,
а не свободные варианты реализации. Изменение распределения требует повторной
приёмки. **Любое смешение обязанностей строк → FAIL**, даже если happy-path тесты
проходят. Проверять imports, тела методов, вложенные calls и отрицательные tests.

| Папка / модуль | Класс и метод | Единственная ответственность | Способ приёмки; признак FAIL |
|---|---|---|---|
| dataModel/commandEnvelope.py | CommandEnvelope.model_validate / model_validate_json (унаследованные), внутренний _validate_payload_identity | Проверка конкретного envelope/value и exact Python identity | Foreign/subclass/forged negative fixtures; FAIL при domain mapping, dispatch, IO |
| dataModel/<owning-domain>/… | Owning enum и union alias, методов нет | Одна декларация tag→DTO | Сверка всех пар с owning fixtures; FAIL при второй таблице или копии envelope |
| dataModel/commandContracts/check.py | CommandContractRoot, CommandContractCheck; model validation | Структура metadata request, уникальные непустые root names | Negative duplicate/empty roots; FAIL при обходе payload типов внутри DTO |
| dataModel/commandContracts/issues.py | CommandContractIssueCode, CommandContractIssue; model validation | Готовая schema relation диагностика | Exact code/root/path fixture; FAIL при вычислении решения или сохранении payload values |
| dataModel/commandContracts/check.py | CommandContractCheckResult.ok | Производный результат issues.empty | Проверить эквивалентность; FAIL при независимом mutable status |
| application/commandContracts/commandContractVerifier.py | CommandContractVerifier.verify | Порядок проверки корней и сбор результата | Несколько ошибок разных корней, стабильный порядок; FAIL при consumer/domain imports или запуске samples |
| тот же модуль | CommandContractVerifier._visit | Рекурсивное раскрытие типов, aliases, containers и cycles | Recursive/generic/Annotated fixtures; FAIL при собственной политике исполнения команд |
| тот же модуль | CommandContractVerifier._check_union | Проверка wire разделения альтернатив | Missing/duplicate/wide/aliased tag matrix; FAIL при эвристике по именам DTO |
| тот же модуль | CommandContractVerifier._check_envelope | Закрытая специализация tag/payload | Open generic и union payload refusal; FAIL при знании Time enum |
| тот же модуль | CommandContractVerifier._check_payload_graph | Требование revalidate_instances=always для C и вложенных моделей | Nested never fixture → PAYLOAD_REVALIDATION_REQUIRED; FAIL при переносе этой проверки caller-у |
| dataModel/validation/diagnostics/validatorAggregationHelper.py | ValidatorAggregationHelper.add / snapshot | Existing сбор готовых concrete issues | Несколько независимых issues; FAIL при создании schema/domain решений helper-ом |
| application/engine/registration/nodeContractAdmission.py | NodeContractAdmission.validate | Преобразовать все NodeContract roots в CommandContractCheck и вызвать verifier | Spy проверяет точные roots и единственный verify; FAIL при своём traversal/discriminator logic |
| тот же модуль | NodeContractAdmissionError.__init__ | Сохранить отказ как typed result | Проверить result identity/content; FAIL при потере issues или retry policy |
| application/engine/registration/nodeRegistry.py | NodeRegistry._register | Admission binding до записи registry | Refusal → неизменные ids, zero factory/executor calls; FAIL при частичной регистрации |
| application/engine/runtime/graphs/graphCompiler.py | GraphCompiler.precompile / compile | Existing graph validation и compilation на принятых bindings | Spy: ноль вызовов schema verifier; FAIL при повторном schema admission |
| application/engine/runtime/invocations/checkpointCodec.py | CheckpointCodec.decode / restore | Existing registry/version и value checks, затем lifecycle | Version refusal до lifecycle; ноль schema verifier calls; FAIL при повторном обходе схем или частичном restore |
| application/engine/runtime/invocations/sessionFrame.py | SessionFrame.restore | Existing whole-set comparison и восстановление values | Version mismatch без partial success; FAIL при повторном schema admission |
| application/engine/runtime/dag/lifecycle/executionSnapshotService.py | ExecutionSnapshotService.__init__ | Однократно подключить extension.snapshot_type к общему verifier, если extension есть | Неверная schema отвергается при создании service; FAIL при переносе проверки в decode/restore |
| тот же модуль | ExecutionSnapshotService.decode / restore | Existing version/value/lifecycle checks | Spy: ноль schema verifier calls; FAIL при повторном обходе схем |
| application/engine/runtime/validation/contractValidator.py | ContractValidator.validate / parse_json / validate_error | Existing value admission | Existing tests сохраняются; FAIL при добавлении своей schema policy или mapping |
| application/engine/runtime/dag/context/catalogSnapshot.py | CatalogSnapshot.record / node_error | Existing binding/class lookup | Existing identity tests; FAIL при выдаче lookup за schema admission |

Snapshot extension передаётся в общий verifier отдельным CommandContractRoot
`extension` при создании ExecutionSnapshotService: это не поле NodeContract и не
обязанность NodeContractAdmission. Service получает общий runtime verifier через
constructor dependency; при refusal constructor поднимает NodeContractAdmissionError
с полным result. В dataModel helpers не импортировать Engine. Нового преобразования
schema errors внутри CheckpointCodec/SessionFrame не требуется: там schema admission
больше нет. Existing restore errors и их масштаб сохраняются.

Lifetime: успешный schema admission действует весь runtime неизменной декларации.
При обновлении кода новый runtime заново подключает и проверяет контракты; результаты
между запусками не сохраняются. Runtime monkeypatch схем не поддерживается и не
является основанием для повторных проверок compile/restore. Node creation/rules/
lifecycle/domain effects не входят в общий verifier. Прямое ручное создание
ExecutionPlan за поддержанными compiler/restore путями не получает гарантию;
architecture test должен выявлять production callers такого обхода.

Таблица задаёт расширенный Engine delta для отдельного согласования; наличие
описания не разрешает runtime изменения. Полный consumer/compatibility inventory
и аудит diagnostics остаются условиями окончательной приёмки.

## Rejection matrix

| Случай | Structural check | Value/fixture проверка |
|---|---|---|
| Исходный Time union8 без marker | UNTAGGED_RECORD_UNION | Контроль прежней потери Update |
| Duplicate/missing/wide tags | INVALID_DISCRIMINATOR/INVALID_ENVELOPE либо ранний Pydantic schema error | Registry неизменен |
| Open generic/Any payload | OPEN_TYPE | Zero effects |
| Foreign Python DTO при правильной схеме | Schema success возможен | Envelope ValidationError до normalization |
| Owning alias ошибочно create→Update | Schema success возможен | Expected mapping fixture FAIL |
| Nested command в state/mismatch output/error/wait | Те же checks | Fixture на каждый корень |
| Корректный tagged envelope union | Success | Exact type/tag/value/order roundtrip |
| Tagged result union | Success | Envelope не требуется |
| Scalar/Optional/shape-disjoint union | Допустим | Не universal semantic proof |
| Bare object result union | Refusal в включённом корне | Без автоматической миграции |
| JSON kind=create, общие create/update поля | Success как create | Происхождение не восстановить |

Owning fixtures: все варианты, single и mixed Many с повторениями, mismatch
request/indices, refusal на прежнем индексе, полные значения и порядок после JSON.
Общие fixtures: aliases/generic/Annotated/recursive models, несколько независимых
ошибок в порядке, zero next-stage effects, foreign DTO/subclass/model_construct/
model_copy, Python list refusal/JSON tuple admission. Schema proof и fixture
roundtrip — разные проверки; fixtures не доказывают все произвольные validators.

## Совместимость и предел приёмки

Выбран единый контракт включения: обязательный admission всех NodeRegistry
после полного compatibility inventory и отдельного разрешения пользователя.
Выборочного runtime opt-in, baseline skip или обходного permissive registry нет.
Публичная сигнатура `NodeRegistry.__init__(self) -> None` сохраняется: параметра
режима нет, единственное целевое поведение по умолчанию — обязательный admission.
Граница действия — каждый register_python/register_resumable/register_llm через
общий _register во всех assemblies. «Локальная проводка» означает Engine adapter
общего механизма, а не выборочное включение проверки. Условие «после inventory»
определяет разрешение поставки изменения, не runtime branch или скрытый флаг.
Прежнее предложение локального rollout выбранных assemblies отменено.
Приёмка: любой из трёх registration методов с нарушающим контрактом даёт отказ
и неизменный registry независимо от assembly; bypass или assembly exception — FAIL.
До согласования включения механизм остаётся proposal; это не обещание защиты
существующего runtime. Если inventory потребует массовой миграции, её не делать
в этом scope: включение остаётся OPEN до отдельного решения. Envelope value
admission без cold schema admission не защищает bare union.

Найденный impact: Time batch/mismatch/refusal, Engine Python/resumable/LLM,
continuation/wait/reads/calls, catalog restore; publication имеет другой codec.
SettingsBatchRefused.reason показывает цену ограничения object unions.
Полный список production/test registrations, compiled/restore bypass и custom
schemas не построен. Поэтому Engine интеграция не принята.

OUT: Time fix/versions, single DTO migration, storage/N5/activation,
generic-bound Snapshot migration, transport/lifecycle/recovery redesign,
universal dispatcher, backend start, commits. Time документ не менять.

Независимая приёмка проверяет actual аналогию каскада, общий декларативный/runtime
механизм и локальную проводку, POJO responsibilities, matrix, marker-free tradeoff,
три запрета DAG и неизменность порядка. Missing evidence означает OPEN/FAIL.
Координатору/пользователю: принять object union ограничение, public API,
Engine delta и scope включения. Никакое решение здесь не prerequisite Time fix.
