# Общий verifier union операций и доменное подключение

Статус: согласованы размещение, разделение ответственности, статическая глубина
проверки, момент подключения Time и имена методов; редакция 4, 2026-12-01.
ТЗ, не delivery-plan. Реализация, добавленная 2026-12-01, удалена по прямому
указанию пользователя вместе с её тестами и typing-конфигами. Ниже сохранено
описание контракта, не свидетельство наличия кода. Time/Engine не подключены.
Конкретизация API: TypeForm[T] и именованный PEP 695 alias; runtime первой
реализации принимает только PythonUnionValue. JSON API отложен до concrete caller.
Координатор: `01a218a4-bfc5-7012-b18b-8ed986cc786d`.
Правка ТЗ не разрешает runtime/test/config изменения, Engine delta или cutover.
Time fix независим от аудита повторов Snapshot.

## Решения пользователя и границы

Общий инструмент размещается в
`backend/app/application/commandContracts/commandContractVerifier.py`,
класс `CommandContractVerifier`. Владелец — архитектура application.
Нет импортов Time, Engine, Publication или DB.

Домен сам находит и объявляет свои unions операций, передаёт их инструменту
и отвечает за полноту подключения. Verifier не ищет операции по репозиторию,
не выводит назначение union из имени DTO и не сканирует все Input/Output Engine.
Самостоятельные вложенные unions операций домен также передаёт явно.

Согласованы разные публичные имена:

- `staticUnionVerify(...)` — проверяет именованные объявления unions до исполнения.
- `runtimeUnionVerify(...)` — проверяет конкретное значение по указанному union.

Прежнее публичное имя `verify` заменено. Обязательный NodeContractAdmission всех
NodeRegistry и schema admission в ExecutionSnapshotService из редакции 3 сняты.
Они не входят в текущий контракт. Обязательная маркировка всех некомандных
object unions также снята. Никаких изменений compile/restore/runner не требуется.

## Actual evidence и предел existing checks

Источники actual проверены при аудите
[путей валидации](validation-paths-duplication-audit-2026-12-01.md);
это evidence просмотренной версии, не обещание неизменности рабочего дерева.

| Источник относительно backend/app | Уже обеспеченная гарантия | Не обеспеченная гарантия |
|---|---|---|
| application/engine/contracts/nodeContract.py | I/O classes, identity/version, reads/calls/errors | Сохранение ветви командного JSON union |
| application/engine/registration/nodeRegistry.py | Node/executor binding, node id до mutation | Общая проверка discriminator |
| application/engine/runtime/graphs/graphCompiler.py | Связи и совместимость target bindings | Однозначность объявления command union |
| application/engine/runtime/validation/contractValidator.py | Ready model/immutable/nested validation; JSON admission | Восстановление утраченного исходного вида операции |
| application/engine/runtime/invocations/invocationCoordinator.py | Принимаемость сериализованного JSON | Равенство concrete variant до/после JSON |
| dataModel/annotationPolicy.py | Wire policy metadata и раскрытие aliases | Discriminator сам по себе |
| application/publication/contracts/resultBinding.py | Closed canonical terminal graph и manifest membership | JSON branch identity другого протокола |

Actual Time batch в просмотренной версии использовал untagged union8:
`dataModel/world/settings/timeOperations/batch.py`.
SettingsBatchInputMismatch.request повторно содержит batch.
SettingsBatchRefused.reason — некомандный union; его не требуется превращать в
командный или передавать как операцию только из-за нескольких object branches.
Владелец Time сообщил probe Update→Create; этот документ не выдаёт сообщение
за самостоятельно выполненный тест или доказательство production damage.

## Общая оболочка и owning декларация

Используется единственный предложенный в
[Time ТЗ](tz_time_settings_command_envelope.md)
`backend/app/dataModel/commandEnvelope.py::CommandEnvelope[K, C]`.
Второй envelope и отдельная таблица tag→DTO не создаются.
K — StrEnum, C — BaseModel. Обязательные поля без defaults:
`kind: StrictOnWire[K]`, `command: StrictOnWire[C]`.
Config: strict/frozen/extra=forbid/revalidate_instances=always.
В реализации wire metadata развёрнуты inline как Annotated с
WireFieldPolicy.STRICT_ON_WIRE: named generic StrictOnWire[C] в установленном
Pydantic 2.13.4 даёт circular-reference-schema для recursive C; metadata те же.
Конкретный вариант — один Literal enum member и один concrete DTO.
Домен владеет enum и именованным
`Annotated[union вариантов, Field(discriminator="kind")]`.
Этот alias — единственный источник mapping.

Envelope выполняет value admission штатными Pydantic validators.
Унаследованные model_validate/model_validate_json и serialization сохраняются.
Это не dispatcher, codec, factory или execute.

| Python input для выбранной специализации | Результат |
|---|---|
| Exact instance оболочки | Повторная проверка полей |
| dict оболочки с kind/command | Допуск через объявленную схему |
| Exact instance C в command | Повторная проверка owning DTO |
| dict в command | Проверка полей C |
| Другая специализация оболочки, subclass или foreign BaseModel | Отказ до structural normalization |
| Foreign DTO или subclass C в command | Отказ до structural normalization |

Exact guards относятся к модельным instances, не запрещают структурные dict.
Произвольные Mapping/attribute objects не добавляются как публичный ввод.
Нельзя обходить identity guard через vars/model_dump/JSON normalization.
Kind обязателен: enum member либо его точное Literal wire-значение; inference
по payload отсутствует. Missing/unknown/null kind, extras и invalid command
отвергаются. JSON kind определяет DTO, а не восстанавливает происхождение данных.
Strict JSON arrays→tuple допустимы, Python list coercion запрещён.
Forged/model_construct/model_copy не освобождают от проверки.

Value ошибки принадлежат Pydantic ValidationError. Single DTO не меняются.
Exact envelope guard использует wrap-validator до structural normalization.
В JSON admission envelope owning payload восстанавливается через его
model_validate_json: Python before-validator материализует массивы как list,
и без сохранения JSON mode strict tuple отвергается. Это поведение envelope,
не JSON API runtimeUnionVerify и не исправление Engine transport.
Настройки оболочки не доказывают revalidation вложенного payload — это отдельный
статический predicate ниже и отдельные forged fixtures.

## staticUnionVerify: вход, алгоритм, результат

Согласован логический вход: упорядоченный непустой перечень **именованных
union-объявлений домена**, с уникальными непустыми именами.
Передаётся сам Python type alias/annotation, включая Annotated discriminator,
а не instance, sample JSON, имя импорта или все модели Engine.

Предлагаемая форма операции:
`staticUnionVerify(self, request: CommandContractCheck) -> CommandContractCheckResult`.

Metadata размещается в `backend/app/dataModel/commandContracts/check.py`:

- CommandUnionDeclaration[T]: frozen in-process dataclass, annotation: TypeForm[T]
  из typing_extensions. Runtime guard требует TypeAliasType, пустые __type_params__
  и заданный module. name вычисляется как module + '.' + alias.__name__.
- CommandContractCheck: declarations — tuple CommandUnionDeclaration.
- CommandContractCheckResult: issues — tuple CommandContractIssue;
  computed ok равен отсутствию issues, отдельного status нет.

Python union alias не является `type[BaseModel]`. TypeForm[T] связывает declaration
с результатом; голый TypeAliasType этого не обеспечивает. Вход — concrete PEP 695
alias с Annotated внутри; закрытые generic aliases допускаются внутри payload.
CommandContractCheck — frozen dataclass с nonempty tuple и exact admission
CommandUnionDeclaration; computed names должны быть уникальны.
Для неоднородного tuple используется readonly CommandUnionMetadata Protocol:
annotation: TypeForm[object], name: str. Это erasure view только для static inspection;
runtime получает исходный CommandUnionDeclaration[T]. Metadata не является wire DTO.

Предлагаемая диагностика в `dataModel/commandContracts/issues.py`:
CommandContractIssueCode, CommandContractIssue с code, declaration name,
schema_path и message. Коды: OPEN_TYPE, UNTAGGED_RECORD_UNION,
INVALID_DISCRIMINATOR, INVALID_ENVELOPE, UNSUPPORTED_SCHEMA,
PAYLOAD_REVALIDATION_REQUIRED.

Согласованная унификация diagnostics (2026-12-02): schema_path —
tuple[CommandSchemaSegment, ...], discriminated union по kind двух owning POJO:
CommandSchemaFieldSegment(kind=FIELD, name: непустой StrictStr) и
CommandSchemaIndexSegment(kind=BRANCH | TYPE_ARGUMENT | PARAMETER, index: StrictInt >= 0).
CommandSchemaSegmentKind — StrEnum со значениями field, branch, type_argument, parameter.
Оба сегмента strict/frozen/extra=forbid/revalidate_instances=always, kind обязателен.
Пустой путь обозначает корень declaration. kind/command — FIELD, ветви любого union —
BRANCH, аргументы контейнера — TYPE_ARGUMENT, generic-параметры модели — PARAMETER.
Раскрытие alias не добавляет сегмент; declaration_name идентифицирует корневой alias.
declaration_name и message — непустые StrictStr.
Это типизированный адрес обхода, не CheckedPath: соответствие переходов конкретной
схеме обеспечивает verifier. POJO не импортирует/не разрешает alias и не проверяет
существование переходов. FieldPathError/ValidatedFieldPath и WireLocation не заменяются.
JSON schema_path теперь содержит объекты сегментов, старый массив скаляров не принимается.
Production-потребители не подключены; изменяются verifier и адресные тесты.
Issue относится к схеме, не runtime field error. Result/issue models —
strict/frozen/extra=forbid/revalidate_instances=always. In-process metadata —
frozen dataclasses, без Pydantic сериализации type objects.

Проверка каждого явно переданного union:

1. Раскрыть alias с generic substitution, сохранив Annotated/FieldInfo.
   Убедиться, что передано закрытое union-объявление вариантов операций.
2. Проверить явный общий строковый discriminator.
3. В каждой ветви проверить обязательное поле discriminator без default.
   Метка — конкретный Literal; у envelope специализации один enum member.
   Значения между ветвями не пересекаются.
4. Проверить concrete модели вариантов и payload DTO: нет незаполненных
   generic-параметров, широкого BaseModel/Any или неоднозначного union вместо
   concrete envelope payload.
5. Обойти достижимый payload graph через поля моделей, RootModel, containers
   и aliases. Проверить закрытость и revalidate_instances="always" у C и всех
   вложенных BaseModel. Отсутствие/never/subclass-instances —
   PAYLOAD_REVALIDATION_REQUIRED.
6. Проверить согласованное wire имя discriminator для validation/serialization
   aliases. Callable discriminator, opaque custom schema, unresolved reference
   и непроверяемая форма дают UNSUPPORTED_SCHEMA, а не молчаливый PASS.

Обход payload graph проверяет его типы/config, но **не объявляет каждый вложенный
union командным** и не навязывает ему command discriminator.
Самостоятельные вложенные unions операций — дополнительные явные declarations
того же домена. Если домен не передал такой union, гарантия его командного
discriminator отсутствует; verifier не обещает обнаружить omission автоматически.

Recursive resolved models допустимы: active stack останавливает цикл,
проверка остальных полей продолжается. Незавершённый visit не равен success.
Независимые ошибки собираются в стабильном порядке declarations/fields/branches
через existing ValidatorAggregationHelper с exact tuple (CommandContractIssue,).
Не добавлять новый framework агрегации.

Метод не создаёт samples, не выполняет команды и domain value validators.
Использует Pydantic schema metadata и existing alias helpers по применимости.
Canonical manifest traversal не копируется ради внешнего сходства:
у него другая гарантия. Exact поддержка schema forms доказывается fixtures.

Гарантия ограничена declared branch selection. Structurally корректная, но
семантически неверная пара create→Update обнаруживается owning tests.
JSON kind=create с общими полями корректно выбирает create: исходный объект
по таким данным установить невозможно.

## Поддерживаемая owning-аннотация: граница и ответственность

Решение пользователя от 2026-12-04: единица предлагаемого допуска — полная
owning-аннотация, а не отдельно разрешённый callback. Разделение ответственности
ниже согласовано. Затем пользователь выбрал вариант 1 — явный перечень полных
закрытых аннотаций — и разрешил продолжить порученную реализацию по API ниже.
Это не приёмка реализации или полного Engine-маршрута.

Для Time предмет допуска — `Key[R] = Annotated[RegistryKey[R], AfterValidator(_valid_key)]`.
Это не общий допуск произвольного `Annotated` или всех `AfterValidator`.
Контракт поддержки связывает базовую схему `RegistryKey[R]`, точную identity
callable и точный режим `AfterValidator`. Тот же callback на другой базовой
схеме не получает допуск. `R` — закрытый конкретный registry POJO (BaseModel);
проверяются его identity и закрытость, поля реестра не обходятся как payload команды.

| Ответственный | Граница ответственности |
|---|---|
| Владелец общего `RegistryKey` | Базовая схема и гарантии общего номинального типа; без зависимости от Time |
| Time | Полная owning-аннотация `Key[R]`, `_valid_key`, применимость ограничения snake_case и runtime-доказательства |
| Общая архитектура | Форма декларации поддержки и механизм проверки соответствия полной аннотации |
| Доверенная composition | Явное формирование и передача согласованного набора поддержки verifier; входная команда не расширяет набор |

Verifier не импортирует Time и не исполняет callback при статическом обходе.
Identity функции и сигнатура сами по себе не доказывают её runtime-поведение.
Owning проверки должны подтвердить Python- и JSON-admission фактической `Key[R]`:
точный тип успешного результата `RegistryKey` и прежнюю семантику ошибки на
невалидном значении. JSON проверяется из-за существующего Engine transport;
новый JSON API verifier не требуется. Замена `_valid_key` на `StringConstraints`,
ослабление guards и общий whitelist `AfterValidator` в это решение не входят.

Обязательные отрицательные примеры: неизвестный callback, одноимённая другая
функция, другой режим, неверная базовая схема, открытый `R`, подстановка
разрешённого callback в постороннюю аннотацию. При конкретизации механизма нужно
учесть metadata внутри `Annotated` и вынесенную Pydantic в `model_fields`,
сохраняя состав и порядок metadata и подстановку generic-параметров.

Time по-прежнему предъявляет свой command union; отказ сохраняет полную schema
диагностику и останавливает подключение до registry mutations. Single DTO,
diagnostic JSON, Engine transport и Snapshot-контракты этим решением не меняются.

### Принятый API: явные закрытые формы (вариант 1, 2026-12-04)

Модуль `backend/app/dataModel/commandContracts/annotationSupport.py`:

```python
@dataclass(frozen=True)
class RegistryKeyAnnotationSupport:
    annotation: TypeForm[object]

@dataclass(frozen=True)
class CommandAnnotationSupport:
    registry_keys: tuple[RegistryKeyAnnotationSupport, ...] = ()
```

Constructor injection:

```python
CommandContractVerifier(
    *, annotation_support: CommandAnnotationSupport = CommandAnnotationSupport(),
)
```

При создании проверяются точные классы деклараций, настоящий immutable tuple
и полная форма каждой аннотации: точный `RegistryKey`, закрытый concrete registry
POJO owner, точный `AfterValidator` и поддерживаемые metadata. Неподдерживаемые
формы и незакрытые параметры отклоняются. Конфигурация фиксируется для экземпляра
verifier; входные команды и `CommandContractCheck` её не расширяют.

Дубликаты полной формы, включая запись через разные aliases, дают `ValueError`,
без молчаливого удаления повторов. Разные полные формы одного owner допустимы:
`Key[ConcreteRegistry]` и форма с внешним `StrictOnWire` перечисляются отдельно.
Открытый generic-шаблон и автоматический поиск разрешений в проверяемом union
не используются.

Декларация поддержки и проверяемое поле сопоставляются одним внутренним механизмом
раскрытия aliases/generic-подстановок с учётом metadata в `Annotated` и
`model_fields`. Сравниваются identity базы и owner, точные классы metadata и их
значимые параметры, identity callback, состав и порядок metadata. Сортировка,
удаление повторов и игнорирование дополнительных обёрток недопустимы.
Эквивалентные представления после обработки Pydantic должны совпадать;
неоднозначные и неподдерживаемые формы отклоняются. Это доказывается адресными
тестами, а не только сравнением строковых представлений аннотаций.

Ошибка конфигурации — `TypeError`/`ValueError` при создании, несовпадение
проверяемой схемы — существующие `UNSUPPORTED_SCHEMA`/`OPEN_TYPE` в полном result.
Пустой набор сохраняет отказ для неподдерживаемых owning validators.
Сигнатуры `staticUnionVerify`/`runtimeUnionVerify`, request/result и diagnostic JSON
сохраняются. Доверенный набор явно создаёт Time в `admit_time_contracts()`.

Текущий найденный production caller —
`application/worldData/timeSettings/contractAdmission.py::admit_time_contracts`;
оба входа регистрации Time используют его. Time admission и полный Engine-маршрут
остаются OPEN; принятие этой границы не означает приёмку production DAG.

## runtimeUnionVerify: отдельная runtime операция

Согласованы имя и назначение: `runtimeUnionVerify(...)` проверяет конкретное
значение по указанному union во время исполнения.
Метод использует существующий Pydantic union admission и validators envelope/DTO,
не реализует второй алгоритм выбора варианта и не вызывает staticUnionVerify
при каждом value admission. Домен передаёт объявление, прошедшее статический
допуск в текущем runtime.

Runtime-метод не исполняет команду, не проверяет authority/DB/state,
не запускает Time pipeline, не кэширует результаты команд.
Ошибки значений не смешиваются со schema issues статического метода.
Он не подключается автоматически поверх существующих Time/Engine checks.

Сигнатура первой реализации:
`runtimeUnionVerify[T](self, declaration: CommandUnionDeclaration[T], value: PythonUnionValue) -> T`.
PythonUnionValue — frozen in-process dataclass с value: object (недоверенный ввод).
Метод использует TypeAdapter[T](declaration.annotation).validate_python(strict=True).
JSON carrier/API не поставляется. Ошибки значений — Pydantic ValidationError;
неправильный metadata/carrier — TypeError/ValueError, не schema result.
Создание TypeAdapter может выполнять внутреннюю schema compilation Pydantic;
отсутствие повторного staticUnionVerify не означает отсутствия всех schema checks.
Автоматического gate static→runtime нет: домен обязан проверить static result.ok
и остановить подключение при отказе. Никакой cache/token/lifecycle не добавляется.

## Доменное подключение и lifetime

Time сам передаёт свой именованный command union в staticUnionVerify **один раз
при подключении доменных контрактов, до исполнения команд**.
Отказ останавливает подключение с полной schema диагностикой.
Точный owning composition caller и carrier отказа должны быть указаны при
сверке подключения; verifier не импортирует Time и не выбирает этот caller.

Порядок: declaration metadata admission → staticUnionVerify → успешное
подключение → existing value admission → existing execution.
Домен обеспечивает, что используемые им command unions перечислены, включая
самостоятельные вложенные операции. Проверка root Input/Output/state целиком
не подменяет этот перечень. Fixtures подтверждают использование одного owning
alias в batch, mismatch и continuation без второго mapping.

Декларации неизменны в течение runtime. При новом runtime подключение повторяется.
Никаких persisted approvals/version protocols/checkpoint migrations.
Не требуются singleton, общий cache успешных схем или новый certificate.
Локальные visited/active sets одной проверки допустимы как часть обхода.
Compile/restore и Snapshot extension сохраняют existing проверки; общий verifier
не добавляется в эти пути данным ТЗ. Existing authority/lifecycle guards не
отменяются результатом staticUnionVerify.

## Ответственность и критерии приёмки

| Класс/группа | Владелец, допустимые зависимости и эффекты | Отказ в приёмке |
|---|---|---|
| CommandEnvelope | Архитектура dataModel; pure value admission через Pydantic | Domain mapping, dispatcher, IO, foreign instance normalization |
| Owning enum/alias/DTO | Домен; смысл операций и единственный mapping | Второй mapping, непроверенная semantic пара |
| CommandUnionDeclaration/CommandContractCheck | Архитектура; metadata именованных declarations | Подмена annotation модельным root, Any без закрытого контракта, traversal в POJO |
| Issue/IssueCode/CheckResult | Архитектура; schema relation diagnostics | Дублирование runtime field error или независимый status |
| CommandContractVerifier.staticUnionVerify | Архитектура application; pure schema inspection | Domain imports, sample execution, auto-discovery всех unions |
| CommandContractVerifier.runtimeUnionVerify | Архитектура application; Pydantic value admission | Повтор schema traversal на value, dispatch/IO, неопределённый public Input/Output |
| Owning composition caller | Домен; явный перечень и отказ до подключения | Пропуск command union, исполнение после отказа |
| ValidatorAggregationHelper | Existing validation; сбор готовых concrete issues | Новая семантика ошибок внутри helper |
| Engine contracts/registry/compiler/runner/restore | Existing обязанности без изменений | Необъявленный новый глобальный admission либо удаление value/version checks |
| PublicationResultBinding/CanonicalCodec | Existing canonical protocol без изменений | Выдача canonical membership за JSON branch identity |

Публичная граница — два именованных метода общего инструмента; обход схемы —
его private implementation, не новый открытый pipeline.
Домен вызывает общий архитектурный validation helper, а не операции другого
предметного домена. Helpers не оркестрируют domain execution.
DAG остаётся владельцем ветвления и запуска операций; скрытых оркестраторов,
прямых вызовов предметных операций между доменами и новых стадий не добавлять.
Утверждённый порядок Time из tz_time.md/Time proposal сохраняется.
Чтение/запись/удаление domain data/settings и storage CRUD здесь отсутствуют.

Schema diagnostics должны пройти сверку с existing POJO ошибок отношений;
прежнее описание отличия от FieldPathError/WireShapeIssue — основание для
проверки, не автоматический PASS отсутствия дублирования.
Missing evidence по mandatory criteria означает OPEN/отказ приёмки, а не
разрешение реализации по общей идее.

## Матрица проверок

| Случай | staticUnionVerify | Runtime/owning evidence |
|---|---|---|
| Явно переданный untagged Time union | UNTAGGED_RECORD_UNION | Контроль прежней потери Update |
| Duplicate/missing/wide/default tags | INVALID_DISCRIMINATOR/INVALID_ENVELOPE либо schema construction failure | Подключение не завершено, команд не исполнять |
| Open generic/Any payload | OPEN_TYPE | Ноль effects |
| Nested payload с revalidate never | PAYLOAD_REVALIDATION_REQUIRED | Forged nested instances не обходят admission |
| Foreign DTO при корректной schema | Schema success возможен | Envelope ValidationError до normalization |
| Ошибочный semantic mapping | Schema success возможен | Owning mapping fixture FAIL |
| Самостоятельный вложенный command union | Проверяется как explicit declaration | Owning completeness fixture |
| Домен не передал command union | Нет гарантии его проверки | Ошибка полноты owning подключения |
| Некомандный result union | Нет глобального command-discriminator требования | Existing owning value policy |
| Корректный command union | Success | Exact type/value/order после JSON |
| JSON kind=create с общими полями | Structurally допустим | Происхождение исходного DTO не восстанавливается |

Общие fixtures: aliases/generics/Annotated/recursive models; независимые ошибки
в нескольких declarations; стабильные paths; no effects; unsupported forms;
foreign/subclass/model_construct/model_copy; Python/JSON различия.
Time fixtures: все варианты, single/mixed many, mismatch request/indices,
continuation target/key, прежний refusal index и полные roundtrip значения.
Static proof не заменяет тесты custom validators/serializers.

## Остаток согласования и scope

Согласованы пользователем: размещение общего класса, domain-owned discovery,
явный union input, статическая глубина, отдельные имена методов и однократное
подключение Time с отказом при schema errors.
Metadata/runtime API конкретизированы TypeForm[T] и PythonUnionValue.
Принято пользователем 2026-12-02: Time проверяет alias до первой регистрации
любой Time-ноды. Оба entry points register_time_nodes и register_time_settings_nodes
обеспечивают проверку без обхода и без повторной проверки одного подключения.
Отказ останавливает подключение до registry mutations. Owning типизированный
exception подключения Time содержит полный CommandContractCheckResult;
registration signatures сохраняют возвращаемый None. Это не runtime error команд
и не общий gate/service. Generic Engine и verifier не изменяются.
Пользовательское согласование перечисленного не распространяется автоматически
на неуточнённые API детали.

OUT: обязательный NodeRegistry admission, Snapshot constructor delta,
Time versions/cutover, single DTO migration, storage/N5/activation,
transport/lifecycle/recovery redesign, universal dispatcher, backend и commits.
Time ТЗ этим изменением не переписывается; устаревшие ссылки на прежний API
в связанных документах подлежат адресной owning сверке перед реализацией.
