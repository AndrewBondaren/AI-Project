# DAG: общая карта междоменных процессов и контрактов

## Бизнес-смысл записи по доменам · 2026-12-14

**ACCEPTED · Один домен — один патч на операцию записи.** Каждый домен, который вносит изменения, включает их все в один патч и отвечает за его содержание. У патча один производитель, даже если изменено несколько объектов или использованы данные из разных источников.

### Как патчи доходят до Snapshot

1. **До PatchSet** каждый домен передаёт через Engine DAG свой патч в типизированной секции. Патчи разных доменов остаются раздельными. DAG сохраняет их принадлежность и передаёт готовые секции в порядке, заданном сценарием.
2. **Сборка.** `write_changes` через `CALL assemble_patch_set` передаёт секции и контекст операции в `PatchSetAssembler.assemble`. PatchSet проверяет общие связи и порядок, объединяет секции в единый неизменяемый набор и возвращает его в DAG. В наборе сохраняются содержание и принадлежность каждого патча.
3. **Публикация.** Только после успешной сборки `write_changes` через `CALL apply_snapshot` передаёт весь PatchSet в Snapshot. Snapshot проверяет актуальность исходного состояния и атомарно публикует изменения всех участников. При отказе сборки DAG не вызывает Snapshot.

Например, в [совместном сценарии](dag-write-nodes-implementation.md#L5) Subject A готовит один патч с изменениями объекта, Lifecycle — один патч с изменениями жизненного цикла, Time — один патч с изменением времени. Итого три доменных патча, один PatchSet и одна атомарная публикация.

| Участник | За что отвечает |
|---|---|
| Домен-производитель патча | Определяет цель и смысл изменения, проверяет свои предметные правила. Если нужно подтвердить происхождение результата, именно производитель указывает, какие объекты, коллекции и версии он фактически использовал. |
| Source | Проверяет заявленные версии и связи данных. Source Capture фиксирует конкретный набор исходных версий. Связь этих данных с конкретным изменением объясняет производитель патча. |
| Artifacts | Хранит и защищает содержимое, на которое ссылаются домены. При чтении проверяет право доступа, доступность и целостность данных. |
| Engine DAG | Через CALL получает подготовленные секции, передаёт их вместе с контекстом операции в PatchSet и после успешной сборки передаёт результат в Snapshot. При отказе останавливает зависимые вызовы. |
| PatchSet | Проверяет общую структуру, связи и заданный порядок секций. Возвращает единый неизменяемый набор изменений либо отказ. Сборка не записывает изменения в хранилище. |
| Snapshot, включая Publication | Проверяет актуальность исходного состояния, применяет секции с участием их владельцев и атомарно публикует общий результат. |

**OPEN · подключение Source Capture.** Владелец сценария определяет потребность в подтверждении исходных версий. Число доменных патчей не определяет число Capture. Место получения готового или создания нового Capture в конкретном сценарии относится к [интеграции после G0](source-capture-dag-contracts.md#e-порядок-уточнения-и-критерии-закрытия).

**ACTUAL — представление данных.** [`DomainSection.patches`](../../backend/app/dataModel/patch/sections/section.py#L34) допускает несколько элементов. [`LifecycleSectionBuilder`](../../backend/app/application/lifecycle/publication/sectionBuilder.py#L23) создаёт по элементу на каждый переход в одной секции. По принятому бизнес-правилу все эти переходы в пределах одной операции составляют один доменный патч. Текущий формат секции и порядок переходов сохранены.

Основания — [границы DAG, PatchSet и Snapshot](../../docs/tz_patch_system.md#L115), [состав доменной секции](../../backend/app/dataModel/patch/sections/section.py#L30) и [ответственность производителя за использованные данные](source-proof-v2-contract-spec.md#L234).

## Навигация по плану

Размещение каждой описанной ноды, её POJO, регистрации и родительских связей: [единый реестр](dag-node-layout-register.md). Реестр различает существующие файлы и целевые пути; размещение не закрывает OPEN контрактов и не означает production wiring.

Порядок поставки нод, локальные gates и проверки: [план реализации](dag-write-nodes-implementation.md). Диаграмма задаёт контракты процесса; этот отдельный план не объявляет отсутствующие bindings принятыми.

## Общая диаграмма записи по нодам · 2026-12-14

**ACCEPTED** — `write_changes` вызывает подготовку, затем сборку PatchSet и только после её успеха применение Snapshot. Состав секций задаёт конкретный сценарий. **ACTUAL / локальный PASS** — [совместная запись Subject A, Lifecycle и Time](dag-write-nodes-implementation.md#L5) в тестовой композиции и [самостоятельная запись Time](dag-write-nodes-implementation.md#L49). **OPEN** — подключение реальных производителей входов, Physics и сквозной production-сценарий N5. За текущими статусами и порядком вызовов обращаться к этому разделу и плану реализации. Ниже сохранена история согласований.

### Карта всего процесса

Сплошные стрелки показывают зависимости локальной записи. Пунктир показывает условные подключения, включая ещё не согласованные участки. Выходы предыдущих шагов получает DAG. Только вызывающая нода решает, какой CALL делать дальше. Положение ветвей на схеме не задаёт порядок между ними.

```mermaid
flowchart TD
    REQ["Запрос изменения мира<br/>operation_id и ожидаемая публикация"] --> OP["Подготовка операции · §3<br/>open_operation → L, допуск проверяется отдельно"]
    REQ --> DOM["Входы доменов · §1<br/>изменения, подтверждения и исходное время"]
    REQ -.->|"по сценарию"| PHY["Physics · OPEN<br/>закреплённые данные → расчёт → эффекты в DAG"]
    PHY -.->|"через DAG к владельцам изменений"| DOM
    OP -.->|"новые тела"| STAGE["Artifacts · §3<br/>prepare → begin → stage"]
    OP -.->|"если нужен witness"| CAP["Source Capture G0 · §3<br/>Подключение к записи · OPEN"]
    STAGE -.->|"готовые тела под L"| CAP
    STAGE -.->|"если Capture не нужен"| FIN["finish_preparation<br/>все refs операции · READY / CLOSED"]
    CAP -.->|"когда готовы все refs операции и L ещё действует"| FIN
    OP -->|"локальный тест без новых тел"| FIN
    FIN --> W["write_changes"]
    DOM --> W
    W -->|"CALL 1"| PRE["Подготовка выбранного сценария · §§1–2"]
    PRE -->|"совместный маршрут"| MIX["prepare_changes<br/>Lifecycle → Time + готовая Subject A"]
    PRE -->|"только время"| TIME["prepare_time_changes<br/>advance → section"]
    PRE -.->|"другая конфигурация"| CFG["Настройки Time<br/>single или batch → section"]
    MIX --> Q["Готовый вход сборки у write_changes"]
    TIME --> Q
    CFG -.->|"требуется совместимая сборка"| Q
    Q -->|"CALL 2"| ASM["assemble_patch_set"]
    ASM -->|"PatchSet через write_changes · CALL 3"| APPLY["apply_snapshot · §4"]
    APPLY --> RES["Сохранённый или новый результат<br/>COMMITTED / CONFLICT / REJECTED"]
    PRE -->|"отказ подготовки"| STOP["Остановить зависимые вызовы<br/>вернуть причину"]
    ASM -->|"отказ сборки"| STOP
    APPLY -->|"ошибка, отмена или неизвестный исход"| ERR["Сохранить категорию исхода<br/>без автоматического повтора"]
    classDef proposed fill:#fff3d6,stroke:#aa731a,color:#50320a
    class CAP,PHY proposed
```

### 1. От подготовки операции до результата

Диаграмма показывает зависимости данных и последовательность для **совместной записи**. Синим выделены связывающие ноды, зелёным — исполнительные. Стрелки CALL идут через Engine. Стрелки RETURN возвращают управление вызвавшей ноде. Повтор имени с пометкой resume означает продолжение того же вызова. Блоки до входа в DAG показывают подготовку вызывающей стороны. Их взаимный порядок и параллельность диаграмма не назначает.

```mermaid
flowchart TD
    subgraph INPUT["Входы совместной записи · до запуска write_changes"]
        OP["operation_id, world, preparation_fingerprint"] --> OPEN["Artifacts.open_operation → lease L"]
        OPEN --> ST["При необходимости staging под L<br/>В совместном тесте список пуст"]
        ST --> FIN["finish_preparation со всеми удерживаемыми refs<br/>Операция READY, admission CLOSED"]
        BASE["Одна исходная публикация мира<br/>и ожидаемые версии игроков"] --> SUB["Subject A · подготовить изменения<br/>секция, admissions и эффекты"]
        SUB -->|"admission + intent + capture"| LC["Lifecycle.prepare_create<br/>готовый переход с change_uid"]
        SUB -->|"секция, её fingerprint и эффекты"| EV["Связать эффекты Subject A с переходом"]
        LC --> EV
        BASE --> CLK["TimeCapture + duration + operation_id<br/>PrepareAdvance"]
        EV --> LR["PrepareLifecycleSectionAB<br/>changes + domain_evidence + контекст"]
        SUB -->|"готовая subject_section"| REQ["TimeLifecycleChangesInput"]
        LR --> REQ
        CLK --> REQ
        BASE -->|"контекст сборки"| REQ
    end
    FIN -->|"предусловие в хранилище"| W["write_changes"]
    REQ -->|"явный вход"| W
    W -->|"1 · CALL"| P["prepare_changes"]
    P -->|"1.1 · CALL section_request"| L["engine.lifecycle.prepare_section<br/>Lifecycle.prepare_section"]
    L -->|"RETURN LifecycleSectionAB"| P1["prepare_changes · resume"]
    P1 -->|"1.2 · CALL time_request"| T["prepare_time_changes"]
    T -->|"1.2.1 · CALL"| ADV["prepare_time_advance<br/>Time.prepare_advance"]
    ADV -->|"RETURN TimeAdvanceProposal"| TR["prepare_time_changes · resume"]
    TR -->|"1.2.2 · CALL proposal + исходный контекст"| SEC["prepare_time_section<br/>Time.prepare_section"]
    SEC -->|"RETURN TimeAdvanceSection"| TR2["prepare_time_changes · resume"]
    TR2 -->|"RETURN"| P2["prepare_changes · resume<br/>Subject A, Lifecycle, Time в этом порядке"]
    P2 -->|"RETURN TimeLifecycleAssemblyInput"| W1["write_changes · resume"]
    W1 -->|"2 · CALL"| AS["assemble_patch_set<br/>PatchSetAssembler.assemble"]
    AS -->|"RETURN TimeLifecyclePatchSet"| W2["write_changes · resume"]
    W2 -->|"3 · CALL"| AP["apply_snapshot<br/>WorldSnapshotService.apply"]
    AP -->|"RETURN TimeLifecycleSnapshotApplyResult"| W3["write_changes · resume"]
    W3 --> OUT["TimeLifecycleWriteOutput → вызывающая сторона"]
    L -.->|"отказ"| STOP["Вернуть исходный отказ через родителей<br/>Следующий CALL не запускать"]
    ADV -.->|"отказ"| STOP
    SEC -.->|"отказ"| STOP
    AS -.->|"PatchSetAssemblyRefused"| STOP
    classDef parent fill:#e0ecff,stroke:#396cb0,color:#132f59
    classDef leaf fill:#dff5e9,stroke:#23805b,color:#123f30
    classDef refusal fill:#ffeedc,stroke:#ba7125,color:#693400
    class W,W1,W2,W3,P,P1,P2,T,TR,TR2 parent
    class L,ADV,SEC,AS,AP leaf
    class STOP refusal
```

[Подготовка операции](../../backend/tests/lifecycle/support/timeLifecycleComposition.py#L111) и [формирование запроса](../../backend/tests/lifecycle/test_time_lifecycle_write_chain.py#L102) выполняются в тестовой обвязке. Вход содержит четыре значения — `section_request`, `subject_section`, `time_request`, `assembly_input`. Статус CLOSED проверяется по состоянию операции. Lease не передаётся пятым полем. `change_uid` идентифицирует переход Lifecycle, общий `operation_id` связывает запись.

Восемь разных нод видны в [корне записи](../../backend/tests/lifecycle/support/nodes/writeChanges/writeTimeLifecycleChangesNode.py), [совместной подготовке](../../backend/tests/lifecycle/support/nodes/writeChanges/prepareTimeLifecycleChangesNode.py) и [подготовке времени](../../backend/app/application/engine/nodes/time/prepareTimeChangesNode.py). Секции и зависимости создают домены. Только [assemble_patch_set](../../backend/tests/lifecycle/support/nodes/patchSet/assembleTimeLifecyclePatchSetNode.py) собирает PatchSet. Только [apply_snapshot](../../backend/tests/lifecycle/support/nodes/snapshot/applyTimeLifecycleSnapshotNode.py) вызывает публичное применение. Отмена, объявленная ошибка и сбой исполнения сохраняют свои каналы.

### 2. Какие ветви меняются в других сценариях

**Time без Lifecycle · ACTUAL.** У [WriteTimeChangesNode](../../backend/app/application/engine/nodes/time/writeTimeChangesNode.py#L20) ключ CALL `prepare_changes` адресует сразу `prepare_time_changes`. Отдельного вызова совместной подготовки нет. После получения секции сам родитель переносит её и исходный контекст в `TimePatchSetAssemblyInput`.

```mermaid
sequenceDiagram
    participant W as write_changes · Time
    participant T as prepare_time_changes
    participant A as prepare_time_advance
    participant S as prepare_time_section
    participant P as assemble_patch_set
    participant X as apply_snapshot
    W->>T: CALL PrepareAdvance
    T->>A: CALL prepare_advance
    A-->>T: Proposal или отказ
    opt Только после успешного advance
        T->>S: CALL prepare_section
        S-->>T: TimeAdvanceSection или отказ
    end
    T-->>W: Результат подготовки
    opt Только при наличии секции
        W->>P: CALL TimePatchSetAssemblyInput
        P-->>W: TimePatchSet или отказ
        opt Только после сборки
            W->>X: CALL TimePatchSet
            X-->>W: TimeSnapshotApplyResult
        end
    end
```

**Настройки Time и переходы Lifecycle.** Ниже показаны доступные варианты подготовки. Сплошные связи показывают путь данных внутри варианта, пунктир — место подключения по сценарию. Выполнение всех вариантов подряд не предусмотрено. В совместной записи из §1 переход уже подготовлен, а ветвь настроек отсутствует.

```mermaid
flowchart TD
    PC["prepare_changes · выбранный сценарий"] -.->|"команды настроек"| TS["prepare_world_time_settings_changes"]
    TS -->|"одна команда · один CALL"| SINGLE["prepare_hours_change<br/>prepare_calendar_create / update / select / remove<br/>prepare_epoch_create / update / remove"]
    TS -->|"несколько команд · один CALL"| BATCH["prepare_time_settings_batch<br/>Time.prepare_batch в порядке команд"]
    SINGLE --> RET["RETURN через родителя настроек<br/>PreparedTimeSettingsChange или отказ"]
    BATCH --> RET
    RET -->|"после успеха через prepare_changes"| SS["prepare_time_settings_section<br/>Time.prepare_section"]
    SS --> SET["WorldTimeSettingsSection"]
    PC -.->|"если требуется переход"| LX["Lifecycle · одна операция<br/>create / replacement / end / reactivate"]
    LX -->|"подготовленный переход"| LI["changes + domain_evidence + контекст"]
    PC -.->|"если переходы уже готовы"| LI
    LI -->|"CALL через родителя"| LS["engine.lifecycle.prepare_section"]
    LS --> LIFE["LifecycleSectionAB"]
```

[Диспетчер настроек](../../backend/app/application/engine/nodes/time/timeSettings/prepareWorldTimeSettingsChangesNode.py#L104) выбирает один из восьми методов или пакетный метод. [Нода секции](../../backend/app/application/engine/nodes/time/timeSettings/prepareTimeSettingsSectionNode.py) вызывается отдельно после успеха. Для Lifecycle в тестовой регистрации четыре вида переходов для A и B и одна общая нода секции. [Реестр семейств](dag-node-layout-register.md#L47) различает принадлежность и вызов. Общая production-композиция этих вариантов остаётся OPEN.

### 3. Артефакты и Source Capture до закрытия подготовки

**ACTUAL.** [Ноды Artifacts](../../backend/app/application/engine/nodes/artifacts) используют [сервис подготовки](../../backend/app/application/artifacts/staging/artifactStaging.py#L43). В §1 тест завершает подготовку с пустым набором без Capture. Подключение G0 к реальной записи остаётся OPEN.

#### Маршрут G0

**ACCEPTED · 2026-12-14.** Эта схема задаёт порядок доменных вызовов и границы попытки Source Capture. В Engine DAG подготовкой и восстановлением управляет `SourceCaptureNode`. Внутри одной физической транзакции Snapshot через Publication последовательностью и выбором ветви управляет `TransactionalPythonNode`. Внутри рамки A стрелка между исполнительными нодами сокращённо обозначает RETURN в транзакционную ноду и её следующий CALL через Engine. Каждая исполнительная нода вызывает один публичный метод своего домена. [Прямые междоменные вызовы](../rules/dag-generator-interface.mdc#обязательная-приёмка-плана-любого-домена) запрещены, в том числе через DI и callbacks. При отказе зависимые вызовы прекращаются.

**Граница проверки.** Входы G0 уже предоставлены. Реализация внешних производителей кандидата, идентификаторов, прав, полного набора и бюджетов относится к [последующей интеграции](source-capture-dag-contracts.md#e-порядок-уточнения-и-критерии-закрытия). Проверка входов обязательна. [L](dag-transactional-python-node.md#31-что-именно-подтверждает-каждая-идентичность) — допуск подготовки, C — стабильный идентификатор операции Capture, A — физическая попытка. По [составу данных Source](source-capture-dag-contracts.md#c1-исходный-набор-и-artifacts) B включает Rc и все обязательные Rb, H добавляет к B ссылку на свидетельство Rw.

**Влияние общего журнала · 17.12.2026.** [Карта по владельцам](publication-operation-exclusivity.md#5-карта-влияния-по-владельцам) охватывает также обычные операции вне G0. На ребре от подготовки к композиции [допуск A с K](publication-operation-exclusivity.md#2-порядок-допуска) предшествует предметному BEGIN. При занятом K управление возвращается вызывающей стороне до входа в транзакцию.

**PROPOSED · 12 нод.** Синие блоки показывают начало и возобновления одной и той же `SourceCaptureNode`. Фиолетовая рамка обозначает транзакционную ноду. Зелёным обозначены десять исполнительных нод, три снаружи и семь внутри. Фиолетовые блоки инфраструктуры и соседние операции в число нод G0 не входят.

```mermaid
flowchart TD
    OP["Artifacts.open_operation"] --> L["Caller · получена L"]
    L --> CONTENT{"Нужно подготовить новое тело?"}
    CONTENT -->|"да"| PA["prepare_artifact → prepare_stage<br/>PreparedArtifact"]
    PA --> BA["BeginArtifactStageNode → begin"]
    BA -->|"разрешено"| SA["stage_artifact → stage<br/>запись, проверка, seal"]
    BA -->|"уже подтверждено"| REF["Подтверждён seal для ArtifactRef<br/>актуальность hold проверяется отдельно"]
    SA --> REF
    REF -->|"следующее тело по сценарию"| CONTENT
    CONTENT -->|"все нужные тела готовы"| NEED{"Требуется Source Capture?"}
    NEED -->|"нет"| FIN["Caller · finish_preparation<br/>полный набор операции → READY / CLOSED"]
    NEED -.->|"да · G0"| SC["SourceCaptureNode · ResumablePythonNode<br/>SourceCaptureNodeInput · C, witness, read"]
    SC -->|"Fresh · Engine CALL · read целиком"| READ["Исполнительная нода Artifacts<br/>Artifacts.read_verified"]
    READ -->|"Engine RETURN · ArtifactGroupReadOutput"| SC_READ["SourceCaptureNode · resume<br/>witness из входа · data из полного RETURN"]
    SC_READ -->|"Engine CALL · SourceCapturePreparationInput"| PRE["Исполнительная нода Source<br/>Source.prepare_capture"]
    PRE -->|"Engine RETURN · SourceCapturePreparation"| SC_PRE["SourceCaptureNode · resume<br/>формирует CaptureTransactionInput"]
    SC_PRE -->|"Engine CALL композиции · допуск попытки A"| BEGIN
    subgraph TX["TransactionalPythonNode · Source Capture · попытка A"]
        BEGIN["Engine → Snapshot / Publication · BEGIN"] --> AD["CALL Publication.admit"]
        AD -->|"новый C"| CHECK["CALL Source.check_capture"]
        CHECK -->|"NEW"| RW["CALL Artifacts.prepare_write"]
        RW --> APP["CALL Source.append_capture"]
        APP --> SEAL["CALL Artifacts.seal"]
        CHECK -->|"REPLAY"| PROT["CALL Artifacts.check_protection"]
        SEAL --> PC["CALL Publication.prepare_commit"]
        PROT --> PC
        PC --> COM["Commit → CAS Engine → физический COMMIT<br/>подтверждение и cleanup"]
        AD -->|"прежний terminal C того же запроса"| OLD["Откат новой A · прежний результат C"]
    end
    COM -->|"исход и очистка подтверждены"| OK["SourceCaptureRef → внешний caller"]
    COM -.->|"результат сохранён, осталась очистка"| CLEAN["Завершить только очистку A"]
    TX -.->|"отказ, ошибка или отмена до допуска commit"| ABORT["Engine → Publication · ROLLBACK<br/>без следующего CALL"]
    OLD --> BARRIER["Engine · подтвердить исход A · §4.3<br/>Барьер после отката · PENDING → CLOSED_NO_COMMIT"]
    ABORT --> BARRIER
    TX -.->|"исход неизвестен"| BARRIER
    BARRIER -->|"повреждена обязательная привязка запроса · §4.4"| FAULT["Остановить продолжение без повтора<br/>Сохранить данные для разбора"]
    BARRIER -->|"привязка проверена, нет достоверного результата · §4.4"| SC_R["Тот же SourceCaptureNode · resume<br/>RecoveryRequired на исходном продолжении"]
    SC_R -->|"Engine CALL · k+1 · запуск R после ACK dispatch<br/>исходный CaptureTransactionInput"| REC["Исполнительная нода Snapshot<br/>Publication.read"]
    REC -->|"Engine RETURN"| SAVE_R["Engine · проверить и сохранить RETURN чтения R"]
    BARRIER -->|"результат подтверждён и сохранён, осталась очистка"| CLEAN
    BARRIER -->|"успех подтверждён, очистка завершена"| OK
    BARRIER -->|"неуспех подтверждён, очистка завершена"| STOP["Сохранить исходный канал · Engine §4.2<br/>Доменный отказ, инфраструктурная ошибка или отмена"]
    CLEAN -->|"без R · успех и очистка подтверждены"| OK
    CLEAN -->|"без R · неуспех и очистка подтверждены"| STOP
    SAVE_R -->|"окончательный результат сохранён, осталась очистка"| CLEAN
    CLEAN -->|"при наличии сохранённого R · выход допустим"| SC_RESULT["Тот же SourceCaptureNode · resume k+2<br/>CallResults с проверенным RETURN чтения R"]
    SAVE_R -->|"очистка завершена, выход допустим · §4.8"| SC_RESULT
    SC_RESULT -->|"CaptureCommitted"| OK
    SC_RESULT -->|"CaptureTransactionRefused · конфликт привязки"| STOP
    REC -->|"Engine · нарушение целостности"| FAULT
    SAVE_R -->|"CaptureOutcomeUnresolved"| HOLD["Сохранить A, K и исходное ожидание<br/>Повтор записи запрещён"]
    SC_RESULT -->|"CaptureRetryAllowed · разрешение действует, отмены нет"| AGAIN["Caller может запросить новый допуск A2<br/>тот же C и исходная подготовка"]
    OK -.->|"только при действующей L и готовности всей операции"| FIN
    FIN --> W["write_changes · продолжение по §1"]
    classDef parent fill:#e0ecff,stroke:#396cb0,color:#132f59
    classDef leaf fill:#dff5e9,stroke:#23805b,color:#123f30
    classDef infra fill:#ede4ff,stroke:#7541a3,color:#362052
    class SC,SC_READ,SC_PRE,SC_R,SC_RESULT parent
    class READ,PRE,REC,AD,CHECK,RW,APP,SEAL,PROT,PC leaf
    class BEGIN,COM,OLD,ABORT,BARRIER,CLEAN,SAVE_R infra
    style TX stroke:#7541a3,stroke-width:3px
```

На схеме [Engine §4.3](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки) определяет переходы попытки A, [§4.4](dag-transactional-python-node.md#44-восстановление-без-гонки) — условия чтения после барьера, [§4.2](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена) — канал возврата после очистки. Возобновления одной и той же связывающей ноды и сохранение RETURN показаны по [§4.8](dag-transactional-python-node.md#48-восстановление-ожидающего-caller). При уже сохранённом достоверном результате R повторный CALL чтения для завершения очистки не нужен.

#### Внешний вход SourceCaptureNode

**ACCEPTED · 19.12.2026 · G0 на готовых входах.** Внешний caller передаёт один строгий неизменяемый `SourceCaptureNodeInput`. Это [композиционный POJO ноды](../../docs/tz_engine_node_context.md#L51) семейства Source. Он объединяет публичные значения без загрузки данных или выбора следующего вызова.

| Обязательное поле | Источник и потребитель |
|---|---|
| `operation_id: EntityUid` | Стабильный C от владельца запроса Capture → `CaptureTransactionInput.operation_id`. Сохранить различие с [идентификатором операции L и capture_uid](dag-transactional-python-node.md#31-что-именно-подтверждает-каждая-идентичность). |
| `witness: SourceCaptureWitness` | [Кандидат Source](../../backend/app/dataModel/sourceVersioning/sourceCaptureWitness.py#L15) от производителя входа → [подготовка Source](source-capture-dag-contracts.md#c2-source). |
| `read: ArtifactGroupReadInput` | [Единый запрос Artifacts](artifacts-public-staging-dag.md#групповой-контракт-чтения-g0) с L, полным B и лимитами → первый CALL целиком. Для композиции взять L из `read.lease`. |

Поле `read` исключает вторую копию L, B и бюджетов на верхнем уровне. Доверенное основание чтения связано с конкретным вызовом по [№10.1](artifacts-public-staging-dag.md#допуск-исходного-набора-g0). Сохранённый Input сам права не даёт. [Engine §4.6](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) определяет сверку передачи и восстановления. После подтверждённого выхода и очистки caller получает существующий `SourceCaptureRef`. Сохранить конкретные ошибки внешнего чтения, Source и композиции без дополнительной оболочки. Регистрация ноды и полный состав E остаются OPEN.

#### Управление подготовкой до попытки A

1. `SourceCaptureNode` через Engine DAG выполняет CALL исполнительной ноды Artifacts с полем `read` целиком. Эта нода вызывает `Artifacts.read_verified`. Engine возвращает результат в `SourceCaptureNode` через RETURN.
2. После подтверждения успешного RETURN `SourceCaptureNode` формирует [вход подготовки Source](source-capture-dag-contracts.md#c2-source) из исходного `witness` и полного `ArtifactGroupReadOutput` в поле `data`. Через Engine DAG она выполняет отдельный CALL исполнительной ноды Source. Эта нода вызывает `Source.prepare_capture`. Engine возвращает результат в `SourceCaptureNode` через RETURN.
3. После подтверждения успешного RETURN `SourceCaptureNode` формирует [CaptureTransactionInput](publication-source-capture-transaction.md#привязка-и-результат) из C, исходной L и всей `SourceCapturePreparation`. Только `SourceCaptureNode` инициирует CALL композиции через Engine DAG. Для продолжения после восстановления действуют [правила проверки RETURN](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок).

#### Обязательства Artifacts в G0

| Операция | Что проверяет и гарантирует | Когда остановиться |
|---|---|---|
| `read_verified` | До `Publication.admit` выполнить [допуск и защищённое чтение всего B](artifacts-public-staging-dag.md#допуск-исходного-набора-g0). Вернуть `ArtifactGroupReadOutput` своей исполнительной ноде. [Следующий CALL выбирает SourceCaptureNode](#управление-подготовкой-до-попытки-a). | [Повторный open_operation может вернуть закрытую L](../../backend/tests/snapshotCore/storage/artifacts/test_leases.py#L164). Само наличие L или hold не даёт права чтения. Недопустим частичный результат. |
| `prepare_write(ArtifactWitnessInput)` | Только при NEW проверить защиту B внутри A, зарезервировать Rw и приобрести один writer под L. Вернуть [StagingReservation](../../backend/app/dataModel/artifacts/lifecycle/lease.py#L22). | При утрате допуска, конфликте дескриптора или занятом writer исключить append. |
| `seal(ArtifactSealInput)` | По [правилу G0 NEW](../../docs/tz_world_snapshot.md#проверка-witness-при-seal-в-g0) зачесть [результат append](source-capture-dag-contracts.md#проверка-и-запись-source-в-общей-транзакции). После seal Rw подтвердить защиту H, освободить только приобретённый этой попыткой writer и вернуть точный ArtifactRef. | Без подтверждения записи исключить seal. До подтверждения освобождения writer запрещён успешный RETURN. |
| `check_protection(ArtifactWitnessInput)` | **ACCEPTED · 16.12.2026, результат уточнён 17.12.2026.** Отдельный CALL при Source REPLAY для нового C. По подтверждённой L проверить доступность и существующее удержание каждого ref из [H](#маршрут-g0). Другие удержания L допустимы. После проверки всего H вернуть точный `ArtifactRef` свидетельства Rw. | Недостаточная защита хотя бы одного ref исключает успех. Запрещены изменения Artifacts, включая новые holds, reservation, writer, append и seal. |

**ACCEPTED · 2026-12-16 · общая проверка Artifacts.** Обе ветви используют общие проверки допуска, fence и удержаний. При входе в A заново сверяются изменяемые условия. [Запрет RELEASE при OPEN](../../backend/app/db/migrations/0001_initial.sql#L2100) и [запрет повторного открытия](../../backend/app/db/migrations/0001_initial.sql#L2114) обеспечивают непрерывность для той же подтверждённой L и fence. Передача event_id через DAG не требуется. Сохранить различия отказов допуска, занятости, недоступности, инфраструктурной ошибки, отмены и неизвестного исхода.

**ACCEPTED · 17.12.2026 · №10.5 и №10.6.** Для нового C идентификатором операции транзакции остаётся C. Обе ветви используют один строгий неизменяемый `ArtifactWitnessInput`. Поле `lease: OperationLeaseRef` берётся из [CaptureAdmitted.lease](publication-source-capture-transaction.md#привязка-и-результат), поля `body_refs: tuple[ArtifactRef, ...]` и `witness_ref: ArtifactRef` — из [подготовки Source](source-core-capture-prune-configuration.md#sourcecapturepreparation). Две операции вызываются раздельно, флаг выбора ветви не передаётся.

- В `ArtifactSealInput` передавать `reservation: StagingReservation` из успешного RETURN [append_capture](source-capture-dag-contracts.md#проверка-и-запись-source-в-общей-транзакции) и `body_refs` того же типа из той же подготовки. Сверить reservation целиком с RETURN `prepare_write` этой A. L и Rw уже содержатся в reservation. Для проверки H достаточно body_refs и reservation.ref.
- Artifacts не получает модели Publication и Source. По [Engine §4.6](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) связать полный вход и фактический RETURN каждой операции с A. Одинаковый Rw при пропущенном Rb не подтверждает защиту H. Результат выбранной ветви проверяет [Publication перед подготовкой commit](publication-source-capture-transaction.md#публичные-операции-publication).
- В [проверке lease](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L113) отделить получение сведений об операции от общей проверки привязки, цепочки admission и fence. Внутри A использовать гарантию PREPARING из `Publication.admit` без повторной загрузки журнала L. Artifacts по своим актуальным данным проверяет целостность цепочки, OPEN и соответствие fence перед использованием. Обычный staging и Snapshot Apply сохраняют действующие гарантии.
- Для каждого ref из B при подготовке и из H после seal либо при REPLAY переиспользовать [поиск и сверку полного дескриптора](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L82), [проверку состояния SEALED](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L97) и [проверку цепочки удержаний](../../backend/app/db/repositories/sqlite/artifacts/holderEvents.py#L22). Состояние каталога не заменяет [проверку содержимого](source-capture-dag-contracts.md#c1-исходный-набор-и-artifacts) и проверку witness владельцем Source.
- Вынести общую проверку из [seal_in_scope](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L205) и [writer](../../backend/app/db/repositories/sqlite/artifacts/leaseWriter.py#L95) в одну внутреннюю функцию Artifacts. Для точных operation_id и fence из L последнее событие проверенной цепочки удержания данного артефакта должно быть `ACQUIRE`. Более ранний `ACQUIRE` с последующим `RELEASE` не подтверждает защиту. Различать повреждение цепочки и отсутствие удержания. Одного is_held недостаточно.
- [read_operation_held](artifacts-scoped-held-refs-contract.md) оставить для [Snapshot Apply перед handoff](../../backend/app/application/worldSnapshot/service/snapshotAttemptSteps.py#L94). Его контракт требует write scope самой операции L, CLOSED и APPLYING. Не расширять этот контракт для REPLAY и не вводить второй механизм учёта удержаний. См. [проверенные примеры](dag-transactional-python-node-engine-inventory.md#защита-при-replay).

**ACCEPTED · 2026-12-16.** В G0 Artifacts сохраняет внутри A связь reservation с конкретным [ArtifactWriterClaimRow](../../backend/app/db/models/artifacts/leaseRows.py#L20) из `prepare_write`. Проверку [точного приобретения](../../backend/app/db/repositories/sqlite/artifacts/leaseWriter.py#L36) переиспользовать перед seal и при освобождении. Writer через DAG не передавать. [Engine §4.6](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) отвечает за происхождение вызовов.

**ACTUAL.** Обычный [seal](../../backend/app/application/artifacts/staging/artifactStaging.py#L57) получает writer самостоятельно. В G0 повторное получение исключено. [seal_in_scope](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L193) проверяет наличие активного writer под L. Если W1 освобождён и под той же reservation получен W2, эта проверка проходит. В G0 попытка, приобретавшая W1, должна остановиться до seal и не освобождать W2.

**ACCEPTED · 18.12.2026 · отказы Artifacts.** Для нарушения требования `WRITABLE` передавать [ArtifactLeaseFailure](../../backend/app/dataModel/artifacts/lifecycle/leaseFailure.py#L23) через объявленный E. При занятости writer в `prepare_write` вернуть отдельную причину Artifacts с исходной `StagingReservation` через E. Не вводить второй тип reservation и `StageAttemptPermit` обычного staging. Откатить A без append и освобождения чужого writer. Замена уже приобретённого W1 на W2 нарушает инвариант и требует технической ошибки. [Занятость K](dag-transactional-python-node.md#47-защита-исходной-операции) и [отказы чтения](artifacts-public-staging-dag.md#допуск-исходного-набора-g0) имеют другие основания.

**OPEN · реализация.** Предъявить окончательные сигнатуры, конкретные классы отказов и исполнение в общей A. Проверить переиспользование `seal_in_scope` и [операций writer](../../backend/app/db/repositories/sqlite/artifacts/leaseWriter.py#L85) с привязкой к приобретению по [критериям доступа Engine](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации).

#### Границы результата

- [Source](source-capture-dag-contracts.md#c2-source) отвечает за смысл NEW и REPLAY. [Publication](publication-source-capture-transaction.md#публичные-операции-publication) отличает их от возврата прежнего результата C. [Engine](dag-transactional-python-node.md#32-порядок-публичных-вызовов-g0) обеспечивает допуск, выход и восстановление A.
- [Прежний результат C](publication-source-capture-transaction.md#привязка-и-результат) и готовность всей подготовки проверяются раздельно. Для [finish_preparation](../../backend/app/db/repositories/sqlite/artifacts/leaseAdmission.py#L98) вызывающей стороне нужен полный набор удержаний операции, включая результаты вне H. Если зависимое вычисление добавляет артефакты, их подготовка должна завершиться до CLOSED. Конкретный внешний потребитель относится к интеграции.
- [Восстановление staging](artifacts-dag-orchestration-contracts.md#L123) и разрешение исхода Capture — разные операции. Отказ или неизвестный исход staging не запускает автоматический recover, повтор или закрытие подготовки.

### 4. Что происходит внутри apply_snapshot

**ACTUAL.** Одна нода вызывает [WorldSnapshotService.apply](../../backend/app/application/worldSnapshot/service/worldSnapshotService.py#L32). На схеме ниже показана внутренняя работа Snapshot. Ни один блок внутри метода не добавляет DAG-ноду. Предварительная проверка артефактов и получение права публикации предшествуют общей транзакции применения.

```mermaid
flowchart TD
    IN["PatchSet → admission и fingerprint"] --> CLAIM["Publication · claim по operation_id и привязке"]
    CLAIM -->|"точное совпадение с terminal"| REPLAY["Вернуть сохранённый результат<br/>без повторного apply"]
    CLAIM -->|"новый владелец"| VERIFY["Уникальные refs из заголовков патчей<br/>защита и проверка каждого, сбор диагностик"]
    subgraph UOW["Одна транзакция применения Snapshot"]
        BEGIN["BEGIN · проверить собранные диагностики"] --> EXPECT["Ожидаемые версии мира и игроков"]
        EXPECT --> DEP["Опубликованные зависимости и источники секций"]
        DEP --> VALID["Проверить зависимости подготовленных секций<br/>и validate всех участников"]
        VALID --> BASE["Загрузить оставшиеся базы C2"]
        BASE --> APPLY["Применить очередную секцию"]
        APPLY --> C2["Сразу проверить receipt этой секции"]
        C2 -->|"есть ещё секции"| APPLY
        C2 -->|"все прошли"| META["Записать metadata"]
        META --> HELD["Прочитать holds → пересечение с retained refs<br/>передать удержание снимкам"]
        HELD --> CAS["CAS публикации"]
        CAS --> TERM["Записать terminal COMMITTED"]
    end
    VERIFY --> BEGIN
    TERM --> ACK["COMMIT подтверждён → вернуть результат"]
    UOW -.->|"доменный отказ или конфликт CAS"| RB["Подтверждённый rollback"]
    RB --> REF["Отдельно записать и вернуть<br/>REJECTED или CONFLICT"]
    UOW -.->|"исход не подтверждён"| UNK["UnknownCommitOutcome<br/>не выдавать успех или отказ"]
```

Порядок [применения секций, передачи удержания и CAS](../../backend/app/application/worldSnapshot/service/snapshotAttemptSteps.py#L86) сохраняется. Проверка источников секций при apply не запускает создание Source Capture. Ошибки инфраструктуры и отмена сохраняются отдельно. Отмена после commit не доказывает откат. [Локальные проверки](../../backend/tests/lifecycle/test_time_lifecycle_write_chain.py#L408) охватывают остановку зависимых CALL, восстановление пяти стадий, откат, потерю подтверждения и повторное получение terminal.

### 5. Границы общего процесса

- **Physics · OPEN.** [Карта причинных зависимостей](dag-write-nodes-implementation.md#L523) предусматривает расчёт по закреплённым данным, возврат эффектов в DAG и подготовку изменений владельцами затронутых доменов. Связанные эффекты требуют совместной публикации. Расчёт по новому состоянию возможен после подтверждения публикации. Точный порядок относительно Time и Lifecycle и публичные контракты ещё не утверждены.
- [Первичное чтение и подготовка Pack](interdomain-adjacent-processes.md) остаются самостоятельными процессами. Publication входит в Snapshot. [Настройки Time](dag-write-nodes-implementation.md#L575) и [Source proof](source-core-public-boundaries.md#L46) подключаются по требованиям конкретного потребителя. Сохранённый результат подготовки не заменяет проверку актуальных прав.

## История общей схемы · 2026-11-21

Ниже сохранены исходные карточки и схемы для сопоставления решений. Пометки OPEN о нодах Time, регистрации, типах входов, восстановлении и совместной записи отражают состояние на дату соответствующего раздела. Актуальные локальные результаты приведены в §§1–4 выше.

### Ноды, семейства и публичные контракты

| Нода | Роль и семейство | Input → Output | Публичная цель |
|---|---|---|---|
| write_changes | Корень оркестрации записи | Общий ready input → результат подготовки/сборки либо T; named aggregate wrappers ещё OPEN | CALL prepare_changes, assemble_patch_set, apply_snapshot |
| prepare_changes | Orchestration, ребёнок write_changes | Готовые typed domain inputs/context → sections либо owning отказ; aggregate wrappers OPEN | CALL выбранных leaf, перенос результатов, без доменных predicates |
| prepare_time_section | Самостоятельный operation leaf Time, без Time parent | PrepareTimeSectionInput.request:PrepareTimeAdvanceSection → PrepareTimeSectionOutput.value:TimeAdvanceSection или TimeSectionContextMismatch | ITimeAdvancePipelineOpenPipeline.prepare_section |
| prepare_world_time_settings_changes | Проектируемый orchestrator подготовки настроек, вызывается prepare_changes; NodeId/wrappers OPEN | Typed single/batch commands → PreparedTimeSettingsChange либо owning refusal | Один single leaf для одиночной команды либо один batch leaf для нескольких; не вычисляет промежуточные settings |
| Settings single operation leaf | Лист выбранной операции настроек; engine binding OPEN | Concrete Hours/Calendar/Epoch request → PreparedTimeSettingsChange либо concrete owning refusal | Соответствующий публичный single preparation method Time |
| Settings batch operation leaf (имя/NodeId OPEN) | Лист пакетной подготовки, вызывается orchestrator настроек | PrepareTimeSettingsBatch → PreparedTimeSettingsChange либо SettingsBatchInputMismatch либо SettingsBatchRefused | TimeSettingsBatchPipelineOpenPipeline.prepare_batch |
| Settings section operation leaf (имя/NodeId OPEN) | Лист упаковки настроек, вызывается prepare_changes после успешной подготовки | PrepareTimeSettingsSection(change,operation_id,expected_world) → WorldTimeSettingsSection либо SettingsSectionContextMismatch | TimeSettingsSectionPipelineOpenPipeline.prepare_section |
| prepare_lifecycle_create/replacement/end/reactivate | Четыре самостоятельных logical operation leaf Lifecycle | PrepareLifecycleXInput.request:exact PrepareLifecycleX[T,R] → PrepareLifecycleXOutput.value:exact PreparedLifecycleX[T,R] или LifecycleFieldError или LifecycleLogicError | Соответствующий LifecycleXPipelineOpenPipeline.prepare_x |
| prepare_lifecycle_section | Самостоятельный operation leaf Lifecycle | PrepareLifecycleSectionInput.request:PrepareLifecycleSectionAB → PrepareLifecycleSectionOutput.value:LifecycleSectionAB или LifecycleSectionRefused | LifecycleSectionPipelineOpenPipeline.prepare_section |
| assemble_patch_set | Самостоятельный operation leaf семейства PatchSet; caller write_changes | Q → P или PatchSetAssemblyRefused; mock Q=MockAssemblyInput, P=MockPatchSet | IPatchSetAssembly[Q, P].assemble |
| apply_snapshot | Самостоятельный operation leaf Snapshot | ApplySnapshotInput[S].patch_set → ApplySnapshotOutput[T].value; fault отдельно | await IWorldSnapshotApply[S,T].apply |

T в Lifecycle mock composition — отдельный closed result с согласованными Lifecycle/subject diagnostics; он не подменяет и не расширяет молча TimeSnapshotApplyResult/root20150. S — закрытый union действительно участвующих секций (LifecycleAB и subject A/B для данного mock); не только LifecycleSectionAB, когда evidence требует subject patches. Пара Time format1/root20150 принята и не назначается новым synthetic roots.

Lifecycle: T в обозначении prepared — вид сущности, R — основание; это не generic T результата Snapshot. Concrete named children закрывают оба параметра. В одном mixed test graph предлагаются девять distinct registrations: четыре операции × A/B плюс section AB, пять logical leaf. Synthetic classes/registration только test-support. Exact карта и E=Never/error_types=()/calls=() для pure leaf — [node-план](gen-dag-lifecycle-node-contracts.md); финальная регистрационная приёмка не выводится из наличия таблицы. Business refusals — Output.value; runtime failure/cancellation не маскируются успешным результатом.

```mermaid
flowchart TD
    W["write_changes · orchestration"] -->|"CALL: готовый контекст и domain inputs"| P["prepare_changes · orchestration"]
    P -->|"CALL: PrepareTimeSectionInput"| T["prepare_time_section · Time leaf"]
    T -->|"PUBLIC CALL: request"| TP["Time.prepare_section"]
    TP -->|"TimeAdvanceSection / refusal через leaf"| P
    P -->|"CALL: typed settings commands; wrappers OPEN"| SO["prepare_world_time_settings_changes · orchestration"]
    SO -->|"одна команда: concrete request"| SL["Settings single operation leaf · binding OPEN"]
    SL -->|"PUBLIC CALL: owning request"| SM["Time single preparation method"]
    SM -->|"PreparedTimeSettingsChange / owning refusal через leaf"| SO
    SO -->|"несколько команд: PrepareTimeSettingsBatch"| BL["Settings batch leaf · NodeId OPEN"]
    BL -->|"PUBLIC CALL: request"| BM["TimeSettingsBatchPipelineOpenPipeline.prepare_batch"]
    BM -->|"PreparedTimeSettingsChange / SettingsBatchInputMismatch / SettingsBatchRefused через leaf"| SO
    SO -->|"RETURN: один prepared либо refusal"| P
    P -->|"после success: PrepareTimeSettingsSection"| SS["Settings section leaf · NodeId OPEN"]
    SS -->|"PUBLIC CALL: request"| SSP["TimeSettingsSectionPipelineOpenPipeline.prepare_section"]
    SSP -->|"WorldTimeSettingsSection / SettingsSectionContextMismatch через leaf"| P
    P -->|"CALL: конкретный PrepareLifecycleXInput"| L["Lifecycle create / replacement / end / reactivate leaf"]
    L -->|"PUBLIC CALL: typed request"| LP["LifecycleXPipeline.prepare_x"]
    LP -->|"PreparedLifecycleX / refusal через leaf"| P
    P -->|"CALL: changes + context + domain_evidence"| LS["prepare_lifecycle_section · Lifecycle leaf"]
    LS -->|"PUBLIC CALL: PrepareLifecycleSectionAB"| LSP["LifecycleSectionPipeline.prepare_section"]
    LSP -->|"LifecycleSectionAB / refusal через leaf"| P
    P -->|"RETURN: полный набор sections либо отказ"| W
    W -->|"CALL после успеха: PatchSetAssemblyInput S"| A["assemble_patch_set"]
    A -->|"PUBLIC CALL"| AP["IPatchSetAssembly.assemble"]
    AP -->|"PatchSet S / refusal через leaf"| W
    W -->|"CALL после успеха: ApplySnapshotInput S"| S["apply_snapshot · Snapshot leaf"]
    S -->|"PUBLIC CALL await: patch_set"| SP["IWorldSnapshotApply.apply"]
    SP -->|"T либо public fault/cancellation через leaf"| W
```

Диаграмма не задаёт обязательный выбор обеих ветвей или их параллельность. Готовые transitions можно передать сразу в section producer; повторный prepare не нужен. Готовые subject sections/evidence приходят через declared вход текущего среза; их получение показано в owning mock fixture, новые domain DAG-ноды этим не назначаются. При отказе обязательной подготовки зависимые assembly/apply не выполняются.

### Настройки Time: семантика и границы сверки

Обновление 2026-11-21: пользователь выбрал последовательную Time-owned batch preparation; диаграмма отражает выбранное направление, но не утверждает отсутствующие NodeId/engine wrappers. Batch содержит непустой tuple восьми concrete типов команд HoursChange/CalendarCreate/CalendarUpdate/CalendarSelect/CalendarRemove/EpochCreate/EpochUpdate/EpochRemove. Все base проверяются до исполнения; эталон commands[0].base, сравниваются operation_id/capture/clock/budget. SettingsBatchInputMismatch.indices содержит исходные возрастающие уникальные i>=1 с отличающимся base; SettingsBatchRefused.command_index — исходный индекс первой execution-refused команды, reason сохраняет concrete тип. Последовательные промежуточные кандидаты и cumulative budget обрабатывает Time, не DAG. Итог — один PreparedTimeSettingsChange и одна settings section; после отказа producer/assembly не запускаются.

Совместные settings+advance проверяют одну исходную publication; effective_at настроек — исходная clock.point, duration advance независима от календаря. Все handler.validate выполняются до apply; settings apply не читает изменённый sibling clock. Exact base/effective_at bindings и section dependencies остаются на сверке Snapshot; пустые dependencies не приняты. Порядок ветвей на рисунке не задаёт order handlers.

При before==after команда остаётся в общей операции и проверяет expected version, новая settings version не создаётся. Concrete receipt.changed=(), не boolean. Time предложил history=(): календарного события нет, факт операции сохраняет общий ledger. Exact states/retention прежнего состояния и history policy ожидают сверки Snapshot; states=() не предполагается. Receipt не означает committed. Совместный closed result/diagnostic binding для новых settings отказов не выводится автоматически из принятого Time clock root20150.

### Source: отдельная граница подготовки, не обязательная стадия этого среза

Выбранные пять публичных owners: proof admission/read/group admission/group verification/selection; единый SourceProofPipelineOpenPipeline отозван. Разделение request/persisted validation принято. Направление варианта А: Artifacts подготовка данных/защиты → DAG → Source semantic result → DAG → publication с атомарным target retention. Это карта ответственности, не новые NodeId или окончательные signatures. Snapshot/Publication → Source collect_for_adoption/adopt/preflight запрещены; переименование в facade не разрешает этот путь. Data-input/protection/constructors и X-READ/X-RET остаются OPEN, поэтому завершённой исполнимой веткой Source на основной диаграмме не показан. Источники: source-s1-s2-adoption-disposition.md и source-core-public-boundaries.md.

### Lifecycle: точный перенос данных

Pure request = intent + capture + admission. Pure prepared = base + transition, без PatchHeader. Общий operation_id поступает в PrepareLifecycleSection вместе с expected_world, changes и domain_evidence; change_uid идентифицирует переход и не заменяет operation_id.

Native wrapper LifecycleTransitionPatch[P] = inherited header + prepared:P. LifecycleSection[P,C] = inherited section header/patches + domain_evidence:tuple[C,...]. Closed A/B union сохраняет concrete classes. Каждый request.domain_evidence[i] переносится целиком в section.domain_evidence[i], без сортировки/фильтрации/дублирования по patches. Header dependencies — согласованная projection, не замена effect→PatchRef mapping.

100 independent Create → 100 transitions/patches; один Replacement со 100 участниками → один transition/patch. История при первом принятии имеет одну operation на переход; число receipt history refs может быть другим (bundle). NoDomainMutation запрещён в v1, explicit many-to-many обязателен. D1–D7 приняты; equal semantic retry не добавляет историю, но не отменяет проверок других participants и exact Publication request binding.

### Внутренняя граница Snapshot.apply — не новые DAG-ноды

```text
request admission / immutable fingerprint / claim
  ├─ exact terminal replay → прежний T, без handlers/view/section digest checks
  └─ новая попытка: общий scope + expected-context checks
       → dependency/source binding в принятом порядке
         (actual section fingerprint до первого handler.validate)
       → SnapshotAttemptContextBuilder → один AdmittedSectionView
       → все handler.validate
       → оставшиеся C2 bases в принятой фазе
       → handler.apply + немедленная C2 receipt проверка
       → metadata / CAS / terminal / confirmed commit
```

Единственный fingerprint API: application/patch/encoding/sectionFingerprint.py::SectionFingerprint(registry).fingerprint(section)->RevisionHex = content_digest(registry.resolve_codec(section).encode(section)).hex(). Full-section exact bytes, не PatchSet digest. Используется synthetic preparation/composition для declared значения и SnapshotPreparedDependencyValidator(fingerprints=helper) для actual. Альтернативный BoundSectionCodec.fingerprint отменён. Mismatch → Snapshot DEPENDENCY_MISMATCH/REJECTED; codec/contract fault → infrastructure, не доменный отказ.

SnapshotAttemptContextBuilder.build(request, scope, resolved_dependencies) создаёт SnapshotValidationContext.admitted_sections:AdmittedSectionView; assert_bound перед dispatch проверяет exact admitted request/scope. require(key,model=...)->exact S проверяет key/model/lifetime. Lifecycle.validate читает context.admitted_sections, apply — context.validation.admitted_sections. Внешний LifecycleMockPreparedEvidenceBinding.from_request отменён; view неизменен и не читает latest/staged storage. Предметные сущности/эффекты Snapshot не интерпретирует.

Subject mock verifier проверяет payload→effect и свои accepted preconditions. Lifecycle проверяет effect→transition/coverage, own current captures и отдельный AcceptedChangesQuery/lookup_accepted_changes. Snapshot — общие refs/fingerprint/receipt/transaction. Valid hash не semantic proof. Все validates должны пройти до первой записи; subject validate не обязан предшествовать Lifecycle validate. Отказ subject запрещает apply даже при equal Lifecycle retry.

Pure LifecycleSectionRefused не apply carrier: apply использует owning LifecycleApplyIssue в existing SectionRefused/H2; source corruption и contract failure не business refusal. All-equal Lifecycle append: state=None/history=None/changed=(); mixed: changed только новые входные refs, история только новых переходов, state поверх current Q. Receipt не commit. Unknown не означает rollback; отмена сохраняет owning drain/unknown правила. Durable cancellation engine transport ранее отложен отдельно.

### Источники и остаток

Нормативные подробности: [Lifecycle binding/apply](entity-lifecycle-binding-apply-contract.md), [Lifecycle POJO](entity-lifecycle-local-contracts.md), [PatchSet representation](patch-set-lifecycle-section-typing-proposed.md), [Snapshot capability](snapshot-lifecycle-atomic-boundary.md), [Lifecycle node contracts](gen-dag-lifecycle-node-contracts.md), [Time node contracts](gen-dag-time-local-node-contracts.md).

Три последних междоменных расхождения устранены и синхронизированы владельцами: PASS документальной сверки. Не считать их OPEN повторно. До полной поставки остаются итоговая приёмка регистраций/closed result/manifest и aggregate wrappers в их scope, затем реализация и synthetic evidence: exact typed round-trip актуальной section.domain_evidence, wrong type/view/fingerprint/effect, retry/no-op, rollback/CAS/cancellation. Старый smoke patch.evidence не доказывает новую форму. Реальные домены/SQL и вариант Б в эти gates не возвращаются. Ни код, ни production readiness этой редакцией не объявлены.

## Предыдущая локальная карта IC-1 Time (уточнения выше приоритетны)

**Актуальная редакция схем — 2026-11-21, по поручению пользователя.** Три диаграммы ниже заменяют старые схемы: внутренняя граница Snapshot.apply, семейства нод и последовательность публичных вызовов. Карточки контрактов этого раздела приоритетнее исторических таблиц K и статусов первого круга ниже. Схемы конкретизируют Time/IC-1; другие домены подключаются через собственные согласованные bindings по необходимости. Source/Pack/Artifacts/Cache/Lifecycle не объявляются обязательными стадиями и не исключаются из каталога семейств. Отдельные read_world, initial-read и подготовка Pack вне текущего write flow.

S — закрытый набор concrete sections, для локального IC-1 TimeAdvanceSection. T — одна текущая concrete модель TimeSnapshotApplyResult для новой записи и её replay. Legacy union/readers не вводятся. OPEN означает отсутствие завершённого контракта, PROPOSED — предложение, не утверждённый NodeId/binding. Фиксация схем не закрывает эти gaps. Последующее поручение пользователя разрешает реализацию нод, не означает production activation.

## Карточки POJO и публичных целей — 2026-11-21

| Нода | Тип / отношение | IN → OUT | Связи и публичная цель |
|---|---|---|---|
| write_changes | Orchestration, корень семейства записи | Готовые типизированные изменения и контекст → owning отказ подготовки/сборки либо T; именованные Input/Output union OPEN | Engine CALL prepare_changes, assemble_patch_set, затем межсемейный CALL apply_snapshot; прямых domain calls нет |
| prepare_changes | Orchestration, ребёнок write_changes | Готовые доменные изменения + контекст → полный обязательный набор native sections либо owning отказ; aggregate POJO OPEN | Engine CALL доменных нод; Time leaf ниже. Не вычисляет изменения, не собирает PatchSet |
| Time preparation leaf (NodeId OPEN) | Operation leaf семейства Time; immediate parent OPEN | PrepareTimeAdvanceSection → TimeAdvanceSection либо TimeSectionContextMismatch; собственный node-wrapper/error binding OPEN | Один PUBLIC CALL ITimeAdvancePipelineOpenPipeline.prepare_section; реализация TimeAdvancePipelineOpenPipeline |
| assemble_patch_set | Самостоятельный operation leaf семейства PatchSet; caller write_changes | Q → P либо PatchSetAssemblyRefused; concrete mock wrappers существуют, другие bindings отдельно | Один PUBLIC CALL IPatchSetAssembly[Q, P].assemble; реализация PatchSetAssembler[Q, P]; без sorting/conversion/fingerprint в DAG |
| apply_snapshot | Самостоятельная operation leaf семейства Snapshot, не ребёнок write_changes | ApplySnapshotInput[S] → ApplySnapshotOutput[T]; SnapshotNodeError, cancellation transport OPEN | Один PUBLIC CALL await IWorldSnapshotApply[S,T].apply(input.patch_set); concrete owner WorldSnapshotService |

Owning вход Time:

```python
PrepareTimeAdvanceSection:
    proposal: TimeAdvanceProposal
    operation_id: EntityUid
    expected_world: WorldPublicationRef

TimeAdvanceSection:
    header: SectionHeader
    patches: tuple[TimeAdvancePatch]  # ровно один

TimeAdvancePatch:
    header: PatchHeader
    proposal: TimeAdvanceProposal

TimeSectionContextMismatch:
    issues: tuple[TimeSectionFieldIssue, ...]
```

Это схема полей, не новый код. Native key=time_clock, ordinal=0, общий operation_id; отдельные patch/section versions=1. Пустые depends_on/artifacts сохраняются по принятому Time-контракту. prepare_section проверяет operation/publication mismatch; native admission отдельно. Готовую section повторно не готовить, prepare_advance не обязательная стадия записи.

Owning вход assembler и поля успешного PatchSet:

```python
PatchSetAssemblyInput[S]:
    format_version: FormatVersion
    operation_id: EntityUid
    preparation_fingerprint: RevisionHex
    world_uid: EntityUid
    timeline_id: EntityUid
    turn_id: StrictInt  # >= 1
    expected_world: WorldPublicationRef
    expected_players: tuple[PlayerHeadExpectation, ...]
    sections: tuple[S, ...]

PatchSetAssemblyRefused:
    diagnostics: tuple[PatchSetAssemblyRelationIssue, ...]  # непустой
```

PatchSet[S] сохраняет те же поля и порядок sections/patches после owning проверок. Неверный concrete request class/структура не превращаются в business refusal; точный node error transport ещё OPEN.

Проектные node-контракты Snapshot (dataModel/engine/nodes/snapshot/contracts.py):

```python
ApplySnapshotInput[S]:
    patch_set: PatchSet[S]

ApplySnapshotOutput[T]:
    value: T

SnapshotNodeError:
    error: SnapshotPublicFault
```

PUBLIC mapping: input.patch_set → await IWorldSnapshotApply[S,T].apply → output.value без изменения результата. SnapshotPublicError(fault) → PythonNodeError(SnapshotNodeError(error=fault)); exact public fault proposal и сохранённая cancellation boundary ещё не закрыты. Обычная cancellation сохраняет runtime mapping; SnapshotOperationCancelledError(OperationCancelled) нельзя подменять отказом.

PROPOSED именованные IC-1 специализации в composition/snapshotTime/contracts.py: TimeApplySnapshotInput(ApplySnapshotInput[TimeAdvanceSection]) и TimeApplySnapshotOutput(ApplySnapshotOutput[TimeSnapshotApplyResult]), без новых полей/NodeId. Generic shapes самостоятельно не регистрируются. Для node POJO сохраняются strict/frozen/extra-forbid/revalidate-always; scope/services/callbacks не передаются.

Целевой current T = TimeSnapshotApplyResult:

```python
category: SnapshotApplyOutcomeKind  # COMMITTED / CONFLICT / REJECTED
operation_id: EntityUid
request_fingerprint: RevisionHex
committed: SnapshotCommitRefs | None
diagnostics: tuple[SnapshotApplyRelationIssue | TimeCommitRelationIssue, ...]

SnapshotCommitRefs:
    world_snapshot: WorldSnapshotRef
    player_snapshots: tuple[PlayerSnapshotRef, ...]
    publication: WorldPublicationRef
```

COMMITTED требует committed refs и пустые diagnostics; refusal — diagnostics и committed=None. SectionApplyReceipt(states,history,changed) — внутренний результат до commit, не T и не выход отдельной DAG-ноды. Metadata/terminal читаются внутри apply; Time handler подключён registry/composition, а не output предыдущей ноды. Прямые foreign public calls этой схемой не разрешаются.

Источники: [Snapshot node contracts](gen-dag-snapshot-node-contracts.md), [Time](time-domain.md), [H2](interdomain-refusal-transport-h2.md), [верхний процесс TODO](multidomain-write-input-preparation-todo.md). Главный остаток node-карты: именованные aggregate POJO write_changes/prepare_changes, Time leaf identity/parent/wrappers и assemble node wrappers; public error/cancellation mapping и final composition также OPEN.

**Положение Publication — зафиксировано пользователем 2026-11-21.** Publication является общей инфраструктурной частью ядра Snapshot, а не самостоятельным предметным доменом. Оно обслуживает operation identity/immutable request binding, lifecycle выполнения, транзакционную фиксацию, terminal persistence и exact replay для Snapshot apply, Pack activation и gameplay start. Выражение «владелец Publication» означает владельца этой инфраструктурной части; отдельные чат и каталог application/publication не задают отдельный домен. Snapshot владеет применением готовых изменений и моделью apply result; предметные домены — семантикой своих данных/diagnostics; Artifacts — хранением artifacts и их защитой; DAG — оркестрацией. Зависимость Snapshot → внутренний Publication operation store классифицируется как инфраструктурная связь внутри ядра, но exact capability, nested calls и H2 contracts ещё проверяются. Эта классификация не разрешает произвольные foreign public pipeline calls, не передаёт Publication доменную семантику и не закрывает H2.

Единый [реестр восьми открытых контрактных направлений](interdomain-contract-register.md) содержит владельцев, общие зависимости без дублей, конкретные предложения и критерии закрытия. Общая карта ниже показывает процессы; реестр — состояние контрактной работы.

Исходная фиксация 2026-11-18, актуализирована 2026-11-24. Корень — write_changes; его ребёнок — prepare_changes. assemble_patch_set принадлежит семейству PatchSet, apply_snapshot — Snapshot; обе вызываются write_changes через engine CALL. Порядок prepare → assemble → apply неизменен. Реализация нод разрешена последующим поручением пользователя; это не приёмка полного маршрута или production activation. Незакрытые aggregate POJO и bindings учитываются адресно.

## Общая карта контрактов — 2026-11-19

### Владельцы и внутренние чтения записи — фиксация пользователя 2026-11-20

Текущий скоуп — flow записи в мир. Самостоятельный read_world/read flow проектируется после контрактов записи, здесь новая нода чтения не вводится. Необходимые проверки состояния и replay выполняются внутри публичной операции Snapshot.apply, вызываемой apply_snapshot; это не разрешение DAG читать storage или выполнять доменные алгоритмы.

| Объект | Владелец | Путь получения | Статус |
|---|---|---|---|
| Metadata публикаций/snapshot | Snapshot | Snapshot.apply → собственные resolver/history ports → exact metadata в общей transaction | Локальный дизайн H3 и порядок чтения приняты; реализация/evidence отдельно |
| Terminal операции | Publication — persistence/replay; Snapshot — apply result model; домены — concrete diagnostics | Snapshot.apply → общий operation store/claim → существующий terminal либо право новой попытки | Направление определено; H2 OPEN по carriers, codec, compatibility и проверке допустимой инфраструктурной границы |
| Time handler | Time; исполняемый transaction participant, не данные | Snapshot dispatch через registry → Time handler(section, context) → Time-owned storage | Section приходит через PatchSet; H3 принят локально, H2 отказов OPEN; handler подключается composition, не выходом DAG-ноды |

Согласованный путь входных изменений: Time.prepare_section → готовая native Time section → assemble_patch_set → PatchSet → apply_snapshot. Metadata и terminal не являются outputs предыдущих нод в этой схеме. Handler передаётся через зарегистрированную composition, не через data-flow как payload.

Publication operation store рассматривается как общая инфраструктурная зависимость атомарной операции, но окончательная проверка допустимого internal port, сигнатур и nested calls остаётся в H2. Эта запись не утверждает прямой вызов чужого public pipeline и не создаёт общего исключения из запрета междоменных вызовов. Владельцы определены; нельзя объявлять terminal-путь полностью согласованным по одной диаграмме. Полная схема вызовов не является доказательством реализации.

**Граница текущего скоупа (решение пользователя 2026-11-19):** Pack import/export вынесен в [последующий отдельный план](pack-import-export-after-current-scope.md). Он не блокирует текущую карту и основные публичные контракты, но остаётся зависимостью затрагивающего импорт удаления полей и полного cutover.

Основной предмет работы — общая картина процессов и междоменные контракты. Карта ниже показывает публичные границы, не внутренние алгоритмы доменов. Схема семейств и детализация записи ниже сохраняются как отдельные представления. Имена процессных блоков чтения/Pack не назначают NodeId. Все переходы между доменами организует DAG; стрелки не разрешают прямые междоменные вызовы.

```mermaid
flowchart LR
    N["apply_snapshot"] -->|"PUBLIC CALL: PatchSet[S] → T"| S["Snapshot.apply"]
    S -->|"Internal bookkeeping: identity / claim / terminal"| PUB["Publication: инфраструктура Snapshot"]
    S -->|"Internal exact reads в общей transaction"| M["Snapshot metadata ports"]
    S -->|"Registered participant: section + context"| H["TimeSectionHandler"]
    H -->|"Time-owned read / append, borrowed scope"| DB["Time storage"]
    H -->|"SectionApplyReceipt или TimeSectionRefused"| S
    PUB -->|"Сохранённый текущий T; без повторного handler"| S
```

Легенда этой диаграммы: только apply_snapshot — DAG-нода; остальные блоки являются публичной целью или внутренними компонентами атомарной операции. Подписи отличают PUBLIC CALL, infrastructure bookkeeping, metadata reads и registered transaction participation. Это не родство нод и не разрешение domain public orchestration. Отказ подготовки/сборки исключает dependent apply; полный Error/retry/cancel contract схема не заменяет.

**Смежные процессы вынесены отдельно 2026-11-21:** [exact initial-read и самостоятельная подготовка Pack](interdomain-adjacent-processes.md). Там сохранены схемы, назначение, владельцы и OPEN IC-5/IC-6. Они не являются обязательными этапами текущей записи; строки связей ниже служат указателем на эти контракты, а не расширением скоупа. Import/export остаётся отдельно отложенным.

| Граница | Передаваемый контракт / гарантия | Статус и оставшаяся работа |
|---|---|---|
| Доменные producers → подготовка → PatchSet | Готовые native sections и полный контекст, без conversion в DAG | Exact producers, production union, coherent base и общая identity — отдельные OPEN; готовую section повторно не готовить |
| PatchSet → DAG → Snapshot | Успешный assemble гарантирует check_core + prepared-order; Snapshot повторно использует общий pure checker в admission | Граница принята; прямой validate → checker, без wrapper и нового NodeId. Exact diagnostics/transport и recovery callers OPEN; см. SN-Q1.1 |
| Snapshot initial binding → Artifacts → Time | Сохраняется Q → binding → exact ArtifactRef → verified bytes → TimeCapture | Вариант 2 принят: decode внутри одной Time-операции. Authority/lifetime, exact IO/Error и format binding OPEN. None не равно corruption; missing outcome верхнего процесса уточняется |
| Pack bytes → Artifacts → Pack | Pack владеет семантикой/bytes; Artifacts descriptor и staging; Pack проверяет соответствие результата | Достаточность prepare_stage/stage для BLOB согласована; exact Pack public split и полный маршрут PA-2 OPEN |
| Source evidence / inherited members → protection / READY → candidate | Source владеет proof semantics; Publication/Artifacts — согласованной protection/completion; Pack — candidate semantics | Public lifecycle entry, допустимые internal bindings, полный closure, root lifetime и durable exact replay OPEN. Source evidence само по себе не authority |
| Cache ↔ owning consumer через DAG | Cache хранит значение; owning consumer проверяет его пригодность | Cache hit не заменяет authority/admission и не является publication/hold. Подключение только по конкретному producer/consumer |

Exact initial-read не является автоматически current-time read или coherent capture для записи. Самостоятельная Pack-подготовка не обязательна перед Snapshot.apply; Pack state/candidate не native section. Activation, gameplay start и генераторы сюда не добавлены. Accepted местной границы не означает принятия полного маршрута или разрешения реализации. Источники детализации: [Snapshot SN-Q1.1](world-domain-patches-snapshots.md), [PatchSet](patch-set-domain-architecture.md), [Time](time-domain.md), [Artifacts](artifacts-public-staging-dag.md), [Pack PA-1/PA-2](pack-artifacts-boundary-trace.md).

## Область обсуждения

Базовая оркестрация записи данных между Source, Entity Lifecycle, Time, Pack и Snapshot через DAG. Artifacts учитывается как участник подготовки и хранения, Cache — как участник конкретных ветвей чтения и сохранения кэшируемых результатов. Ни один из них не является обязательной стадией каждой записи. Entity Lifecycle означает существование и преемственность сущностей, а не lifecycle операций Publication/Artifacts.

Уточнение пользователя: текущий engine outdated; архитектуру вызовов проектируем по согласованным планам, не выводим из его текущей реализации. Реализованный пример нод — Cache; остальные рассматриваем как проектные. По плану Cache реализованы четыре leaf-операции, укрупнённые read_cache/write_cache ещё требуют конкретизации.

Gameplay, его запуск, сценарии хода и генераторы сейчас не проектируются. Указание пользователя «сразу все домены писать за ход» фиксирует требование общей многодоменной публикации, а не добавляет игровой сценарий в scope.

## Зафиксированное направление

- Вызывающая сторона не должна знать внутреннюю композицию Source, Artifacts, Pack и остальных участников записи. Она передаёт подготовленные типизированные данные через контракт процесса DAG.
- Домены возвращают результаты DAG. Домен не вызывает DAG, чужие домены или NodeId самостоятельно. Вызывающая нода передаёт подготовленные результаты процессу через engine CALL.
- Одна операция публикации может включать создание, изменение и удаление данных нескольких доменов. Поэтому прежнее предложение разделить верхний процесс на create_data/update_data/delete_data не используется как основа текущего черновика.
- Единица общей публикации — согласованный набор доменных изменений, представленный PatchSet. Участие всех доменов допускается, но не требуется для каждого запроса.
- «Результат операции DAG» — данные, возвращаемые вызывающей стороне, не отдельный домен, хранилище или дополнительная запись.

## Правила нод

1. Ноды образуют семейства.
2. Ноды нижнего уровня имеют одну ответственность.
3. Укрупнённые ноды содержат логику оркестрации и вызывают своих детей или ноды других семейств через engine CALL.

Для каждой ноды обязательна [проверка контракта и логики](../rules/dag-generator-interface.mdc#обязательная-проверка-контрактов-и-логики-нод-пользователь-2026-11-18): DAG отвечает за контракты и оркестрацию, любая доменная логика внутри ноды запрещена. Оркестрация распределяется по уровням, а не сосредоточивается в write_changes или prepare_changes. Публичные методы и OpenPipeline — допустимые цели операционных нод. Примеры границ — Cache и GEN-DAG-1; точные критерии и порядок проверки принадлежат указанному правилу.

## Зафиксированная схема семейств и вызовов

`write_changes` — корневая нода семейства записи изменений. Её ответственность — оркестрация полного процесса записи. `prepare_changes` организует необходимую доменную подготовку, `assemble_patch_set` отдельно собирает общий PatchSet. Затем write_changes вызывает apply_snapshot другого семейства. Отдельная publish_changes не вводится: прежняя схема с этим именем заменена текущей.

```mermaid
flowchart TB
    subgraph WRITE["Семейство записи изменений"]
        W["write_changes<br/>Orchestration: корень<br/>IN: запрос записи, POJO OPEN<br/>OUT: T или refusal, union OPEN"]
        P["prepare_changes<br/>Orchestration: ребёнок write_changes<br/>IN: изменения + контекст, POJO OPEN<br/>OUT: полный набор sections или refusal, POJO OPEN"]
        A["assemble_patch_set<br/>Operation leaf семейства PatchSet; caller write_changes<br/>IN: Q (mock: MockAssemblyInput)<br/>OUT: P (mock: MockPatchSet) или PatchSetAssemblyRefused<br/>Concrete mock wrappers существуют"]
        W ---|"Родство: ребёнок"| P
        W ---|"Родство: ребёнок"| A
    end
    subgraph TIME["Семейство Time"]
        TP["Подготовка Time section<br/>Operation leaf; NodeId и parent OPEN<br/>IN: PrepareTimeAdvanceSection<br/>OUT: TimeAdvanceSection или TimeSectionContextMismatch<br/>Node-wrapper binding OPEN"]
    end
    subgraph SNAPSHOT["Семейство Snapshot"]
        AP["apply_snapshot<br/>Самостоятельная operation leaf<br/>IN: ApplySnapshotInput[S]<br/>OUT: ApplySnapshotOutput[T]<br/>ERROR: SnapshotNodeError; cancellation OPEN"]
    end
    P -.->|"Engine CALL: подготовить Time section"| TP
    W -.->|"Engine CALL после успешной сборки"| AP
```

Сплошные связи показывают родство, пунктирные — межсемейные engine CALL. Вызов не переносит ноду в семейство caller-а. Time leaf обозначена ролью без назначения NodeId/parent. Остальные семейства остаются в каталоге ниже; их обязательная очередь не назначается. OPEN/PROPOSED bindings не становятся принятыми из-за фиксации рисунка.

Поток данных под управлением write_changes: запрос → prepare_changes → подготовленные доменные изменения → assemble_patch_set → PatchSet → apply_snapshot → результат операции DAG. Вызовы выполняются через engine, результаты возвращаются caller-у. Отказ подготовки или сборки исключает запуск следующего зависимого шага. Точные deps, регистрация, внутренний порядок подготовки, ошибки и отмена ещё требуют контрактов.

| Нода | Вход | Выход | Граница ответственности |
|---|---|---|---|
| `write_changes` | Типизированный запрос общей публикации | Отказ подготовки/сборки либо результат Snapshot; точный union OPEN | Укрупнённая нода: управление процессом и возврат результата caller-у |
| `prepare_changes` | Доменные изменения и контекст операции | Подготовленные типизированные доменные изменения либо owning отказ | Необходимая подготовка через доменные ноды; без сборки общего PatchSet |
| `assemble_patch_set` | Подготовленные доменные изменения и контекст публикации | `PatchSet` либо типизированный отказ сборки | Объединение по принятому контракту секций и зависимостей; без вычисления доменных изменений, staging и публикации |
| `apply_snapshot` | `ApplySnapshotInput.patch_set` | `ApplySnapshotOutput.value: SnapshotApplyResult` | Один публичный вызов Snapshot apply |

Входы/выходы новых нод в таблице описаны по смыслу, не объявляют готовые POJO. Точные типы, ошибки сборки, закрытый набор секций и специализация PatchSet ещё OPEN. Существующий PatchSet требует timeline_id, turn_id и expected publication с Pack; создание этого контекста не добавляется в процесс автоматически, gameplay-start не проектируется.

## Последовательность вызова write_changes

Текущий вариант записан по поручению пользователя 2026-11-18. Внутренний процесс prepare_changes разрабатывается отдельно; эта последовательность не назначает порядок Source → Lifecycle → Time → Artifacts → Pack.

```mermaid
sequenceDiagram
    participant Caller as Вызывающая сторона
    participant W as write_changes
    participant P as prepare_changes
    participant TN as Time operation node: NodeId OPEN
    participant Time as Time public pipeline
    participant A as assemble_patch_set
    participant PS as PatchSet public API
    participant AN as apply_snapshot
    participant SN as Snapshot public API
    Caller->>W: Запрос записи — POJO OPEN
    W->>P: Engine CALL: подготовить полный набор sections
    P->>TN: Engine CALL: PrepareTimeAdvanceSection
    TN->>Time: prepare_section(request)
    Time-->>TN: TimeAdvanceSection или TimeSectionContextMismatch
    TN-->>P: Owning результат без изменения семантики
    P-->>W: Native sections или owning отказ
    W->>A: Engine CALL: PatchSetAssemblyInput[S]
    A->>PS: IPatchSetAssembly[Q, P].assemble(request)
    PS-->>A: PatchSet[S] или PatchSetAssemblyRefused
    A-->>W: Owning результат сборки
    W->>AN: Engine CALL: ApplySnapshotInput[S](patch_set)
    AN->>SN: await IWorldSnapshotApply[S,T].apply(patch_set)
    SN-->>AN: T — текущее выполнение или replay
    AN-->>W: ApplySnapshotOutput[T](value=result)
    W-->>Caller: Результат записи — wrapper OPEN
    Note over W,SN: Отказ подготовки исключает сборку; отказ сборки исключает apply.<br/>Успех ноды не равен COMMITTED.
```

Уточнение пользователя 2026-11-19: общий маршрут дополнен вложенной Snapshot admission-цепочкой по [SN-Q1-I1](world-domain-patches-snapshots.md#sn-q1-i1-методы-и-проверка-ответственности-после-реализации). Snapshot/Validator/Checker на sequence-диаграмме — доменные классы и вызовы, не новые DAG-ноды и не изменение семейств. `validate` прямо вызывает `PatchSetInvariants.check_prepared_order`; отдельный `_check_prepared_order` не требуется. Constructor/decode сохраняет только check_core; повторного assemble внутри Snapshot нет. Место проверки принято, реализация TARGET; exact diagnostics/transport и полный dependency coverage остаются OPEN. При отказе admission дальнейшие зависимые этапы не запускаются; отказ не объявляется автоматически durable REJECTED. Prepared fingerprints и mutable-state проверки не переносятся в общий helper.

Диаграмма показывает успешный admission с ветвями terminal replay и новой попытки. Это не автоматическое разрешение новых retry-callers. Правила каждого шага:

1. write_changes принимает конкретные типизированные изменения и контекст. Caller не задаёт технический список вызовов Source/Pack/Artifacts. Идентичность операции и expected publication должны быть определены до apply; точный поставщик этих значений и форма входа OPEN.
2. prepare_changes организует необходимые чтения и операции подготовки по подтверждённым зависимостям. Полный успешный результат означает готовность всего обязательного набора к сборке; частичный набор не выдаётся за общий успех. Обязательный отказ исключает сборку и apply.
3. assemble_patch_set получает готовые native sections и полный контекст, напрямую вызывает публичную `PatchSetAssembler.assemble` через `IPatchSetAssembly` и возвращает её PatchSet либо типизированный отказ. Алгоритм проверки общих отношений, ключей и порядка зависимостей принадлежит домену PatchSet, не ноде. Нода не создаёт секции из произвольных prepared results, не вычисляет fingerprints, не сортирует и не сливает изменения. Нормативная граница — [ТЗ Patch System, уточнение 2026-11-18](../../docs/tz_patch_system.md#граница-dag-и-домена-patchset--уточнение-2026-11-18); классы/POJO и ошибки — [архитектура ядра](patch-set-domain-architecture.md). Staging и публикация сюда не переносятся.
4. apply_snapshot вызывается только после успешной сборки. Snapshot отвечает за атомарное применение. Подготовка и сборка сами по себе не означают успешную запись.
5. write_changes возвращает owning результат применения либо соответствующий исход предшествующего этапа. Конфликт, отказ, отмена и неопределённый исход не превращаются в успех или автоматический повтор; неизвестный результат применения не объявляется откатом. Конкретные error/cancellation/cleanup bindings остаются OPEN.

Внутри подготовки уже видна зависимость данных Artifacts: готовый content → prepare_artifact → PreparedArtifact; PreparedArtifact вместе с действующим lease → stage_artifact → ArtifactRef. Это не полный процесс: producer content, источник lease, удержание результата и его consumer ещё требуют owning контрактов. Конкретное включение этих вызовов в prepare_changes не назначает их обязательными для любой записи.

Следующее проектирование: определить входные варианты prepare_changes, точную границу предварительно подготовленных данных, зависимости доменных операций и критерий полноты результата для assemble_patch_set. Порядок не выводится из списка названий доменов; необходимы подтверждённые связи output → input.

## Ответственность и гарантии

1. Домены владеют своими данными, семантикой, подготовкой изменений и ошибками. Они не формируют чужие изменения и не публикуют общее состояние самостоятельно.
2. `write_changes` и `prepare_changes` — укрупнённые DAG-ноды с ответственностью оркестрации, не новые доменные orchestration services или отдельные executors. Они используют существующий engine CALL и контракты нод. Внутренние алгоритмы доменов сюда не переносятся.
3. `assemble_patch_set` — отдельная нода нижнего уровня с единственной ответственностью сборки общего PatchSet. `write_changes` передаёт ей результат подготовки, а затем передаёт собранный PatchSet в `apply_snapshot`. Сборка не переносится в подготовку, orchestration-код write_changes или apply leaf. prepare_artifact, stage_artifact и apply_snapshot также сохраняют по одной операции нижнего уровня.
4. Snapshot отвечает за атомарное применение общей операции. Частичная публикация обязательных изменений не считается общим успехом. Успех подготовки и staging не равен успешной публикации; staging не объявляется частью одной SQL-транзакции автоматически.
5. Результат сохраняет owning исходы. Конфликт, отказ, отмена и неопределённый исход не превращаются в успех или неявный retry. Exact error/cancellation mapping ещё OPEN.
6. Один PatchSet.operation_id может объединять несколько Lifecycle change_uid и изменения других доменов. Эти идентичности не приравниваются. Повтор одного lifecycle-перехода не означает успех всей публикации.
7. Параллельность подготовки не утверждена. Её допустимость и порядок определяются после проверки зависимостей и совместного согласования.

## Граница prepare_changes — уточнение пользователя

На вход процесса записи поступают готовые типизированные патчи/доменные изменения, сформированные и проверенные доменами-исполнителями. Предметная подготовка не выполняется повторно в prepare_changes. Точный внешний POJO и привязка к существующим секциям ещё OPEN; это решение о границе ответственности, не приёмка новой универсальной модели.

Проверки конкретных пакетных операций, патчей, допустимости чтения/записи, версий, ссылок и зависимостей принадлежат соответствующим доменным публичным операциям. prepare_changes организует их вызовы, передаёт типизированные данные и использует owning результаты, но не дублирует алгоритмы admission/validation. Проверки транспортного контракта ноды и корреляции CALL не заменяют доменные проверки. Подготовленный и ранее проверенный патч не освобождает владельца apply от проверки актуальных предусловий при применении.

Основания сверки: [Pack batch contract](pack-wilderness-chunk-batch-contract.md) размещает admission state/entries, duplicate addresses, metadata transitions и общую diagnostics boundary внутри Pack. [Snapshot apply trace](snapshot-public-apply-atomic-trace.md) относит revalidation PatchSet, registry/model/version/dependencies, expected heads и section validation к Snapshot; trace рассматривается как проект owning границы, не заявление о runtime readiness или приёмка исторических proposed deltas. DAG не переносит эти проверки в свою ноду подготовки или сборки.

Подтверждены два исправления прежнего предложения:

- Lifecycle и Time не обязаны вызываться внутри записи для расчёта предметных изменений: их готовые патчи могут уже входить в запрос. Дополнительные вызовы выполняются только по конкретному контракту зависимости чтения/хранения.
- Отдельная prepare_domain_change для каждого будущего домена не требуется по умолчанию. Новые домены подключаются своими типизированными патчами и контрактами хранения/применения. Общая оркестрация изменяется при новом инфраструктурном требовании, а не автоматически с каждым доменом.

Наши семейства нод составляют базу будущих контрактов чтения/записи других доменов. assemble_patch_set сохраняет единственную ответственность сборки; она не становится новым валидатором предметных патчей или вторым Snapshot admission. Ранее описанная «доменная подготовка» внутри prepare_changes означает только необходимые операции подготовки записи по owning контрактам, а не повторное предметное вычисление переходов/значений. Состав таких операций и их порядок ещё предстоит конкретизировать.

## Cache и граница масштабирования подготовки

Cache включён в карту по поручению пользователя. Наличие стрелок не утверждает конкретный ключ, payload, момент записи или универсальную последовательность cache → domain → cache. Эти bindings принимаются по конкретному процессу.

Ветвление hit/miss принадлежит DAG: Cache не запускает producer. Hit не заменяет owning admission, publication pin, hold или подтверждение актуальности. Miss не равен ошибке Cache. После получения подходящего owning результата DAG может вызвать write_cache по согласованному контракту; запись в Cache не является общей публикацией и не означает commit. Особенно нельзя выдать staged данные за опубликованные только из-за наличия cache entry.

Выбранная абстракция семейств сохраняется: типизированная команда → укрупнённая нода семейства → отдельная операционная нода → публичный метод домена. Предлагавшиеся prepare_domain_change и отдельное семейство подготовки на каждый предметный домен НЕ зафиксированы как архитектура. Необходимость вспомогательных поднод определяется после уточнения общей формы входных изменений и конкретных зависимостей; новый универсальный диспетчер или второй executor не вводится.

## Уже спроектированные ноды — опора, не новая приёмка

- [Source/Pack families](gen-dag-cache-pack-source-families.md): выбрана двухуровневая организация укрупнённых read/write-нод и отдельных операций. Exact bindings остаются открыты. `write_source` не имеет подтверждённой публичной write-цели; proof read/admission не назначаются операциями записи.
- [Cache](gen-dag-cache-pack-source-families.md): read_cache/write_cache над read_cache_entry/create_cache_entry/update_cache_entry/evict_cache_entry. Реализованные leaf-ноды служат примером одной ответственности; конкретное включение Cache в процесс подготовки ещё требует контрактов.
- [Snapshot nodes](gen-dag-snapshot-node-contracts.md): согласован состав `read_snapshot`, `read_snapshot_metadata`, `read_snapshot_publication`, отдельно `apply_snapshot`; `write_snapshot` не вводится. Полная реализация/public lifecycle не объявлены готовыми.
- [Artifacts nodes](gen-dag-artifacts-node-contracts.md): согласованы `prepare_artifact`, `stage_artifact`; их consumers, специализации и включение в этот процесс требуют отдельного binding.
- [Lifecycle](../../docs/tz_entity_lifecycle.md): read и Create/Replacement/End/Reactivate prepare-контракты проектируются; точные ноды и physical publication/read bindings открыты.
- Time-ноды и их участие в этом процессе ещё предстоит определить по owning операциям. Gameplay-start dependency не переносится сюда.

Новое семейство записи не меняет родство существующих доменных семейств. CALL и parent/child — разные отношения. Pack prepare/activate/release не соединяются автоматически в последовательность, а Pack не назначается универсальным хранилищем всех доменов. Вызов Pack activation перед Snapshot apply этой схемой не предусматривается.

## Карта нод и контрактов, привязанная к диаграмме

Последовательные ответы чатов-владельцев и выявленные gaps фиксируются в [журнале уточнений](dag-write-owner-contract-clarifications.md). Ответ владельца не означает автоматическую приёмку всей интеграции.

Первичная карта для уточнения у владельцев, 2026-11-18. ID K обозначают строки карты, не новые NodeId. Карта сохраняет схему семейств выше и не назначает очередь доменных вызовов. Проектный контракт, реализованная leaf и принятая связь процесса — разные статусы. Доменная логика не переносится в DAG при отсутствии публичного контракта.

### Контракты процесса записи

| ID / связь диаграммы | Вход | Выход / ошибка | Исполнитель и точный остаток |
|---|---|---|---|
| K1: caller → write_changes | Готовые типизированные патчи/изменения + контекст общей операции | Общий исход; точный Input/Output/Error OPEN | DAG orchestration; определить форму запроса, identity/expected versions и сохранение owning исходов без универсального dict |
| K2: write_changes → prepare_changes (ребёнок) | Данные K1, необходимые для подготовки записи | Полный набор результатов для сборки либо owning отказ; POJO OPEN | DAG orchestration; определить требуемые CALL и output→input связи K5–K10; не повторять предметную подготовку |
| K3: write_changes → assemble_patch_set (межсемейный CALL в PatchSet) | Результаты K2 + контекст публикации | PatchSet с закрытым набором секций; error OPEN | Отдельная ответственность сборки; определить границу простой композиции и публичной owning операции, если сборка требует доменной логики. Такая логика в ноде запрещена |
| K4: write_changes → apply_snapshot (межсемейный CALL) | ApplySnapshotInput.patch_set | ApplySnapshotOutput.value: SnapshotApplyResult; проект SnapshotNodeError(SnapshotPublicFault), отдельная cancellation boundary | Один публичный Snapshot apply. Порт IWorldSnapshotApply.apply существует; concrete public lifecycle, named specialization PatchSet и error/cancellation binding не завершены |

Источник K4: [Snapshot node contracts](gen-dag-snapshot-node-contracts.md). SnapshotApplyResult сохраняет COMMITTED/CONFLICT/REJECTED; успех исполнения ноды не означает commit. PatchSet не конструируется заново в apply_snapshot.

### Семейства, вызываемые prepare_changes

| ID / связь диаграммы | Контракт верхней ноды / owning данные | Операционные ноды → публичная цель | Что уточнить для включения в процесс |
|---|---|---|---|
| K5: prepare_changes → read_cache/write_cache | Read: конкретный CacheKey[T] или согласованный состав; output CacheLookup[T]/агрегат. Write: CacheEntry[T] для create/update либо CacheKey[T] для evict; соответствующий owning result. CacheNodeError содержит CacheError | read_cache_entry → CacheService.get; create_cache_entry → create; update_cache_entry → update; evict_cache_entry → evict | Что кэшируется, точный T/key/binding, caller ветки hit/miss и момент cache write; leaf реализованы, upper exact contracts OPEN |
| K6: prepare_changes → read_source | SourceReadInput/Output — проектные оболочки над пятью owning операциями; SourceNodeError содержит SourceFailure | admit(SourceProofInput), read(SourceProofReadInput), select(SourceProofSelectInput) → SourceProofResult; admit_groups(SourceProofGroupsInput), verify_groups(SourceProofGroupsVerifyInput) → SourceProofGroupsResult; отдельные leaf NodeId OPEN | Какие входные изменения требуют Source; кто формирует usage; куда поступает proof/closure. Exact public owner layout уточнить по source-core-public-boundaries; read-only proof не создаёт captures/holds. write_source не добавляется без owning write-контракта |
| K7: prepare_changes → write_pack | WritePackInput(command) → WritePackOutput(result); закрытая команда owning операции | Соответствующая leaf → публичный PackPreparationService method; результат PackPreparationState. Отдельные prepare_pack → PreparedPackCandidate, activate_pack/release_pack имеют собственные outcomes | Какие команды нужны именно этому PatchSet-процессу, producer входного state, consumer результата и errors. State/candidate не объявляются PatchSet-секцией. Наличие activate/release в каталоге не включает их в маршрут |
| K8: prepare_changes → prepare_artifact | PrepareArtifactInput[C](request: ArtifactPrepareStageInput[C](content)) | prepare_artifact → IArtifactPrepareStageOpenPipeline.prepare_stage; PrepareArtifactOutput[C](value: PreparedArtifact[C]); PrepareArtifactError(ArtifactInputError) | Кто возвращает готовый content, конкретный C и format binding, сохранение требований admitted content при передаче. Нода и её роль согласованы, concrete bindings OPEN |
| K9: prepare_changes → stage_artifact | StageArtifactInput[C](request: ArtifactStageInput[C](lease, prepared)) | stage_artifact → IArtifactStageOpenPipeline.stage; StageArtifactOutput(value: ArtifactRef); StageArtifactError(ArtifactInputError или ArtifactLeaseFailure) | Поставщик действующего lease, связь с K8, удержание результата и owning consumer ArtifactRef. Никакого назначения lease нодой по предположению |
| K10: prepare_changes → Time/Lifecycle (групповой placeholder диаграммы) | Ноды и точные контракты участия OPEN | Lifecycle имеет проект read_current/read_history и отдельных prepare_create/replacement/end/reactivate; Time имеет собственные read/prepare операции, но это ещё не конкретные CALL этого процесса | Определить, нужны ли дополнительные вызовы для уже готовых входных патчей. Не назначать обязательный перерасчёт clock или lifecycle-переходов; не создавать универсальную leaf для двух доменов |

Источники: [Cache/Pack/Source, §6.1–6.5](gen-dag-cache-pack-source-families.md), [Source public boundaries](source-core-public-boundaries.md), [Artifacts exact node/public mapping](gen-dag-artifacts-node-contracts.md), [Time](time-domain.md), [Lifecycle](../../docs/tz_entity_lifecycle.md). Таблица навигационная: exact signatures/поля/errors брать у владельца, не трактовать сокращённые записи как новые declarations.

### Статусы после уточнения у владельцев

Первый последовательный круг завершён: [полный журнал ответов](dag-write-owner-contract-clarifications.md). Это уточнение карты, не новая приёмка.

| Участок | Подтверждение владельца / оставшаяся граница |
|---|---|
| K1–K3 | Apply принимает native sections. Общий вход patches → sections пока не замкнут; публичный assembler не найден. DAG не выполняет conversion/fingerprints/доменные проверки |
| K4 | Сигнатура apply/result подтверждены; concrete public lifecycle, закрытый набор секций и fault/cancellation binding OPEN |
| K5 Cache | Четыре leaf реализованы. Upper contracts и необходимость Cache для нашего набора OPEN; не mandatory stage, не protection/cleanup |
| K6 Source | Proof операции read-only; необходимость определяется consumer provenance. Public layout/IO и mapping общей записи OPEN; proof не hold |
| K7 Pack | Для готовых sections вызов не требуется без отдельной Pack-зависимости. State/candidate не sections; activation перед apply не включается |
| K8/K9 Artifacts | Prepare/stage target API уточнены; exact bindings/error transport OPEN. Stage не гарантирует protection до apply |
| K10 Lifecycle/Time | Готовую native section не надо переподготавливать. Публичные producers section из proposed prepared results не завершены |
| Внешняя потребность Publication | Producer lease/общего preparation binding, completion/protection/recovery/cleanup OPEN. Existing internal ports не готовые публичные ноды. Не добавлять выдуманный entry; малая запись без artifacts не требует обязательного staging lifecycle |

### Незакрытые связи данных

1. Входные патчи K1 → конкретные запросы K5–K10: определить требования публичных контрактов, не извлекать их собственной предметной логикой DAG.
2. Content → K8 → PreparedArtifact; PreparedArtifact + lease → K9 → ArtifactRef: назначить producer и consumer. Эта зависимость не доказывает готовность всей цепочки хранения.
3. Source proof, Cache lookup и Pack state/candidate → следующий owning input: эти результаты не становятся патчами только потому, что получены DAG.
4. Результаты подготовки → K3: определить точный набор готовых типизированных элементов; если нужна owning операция формирования секции/патча, подтвердить её публичный контракт, а не дописывать conversion в родителе.
5. K3 → K4: конкретный набор секций, общий publication context и передача PatchSet без повторной доменной подготовки. Все проверки пакета/patches/CAS выполняет owning публичная операция.

Отдельные read_pack/read_snapshot есть в каталогах семейств, но конкретная связь из prepare_changes нашей схемой пока не назначена. При выявлении потребности сначала уточнить вход/выход и caller; не добавлять автоматическое чтение latest. Источник lease также пока не назначает новую ноду.

Для каждого владельца требуется ответ по соответствующей строке: конкретный public class/method/OpenPipeline; полный Input/Output/Error; scope/effects; owning validation; prerequisites и guarantees результата; подтверждённое соответствие соседнему контракту; статус accepted/project/runtime. До этих ответов последовательность внутри prepare_changes остаётся OPEN. Карта не является полной приёмкой по обязательным критериям правила DAG.

## Открытые решения до приёмки

- Точные контракты write_changes, prepare_changes и assemble_patch_set: состав входов, результаты, concrete Input/Output/Error и их владельцы.
- Где проходит граница подготовки до входа в процесс и подготовки внутри него; источники operation identity и expected publication.
- Закрытый набор поддерживаемых доменных секций и специализация PatchSet без Any, универсального BaseModel или копий owning POJO.
- Точное соответствие результатов Source, Lifecycle, Time, Pack и Artifacts входам потребителей. Не каждый участник обязательно входит в конкретный маршрут.
- Кто и каким допустимым способом сохраняет lifecycle state/history в общей publication boundary. Snapshot → Lifecycle handler → storage не считается разрешённым только из-за наличия handler/DI.
- Владельцы artifacts, полный retention closure, подготовленные refs, release/cleanup при отказах, отмене и восстановлении.
- Правила корреляции результатов CALL, retry/replay, конфликтов версий и неизвестного исхода публикации.
- Карточки нод, ответственность каждого задействованного класса, фактические вложенные вызовы и совместно принятый порядок.

До реализации применяются все [обязательные критерии приёмки](../rules/dag-generator-interface.mdc), включая три запрета DAG, CRUD, POJO/errors, границы публичного контракта и реализации и неизменность утверждённого порядка. Любой обязательный OPEN означает отсутствие полной приёмки. Данный файл фиксирует направление обсуждения, не закрывает существующие domain gates и не изменяет ТЗ.
