# World Snapshot: принадлежность полей диагностики CAS

<a id="ws-cas-field-identity-1"></a>
## WS-CAS-FIELD-IDENTITY-1

Статус: **АНАЛИЗ / OPEN**. Это доменный архитектурный техдолг, не принятое решение и не разрешение менять API.

### Текущее состояние и источники

- [WorldCasMismatch и CasConflictTrace](../backend/app/dataModel/worldSnapshot/results/publication.py): `expected` и `observed` сохраняют тип `WorldPublicationRef`, но `differing_fields: tuple[str, ...]` теряет принадлежность поля модели.
- [WorldPublicationStore.compare_append](../backend/app/db/repositories/sqlite/snapshotCore/publications/worldPublicationStore.py) строит список отличий из `WorldPublicationRef.model_fields`, сравнивая значения expected/observed в порядке полей модели.
- [FieldRef](../backend/app/dataModel/fields/fieldRef.py) содержит model supplier и selector `Callable`. Механический перенос FieldRef в диагностический результат CAS добавляет поведение и требует анализа equality/serialization, разнородных `ValueT` и runtime-проверки принадлежности модели.
- [fieldBinding.bind_field](../backend/app/dataModel/fields/fieldBinding.py) возвращает `BoundField(model: type[BaseModel], field: str)` и использует `Any/cast`, поэтому автоматически не закрывает end-to-end требование.
- Доменный источник: [World Snapshot](tz_world_snapshot.md). Критерий сквозной типизации: [единый чеклист ревью](../.cursor/rules/review-checklist.mdc).

### Направление анализа, не реализационный freeze

Рассмотреть FieldRef для typed producer selection и существующую переиспользуемую проверенную идентичность поля для результата CAS. Сначала инвентаризировать существующие identity types, проверить сохранение model ownership, полноту покрытия всех model fields, ordering, equality, runtime admission и всех consumers цепочки mismatch → trace. Применимость wire/persistence не предполагать: установить фактические границы переноса и требования serialization.

Без отдельного решения не вводить wrapper, enum или новый API и не переносить selector Callable в результат механически. Междоменную дельту согласовать через назначенного координатора по [правилу координации](../.cursor/rules/interdomain-contract-coordination.mdc).

### Критерии закрытия

Доказать контракт producer → CAS mismatch → trace → consumer без утраты принадлежности поля модели и без blanket `Any/object`. Предъявить позитивные и негативные примеры статической типизации, runtime admission чужой модели/поля, проверку полноты и порядка отличий и equality. Для фактических wire/persistence consumers доказать совместимость; при их отсутствии явно зафиксировать неприменимость.

Сравнение CAS, условия отказа, expected/observed и terminal semantics должны сохраниться. До отдельного согласованного изменения `differing_fields` остаётся `tuple[str, ...]`; данный документ не утверждает конкретный новый тип.
