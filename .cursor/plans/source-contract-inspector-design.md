# SourceContractInspector — собственный registration contract

2026-12-12. OWNER PROPOSAL после повторного ревью; runtime отсутствует. Это internal composition check, не новый public proof request, wire registration или error framework. Обязанность — проверить декларацию SourceObjectContract относительно owning model и уже выбранного typed identity selector. Scalar/key admissibility относится к owning key adapter регистрации; inspector не дублирует его и не проверяет значения instances.

## Классы, поля и методы

Каждый класс в своей папке. Application root A = `backend/app/application/worldData/sourceVersioning`; dataModel root D = `backend/app/dataModel/sourceVersioning`.

| Класс / точный target файл | Поля/constructor | Метод и ответственность | Проверка |
|---|---|---|---|
| SourceObjectContract / D/contracts/SourceObjectContract/definition.py | key_field: str; exclude_fields: tuple[str,...] = (); existing draft immutable dataclass | Construction декларации; не introspection чужого model | Нет model/codec/holder imports; default all semantic сохраняется |
| SourceContractInspector / A/contracts/SourceContractInspector/definition.py | `__init__(self) -> None`, stateless | `inspect` ниже: все независимые declaration relation checks | Никакого model instance/default evaluation/IO; не назначает revision |
| SourceContractDeclarationMember / D/contracts/SourceContractDeclarationMember/definition.py | enum KEY_FIELD=`key_field`, EXCLUDE_FIELDS=`exclude_fields` | Нет методов кроме enum behaviour | Это член декларации, не path значения owning model |
| SourceContractDeclarationCode / D/contracts/SourceContractDeclarationCode/definition.py | enum EMPTY_NAME, UNKNOWN_FIELD, IDENTITY_MISMATCH, DUPLICATE_EXCLUSION, IDENTITY_EXCLUDED; wire значения lowercase snake_case | Закрытые причины declaration relation failures | Не SourceOperation/SourceLogicCode и не foreign command code |
| SourceContractDeclarationIssue / D/contracts/SourceContractDeclarationIssue/definition.py | code: SourceContractDeclarationCode; member: SourceContractDeclarationMember; index: strict nonnegative int или None; field_name: strict str | `location_shape(self) -> Self`: KEY_FIELD требует index=None; EXCLUDE_FIELDS требует index | Strict/frozen/extra-forbid/revalidate-always; пустое field_name допустимо только EMPTY_NAME; не ValidatedFieldPath |

Issue — конкретная owning ошибка отношения декларации и модели, не адрес схемы command contracts и не validated path значения. Root однозначен: аргумент declaration текущего inspect; member/index указывают key_field либо конкретный элемент exclude_fields. Unknown owning field нельзя выдавать за существующий CheckedPath. Нет универсальных segments, нового exception serializer, receipt или дополнительных public carriers.

```python
class SourceContractInspector:
    def __init__(self) -> None: ...
    def inspect[ModelT: BaseModel, KeyT](
        self, model: type[ModelT], declaration: SourceObjectContract, *,
        identity: FieldRef[ModelT, KeyT],
    ) -> tuple[SourceContractDeclarationIssue, ...]: ...
```

Existing `FieldRef` / `bind_field` переиспользуются; generic связь model→key сохраняется также внутри inspector helper, если он понадобится. Допустимый input — concrete model и selector одного прямого owning identity field, чей immutable scalar/key контракт уже принят в descriptor composition. Inspector не импортирует Terrain/Library models напрямую. Invalid model/selector или несовпадение identity.model с model — TypeError/ValueError existing binding, это composition misuse, не user SourceFailure. Неоднозначная registry composition не маскируется пустым successful tuple.

Порядок: bind_field(identity) без construction instance; затем key_field empty/unknown/mismatch с bound field; затем exclude_fields по исходным индексам: empty/unknown, duplicate (для второго и последующих occurrence), identity excluded. Empty пропускает только зависимые existence/matching проверки; другие exclusions продолжаются. SourceContractDeclarationIssue добавляются в existing ValidatorAggregationHelper с exact concrete class и возвращаются через snapshot; пустой tuple означает отсутствие declaration relations failures, не admissibility всех body values или owning semantic exclusions. Семантическое обоснование каждого exclusion остаётся отдельным owning consumer trace.

## Проверяемые сценарии и предел

Позитивный: key_field совпадает с accepted identity selector, все exclusions существуют и уникальны, identity не excluded. Негативный: неизвестный key, два одинаковых exclusion, exclusion identity и пустое имя дают все доступные issues в порядке key→indices; ни projector, ни registry publication после отказа не вызываются. Unknown field issue не содержит validated path несуществующего поля. Type checks: FieldRef чужого model отвергается статически и при runtime binding; generic KeyT не стирается в object/Any внутри helper. JSON round-trip issues сохраняет enum/member/index и forged variant отклоняется.

Это предложение закрывает отсутствие named method/Input/Result/diagnostic location **в проекте**, не приёмку класса. Изменение прежней фразы spec об existing SourceFieldIssue необходимо: тот carrier описывает value path, не эту декларацию. Междоменный public wire/error roster пяти proof owners не меняется; inspector вызывается только composition до операций.
