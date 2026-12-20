# Source core — capture, prune и descriptor configuration

2026-11-15. DRAFT продолжения архитектуры ядра. Не разрешает код, CRUD/DAG wiring или исполнение GC. Источники: world-source-versioning.md §GC ревизий; source-proof-v2-contract-spec.md §10–12; existing SourceCapture/SourceDescriptorRegistry.

## 1. Capture assembly: не новый public pipeline

### Candidate relation contract — проект 2026-11-22

Путь `backend/app/application/worldData/sourceVersioning/capture/captureCandidateChecker.py`:

```python
class SourceCaptureCandidateChecker:
    def __init__(self, *, descriptors: SourceDescriptorLookup) -> None: ...
    def check(
        self, *, witness: SourceCaptureWitness, capture: SourceCapture,
        collections: tuple[tuple[SourceCollectionVersion, SourceCollectionBody], ...],
    ) -> tuple[SourceLogicIssue, ...]: ...
```

Метод проверяет только отношения полностью материализованных, structurally допустимых Source values: witness/capture world, соответствие коллекций capture mappings и полноту membership относительно object mappings. SourceDescriptorLookup задаёт разрешённые member descriptors и SET/SEQUENCE semantics. Empty tuple означает отсутствие найденных relation нарушений, не finalized/held/available. Constructor лишь фиксирует immutable lookup; diagnostics создаются на вызов, operation=FINALIZE_CAPTURE назначает внешний Source owner.

ArtifactRef→decoded content correlation должна быть обеспечена входным binding: этот checker не может доказать её по одному POJO. Поэтому он не возвращает CAPTURE_NOT_FINALIZED для ещё не финализированного кандидата, не проверяет catalog seal, storage existence, physical hash или acquire. Capture_uid conflict с ранее сохранённым witness проверяет finalization store boundary, не pure checker без historical state.

Единая реализация общих relation rules предлагается в `proof/validation/_captureRelationRules.py` как функция `check_capture_relations(*, witness: SourceCaptureWitness, capture: SourceCapture, collections: tuple[tuple[SourceCollectionVersion, SourceCollectionBody], ...], descriptors: SourceDescriptorLookup) -> tuple[SourceLogicIssue, ...]`. Это internal функция с одной ответственностью, не новый service или DTO. Candidate checker и SourceCaptureMembershipChecker вызывают её; membership checker дополнительно проверяет только заявленное usage относительно допустимого capture. Он не копирует membership algorithm и не строит synthetic usage для candidate. Добавление helper — адресная внутренняя дельта на приёмку, не второй набор правил.

**Обязательное предусловие обоих callers:** до вызова check_capture_relations boundary проверяет полноту materialized content: каждому требуемому capture collection mapping соответствует переданный decoded collection body с подтверждённой exact ref→content корреляцией. Отсутствующий operand останавливает relation evaluation как неполный вход producer, а не как semantic membership failure. Exact typed transport этой неполноты — часть OPEN data-input контракта; ни MISSING_BODY, ни INCOMPLETE_COLLECTION не назначаются по одному отсутствию переданного body. Caller не подставляет пустую collection вместо отсутствующей.

Общие issues имеют group_index/use_index=None. Source occurrence localization назначает реальные proof origins только для proof caller; candidate не получает фиктивные group/use=0. World mismatch → WRONG_WORLD; предъявленная collection mapping не соответствует capture → BODY_MAPPING_CONFLICT. При полном materialized input member предъявленной collection без соответствующего exact capture mapping даёт INCOMPLETE_CLOSURE согласно spec §10.4, а не INCOMPLETE_COLLECTION. Последний сохраняет только собственный смысл нарушения полноты коллекции по §11.3 и не назначается универсально всем membership ошибкам. Переданный tuple не связывается по позиции: сравнение по exact collection version/body mapping. Повторную реализацию completeness check в candidate и proof checker не создавать: оба используют одну согласованную data-input boundary.

Проверки: foreign world; отсутствующий collection body отклоняется до вызова relation function без INCOMPLETE_COLLECTION/MISSING_BODY; полный materialized input с member вне exact object mappings даёт semantic отказ; подмена body нарушает exact correlation boundary; допустимый пустой capture; candidate и proof callers одинаково соблюдают completeness prerequisite и используют единственные relation rules. Нарушение этого prerequisite прямым internal вызовом — ошибка caller, не доказательство semantic дефекта capture. Refusal не допускает finalize writes. Exact required physical dependencies owning форматов и их availability остаются вне функции.

Сборка capture не вычисляет revisions, не выбирает latest и не запускает projector. Она принимает готовые mappings. Existing SourceCapture уже содержит world_uid/objects/collections и проверяет локальные structural инварианты.

**Уточнение предложения:** отдельный SourceCaptureAssembler только ради вызова конструктора SourceCapture не обоснован. Не создавать wrapper-класс без собственного алгоритма. Для готовых валидных mappings использовать existing POJO construction. Если при последующей детализации потребуется отдельное canonical преобразование, сначала определить его собственный инвариант и метод; не спрятать выбор source set в assembler.

SourceCaptureCandidateChecker относится к проверке отношений кандидата, а не к сборке модели. Нужен до finalize, однако он не должен дублировать SourceCaptureMembershipChecker: world/descriptor checks и проверка exact mapping имеют единственные общие реализации. Finalization добавляет только evidence, которого нет у pure проверок: exact revision read, artifact identity/seal и атомарное сохранение witness/retention через принятые ports.

Историческая witness-only signature (не полный executable вход после materialized дельты):

```python
async def finalize(self, request: SourceCaptureWitness, *,
                   lease: OperationLeaseRef) -> SourceCaptureRef | SourceFailure: ...
```

Это не публичный DAG-вход; SourceCaptureAdapter не становится публичным обходным фасадом. Lease — runtime capability, не поле Source persisted POJO. Public capture acquisition ещё требует отдельного контракта; факт наличия internal finalize его не закрывает.

### CURRENT finalization composition — 2026-12-12

**Решение пользователя от 2026-12-13.** Общей атомарной записью capture владеет Publication core. Source отвечает за семантику capture, проверку identity и revisions и собственные строки. Source не получает transaction port, не управляет чужими lease, claim, seal или holds и не вызывает Publication или Artifacts напрямую. Междоменные результаты передаёт DAG. Живой scope не передаётся через CALL или checkpoint. Решение определяет ответственность, но не разрешает обратный вызов Source из чужого домена, даже через DI или callback. См. [правило DAG](../rules/dag-generator-interface.mdc#обязательная-приёмка-плана-любого-домена).

**Историческая схема §12.2.** Запись выполнял store.append, затем backend.verify и seal/holds под одним claim finalizer. Двойное приобретение в этой схеме не подтверждено. ArtifactBackend.write сам получает и завершает writer, его вложенный вызов под действующим claim запрещён. Для G0 порядок и единственный владелец writer определены в [обязательствах Artifacts](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0).

Исправление P1 независимого ревью: §12.2 proof spec со scoped read_capture_body/collect_capture_body отозван как executable composition целиком. Не использовать его constructor, signature или nested calls наряду с новым pure collector. Ни SourceProofReadBinding, ни scoped collector не являются зависимостями текущего finalizer. SourceCaptureAdapter, только пересылавший те же аргументы, исключён из target как необоснованный wrapper. Это собственная корректировка проекта; executable external binding и приёмка остаются OPEN.

**Собственные данные Source.** request: SourceCaptureWitness, capture: SourceCapture, collections: tuple[tuple[SourceCollectionVersion, SourceCollectionBody], ...], dependencies: DependencyGraph, admitted_refs: tuple[ArtifactRef, ...]. Это внутренние аргументы [SourceProofClosureCollector.collect_candidate](source-x-read-internal-boundary.md#3-внутренний-trace-без-storage). Для каждого значения требуется соответствие полному ref. Эти данные сами по себе не подтверждают commit или актуальность ревизий.

**Зависимости Source.** Для семантической проверки нужны immutable descriptors, правила canonical encoding, один SourceProofClosureCollector со встроенной проверкой кандидата и check_capture_revisions по предъявленным наблюдениям. SourceCaptureFinalizationStore отвечает за собственные identity/content facts. Способ атомарного применения этих фактов ещё открыт. Порты чужих доменов исключены из конструктора SourceCaptureFinalizer.

Требования к согласованности данных по всей операции. Это не граф вложенных вызовов SourceCaptureFinalizer.

1. Допустить request и correlation materialized operands; вычислить exact witness ref существующим canonical правилом. Пропуск input не исправляется чтением или latest fallback.
2. Получить authoritative exact identity/content observation через разрешённую Source store boundary. Same uid/different content → conflict; confirmed same identity → replay проверяет предъявленный historical content/availability, не latest и не новую mutable eligibility. Missing input для replay — input gap, не physical missing. Unknown observation не трактуется как отсутствие записи.
3. Для новой попытки вызвать **один** `collect_candidate(request, capture=..., collections=..., dependencies=..., admitted_refs=...)`. Он проверяет completeness/relations и возвращает candidate refs без witness + gaps/issues. Finalizer собирает FINALIZE_CAPTURE failure после всех независимых checks; при отказе никакого reserve/append/seal. Он не конструирует synthetic finalized proof.
4. В разрешённой write boundary повторно проверить authoritative uid/current revisions и protection exact computed refs; observation до транзакции не заменяет защищённый compare. Same uid после конкурентного commit → replay; иное content → conflict. Immutable materialized bodies не перечитываются внутри collector. Перепроверка authority/consistency не является второй semantic traversal.
5. Запись строк witness, проверка записанного до commit, seal и retention имеют единый исход под ответственностью Publication core. Source store самостоятельно не делает commit. Защита всех необходимых тел должна исключать окно GC. Откат отменяет изменения текущей попытки, включая новую reservation. Ранее зафиксированные reservation и operation hold сохраняются. Source самостоятельно их не освобождает.
6. Возврат SourceCaptureRef только после confirmed completion/required cleanup; domain отказ после effects — только после confirmed rollback, unknown/cancel/infrastructure сохраняются. SourceFinalizeAbort допустим лишь как internal перенос того же refusal через rollback, не как evidence rollback. Нет retry loop, нового uid или следующей DAG операции.

#### Контракт Source для capture — 2026-12-13

Проект владельца для сверки. Уточняет шаги 1–6 выше и заменяет раздельное принятие решения по find/read из §11.2 spec. Внутренние классы и SQL ниже недоступны другим доменам и DAG. [Публичный обмен](source-core-public-boundaries.md#обмен-через-публичные-методы) требует отдельной приёмки. Имена A и D соответствуют [каталогу](source-core-class-method-pojo-catalog.md). Новые классы в отдельных папках. Existing POJO и поля — [инвентаризация](source-core-existing-values-inventory.md).

| Тип и путь | Поля и смысл | Проверка ответственности |
|---|---|---|
| D/capture/SourceCaptureState/definition.py, internal StrEnum | ABSENT, STAGED_ONLY, PRESENT, CONTENT_REMOVED | Состояние строк в конкретном наблюдении. PRESENT в write scope не доказывает commit |
| D/capture/SourceCaptureObservation/definition.py, internal frozen | capture_uid: EntityUid — ключ, state: SourceCaptureState, identity: SourceCaptureRef или None — сохранённая привязка, content: SourceCaptureWitness или None — строка содержимого | Допустимы только комбинации из таблицы ниже. Нельзя сериализовать это наблюдение как полномочие |

| Наблюдение | identity / content | Следствие |
|---|---|---|
| ABSENT | None / None | Новая попытка допустима к проверке. При авторитетном чтении proof — CAPTURE_NOT_FINALIZED |
| STAGED_ONLY | None / точный staged witness | Сама reservation ничего не доказывает. Для proof — CAPTURE_NOT_FINALIZED. Для подготовки совпадающий кандидат проходит все проверки новой попытки, иной payload с тем же uid даёт CAPTURE_ID_CONFLICT |
| PRESENT | exact ref / exact witness | Только после подтверждённого чтения допустим historical replay. В write scope доступно лишь provisional сравнение |
| CONTENT_REMOVED | сохранённый exact ref / None при подтверждённом удалении | Сначала сравнить identity. Конфликт uid сохраняется после GC. При совпадении — MISSING_BODY, восстановление строк под тем же uid запрещено |

Ключ identity — capture_uid. Неизменяемое значение связывает world_uid, полный capture_body и полный witness_ref. Строка содержимого связывает witness_ref и все поля witness. Удаление сохраняет identity и факт удаления. Отсутствующий payload без подтверждённого удаления, неоднозначный индекс, неверный digest, расхождение строки и identity — PublicationInfrastructureError. Неполный переданный набор не является наблюдением ABSENT. Для поиска по ref нужен полный ключ, включая world, kind, format/version, hash, nbytes и row_count. Нельзя извлекать uid из hash.

##### SourceCapturePreparation

**ACCEPTED · 17.12.2026 · №10.2.** Состав неизменяемого результата подготовки зафиксирован в таблице. Путь `D/capture/SourceCapturePreparation/definition.py` остаётся проектным. [Публичный маршрут и ошибки](source-capture-dag-contracts.md#c2-source) определены отдельно.

| Поле | Тип | Проверяемая гарантия |
|---|---|---|
| `witness` | [SourceCaptureWitness](../../backend/app/dataModel/sourceVersioning/sourceCaptureWitness.py#L15) | Исходный кандидат целиком. Совпадают capture_uid, world_uid и полный capture_body. |
| `witness_ref` | ArtifactRef | Точный SQL_ROWS ref для этого witness по [единому правилу](#каноническая-ссылка-на-witness). |
| `capture` | [SourceCapture](../../backend/app/dataModel/sourceVersioning/sourceCapture.py#L16) | Материализованное содержимое capture_body с тем же world_uid и точными mappings объектов и коллекций для проверки ревизий. |
| `body_refs` | tuple[ArtifactRef, ...] | Полный канонический набор из collector без повторов. Включает capture_body и обязательные рекурсивные зависимости форматов, исключает witness_ref. Одних прямых mappings для восстановления набора недостаточно. Сверять полные refs. |

Подготовка не подтверждает commit и не даёт права записи. В неё не переносить сырые тела, граф зависимостей, наблюдения current, решение NEW/REPLAY, lease, scope, callback или флаг commit. Два разных capture_uid могут ссылаться на одно тело. Для каждого witness вычислять [его собственный ref](#каноническая-ссылка-на-witness).

##### Внутренние операции Source

| Класс и constructor | Метод и ответственность | Критерий |
|---|---|---|
| A/capture/SourceCaptureFinalizer/definition.py, __init__(self, collector: SourceProofClosureCollector) | finalize по сигнатуре ниже выдаёт [SourceCapturePreparation](#sourcecapturepreparation) или [SourceFailure](../../backend/app/dataModel/sourceVersioning/sourceErrors.py) | Pure. Нет store, lease или transaction в constructor. Один collect_candidate на проверяемый набор, без повторного candidate checker |
| A/revision/SourceRevisionReadBinding/definition.py, Protocol без constructor. SqliteSourceRevisionReadBinding ниже | async observe_current(self, scope: CommitReadScope, capture: SourceCapture) -> tuple[ObjectObservations, CollectionObservations] | Читает только текущие строки Source в одном snapshot, возвращает пары в порядке mappings. Не принимает решение о допуске |
| A/capture/SourceCaptureFinalizationStore/definition.py — внутренний контракт. Реализация backend/app/db/repositories/sqlite/sourceVersioning/SqliteSourceCaptureFinalizationStore/definition.py, __init__(self, access: ScopedSqliteAccess) | async observe(self, scope: CommitReadScope, *, capture_uid: EntityUid) -> SourceCaptureObservation. async observe_ref(self, scope: CommitReadScope, *, ref: SourceCaptureRef) -> SourceCaptureObservation или None | Одна согласованная выборка identity/content/deletion по ключу. None только для отсутствующего exact ref без известного uid. Не сводит staged и удалённое к None |
| Тот же store | `async append(self, scope: CommitScope, witness: SourceCaptureWitness, reservation: StagingReservation) -> SourceCaptureRef` или `SourceFailure`. `async verify_appended(self, scope: CommitScope, reservation: StagingReservation, expected: SourceCaptureWitness) -> None` | До записи сравнить uid и полный canonical ref. Exact replay без повторной вставки, конфликт и GC по матрице. Ссылка предварительная до commit. [Проверка записанного witness](#проверка-записанного-witness) |
| Тот же store | async delete_content(self, scope: CommitScope, ref: SourceCaptureRef) -> None | Только при разрешённом GC, exact identity, повтор подтверждённого удаления без эффекта. Неизвестная identity или нарушенная корреляция прерывает операцию. Нет самостоятельного решения об освобождении |

Scope здесь лишь ограничение внутреннего storage-контракта. Оно не разрешает вызов этих методов из Publication, передачу capability между доменами или импорт SQLite в application. Реализация backend/app/db/repositories/sqlite/sourceVersioning/SqliteSourceRevisionReadBinding/definition.py имеет __init__(self, access: ScopedSqliteAccess). Оба application-контракта — Protocol без собственного constructor. Общие отказы хранения — ошибки инфраструктуры, unknown и cancellation без преобразования. Никакого commit внутри store. SQL layout и способ исполнения общей записи остаются за пределами этого описания.

Внутреннее чтение фактов Source — метод SourceCaptureFinalizationStore.committed_read(self) -> AbstractAsyncContextManager[CommitReadScope]. Один независимый согласованный снимок собственных строк на вызов, без присоединения к неподтверждённой записи. observe и при необходимости observe_current используют один снимок. Для read_witness выполняется только observe_ref. Снимок закрывается до возврата, включая отмену и отказ. Реализация требует подтверждённого доступа к согласованному чтению. Сам ScopedSqliteAccess лишь проверяет уже выданный scope. До подтверждения источника capability конкретный SQLite constructor с одним access недостаточен для исполнения committed_read. Не подставлять IPublicationCommitStore или скрытый чужой reader.

```python
type ObjectObservations = tuple[tuple[SourceVersionRef, SourceBodyVersion | None], ...]
type CollectionObservations = tuple[tuple[SourceCollectionVersionRef, SourceCollectionVersion | None], ...]

def finalize(
    self, request: SourceCaptureWitness, *, capture: SourceCapture,
    collections: tuple[tuple[SourceCollectionVersion, SourceCollectionBody], ...],
    dependencies: DependencyGraph, admitted_refs: tuple[ArtifactRef, ...],
    observation: SourceCaptureObservation,
    objects_current: ObjectObservations, collections_current: CollectionObservations,
) -> SourceCapturePreparation | SourceFailure: ...
```

Aliases в A/capture/revisionObservation.py. DependencyGraph и порядок пяти результатов collect_candidate заданы [в X-READ](source-x-read-internal-boundary.md#3-внутренний-trace-без-storage).

##### Каноническая ссылка на witness

Store и finalize используют одну чистую функцию `witness_ref(witness: SourceCaptureWitness) -> ArtifactRef` из `A/capture/witnessRef.py`. Для `source.capture-witness` v1 применять каноническое кодирование Source, существующий content_digest, точную длину байтов и row_count=1. Отдельный кодек и вызов Artifacts не требуются.

##### Проверка записанного witness

**ACCEPTED · 2026-12-16.** Для [зачёта проверки в G0 NEW](../../docs/tz_world_snapshot.md#проверка-witness-при-seal-в-g0) передать в обе [внутренние операции](#внутренние-операции-source) одну и ту же [StagingReservation](../../backend/app/dataModel/artifacts/lifecycle/lease.py#L22) и исходный `preparation.witness`. До append сверить `reservation.ref` с `preparation.witness_ref` и `preparation.witness.world_uid` с `reservation.lease.world_uid`. Source работает только со своими строками.

`verify_appended` в том же scope один раз читает весь записанный набор по `reservation.artifact_id`. Сверить связь identity и content с этим ключом, соответствие исходному witness и полный [канонический ref](#каноническая-ссылка-на-witness) фактического содержимого с `reservation.ref`. Проверить ровно одну строку content отдельно от identity. Выборка только по ожидаемому `capture_uid` пропустит лишнюю строку с другим uid. Использовать общую проверку формата Source с сохранением отдельного требования подтверждённого commit для исторического чтения.

**OPEN · доказательство неизменности.** Предъявить ограничения схемы и проверить все оставшиеся операции до COMMIT. Исключить дополнительную вставку, UPDATE, DELETE, REPLACE и смену привязки, включая эффекты триггеров и каскадов. GC в этой попытке недоступен. Контрпример для проверки — триггер последующей записи удаляет content после успешной `verify_appended`. Такая попытка не должна зафиксироваться. Одна транзакция сама по себе этого не гарантирует.

##### Проверки при подготовке

1. Public owner проверяет форму, связь request.capture_body с материализованным capture, world и полноту входа. При недостающем capture не вызывает finalize. Внутренний observation обязан относиться к request.capture_uid. Несогласованное внутреннее наблюдение — ValueError. Достоверная чужая привязка uid — CAPTURE_ID_CONFLICT с вычисленным witness_ref до проверки latest.
2. Для PRESENT с exact identity использовать полные historical значения и проверку closure по тому же collect_candidate. Обе current-последовательности пусты, check_capture_revisions пропускается. Для ABSENT и допустимого STAGED_ONLY нужны все пары current. Сначала собрать gaps и issues collector, затем проверить состав B при успешном обходе, после этого собрать независимые revision issues в порядке ниже. Ни один зависимый шаг не работает на недопущенном значении.

   **ACCEPTED · 19.12.2026 · G0, точный состав B.** В `prepare_capture` для обеих ветвей `SourceCaptureFinalizer` сравнивает множество полных `admitted_refs` из [проверенного результата Artifacts](source-capture-dag-contracts.md#c1-исходный-набор-и-artifacts) с множеством канонических [`body_refs`](#sourcecapturepreparation) единственного вызова `collect_candidate`. Для успеха требуется равенство. Порядок предъявления и повторы одинакового полного ref на равенство не влияют. Дополнительные удержания под L допустимы и в сравнение не входят. Проверка не требует обращения к хранилищу, второго обхода графа или проверки зависимостей в Engine.

   При пропусках или ошибках [collector возвращает пустые refs](source-x-read-internal-boundary.md#3-внутренний-trace-без-storage). Сравнение пропустить, сохранить исходные ошибки. При успешном обходе применить [диагностику лишних refs](source-core-error-contract.md#избыточный-материал-в-g0) до выдачи подготовки.

3. Любой отказ возвращает SourceFailure(operation=FINALIZE_CAPTURE) с исходными field issues и logic issues без group/use. Неполный вход обрабатывать по [контракту Source §3](source-core-error-contract.md#3-неполный-materialized-input). Только при полном успехе вернуть подготовку с body_refs из collector. Решение о повторе после конкурентной записи нельзя принимать по старому observation.
4. Проверки для согласования — mutation между подготовкой и записью исключает новый stale capture, конкурентный exact commit допускает replay без новой строки, отказ после append исключает видимый частичный результат, утрата ответа требует сверки durable состояния. Никакая подготовка после JSON restore не доказывает сохранение защиты или успешный commit.

#### Pure revision-observation predicate — уточнение собственного проекта

Одна функция `application/worldData/sourceVersioning/capture/revisionObservation.py::check_capture_revisions`, не новый service или reader:

```python
def check_capture_revisions(
    capture: SourceCapture, *,
    objects: tuple[tuple[SourceVersionRef, SourceBodyVersion | None], ...],
    collections: tuple[tuple[SourceCollectionVersionRef, SourceCollectionVersion | None], ...],
) -> tuple[SourceLogicIssue, ...]: ...
```

Первый элемент пары — exact requested ref из capture mapping; второй — authoritative live current mapping этой identity либо подтверждённое отсутствие live mapping (включая tombstone). Для каждой capture identity ровно одна пара, без лишних/дублирующихся keys; missing pair — ValueError internal incomplete observation, не authoritative absence. None допустим только как результат owning observation; caller не выводит его из неполного materialized набора. Actual Source read/transaction binding обязан обеспечить consistent observation и защиту compare до append; pure функция этого не удостоверяет.

Функция проверяет initial capture eligibility, не replay уже committed capture. None либо несовпадение exact revision даёт REVISION_CONFLICT с source=requested ref; одинаковая revision с другим body даёт BODY_MAPPING_CONFLICT с source=requested и artifact=capture mapping body. Сначала objects, затем collections, в canonical capture порядке; независимые issues собираются, group/use=None. Full identity mismatch между requested и current, duplicate/missing observation, неверный тип — internal input failure, не domain refusal. При одинаковых exact ref/body issue нет. Finalizer собирает FINALIZE_CAPTURE failure после объединения своих независимых issues; функция не создаёт SourceFailure, не вызывает collector/IO и не делает effects.

Проверки — missing pair отличается от explicit None, stale revision и same-revision/different-body различаются, два независимых конфликта сохраняют порядок, success не назначает revisions, historical committed replay не вызывает этот predicate. Сигнатура выше — проект Source. Междоменное применение ещё не принято.

Проверки границ: capture constructor не читает DB; невалидные world/duplicate mappings отвергаются; создание witness не считается committed finalize; никакая pure проверка не утверждает наличие holds. Capture body/witness POJO не дублируются.

## 2. Prune: не присваивать Source чужой reachability

### Public prune boundary — Source proposal на координацию

Пути POJO: `backend/app/dataModel/sourceVersioning/sourceRevisionPrune.py`. Новые записи не копируют existing refs/diagnostics: `SourceRevisionPruneInput(world_uid: EntityUid, requested: tuple[SourceVersionRef, ...])`; `SourceRevisionPruneConfirmInput(operation_id: EntityUid, request: SourceRevisionPruneInput)`; `SourceRevisionPrunePreview(request: SourceRevisionPruneInput, candidates: tuple[SourceVersionRef, ...])`; `SourceRevisionPruneResult(operation_id: EntityUid, request_fingerprint: RevisionHex, pruned: tuple[SourceVersionRef, ...])`. Все обязательные, strict/frozen/deep immutable. Requested nonempty, canonical/unique, одна object identity/world; candidates/pruned canonical unique subsets исходного requested. Result — confirmed Source markers, не physical GC receipt. Preview не authority и не принимается вместо confirm request.

Два отдельных класса в `application/worldData/sourceVersioning/operations`: `revisionPrunePreviewPipelineOpenPipeline.py::SourceRevisionPrunePreviewPipelineOpenPipeline.preview(request: SourceRevisionPruneInput) -> SourceRevisionPrunePreview | SourceFailure` и `revisionPruneConfirmPipelineOpenPipeline.py::SourceRevisionPruneConfirmPipelineOpenPipeline.confirm(request: SourceRevisionPruneConfirmInput) -> SourceRevisionPruneResult | SourceFailure`; оба async. Proposed SourceOperation: PREVIEW_PRUNE="preview_prune", CONFIRM_PRUNE="confirm_prune". Не APPLY_MUTATION и не dispatcher с mode flag. Constructors включают own request/state admission и policy; exact external read/write/retention collaborators deferred, не placeholder.

Каждый owner проверяет свой request один раз; preview получает observation и вычисляет candidates без effects. Confirm повторно проверяет актуальное состояние и owning retention authority; preview public method не вызывается из confirm. Internal admission возвращает issues, public owner назначает свой operation tag. REVISION_NOT_FOUND/REVISION_PRUNED сохраняют exact source ref и indices=None; wrong request fields адресуются actual root. После writes SourceFailure не выдаётся до подтверждённого rollback; unknown/authority/cancellation сохраняют owning transport. Terminal replay confirm требует immutable operation/request binding, проверяет fingerprint и возвращает exact saved result; новый request не маскируется already-pruned success.

POJO validators: input.requested_shape — unique/order/world/identity; preview.selection_shape — subset без утверждения holds; result.refs_shape — local refs invariants, связь с original request проверяет producer; confirm input не дублирует поля request. Shared ref predicates и canonical rule переиспользуются. New result/operation registration и finalized imports требуют координации; код не изменён. Публичная семантика Source описана независимо от реализации Artifacts, внешняя binding готовность не заявлена.

### Собственный admission и outcome — проект 2026-11-25

Candidate closure finalization актуализирован в source-x-read-internal-boundary.md §3: collect_candidate использует actual witness как graph context, не finalized proof. Foreign finalize binding отделён от этого собственного метода.

Prune admission не переиспользует mutation CREATE/UPDATE/DELETE checker. Internal класс `application/worldData/sourceVersioning/revision/revisionPruneAdmissionChecker.py::SourceRevisionPruneAdmissionChecker`, constructor без зависимостей:

```python
def check(
    self, *, requested: tuple[SourceVersionRef, ...],
    present: tuple[SourceVersionRef, ...],
    pruned: tuple[SourceVersionRef, ...],
    absent: tuple[SourceVersionRef, ...],
    latest: SourceVersionRef,
) -> tuple[SourceLogicIssue, ...]: ...
```

Каждый requested ref имеет ровно один authoritative observation present/pruned/absent; пропущенный факт не означает absence. Refs относятся к одному object_id с latest; duplicate/conflicting observations — internal input failure. Missing/pruned requested → proposed REVISION_NOT_FOUND/REVISION_PRUNED, source=exact requested, artifact=None, group/use=None; порядок исходный requested. Current latest сам по себе не business error: после успешного admission existing policy исключает его из candidates. Same seq/different hash не exact match и не чинится. Present включает live либо tombstone history; checker не выводит held/free из статуса.

Internal preview result — tuple candidates от existing policy. Это не durable receipt, не token для позднего confirm. Confirm заново получает authoritative latest/history и owning retention permission, запускает тот же admission/policy; изменение latest не разрешает использовать старый preview как authority. Concrete public Input/Output/Error и operation tag prune ещё требуют приёмки; новый enum не вводится молча. Внутренний checker возвращает issues без SourceFailure.operation, не подставляет APPLY_MUTATION.

**Source outcome confirm:** только после подтверждённого atomic completion возвращается exact tuple revisions, для которых записан prune marker в данной операции. Исключённый latest не входит в tuple, tombstone не удаляется автоматически и не означает already-pruned. Identity, seq/hash и immutable mapping provenance сохраняются как исторические факты; marker сообщает недоступность для нового exact read, не разрешает переиспользование identity/revision. Физическое удаление bytes отдельно принадлежит GC и может ещё не произойти. Исторический mapping не используется для выдачи уже pruned body как доступного Source content.

При отказе одного required confirm condition весь batch без partial success. Replay возможен только по подтверждённому immutable operation binding с точным сохранённым результатом; pruned facts сами по себе не доказывают replay. Без такого binding already-pruned request получает REVISION_PRUNED, а не fabricated successful receipt. Unknown commit/rollback сохраняет owning error; не возвращается пустой tuple как успех. Owning root release и marker должны быть атомарно согласованы, а иные holders сохраняются.

Проверки: incomplete observation не absence; present/pruned конфликт отвергнут; tombstone present проходит admission как history; latest исключён; новый latest/hold между preview и confirm не даёт stale разрешение; mixed missing/pruned собирает независимые issues; подтверждённый результат не включает пропущенный latest; replay не пересчитывает tuple по текущему latest. Это собственные семантика/result и методы, не готовая public prune операция или SQL binding.

### Pure candidate contract — проект 2026-11-22

Конкретизируется только Source selection policy, не public preview/confirm и не авторизация удаления. Модуль `backend/app/application/worldData/sourceVersioning/revision/revisionPrunePolicy.py`:

```python
class SourceRevisionPrunePolicy:
    def __init__(self) -> None: ...
    def evaluate(
        self, *,
        requested: tuple[SourceVersionRef, ...],
        latest: SourceVersionRef,
    ) -> tuple[SourceVersionRef, ...]: ...
```

Функция метода — исключить exact latest revision из предъявленного набора object revision candidates; сохранить canonical порядок остальных refs. Пустой requested возвращает пустой tuple. Это узкий existing object-history предмет основного плана, не расширение на collection prune. Для collection history отдельная операция этим методом не подразумевается.

Предусловия internal вызова: refs структурно валидны; requested unique/canonical, все object_id равны latest.object_id; latest получен из authoritative Source revision facts; существование и статус requested revisions проверены до вызова. Разные identities, дубли, противоречивые hashes одной seq или revision новее предъявленного latest — нарушение входного контракта internal policy, не утверждение о свободе revision. Формирование пользовательского отказа missing/pruned принадлежит будущему request/exact-read boundary; его нельзя поручать pure policy без данных хранения.

Результат — кандидаты, а не eligible-for-deletion receipt: live/tombstone статус не заменяет проверку удержаний, наличие в результате не разрешает root release или GC. Latest исключается независимо от статуса; tombstone не означает pruned. При confirm authoritative latest/holds повторно проверяет согласованная owning цепочка, не cached preview. Ни mutation, ни replacement latest здесь не выполняются.

Проверка ответственности: latest в requested исключён; отсутствие latest в requested не добавляет refs; пустой requested допустим; чужая identity/повтор/конфликт same seq отвергаются как internal misuse; другие refs сохраняются без сортировки/repair. Ноль IO/holders calls, ноль writes. Exact public missing/pruned errors, Source root release и confirm binding остаются отдельными прежними пунктами; эта signature их не закрывает.

В основном плане §GC ревизий уже разделены:

- Source dataModel — identity/revision, без holders/usage imports;
- sourceUsage — application reachability index;
- revisionPrune — получает usage evidence и удаляет только free;
- latest всегда удерживается; tombstone и prune — разные операции;
- v1 — explicit preview/confirm, не background sweeper.

Следовательно, ранее предложенный SourceRevisionPrunePolicy нельзя считать готовой самостоятельной реализацией поиска holders. Не создавать второй usage-index и новый Source-held_by DTO. Source может проверять собственные facts exact revision/identity и формировать набор кандидатов; достоверность free/held и выполнение удаления зависят от owning bindings. Preview не является authority для позднего confirm: под принятым scope требуется повторная проверка, иначе появляется окно между preview и новым capture/hold.

**Конкретный пробел:** историческая строка `prune(object_id, policy=keep_latest | revisions=[…])` не задаёт typed request/result/errors, точный модуль owner и атомарное соответствие explicit prune снятию Source root. Не объявлять эту строку готовым API. Историческое Source root удержание не отменяется формулировкой «free»: нужен подтверждённый порядок eligibility → release разрешённого root → GC с сохранением остальных holders.

Собственная следующая работа Source: exact revision candidate input и ошибки отсутствующей/pruned/live/tombstone revision в едином roster. Внешняя часть — INT-ARTIFACTS-RETENTION и отдельный usage/prune binding. Не вводить поля bool free/held в caller request как доказательство отсутствия держателей. До разрешения ownership границы exact public prune class/signature не назначается Source самостоятельно.

## 3. Descriptor configuration

### Архитектурное решение по предложению пользователя — 2026-11-26

SourceDescriptorRegistry является immutable composition приложения. Runtime Create/Update/Delete для него **неприменимы по предмету**: registry описывает поддерживаемые Source типы, а не пользовательские настройки мира. Read выполняет SourceDescriptorLookup.definition. Искусственный CRUD service не создаётся. Разграничение принято для этого плана по предложению пользователя; это не независимая приёмка всей архитектуры и не отмена CRUD-критерия для доменных данных.

| Объект | Lifecycle |
|---|---|
| Descriptor registry | Application composition |
| Descriptor definitions | Immutable configuration |
| Source revisions | Domain data operations |
| Настройки других доменов | CRUD соответствующего владельца |

Настройки мира, представленные SourceSettingsId, остаются данными соответствующего owning домена; Source версионирует их identity/revision/body bindings. CRUD содержимого настроек не переносится в registry. Отдельной управляемой runtime configuration Source этот план не вводит. Таблица ниже описывает lifecycle composition; прежнее требование сначала придумать runtime configuration classes отозвано.

**Обновление приложения и история:** exact descriptor key и сохранённый format/schema binding не могут переинтерпретироваться по latest definition. Совместимые definitions и readers для удерживаемых historical revisions сохраняются в новой composition. Изменение смысла требует отдельного различимого binding по owning контракту; если текущая схема не позволяет различить версии, такая замена запрещена. Нельзя адаптировать старую форму к новой, подставлять default decoder или перепривязывать revision. Недоступность необходимого historical binding означает несовместимую поставку, а не отсутствие body. Проверка совместимости состава приложения предшествует его использованию; механизм foreign format registration остаётся интеграционной зависимостью, не новым Source deployment service.

Критерии проверки ответственности: definition не выполняет IO и не меняет entries; неизвестный ключ не создаётся; новая composition не меняет чтение прежнего retained capture/proof; удаление нужного descriptor/reader и изменение его смысла выявляются как несовместимость; world settings update не мутирует registry. Проверять реальные сохранённые bindings без legacy adapters. Ответственность Source — стабильность своих descriptor relations; owning formats/readers — их владельцев.

Следующая таблица конкретизирует lifecycle composition. Открытого выбора runtime registry больше нет; приёмка реализации и всей архитектуры остаётся отдельной.

### Собственная граница configuration: уточнение проекта 2026-11-22

SourceDescriptorRegistry — schema/composition самого Source; SourceSettingsId — identity настроек другого owning источника. Наличие SourceSettingsId не создаёт Source CRUD для содержимого чужих settings. Таблица описывает composition, не публичные runtime операции.

| Операция над descriptor configuration | Предлагаемый механизм / владелец | Проверка ответственности |
|---|---|---|
| Create | SourceDescriptorRegistry(entries) в composition; SourceDescriptorDefinition валидирует каждую definition | Construction не регистрирует mutable runtime entry и не читает foreign storage |
| Read | SourceDescriptorLookup.definition(key) → definition или None | Exact key, нет default/discovery/latest замены |
| Update | Новый immutable registry для новой composition; existing registry/исторические bindings не мутируют | Замена определения не должна менять интерпретацию ранее сохранённых identity/proof; совместимость требует отдельной проверки owning bindings |
| Delete | Отсутствие definition в новой composition не означает удаление исторических bindings или Source данных | Нельзя делать старый proof нечитаемым через незаметное удаление decoder/descriptor binding |

Это операции composition, не public runtime CRUD. Вопрос АР-5 о применимости settings CRUD закрыт разграничением выше; SourceConfigurationService не требуется. Требования исторической совместимости сохраняются.

Переиспользуется existing SourceDescriptorRegistry(entries) и SourceDescriptorDefinition; frozen lifetime configuration. SourceDescriptorLookup имеет одну функцию definition(key), не owns mutable registration. Configuration structural validation остаётся у existing моделей: unique keys, category/scope/key_kind, member_descriptors. Runtime admission не создаёт definitions при unknown descriptor.

Key adapters/body codecs/projectors — application composition, не поля configuration POJO и не callbacks в proof. Полная concrete composition остаётся отдельной интеграцией. Удерживаемые historical bindings нельзя переназначать новым форматам ради convenience latest lookup.

**CRUD критерий сохраняется:** Source revisions проверяются как доменные данные; descriptor composition оценивается по immutable lifecycle и historical compatibility. Собственных управляемых runtime settings в scope этого плана нет. Их искусственное введение для заполнения CRUD-таблицы запрещено.

## 4. Архитектурные дельты и следующий шаг

### Карточки классов и методы, 2026-11-22

Корень application-путей — `backend/app/application/worldData/sourceVersioning/`. Предлагаемое размещение не означает runtime-поставку. Карточка с незавершённой signature не проходит приёмку, даже если ответственность уже названа.

| Класс / файл | Метод и что делает | Зависимости и эффекты | Проверка ответственности / остаток |
|---|---|---|---|
| SourceCaptureCandidateChecker / capture/captureCandidateChecker.py (предлагаемое размещение) | check — проверить отношения witness candidate, полного SourceCapture и его collection mappings до finalization | Общие Source world/descriptor/membership rules; pure | Не повторяет алгоритмы других checkers и не удостоверяет committed witness; exact signature спроектирована в §1, приёмка и реализация не заявлены |
| SourceCaptureFinalizer / capture/SourceCaptureFinalizer/definition.py | finalize — семантическая проверка по CURRENT с результатом SourceCapturePreparation или SourceFailure | Материализованные данные, collector и наблюдения Source | Не инициирует общую запись, не управляет holds, не выдаёт кандидата за committed capture |
| SourceRevisionPrunePolicy / revision/revisionPrunePolicy.py (предлагаемое internal размещение) | evaluate — определить кандидатов по предъявленным Source revision facts с исключением latest; это не решение о разрешении physical deletion | Pure Source facts; не foreign usage lookup | Не снимает root/holds и не запускает GC; exact signature/preconditions спроектированы в §2; public prune отдельно спроектирован, не принят и не интегрирован |
| SourceDescriptorLookup / contracts/descriptorLookup.py | definition(key: SourceDescriptorKey) → SourceDescriptorDefinition или None — найти definition в immutable registry | __init__(definitions: SourceDescriptorRegistry); pure | Unknown не становится default; нет регистрации или изменения entries |

Configuration C/R/U/D не назначается искусственному SourceConfigurationService: registry/lookup покрывают composition и lookup. АР-5 имеет явное решение §3; остаётся его приёмка, а не проектирование отсутствующих runtime CRUD классов.

SourceCaptureAssembler не создаётся ради construction; SourceCaptureRetentionBinding/adoption preflight не возвращаются. `__init__` перечисленных исполнителей только фиксирует зависимости, не выполняет finalize/prune/IO. Недостающий foreign port нельзя заменить созданным здесь интерфейсом.

Предложены две корректировки начальной карты ролей: не создавать SourceCaptureAssembler без алгоритма; не назначать SourceRevisionPrunePolicy владельцем external reachability. Public capture/prune entry и settings lifecycle пока не закрыты. Это честные пределы текущей архитектуры, не доказательство готовности домена.

Следующая консолидация завершает карточки классов и POJO, затем проходит review целой архитектуры АР-1…АР-6. Независимый локальный implementation-срез запрещён; прежняя рекомендация такого среза отозвана. Код, external contracts, error roster и accepted public signatures этой детализацией не изменены.
