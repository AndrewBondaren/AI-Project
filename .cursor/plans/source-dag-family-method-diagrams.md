# Source DAG: диаграммы, ноды и POJO

Дата: 2026-12-12. Сохранённое представление карточек [текущего плана, §6.8](gen-dag-cache-pack-source-families.md#68-source-dag-карточки-локального-ядра--2026-12-12-proposed). План определяет scope, gates и порядок поставки; этот файл визуализирует тот же проект, не вводит второй нормативный контракт. Изменения карточек и диаграмм должны синхронизироваться.

Статус: **DAG-ноды, wrappers, registrations и continuation — PROPOSED, runtime отсутствует на момент сверки**. Layout пяти public owners Source выбран; их полные materialized inputs и реализация ещё не готовы. Сохранение диаграмм не означает freeze/приёмку отсутствующих контрактов. Owning источники: [Source public boundaries](source-core-public-boundaries.md), [Source proof spec §9.1](source-proof-v2-contract-spec.md#91-публичные-значения-и-операции), [Source core CURRENT](source-core-remaining-2026-11-24.md#current--ядро-и-контракты-2026-12-12).

## 1. Семейство и интеграция с публичными методами

Одно семейство **Source в DAG**: один parent и пять operation-нод. Блок public Source ниже — доменные классы, не второе семейство DAG. Каждая operation-нода вызывает один метод своего owner. Parent не имеет доменного сервиса и обращается к leaf только через Engine CALL.

```mermaid
flowchart TB
    Caller["Внешний caller локального DAG<br/>production caller пока не назначен"]

    subgraph DAG["Семейство Source — DAG, PROPOSED"]
        R["read_source<br/>ReadSourceNode<br/>выбор команды / сбор результатов"]
        A["admit_source_proof<br/>AdmitSourceProofNode"]
        B["read_source_proof<br/>ReadSourceProofNode"]
        C["admit_source_proof_groups<br/>AdmitSourceProofGroupsNode"]
        D["verify_source_proof_groups<br/>VerifySourceProofGroupsNode"]
        E["select_source_proof<br/>SelectSourceProofNode"]
        R -->|"Engine CALL: admit"| A
        R -->|"Engine CALL: read"| B
        R -->|"Engine CALL: admit_groups"| C
        R -->|"Engine CALL: verify_groups"| D
        R -->|"Engine CALL: select"| E
    end

    subgraph SRC["Публичная граница Source — реализация ещё не готова"]
        PA["SourceProofAdmissionPipelineOpenPipeline<br/>async admit(request)"]
        PB["SourceProofReadPipelineOpenPipeline<br/>async read(request)"]
        PC["SourceProofGroupAdmissionPipelineOpenPipeline<br/>async admit_groups(request)"]
        PD["SourceProofGroupVerificationPipelineOpenPipeline<br/>async verify_groups(request)"]
        PE["SourceProofSelectionPipelineOpenPipeline<br/>async select(request)"]
    end

    Caller -->|"Engine CALL"| R
    A -->|"один публичный вызов"| PA
    B -->|"один публичный вызов"| PB
    C -->|"один публичный вызов"| PC
    D -->|"один публичный вызов"| PD
    E -->|"один публичный вызов"| PE
```

Стрелки показывают вызовы; результат/ошибка возвращается обратно через тот же Engine invocation. Между пятью leaf нет обязательной последовательности. CALL не назначает новое родство за пределами семейства.

- `one` выбирает одну operation-ноду.
- Для `all` предложены непустой явный состав, последовательное выполнение в переданном порядке, один pending CALL и остановка при первом отказе. Это policy для согласования, не автоматически принятый workflow.
- `all` не запускает все пять методов автоматически и не подставляет output предыдущей операции в следующий request. Повторы сохраняют собственные позиции.
- `verify_groups` не следует безусловно за `admit_groups`.
- `write_source`, mutation/prune и генератор в этом составе отсутствуют. Production wiring и дополнительные consumers подключаются позднее.

## 2. Возврат результата и ошибки через Engine

Пример одной ветви `read`; аналогичный transport применяется к остальным четырём операциям с их собственными типами. Диаграмма не добавляет прямой вызов owner из parent.

```mermaid
sequenceDiagram
    participant C as Caller локального DAG
    participant E as Engine
    participant P as ReadSourceNode
    participant L as ReadSourceProofNode
    participant S as SourceProofReadPipelineOpenPipeline
    C->>E: CALL read_source(ReadSourceInput)
    E->>P: start(input)
    P-->>E: Call(exact target, leaf input, state)
    Note over E: Сохранить invocation / continuation
    E->>L: execute(ReadSourceProofInput)
    L->>S: await read(input.request)
    alt Owning success
        S-->>L: SourceProofResult
        L-->>E: ReadSourceProofOutput(kind, value)
        E->>P: resume(state, CallSuccess через CallResults)
        P-->>E: Complete(ReadSourceOutput) для one
        E-->>C: Успешный результат parent
    else Owning semantic refusal
        S-->>L: SourceFailure
        L-->>E: PythonNodeError(SourceNodeError(error))
        E->>P: resume(state, CallFailure через CallResults)
        P-->>E: Исходный SourceNodeError
        E-->>C: Объявленная ошибка; следующий CALL не запускается
    end
```

Infrastructure/runtime failures и cancellation сохраняют соответствующие Engine outcomes, не становятся SourceFailure или успехом. Полный foreign exception mapping зависит от окончательного Source public boundary. Restore использует existing Engine validation и предусмотренную ими CALL/target correlation. Engine replay завершённого invocation не запускает owner повторно; это не обещает replay нового CALL с другой identity. Pending leaf execution должно удовлетворять окончательным owning input/evidence preconditions. Десериализация сохранённого результата сама по себе не доказывает действительность содержащегося evidence, authority, committed finalization или physical protection; сохранение evidence в owning payload не запрещается, его применимость определяется owning контрактом. JSON round-trip не обосновывает lifecycle=None. Consumer нового effect отдельно проверяет собственные requirements; обязательный повторный READ/VERIFY ко всякому restored result не вводится.

## 3. Ноды и контракты

Все ноды принадлежат семейству Source. Proposed версия контрактов — `1`; NodeId из первой колонки не зарегистрированы. Общая declared error — SourceNodeError с исходным SourceFailure.

| NodeId / класс | Уровень | Node Input → Node Output | Proposed ContractId |
|---|---|---|---|
| read_source / ReadSourceNode | Parent, ResumablePythonNode | ReadSourceInput → ReadSourceOutput | engine.source.read |
| admit_source_proof / AdmitSourceProofNode | Leaf, PythonNode | AdmitSourceProofInput → AdmitSourceProofOutput | engine.source.proof.admit |
| read_source_proof / ReadSourceProofNode | Leaf, PythonNode | ReadSourceProofInput → ReadSourceProofOutput | engine.source.proof.read |
| admit_source_proof_groups / AdmitSourceProofGroupsNode | Leaf, PythonNode | AdmitSourceProofGroupsInput → AdmitSourceProofGroupsOutput | engine.source.proof.admit_groups |
| verify_source_proof_groups / VerifySourceProofGroupsNode | Leaf, PythonNode | VerifySourceProofGroupsInput → VerifySourceProofGroupsOutput | engine.source.proof.verify_groups |
| select_source_proof / SelectSourceProofNode | Leaf, PythonNode | SelectSourceProofInput → SelectSourceProofOutput | engine.source.proof.select |

Один корень реализации: `backend/app/application/engine/nodes/source/`. Один node-класс в одном файле: `readSourceNode.py`, `admitSourceProofNode.py`, `readSourceProofNode.py`, `admitSourceProofGroupsNode.py`, `verifySourceProofGroupsNode.py`, `selectSourceProofNode.py`. Отдельные `targets.py` и `registration.py` используют existing CallTarget/NodeContract/ContinuationContract/NodeRegistry, без второго executor и import-time registration.

Owning root: `app.application.worldData.sourceVersioning.operations`. Соответствие public классов модулям:

| Public класс / async метод | Модуль под owning root |
|---|---|
| SourceProofAdmissionPipelineOpenPipeline.admit | proofAdmissionPipelineOpenPipeline |
| SourceProofReadPipelineOpenPipeline.read | proofReadPipelineOpenPipeline |
| SourceProofGroupAdmissionPipelineOpenPipeline.admit_groups | proofGroupAdmissionPipelineOpenPipeline |
| SourceProofGroupVerificationPipelineOpenPipeline.verify_groups | proofGroupVerificationPipelineOpenPipeline |
| SourceProofSelectionPipelineOpenPipeline.select | proofSelectionPipelineOpenPipeline |

Это выбранные public цели, не обещание доступного runtime import. Все пять read-only: Source вычисляет proof/closure по полным материализованным данным; DAG не выполняет normalization, union, subset, fingerprint, Source validation или скрытое дочитывание.

## 4. POJO operation-нод и owning IO

Proposed DAG-модуль: `backend/app/dataModel/engine/nodes/source/contracts.py`. Каждый Input содержит только kind и request, каждый Output — kind и value. Kind — Literal соответствующего NodeId. Wrappers strict/frozen/extra-forbid/revalidate-always; поля обязательны без defaults, вложенные значения deep immutable.

**Окончательный тип request зависит от Source materialized-input дельты.** Existing requests ниже — semantic baseline, не готовая полная аннотация node input. Не создавать temporary Any/dict/BaseModel, зеркальные evidence DTO или optional data=None.

| Proposed node Input / Output | kind | Existing semantic request baseline | Existing тип Output.value |
|---|---|---|---|
| AdmitSourceProofInput / AdmitSourceProofOutput | admit_source_proof | SourceProofInput(world_uid, uses) | SourceProofResult |
| ReadSourceProofInput / ReadSourceProofOutput | read_source_proof | SourceProofReadInput(world_uid, proof) | SourceProofResult |
| AdmitSourceProofGroupsInput / AdmitSourceProofGroupsOutput | admit_source_proof_groups | SourceProofGroupsInput(groups) | SourceProofGroupsResult |
| VerifySourceProofGroupsInput / VerifySourceProofGroupsOutput | verify_source_proof_groups | SourceProofGroupsVerifyInput(expected, result) | SourceProofGroupsResult |
| SelectSourceProofInput / SelectSourceProofOutput | select_source_proof | SourceProofSelectInput(world_uid, proof, selection) | SourceProofResult |

Existing owning модели под `app.dataModel.sourceVersioning` переиспользуются без копирования полей:

| Source POJO | Поля | Модуль / смысл |
|---|---|---|
| SourceProofResult | proof: SourceDurableProof; durable_refs: tuple[ArtifactRef, ...] | sourceProofResult; proof/full closure, не hold/lease; construction не доказывает исполненный admission |
| SourceProofGroupsResult | admission: SourceProofResult; selections: tuple[SourceProofSelection, ...] | sourceProofGroups; selections соответствуют исходным группам после owning проверки |
| SourceProofSelection | proof_fingerprint; dependency_indices | sourceProofSelection; selection конкретного proof, не переносится автоматически на subset proof |
| SourceFailure | operation; field_issues; logic_issues | sourceErrors; owning отказ с original diagnostics |

SourceFailure возвращается методом как POJO. Leaf переводит только этот исход в PythonNodeError(SourceNodeError(error=result)), а success помещает в свой Output. Source field/logic codes, paths и original positions не переопределяются в DAG.

## 5. Parent POJO, aliases и continuation

Все записи таблицы — PROPOSED. Unions команд/результатов discriminated по kind; aliases не являются новыми records или общим Engine union.

| POJO / alias | Поля или состав | Назначение |
|---|---|---|
| SourceReadCommand | Union пяти operation Input из §4 | Закрытый выбор операции |
| SourceReadItemOutput | Union пяти operation Output из §4 | Результат соответствующей операции |
| ReadOneSourceInput | kind="one"; request: SourceReadCommand | Одна команда |
| ReadAllSourceInput | kind="all"; requests: tuple[SourceReadCommand, ...] | Непустой явный состав — proposed policy |
| ReadSourceInput | command: ReadOneSourceInput или ReadAllSourceInput | Вход parent |
| ReadOneSourceOutput | kind="one"; value: SourceReadItemOutput | Один результат |
| ReadAllSourceOutput | kind="all"; values: tuple[SourceReadItemOutput, ...] | Полный ordered результат, не partial success |
| ReadSourceOutput | result: ReadOneSourceOutput или ReadAllSourceOutput | Выход parent |
| SourceNodeError(NodeError) | error: SourceFailure | Lossless перенос owning отказа |
| ReadSourceState | request: ReadSourceInput; next_index: StrictInt ≥ 0; completed: tuple[SourceReadItemOutput, ...] | Continuation ожидающего CALL |

ReadSourceState размещается в `backend/app/dataModel/engine/nodes/source/continuation.py`; proposed контракт `engine.source.read.state`, version 1. Для one: next_index=0, completed=(). Для all: next_index < len(requests), len(completed)=next_index, variants completed[i] соответствуют requests[i]. Invalid state отклоняется при revalidation; значения не исправляются. State не содержит сервисов, scope, callbacks или второй копии decoded bodies.

## 6. Граница локальной поставки

Три внешние границы — producer полного historical набора, read authority/protected materialization и committed Source finalization — сведены в [плане: ответственность, точный открытый вопрос и условие закрытия](gen-dag-cache-pack-source-families.md#границы-source-и-точные-открытые-вопросы--2026-12-12). Там же отдельно указана наша граница owning Input/Result/Error → CALL/restore и непринятая политика One/All. Эта таблица не добавляет ноды, discovery loop или generator/publication prerequisites; topology выше сохраняется.

Необходимы полный принятый Input/Output/Error конкретной Source операции, real owner и принятые node contracts. Контракт All/order, phase/lifecycle, точные foreign errors и transitive class/type closure ещё требуют согласования. Это gates используемой операции, не требование завершить генератор или всю миграцию Source.

Порядок приёмки по прямому решению пользователя 2026-12-12: закрыть вопросы producer/read authority/materialization/finalization → провести независимое ревью нашего плана интеграции → предъявить пользователю CALL/restore contracts и One/All для принятия. Текущее описание не является предварительным согласием на эти контракты. [Сверка с legacy](gen-dag-cache-pack-source-families.md#адресная-сверка-с-legacy-и-текущими-механизмами) отделяет actual planning freshness и Pack pin/read от проектного Source witness store; topology не меняется.

Локальные доказательства: настоящий Engine CALL parent → leaf → real owner, точная correlation типов/identity, owning failure без следующего CALL, nonempty historical closure, JSON restore и exact typing. Fake collector/успешная заглушка не доказывают integration. Проверки и файловый roster — [план §6.8](gen-dag-cache-pack-source-families.md#68-source-dag-карточки-локального-ядра--2026-12-12-proposed).

Исторические partial-settlement continuation/registrations не возобновляются этим файлом: действует [correction первого маршрута](pack-source-first-route-review.md). Source 2 ведёт owning реализацию, наша сторона — семейство DAG и локальную интеграцию. Runtime этим документом не создаётся.

## 7. Finalization: бизнес-смысл, потребители и возможный trace

Уточнение 2026-12-12 сохранено по поручению пользователя после ответов Source 2 и междоменного оркестратора. **SEMANTICS** ниже — смысл Source proof v1; **ACTUAL** — найденные типы/потребители формы; **PROPOSED/OPEN** — ещё не принятые executable bindings. Это объяснение междоменных зависимостей, не новый delivery order, public API или состав нод. Owning источники: [Source spec §10.3–10.4](source-proof-v2-contract-spec.md#103-один-capture-body-и-один-finalize-witness), [CURRENT finalization](source-core-capture-prune-configuration.md#current-finalization-composition--2026-12-12), [ТЗ Pack](../../docs/tz_world_pack_storage.md), [разделение Source semantic result и physical acquisition](source-s1-s2-adoption-disposition.md). Исторические scoped рецепты не возвращаются через ссылки на старые разделы.

### Зачем нужна finalization

Finalization закрепляет конкретный capture с exact object/collection revisions и body mappings как завершённое основание historical proof. Candidate `SourceCaptureWitness(capture_uid, world_uid, capture_body)` сам по себе не подтверждает commit. После подтверждения успешного исхода и завершения очистки Engine DAG возвращает вызывающей стороне [SourceCaptureRef](../../backend/app/dataModel/sourceVersioning/sourceCaptureRef.py#L17) с полями `world_uid` и `artifact`. Поле `artifact` содержит полный ref witness (Rw), а witness указывает на capture body.

Finalization не назначает revisions, не изменяет latest, не публикует Pack/Snapshot и не превращает witness в lease или вечное удержание. Physical holds каждого required ref обеспечиваются владельцами retention отдельно от семантики Source. Hash тела удостоверяет содержимое, но один hash/constructor/seal не подтверждает Source finalization.

**Бизнес-пример:** часть Pack рассчитана по Terrain revision A и capture CA; позже latest стал B. При сохранённых historical данных/evidence proof CA продолжает проверяться по A, без подстановки B. Это подтверждает происхождение заявленных зависимостей, не корректность вычислительного алгоритма и не автоматическую допустимость reuse для нового запроса, ожидающего B. Producer отвечает за фактически использованные dependencies, consumer — за соответствие своему запросу.

При partial update неизменённая часть сохраняет provenance CA(A), пересчитанная предъявляет CB(B). Новый capture не переписывает происхождение старых частей. Разные revisions одной identity допустимы в разных captures; конфликтующие revisions внутри одного capture запрещены. Source group admission объединяет usages и сохраняет позиции selections; Pack сохраняет свои keys/basis и проверяет применимость. Полный closure каждого используемого capture v1 включает все его mapping bodies и required format edges, даже при выборе subset logical usage.

Для каждого capture в **непустом** Source proof v1 требуется подтверждённая finalization. Empty proof не требует выдуманного capture. READ/VERIFY/SELECT исторического capture не финализируют его заново и не проверяют successful replay против latest. Новый capture должен быть финализирован до первого использования его ref в durable proof. **ACCEPTED** — внутренний порядок CALL в [маршруте G0](dag-multidomain-patch-publication-draft.md#маршрут-g0). **OPEN** — внешний caller и подключение маршрута.

### Потребители: форма данных и исполняемая операция

| Потребитель | Статус и реальная граница |
|---|---|
| [SourceCaptureUsage.capture](../../backend/app/dataModel/sourceVersioning/sourceCaptureUsage.py), [SourceDurableProof.uses](../../backend/app/dataModel/sourceVersioning/sourceDurableProof.py), existing Source checkers/encoding | **ACTUAL:** употребляют ref/proof и проверяют/кодируют их форму. Это не evidence выполненного finalizer или полного public proof admission |
| [PackStoredProvenance.source_proof](../../backend/app/dataModel/worldPack/preparation/provenance.py), [PackPreparationService](../../backend/app/application/worldData/pack/preparation/packPreparationService.py), [PackPreparationValidator](../../backend/app/application/worldData/pack/preparation/packPreparationValidator.py), [WildernessChunkAdmission](../../backend/app/application/worldData/pack/preparation/wildernessChunkAdmission.py) | **ACTUAL:** хранят Source proof и выполняют локальные Pack checks, в том числе world correlation. Не вызывают готовый Source finalizer/public proof pipeline |
| Пять public proof owners §1: admit/read/admit_groups/verify_groups/select | **PROPOSED runtime:** потребляют finalized captures через полный materialized input/evidence. Полные inputs и executable owners не поставлены |
| Создание capture | [Внешний вход SourceCaptureNode](dag-multidomain-patch-publication-draft.md#внешний-вход-sourcecapturenode) задаёт данные связывающей ноды. **OPEN** — регистрация ноды, полный состав E и окончательные публичные сигнатуры участников. Forward-only SourceCaptureAdapter не восстанавливается |
| Pack metadata exchange и дальнейший final prepare/publication consumer | **PROPOSED/OPEN:** [проект обмена](pack-source-exchange-contract.md) описывает потребность в proof/closure, но не подтверждает готовность signatures/consumer binding. Старый scoped adoption отозван. LOCAL14 Pack leaf и local Source proof integration не закрывают весь exchange |

### Схема возможного вызова

Схема начинается с результата [композиции G0 и её внешнего маршрута](dag-multidomain-patch-publication-draft.md#маршрут-g0) либо с ранее завершённого capture. Далее показаны зависимости данных и возможные CALL для proof. Source finalization **не является шестой leaf read_source**, не запускается скрыто внутри proof operation и не добавляет write_source в текущий состав.

```mermaid
flowchart TD
    C["Результат G0 через Engine DAG<br/>SourceCaptureRef после подтверждения успеха и очистки"]

    H["Ранее finalized historical capture"]
    C --> I["Producer предъявляет actual usages<br/>и полный materialized input/evidence<br/>producer/read binding OPEN"]
    H --> I

    I --> D["PROPOSED DAG: CALL read_source<br/>затем CALL выбранной operation leaf"]
    D --> S["Один public Source метод<br/>admit / read / admit_groups / verify_groups / select"]
    S -->|"успех"| R["Возврат через Engine в DAG<br/>proof и durable_refs<br/>selections для grouped результата"]
    S -->|"refusal / fault / cancel"| X["Зависимый consumer не запускается<br/>исходный тип outcome сохраняется"]
    R --> P["OPEN consumer binding:<br/>DAG CALL Pack family → operation leaf"]
    P --> M["Provenance части / metadata<br/>owning final prepare и publication позднее"]
```

Выбирается нужная proof operation, а не все пять подряд. SELECT используется при конкретной нужде extraction; ADMIT_GROUPS и VERIFY_GROUPS не становятся безусловной парой. Возможный metadata consumer получает Source result через DAG вместе с исходными Pack subject/group/basis; DAG не вычисляет Source union/selection или Pack metadata. Для inherited частей сохраняются их исходные captures. Downstream publication остаётся owning процессом, не внутренним вызовом из Source.

### Участие доменов и точный остаток

| Участник | Ответственность в этом trace |
|---|---|
| Owning источник данных / producer | Exact версии и bodies; capture inputs и достоверные actual usages. Concrete producer полного historical inventory/authority binding ещё OPEN |
| Source | [SourceCaptureFinalizer](source-capture-dag-contracts.md#c2-source) выполняет чистую подготовку без IO. Внутри попытки A для нового C `TransactionalPythonNode` через Engine DAG выполняет CALL исполнительной ноды Source для `Source.check_capture`. Только при NEW после успешного `Artifacts.prepare_write` та же `TransactionalPythonNode` через Engine DAG выполняет отдельный CALL исполнительной ноды Source для `Source.append_capture`. Source отвечает за identity, ревизии, usage/closure и исходную диагностику. Proof operations остаются чистыми над материализованными входами |
| Artifacts | Protected materialization, physical integrity/seals, holds и GC. Не удостоверяет Source semantic finalization одним physical seal |
| Snapshot через Publication | Общая физическая транзакция и определение исхода операции. Не назначает Source rows и не заменяет Source witness записью OperationRecord |
| Pack | Provenance своих payload/metadata, matching ожидаемых dependencies, inheritance и completeness конечного состава. Не вызывает Source напрямую |
| Engine DAG | Выбор/порядок принятых public операций, CALL, exact typed transport/restore; один public owning вызов на leaf |
| Snapshot | Свой apply/publication contract. Snapshot.apply не prerequisite создания Source capture и не прямой caller Source |

**OPEN** — [проверка исполнимости G0 и подключение G1–G3](source-capture-dag-contracts.md#e-порядок-уточнения-и-критерии-закрытия), включая полный исторический набор, полномочия чтения, материализацию BLOB/SQL_ROWS и подтверждение происхождения witness. Предварительная проверка внутри транзакции не заменяет подтверждённое чтение после commit. За writer и seal отвечают [Artifacts в G0](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0).

Все эти границы согласуются через координатора и владельцев. Полный Source→Pack metadata exchange, publication completion, target publication acquisition и production generator wiring не prerequisites локального proof-ядра. При этом meaningful local proof evidence требует real finalized historical input, а не fabricated fixture, выдаваемой за authority. Порядок приёмки остаётся §6: закрытие верхних вопросов → независимое ревью integration plan → решение пользователя по CALL/restore и One/All. Эта фиксация не является PASS или code-go.
