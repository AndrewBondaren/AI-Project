# Pack local core — классы, методы, POJO и ответственность

2026-12-12. По прямому требованию пользователя. Объём: 3 manifest read + 11 pure write, их CALL/restore/pin lifecycle границы. Схема 14 операций согласована; таблица конкретизирует ответственность, не выдаёт code-go. Prepare/activate/release/full Source exchange OUT. Runtime не изменён. Старые 5-read/25-write unions и detailed_initialization bindings не основания текущей реализации.

## Размещение: отдельная папка каждого класса

**Уточнение координатора 2026-12-12 для LOCAL14:** отдельные папки обязательны для новых классов. Existing классы в этом пакете не переносить; приведённая ниже целевая раскладка existing — лишь предложение вне текущего scope, не gate локальной интеграции. Публичный persist-root/acquire/first-CALL binding также вне этого пакета: локальные тесты используют existing API composition, не объявляя fixture публичным методом. Это не приёмка 35 POJO и не code-go.

Требование пользователя: у каждого класса своя папка, включая POJO. Ниже actual ссылки не выдаются за выполненную целевую раскладку. Для каждого перечисленного existing класса `C` из модуля `P/m.py` целевой путь определяется однозначно: `P/m/C/model.py` для POJO, `P/m/C/implementation.py` для executable класса. Например `dataModel/worldPack/preparation/operations/PackWildernessChunksInput/model.py`. Это предложение размещения для согласования, не разрешение массового переноса. При переносе — обновить все imports/composition/canonical registrations/тесты; старое объявление удалить, не оставлять зеркальный класс. Наследуемые поля остаются в единственном owning base.

Для planned DAG классов: `dataModel/engine/nodes/pack/read/<ClassName>/model.py` либо `write/<ClassName>/model.py`; executable leaf/family — `application/engine/nodes/pack/<ClassName>/implementation.py`. Exact имена executable классов и continuation ещё предъявляет DAG owner. Нельзя считать размещение принятым, пока отсутствующий класс назван только ролью.

## Классы: описание, ответственность и критерии

Все ссылки относительно проекта; таблица покрывает публичные entrypoints и внутренние классы на проверяемой границе. Shared foreign implementations не переносятся Pack самостоятельно.

| Класс / actual файл | Описание и ответственность | Проверка ответственности |
|---|---|---|
| [PinnedManifestReader](../../backend/app/application/worldData/pack/read/pinnedManifestReader.py) | Pack: три самостоятельные read операции; descriptor/address/bytes/manifest admission | Один public call leaf; нет Cache public call, выбора cold/hit workflow, acquire/release pin |
| [PinnedManifestGuard](../../backend/app/db/repositories/sqlite/worldPack/pinnedManifestGuard.py) | Pack storage binding: связывает read с существующим pin, format/version/trusted budget | hold_open охватывает use; refusal mapping не поглощает infrastructure/cancellation |
| [ExecutionPins](../../backend/app/db/repositories/sqlite/worldPack/executionPins.py) | Pack: persisted pin binding, physical holds и close/cleanup по trusted Engine checkpoint | Foreign namespace/identity, CLOSED, missing hold/unsealed отвергаются; acquire не доказывает существование invocation в graph |
| [PackPreparationService](../../backend/app/application/worldData/pack/preparation/packPreparationService.py) | Pack: одна именованная pure state transition на public call | Нет IO/Source/Artifacts public calls; сохраняется base; чужая операция не запускается; отказ не выдаёт частичный state |
| [PackPreparationValidator](../../backend/app/application/worldData/pack/preparation/packPreparationValidator.py) | Pack: структурные/identity инварианты state | Нельзя приписать проверке world authoritative Source proof |
| [MetadataStateValidator](../../backend/app/application/worldData/pack/preparation/metadataStateValidator.py) | Pack: согласованность metadata groups/subjects/basis | Не вычисляет Source subset/union через foreign public helper |
| [WildernessChunkAdmission](../../backend/app/application/worldData/pack/preparation/wildernessChunkAdmission.py) | Pack: single/batch input admission до transition | Независимые ошибки собраны; duplicate addresses batch; no transition после отказа |
| [MetadataEvidenceValidator](../../backend/app/application/worldData/pack/preparation/metadataEvidenceValidator.py) | Pack: допустимые metadata evidence slots/значения | Exact selectors/world/value correspondence; не authority issuer |
| [InvocationCoordinator](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py) | Engine: graph invocation identity, encoding и CALL correlation | Не интерпретирует Pack union semantics/codec; CALL сохраняет owning values/errors |
| [DAGExecutor](../../backend/app/application/engine/runtime/dag/dagExecutor.py) | Engine: исполнение invocations и drain активных задач | run_invocation не объявляется полным stop/close/finalize lifecycle |
| [ExecutionAdmission](../../backend/app/application/engine/runtime/dag/lifecycle/executionAdmission.py) | Engine: durable run/resume admission | Existing run не имеет acquire hook; нельзя подменить lifecycle checkpoint голым InvocationGraph |
| [PassExecution](../../backend/app/application/engine/runtime/dag/lifecycle/passExecution.py), [OwnedExecution](../../backend/app/application/engine/runtime/invocations/ownedExecution.py) | Engine: выполнение pass и запись stop intent | У каждого отдельная папка; drain/stop проверяются actual lifecycle, не переносятся в Pack leaf |
| [ExecutionRecovery](../../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py) | Engine: восстановление lifecycle/закрытия | Unknown close не означает success; durable CLOSED до finalize |
| [MemoryExecutionStore](../../backend/app/application/engine/runtime/invocations/memoryExecutionStore.py), [SQLiteExecutionStore](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py) | Engine: store identity/checkpoint/claim/finalization | Отдельная папка каждого класса; durable SQLite identity сохраняется, чужой stop отвергается |
| Planned read_pack/write_pack family и 14 leaf classes | DAG owner: family выбирает команду через Engine CALL; leaf вызывает один existing Pack method | Exact class names/папки/contract binding предъявляет DAG; ни прямого parent→Pack, ни child.execute, ни второго executor |
| Public pin lifecycle composition — отсутствует | Engine/DAG owner: persist root → acquire pin → first CALL; создание stable logical key/pin ID, проверка invocation membership | До объявления concrete class/method/input/result/error это OPEN и не accepted entrypoint. Pack не создаёт фасад вместо владельца |

## Методы Pack: exact IO, pipeline и проверка

R = [read POJO](../../backend/app/dataModel/worldPack/read/pinnedManifest.py); W = [write Input POJO](../../backend/app/dataModel/worldPack/preparation/operations.py); S = [PackPreparationState](../../backend/app/dataModel/worldPack/preparation/state.py); E = [PackPreparationError](../../backend/app/dataModel/worldPack/preparation/errors.py) в [PackPreparationFailure.error](../../backend/app/application/worldData/pack/preparation/errors.py). В сигнатурах опущен только self. Для всех write методов результат S и exception E; structural input преобразуется owning collector, infrastructure/cancellation не становятся state.

| Метод | Описание с POJO / ответственность и внутренние вызовы | Критерии проверки |
|---|---|---|
| async resolve(request: ManifestPinRead) → ManifestAddress или ManifestReadRefusal | R; reader validate → guard → manifest_cache_key; без payload read | Same original pin; guard refusal; точные ref/key; UUID transport gate |
| async read_verified(request: ManifestStorageRead) → VerifiedManifestBytes или ManifestReadRefusal | R; validate → guard → address match → backend.read_verified → _admit/decode_manifest | Cold read под guard; wrong key/world/version/bytes; outcome не capability |
| async admit_cached(request: ManifestCachedRead) → VerifiedManifestBytes или ManifestReadRefusal | R; validate → guard → address/entry match → size/hash → _admit | Готовая entry через DAG; wrong digest/key отказ; нет Cache lookup и повторного cold read |
| start_empty(request: PackPreparationEmptyInput) → S | W; input admission → пустой состав с initial assembly/base | Base без pack_hash; collections пусты; явные header values сохранены |
| write_wilderness_chunk(request: PackWildernessChunkInput) → S | W; WildernessChunkAdmission.validate_wilderness_chunk → apply_wilderness_chunks | New provenance/format/world/evidence; inherited отказ; unaffected records сохранены |
| write_wilderness_chunks(request: PackWildernessChunksInput) → S | W; validate_wilderness_chunks → один apply_wilderness_chunks | Один public call; duplicates/много ошибок до transition; empty batch no-op; исправление JSON и адресное evidence ниже, полный CALL/restore отдельно |
| write_tile_grade_slots(request: PackTileGradeSlotsInput) → S | W; _write_grade_slots → replace/append part → validate_state | Grade descriptor/new provenance; assembly/metadata без изменений |
| write_location_grade_slots(request: PackLocationGradeSlotsInput) → S | W; тот же typed helper с location address | Нельзя смешать tile/location input; inherited отказ |
| write_spatial_root(request: PackSpatialRootInput) → S | W; state/metadata checks → SpatialDomainRootRef compatibility → replace/append → validate_state | Wrong domain/descriptor/world; no dependent transition после ошибок |
| write_coarse_climate(request: PackCoarseClimateInput) → S | W; state/metadata/climate descriptor/provenance → replace/append | New provenance, foreign world/inherited отказ; assembly и unrelated parts сохранены |
| replace_locations_index(request: PackLocationsIndexInput) → S | W; state/metadata/index descriptor/provenance → replace/append | Exact format/version; unrelated composition сохраняется |
| delete_part(request: PackDeletePartInput) → S | W; _admit → фильтр parts → validate_state | Absent возвращает state; нет GC/holder release; assembly/provenance/dependencies сохраняются |
| delete_location_terrain(request: PackDeleteLocationTerrainInput) → S | W; _admit → удалить location row → _without_representation | Удалены part, row, связанная assembly provenance и transient dependency; остальные сохранены |
| delete_settlement_structure(request: PackDeleteSettlementStructureInput) → S | W; _admit → удалить settlement row → _without_representation | Те же связанные удаления для settlement, не physical deletion |

apply_wilderness_chunks — функция [wildernessChunkWrite.py](../../backend/app/application/worldData/pack/preparation/wildernessChunkWrite.py), не новый public class. Обновляет chunk/tile assembly/status/basis, transient descriptions и инвалидирует изменившийся stored binding. Порядок между методами только из [write-order trace](pack-write-order-trace.md), не из имени leaf.

## Методы lifecycle: включённая ответственность, не внешний общий blocker

| Existing метод / POJO источник | Ответственность | Критерий и конкретный OPEN |
|---|---|---|
| ExecutionStore.get_store_id() → UUID; [контракт](../../backend/app/application/engine/contracts/invocation/executionStore.py) | Engine store issuer; Memory __init__/SQLite _ensure_identity используют общий runtime_uid | UUID долг отдельно DAG-PACK-UUID-01; Pack не генерирует namespace |
| InvocationCoordinator.create — полная сигнатура ниже; [graph POJO](../../backend/app/dataModel/engine/dag/invocations/record.py) | Engine создаёт coordinator с actual root identity | Caller выбирает существующую invocation и доказывает membership; Pack persisted equality не доказательство |
| InvocationCoordinator.allocate(self, node_id:NodeId, instance:PlanInstanceId) → InvocationRecord | Возвращает existing либо создаёт запись, recursively binds dependencies | ValueError при invocation limit; ошибки plan lookup не Pack refusal |
| ExecutionPins.bind — async classmethod, полная сигнатура ниже | Создаёт экземпляр ExecutionPins и связывает authenticated namespace; НЕ принимает PinIntent и НЕ возвращает ArtifactRef | Existing namespace mismatch → PackIdentityConflict; unavailable store без persisted namespace → PackIntentUnavailable |
| async ExecutionPins.acquire(self, intent:PinIntent) → ArtifactRef | Приобретает hold опубликованного manifest либо возвращает уже pinned ref | Checkpoint перед новым acquire; identity/closed/manifest/hold refusal; stable pin ID при replay |
| ExecutionPins.hold_open(PinIntent) → async context ArtifactRef | Pack сериализует read с close/cleanup | Guard живёт до завершения read; новый read после CLOSED отказ без reacquire/latest |
| async DAGExecutor.run_invocation — полная сигнатура ниже → InvocationRecord | Engine scheduling/drain через _schedule_invocations, claim release | Возврат не означает finalized stop; terminal root плюс отсутствие active tasks; ownership/restore ошибки не Pack refusal |
| OwnedExecution.stop(StopOutcome) → Never | Engine пишет stop intent | Stop связан с owning execution/checkpoint revision; read leaf не вызывает stop |
| ExecutionPins.close(ExecutionStopIntent) → CloseReceipt; read_closed → CloseReceipt или None | Pack подтверждает persisted CLOSED по matching intent | Unknown → reread; нет подтверждения без durable CLOSED |
| ExecutionStore.finalize(claim, revision, closed) → Checkpoint | Engine фиксирует final lifecycle revision | Только matching CLOSED; cancellation checkpoint сам по себе не finalized |
| ExecutionPins.cleanup(ExecutionStopIntent) → None | Pack снимает holds после final stop | matching final_revision=stop_revision+1 и CLOSED; не до drain/finalization |
| Lifecycle composition method — НЕ ОБЪЯВЛЕН | DAG integration предъявляет concrete entrypoint и method IO/Error для persist root→acquire→first CALL, stable pin fields и invocation membership | Адресный ответ владельца обязателен до приёмки этого binding. Local fixture sequence — proposal, не public API |

Для полного local lifecycle применяется актуальная [owning схема O1](pack-dag-family-method-diagrams.md#local14-review-corrections): actual root + ExecutionState/cursor → typed input и session snapshot до store.create → acquire original pin → DAGEngine.resume → drain/stop/close/finalize → отдельный cleanup. Прежний trace через run_invocation остаётся описанием более узкого invocation API, не полным lifecycle fixture. Exact setup и остатки O1 ведёт DAG integration в связанном документе; его статическая совместимость не runtime PASS. Completed restored VerifiedManifestBytes — материализованные bytes без нового IO; pending read снова проходит guard с исходным владельцем. Public production seam остаётся OUT, root-owner policy требует отдельного принятия.

### Existing composition signatures и отказы — исправление независимого P2

Сигнатуры списаны с actual кода; отсутствующая return annotation явно отмечена, не объявляется существующей типизацией. Модули классов связаны в таблице классов.

```python
# ExecutionPins, async classmethod; actual return annotation отсутствует;
# фактический результат — instance ExecutionPins, включая offline binding.
async def bind(cls, store: ExecutionStore, publications: SqliteWorldPublicationStore,
               holders: SqliteArtifactHolders, registry: ArtifactFormatRegistryBinding,
               manifest_contract: ArtifactFormatContract[bytes], manifest_version: int,
               manifest_budget: int, *, binding_key: str = "default"):

# InvocationCoordinator, classmethod; actual return annotation отсутствует;
# фактически возвращает coordinator.
def create(cls, plan: ExecutionPlan, execution_id: ExecutionId, revision: PlanRevision,
           root: NodeId, limit: int, input: BaseModel | None,
           identity_required: bool = False):

async def run_invocation(
    self, plan: ExecutionPlan, execution_id: ExecutionId, root: NodeId,
    revision: PlanRevision, store: ExecutionStore, *, owner: str, workers: int,
    invocation_limit: int, input: BaseModel | None = None, lease_seconds: int = 300,
    prior_outputs: tuple[OutputRecord[BaseModel], ...] = (),
    identity_required: bool = False,
    _coordinator_out: list[tuple[InvocationCoordinator, Claim]] | None = None,
) -> InvocationRecord:
```

bind: invalid manifest profile → ValueError; unavailable store errors OSError/OperationalError/closed-connection ProgrammingError допускают только existing namespace offline recovery; чужой binding → PackIdentityConflict; other infrastructure exceptions не маскируются. acquire: existing PackIdentityConflict/PackClosed/PackIntentUnavailable и storage failures остаются owning outcomes, не ManifestReadRefusal автоматически. Reader guard отдельно отображает применимые pin exceptions.

create вызывает allocate и, при input, encode: TypeError на чужой registered input, immutable-value/JSON ValidationError на недопустимый payload; plan/registry failures не объявлять business refusal. run_invocation: ValueError при workers<1; OwnershipConflict при stopping execution; RestoreFailure при identity policy/plan/input mismatch и недопустимом pending identity-required restore; store claim/restore/storage failures и cancellation сохраняются. finally освобождает claim, кроме явного handoff через _coordinator_out. Это trace relevant error branches, не новый закрытый exception union общего Engine. Проверка local fixture должна отдельно предъявить результат каждого setup шага, а не ловить все исключения как Pack error.

## POJO: поля, назначение и папки

Actual модули ниже; целевая отдельная папка каждого названного класса — по правилу размещения выше. Это reuse inventory, не разрешение копирования. Для сокращённых семейств строка перечисляет каждый concrete класс; поля объявлены один раз в owning base.

| POJO / actual модуль | Поля и смысл |
|---|---|
| ManifestPinRead — [pinnedManifest.py](../../backend/app/dataModel/worldPack/read/pinnedManifest.py) | store_id:UUID namespace; execution_id/invocation_id owning invocation; logical_read_key/pin_id stable caller keys; world_uid expected world; max_bytes caller budget с trusted ceiling guard |
| ManifestAddress — тот же модуль | ref:ArtifactRef и key:CacheKey[bytes]; адрес, не authority |
| ManifestStorageRead — тот же | pin:ManifestPinRead, address:ManifestAddress |
| ManifestCachedRead — тот же | Наследует pin/address; entry:CacheEntry[bytes]; не копировать storage fields |
| VerifiedManifestBytes — тот же | ref:ArtifactRef, payload:bytes; проверенный результат, не live hold |
| ManifestReadRefusal — тот же | pin_id:str, ref:ArtifactRef или None, reason:ManifestReadReason; отдельный outcome |
| PackPreparationEmptyInput — [operations.py](../../backend/app/dataModel/worldPack/preparation/operations.py) | base_publication:WorldPublicationRef, initial_assembly:PackAssemblyInput |
| PackWildernessChunkWrite — operations.py | part:PackWildernessChunkPartInput, refine_role:ChunkRefineRole или None, metadata_inputs:tuple[PackMetadataInputEvidence,...] |
| PackWildernessChunkInput — operations.py | Наследует chunk write fields; state:PackPreparationState |
| PackWildernessChunksInput — operations.py | state; entries:tuple exact PackWildernessChunkWrite; batch не tuple single-input со state в каждой записи |
| PackTileGradeSlotsInput / PackLocationGradeSlotsInput / PackSpatialRootInput / PackCoarseClimateInput / PackLocationsIndexInput — operations.py | state; part соответственно PackTileGradeSlotsPartInput / PackLocationGradeSlotsPartInput / PackSpatialRootPartInput / PackCoarseClimatePartInput / PackLocationsIndexPartInput |
| PackDeletePartInput / PackDeleteLocationTerrainInput / PackDeleteSettlementStructureInput — operations.py | state; address соответственно PackPartAddress / PackLocationTerrainAddress / PackSettlementAddress |
| _PackPartInput и перечисленные concrete part classes — [parts.py](../../backend/app/dataModel/worldPack/preparation/parts.py) | Общие address:AddressT, artifact:ArtifactRef, provenance:PackPartProvenance; specialization не повторяет поля; каждому классу отдельная папка при переносе |
| PackPreparationState — [state.py](../../backend/app/dataModel/worldPack/preparation/state.py) | base_publication, metadata_dependencies; наследует parts/assembly/assembly_provenance от единственного [_PackCompositionFields](../../backend/app/dataModel/worldPack/meta/packCompositionFields.py) |
| PackMetadataDescription / PackMetadataDependencyUse / PackMetadataInputEvidence — [metadataDependencies.py](../../backend/app/dataModel/worldPack/preparation/metadataDependencies.py) | description: subject/dependencies; use: group/source_usage/basis; evidence: input/value_fingerprint/source_usage. Это existing вложения writes, не новое Source exchange API |
| PackPreparationError / PackPreparationIssue — [errors.py](../../backend/app/dataModel/worldPack/preparation/errors.py) | Error: reason/issues; issue: code/path/message через FieldPathError. Diagnostics сохраняются, не переписываются в DAG строки |
| PackPreparationArtifactIssue / PackPreparationRetentionLimitIssue — errors.py | artifact/issue; соответственно code/resource/limit/consumed/requested/artifact. Existing carrier union, не новые ошибки этого scope |
| PinIntent — [executionPins.py](../../backend/app/db/repositories/sqlite/worldPack/executionPins.py) | store_id/execution_id/invocation_id/logical_read_key/pin_id/world_uid; existing storage input, не новый DAG context |
| CloseReceipt — [executionStore.py](../../backend/app/application/engine/contracts/invocation/executionStore.py) | store_id/execution_id/stop_revision; existing lifecycle receipt, Pack копию не создаёт |

Foreign ArtifactRef, CacheEntry/CacheKey, WorldPublicationRef, Source proof и Engine records переиспользуются по прямым imports перечисленных модулей; их schema не переписывается здесь. Отдельные папки foreign классов согласуются с владельцами, не создаются Pack.

### Вложенные owning POJO и адреса ошибок — исправление независимого P2

Existing records ниже остаются в своих actual папках; перенос в LOCAL14 запрещён. Новые adapters ссылаются на них целиком. Требования strict/frozen/extra-forbid/revalidation берутся из owning declarations, не переобъявляются в DAG.

| Класс / actual модуль | Поля, ответственность и reuse |
|---|---|
| PackAssemblyInput — [assembly.py](../../backend/app/dataModel/worldPack/preparation/assembly.py) | last_l0_mode:PackBakeMode; fine_cells_per_map_cell/world_map_cells_per_tile/fine_cell_size/map_subsurface_depth/terrain_chunk_columns:int; tiles:tuple[PackTileAssembly,...], locations:tuple[PackLocationAssembly,...], settlements:tuple[PackSettlementAssembly,...], wilderness_regions:tuple[WildernessRegionEntry,...]. Единственный metadata composition; owning scalar validators переиспользуют grid/terrain rules |
| PackChunkAssembly — assembly.py | cx/cy:int ge=0, refine_role:ChunkRefineRole или None; chunk metadata |
| PackTileAssembly — assembly.py | gx/gy:int, climate_status:ClimateBakeStatus, wilderness_refine_status:WildernessRefineStatus, chunks:tuple[PackChunkAssembly,...] |
| PackLocationAssembly — assembly.py | location_uid:EntityUid, territory_volume:TerritoryVolume, climate_status:ClimateBakeStatus; volume проходит strict_metadata_record |
| PackSettlementAssembly — assembly.py | location_uid:EntityUid, territory_volume:TerritoryVolume, structure_status:SettlementStructureStatus, packed_district_uids:tuple[EntityUid,...] |
| PackStoredProvenance — [provenance.py](../../backend/app/dataModel/worldPack/preparation/provenance.py) | source_proof:SourceDurableProof, planning:tuple[PlanDependency,...]; stored values не authority |
| PackNewPartProvenance / PackInheritedPartProvenance — provenance.py | kind:Literal['new'] / Literal['inherited']; provenance:PackStoredProvenance. PackPartProvenance — existing discriminated union по kind, не новый record |
| PackMetadataSubject — [metadataSubject.py](../../backend/app/dataModel/worldPack/preparation/metadataSubject.py) | base_publication:WorldPublicationRef, address:PackAssemblyAddress, value_fingerprint:RevisionHex; identity projection, не proof/hold |
| PackMetadataValueInputSelector — [metadataDependencies.py](../../backend/app/dataModel/worldPack/preparation/metadataDependencies.py) | kind:Literal['value'], field:PackMetadataInputField; owning semantic input slot |
| PackMetadataRegionInputSelector — тот же | kind:Literal['region_entry'], entry_index:StrictInt ge=0, field:PackRegionMetadataInputField; исходная позиция region entry. PackMetadataInputSelector — existing union по kind |
| JsonFieldError — [jsonFieldError.py](../../backend/app/dataModel/validation/importIssues/jsonFieldError.py) | code:JsonValidationCode, path:ValidatedFieldPath, message:StrictStr; location:WireLocation, wire_path:tuple[WirePart,...] непустой, schema_id:StrictStr или None, pydantic_type:ErrorType или None. path от validated POJO с canonical fields; wire_path хранит фактические aliases; location размещает POJO в документе |
| WireShapeIssue — [wireShapeIssue.py](../../backend/app/dataModel/validation/importIssues/wireShapeIssue.py) | code:JsonValidationCode, location:WireLocation, message:StrictStr, pydantic_type:ErrorType или None. Нет path/wire_path: отсутствует POJO либо declared field; нельзя синтезировать FieldPathError |
| WireLocation — [wireLocation.py](../../backend/app/dataModel/validation/importIssues/wireLocation.py) | parts:tuple[WirePart,...], default (); WirePart=StrictStr или nonnegative StrictInt; wire address, не validated value path |
| PackPreparationIssue — [errors.py](../../backend/app/dataModel/worldPack/preparation/errors.py) | code:PackPreparationIssueCode, path:ValidatedFieldPath, message:StrictStr; concrete FieldPathError, не WireShapeIssue |

Exact existing unions: PackPreparationLeafDiagnostic = JsonFieldError | WireShapeIssue | PackPreparationIssue; PackPreparationDiagnostic дополнительно допускает PackPreparationArtifactIssue(artifact:ArtifactRef, issue:PackPreparationLeafDiagnostic) и PackPreparationRetentionLimitIssue. JsonFieldError/WireShapeIssue требуют pydantic_type ровно при SCHEMA_VIOLATION. Path типы не взаимозаменяемы.

### Concrete addresses и stored metadata attribution — остаток P2 повторного ревью

Все адреса объявлены в existing [preparation/addresses.py](../../backend/app/dataModel/worldPack/preparation/addresses.py), наследуют _PackAddress (strict/frozen/extra-forbid/revalidate-always). Это логические адреса, не storage refs или validated diagnostic paths. Existing классы и файл не переносятся в LOCAL14; DAG использует их через owning request/state.

| Concrete класс | Exact поля | Ответственность / проверка |
|---|---|---|
| PackMapTileAddress | kind:Literal['map_tile']; gx:int; gy:int | Map tile part identity |
| PackChunkAddress | kind:Literal['wilderness_chunk']; gx:int; gy:int; cx:int ge=0; cy:int ge=0 | Chunk part и membership status basis; duplicate адресов отвергает owning admission |
| PackLocationTerrainAddress | kind:Literal['location_terrain']; location_uid:EntityUid | Payload address delete_location_terrain; не metadata address |
| PackSettlementAddress | kind:Literal['settlement']; location_uid:EntityUid | Settlement payload; при delete связан с отдельным PackSettlementMetadataAddress |
| PackCoarseClimateAddress | kind:Literal['climate_coarse'] | Единственный coarse part slot, без координат |
| PackFineClimateAddress | kind:Literal['climate_fine']; gx:int; gy:int | Fine climate slot по tile |
| PackLocationsIndexAddress | kind:Literal['locations_index'] | Единственный locations-index slot |
| PackSpatialRootAddress | kind:Literal['spatial_root']; domain:SpatialDatasetKind | Root slot конкретного spatial domain |
| PackTileGradeSlotsAddress | kind:Literal['tile_grade_slots']; gx:int; gy:int | Tile grades; не map_tile/fine-climate slot |
| PackLocationGradeSlotsAddress | kind:Literal['location_grade_slots']; location_uid:EntityUid | Location grades; не location terrain |
| PackAssemblyHeaderAddress | kind:Literal['header'] | Header metadata projection |
| PackTileMetadataAddress | kind:Literal['tile']; gx:int; gy:int | Tile row subject/provenance/status |
| PackChunkMetadataAddress | kind:Literal['chunk']; gx:int; gy:int; cx:int ge=0; cy:int ge=0 | Chunk metadata projection, отдельный от payload address |
| PackLocationMetadataAddress | kind:Literal['location']; location_uid:EntityUid | Location assembly row и связанный metadata binding |
| PackSettlementMetadataAddress | kind:Literal['settlement']; location_uid:EntityUid | Settlement metadata row; несмотря на совпадающий kind с payload, другой owning класс/union |
| PackRegionMetadataAddress | kind:Literal['region']; region_uid:EntityUid | Region metadata projection |

PackPartAddress — discriminated union по kind первых десяти concrete вариантов таблицы. PackAssemblyAddress — discriminated union по kind последних шести. Это existing aliases, не POJO wrappers; объединять их в новый универсальный адрес нельзя. delete_part принимает PackPartAddress и фильтрует parts; location/settlement delete дополнительно строят соответствующий metadata address и удаляют row/provenance/dependency. Проверка: совпадение scalar UID не разрешает заменить concrete адрес соседнего назначения; unaffected records сохраняются.

Следующие existing классы объявлены в [meta/metadataAttribution.py](../../backend/app/dataModel/worldPack/meta/metadataAttribution.py), наследуют _PackMetadataValue с strict/frozen/extra-forbid/revalidate-always и validate_immutable. Они непосредственно читаются chunk transition, не являются внешним Source exchange API.

| Класс | Exact поля | Ответственность и критерий сохранения |
|---|---|---|
| PackWildernessStatusBasis | chunk_addresses:tuple[PackChunkAddress,...]; expected_chunks:int или None | Зафиксированные operands вычисления wilderness status. None — явный вариант, не missing. POJO сам не объявляет ge/uniqueness для expected_chunks/addresses; дополнительные invariants проверяются owning validators |
| PackMetadataGroupAdmission | group:PackMetadataGroup; selection:SourceProofSelection; basis:PackWildernessStatusBasis или None | Связь metadata group с subset owning Source proof и Pack basis. selection не вычисляется/не интерпретируется DAG; basis nullable по группе, не произвольное оправдание stale status |
| PackMetadataAttribution | groups:tuple[PackMetadataGroupAdmission,...] | Durable attribution групп одной строки, не копия значений assembly |
| PackStoredAssemblyProvenance | address:PackAssemblyAddress; provenance:PackStoredProvenance; attribution:PackMetadataAttribution или None | Persisted binding строки. Nullable attribution сохраняет различие отсутствующего detailed attribution; нельзя заменить None пустым groups или выдать за ready evidence |

PackMetadataGroup — existing closed enum этого модуля: header scalar groups, IDENTITY, CLIMATE_STATUS, WILDERNESS_REFINE_STATUS, REFINE_ROLE, TERRITORY_VOLUME, PACKED_DISTRICT_UIDS, STRUCTURE_STATUS и region groups. Не создавать DAG enum-копию. Полный exact roster берётся из связанного owning объявления.

В apply_wilderness_chunks stored_bindings индексируются по address. Изменение description помечает адрес changed; дополнительно stored.attribution.groups с WILDERNESS_REFINE_STATUS сравниваются с новым basis (текущий набор chunk addresses, expected_chunks=None). Несовпадение инвалидирует stored binding; остальные assembly_provenance сохраняются. Поэтому equality values без equality usage/basis не гарантирует сохранения provenance. Acceptance: unchanged values/usage/basis сохраняют binding; changed membership либо прежний expected_chunks иной, чем новый None, инвалидирует затронутый binding; untouched row и Source selection не реконструируются. Existing tests test_stored_status_basis_must_match_provisional_basis и test_unchanged_values_basis_and_usage_preserve_bindings — адресные кандидаты проверки, нового прогона этим дополнением нет.

Adapter transport обязан сохранить concrete variant, code, все path/location/wire_path/schema_id/pydantic_type/message, artifact context и порядок issues, а не только reason. Если owning schema admission внутри write получает ValidationError, validate_preparation_input преобразует её через pydantic_issues в existing JsonFieldError/WireShapeIssue; collector агрегирует с Pack issues, structural diagnosis даёт INVALID_INPUT. Отказ Engine encode до public call — transport failure, не автоматически PackPreparationFailure.

F3 исправлен в [test_preparation_wilderness_chunks.py](../../backend/tests/spatial_pack/test_preparation_wilderness_chunks.py)::test_forged_batch_aggregates_before_transition: assertion теперь JsonFieldError с typed root/variant/projection, пустой wire location, exact wire_path и pydantic_type. Сохранены четыре issues/порядок/no-transition; добавлен JSON round-trip полного PackPreparationError с проверкой concrete variants. Runtime diagnostic ради теста не менялся. Независимый адресный прогон 15 batch tests подтверждён повторным ревью 01a26b5a-fccf-7bf2-9963-b1ac2a5dce83; полный transport через будущий node adapter и полная независимая приёмка code change этим не закрыты.

## Planned DAG POJO — узкая схема и отсутствие дублей

Только 3 read и 11 write из таблицы методов. Exact names для input/output — prefix согласованной leaf + Input/Output; read prefixes ResolvePackManifest, ReadVerifiedPackManifest, AdmitCachedPackManifest; write prefixes StartEmptyPack, WritePackWildernessChunk, WritePackWildernessChunks, WritePackTileGradeSlots, WritePackLocationGradeSlots, WritePackSpatialRoot, WritePackCoarseClimate, ReplacePackLocationsIndex, DeletePackPart, DeletePackLocationTerrain, DeletePackSettlementStructure.

| Proposed класс/семейство | Поля / отдельная обязанность | Проверка reuse |
|---|---|---|
| Каждый из 14 Input | kind:exact Literal; request:точный owning Input таблицы | Тот же concrete Input используется leaf и family union; не создавать второй LeafInput |
| Каждый из 14 Output | kind:соответствующий Literal; value:точный owning результат/отказ таблицы | Тот же Output в leaf/family; не копировать поля state/ref/payload/refusal |
| PackPreparationNodeError | error:existing PackPreparationError; adapter к existing NodeError | Не новый reason enum, не копия issue/path |
| ReadPackInput / ReadPackOutput | command:PackReadCommand / result:PackReadItemOutput; закрытые discriminated unions ровно 3 Input/Output выше | Единственное поле каждого класса; никаких дополнительных One/All wrappers |
| WritePackInput / WritePackOutput | command:PackWriteCommand / result:PackWriteItemOutput; закрытые discriminated unions ровно 11 Input/Output выше | Единственное поле каждого класса; owning request/state не копируются |
| ReadPackPending / WritePackPending | operation:Literal согласованных 3 read либо 11 write leaf names | Только выбранная ожидаемая операция; no request/state/identity/context; existing CallResults.get с exact target |

Каждый concrete planned класс получает отдельную папку. Exact outer/continuation declarations предъявлены DAG-интеграцией 2026-12-12, но ещё не приняты пользователем. Всего 35 proposed POJO: 28 operation, 4 family, 2 pending, 1 error adapter. Все новые поля required без defaults; strict/frozen/extra-forbid/revalidate-always. Existing owning config/defaults не менять. Read/write POJO C размещаются соответственно в dataModel/engine/nodes/pack/read/C/model.py и write/C/model.py; error adapter — errors/PackPreparationNodeError/model.py. Existing CallTarget/CallRequest/CallResults и outcome variants повторно не объявлять. В коде proposed Pack wrappers не найдены: это static reuse review проекта, не PASS реализации.

### Concrete DAG classes/methods — дельта владельца на согласование

Каждый executable C размещается отдельно: `application/engine/nodes/pack/C/implementation.py`. Новые 16 классов — ReadPackNode, WritePackNode и 14 классов с префиксами списка выше плюс Node. Например WritePackWildernessChunksNode. Это concrete roster, не runtime factory. Предыдущие строки о непредъявленных именах/outer POJO уточнены этой дельтой; lifecycle entrypoint по-прежнему отсутствует.

| Класс / метод | Ответственность и POJO | Критерий проверки |
|---|---|---|
| Каждый XNode leaf: async execute(input:XInput) → XOutput | Read dependency только PinnedManifestReader; write dependency только PackPreparationService; один corresponding public method из таблицы Pack | Один call; exact owning values/error; batch не цикл single; domain algorithms не переносятся |
| Каждый leaf: prepare_input(view:DAGReadView) → XInput | Без explicit invocation input отказывает RuntimeError до domain effect | Никакого скрытого построения request из view |
| ReadPackNode.start(ReadPackInput) → NodeStep[ReadPackOutput,ReadPackPending]; resume(ReadPackPending,ResumeEvent) → тот же NodeStep | Выбор ровно одного из 3 CALL; parent без Pack service dependency | CallKey('operation') + exact target; event.get(key,target); concrete Output и kind совпадают с Pending.operation |
| WritePackNode.start(WritePackInput) → NodeStep[WritePackOutput,WritePackPending]; resume(WritePackPending,ResumeEvent) → тот же NodeStep | Один из 11 CALL, возврат existing state/error | No parent→domain/node.execute; после отказа следующий CALL не возникает |

Read error type — Never, error_types=(); ManifestReadRefusal остаётся value. Write error adapter — PackPreparationNodeError(error:PackPreparationError); только PackPreparationFailure оборачивается PythonNodeError, parent сохраняет тот же error. CallCancelled следует existing cancellation path; runtime failure не становится domain error/success. Domain diagnostics/порядок/typed paths сохраняются.

Registration PROPOSED: contract_id `engine.pack.<NodeId>`, version `1`; continuation `engine.pack.read_pack.pending` / `engine.pack.write_pack.pending`, version `1`; parent register_resumable, leaf register_python. Explicit inputs: reads/deps пусты; leaf calls пусты; parent calls exact 3/11 targets. input_wait/retry_policy/error_policy=None, skip_on_replan=False. lifecycle=None предлагается только для materialized outcomes без live authority и не закрывает pin acquisition boundary. All-profile отдельно OPEN.

**Адресная lifecycle-строка:** ближайший existing owner — ExecutionAdmission.run(execution_id:ExecutionId, task_type:TaskType, *, max_passes:int, options:LLMExecutionOptions, confirmed_domain_revisions:Mapping[str,DomainRevision]|None=None, cancellation:CancellationRequest|None=None) → ExecutionResult[O], внешний delegate DAGEngine.run. По ответу DAG owner в API нет named Pack start input и before-first-step acquisition boundary; Generic LifecycleBinding тоже не даёт setup/acquire. Engine owner через координатора должен предъявить узкую concrete public boundary root input + acquire до первого шага с typed IO/Error; новый Pack facade не предлагается. Это gate manifest lifecycle, не pure writes.

Consumer disposition: ResolvePackManifestNode — новый guarded resolve; ReadVerifiedPackManifestNode — новый guarded physical read; AdmitCachedPackManifestNode — новый guarded cached admission; pending использует original pin. ReadPackNode с completed child только передаёт outcome. Local final bytes consumer — materialized computation без IO; production consumer не назначен. Terminal replay не вызывает read/acquire. Root-owner policy пока proposal.

## Gates и следующий адресный результат

1. Pack F1/F3: **IMPLEMENTED / адресные проверки прошли; полная независимая приёмка кода отдельно**. В [operations.py](../../backend/app/dataModel/worldPack/preparation/operations.py) _chunk_item_schema через GetPydanticSchema/json_or_python_schema сохраняет native JSON admission, а _exact_chunk_item применяется только в Python branch; strict/exact-class rejection не ослаблен, DAG normalization нет. Авторские 21 тест batch+diagnostics и Pyright operations.py (0 ошибок) прошли. Повторный независимый reviewer 01a26b5a-fccf-7bf2-9963-b1ac2a5dce83 запустил текущие 15 test_preparation_wilderness_chunks — OK, включая InvocationCoordinator.encode/JSON restore, strict negatives и F3. Прежние три tuple_type и старый assertion больше не текущие неизменившиеся blockers. Полный LOCAL14 CALL/restore/lifecycle PASS не выдан. Расширенный авторский preparation suite ранее дал 7 failures в двух climate/spatial методах с ожиданиями плоских diagnostic paths; это не закрыто адресным batch-прогоном и здесь не перепроверялось.
2. DAG integration LOCAL14: получить приёмку предъявленных новых class/method/POJO/папок и outer/continuation types; проверить real CALL/error/restore по одному owning public call через existing API test composition. Для reads доказать original real root identity, protected read/pending restore, применимые drain/stop/close/finalize/cleanup и cancellation limits existing API. run_invocation не приписывать полный lifecycle. Не объявлять ранее удалённые node tests evidence. Новый public lifecycle binding принадлежит Engine ExecutionAdmission.run/DAGEngine.run и остаётся отдельным OPEN вне этого пакета; его будущие гарантии/критерии записаны в lifecycle таблице, но fixture их публичной реализацией не становится.
3. Engine/shared validation: DAG-PACK-UUID-01 вынесен отдельно; генератор runtime_uid не менять. F2 Engine typing закрыт пользователем по актуальному handoff DAG integration; сообщён текущий DAG Pyright 0. Это отдельное owning закрытие, не результат нового прогона Pack и не полная приёмка LOCAL14; прежний F2 не переоткрывается этой матрицей.
4. Folder acceptance LOCAL14: отдельная папка каждого нового класса, единственное объявление, корректные imports/registrations/тесты. Existing классы не переносить; их actual placement не превращать в дополнительную миграцию текущего scope.

Обязательные критерии: нет domain workflow внутри leaf/чужого public call внутри Pack; exact types/errors по всей цепочке; стабильная агрегация и отсутствие dependent transition после отказа; real pin/hold authority; strict Python + JSON restore; no-op/replace/delete invariants; unchanged write order; полные method responsibilities и папки. Любой OPEN обязательной строки исключает приёмку затронутого binding. Этот документ не является независимой приёмкой собственного анализа.
