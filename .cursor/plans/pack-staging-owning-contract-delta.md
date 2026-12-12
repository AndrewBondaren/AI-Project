# Pack owning delta: staging / completion cutover

2026-11-21. Документальный пакет для координатора. Направление public Artifacts staging → public Publication completion принято; exact Pack split ниже PROPOSED. Runtime не принят. Общая карта pack-staging-completion-cutover.md не изменяется; input preparation, реальные producers, write_changes и новые NodeIds вне scope.

## Inventory helper

### Ответ owning Pack на DAG preflight A–F — 2026-12-12

Read-only сверка текущих declarations; тесты не запускались. Сообщение DAG не является independent PASS или разрешением runtime. Координатор остаётся указанным в актуальном AGENTS; исторический адресат 01a250e0 не переназначает его. Ноды, read_pack/write_pack, Engine CALL, commands/results/continuation/registration ведёт чат DAG; Pack не дублирует эту работу. Три предложенных manifest leaf пока не frozen.

**A — actual public inventory.** Общий класс `application/worldData/pack/preparation/packPreparationService.py::PackPreparationService`. Все методы ниже синхронны, принимают один `request` указанного named типа из `dataModel/worldPack/preparation/operations.py`, возвращают `PackPreparationState` из `state.py`. Owning exception — `preparation/errors.py::PackPreparationFailure(error: PackPreparationError)`, POJO ошибки — `dataModel/worldPack/preparation/errors.py`. Наличие enum не доказывает исчерпывающего error mapping будущих операций.

| Метод | Тип request |
|---|---|
| start_empty | PackPreparationEmptyInput |
| write_wilderness_chunk | PackWildernessChunkInput |
| write_wilderness_chunks | PackWildernessChunksInput |
| write_tile_grade_slots | PackTileGradeSlotsInput |
| write_location_grade_slots | PackLocationGradeSlotsInput |
| write_spatial_root | PackSpatialRootInput |
| write_coarse_climate | PackCoarseClimateInput |
| replace_locations_index | PackLocationsIndexInput |
| delete_part | PackDeletePartInput |
| delete_location_terrain | PackDeleteLocationTerrainInput |
| delete_settlement_structure | PackDeleteSettlementStructureInput |

Ограничения: pure state transitions не приобретают protection и не удостоверяют Source authority. start_empty требует base без Pack и пустых metadata collections. Spatial/grade writes явно отказывают inherited provenance без verified pinned-base admission; проверка world нового proof не заменяет provenance verification. Batch — отдельный actual метод, его нельзя исключить старым roster команд. Поиск target methods в application Pack не обнаружил start_from_base, sync_grid_metadata, set_last_l0_mode, write_map_tile/location_terrain/settlement_structure/fine_climate, replace_region_index, recalculate_wilderness_status, delete_wilderness_chunk/fine_climate и metadata exchange методов D. Legacy не объявляется заменой.

**B — owning readiness.** Очередь ниже уточняет зависимости, а не меняет принятую таблицу поставки основного Pack-плана. Сейчас разрешена аналитика: exact mapping read identity и metadata/closure → сверка координатора → решение пользователя о контракте и зависимой реализации. Затем owning implementation по принятому порядку основного плана, локальные проверки атомарных операций, полный consumer cutover, отдельное удаление legacy, отдельный аудит имён, заключительные согласованные DAG bindings. Неподтверждённые signatures не реализовывать. Для каждой операции требуются named immutable state, точные diagnostics/aggregation и отсутствие следующего эффекта после отказа. Existing evidence-кандидаты: tests/spatial_pack/test_preparation_diagnostics.py::test_nested_errors_are_aggregated_before_dependent_work; test_preparation_wilderness_chunks.py::test_forged_batch_aggregates_before_transition; test_preparation_climate_write.py::test_spatial_root_rejects_foreign_and_inherited_provenance. Они найдены статически, нового PASS нет. Forged instances в negative tests не разрешают обход admission в реализации.

**C — manifest identity/lifetime.** Actual `application/worldData/pack/read/pinnedManifestReader.py::PinnedManifestReader` имеет async resolve(ManifestPinRead) → ManifestAddress | ManifestReadRefusal, read_verified(ManifestStorageRead) и admit_cached(ManifestCachedRead) → VerifiedManifestBytes | ManifestReadRefusal. POJO — `dataModel/worldPack/read/pinnedManifest.py`; storage request содержит pin/address, cached добавляет entry. Все три вызова открывают manifest_guard; verified/cached проверяют совпадение ref/key, cached дополнительно digest/size, общий admission — codec/world/version. Refusal enum там же; structural validation и infrastructure exceptions не объявляются автоматически ManifestReadRefusal.

При nested CALL передавать identity уже приобретённого pin: store_id/execution_id/invocation_id/logical_read_key/pin_id/world_uid/max_bytes. Child invocation не становится owner заменой invocation_id. Сохранённый ManifestAddress или VerifiedManifestBytes — данные прежнего результата, не продолжающийся guard или live authority. Для нового physical/cache read используются existing public admission методы с исходным pin; повторное использование сохранённого outcome без нового чтения требует отдельного решения Engine о допустимом lifetime/consumer guarantee. OPEN через координатора: кто владеет исходным pin в CALL, до какого terminal/drain его удерживает и какой consumer использует сохранённый результат. Новых receipt/pin/cache/codec систем не требуется; автоматический Cache workflow и all-read не следуют из этих leaf-кандидатов.

**D — metadata exchange.** Actual `metadataDependencies.py` уже объявляет PackMetadataDescription(subject, dependencies) и PackMetadataDependencyUse(group, source_usage, basis). Actual Source `sourceProofGroups.py` объявляет SourceProofGroupsInput.groups и SourceProofGroupsResult(admission, selections). Target exchange: describe historical requests → DAG Source select → import; describe dependencies[i].source_usage → ordered groups[i] → successful result → bind с исходными subject/group/basis, result.admission.proof и positional selections[i]. Это proposed field mapping, не implemented Pack API. describe_metadata/bind_metadata_provenance/describe_metadata_usage_requests/import_metadata_usage/describe_source_closure_requests не найдены. Exact Pack input/result/signatures/errors для них OPEN: не выводить новые DTO из этой схемы. Pack не вычисляет Source subset/union/fingerprint, не вызывает Source helpers; admit_groups/verify_groups не назначаются безусловной двойной операцией. Acceptance: stale subject/base, missing/duplicate groups, foreign world/proof, aggregation независимых ошибок; failure запрещает dependent bind/write. Исходные position/group/basis сохраняются, caller equality не authentication.

**E — final composition/closure.** Actual SourceProofResult.proof/durable_refs — только исходные owning поля. Exact consumer field final Pack input остаётся OPEN; source_closures из старого proposal не добавляется. Pack должен предъявить coverage всех uses конечного state (включая inherited parts и assembly metadata), Source — публичный authoritative результат полного proof/refs и lifetime, Publication — scoped protection/completion consumer. Дедупликация physical refs не удаляет отдельные semantic uses. Caller-built DTO, pin/hold и equality копий не подтверждают происхождение. Адресный вопрос Source/Pack через координатора: какой existing authoritative output связывает каждый use с финальным составом и в какое exact Pack input field он передаётся без Source знания Pack DTO?

**F — staging/completion.** Действует единственная цепочка следующего раздела: pure Pack material → concrete bytes format → Artifacts prepare → authoritative permit/authorized stage → pure Pack admission → Publication completion → candidate после confirmed commit. Old prepare со stage/finish не target. Prepare/activate/release раздельны; target prepare_material/admit_staged/read_part и новые target activate/release не подтверждены preflight, legacy lifecycle не выдаётся за их реализацию. Exact final input/evidence/errors и semantic format cutover — Pack; issuer/permit и completion/unknown/cancel/replay — foreign owners через координатора. Чужой Snapshot/Time/Lifecycle/Artifacts PASS не закрывает Pack. Runtime, новая node topology и генератор/gameplay остаются вне этого аналитического поручения.

### Повторная статическая сверка — 2026-12-12

Это owning proposal для координатора `Between domain operations`, `01a218a4-bfc5-7012-b18b-8ed986cc786d`, не независимая приёмка и не code-go. Shared cutover-карта не редактируется. Поиск по `backend --glob '*.py'` подтвердил прежние четыре вызова helper и три прямых импорта без aliases; иных текстовых ссылок на helper/его модуль не найдено. `prepare_material`, `admit_staged`, `PackPreparationOperation` не найдены. Динамическая composition этим поиском не доказана.

**Поправка к историческим Source OPEN:** actual `dataModel/sourceVersioning/sourceDurableProof.py::SourceDurableProof` и `sourceProofResult.py::SourceProofResult(proof, durable_refs)` существуют. Нельзя повторять, что Source proof DTO отсутствует. Конструктор результата не вычисляет closure и не приобретает holds; наличие этих полей не доказывает authoritative Pack binding. В обоих файлах остаётся явный TODO SOURCE-TYPED-ERRORS; точный admission/error transport для этого маршрута требует owning сверки, а не локальной копии DTO.

| Звено | Actual / accepted | Единственный proposed mapping и точный остаток |
|---|---|---|
| Готовый input → material | Pure writes существуют; final PackPreparationInput и producer не найдены | `PackManifestPreparationOpenPipeline.prepare_material(PackPreparationInput) -> PackManifestMaterial`; content: bytes, request сохраняет исходную identity. Pack должен предъявить readiness predicates и поля evidence, exact codes/paths до freeze |
| Format binding | `encoding/manifestFormat.py::manifest_format(max_bytes)` возвращает ArtifactFormatContract[bytes]; key из manifestStorageFormat.py, BLOB, storage version 1. Callback сейчас вызывает decode_manifest | Сохранить существующие key/version; semantic decode/checks остаются Pack-owned. Перенос callback обязан иметь эквивалентные negative cases; конкретная регистрация новой specialization ещё не принята |
| Prepare → authority → stage | prepare_stage принимает ArtifactPrepareStageInput[C], stage — ArtifactAuthorizedStageInput[C]. StageAttemptService.begin принимает StageBeginInput и возвращает StageAttemptResult | material.content → prepare.content → PreparedArtifact[bytes]; descriptor → StageBinding.artifact, issued lease → StageBinding.lease. Только allowed.permit → authorized.permit, тот же prepared → authorized.prepared. Source stage_id и lawful issuer/error mapping согласовать у Artifacts/Publication; structural permit не authority. Confirmed/refused/unresolved не превращать в allowed |
| Stage → Pack | ArtifactRef — actual результат stage; pure consumer отсутствует | ref → PackStagedManifestInput.artifact; исходные material и lease сохраняются. Consumer проверяет descriptor/content/identity, но не подтверждает live fence/holds/READY |
| Source → closure → completion | SourceProofResult.proof/durable_refs существуют; physical acquisition policy и Prepared CLOSED приняты 09 декабря | Pack связывает proof с каждым использованием part/metadata; Source удостоверяет semantic closure. Exact public completion Input.field, scoped authority и исчерпывающий target set предъявляет Publication совместно с Source/Artifacts. DAG не вычисляет closure |
| Commit → candidate/replay | PreparedPackCandidate существует; старый helper вызывает standalone finish | Только public Publication completion после confirmed outer commit выдаёт existing candidate. Полные signature/result/error/persisted exact replay ещё не предъявлены в owning completion-документе; произвольный OperationRecord не замена |

**Адресный пакет вопросов через координатора (не повторное согласование retention):**

1. Pack: утвердить точные поля final input/body/evidence и полный PackPreparationFailure mapping для malformed input, descriptor mismatch, identity mismatch и budget; какие независимые ошибки агрегируются и какие зависимые проверки пропускаются? До этого producer/consumer не freeze.
2. Artifacts + Publication: подтвердить concrete lawful lease issuer и StageAttemptService.begin mapping, источник stage_id, allowed/confirmed/refused/unresolved и transport declared errors для Pack specialization. Как существующая composition привязывает manifest bytes и trusted budget без semantic callback в Artifacts? Наличие generic core не требует новой реализации ядра.
3. Source + Pack: какой concrete public output удостоверяет proof и durable_refs для каждого part/metadata use, как он связывается с material.request и как scoped lifetime защищён от release? Предъявить точные поля и owning ошибки; Source не принимает Pack metadata DTO. Уже существующие SourceProofResult/SourceDurableProof переиспользовать по их гарантиям.
4. Publication + Artifacts: назвать public completion class/method/Input/Result/Error, соответствие material/artifact/closure/protection полям input, persisted exact candidate/set и результаты replay после READY/cancel/publication. Подтвердить candidate только после commit и reconciliation при unknown; не оборачивать standalone finish как scoped UOW.

**Очередь поставки без изменения утверждённого execution order:** (1) закрыть четыре адресных mapping выше через координатора и решение пользователя; acceptance — полные concrete signatures/POJO/errors и непрерывный Output.field → Input.field. (2) После отдельного разрешения зависимой реализации — Pack pure producer/consumer и перенос semantic checks; acceptance — deterministic bytes, strict forged-input rejection, mismatch/budget errors с точными путями и без следующего эффекта. (3) Owning authority/completion dependencies и локальный synthetic caller с реальными lease/holds; acceptance — positive path, wrong world/fence/proof, missing/extra closure, rollback, cancel обеих очередностей, lost ACK и exact replay без restage. (4) Перенести все четыре existing consumer call sites с сохранением negative/READY/pinned checks; повторить imports/aliases/composition inventory. (5) Отдельно удалить весь legacy Pack после полного consumer cutover. (6) Отдельно аудит версионных имён, комментариев и переменных. (7) Последняя согласованная DAG-интеграция; новые nodes/order и production generator rollout этим планом не назначаются.

**Приёмка этого анализа по единому checklist:** scope/reuse — статически проверены; responsibility/route — target разделён, actual legacy не принят как target; типизация всей цепочки, errors/aggregation, runtime/wire, replay/lifetime — OPEN до exact owning mapping и проверок. Размещение новых тестов N/A (не создавались). Доказательства — чтение перечисленных символов и поиск callers, не runtime PASS. Три запрета DAG сохранены проектом; полнота классов публичного контракта и всех IO/Error не доказана, поэтому обязательная приёмка полного плана отклоняется. Нового evidence runtime C1–C6/independent PASS в прочитанных owning delivery/ТЗ нет; это ограничение проверки, не утверждение отсутствия иных результатов. N5 и независимый provenance не закрыты retention. Реальный benchmark старых миров отложен; L0 planning отдельно, L2 — один tile с допустимыми partial chunk updates.

Статический поиск finish_pack_preparation по backend Python-файлам:

- application/worldData/pack/encoding/preparedManifest.py: определение; production callers не найдены. Это результат статического поиска, не доказательство отсутствия динамических вызовов.
- tests/spatial_pack/test_manifest_format.py: один call site (строка 38).
- tests/spatial_pack/test_climate_field_format.py: два call sites (95, 98), отрицательные и успешный сценарии с StagedClimateFields.
- tests/spatial_pack/test_execution_pins.py: один call site (86), подготовка fixture pinned reads.

Existing helper: encode_candidate_manifest → optional climate_fields.validate → manifest_stager.stage → descriptor size/digest checks → staging.finish_preparation → READY/world/kind/fence/operation/fingerprint/exact set checks → PreparedPackCandidate. other_members/spatial_roots/climate refs не доказывают полноту нового authoritative closure. Helper и старый фасад сохраняются до переноса всех его consumers; тестовый helper не доказательство production target wiring. При cutover повторить полный поиск imports/aliases/composition и проверить production-подключение новой цепочки отдельно.

## Единственная целевая граница

Прежний проект PackPreparationOperation.prepare со staging/finish внутри отозван как target. Его local semantic checks/assembly/encoding остаются Pack-owned и переносятся в producer/consumer ниже. Имена старого wrapper/operation не сохраняют право на вызов чужих публичных операций. Existing helper остаётся только existing до cutover, не вторым target. Publication владеет completion UOW, authoritative protection admission и persisted candidate/replay; Pack не делает собственный finish либо подтверждение commit по произвольному OperationRecord. Основание: publication-preparation-completion-contract.md.

## Точные Pack declarations — предложение, не freeze

Public class PackManifestPreparationOpenPipeline, application/worldData/pack/preparation/packManifestPreparationOpenPipeline.py; interface IPackManifestPreparationOpenPipeline в application/worldData/pack/contracts/packManifestPreparationOpenPipeline.py. Методы pure, без IO/callbacks/backends:

```python
def prepare_material(self, request: PackPreparationInput) -> PackManifestMaterial: ...
def admit_staged(self, request: PackStagedManifestInput) -> PackStagedManifest: ...
```

Named records в dataModel/worldPack/preparation/manifestMaterial.py, strict/frozen/extra-forbid:

- PackManifestMaterial(request: PackPreparationInput, content: bytes).
- PackStagedManifestInput(material: PackManifestMaterial, lease: OperationLeaseRef, artifact: ArtifactRef).
- PackStagedManifest(material: PackManifestMaterial, artifact: ArtifactRef).

PackPreparationInput(operation_id, preparation_fingerprint, body) и body(state, capture, scope) — проект существующего write-контракта, не новый mirror. Его полный concrete readiness/evidence admission не доказан данным пакетом; соответствующий стык OPEN. Producer не принимает неподтверждённый body как заведомо semantic-ready. Material не capability и не persisted manifest. Повторная проверка forged records обязательна; один origin request удерживает identity, новые дубли world/fingerprint не вводятся.

Producer валидирует конечный состав и доступные semantic evidence, строит manifest и canonical bytes под trusted budget. Consumer повторно проверяет material, kind/key/version binding, nbytes и content hash artifact. Lease operation/world/preparation должны совпасть с исходным request. Fence не включается в semantic fingerprint; pure consumer не подтверждает актуальность fence, writable lease, seal или holds. Эти изменяемые условия authoritative-проверяет владелец lifecycle. Operation ID producer и authoritative preparation fingerprint producer остаются X-ID, не назначаются Publication только потому, что он выдаёт lease.

Ошибки Pack: existing PackPreparationFailure(error: PackPreparationError), reason/typed issues по owning errors. Descriptor mismatch, request/lease identity mismatch, malformed input и budgets должны получить точные paths/codes до freeze; исчерпывающий mapping пока OPEN, новых generic exceptions не вводится. Infrastructure/Artifacts/Publication ошибки проходят по owning контрактам, не становятся INVALID_INPUT. Pure retry детерминирован по исходному immutable request; никаких storage effects и cleanup в этих методах нет.

## Output → Input и closure

1. material.content передаётся в ArtifactPrepareStageInput[bytes].content. PreparedArtifact[bytes] без замены content передаётся в ArtifactAuthorizedStageInput[bytes].prepared; permit берётся из allowed результата authoritative stage-attempt admission, а не конструируется как разрешение из lease. Подробный mapping и открытые identity/error вопросы — в сверке 2026-12-12 выше. Исторический ArtifactStageInput(lease, prepared) не является текущим входом публичного stage.
2. ArtifactRef результата stage вместе с тем же material и lease поступает PackStagedManifestInput. Успешный PackStagedManifest подтверждает только локальное соответствие, не READY.
3. Publication completion получает через согласованный owning input semantic binding Pack, точный manifest ref, полный target set и authoritative protection inputs. Exact названия/типы полей completion предъявляет Publication; этот документ не объявляет чужую сигнатуру.
4. Полный target set: manifest ref + refs итоговых parts + зарегистрированный transitive payload closure + durable Source refs всех parts/metadata. Pack проверяет coverage своего состава; Source даёт semantic closure через DAG; Artifacts/Publication подтверждают protection. Material/request не заменяют эти foreign results; вычислять closure в DAG или скрыто вызывать Source из Publication запрещено. Exact closure evidence input и его связывание с material — OPEN, не заполнено tuple произвольных refs.

Нельзя выдавать candidate после admit_staged. Рекомендованный целевой disposition: Publication после confirmed outer commit возвращает existing PreparedPackCandidate(operation_id, manifest, preparation_fingerprint) в owning completion result; pending внутреннее значение до commit не имеет публичной семантики готовности. Этот consumer/result mapping требует подтверждения Publication. Нового mirror candidate или дополнительного Pack confirm pipeline не предлагается. Exact replay использует persisted candidate, не rebuild/re-stage; различающийся manifest/set конфликтует. После cancel/release/publication replay не возобновляет подготовку. Unknown outcome сохраняет owning carrier, требует reconciliation до cleanup.

## Gates и остаток

- Publication должен подтвердить exact public IO/Error, выдачу existing candidate после commit, protection authority, full set admission и durable replay. Сигнатуры не выдумываются.
- Pack: final request readiness, concrete semantic evidence/closure mapping и исчерпывающие issue paths/codes до приёмки producer/consumer.
- Координатор: замкнуть lease/material/closure/candidate цепочку, X-ID и неизменность утверждённого порядка; затем решение пользователя. До этого proposal не code-go.
- После реализации owning contracts перенести четыре test call sites с сохранением негативных/ref/READY/pinned checks; предъявить реальные production callers целевого маршрута. Проверить wrong material/ref/fence, missing/extra closure, rollback, cancel, lost ACK и replay. Только после consumer cutover удалить helper/старый фасад в отдельном legacy-шаге.

Статическая сверка выполнена; runtime tests не запускались, код не менялся. Самостоятельный staging-срез не ждёт полного Pack completion, но полный Pack-маршрут без этих gates не объявляется готовым.
