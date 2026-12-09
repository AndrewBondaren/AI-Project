# Pack — pin identity и exact publication admission

## Retention verification: принятое physical acquisition и отдельный provenance gate — 2026-12-09

### CURRENT: пользовательская приёмка exact retention package — 2026-12-09

Пользователь принял пакет ответом «Ок», как зафиксировано в [owning delivery — CURRENT EXACT FREEZE / CODE-GO](artifacts-public-staging-dag.md#retention-only-verification--delivery-2026-12-09). Единственный нормативный roster и error semantics — [ТЗ Artifacts protection](../../docs/tz_world_snapshot.md#artifacts-protection-и-verification-перед-публикацией); Pack не вводит копию API/POJO.

**Принято для локального scope:** valid live retention/pin/foreign protection может служить физическим источником atomic current-operation hold без снятия original hold. Prepared CLOSED — локальное предусловие; production generator wiring выполняется позднее и не блокирует этот срез. При exact fence phase != APPLYING сохраняется existing infrastructure invalid invocation, не corruption; changed fence — existing typed mismatch. Clean lease refusal сохраняется без REJECTED, автоматических retry/cleanup или нового declared node Error. Детали и порядок проверок берутся только из owning ТЗ.

**Decision gates закрыты:** повторное принятие pin-only/foreign-operation physical policy, prepared CLOSED precondition и указанного error disposition не требуется. Это не разрешение публикации произвольного input: Pack authentication, семантическая допустимость provenance и admission Source dependencies не выводятся ни из pin, ни из acquired OperationHolder. Отсутствие production pin→Snapshot caller не является локальным blocker physical acquisition.

**Остаются OPEN в собственном scope:** concrete provenance/Source input mapping и его независимая приёмка, полный production-маршрут, N5, runtime C1–C6 и evidence его независимой приёмки. Scoped C1–C6 code-go выдан новым исполнителям Artifacts; Pack этим документом не получает и не выполняет runtime-задачу, не присваивает чужой PASS. Existing ExecutionPins producer не требует новой реализации только ради признания его physical hold; дополнительная Pack admission delta определяется конкретным semantic маршрутом отдельно.

**Приоритет статуса:** приведённые ниже dated proposal/decision-OPEN формулировки сохраняются как историческое обоснование до пользовательского «Ок». В части принятого physical/error/precondition пакета они заменены настоящим CURRENT и больше не являются незакрытыми gates. Исторические actual caller findings остаются evidence на момент проверки, а не заявлением о сегодняшней завершённости runtime. Project shared identity/hold_exact и их собственные error/wiring/test gates ниже этой приёмкой не закрываются.

Документальная синхронизация проверена по scope/SoT/reuse и разделению physical protection от auth/provenance. Runtime, race/typing/wire evidence этим изменением не выполнялись; приёмка всей цепочки не объявляется. Ответственный roster сохранён единственным, порядок DAG не менялся.

### Историческое owning Pack уточнение G1 до пользовательской приёмки — 2026-12-09

Статус: **предложение provenance policy для междоменной сверки**, не изменение runtime и не принятие чужого protection API. SoT физической защиты — [Snapshot, Artifacts protection](../../docs/tz_world_snapshot.md), причинная карта/G1 — [Artifacts](artifacts-public-staging-dag.md#причинная-карта-независимого-trace--2026-12-09). Один принятый guard и reuse holder/catalog primitives не переоткрываются; новые holders, receipts и proof DTO здесь не вводятся.

**Границы gates (синхронизация по implement-plan).** Локальная рекомендация physical acquisition из валидного pin/foreign-operation holder и отдельная семантическая допустимость reused input — разные результаты. Отсутствие production pin→Snapshot caller не блокирует локальную контрактную рекомендацию и проверку storage primitive; оно ограничивает только заявление о готовности реального маршрута. Разрешение Publication/Pack использовать конкретный input и admission Source dependencies остаются отдельным междоменным gate. Нельзя закрыть этот gate успешным acquisition, PinHolder или synthetic caller. Пользователь принял направление одного guard/reuse; final policy pin-only/foreign-operation-only и полный public маршрут этим не приняты. Единственный roster методов/ошибок находится в [ТЗ, Artifacts protection](../../docs/tz_world_snapshot.md#artifacts-protection-и-verification-перед-публикацией), здесь он не дублируется.

**Actual source → producer → consumer.** `ExecutionPins.acquire(PinIntent) -> ArtifactRef` в `backend/app/db/repositories/sqlite/worldPack/executionPins.py` внутри transaction читает публикацию, проверяет sealed/held manifest и bytes/world, записывает publication_id + manifest_artifact_id и приобретает `PinHolder(pin_id)`. Повтор existing pin возвращает прежний ref. `held_manifest` проверяет binding/live hold; `hold_open` сериализует use с close/cleanup и проверяет seal. `PinnedManifestGuard` → `PinnedManifestReader` используют этот путь; `PinnedSpatialReader._child_owner` возвращает ArtifactRetentionHolder закреплённого manifest для root/shard reads. Pin непосредственно удерживает manifest, не каждый Source body или shard.

**Доказанные callers.** Поиск `ExecutionPins.bind` в backend/app не выявил production call site; тестовые composition присутствуют в tests/spatial_pack/test_execution_pins.py и test_manifest_pin_retention.py, acquire также в test_climate_field_format.py. Поэтому producer действительно реализован, но production маршрут pin→Snapshot.apply/Source proof не доказан. Existing `worldSnapshotService` в artifact verification выбирает OperationHolder/SnapshotHolder и при наличии только иных holders поднимает PublicationInfrastructureError. Это actual consumer restriction, не доказательство недопустимости PinHolder по provenance. Наличие ref среди section artifacts также не доказывает конкретного pin происхождения.

**Рекомендуемая policy, не принятое разрешение.** Предлагается допустить проверенный live PinHolder как физический источник atomic acquire current-operation hold без release исходного pin. Это не основание семантической допустимости публикации. Перед semantic reuse Pack должен связать exact manifest/ref с закреплённой publication и адресом/ролью части; provenance неизменённой части сохраняется, новый результат требует своего evidence. Source проверяет exact declared usage/proof по своему контракту; наличие Source dependencies и их допустимость не подтверждаются pin admission. Ни hash, ни PinHolder, ни приобретённый OperationHolder не создают SourceProofResult и не доказывают допустимость изменения относительно expected publication. Для переноса manifest между публикациями не вводится blanket equality pin.publication_id == current expected: разрешённое происхождение и правила совместимости проверяет owning consumer, а не holder store. При чтении exact базы existing proposed expected-publication admission остаётся отдельным требованием.

**Lifetime.** Proposed acquisition должно повторно проверить живую физическую protection и current-operation admission в принятом guard/UOW; исходный pin не снимается. После confirmed acquisition target hold независимо удерживает bytes при последующем cleanup pin. Если cleanup первым убрал последнюю protection, acquisition не может опираться на ранее возвращённый ref. Rollback отменяет только новое приобретение, не исходный pin; unknown исход требует owning recovery без premature cleanup. Actual `ExecutionPins.close/cleanup` требуют совпадающего final stop/checkpoint; cleanup освобождает PinHolder и помечает pin RELEASED. Закрытый pin не оживляется наличием нового operation hold. Source closure получает собственную проверенную protection; retention children не защищает root автоматически.

**Ошибки и границы.** Actual pin errors: PackIdentityConflict (включая закрытую/чужую identity), PackMissingHold, PackUnsealed; ManifestGuard переносит применимые случаи в existing ManifestReadRefusal. Provenance mismatch относится к Pack/Source semantic diagnostics, не generic infrastructure и не NOT_HELD. Storage corruption остаётся infrastructure; missing protection и lease refusal сохраняют owning Artifacts/Snapshot semantics по G1. Pack не назначает их enum/field mapping и не переименовывает ошибку чужого домена. Pure ArtifactRef или PinHolder не public authority operand.

**Runtime disposition.** Для физического признания existing PinHolder и atomic target acquisition изменение producer ExecutionPins само по себе не требуется: это compatibility policy и consumer/protection delta у владельцев. Новая Pack runtime delta нужна лишь если согласованный маршрут требует недостающего exact publication/provenance admission на public границе; её нельзя считать уже реализованной через held_manifest или заменить fixture. Нет доказанного production caller, требующего нового Pack API именно ради G1.

**Адресно координатору:** (1) подтвердить policy pin-only отдельно от semantic admission; (2) назвать exact public producer→consumer operand, связывающий reused ref с допустимым provenance, не только holder; (3) согласовать с Snapshot/Source источник required proof/closure для конкретного reused payload; (4) подтвердить owning lease/missing-protection/error mapping и отсутствие Source calls внутри Publication. Полный production caller rollout не объявляется выполненным и не проектируется здесь. Текущий запрос называет координатора `01a250e0-2661-7b62-b40e-c91e0ce46841`, тогда как actual AGENTS/coordination указывают `01a218a4-bfc5-7012-b18b-8ed986cc786d`: назначение требует явного подтверждения пользователя, этот документ его не меняет. Ответ оставляется в Pack-чате без рассылки.

**Проверка по единому checklist:** scope/reuse/разделение actual и proposal — проверены статическим trace; public IO/authority и полная типизация междоменной цепочки — OPEN до конкретного mapping; regression/runtime/race evidence — не выполнялись, PASS реализации не выдаётся. Обязательные примеры: pin-only + valid provenance; pin-only + wrong world/address/proof (semantic refusal); release-first без оставшихся holds (нет acquire); acquire-first затем pin cleanup (target сохраняется); rollback acquisition (original pin остаётся). Новых тестовых файлов и runtime patches нет.

**Приёмка затронутой документальной части:** scope/SoT/reuse и разграничение physical protection против auth/provenance — согласованы по смыслу с текущим owning ТЗ; не является независимой приёмкой реализации. Конкретные IO/Error и типизация общего public маршрута — OPEN, semantic examples выше — требования будущей проверки, не выполненные тесты. Runtime/wire/гонки/cancellation — не проверялись в этой docs-only синхронизации; новые тесты и их размещение N/A. Порядок и DAG не менялись. Остаток для сведения цепочки: решение пользователя о final policy; owning mapping допустимого provenance и Source dependencies; consumer/error transport по единственному roster ТЗ. Реальная Snapshot consumer интеграция остаётся отдельным C5 gate Artifacts, отсутствие нового Pack production producer не добавляет ещё одного локального implementation gate. Новый запрос указывает сводящего цепочку `01a25ba1-fe6d-7b12-8e81-6745d11599c5`; это адресат сведения результата, а не самостоятельная правка назначения координатора в AGENTS.

Actual `ExecutionPins.acquire` (`executionPins.py:230`) приобретает PinHolder для
manifest; `held_manifest` проверяет этот hold. Это реальный producer physical
protection, который нельзя произвольно объявить unsupported infrastructure при
передаче ref в publication. Но pin не доказывает Source provenance или допустимость
публикуемого input. Pack и Source предъявляют семантику producer, Snapshot — правило
consumer; Artifacts отвечает за atomic protection. Рассматриваемый вариант acquire
current operation hold без снятия original hold остаётся proposal, не accepted policy.

Требуется контрактная сверка only-pin/foreign-operation по G1
[owning retention delivery](artifacts-public-staging-dag.md#причинная-карта-независимого-trace--2026-12-09).
Изменение pin runtime/полей/IDs этим impact не назначено; существующие pin contracts
не переписываются. Решение policy предшествует consumer cutover и отдельному code-go.

2026-11-12. Статический trace, PROJECT адаптации существующих механизмов; только документация, тесты не запускались. Связь: [POJO audit](pack-pojo-error-acceptance.md), [CRUD roster](pack-data-crud-roster.md), [write-план](pack-v2-public-write-operations.md). Код/SQL/DAG не меняются.

## Что уже есть

[ExecutionPins._binding](../../backend/app/db/repositories/sqlite/worldPack/executionPins.py) проверяет authenticated store namespace, execution closure и exact store/execution/invocation/logical_read_key/world/pin/state=OPEN. acquire при новом pin читает текущую публикацию в транзакции, проверяет manifest и записывает **publication_id** вместе с manifest_artifact_id; повтор существующего pin возвращает закреплённый ref, а не переключает его на новый head.

[pack_execution_pins](../../backend/app/db/migrations/0001_initial.sql) уже имеет FK(world_uid, publication_id) к append-only world_publications. held_manifest проверяет binding и PinHolder; hold_open удерживает read scope и проверяет seal. Новой таблицы pin-publication, нового journal или копии всей publication в pin row не требуется.

[PinnedManifestGuard](../../backend/app/db/repositories/sqlite/worldPack/pinnedManifestGuard.py) строит PinIntent из ManifestPinRead, вызывает hold_open и проверяет descriptor/budget. [PinnedManifestReader](../../backend/app/application/worldData/pack/read/pinnedManifestReader.py) дополнительно проверяет address/cache key, digest/schema/world. **Полная expected WorldPublicationRef в этом input отсутствует.** _binding не сравнивает caller publication_id, snapshot_head, timeline или gameplay_started. Existing VerifiedManifestBytes не доказывает эти соответствия.

Существующий [SqliteWorldPublicationStore.read_exact](../../backend/app/db/repositories/sqlite/snapshotCore/publications/worldPublicationStore.py) имеет сигнатуру `async read_exact(world_uid: EntityUid, publication_id: EntityUid, *, scope: CommitReadScope) -> WorldPublicationRef | None`. Он использует заданный scope и читает историю по точному ID. Новый latest lookup или публичный междоменный CRUD-вызов для Pack read не нужен.

## Единая декларация identity — предложение без второго POJO состава

В `dataModel/worldPack/read/pinnedManifest.py` предлагается внутренняя база `_PackPinIdentityFields` с единственной декларацией существующих пяти полей и constraints: store_id: UUID, execution_id: ExecutionIdValue, invocation_id: InvocationIdValue, logical_read_key: непустая strict str, pin_id: непустая strict str. Она strict/frozen/extra=forbid/revalidate_instances=always и не является публичным record или отдельным contents объектом.

- EXISTING ManifestPinRead наследует эти поля и сохраняет world_uid/max_bytes. Его текущая структура caller-visible полей не меняется этим проектом.
- PROJECT PackPinnedReadIdentity в read/part.py наследует те же поля и добавляет publication: WorldPublicationRef. World берётся только из publication; budgets остаются в вызывающем request.
- Оба public класса — named concrete records, с собственным ModelIdentity по разным обязанностям. Повторно объявлять пять полей/validators в каждом нельзя. Реальные CheckedPath/canonical registration/serialization проверки ещё нужны.
- Internal PinIntent остаётся адаптерным входом, не третий public DTO. При реализации его общие identity constraints также должны переиспользовать эту декларацию/единый проверенный mapping; текущий dataclass не объявляется уже адаптированным. Если требуется смена его представления, это отдельная внутренняя правка с trace callers, без вечного parallel alias.

Таким образом ManifestPinRead и PackPinnedReadIdentity различаются context/budget/publication обязанностями, а общая identity не объявляется дважды. Это проект устранения отмеченного пересечения, не разрешённое исключение из запрета дублей и не утверждение, что адаптация уже реализована.

## Exact pin admission — внутреннее расширение

Предлагаемый метод существующего concrete адаптера `ExecutionPins` в db/repositories/sqlite/worldPack/executionPins.py:

`hold_exact(self, request: PackPinnedReadIdentity) -> AbstractAsyncContextManager[ArtifactRef]`

Реализация — async context manager; это внутренний storage binding, не публичная операция DAG и не capability в dataModel. Он переиспользует _binding/catalog/holders, не создаёт второй pin lifecycle. Возвращённый ref действителен для physical open только пока guard открыт.

В той же защищённой области, что и pin lifetime/open:

1. Strict revalidation request; internal world_uid = request.publication.world_uid. Проверить existing namespace/execution/invocation/key/pin identity и OPEN binding.
2. Сопоставить row.publication_id с request.publication.publication_id. При несовпадении не принимать совпавший manifest hash как альтернативное доказательство.
3. В том же scope вызвать existing read_exact(row.world_uid, row.publication_id, scope=...). Сравнить **всю** восстановленную WorldPublicationRef с request.publication: world_uid/publication_id/pack_hash/snapshot_head/active_timeline_id/gameplay_started. Поддельная expectation с тем же ID должна быть отклонена.
4. Разрешить manifest_artifact_id; проверить точный descriptor, publication.pack_hash == ref.content_hash, PinHolder и seal. Бюджеты/profile проверяются соответствующим read guard до открытия bytes. Не искать другой artifact по совпадению hash, не переустанавливать pin.
5. Оставить pin/GC protection действующей до завершения verified physical read. Проверка publication вне guard с последующим незащищённым open недостаточна. Scope read_exact обязан принадлежать тому же принятому registry; несовместимость подключённых scope — composition refusal, не новый вложенный COMMIT.

Existing pin errors и infrastructure/cancellation сохраняются. Exact publication mismatch должен отображаться в PackPartReadRefusal.PUBLICATION_MISMATCH, а в existing manifest bytes boundary — ManifestReadRefusal.IDENTITY_MISMATCH. Закрытый/чужой pin остаётся CLOSED_PIN/INVALID_PIN; пропавший исторический row при существующем FK-bound pin не трактуется как обычный PackPartAbsent. Точный внутренний carrier для различения publication mismatch и прочих PackIdentityConflict ещё требует error mapping; нельзя произвольно переводить любой conflict в PUBLICATION_MISMATCH или создавать новый универсальный error DTO.

## Mapping к потребителям

| Потребитель | Поля и проверки | Запрещённая подмена |
|---|---|---|
| start_from_base(PackPreparationBaseInput) | request.pin передаётся exact admission; max_manifest_bytes ограничивает verified manifest read. state.base_publication берётся из успешно подтверждённой publication, состав/provenance — из этих bytes | Принять caller publication после проверки одного world/hash; считать previous VerifiedManifestBytes живым pin |
| read_part(PackPartReadInput) | Тот же exact pin admission; four budgets остаются в input, role/contract/reachability — в read operation. Returned publication равна проверенной historical publication | Вернуть latest publication рядом с pinned bytes или прочитать child после закрытия pin |
| Existing ManifestPinRead adapter | Пять identity fields копируются через общий typed mapping; world_uid=publication.world_uid, max_bytes=caller budget | Такой mapping сам по себе не выполняет exact admission: existing bytes reader не знает полной publication |
| Cached manifest read | Каждый hit снова проходит exact pin/publication и existing key/digest/schema checks | Использовать cache как замену pin validation |

Нельзя выполнить hold_exact, закрыть его и затем вызвать bytes read, заявив, что чтение защищено предыдущей проверкой. Конкретная проводка PinnedManifestGuard/Reader должна сохранить весь physical open внутри действующей exact защиты либо выполнять эту проверку заново внутри своего guard. Это часть реализации binding, не дополнительная стадия DAG.

Initial pin acquisition и чтение уже созданного pin — разные операции: current acquire выбирает head в момент первой фиксации. Оно не реализует request-pin-at-arbitrary-historical-publication. Если DAG хочет именно исторический pin, такой acquire-контракт должен быть предъявлен отдельно; read adaptation не получает право перезаписать existing pin.

Start_from_base не гарантирует, что база останется доступной до final prepare. State содержит publication и данные, а не lease. Final preparation проверяет существующий внутренний pin/retention/adoption binding заново; добавление public backend/lease или скрытого reacquire latest запрещено. Это сохранённый lifecycle gate, не новый Source механизм.

## Приёмочные случаи и статус

- Публикации A и B имеют один pack_hash, но разные IDs: pin A + expected B отклоняется.
- Тот же ID/hash, подменены snapshot/timeline/gameplay_started: полный expected mismatch отклоняется.
- Head сменился A→B: действующий pin A + точная A читается без latest lookup.
- Другой store/execution/invocation/key/world, CLOSED pin, missing hold/unsealed — соответствующие typed отказы.
- Закрытие pin между логической проверкой и physical open не даёт незащищённого чтения; cold/cache hit соблюдают ту же границу.
- Shared identity поля объявлены один раз; named concrete CheckedPath/canonical round-trip работает; бюджеты не становятся identity полями publication.
- State создан из A, pin закрыт до prepare: нет автоматического fallback на B и нет READY без принятого retention binding.

Статус: конкретный пробел и способ reuse существующего storage/history подтверждены trace; shared identity и hold_exact — PROJECT. Error carrier, concrete guard wiring, PinIntent migration и race/restart tests ещё OPEN. Полная POJO/lifecycle приёмка не объявляется завершённой. Порядок источники → evidence → manifest → codec/readers и три запрета DAG сохраняются.
