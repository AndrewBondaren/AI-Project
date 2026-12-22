# WORLD-PLAN-GRAPH-1 — зависимости реализации генератора, записи и Source Capture

**22.12.2026 · SC-G0 в реализации, сквозная приёмка OPEN.** Для Engine ближайший шаг — проверить исправления RT-01–03 независимо и устранить замечания к восстановлению CALL. Локальный PASS по жизненному циклу не закрывает TX-VALUES. Передача `RegistryKey` и повторное ревью подготовки Artifacts и Source — FAIL. Параллельно Snapshot проверяет общий журнал, G1–G3 используют уже исследованные POJO (§5.3). Границы локальной приёмки записи сохранены (§0.2). Очередь и условия интеграции приведены в §12.

С 20.12.2026 междоменные решения проходят через [Between Domain Operations 3](codex://threads/01a2933a-686c-7d61-bec4-65f2f5329f03) и пользователя по [правилу координации](../rules/interdomain-contract-coordination.mdc) и [критериям DAG](../rules/dag-generator-interface.mdc#обязательная-приёмка-плана-любого-домена). Карта отражает ход работ. Разрешение на реализацию, изменение ТЗ, схемы и переключение production выдаётся отдельно.

**Назначение:** показать зависимости **конкретных этапов**, а не объявлять один большой план prerequisite другого. Нормативный источник контрактов, статусов и доказательств приёмки — **соответствующий owning-план**; эта карта не вводит новые API, владельцев, типы, численные budgets, путь хранения, обязательный глобальный порядок и не меняет его решение. При конфликте сначала исправить и согласовать owning-план, затем синхронизировать эту карту.

## 0. Зависимости работ на 2026-12-22

Сплошная стрелка показывает необходимый результат для указанного этапа, пунктир — зависимость конкретного потребителя. Порядок CALL указан в [общей схеме](dag-multidomain-patch-publication-draft.md#маршрут-g0). В §§0.1–0.2 зелёным отмечен принятый объём, жёлтым — частичная готовность, серым — открытая интеграция.

| Обозначение | Что подтверждено |
|---|---|
| ACTUAL | Существующий механизм или наблюдение на указанном примере |
| ACCEPTED | Решение пользователя в названных границах |
| PROPOSED | Предложение, требующее согласования |
| OPEN | Не хватает решения, контракта или проверки, указанной у этапа |
| Локальный PASS / FAIL | Результат проверки указанного среза. FAIL блокирует зависящий от него шаг. Более широкая приёмка требует собственных доказательств |

### 0.1. Генератор — переход на DAG-контракты

Текущая работа — разобрать существующие маршруты генератора на публичные операции
и согласовать их вызовы через Engine. По [решению GEN-DAG-1 от 16.11](gen-dag-1-post-geo-ws.md)
для контрактов GEO нужны принятые source и публичные операции конкретного шага.
Полная приёмка GEO нужна при переключении production. Диаграмма показывает
зависимости работ. Родство и условные вызовы заданы в [реестре нод, §§1, 13, 16, 18](gen-dag-node-dependency.md).

```mermaid
flowchart TD
    JOINT["GEO ↔ Spatial<br/>EF-1 и SP-1 приняты документально"]
    JOINT --> GEO["GEO-1 · Hydrology<br/>R1 + G1 выбраны · CRUD и pipelines на согласовании"]
    JOINT --> SP["SPATIAL-1 · P0 / P1 / P2R приняты<br/>F6 · локальный ACCEPT"]
    SP --> P2["SP-P2W → SP-P2 · OPEN"]
    STAGE["SN-STAGE · порт публикации"] --> P2
    JOINT --> G10["G10-A · production source OPEN"]
    G10 --> H["SP-H · доказательство источника"]
    H --> INDEX["SP-P3I · сборка корня воды"]
    SP -->|"P0 и P1"| INDEX
    INDEX --> ROOT["SP-P3W / P3 · публикация корня"]
    P2 --> ROOT
    ENTRY["PACK-ENTRY-CONTRACT · активация Pack"] --> ROOT
    SC["SP-1C · общий контракт"] --> READ
    ROOT --> READ["SP-3 · базовое чтение воды"]
    READ -. "только для чтения воды" .-> WATER["SP-3S / SP-R1 / SP-R2<br/>Интеграция чтения в игре · §4"]
    GEO -. "контракты операций GEO" .-> CARDS
    BAKE["GEN-BAKE-READ · чтение bake"] -. "контракты" .-> CARDS
    SURF["GEN-SURFACE-PLAN · подготовка поверхности"] -. "контракты" .-> CARDS
    P0["GEN-P0 · карта сценариев и callers"] --> CARDS["GEN-CONTRACTS · пооперационный контракт"]
    CARDS --> PORTS
    BAKE -. "проверенные операции" .-> PORTS
    SURF -. "проверенные операции" .-> PORTS
    GEO -. "публичные операции GEO" .-> PORTS
    FAM["Cache / Pack / Source<br/>Локальные семейства DAG"] -. "по потребителю" .-> PORTS
    PORTS["GEN-PORTS · изолированные bindings"] --> CUT["GEN-CUTOVER · единое переключение"]
    ENG["DAG-TYPING-1 · A1–A3"] --> CUT
    GATE["GEO-ACCEPTED · полная приёмка GEO"] --> CUT
    SCOPE["GEN-ALIGN и решение SP-R2 · §4.1"] --> CUT
    CUT --> E2E["GEN-BAKE → SN-B-2 · сквозная проверка"]
    CUT --> CLEAN["DAG-TYPING · приёмка B1 → B2 → B3<br/>OPEN"]
    classDef done fill:#dff3e4,stroke:#278344,color:#163b20;
    classDef partial fill:#fff1cc,stroke:#b88716,color:#513b09;
    classDef open fill:#edf0f5,stroke:#8793a5,color:#344054;
    class JOINT,ENG,SC done;
    class GEO,SP,P0,FAM,CARDS,BAKE,SURF partial;
    class G10,GATE,H,INDEX,ROOT,ENTRY,READ,WATER,P2,STAGE,PORTS,SCOPE,CUT,E2E,CLEAN open;
```

Параллельно с GEN-P0 можно уточнять [чтение bake](generator-public-bake-reads.md), [подготовку поверхности](generator-public-surface-planning.md), GEO и Spatial. [GEN-TRANSITION от 12.12](generator-dag-transition-responsibilities.md) детализирует ответственность классов. Для GEN-P0 достаточно предложений владельцев и инвентаризации, включая прямой bake API и вложенные вызовы PlanningService. Принятый срез P0 и точные публичные входы, результаты и ошибки нужны для GEN-CONTRACTS. Для GEN-PORTS требуется проверенный метод владельца. Порядок разработки внутри GEN-PORTS — исполнительные ноды, непосредственные родители, корень и общая интеграция. Условия переключения собраны в §12.

**Чат · ACTUAL 22.12.** По [реестру Engine](dag-legacy-inventory.md#L5) сняты ChatService, L30 и старый L11. [POST /chat](../../backend/app/api/routes/chat.py#L111) возвращает `ok=false`, [POST /chat/stream](../../backend/app/api/routes/chat.py#L118) выдаёт событие `error`, включая resume. Нового исполнения DAG на этих маршрутах пока нет. Отдельное удаление не закрывает GEN-CUTOVER или B1–B3 (§5.2).

По [Spatial §15.105 от 12.12](spatial-distribution-domain.md) проверка F6 охватывает COMPLETED и окончательный FAILED с повторным открытием БД. Для SP-P2W ещё нужны [подготовка Pack](pack-staging-owning-contract-delta.md), авторизованный staging Artifacts и [завершение публикации](pack-staging-completion-cutover.md). Отдельно [решение от 13.12](gen-dag-cache-pack-source-families.md#pack-read-cutover) исключило прямой вызов Pack → Artifacts. Для изменённого чтения повторно проверяются входы, регистрация и ресурсы. Старая разбивка LOCAL14 3/11 не подтверждает новый состав чтения.

Основания — [GEO-1](geo-1-designed-water.md), [публичные операции GEO](geo-1-dag-public-contracts.md),
[SPATIAL-1](spatial-distribution-domain.md), [границы F6 и SP-P3](spatial-next-slice-evidence-2026-11-24.md),
[семейства Cache / Pack / Source](gen-dag-cache-pack-source-families.md).
План создания генератора — [GEN-DAG-1](gen-dag-1-post-geo-ws.md),
роли/контракты — [GEN-DAG-NODE-DEPENDENCY](gen-dag-node-dependency.md).
Он не отменён и не сводится к новой задаче «создать generator wiring с нуля».
Точные bootstrap/runtime зависимости остаются в §§3–5: pregame Pack activation
не подменяется Snapshot.apply, а поздняя bake E2E приёмка не становится входным
условием реализации локальных механизмов записи. Отсутствие полного production
caller генератора не блокировало и не переоткрывает принятый mixed-срез.

### 0.2. Запись изменений — локальная приёмка

Основания — CURRENT от 12.12 и [общая схема записи от 14.12](dag-multidomain-patch-publication-draft.md). Publication входит в Snapshot.
Это зависимости поставки/повторного использования, не последовательный запуск
Time-only и Lifecycle-only публикаций. Mixed выполняет один общий apply/commit.
Статус относится к используемым локальным срезам, не к полным доменным планам.

```mermaid
flowchart TD
    PATCH["PatchSet core<br/>✅ PS-I1–PS-I2"] --> TIME
    TD["Time: подготовка и writer<br/>✅ Локальный срез"] --> TIME
    ART["Artifacts / Snapshot · C1–C6<br/>Проверка защиты"] --> SNAP
    SNAP["Snapshot public apply · H3<br/>Publication · локальная атомарная запись"] --> TIME
    TIME["Time write-chain<br/>✅ G5 Scoped PASS"] -->|"reuse компонентов"| MIX
    LC["Subject A + Lifecycle<br/>✅ Локальный Scoped PASS"] -->|"reuse компонентов"| MIX
    PATCH --> MIX
    SNAP --> MIX
    MIX["Общий план нод записи<br/>✅ Mixed Time + subject A + Lifecycle<br/>Один publication commit · Scoped PASS"]
    MIX --> EVID["✅ Commit / rollback / C2 / CAS<br/>Unknown / cancel / reopen replay<br/>5 restore фаз · exact typing"]
    MIX -. "повторное использование" .-> PROD["Production binding и E2E / N5 · OPEN"]
    OWN["Производители и секции сценария<br/>Регистрация и DI"] --> PROD
    CAP["Source Capture · §0.3"] -. "если сценарию нужен witness" .-> PROD
    classDef done fill:#dff3e4,stroke:#278344,color:#163b20;
    classDef open fill:#edf0f5,stroke:#8793a5,color:#344054;
    class PATCH,TD,ART,SNAP,TIME,LC,MIX,EVID done;
    class PROD,OWN,CAP open;
```

| Owning план / участок | Подтверждённый статус и предел |
|---|---|
| [PatchSet core](patch-set-core-implementation.md) · 19.11 | PS-I1–PS-I2 приняты, assembler переиспользуется. Production union и регистрация отдельно |
| [Time write-chain](time-write-chain-domain-boundaries.md) · 12.12 | G5 локальный PASS для G1–G4 Time. Источник входа и production wiring отдельно |
| [Lifecycle](entity-lifecycle.md) · [вариант A, 11.12](dag-write-nodes-implementation.md#L380) | Локальный PASS generic/mock с subject A и evidence. Реальные специализации и миграция хранилища отдельно |
| [Общий план нод записи, CURRENT](dag-write-nodes-implementation.md#L5) | Mixed принят 12.12 в тестовой композиции. Reviewer 01a26a71-8c47-7d92-8390-568d935df45d, 16 файлов. Отдельно пользовательский «Pass». 13 mixed+typing OK, отдельно 101 regression OK, Pyright 0. Это evidence reviewer, не новый прогон этой карты |
| [Snapshot/H3](snapshot-public-apply-atomic-trace.md) и [Artifacts](artifacts-public-staging-dag.md) | Принятый H3 сохраняется. Описанный 09.12 переход на атомарную проверку защиты получил [функциональный локальный PASS C1–C6](dag-write-nodes-implementation.md#L510). Полная архитектурная приёмка этим не подтверждена. Проверка защиты не возвращает тела для Capture |
| [GEN-DAG](gen-dag-1-post-geo-ws.md) / [node dependency](gen-dag-node-dependency.md) | Existing граф и контрактные gates сохранены; полный production cutover этой сверкой не принят. Нельзя переносить mixed PASS на все его ветви |

Mixed evidence подтверждает один publication commit Time/subject/Lifecycle,
rollback/C2/metadata/CAS, unknown/cancel, reopen exact replay и пять restore фаз.
Preparation/claim имеют собственные durable границы. Arbitrary concurrency,
Physics, generator production wiring и общий N5 этим не закрыты. Старые ожидания
Time writer/public apply/mixed binding в этой карте superseded только в данном
локальном scope; остальные gates не закрываются автоматически. Новых нод,
контрактов, runtime-правок и задач владельцам диаграммы не назначают.

### 0.3. TransactionalPythonNode и Source Capture — G0 OPEN

**19.12 · локальный PASS первого среза TX-ENGINE.** В рабочем коде есть [PublicNode](../../backend/app/application/engine/nodeTypes/publicNode.py#L55), [TransactionalPythonNode](../../backend/app/application/engine/nodeTypes/transactionalPythonNode.py#L17), [регистрация](../../backend/app/application/engine/registration/nodeRegistry.py#L40), [проверка состава и достижимости](../../backend/app/application/engine/runtime/graphs/transactionGraph.py#L15) и [проверка шага без публикации результата](../../backend/app/application/engine/runtime/execution/nodeRunner.py#L51). [Повторное независимое ревью](codex://threads/01a275c4-959a-7c03-b937-4630f48e0900) закрыло все четыре замечания. Ревьюер сообщил о 381 успешном тесте, чистой положительной проверке Pyright и совпадении 80 ожидаемых диагностик. При обновлении карты повторно прошли все 23 [адресных теста](../../backend/tests/dag_typing/registry/test_transactional_nodes.py#L180) из этого набора.

**Граница исполнения на 22.12.** [GraphCompiler](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L78) по-прежнему отклоняет обычный запуск корня, из которого достижима транзакционная композиция. [Тест достижимости](../../backend/tests/dag_typing/registry/test_transactional_nodes.py#L181) проверяет именно отказ. Для физической попытки A нужны режим B и адаптер владельца. Параллельно идут работы по сохранности значений, подготовке данных и общему журналу (§5.3).

**Что нужно предъявить.** [Engine §5, 18.12](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации) требует совместного доказательства на реальных Engine и SQLite. На входе уже есть кандидат witness, идентификаторы, допуск подготовки L, весь набор B (Rc и обязательные Rb), права и бюджеты. Их проверка обязательна. Полный вызов генератора, реализация производителей G1 и production wiring в эту проверку не входят. Произвольный DTO вместо фактического результата чтения внутри G0 недопустим.

[Режим B](dag-transactional-python-node.md) принят как направление 13.12 для конкретного исполнения. 15–17.12 уточнены попытка, физический выход, декларация, типизация, отмена и восстановление. Необходимость атомарности обоснована сменой ревизии до записи и риском частичного результата при отказе последнего удержания.

По [маршруту G0](dag-multidomain-patch-publication-draft.md#маршрут-g0) **ACCEPTED** с 14.12 — порядок доменных CALL и границы попытки Source Capture. С 19.12 приняты [внешний вход](dag-multidomain-patch-publication-draft.md#внешний-вход-sourcecapturenode) и [правила корреляции](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок). **PROPOSED** — состав из 12 нод. **OPEN** — оставшиеся типы, регистрации и доказательство исполнимости. При их сверке [сохранять принятый маршрут](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации). Принятую [передачу данных подготовки](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) проверять на фактическом RETURN. Отдельного решения пользователя требует открытый вопрос о диагностике конфликтующих дескрипторов (§5.3).

```mermaid
flowchart TD
    TX-ENGINE["Engine · RT-01–03 локально PASS<br/>Физическое исполнение B · OPEN"] --> SC-G0
    TX-VALUES["Engine · состав CALL при restore · OPEN<br/>Проекция RegistryKey · FAIL"] --> SC-G0
    TX-K["Журнал Snapshot · локальный PASS<br/>Резерв K и схема · OPEN"] --> SC-G0
    TX-PUBLICATION["Snapshot / Publication · исход C"] --> SC-G0
    TX-ARTIFACTS["Artifacts · групповое чтение<br/>Повторное ревью FAIL"] --> SC-G0
    TX-SOURCE["Source · подготовка Capture<br/>Повторное ревью FAIL"] --> SC-G0
    SC-G0["G0 · NEW и REPLAY на готовых входах · OPEN"] --> SC-G4
    SC-G1["G1 · производители и полнота"] --> SC-G4
    SC-G2["G2 · выдача права и удержания"] --> SC-G4
    SC-G3["G3 · историческое чтение"] --> SC-G4
    SC-G4["G4 · один полный пример и интеграция"] --> SC-G5["G5 · независимая сверка и решение пользователя"]
    SC-G5 -. "для выбранного сценария" .-> USE["Подключение Capture · OPEN"]
```

Шесть входов TX нужны совместно для приёмки G0. Внутри них три параллельных направления реализации (§12). По G1–G3 проверены существующие POJO, для каждого этапа остаются отдельные доказательства по [Source §E](source-capture-dag-contracts.md#e-порядок-уточнения-и-критерии-закрытия). G0 не ждёт реализации G1–G3. Совпадение номеров с Time G1–G5, GEO G1 и Artifacts C1–C6 не создаёт зависимости.

#### Что принято 18 декабря и чем это проверить

| ACCEPTED | Доказательство исполнения OPEN |
|---|---|
| [Право чтения №10.1](artifacts-public-staging-dag.md#допуск-исходного-набора-g0) действует в пределах доверенного вызова `Artifacts.read_verified` при непрерывном OPEN той же L и том же fence. | TX-ARTIFACTS проверяет на готовых входах G0 происхождение допуска, привязку вызова и групповой контракт по №10.1. При закрытии L до IO, отказе последнего ref или превышении [суммарного лимита](artifacts-public-staging-dag.md#лимиты-набора-g0) — ноль чтений тел. Каждый уникальный ref читается один раз. |
| [Source C1–C2](source-capture-dag-contracts.md#c1-исходный-набор-и-artifacts) получает полное неизменяемое содержимое по значению. По [Engine §4.6](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) после restore новое IO требует нового допуска. Подтверждённый полный RETURN используется без повторного чтения B и требования прежней OPEN L. | Проверить происхождение и точность всех полей. Для новой операции C изменяемые условия проверяются внутри физической попытки A. При PREPARING + CLOSED без исхода L возможна предварительная вставка C, затем отказ Artifacts и подтверждённый откат без эффектов. При READY + CLOSED отказ Publication до вставки. Прежний подтверждённый C проверять на точном повторе отдельно. |
| [Стоимость checkpoint проверяется в сквозном G0](dag-transactional-python-node.md#сквозная-проверка). [Модель от 17.12](dag-transactional-python-node-engine-inventory.md#передача-содержимого-из-artifacts-в-source) для тела 1 МиБ показала 1 400 155 байт графа после RETURN и 2 799 311 после следующего CALL. | На максимальном разрешённом реальном BLOB и применимых SQL_ROWS с соседними вызовами измерить также завершение и упаковку остановки, число и объём записей, время сохранения и restore, пик памяти и влияние на продление владения. Проверить точность и отказ при повреждении без логирования тел. Изменение формата ради второй копии не принято. |

**Конфликт в общем журнале · ACCEPTED 18.12.** По [Engine §4.7](dag-transactional-python-node.md#47-защита-исходной-операции) доказанная занятость K до BEGIN даёт техническую ошибку композиции `TransactionAdmissionBusy`. Доменный метод не запускается. Для прежних клиентов [сохраняется OperationBusyError](publication-operation-exclusivity.md#ошибки-и-потребители). [Отказ самой Publication](publication-source-capture-transaction.md#исход-операции-после-барьера) передаётся через объявленный E с сохранением причины. Для [конфликта видов операций](publication-operation-exclusivity.md#виды-операций-и-чтение) принят расширенный набор видов журнала, в коде его представляет [JournalOperationKind](../../backend/app/dataModel/publication/journalOperationKind.py) с отдельным перечислением Capture. В TX-K проверить различимость отказов до и после restore и отсутствие автоматического повтора при занятом K.

**Сквозная проверка.** В [сценарии §5](dag-transactional-python-node.md#сквозная-проверка) сопоставить RETURN с состоянием из независимой сессии для NEW и REPLAY. Проверить смену ревизии, отказ последнего участника, отмену между CALL, потерю ACK commit/rollback и восстановление до и после сохранения результата. Исключить частичную видимость, повтор эффекта и ложное подтверждение отката. При неизвестном исходе чтение допустимо после барьера. Отдельно подтвердить совместимость обычных CALL и принятых маршрутов §0.2.

**Приоритет плана G0 · уточнение пользователя 18.12.2026.** Для проверки композиции применять [Engine §1.1](dag-transactional-python-node.md#11-общий-контракт-и-композиция) и [§4.2](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена). Базовый класс `TransactionalPythonNode` по плану — `ResumablePythonNode`. При обычном внешнем CALL координатор сохраняет continuation и освобождает worker. Внутри физической попытки A все CALL и resume выполняются последовательно в одной task без промежуточного checkpoint.

**Сверка 22.12.** [Правило DAG](../rules/dag-generator-interface.mdc#L59), [ТЗ Engine §6.1](../../docs/tz_engine_node_context.md#L105), [план §4.2](dag-transactional-python-node.md#L251) и [§5, п. 1](dag-transactional-python-node.md#L569) согласованы по базе и исключению внутри A. Замечание от 19.12 к прежним формулировкам снято. [Поручение 18.12](codex://threads/01a274cc-2d98-7ea0-8f8e-22009c75334b) касалось первого среза. [Координатор](codex://threads/01a2933a-686c-7d61-bec4-65f2f5329f03) 20.12 передал в реализацию три направления §12. [Решение о составе CALL](dag-transactional-python-node.md#6-состав-call-при-восстановлении) уточняет проверку checkpoint на разрешённых границах.

## 1. Участники, владельцы, статус

| План и точный файл | Нормативная ответственность / текущий gate |
|---|---|
| [GEO-1](./geo-1-designed-water.md) | Hydrology владеет canonical source. EF-1 и joint приняты документально. [GEO-I11.3 принят 24.11](geo-1-dag-public-contracts.md) в объёме fine procedural draft, поля W и рецепта дна. Полный fine P2, G10-A и GEO-ACCEPTED остаются OPEN. |
| [SPATIAL-1](./spatial-distribution-domain.md) | Общие типы и ограниченное чтение. Hydrology владеет конкретным индексом и reader. SP-0/1, P0, M, P1, P2R и SP-1C приняты в своих границах. [F6](spatial-f6-finality-report.md) проверен отдельно. Остаток SP-P2W см. §0.1 и Spatial §15.105. |
| [Domain Patches & Snapshots](./world-domain-patches-snapshots.md) | Storage core 4C2–4C4 принят 04.11. Порядок поставки и границы SN-STAGE, SN-RUNTIME и B-2 см. §1.1. Локальные приёмки записи см. §0.2. Новая проверка Snapshot через Publication для Capture см. §0.3. |
| [DAG-TYPING-1](./dag-typing-1.md) | Общая типизированная инфраструктура A1–A3 реализована и проверена в границах плана. B1–B3 OPEN. [План удаления](dag-legacy-removal.md) и [реестр Engine](dag-legacy-inventory.md) уточняют остаток B2 и потребителей. |
| [GEN-DAG-1](./gen-dag-1-post-geo-ws.md) — `.cursor/plans/gen-dag-1-post-geo-ws.md` | **Совместный дизайн нового production DAG**, точные Input/Output/Error POJO, factories, публичные domain operations и единый cutover. Старые 15 ID — AS-IS inventory, **все legacy concrete-ноды под удаление, кроме перерабатываемой `check_scene`**; нет 1:1 миграции. **GEN-NODE-JOINT-REVIEW** обязателен с мастером: Mermaid-карта зависимостей, решения keep/split публичных pipelines и per-node contracts до кода. **DRAFT/DEFERRED**: GEO-1, необходимые Patch/Snapshot gates и concrete contracts/приёмка OPEN. |
| [GEN-BAKE-READ](./generator-public-bake-reads.md) — `.cursor/plans/generator-public-bake-reads.md` | Owning generator/Pack read-план: `read_light_bake`, full L0 и отдельный C23 read в видимой DAG-композиции, named/coordinate terrain L2. Архитектура domain reader принята (§15), но исправленные D1–D7 предъявлены на review, exact R1/R2 и реализации R3–R5 **OPEN**. Gate применяется **к соответствующим read consumers GEN**, не ко всем доменным операциям и не как целый план `DONE` до начала GEN-P0. |
| [GEN-SURFACE-PLAN](./generator-public-surface-planning.md) — `.cursor/plans/generator-public-surface-planning.md` | Owning surface-planning plan публичной preparation-операции `ISurfacePlanningPipeline.prepare_surface_plan`. Контракт capture/preparation, exact Input/Output/Error, file/DI map, реализация и проверки §7 **OPEN**; `SurfacePlanningEntry`/assembler — AS-IS reuse, не готовый public binding. Локальный consumer-gate только для GEN preparation nodes, которым нужен surface plan; не делает read-операции preparation. |
| [PHYSICS-1](./physics-spatial-dynamics.md) — `.cursor/plans/physics-spatial-dynamics.md` | **Owning план PH-0/PH-ARCH/PH-ORCH/PH-AGG/PH-LOCAL/PH-LOD/PH-HANDOFF/PH-PUBLISH**: DAG-node-only trigger, FAR/MEDIUM/NEAR через DAG+settings, **Grade/SQL только bounded NEAR (FAR/MEDIUM — без Grade)**; фоновая aggregate и локальная подробная стратегии; typed input/output, изменения только через domain-owned operations → Patch/Snapshot. Материалы — отдельный mutable-property owner и внешний контракт, не внутренний поддомен Physics; Physics формирует effects, DAG маршрутизирует Materials/domain change. PH-0 принят статически; направления P1.6, D1–D5 P2.10, SI/scope P2.11 и public pipelines boundary P2.12 приняты; полный PH-ARCH **OPEN**, exact freeze и runtime **OPEN**. В §5 выделены будущие water-first acceptance aliases `PH-AGG-RUNTIME`, `PH-LOCAL-RUNTIME`, `PH-GAMEPLAY-E2E`; это **не implementation steps** и не prerequisite GEO/Pack/GEN initial cutover. |
| [LOD-SIM-1](./lod-simulation-handoff.md) — `.cursor/plans/lod-simulation-handoff.md` | **Новый DRAFT owning-план** generic LOD policy/consumer, FAR↔NEAR handoff, Time/revision continuity, causal interest, resource budgets и invariant validators. PH-AGG/LOCAL transforms принадлежат PHYSICS-1; Snapshot и Spatial не приобретают нового storage/orchestrator. Только предлагаемая документальная ветка §11; не hard gate и не prerequisite GEO/Pack/GEN initial cutover. |
| [ERROR-CONTRACTS-1](./error-contracts-1.md) | A0 и C0 приняты владельцем 2026-11-04. C1 реализован и находится в `master`; его наличие не закрывает TC-22 — миграция всех direct consumers ещё не подтверждена. Доменные D1/D2 и интеграционные проверки продолжаются. Production-приёмка конкретной операции требует её migration и применимого I0 evidence. Изменение общего ядра проверяется по impact register затронутых consumers. |

**Новый owning-трек:** [Time](./time-domain.md) — world clock values, intervals, pure conversions, coherent reads и preparation. Calendar/settings/epochs принадлежат World, стоимость действий — Actions, выбор операций — DAG, commit/restore/branch — Snapshot. **RESEARCHED PROPOSAL; частные решения приняты, общий API/foreign freeze OPEN.** Этапы, статусы и реестр зависимостей Time — §10; это часть общего графа, не отдельный план реализации.

**Смежные документы, не отдельные owning delivery-gates:** [generator_public_method](./generator_public_method.md) — реестр требований `node → public method`; [generator-domain-crud-inventory](./generator-domain-crud-inventory.md) — ограниченный AS-IS аудит существующих CRUD/read/callers. Они дают evidence для GEN-P0 и двух owning-планов выше, но не являются принятым полным списком операций всех доменов и не разрешают GEN binding.

**Дополнительные внешние контракты (не равны самостоятельным новым задачам SPATIAL):** [World Pack storage](../../docs/tz_world_pack_storage.md), [World Snapshot](../../docs/tz_world_snapshot.md), [World Source Versioning](./world-source-versioning.md). Их owners должны принимать staged immutable publication, source revisions и runtime apply в своих треках. Архивные WS-0/WS-4 **не gate и не SoT**.

### 1.1. Актуальный Snapshot: конкретные шаги, два publication пути и зависимость B-2

**Базовый план поставки Snapshot** — [Domain Patches & Snapshots, §8.3 и §8.14](./world-domain-patches-snapshots.md); нормативные семантика и staged-граница — [World Snapshot ТЗ](../../docs/tz_world_snapshot.md). `WorldPublicationRef` — pinned состояние; это не `PlanRef`, не `ArtifactRef` и не результат DAG-ноды. Эта карта **не** воскрешает архивный WS или параллельный Snapshot implementation.

| Gate owning Snapshot | Текущий статус / что именно разблокирует |
|---|---|
| **SN-CORE / 4C2-R + 4C2-H → 4C2-O → 4C3 → 4C4** | Цепочка storage core принята. Пользователь принял 4C3-D и SN-CORE 2026-11-04, owning-план Snapshot §8.14. |
| **SN-STAGE / 4D1 + 4D3 + 4E2** | Shared artifact staging/lease/GC `4D1`, **pregame** `PreparedPackActivation/GameplayStart` `4D3`, core composition `4E2`. Внешний **accepted staged Pack publication port** нужен `SP-P2W`; одних DTO и изолированных тестов недостаточно. |
| **SN-RUNTIME / 4D2 + 4E2 + применимый domain handler** | `Snapshot.apply` `4D2`, composition и принятое доменное применение (read overlay принимается отдельно в SP-3S) дают runtime gate для `SP-3S`, `SP-4R`, `SP-R1` и нужных GEN-DAG операций. Нельзя подменять его SessionSnapshot из DAG-TYPING или Pack pregame activation. |
| **SN-B-2 / GEN-DAG bake integration acceptance** | [Snapshot §7.2](./world-domain-patches-snapshots.md) требует перенести L0 → C23 / bake orchestration в GEN-DAG для **полной приёмки Snapshot-плана**. Это **поздний E2E gate после GEN-DAG**, а не prerequisite `GEN-DAG ← весь Snapshot DONE`. |

**Порядок реализации внутри Snapshot уже зафиксирован §8.3.8:** после R/H/O следуют `4C3 → 4C4 → 4D1 → 4D2 → 4D3 → 4E2 → первый concrete domain handler`. **Семантическая независимость pregame CAS от runtime Snapshot.apply не разрешает менять этот code-order:** нельзя объявлять `4D3` выполненным раньше `4D2` без изменения и приёмки owning-плана. Внешним consumer-gate служит **фактически принятый port/handler**, а не только номер достигнутого подшага.

**Отсутствие цикла:** достаточные core ports/handlers Snapshot → GEN-DAG production; затем GEN-DAG bake integration → Snapshot B-2 E2E приёмка. Не требовать «весь Snapshot DONE» на вход GEN-DAG, иначе получится ложный цикл.


## 2. Смысл стрелок и отсутствие ложных циклов

- **Сплошная стрелка** на диаграммах ниже означает принятый/обязательный prerequisite для **названного downstream gate**, а не запрет на параллельный аудит или дизайн другой части плана.
- **Согласование GEO ↔ SPATIAL** до кода — совместный contract/representation review. Оно **не означает** `SPATIAL-1 DONE → GEO G10-A` и не создаёт междоменный runtime-вызов: canonical output принадлежит GEO, generic read — SPATIAL; reader/index реализует Hydrology.
- **GEN-DAG владеет конкретными схемами нод позднее.** GEO producer **не ждёт** точных `NodeContract`/`RequiredOutput`/регистрации GEN-DAG; обратная зависимость GEO ← GEN-DAG запрещена.
- **DAG-TYPING A → GEN-DAG → DAG-TYPING B** — корректный **поэтапный** handoff, не цикл между двумя целыми планами. A1–A3 не нужно повторно реализовывать внутри GEN-DAG.
- **SPATIAL Pack/root/read** и **SPATIAL runtime/gameplay** — разные gates. Runtime Snapshot и engine activation не должны блокировать независимый immutable-base water path.
- **PHYSICS, SP-A/air, SP-G/geology, SP-5A/gas** не являются скрытыми prerequisite для water-only G10-A/SP-P3/SP-3/SP-4/SP-R.
- **ERROR-CONTRACTS-1 — горизонтальная контрактная ветка:** A0/C0 gate обязателен только **перед изменением общего error/validation ядра C1**; D0/D1 gate — перед D2 своего домена, **а для ломаемых shared C1 consumers — обязательно до самого C1**; I0 — перед эксплуатационной приёмкой затронутой операции с mandatory sink/transcript/audit. Он **не** превращает весь ERROR-CONTRACTS-1 DONE в prerequisite для GEO/Pack/SPATIAL/GEN-DAG/TIME/PHYSICS и не останавливает независимые шаги, которые не используют изменяемый shared error API. Ни D0-review, ни preparation контракта не являются кодовой миграцией.

## 3. Bootstrap: Hydrology source → Pack → bounded read

До первого зависимого кода **совместно** проверить семантику, topology/coordinate space, physical coverage, стоимость/качество и способ представления. Затем каждый owner замораживает точные POJO/enum/файлы по своим [GEO input contract](./geo-1-designed-water.md) и [SPATIAL §13](./spatial-distribution-domain.md). Ни полный SPATIAL, ни GEN-DAG production не должны быть реализованы для этого архитектурного freeze.

```mermaid
flowchart TD
    G["GEO-1 · G10-A OPEN"] --> H["SP-H: producer proof"]
    S0["SP-0"] --> S1["SP-1"]
    S1 --> P0["SP-P0"]
    S1 --> J["GEO-SPATIAL-CONTRACT: accepted joint boundary"]
    J --> G
    J --> P0
    S1 --> M["SP-M"]
    P0 --> P1["SP-P1: Pack schema"]
    P1 --> PR["SP-P2R: read/verify"]
    P1 --> PW["SP-P2W: staged publication"]
    ST["SN-STAGE: accepted pregame port"] --> PW
    PR --> P2["SP-P2: transport accepted"]
    PW --> P2
    H --> I["SP-P3I: compact root"]
    P1 --> I
    P0 --> I
    I --> W["SP-P3W: root publication"]
    P2 --> W
    PC["PACK-ENTRY-CONTRACT: активация Pack V2 · OPEN"] --> W
    W --> P3["SP-P3: publication proof"]
    P3 --> R["SP-3: base reader"]
    S1 --> SC["SP-1C · общие типы и Protocol приняты"]
    SC --> R
    H --> R
    R --> L2["SP-4: base L2"]
    M --> L2
```

**Точные исключения и дополнительные внешние gates:**

1. `SP-P2W` требует отдельно принятого **staged World Pack/pregame publication port** (`SN-STAGE`, owning Snapshot 4D1/4D3/4E2 и профильный World Pack contract), включая manifest CAS, hash/format/revision и rollback. `SP-P2R` может проверять read/verify независимо после SP-P1; **он не ждёт SN-STAGE**. В текущем Snapshot code-order 4D3 следует за 4D2, но pregame activation **не является runtime Snapshot.apply**.
2. Для `SP-P3W` обязательны `SP-P3I`, `SP-P2`, `SP-H` и `PACK-ENTRY-CONTRACT`. На 2026-11-09 граница активации V2 открыта: World Pack и GEN-DAG должны согласовать вход (готовый кандидат и ожидаемая публикация), результат, ошибки и вызывающую ноду. Сквозная проверка требует исполняемого вызова и подтверждения активации либо сохранения прежней публикации при конфликте или сбое передачи удержаний. [ТЗ World Pack](../../docs/tz_world_pack_storage.md), [SPATIAL §15.75](./spatial-distribution-domain.md#1575-spatial-и-активация-pack--callers-и-граница-операции).
   Блокер распространяется через `SP-P3W → SP-P3 → SP-3` на чтение опубликованной базы и далее на `SP-4`. Подготовка доменных фактов и compact root (`SP-P3I`) и проверка чтения артефактов (`SP-P2R`) идут по собственным входам. Существующий [WorldPackWriter](../../backend/app/application/worldData/pack/io/worldPackWriter.py) допускает только V1. Для V2 [кодек](../../backend/app/application/worldData/pack/encoding/packManifestCodec.py) выдаёт байты кандидата; публикация остаётся отдельной операцией.
3. `SP-3` — Hydrology-owned bounded immutable-base reader, **не** универсальный Spatial solver. `SP-4` — только base/pre-game L2; не считать его доказательством runtime Snapshot-aware read.
4. Текущий `FineWaterJob.fill` требует полного fine-покрытия как **AS-IS cost**; source A/R1/G1/Z принят документально в GEO EF-1; implementation/cutover и storage budgets принимаются отдельно. Маленький `read_window` не запускает fill/routes и не сканирует весь мир.
5. `SP-P0/P1/P2R` и часть Pack-инфраструктуры могут проектироваться/приниматься независимо от G10-A, если их **собственные** prerequisites и code-gates закрыты; не превращать порядок таблицы SPATIAL в глобальную последовательную блокировку.
6. Единственный canonical base source на принятую revision: Hydrology facts → immutable Pack domain-root `ArtifactRef` (вариант Б), без SQL materialization всех water cells и без второго активного legacy producer после G10-A cutover.

### 3.1. Явное согласование GEO-1 → Spatial read

Порядок удаления legacy World Pack: перенос и проверка **всех API World Pack на V2** → удаление V1 по SP-P-V1-REMOVE. Пока есть API на V1, удаление заблокировано. [Решение пользователя, Spatial §15.73](./spatial-distribution-domain.md#1573-решение-пользователя--полное-удаление-world-pack-v1)

**GEO-SPATIAL-CONTRACT** — совместный architecture acceptance gate, закреплённый в одноимённых разделах [GEO](./geo-1-designed-water.md) и [SPATIAL](./spatial-distribution-domain.md). Направление принято: GEO/Hydrology производит canonical facts; Hydrology публикует compact root и реализует Spatial reader; L2/gameplay/Physics потребляют domain facts. Реализация SPATIAL целиком не является входным условием GEO.

SP-1, GEO EF-1 и GEO-SPATIAL-CONTRACT явно приняты пользователем: Spatial §14.14 / GEO EF-1.14. Приняты A (общий fine P2), R1/G1 и Z (bed,level], совместимость source/read и независимость producer/storage. Это документальные приёмки, не production evidence. GEO-I1 принят отдельным решением пользователя; SP-P0 design принят §15.19 после producer-backed closure §15.18; SP-M принят §16.16. Реализация и downstream evidence OPEN.

Порядок приёмки: SP-1 → GEO-SPATIAL-CONTRACT → G10-A и SP-P0 (параллельные downstream branches после собственных gates). Дизайн storage возможен раньше; joint gate не ждёт SP-P0, runtime/GEN/Physics. Его приёмка не закрывает остальные producer/root/transport/reader implementation gates. Это формализация уже обязательного совместного review §3, не новый solver/API.

## 4. Runtime и engine DAG: отдельные ветки

```mermaid
flowchart TD
    A["DAG-TYPING A1–A3"] --> GEN["GEN-CUTOVER · единое переключение"]
    G["GEO-ACCEPTED"] --> GEN
    GSC["GEO-SOURCE-CONTRACT: R1+G1 + GEO public CRUD/pipelines"] --> GP
    GP["GEN-PORTS: accepted public operations + required ports"] --> GEN
    SN["SN-RUNTIME: accepted apply path"] --> S["SP-3S: pinned water overlay"]
    BASE["SP-P3 / SP-3"] --> S
    S --> R1["SP-R1: typed scene composition"]
    R0["SP-R0: accepted joint read contracts"] --> R1
    GEN --> B["DAG-TYPING B1–B3"]
    GEN --> GB["GEN-BAKE: production bake evidence"]
    GB --> SB["SN-B-2: bake E2E acceptance"]
    P0["GEN-P0 · согласованный срез"] --> GC["GEN-CONTRACTS · точные контракты"]
    GC --> GP
    GC --> R2["GEN-DAG water binding / SP-R2"]
    GC --> GEN
    GBR["GEN-BAKE-READ: per-operation handoff"] -. "read I/O/E" .-> GC
    GBR -. "verified read method" .-> GP
    GSP["GEN-SURFACE-PLAN: surface preparation"] -. "prepare I/O/E" .-> GC
    GSP -. "verified prepare method" .-> GP
    SN --> R2
    S1["SP-1"] --> M["SP-M"]
    S1 --> R0
    M --> R0
    R1 --> R2
    R2 --> E["SP-R: gameplay E2E"]
```

Пунктирные handoff-стрелки от **GEN-BAKE-READ** и **GEN-SURFACE-PLAN** показывают **условную зависимость применимой GEN-ноды** от конкретной операции: согласованный публичный контракт → `GEN-CONTRACTS`, проверенная реализация/порт → `GEN-PORTS`. Они **не** являются новыми безусловными hard edges §5, не означают `DONE` всего upstream-плана и не вводят цикл `GEN-CUTOVER → domain read/prepare`. Точное соответствие `NodeId → method` принимает GEN-P0 (GRAPH-Q13).

- `SP-3S` требует принятого `SN-RUNTIME` (Snapshot 4D2/4E2 и необходимого Hydrology-owned apply/commit handler) и `SP-3`; `SP-4R` отдельно требует `SP-4 + SP-3S`. **SP-4R не prerequisite водного SP-R gameplay-read**, если consumer работает с типизированными media slices без per-cell materialization.
- `SP-R1` требует `SP-R0 + SP-3S`; `SP-R2` — внешний owning GEN-DAG gate для реальных engine/LLM/UI callers после `SP-R1`; `SP-R` — cold-Pack + accepted Snapshot + real consumer E2E, **не** debug API.
- GEN-DAG может готовить AS-IS inventory и **совместный TO-BE дизайн нового графа** уже в GEN-P0; isolated target binding — только после принятой мастером Mermaid-карты/конкретных I/O/E и локальных gates, без production routing. **Production cutover** заблокирован до принятого GEO, необходимых Patch/Snapshot gates и явной команды владельца. Старые узлы нельзя автоматически переносить или копировать их `deps`, неизвестные доменные POJO нельзя писать ради ускорения.
- **Два отдельных handoff публичных операций в GEN:** [GEN-BAKE-READ](./generator-public-bake-reads.md) поставляет read-контракты только используемым bake/terrain readers; [GEN-SURFACE-PLAN](./generator-public-surface-planning.md) поставляет preparation-контракт только операциям, которым нужен surface plan. Совместное проектирование GEN-P0 разрешено до их implementation; для **приёмки конкретного NodeContract** требуется согласованный public domain Input/Output/Error/ownership, для **приёмки исполняемого binding** — реализованный и проверенный доменный метод с применимым revision/lifetime/ошибками. Отсутствующий public method запрещает принимать binding, но не блокирует независимые GEN-ноды и не требует `DONE` обоих планов целиком.
- Runtime reader: `DAG → domain.read(window, WorldPublicationRef) → typed domain result`; после игры базовый pack не переписывается, accepted changes проходят `domain.patch → PatchSet → Snapshot`. `NodeOutput` текущего исполнения DAG **не является** canonical persisted source или заменой `WorldPublicationRef`.
- **DAG-TYPING B** — cleanup/handoff после принятой GEN-интеграции, не prerequisite для завершения GEO и не разрешение держать два production runtimes. Также **SN-B-2** в Snapshot §7.2 принимает реальную DAG-оркестрацию bake **после GEN**, не до: полный `Snapshot DONE` нельзя требовать от GEN на входе.

### 4.1. SP-R2 и единый GEN-DAG cutover: состав OPEN

[GEN-DAG, GEN-P0](./gen-dag-1-post-geo-ws.md) требует одного production switch всех действующих **callers на новый совместно принятый набор NodeId** и удаления старых concrete-нод/регистраций (кроме переработанной `check_scene`); SPATIAL §8 требует SP-R1 до SP-R2, но не завершения всего GEN-DAG. Поэтому безусловное ребро GEN cutover → SP-R2 удалено. До switch GEN-P0 фиксирует node IDs/callers и один вариант:

- **Water входит в первый cutover:** SP-R1 и готовность water bindings предшествуют switch; SP-R2 принимается в составе того же атомарного переключения.
- **Water — последующее расширение:** cutover → SP-R2 допустимо только после доказательства в GEN-P0, что первый switch полностью мигрирует действующих callers и обеспечивает обязательный scene read без legacy runtime/SQL-water/L0 fallback. Отложенные consumers перечисляются явно.

Выбор **OPEN**, production switch заблокирован до его фиксации. Это не разрешение второго runtime или частичного переключения. Независимый дизайн/isolated bindings допустимы. В диаграмме показаны общие prerequisites SP-R2; его положение относительно cutover намеренно не задано до решения owner. Нельзя включать обе альтернативы как обязательные рёбра.

**GEN-NODE-JOINT-REVIEW (мастер 2026-11-02)** является обязательной частью GEN-CONTRACTS и per-node acceptance, **не новой вершиной** этого графа. Агент сначала трассирует 15 AS-IS нод до вложенных domain pipelines, затем **вместе с мастером** рисует и исправляет Mermaid-карту **новых** связей, обсуждает, что остаётся одной публичной доменной операцией и почему, фиксирует точные typed Input/Output/Error и источники/эффекты для **каждой** новой ноды. Без явного поузлового согласия код запрещён; целевой граф не обязан сохранять legacy ID/deps. Старые concrete-ноды удаляются на едином cutover, единственное исключение — refactor `check_scene`. См. [GEN-DAG-1: GEN-NODE-JOINT-REVIEW](./gen-dag-1-post-geo-ws.md).

### 4.2. PHYSICS-1: собственная архитектурная ветка и downstream runtime (water-first)

[Owning PHYSICS-1 §6](./physics-spatial-dynamics.md) передаёт сюда **gate-зависимости**, но не сигнатуры, classes/POJO, бюджеты или разрешение на реализацию. **Дизайн** Physics может идти параллельно GEO, SPATIAL, Snapshot и GEN. Вершины ниже — результаты архитектурной приёмки; `PH-0` принят в статическом scope; D1–D5 приняты P2.10, SI/initial scope — P2.11, public pipeline boundary — P2.12; exact freeze OPEN.

```mermaid
flowchart TD
    P0["PH-0: audit/freeze"] --> A["PH-ARCH: file/class boundaries"]
    P0 --> O["PH-ORCH: DAG node I/O"]
    DT["DT-A: typed DAG basis"] --> O
    A --> AG["PH-AGG: background"]
    A --> LOC["PH-LOCAL: near-player"]
    O --> LOD["PH-LOD: FAR/MEDIUM/NEAR"]
    AG --> H["PH-HANDOFF: reconciliation"]
    LOC --> H
    LOD --> H
    A --> PUB["PH-PUBLISH: domain effects"]
    O --> PUB
```

- **Единственный runtime trigger — Physics DAG node.** DAG через публичные read contracts других доменов собирает типизированный `NodeInput` (facts, material property contract, revisions, zone/settings/time), вызывает выбранный публичный Physics pipeline (P2.12; универсальный compute dispatcher отменён) и получает типизированный `NodeOutput` (effects/diagnostics/continuation), не создавая параллельный доменный scheduler. Структуру классов/helpers/kernels определяет PH-ARCH; конкретные I/O, error/version semantics — PH-ORCH/PH-PUBLISH.
- **Две стратегии, три пространственные зоны:** `PH-AGG` — дешёвое фоновое влияние на мир, `PH-LOCAL` — bounded подробная симуляция вблизи игрока. FAR/MEDIUM/NEAR управляются DAG+settings через `PH-LOD`; MEDIUM — policy/переход и бюджет, а не обязательный третий solver. `PH-HANDOFF` защищает continuity времени, массы/потока, revisions и эффектов при смене зон.
- **Grade/SQL — обязательная read-граница PH-LOD:** **FAR и MEDIUM никогда не читают Grade**, даже неявно через materialization, fallback или вложенный SQL-read. `PH-AGG` в этих зонах получает compact facts через публичные Spatial/domain-owned readers. **Только NEAR** может использовать строго bounded Grade-window для `PH-LOCAL`; запрос и подготовка typed Input принадлежат Physics DAG-ноде, не solver. Событийный `PH-LOCAL` вне NEAR допускается лишь без Grade. Exact read contract, budgets/cache/missing-data policy — **OPEN PH-0/PH-ORCH/PH-LOD**, не новый hard gate и не разрешение на POJO/код.
- **Отделение Materials/междоменных изменений:** [Physics TZ](../../docs/tz_physics.md) owns physical laws и матрицу «свойство Materials → процесс/формула», Materials owns identity/properties/validation **и принятие изменений свойств**. Physics возвращает typed effects, в том числе property-change proposals, но **DAG** вызывает Materials-owned operations или owner локального размещённого состояния; Snapshot принимает prepared changes. World-wide изменение material definition и локальный change одного вещества/объекта различаются; точные mutation APIs OPEN PH-PUBLISH. Физика не пишет канонические Hydrology/Geometry/Materials факты напрямую.

- **Причинная очерёдность runtime DAG:** принята граница — DAG по уже объявленным `deps` и typed consumer dependencies выбирает порядок междоменных операций; Physics владеет численными substeps внутри compute. Earthquake→geometry→tsunami, fire→material+gas и flood→erosion→terrain→water — **показательные causal chains, не статические обязательные последовательности для всех миров**. Связанные material/gas/geometry effects требуют одной согласованной preparation/commit группы, зависимый расчёт ждёт принятого revision barrier; feedback разворачивается следующими bounded world-time стадиями без runtime DAG cycle. Exact dependency declarations, atomicity, conditional stages, cancellation/parallelism — OPEN PH-ORCH/PH-PUBLISH + engine binding [Physics TZ §8.1](../../docs/tz_physics.md). **Этот WORLD-PLAN-GRAPH-1 является графом разработки, не runtime causal scheduler.**

**Будущая water-first runtime activation** — отдельные acceptance aliases (не создание нового production API и не автоматическое начало кода):

```mermaid
flowchart TD
    AG["PH-AGG"] --> AR["PH-AGG-RUNTIME"]
    OR["PH-ORCH"] --> AR
    PUB["PH-PUBLISH"] --> AR
    W["SP-3S: pinned water read"] --> AR
    SN["SN-RUNTIME: apply/commit"] --> AR
    AR --> LR["PH-LOCAL-RUNTIME"]
    LOC["PH-LOCAL"] --> LR
    LOD["PH-LOD"] --> LR
    H["PH-HANDOFF"] --> LR
    PUB --> LR
    M["SP-4R: runtime L2"] --> LR
    LR --> E["PH-GAMEPLAY-E2E"]
    SP["SP-R: gameplay scene read"] --> E
```

`PH-AGG-RUNTIME` также **BLOCKED** до принятого concrete Physics node binding в production GEN-DAG и Hydrology-owned runtime change contract (CAS/idempotency/effect semantics) — **оба OPEN**, они пока не получили именованных hard-gate ребёр. `PH-LOCAL-RUNTIME` опирается на PH-AGG-RUNTIME и отдельную актуальную L2 materialization; **сам `SP-4R` не разрешает Grade-read вне NEAR**. `SP-R` не ожидает Physics; Physics gameplay E2E должен доказать видимость принятого world state после reload.

**Граница с GEN cutover:** PH может войти в первый единый GEN switch или стать поздним расширением; owner `PH-ORCH + GEN-P0` ещё не выбрал. Не добавлять безусловное `GEN-CUTOVER → PH-AGG-RUNTIME`, `PH-AGG-RUNTIME → GEN-CUTOVER` или обратные блокирующие рёбра. PH-AGG/PH-LOCAL архитектура не ждёт GEN. Initial scope — ocean/lake; river-volume ждёт отдельный GEO/SP-H2+Hydrology contract, gas/geology/thermal/structural effects — свои process-specific gates.

## 5. Реестр направленных gate-зависимостей (для машинной и ручной проверки)

Каждая строка ниже — одно обязательное ребро; несколько входов означают AND. Реестр описывает именованные межплановые gates и их локальные prerequisites, а не все внутренние implementation steps. Приёмка каждого gate дополнительно требует его owning evidence и разрешения на код.

**Условные зависимости Cache.** Для GEN-операции, использующей Cache, в GEN-CONTRACTS входит принятое описание конкретных публичных методов, входов, исходов и ошибок из [плана Cache](./cache-public-contracts.md). Для её исполняемого binding в GEN-PORTS нужна работающая реализация этих методов с проверенным binding. Перед переносом действующих Planning callers требуется дополнительно принять [single-flight runtime](../../docs/tz_world_generation_dag.md#single-flight-при-переносе-planningservice). Эти входы проверяются по потребителю; независимые GEN-сценарии и совместное проектирование нод продолжаются по собственным gates.

Owners: PH-* — PHYSICS-1 §6 (PH-0/PH-ARCH/PH-ORCH/PH-AGG/PH-LOCAL/PH-LOD/PH-HANDOFF/PH-PUBLISH, а PH-*-RUNTIME/PH-GAMEPLAY-E2E — future acceptance aliases); SP-* — SPATIAL §8 (SP-H — proof GEO G10-A); SN-* и 4C*/4D*/4E* — Snapshot §8.3/8.14; GEN-* — GEN-DAG с пооперационными handoff от owning GEN-BAKE-READ/GEN-SURFACE-PLAN; DT-* — DAG-TYPING. `SN-CORE` везде означает принятие цепочки до **4C4 включительно**. `SN-APPLY-HANDLER` означает принятый применимый domain apply/commit handler (без read overlay SP-3S), не произвольный первый handler.

`GEN-P0` — согласованный с пользователем срез карты сценариев, покрытие callers, решения о публичных операциях и §4.1. `GEN-CONTRACTS` — принятые точные контракты этого среза, включая Input/Output/Error и передачу полей. В contract-acceptance конкретной ноды входят утверждённые публичные контракты вызываемых ею операций; статус proposal в GEN-BAKE-READ/GEN-SURFACE-PLAN этого не заменяет. `GEN-PORTS` — принятые **необходимые конкретным исполняемым нодам** domain-owned read/prepare/CRUD ports и применимые Patch/Snapshot ports/handlers с проверенными bindings, а не весь набор методов всех доменов. `GEN-BAKE` — evidence реальной L0 → C23 orchestration. `PACK-ENTRY-CONTRACT` — принятый DAG/Pack publication entrypoint contract SP-P3W, не GEN-BAKE. Это уточнение scope существующих aliases, а не создание нового общего facade или зависимость GEN от полного завершения двух owning-планов.

SP-1 + SP-M разрешают проектирование SP-R0; совместное согласование scene/read и consumer contracts является evidence его приёмки, а не отдельным prerequisite. SPATIAL ведёт пакет evidence в §8 своего плана с подтверждением domain owners и GEN-P0 owner; принятый SP-R0 передаёт пакет в SP-R1 и соответствующие concrete bindings GEN-P0. Вершина SP-R0 означает принятый результат; его входные рёбра не означают автоматическую приёмку. Exact SP-R0 contracts и PACK-ENTRY-CONTRACT остаются OPEN; owners и evidence уточнены в SPATIAL. Эти обозначения — навигационные aliases, не новые implementation steps.

| Producer gate | Consumer gate |
|---|---|
| SP-0 | SP-1 |
| SP-1 | GEO-SPATIAL-CONTRACT |
| GEO-SPATIAL-CONTRACT | G10-A |
| GEO-SPATIAL-CONTRACT | SP-P0 |
| SP-1 | SP-P0 |
| SP-1 | SP-M |
| SP-1 | SP-R0 |
| SP-M | SP-R0 |
| SP-P0 | SP-P1 |
| SP-P1 | SP-P2R |
| SP-P1 | SP-P2W |
| SN-STAGE | SP-P2W |
| SP-P2R | SP-P2 |
| SP-P2W | SP-P2 |
| G10-A | SP-H |
| SP-H | SP-P3I |
| SP-P0 | SP-P3I |
| SP-P1 | SP-P3I |
| SP-P3I | SP-P3W |
| SP-P2 | SP-P3W |
| SP-H | SP-P3W |
| PACK-ENTRY-CONTRACT | SP-P3W |
| SP-P3W | SP-P3 |
| SP-P3 | SP-3 |
| SP-1 | SP-1C |
| SP-1C | SP-3 |
| SP-H | SP-3 |
| SP-M | SP-4 |
| SP-3 | SP-4 |
| 4C2-R | 4C2-O |
| 4C2-H | 4C2-O |
| 4C2-O | 4C3 |
| 4C3 | 4C4 |
| 4C4 | SN-CORE |
| SN-CORE | 4D1 |
| 4D1 | 4D2 |
| 4D2 | 4D3 |
| 4D3 | 4E2 |
| 4E2 | SN-STAGE |
| 4E2 | SN-APPLY-HANDLER |
| SN-APPLY-HANDLER | SN-RUNTIME |
| SN-RUNTIME | SP-3S |
| SP-3 | SP-3S |
| SP-3S | SP-4R |
| SP-4 | SP-4R |
| SP-3S | SP-R1 |
| SP-R0 | SP-R1 |
| SP-R1 | SP-R2 |
| GEN-CONTRACTS | SP-R2 |
| SN-RUNTIME | SP-R2 |
| SP-R1 | SP-R |
| SP-R2 | SP-R |
| SP-3S | SP-R |
| DT-A | GEN-CUTOVER |
| GEO-ACCEPTED | GEN-CUTOVER |
| GEN-CONTRACTS | GEN-CUTOVER |
| GEN-PORTS | GEN-CUTOVER |
| GEN-P0 | GEN-CONTRACTS |
| GEN-CONTRACTS | GEN-PORTS |
| GEO-SOURCE-CONTRACT | GEN-PORTS |
| GEN-CUTOVER | DT-B1 |
| DT-B1 | DT-B2 |
| DT-B2 | DT-B3 |
| GEN-CUTOVER | GEN-BAKE |
| GEN-BAKE | SN-B-2 |
| PH-0 | PH-ARCH |
| PH-0 | PH-ORCH |
| DT-A | PH-ORCH |
| PH-ARCH | PH-AGG |
| PH-ARCH | PH-LOCAL |
| PH-ORCH | PH-LOD |
| PH-AGG | PH-HANDOFF |
| PH-LOCAL | PH-HANDOFF |
| PH-LOD | PH-HANDOFF |
| PH-ARCH | PH-PUBLISH |
| PH-ORCH | PH-PUBLISH |
| PH-AGG | PH-AGG-RUNTIME |
| PH-ORCH | PH-AGG-RUNTIME |
| PH-PUBLISH | PH-AGG-RUNTIME |
| SP-3S | PH-AGG-RUNTIME |
| SN-RUNTIME | PH-AGG-RUNTIME |
| PH-AGG-RUNTIME | PH-LOCAL-RUNTIME |
| PH-LOCAL | PH-LOCAL-RUNTIME |
| PH-LOD | PH-LOCAL-RUNTIME |
| PH-HANDOFF | PH-LOCAL-RUNTIME |
| PH-PUBLISH | PH-LOCAL-RUNTIME |
| SP-4R | PH-LOCAL-RUNTIME |
| PH-LOCAL-RUNTIME | PH-GAMEPLAY-E2E |
| SP-R | PH-GAMEPLAY-E2E |

`SN-STAGE` требует фактической приёмки Pack/pregame port, hash/revision/CAS/rollback, а не только достижения 4E2. `GEO-ACCEPTED` сохраняет входное требование owning GEN-DAG «завершён и принят GEO-1»; G10-A не объявляется автоматически всей приёмкой GEO. GEN-PORTS нельзя считать закрытым по одному generic Snapshot.apply.

**PHYSICS acceptance:** 24 PH-related hard edges — из owning PHYSICS-1 §6. `PH-AGG-RUNTIME` и `PH-LOCAL-RUNTIME` — **future acceptance aliases**, не разрешение на production и не implementation steps. Входы water read (`SP-3S`), runtime apply (`SN-RUNTIME`) и local materialization (`SP-4R`) намеренно различаются. Exact production Physics-node binding и Hydrology change contract — OPEN consumer-specific gates §4.2/§7.1; не считать перечисленные входы достаточными для activation.

**Условное ребро §4.1:** только при включении water в первый switch добавляется SP-R1 → GEN-CUTOVER, а SP-R2 принимается совместно с cutover; для согласованного позднего расширения добавляется GEN-CUTOVER → SP-R2. До выбора нельзя вычислять готовность production switch по одному безусловному графу.

Совместный GEO/SPATIAL contract freeze остаётся обязательным перед зависимым producer code (§3). PHYSICS/air/gas/geology не добавляют обратных prerequisites к base-water ветке, `GEN-CUTOVER` или `SP-R`. Отсутствие циклов в реестре не закрывает OPEN contracts и не является приёмкой реализации.

### 5.1. Ограничения scope и открытые внешние bindings

- **GRAPH-Q01 / source-aware consumers:** Snapshot §6/шаг 5 зависит от World Source Versioning 2–3. Точная матрица consumers OPEN; до приёмки каждого source-aware GEN/read consumer требуется решение о применимости и evidence capture/pinning/retention/source binding. При установленной применимости добавить ребро accepted binding → конкретный consumer; сейчас не выдумывать глобальные рёбра к SP-3S/SP-R. SN-CORE и неизменённый base-Pack read не блокируются автоматически. До решения source-aware готовность не доказана. Срез G0 (§0.3) проверяет механизм на готовом входе. Покрытие конкретного потребителя подтверждается при подключении, общего условия G0 для всего GEN нет.
- **GRAPH-Q04 / river volume:** SP-3/SP-R этой карты принимают ocean/lake scope; river-volume activation отложена до GEO/Hydrology SP-H2 и отдельного reader/E2E evidence в SPATIAL. RIVER_BED/UID не доказывают z_water(x,y). Это не дополнительный prerequisite ocean/lake path.
- **GRAPH-Q07 / cutover:** evidence §4.1 включает inventory node IDs/callers, cold-Pack ocean, accepted Snapshot и typed missing/unsupported outcomes. Unsupported не заменяет обязательные water facts. Если они нужны действующим callers, SP-R1 предшествует первому switch. Выбор и evidence OPEN в GEN-P0.
- **GRAPH-Q10 / Physics node contract:** §4.2/§7.1: для будущего `PH-AGG-RUNTIME` нужен accepted concrete GEN-DAG Physics node binding (input/read/settings/output/effects), Hydrology runtime change contract и решение initial vs later activation. В рамках PH-0/PH-ORCH/PH-LOD также OPEN exact bounded NEAR Grade-read contract и evidence отсутствия прямых/косвенных Grade-access в FAR/MEDIUM; это **read-policy acceptance**, не новый внешний hard edge. До появления у owners точных gate names не создавать вымышленные hard edges; activation BLOCKED, PH design независим.
- **GRAPH-Q13 / public domain operations для GEN:** применимость GEN-BAKE-READ (отдельные light/full/terrain operations) и GEN-SURFACE-PLAN (surface preparation) определяется **по каждой принятой ноде и сценарию** в GEN-P0. Contract review R1/R2 соответствующего reader и §7 GEN-SURFACE-PLAN могут идти параллельно GEN-P0, но неподтверждённый public Input/Output/Error блокирует приёмку применимого GEN-CONTRACTS, а нереализованный/непроверенный method — его binding и GEN-PORTS. Сначала owning-планы утверждают exact per-operation handoff и consumer map; после этого при необходимости добавлять именованные рёбра к конкретным consumer gates, не `whole GEN-BAKE-READ/SURFACE-PLAN DONE → all GEN-DAG`. **OPEN**, hard-edge реестр до точного решения не расширен.

### 5.2. Реестр выполнения и готовности — срез 2026-11-06 с уточнениями §§0, 12

Это снимок по owning-планам, а не новый источник приёмки. **Статус выполнения и готовность независимы:** «НЕ ВЗЯТ» может сочетаться с «ГОТОВ» или «BLOCKED». OPEN не означает автоматически «не взят»; без подтверждения начала/назначения используется «НЕ УТОЧНЁН». Строка без входных рёбер не становится готовой автоматически.

| Статус выполнения | Значение |
|---|---|
| НЕ ВЗЯТ | Owning-план явно сообщает, что шаг не начат. |
| В РАБОТЕ | Есть актуальное подтверждение выполняемого шага/ответственного; старый evidence этого не доказывает. |
| ЧАСТИЧНО | Есть результаты, но объём gate не завершён; не утверждает, что агент работает сейчас. |
| РЕАЛИЗОВАН | Есть implementation/verification evidence, но приёмка отдельно не закрыта. |
| НА ПРИЁМКЕ | Результат явно передан на review/acceptance. |
| DONE | Есть явная приёмка owner и все применимые проверки, включая legacy inventory. |
| НЕ УТОЧНЁН | OPEN/blocked известен, факт начала или текущее исполнение не подтверждены. |

**Готовность:** ГОТОВ — prerequisites, exact contracts и необходимые проверки приняты для названного следующего действия; ГОТОВ К АНАЛИЗУ — разрешена только read-only/документальная работа, не code start; BLOCKED — названные prerequisites/приёмка не закрыты; НЕ ПОДТВЕРЖДЕНА — evidence недостаточно. «НА ПРИЁМКЕ / ГОТОВ К АНАЛИЗУ» означает, что можно проводить review, а не принимать результат автоматически. Разрешение на конкретное изменение остаётся отдельным gate.

**Общее ограничение:** LEGACY-AC проверяется по применимым срезам владельцев. Принятые 4C3-D и SN-CORE сохраняют статус принятого storage core. Остальные integration и production gates требуют собственного evidence. В таблице «до кода freeze/legacy» относится к конкретному срезу.

| Gate | Prerequisites (AND, §5) | Выполнение | Готовность / следующее действие | Блокер / evidence owning-плана |
|---|---|---|---|---|
| 4C2-H | Внешние условия / критерии owning-плана | DONE | ПРИНЯТ | Принят мастером 2026-11-01 по архитектурному ревью. [Snapshot §8.13–8.14](./world-domain-patches-snapshots.md) |
| 4C2-O | 4C2-R, 4C2-H | DONE | ПРИНЯТ мастером 2026-11-02 | Изолированный operation/terminal/evidence scope принят; 108 PASS, typing 0/48 — исходное evidence, не приёмка 4C3. [Snapshot §8.14, актуальная приёмка](./world-domain-patches-snapshots.md) |
| 4C2-R | Внешние условия / критерии owning-плана | DONE | ПРИНЯТ | Принят мастером 2026-11-01 по архитектурному ревью. [Snapshot §8.13–8.14](./world-domain-patches-snapshots.md) |
| 4C3 | 4C2-O | A–D приняты | Storage core принят | Crash takeover вне scope. |
| 4C4 | 4C3 | Принят | SN-CORE принят | Snapshot §8.14. |
| 4D1 | SN-CORE | Port-scope принят | SQL+BLOB проверены в 4C3-D | Локальная проверка C1–C6 см. §0.2. |
| 4D2 | 4D1 | Частично | Assigned Q, player CAS, metadata builder и scoped append приняты | Snapshot/H3 и проверенные потребители §0.2 сохраняют локальные приёмки. Полная приёмка 4D2 из них не следует. |
| 4D3 | 4D2 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [Snapshot §8.3, §8.13–8.14](./world-domain-patches-snapshots.md) |
| 4E2 | 4D3 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [Snapshot §8.3, §8.13–8.14](./world-domain-patches-snapshots.md) |
| DT-A | Внешние условия / критерии owning-плана | РЕАЛИЗОВАН | ГОТОВ К АНАЛИЗУ | [A1–A3](dag-typing-1.md#L222) проверены. [Отдельная очистка](dag-legacy-inventory.md#L12) затронула M29, символы L02 и context_fields. LEGACY-AC OPEN. |
| DT-B1 | GEN-CUTOVER | НЕ УТОЧНЁН | BLOCKED | [Принять передачу от GEN](dag-typing-1.md#L223) после переключения. Проверить конкретные привязки production-нод, чтение и ссылки владельцев, единственный runtime. |
| DT-B2 | DT-B1 | ЧАСТИЧНО | BLOCKED | По [B2.1](dag-typing-1.md#L229) отдельно удалены L11 и L30, остаётся 31 из 33 модулей. До B1 доступна сверка потребителей L13/L14 и регистрации по [плану удаления](dag-legacy-removal.md#L11). Досрочная смена регистрации требует согласования. После B1 проверить удаление оставшихся каналов, импортов и побочных регистраций. |
| DT-B3 | DT-B2 | НЕ УТОЧНЁН | BLOCKED | [Общая проверка](dag-typing-1.md#L225) итогового кода, параллелизма, жизненного цикла, LLM и типизации после очистки. |
| G10-A | GEO-SPATIAL-CONTRACT | ЧАСТИЧНО; CUTOVER OPEN | GEO-I1 принят | EF-1 и joint приняты документально. I1 source records/validators реализованы: I1.9: 50 tests OK, Pyright 0/0 по отчёту; producer/full fine P2 join не приняты. [GEO](./geo-1-designed-water.md) |
| GEN-BAKE | GEN-CUTOVER | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [GEN-P0 / production gates](./gen-dag-1-post-geo-ws.md) |
| GEN-P0 | Инвентаризация callers, предложения владельцев | OPEN | Совместное проектирование | [GEN-DAG, 12.12](gen-dag-1-post-geo-ws.md), включая API, Planning и решение §4.1. |
| GEN-CONTRACTS | GEN-P0 | OPEN | По принятому срезу | Публичные методы, типы, ошибки, передача полей и ответственность классов. [Чтение bake](generator-public-bake-reads.md) и [подготовка поверхности](generator-public-surface-planning.md) применяются по потребителю. |
| GEN-CUTOVER | DT-A, GEO-ACCEPTED, GEN-CONTRACTS, GEN-PORTS | BLOCKED | §4.1 | Применимые bindings, GEN-ALIGN, полнота миграции callers и решение пользователя обязательны. Удаление прежних регистраций и B2 идут после переключения по [GEN-DAG](gen-dag-1-post-geo-ws.md). |
| GEN-PORTS | GEN-CONTRACTS, GEO-SOURCE-CONTRACT для GEO | OPEN | Изолированные bindings | Для каждого нужны принятый контракт, проверенный метод владельца, применимый runtime и отдельное разрешение. Весь комплект для переключения ещё не подтверждён. |
| GEO-SPATIAL-CONTRACT | SP-1 | ПРИНЯТ документально | Независимый producer/storage design | Явная отдельная приёмка GEO EF-1.14 / Spatial §14.14; не реализация/cutover. [GEO](./geo-1-designed-water.md) / [Spatial](./spatial-distribution-domain.md) |
| GEO-SOURCE-CONTRACT | Решение R1+G1 (2026-11-16), публичные CRUD/pipeline контракты GEO | НЕ УТОЧНЁН | OPEN | Черновик [GEO-1 DAG public contracts](./geo-1-dag-public-contracts.md): сервисы STUB, сигнатуры/POJO OPEN. DAG-first ревизия 2026-11-16 |
| GEO-ACCEPTED | Внешние условия / критерии owning-плана | НЕ УТОЧНЁН | BLOCKED | Полная приёмка GEO OPEN; G10-A не равен автоматически завершению GEO. [GEO Task11 / G10-A](./geo-1-designed-water.md) |
| PACK-ENTRY-CONTRACT | Внешние условия / критерии owning-плана | OPEN | Владелец, линейность входа и срок жизни READY_INACTIVE приняты 2026-11-09 | DAG вызывает линейный OpenPipeline World Pack; 4D3 обеспечивает транзакцию. V2 codec, CAS, ledger и holder handoff реализованы. Pack отвечает за неактивный кандидат до подтверждённой передачи владения или явного отказа DAG; Artifacts обеспечивает удержание. SP-P3W ждёт полной приёмки контракта и проверки вызова из DAG. [Контракт и граница готовности](../../docs/tz_world_pack_storage.md#публичная-операция-активации-world-pack-v2) |
| PH-0 | Внешние условия / критерии owning-плана | ПРИНЯТ: статический scope | Документальный PH-ARCH разрешён | Owning PH-ARCH P1 явно фиксирует приёмку PH-0 пользователем. Runtime guarantees не приняты. [PHYSICS PH-0/P1](./physics-spatial-dynamics.md) |
| PH-AGG | PH-ARCH | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Exact contracts и applicable legacy evidence OPEN; production-код не разрешён. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-AGG-RUNTIME | PH-AGG, PH-ORCH, PH-PUBLISH, SN-RUNTIME, SP-3S | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Будущий acceptance gate, не code step; runtime и concrete bindings OPEN. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-ARCH | PH-0 | PROPOSED / НА СОГЛАСОВАНИИ | REVIEW P2; код BLOCKED | P1.6 принимает направления; P2-T/O/B/C только предложения. Time external; units, kernels, material inputs, publication contracts OPEN. [PHYSICS P2](./physics-spatial-dynamics.md) |
| PH-GAMEPLAY-E2E | PH-LOCAL-RUNTIME, SP-R | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Будущий acceptance gate, не code step; runtime и concrete bindings OPEN. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-HANDOFF | PH-AGG, PH-LOCAL, PH-LOD | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Exact contracts и applicable legacy evidence OPEN; production-код не разрешён. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-LOCAL | PH-ARCH | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Exact contracts и applicable legacy evidence OPEN; production-код не разрешён. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-LOCAL-RUNTIME | PH-AGG-RUNTIME, PH-HANDOFF, PH-LOCAL, PH-LOD, PH-PUBLISH, SP-4R | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Будущий acceptance gate, не code step; runtime и concrete bindings OPEN. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-LOD | PH-ORCH | PARTIAL / deferred | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Exact contracts и applicable legacy evidence OPEN; production-код не разрешён. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-ORCH | DT-A, PH-0 | PARTIAL | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Exact contracts и applicable legacy evidence OPEN; production-код не разрешён. [PHYSICS §6](./physics-spatial-dynamics.md) |
| PH-PUBLISH | PH-ARCH, PH-ORCH | OPEN | ПРИЁМКА BLOCKED; дизайн по локальным constraints | Exact contracts и applicable legacy evidence OPEN; production-код не разрешён. [PHYSICS §6](./physics-spatial-dynamics.md) |
| SN-APPLY-HANDLER | 4E2 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [Snapshot §8.3, §8.13–8.14](./world-domain-patches-snapshots.md) |
| SN-B-2 | GEN-BAKE | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [Snapshot §8.3, §8.13–8.14](./world-domain-patches-snapshots.md) |
| SN-CORE | 4C4 | Принят | Storage core 4C2–4C4 | Snapshot §8.14. |
| SN-RUNTIME | SN-APPLY-HANDLER | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [Snapshot §8.3, §8.13–8.14](./world-domain-patches-snapshots.md) |
| SN-STAGE | 4E2 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [Snapshot §8.3, §8.13–8.14](./world-domain-patches-snapshots.md) |
| SP-0 | Внешние условия / критерии owning-плана | DONE | ГОТОВ: переход к архитектурному SP-1 | Явная приёмка пользователя 2026-11-01; принят статический аудит §0.1–0.14 с доработками SP0-REV-1/2 (§0.15). Глобальный LEGACY-AC последующего cutover OPEN, runtime/code permission не выдано. [SPATIAL SP-0, §0.15](./spatial-distribution-domain.md) |
| SP-1 | SP-0 | ПРИНЯТ документально | SP-P0/SP-M design по своим gates | Scope §14.12, явная приёмка §14.14; реализация открытых read-контрактов принята отдельно в SP-1C. [SPATIAL](./spatial-distribution-domain.md) |
| SP-1C | SP-1 | ПРИНЯТ | §15.82 | Общие типы и Protocol, первый доменный reader — SP-3. |
| SP-3 | SP-P3, SP-1C, SP-H | НЕ УТОЧНЁН | BLOCKED | Открыты SP-H и SP-P3; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-3S | SN-RUNTIME, SP-3 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-4 | SP-M, SP-3 | НЕ РЕАЛИЗОВАН | BLOCKED на executable SP-3 и code gate | SP-M принят; нужны prepared source/readers, lifetime, bounded batch budget и caller/error evidence. |
| SP-4R | SP-3S, SP-4 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-H | G10-A | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-M | SP-1 | ПРИНЯТ ДОКУМЕНТАЛЬНО | SP-R0 design доступен; SP-4 code не разрешён | §§16.9–16.16: G1/context/result/protected-domain boundary; implementation evidence OPEN. |
| SP-P0 | SP-1, GEO-SPATIAL-CONTRACT | DESIGN ПРИНЯТ | SP-P1 preflight доступен; код требует отдельного разрешения | §§15.17–15.19: 33/38 types, narrow diagnostic admission; parser/cold/retention evidence впереди. |
| SP-P1 | SP-P0 | A…D приняты | §§15.61–62 | Удаление V1 отдельно по §15.73. |
| SP-P2 | SP-P2R, SP-P2W | НЕ УТОЧНЁН | BLOCKED | SP-P2R принят; для milestone требуется приёмка SP-P2W. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-P2R | SP-P1 | A/B приняты | §§15.65–68 | Чтение immutable BLOB под guard. |
| SP-P2W | SP-P1, SN-STAGE | Частично | [§15.105 от 12.12](spatial-distribution-domain.md) | F6 принят в проверенной границе. Ждёт авторизованного staging и completion с сохранением кандидата и replay. |
| SP-P3 | SP-P3W | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-P3I | SP-H, SP-P0, SP-P1 | НЕ УТОЧНЁН | BLOCKED | SP-P0 и SP-P1 приняты; требуется SP-H (G10-A). [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-P3W | SP-P3I, SP-P2, SP-H, PACK-ENTRY-CONTRACT | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-R | SP-R1, SP-R2, SP-3S | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-R0 | SP-1, SP-M | OPEN | DESIGN ДОСТУПЕН | Локальные документальные prerequisites приняты; co-freeze domain reads/GEN consumers ещё требуется для приёмки. |
| SP-R1 | SP-3S, SP-R0 | НЕ УТОЧНЁН | BLOCKED | Prerequisites не приняты; до кода freeze/legacy. [SPATIAL §8, §11](./spatial-distribution-domain.md) |
| SP-R2 | SP-R1, GEN-CONTRACTS, SN-RUNTIME | НЕ УТОЧНЁН | BLOCKED | SP-R1, contracts/runtime и выбор §4.1 OPEN; совместная активация либо позднее расширение, не два runtime. [SPATIAL §8, §11](./spatial-distribution-domain.md) |


**Актуализация 2026-11-06:** 4C3-D и SN-CORE приняты пользователем 2026-11-04; 4D2 продолжается. Assigned Q, player CAS и metadata builder со scoped append приняты в своём объёме. Это не закрывает SN-STAGE, SN-RUNTIME или применимые handlers. Историческое «4D2 НЕ НАЧАТ» от 2 ноября не задаёт текущую очередь.

**Порядок работы:** актуальная очередь — §12; сортировка ID не задаёт очередь. Принятые P0/M разрешают независимый design по своим gates. Production остаётся за конкретными gates §5.

**Вне основного реестра рёбер:** GEO Task11 — частичная приёмка I11.3 от 24.11 (§1); PHYSICS PH-AGG/PH-LOCAL и SP-H2 river-volume — архитектурные контракты OPEN, code readiness не подтверждена; Q01/Q07 — решение OPEN, анализ допустим. Это не новые prerequisites ocean/lake ветки.

**Обновление:** сначала owner фиксирует статус, дату и evidence у себя; затем обновляются эта строка, readiness и blockers downstream. Перед запуском повторно проверить исходный план/изменения кода. «В РАБОТЕ» ставится только по подтверждённому старту; «ГОТОВ» не выводится из отсутствия входов; DONE требует явной приёмки. При расхождении источник — owning-план, статус карты временно НЕ УТОЧНЁН. Проверка покрытия: каждый ID §5 представлен ровно одной строкой; условные prerequisites §4.1 проверяются отдельно.

### 5.3. Обязательные входы Source Capture на 2026-12-22

Обозначения TX в §0.3 группируют доказательства для G0, SC соответствует нумерации [Source §E](source-capture-dag-contracts.md#e-порядок-уточнения-и-критерии-закрытия). Это зависимости приёмки этапов. Они не назначают классы, NodeId или отдельные поставки. Входы одного этапа нужны совместно.

| Producer gate | Consumer gate |
|---|---|
| TX-ENGINE | SC-G0 |
| TX-VALUES | SC-G0 |
| TX-K | SC-G0 |
| TX-PUBLICATION | SC-G0 |
| TX-ARTIFACTS | SC-G0 |
| TX-SOURCE | SC-G0 |
| SC-G0 | SC-G4 |
| SC-G1 | SC-G4 |
| SC-G2 | SC-G4 |
| SC-G3 | SC-G4 |
| SC-G4 | SC-G5 |

| Участок | Основание и статус | Что ещё требуется для приёмки |
|---|---|---|
| TX-ENGINE | [Первый срез](codex://threads/01a28a26-ae79-78e3-a1da-8284de6fcbfa) PASS 19.12. [Адреса вызовов](../../backend/app/dataModel/engine/dag/identity.py#L50) локально проверены 21.12. [RT-01–03](../../docs/tz_dag_duplication_technical_debt.md#rt-01) локальный PASS 22.12, независимая проверка OPEN. | По [Engine §5](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации) доказать исполнение B, владение A, lease, изоляцию, отмену и восстановление с резервом вызовов. При проверке старых checkpoint учесть [различие NodeId и PlanInstanceId для /](../../backend/tests/dag_typing/invocations/test_invocation_identity.py). |
| TX-VALUES | [01–02](dag-engine-value-preservation.md#план-исправления-tx-values) PASS в памяти. [Вариант А для 18/03](dag-transactional-python-node.md#6-состав-call-при-восстановлении) ACCEPTED, реализация прошла часть проверок (§5.3 ниже). | FAIL на [проекции RegistryKey](../../backend/app/application/engine/runtime/invocations/valueProjection.py#L101). OPEN замечания к восстановлению и ответственности классов, [атомарное хранение свидетельств вместе с checkpoint, версия и привязка конечного ответа, восстановление и повторная выдача через stop_intent](dag-engine-value-preservation.md#4-порядок-поставки-и-приёмки). |
| TX-K | [Направление №8](publication-operation-exclusivity.md#5-карта-влияния-по-владельцам) ACCEPTED. [Локальный PASS 20.12](codex://threads/01a293a7-82e6-7001-bbfe-1285861224f3) охватывает виды операций, проверки заголовка и [потерю привязки после claim](../../backend/tests/snapshotCore/storage/publication/test_journal_kinds.py#L152). [Пробы конкуренции](codex://threads/01a28a27-087b-7451-abcb-070204f11004) выполнены на модели. | Запись Capture блокируют ограничения [вида операции](../../backend/app/db/migrations/0001_initial.sql#L1529) и [исхода](../../backend/app/db/migrations/0001_initial.sql#L1560). OPEN совместимость БД и клиентов, резерв K для всех путей вставки, гонки и передача A → A2. [OperationBindingMismatch](../../backend/app/dataModel/publication/operationBindingMismatch.py#L17) требует отпечаток запроса. |
| TX-PUBLICATION | [Snapshot через Publication](publication-source-capture-transaction.md#отпечатки-операции-capture). Проекция запроса ACCEPTED. [Модель исходов от 18.12](codex://threads/01a28a27-27b8-7680-90be-8d1aee7646e2) проверена локально. | [SqliteOperationStore](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L159) пока отклоняет проверку terminal Capture. OPEN проверка результата и ошибок, кодек terminal, последний CAS, permit_commit, сохранение ACK, физический выход и чтение после барьера по [проверкам Publication](publication-source-capture-transaction.md#проверки-publication). |
| TX-ARTIFACTS | [Допуск B](artifacts-public-staging-dag.md#допуск-исходного-набора-g0) и [групповой контракт](artifacts-public-staging-dag.md#групповой-контракт-чтения-g0) приняты в указанном объёме. ACTUAL — [read_verified](../../backend/app/application/artifacts/read/groupRead.py#L80) проверяет форму, форматы и лимиты. [Повторное ревью 20.12](codex://threads/01a293a7-6e93-7fd1-8d57-2219eef06782) FAIL. | Даже при успешной предварительной проверке возвращается [NOT_AUTHORIZED](../../backend/app/application/artifacts/read/groupRead.py#L117). Нужны доверенная привязка вызова, реальное чтение, проверка отказов и [защита в A](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0). [seal](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L201) должен отличать приобретённый W1 от подменившего его W2. |
| TX-SOURCE | [C2](source-capture-dag-contracts.md#c2-source), [ошибки Source](source-core-error-contract.md), [передача через DAG](dag-multidomain-patch-publication-draft.md#управление-подготовкой-до-попытки-a) и [форматы первого примера](source-capture-dag-contracts.md#физические-форматы-первого-примера-g0) приняты в своих границах. Реализована [локальная подготовка](../../backend/app/application/worldData/sourceVersioning/capture/preparation.py#L97). Повторное ревью FAIL. | Исправить проверки PRESENT и RegistryKey. [Локальная проверка форматов](../../backend/tests/sourceVersioning/test_capture_preparation.py#L130) не закрывает физическую регистрацию. OPEN согласованное наблюдение, NEW и точный REPLAY в A, append, неизменность witness до commit и диагностики после restore. |
| SC-G0 | Все шесть входов TX | OPEN. Совместная проверка §0.3 на готовых входах, точные границы C1–C3, совместимость и независимая сверка перед решением пользователя. |
| SC-G1 | [Инвентаризация G1, 19.12](codex://threads/01a28e64-4f0f-7781-9910-0bf6d2dff756). Есть [SourceCapture](../../backend/app/dataModel/sourceVersioning/sourceCapture.py) и [SourceCaptureWitness](../../backend/app/dataModel/sourceVersioning/sourceCaptureWitness.py). | OPEN. Проследить выдачу capture_uid и привязку мира, источник исторических версий и полную опись B до чтения, включая случай одного Rw. Проверить невыбранный mapping, подмену мира и конфликтующие дубликаты. |
| SC-G2 | [Инвентаризация G2, 19.12](codex://threads/01a28e64-6f3b-75a0-9e11-fb735f418e88). Есть [OperationLeaseRef и StagingReservation](../../backend/app/dataModel/artifacts/lifecycle/lease.py), [типы удержаний](../../backend/app/dataModel/artifacts/lifecycle/holders.py) и [open_operation](../../backend/app/db/repositories/sqlite/artifacts/leaseStore.py#L44). | OPEN. Проследить выдачу и завершение защиты, передачу и освобождение удержаний при GC, отказе, отмене, unknown и replay. Проверить совместимость с read_verified из G0. Одна L не удостоверяет доступ конкретного вызова. |
| SC-G3 | [Инвентаризация G3, 19.12](codex://threads/01a28e64-822e-7cb0-a65d-82411a60a71e). Есть [SourceCaptureRef](../../backend/app/dataModel/sourceVersioning/sourceCaptureRef.py), [SourceProofReadInput](../../backend/app/dataModel/sourceVersioning/sourceProofInput.py#L29) и [SourceFailure](../../backend/app/dataModel/sourceVersioning/sourceErrors.py#L75). | OPEN. После повторного открытия БД подтвердить собственное согласованное чтение Source, однократную проверку Rw и полноту Rc/Rb. Различить неполный вход, отсутствие финализации, удаление и повреждение. При ошибке закрытия снимка исключить успех. |
| SC-G4 | SC-G0, SC-G1, SC-G2, SC-G3 | OPEN. Свести на полном примере каждый метод, типы и ошибки, передачу полей, вложенные вызовы, регистрацию, бюджеты, восстановление и тесты. Повторить сквозную проверку на реальном входе. |
| SC-G5 | SC-G4 | OPEN. Независимое ревью сводного плана и ТЗ, решение пользователя по порядку, CALL, restore и One/All. Для реализации требуется отдельное поручение. |

#### Engine · что осталось после проверок 22.12

**Жизненный цикл.** [Координатор](codex://threads/01a2933a-686c-7d61-bec4-65f2f5329f03) сообщил о локальном PASS после согласования инвалидации каталога и графа вызовов, передачи продления lease одному владельцу и проверки полномочий после записи checkpoint. Владение сохраняется до завершения очистки и публикации. При повторной подготовке сохраняются принятый ввод, квитанция и история CALL. Изменившийся запрос должен дать `RestoreFailure`. [RT-01–03](../../docs/tz_dag_duplication_technical_debt.md#rt-01) остаются OPEN до независимого ревью.

| Проверка координатора | До | После |
|---|---|---|
| [Восстановление результатов](../../backend/tests/dag_typing/invocations/test_resume_reuse.py) | 54/96 | 96/96 |
| [Владение и отмена](../../backend/tests/dag_typing/invocations/test_execution_lease.py) | 24/40 | 40/40 |
| [Возобновление после ввода](../../backend/tests/dag_typing/invocations/test_input_lifecycle.py) | 24/36 | 36/36 |
| [Смена владельца](../../backend/tests/dag_typing/invocations/test_checkpoint_takeover.py) | 70/80 | 80/80 |
| Всего сценариев | 172/252 | 252/252 |

**Состав CALL.** [Вариант А](dag-transactional-python-node.md#6-состав-call-при-восстановлении) и [совместимость](dag-invocations-bake-admission.md#L65) приняты. [PASS плана](codex://threads/01a29db5-e607-7950-83a0-20536d498e60) относится к готовности §§6.1–6.2 к реализации. ACTUAL — [обычные версии 5–7 и прежние 2–4](../../backend/app/application/engine/contracts/invocation/executionStore.py#L33), [общая проверка состава](../../backend/app/dataModel/engine/dag/invocations/callBinding.py#L100). Сверить оба режима, совместимые старые состояния и отказ до claim без изменения строки при отсутствии исходного состава ожидаемой группы. Это отдельная работа от RT-01–03 и хранения ProtectedValues.

| Свидетельство | Граница результата и следующая проверка |
|---|---|
| [Функциональное ревью 18/03](codex://threads/01a29db5-ba77-78b1-a329-1c2dd31e9879) и [архитектурное ревью](codex://threads/01a29db5-d231-7be0-8509-08d5a4ff5a77) | Потеря третьего ребёнка теперь обнаруживается. Для №03 исходная проверка неполного RETURN получила PASS, архитектурный критерий остаётся OPEN. Для №18 полная проверка FAIL. Исключить запись из будущего прохода, подмену состава при [конфликте revision](../../backend/app/application/engine/runtime/invocations/ownedExecution.py#L64), обход проверки при захвате и изменение RUNNING до проверки. Сверить владельцев по [§6.2](dag-transactional-python-node.md#L676). |
| [Реестр 2C](../../docs/tz_dag_contract_technical_debt.md#итоги-последнего-ревью-tx-values) и [повторное ревью ответственности](codex://threads/01a29de9-f512-7af0-b026-79fda3bed661) | В реестре SRP-07–11 открыты. Позднее ревью дало PASS для 07 и 11, FAIL для 08–10. После изменений RT перепроверить `skip_on_replan=False` на новом проходе, сохранность квитанции при повторном чтении `WaitSpec.wait_id`, неизменность каталога при отказе последней публикации и ответственность InvocationCoordinator. Функциональные записи закрывать по отдельным воспроизведениям, пары 03/18 и 14/22 учитывать по одному разу. |

**Проверка исправлений.** По [правилу Engine](../rules/engine-lifecycle-tests.mdc) сначала воспроизвести дефект тестом. Для каждого применимого пути указать владельца, метод записи и источник данных. Пройти `run`, `resume`, `resume_input`, `accept_input → resume` и `run_invocation`. Проверить прерывания до и после checkpoint, публикации, отмены и очистки, а также при ожидании. Различать падение процесса и отмену. Где допускается восстановление, поднять новый Engine. С конкурирующим исполнителем проверить owner, fence, lease, revision, эффекты и итоговую запись в [памяти и SQLite с двумя соединениями](../../backend/tests/dag_typing/invocations/lifecycle_stores.py). Отметить непроверенные комбинации. Внутри открытой A сохраняется исключение §0.3.

#### Что блокирует совместную проверку подготовки G0

[Повторное ревью Artifacts и Source от 20.12](codex://threads/01a293a7-6e93-7fd1-8d57-2219eef06782) выявило три P1 и пять групп P2. [Координатор](codex://threads/01a2933a-686c-7d61-bec4-65f2f5329f03) воспроизвёл все три P1. Для повторной проверки нужны следующие результаты.

| Граница | Ожидаемое поведение |
|---|---|
| [Source, проверка PRESENT](../../backend/app/application/worldData/sourceVersioning/capture/preparation.py#L52) | Наблюдение без подтверждённых identity и content не позволяет получить REPLAY и обойти проверку ревизий. |
| [Source, текущие версии](../../backend/app/application/worldData/sourceVersioning/capture/revisionObservation.py#L83) | Подмена сравнения в подклассе RegistryKey не позволяет принять чужой дескриптор. |
| [Artifacts, импорт модели](../../backend/app/dataModel/artifacts/read/groupRead.py#L11) | Модель проходит [тест границ слоёв](../../backend/tests/snapshotCore/contracts/test_models.py#L393). Сейчас его нарушает импорт content_digest из app.encoding. |
| Пять групп P2 | Проверить сериализацию некорректного Unicode, одинаковые требования к ключам реестра и ArtifactRef, использование результата повторной валидации наблюдения, допустимость причин и адресов ошибок, полноту независимых диагностик. |

**Отдельный стык TX-VALUES и Artifacts.** При проверках 21 и 22.12 проекция [тестового ArtifactGroupReadInput](../../backend/tests/snapshotCore/storage/artifacts/test_group_read.py) с [RegistryKey](../../backend/app/dataModel/registryKey.py#L21) завершилась `ValueError: undeclared protected field variant`. Для закрытия проверить сохранность исходного типа, результата и ошибок на реальном CALL/RETURN и после restore. Исправление проверки дескриптора в Source само по себе этот перенос не подтверждает.

**Решение пользователя OPEN.** [Координатор](codex://threads/01a2933a-686c-7d61-bec4-65f2f5329f03) подтвердил семантику конфликта двух дескрипторов и отклонил расширение общего ArtifactInputError. Для корректной формы и смешанного отказа предложено сохранить оба дескриптора и их индексы в рамках [ошибок группового чтения](../../backend/app/dataModel/artifacts/read/readErrors.py). Конкретное представление остаётся PROPOSED. При конфликте обязательна остановка до чтения тел.

#### Как использовать инвентаризацию POJO G1–G3

Отчёты от 19.12 в таблице выше фиксируют существующие типы, владельцев и места использования. Сопоставлять их с последующими реализациями [группового входа и результата](../../backend/app/dataModel/artifacts/read/groupRead.py), [подготовки и ошибки Source](../../backend/app/dataModel/sourceVersioning/capture/preparation.py) и [наблюдения Source](../../backend/app/application/worldData/sourceVersioning/capture/revisionObservation.py#L32). Перед предложением контракта проверить поля, назначение, ошибки полей и логики, производителей и потребителей по [критерию POJO](../rules/dag-generator-interface.mdc#обязательная-приёмка-плана-любого-домена). Отсутствие подтверждённого производителя или права доступа не обосновывает копирование модели.

## 6. Практический приоритет (не подмена hard gates)

Для назначения текущих работ использовать §12. Этот раздел задаёт общий порядок веток.

1. **P0 — совместная архитектура / GEO-SPATIAL-CONTRACT:** GEO canonical source semantics, Task11 coarse/fine coordinate+revision, выбор compact representation/cost-quality; SPATIAL contract/reuse/layout review. **До кода:** все нужные POJO/enum/target paths согласованы в owning plans.
2. **P0-S — Snapshot.** Сохранять порядок §1.1 и границы локальной приёмки §0.2. Влияние общего журнала на обычные пути проверяется по TX-K (§5.3). Отдельно подтверждаются SN-STAGE и SN-RUNTIME у соответствующих потребителей.
3. **P1 — GEO-1 G10-A:** закончить единственный native final producer и его production acceptance, без самостоятельного compact Pack writer и без изменения engine DAG ради обхода.
4. **P2 — водный SPATIAL:** принять storage-root/transport и Hydrology-owned bounded reader + base L2 `SP-P*`, `SP-3`, `SP-4`. `SP-P2R` и `SP-P3I` допускают независимую работу по локальным gates; публикация ждёт `SN-STAGE`, `SP-P2` и `SP-P3I`.
5. **P3 — GEN-DAG-1:** concrete ноды/единый production cutover, когда GEO и необходимые `SN-RUNTIME`/Patch gates реально приняты; GEN architecture/inventory допустим заранее. **Полное Snapshot DONE не prerequisite.**
6. **P4 — runtime water gameplay (приоритет, не порядок после GEN cutover; см. §4.1):** SP-3S/R1, GEN-DAG water binding SP-R2, SP-R E2E и, отдельно, SP-4R для runtime L2.
7. **PX — самостоятельная Physics-ветка (§4.2):** PH-0 → PH-ARCH/PH-ORCH; PH-AGG/PH-LOCAL/PH-LOD/PH-HANDOFF/PH-PUBLISH могут проходить свои architecture gates без ожидания GEO/GEN production. Позднее water-first `PH-AGG-RUNTIME` получает pinned read+accepted apply, а `PH-LOCAL-RUNTIME` — L2+handoff; реальная активация заблокирована до exact Physics-node/Hydrology binding. Другие media/processes — отдельные расширения. Gas/Geology/Air также самостоятельны.

**Внешний критический путь Snapshot:** storage core 4C2–4C4 принят. Runtime apply и применимые handlers завершаются по порядку 4D2 → 4D3 → 4E2. Эту ветку можно вести параллельно GEO/SPATIAL до конкретных точек передачи результатов. Текущие задания — §12.

## 7. Поддержание графа, обратные ссылки и приёмка

**Точная карта документации** (только Markdown, без создания кода):

| Файл | Изменение |
|---|---|
| `.cursor/plans/world-generation-plan-dependency-graph.md` | Этот навигационный план, диаграммы, gate-таблица, статус и negative cases. |
| `.cursor/rules/dag-generator-interface.mdc` | Сверка lifecycle с Snapshot ТЗ: legacy пути отдельно от target Pack/Snapshot, атомарный доменный вызов сохранён. |
| `.cursor/plans/geo-1-designed-water.md` | Обратная ссылка в начале; доменные POJO и G10-A остаются нормативными здесь. |
| `.cursor/plans/spatial-distribution-domain.md` | Обратная ссылка в начале; generic read, Pack, materialization и SP-R принадлежат этому плану. |
| `.cursor/plans/gen-dag-1-post-geo-ws.md` | Обратная ссылка в начале; exact concrete node Input/Output и cutover остаются здесь. |
| `.cursor/plans/generator-public-bake-reads.md` | Обратная ссылка; domain/Pack read-контракты и пооперационные R1–R5 остаются у generator/Pack owner, не у DAG. |
| `.cursor/plans/generator-public-surface-planning.md` | Обратная ссылка; public surface preparation pipeline и его §7 gates остаются у surface-planning owner. |
| `.cursor/plans/dag-typing-1.md` | Обратная ссылка в начале; A/B-граф подтверждает отсутствие цикла. |
| `.cursor/plans/world-domain-patches-snapshots.md` | Обратная ссылка в начале; Snapshot runtime gates не выдаются за DONE. |
| `.cursor/plans/physics-spatial-dynamics.md` | Обратная ссылка в начале; PHYSICS по-прежнему не блокирует base water. |
| `.cursor/plans/lod-simulation-handoff.md` | Собственный LOD-архитектурный план, обратная ссылка на граф; owning generic policy/handoff, без захвата numerical Physics. |

**Правило обновления:** owner конкретного плана меняет свой статус/контракт первым; затем проверяется и, при необходимости, уточняется эта карта. Запрещено объявлять внешний gate завершённым только по формулировке здесь. Внедрение нового класса/POJO/enum требует file/layout/import map и отдельной приёмки по [code-gates.mdc](../rules/code-gates.mdc) и [folder-composition.mdc](../rules/folder-composition.mdc).

**Критерии приёмки GRAPH-AC:**

- [ ] LEGACY-AC: для каждого показанного перехода проверен реестр owning-плана с явными ссылками на legacy-классы/методы и callers, target заменами, cutover/disposition gates и актуальным evidence по [legacy-folder.mdc](../rules/legacy-folder.mdc). Без такого evidence карта не принимается.

- [ ] Все owning-планы из §1, включая GEN-BAKE-READ, GEN-SURFACE-PLAN и LOD-SIM-1, содержат обратную ссылку; прямые ссылки из графа ведут в существующие файлы.
- [ ] Каждое **hard** ребро §5 указано с producer gate, consumer gate и owning plan; проверка топологического порядка не выявляет циклов.
- [ ] Отсутствуют ложные `SPATIAL DONE → GEO`, `GEN-DAG DONE → GEO`, `DAG-TYPING B → GEN-DAG`, `PHYSICS → base water`, `SP-A/air → water` и `WS-4 → anything`.
- [ ] Stage A DAG-TYPING и stage B разделены; GEO final и SPATIAL root/read разделены; Pack pregame CAS и runtime Snapshot apply разделены; SP-4 и SP-4R разделены.
- [ ] GEN-DAG owns concrete node I/O; GEN-BAKE-READ и GEN-SURFACE-PLAN — свои публичные read/prepare contracts и implementations; Hydrology owns water facts/read/index; SPATIAL owns generic contract/projection boundary; World Pack/Snapshot владеют публикацией и применением. Для каждого применимого GEN consumer проверены отдельно contract acceptance и executable port/handler (Q13), без полного upstream-plan DONE.
- [ ] Все OPEN/blocked statuses соответствуют owning plans; **план не разрешает код** и не закрывает отсутствие exact POJO/enum/file freeze.
- [ ] Проверка Markdown/Mermaid/ссылок и фактического наличия обратных ссылок прошла после публикации.
- [ ] SN-CORE, SN-STAGE, SN-RUNTIME и SN-B-2 различены; отсутствует ложное ребро «весь Snapshot DONE → GEN-DAG», а также неразрешённый параллелизм 4D2/4D3.
- [ ] У каждого разрешённого параллельного набора §8 указаны локальные стартовые gates, точка схождения и запрет до приёмки prerequisite.

**Открытые вопросы, не закрываемые этой картой:** GEO Task11 coordinate/snapshot + compact membership/cost; SPATIAL SP-0/1/P0 точные POJO/format/paths; staged Pack publication port и runtime Snapshot apply; GEN-DAG concrete node bindings/cutover; SP-R0/R1 owner gameplay composition. Все решения принимаются в owning plans.


### 7.1. Вопросы независимого архитектурного ревью (разбор v3, 2026-11-01)

Это **реестр вопросов для owning-планов**, а не самостоятельный норматив новых API, POJO/enum, implementation tasks или дополнительных глобальных блокировок. Если вопрос касается конкретного consumer, его gate фиксируется только после решения владельца. До этого не выдавать наличие стрелки, зелёные isolated tests или готовность общего порта за принятую интеграцию.

| ID / приоритет | Открытый вопрос и основание | Владелец решения и критерий закрытия |
|---|---|---|
| **GRAPH-Q01 / P1 — Source Versioning** | Какие именно consumer gates требуют source-revision-set binding, отсутствующего в §5? [World Source Versioning](./world-source-versioning.md) всё ещё DESIGN; [Snapshot §6/§8](./world-domain-patches-snapshots.md) предусматривает отдельный шаг 5 после source-versioning steps 2–3. `SN-CORE` (4C2–4C4) разрешён независимо, но его готовность не доказывает pinning/capture/retention для source-aware read. | **World Source Versioning + Snapshot:** предъявить точный accepted source binding и список затронутых downstream gates (GEN/read/SP-3S/SP-R только если действительно потребляют такой binding); затем добавить направленные условные рёбра в §5/§8. Не блокировать этим Snapshot Core или неизменённый base-Pack read без обоснования. **OPEN**. |
| **GRAPH-Q02 / P1 — SP-R0 co-freeze** | Достаточно ли `SP-1 + SP-M` лишь для старта SP-R0, а для **приёмки** нужны ещё согласованные domain-owned scene/read ports и GEN-DAG consumer contracts? SPATIAL §8 требует их, тогда как §5 содержит только локальные рёбра. | **SPATIAL SP-R0 + Domain Patches/GEN-DAG GEN-P0:** явно разделить design-start и contract-accepted, утвердить owner композиции, typed Input/Output/error/revision/file map и совместный handoff. Не создавать цикл `SP-R0 ↔ GEN-P0` или преждевременный GEN production gate. **Уточнение внесено:** design-start и contract acceptance разделены в SPATIAL и §5; exact co-freeze OPEN. |
| **GRAPH-Q03 / P2 — SP-P3W entrypoint** | Чем подтверждается принятый DAG/World Pack publication/bake **контракт** для SP-P3W, помимо `SP-P3I + SP-P2 + SP-H`? SPATIAL §8 требует binding к принятому entrypoint, а Snapshot §7.2 оставляет production bake за DAG. | **SPATIAL + GEN-DAG/World Pack/Snapshot owners:** определить contract-level gate для isolated Pack-root publication proof и явно отделить его от позднего `GEN-BAKE` production E2E. Не вводить обходной legacy production publisher или зависимость от всего GEN cutover без доказательства. **Уточнение внесено:** PACK-ENTRY-CONTRACT добавлен в SPATIAL/§3/§5/§8; exact контракт OPEN. |
| **GRAPH-Q04 / P1 — river volume SP-H2** | Где отдельная ветка для речного `z_water(x,y)`? SPATIAL §4/SP-H2 отмечает, что `RIVER_BED`/UID ещё не доказывают поверхность водной толщи; общий `SP-3`/`SP-R` для ocean/lake нельзя считать river-volume acceptance. | **GEO-1/Hydrology + SPATIAL:** принять профиль/семантику и отдельный river-volume reader/E2E gate либо явно отложить их. Не делать SP-H2 prerequisite для ocean/lake base read и water-only gameplay E2E. **Scope уточнён:** river activation явно отложена в SPATIAL и §5.1; SP-H2 OPEN. |
| **GRAPH-Q05 / P2 — SN-APPLY-HANDLER** | Что означает `SN-APPLY-HANDLER` в §5: доменный apply SectionHandler или также Hydrology read overlay из `SP-3S`? Второе создало бы скрытую зависимость `SN-RUNTIME → SP-3S → SN-RUNTIME`. | **Snapshot + Hydrology/SPATIAL:** назвать/определить alias как accepted apply-handler/commit operation; `SP-3S` оставить отдельным Snapshot-aware **reader** после SN-RUNTIME. При необходимости отдельно перечислить domain apply и read-overlay acceptance, без нового storage/SoT. **Исправлено:** apply-handler отделён от reader в Snapshot и §1/§4/§5; read overlay не входит в SN-RUNTIME. |
| **GRAPH-Q06 / P2 — diagram parity** | Почему Mermaid §4 ещё содержит `GEO G10-A → GEN` и прямое `GEN → SN-B-2`, тогда как нормативный §5 требует `GEO-ACCEPTED → GEN-CUTOVER → GEN-BAKE → SN-B-2`? | **WORLD-PLAN-GRAPH-1:** синхронизировать обе диаграммы с §5 и условием SP-R2 из §4.1, затем повторить проверку рёбер/циклов и Markdown/Mermaid. До этого не использовать диаграмму как самостоятельное разрешение gate. **Исправлено:** Mermaid использует GEO-ACCEPTED, GEN-PORTS и GEN-BAKE; условие SP-R2 сохранено в §4.1. |
| **GRAPH-Q07 / P1 — water в едином cutover** | Доказуем ли вариант позднего SP-R2 без потери обязательных water facts для активных scene consumers? §4.1 и [GEN-DAG GEN-P0](./gen-dag-1-post-geo-ws.md) уже оставляют выбор OPEN; один запрет legacy SQL/L0 fallback сам по себе не доказывает корректный media-only scene read. | **GEN-DAG GEN-P0 + SPATIAL SP-R0/R1:** по inventory node IDs/callers выбрать water внутри первого атомарного switch или обосновать позднее расширение с cold-Pack ocean, accepted Snapshot и typed missing/unsupported behaviour. До решения production cutover BLOCKED; второго параллельного runtime нет. **OPEN**. |
| **GRAPH-Q08 / P3 — status evidence** | В DAG-TYPING-1 вводный текст атомарного порядка ещё говорит, что после A2.1 следующие шаги не начинались, тогда как execution evidence и таблица помечают A2.2–A3.6 DONE; граф использует A1–A3 implemented/verified. | **DAG-TYPING-1 owner:** актуализировать вводный статус по evidence owning-плана, затем сверить §1/§5 этой карты. Не менять фактический статус A/B на основании одного редакционного исправления. **Исправлено:** вводный статус атомарного порядка DAG-TYPING синхронизирован с evidence; B не закрыт. |
| **GRAPH-Q09 / P2 — provenance приёмки SP-R0** | В v3 отдельный SCENE-READ-FREEZE был одновременно результатом работы SP-R0 и входным gate SP-R0, создавая неоднозначность стадий. | **Исправлено в v4:** отдельная вершина и ребро удалены. SP-1 + SP-M разрешают проектирование; SPATIAL фиксирует evidence совместного согласования domain owners и GEN-P0 owner как критерий приёмки SP-R0. Принятый пакет передаётся в SP-R1 и соответствующие concrete bindings GEN-P0, без ожидания полного GEN-P0/cutover. Owning SPATIAL/GEN-P0 и §4/§5/§8 синхронизированы; exact contracts и приёмка SP-R0 остаются OPEN. |
| **GRAPH-Q10 / P1 — Physics node & runtime activation** | Какой concrete Physics DAG-node contract (typed Input/Output, read provenance, FAR/MEDIUM/NEAR settings, publication, retries) принят в GEN-P0, включая **bounded Grade-read только NEAR и ноль прямых/косвенных Grade-access в FAR/MEDIUM**, и включена ли Physics в первый switch или позже? Общий DT-A и готовый `PH-ORCH` ещё не доказывают production binding. Какой Hydrology change contract принимает water effects с CAS/idempotency? | **PHYSICS PH-ORCH/PH-PUBLISH + GEN-DAG GEN-P0 + Hydrology/Snapshot:** утвердить точный node inventory/consumer binding, domain-owned water effects и evidence Snapshot commit/read, выбрать один activation вариант. Затем дать именованные gate IDs/рёбра и повторить GRAPH-AC. Пока `PH-AGG-RUNTIME`/`PH-LOCAL-RUNTIME` BLOCKED; не блокировать GEO G10-A, water Pack, GEN initial switch или SP-R. **OPEN**. |
| **GRAPH-Q11 / P1 — GEN-DAG normative sync** | После GEN-NODE-JOINT-REVIEW в старых ТЗ/правилах остались конкурирующие target-списки нод, принудительная миграция 15 error POJO и старый runtime/patch flow; особенно `project-context.mdc` применяется всегда. | **GEN-DAG-1: [GEN-ALIGN-01…05](./gen-dag-1-post-geo-ws.md), DAG-TYPING-1: DT-GEN-ALIGN-01.** Owning authors согласуют исправления в `docs/tz_world_generation_dag.md`, `docs/tz_engine_node_context.md`, `docs/tz_engine_flow.md`, `.cursor/rules/engine-nodes.mdc`, `.cursor/rules/project-context.mdc`. Проверить, что old-ID inventory не является target, все concrete I/O/E принадлежат GEN, нет второго production/runtime flow. **OPEN**; GEN-P0 можно проектировать, но GEN-CONTRACTS нельзя принять до sync. |
| **GRAPH-Q12 / P2 — GEN-P0 в матрице и GRAPH-AC v6.5** | §8 сейчас говорит преимущественно о read-only inventory/mapping, хотя GEN-P0 уже разрешает совместно рисовать новый TO-BE Mermaid-граф; документальные checks §7.2 имеют старое evidence v5/v6.4, без отдельной приёмки v6.5. | **WORLD-PLAN-GRAPH-1:** явно внести совместный GEN-P0 document design в §8 с неизменными code/cutover gates, затем повторить edge/topology/status/link/backlink/Mermaid/legacy проверку и записать v6.5+ evidence. **OPEN**; не выдавать структурный PASS за GRAPH-AC при LEGACY-AC OPEN. |
| **GRAPH-Q13 / P1 — готовность публичных доменных методов GEN** | GEN-CONTRACTS содержит проектирование node→public domain operation, но может ли его per-node часть считаться принятой без exact owning I/O/E? GEN-PORTS ранее описывал только Patch/Snapshot, не проверял executable read/prepare methods. GEN-BAKE-READ D1–D7 и GEN-SURFACE-PLAN §7 OPEN. | **GEN-DAG GEN-P0 + owners GEN-BAKE-READ / GEN-SURFACE-PLAN:** для выбранных read/preparation nodes утвердить пооперационную карту `node → accepted public method → implementation/test evidence → binding`, разделяя freeze и исполняемый port; недостающая операция блокирует только затронутый binding и затем применимый GEN-CUTOVER. `GEN-PORTS` уточнён в §5, **OPEN** до фактических handoffs. Не вводить глобальный барьер завершения всех методов или новый центральный CRUD. |

**Порядок закрытия:** сначала решения и evidence в соответствующем owning-плане, затем синхронизация §1/§3–§5/§8 этой карты, обновление статуса конкретного GRAPH-Q и повторная проверка GRAPH-AC. Оставленный OPEN допустим только при явно ограниченном consumer scope и отсутствии ложного разрешения на код/production; одна эта таблица не закрывает ни один внешний gate.

### 7.2. Процедура GRAPH-AC: проверка качества карты

GRAPH-AC оценивает согласованность документа, **не** готовность изображённых implementation gates. Q01/Q07 и exact contracts могут оставаться OPEN, если область неопределённости и блокируемые consumers явно указаны; их наличие само по себе не запрещает приёмку карты. Ни положительная проверка графа, ни приёмка карты не закрывают эти вопросы и не разрешают production switch.

**Автоматическая часть.** Из корня репозитория выполнить Python-блок ниже (stdin `python -`) и проверить пробелы в изменённых строках с учётом [разрешённых режимов просмотра](../rules/isolated-apply-patch.mdc). Ожидается отсутствие повторных рёбер, битых локальных ссылок, пропущенных обратных ссылок и циклов. Раздел §5 включает §5.3. Сверить его рёбра со сплошными стрелками §0.3, условное подключение Capture в реестр не входит.

```python
from pathlib import Path
from graphlib import TopologicalSorter
import re
p = Path('.cursor/plans/world-generation-plan-dependency-graph.md')
s = p.read_text(encoding='utf-8')
registries = {
    '5': s.split('\n## 5.', 1)[1].split('\n## 6.', 1)[0],
    '10.3': s.split('\n### 10.3.', 1)[1].split('\n### 10.4.', 1)[0],
}
edges = []
for section, registry in registries.items():
    section_edges = re.findall(r'^\| ([A-Z0-9-]+) \| ([A-Z0-9-]+) \|$', registry, re.M)
    assert section_edges, f'empty registry {section}'
    edges.extend(section_edges)
    print(f'Section {section}: {len(section_edges)} edges')
assert edges and len(edges) == len(set(edges)), 'empty/duplicate edges'
vertices = {node for edge in edges for node in edge}
for extra in [[], [('SP-R1', 'GEN-CUTOVER')], [('GEN-CUTOVER', 'SP-R2')]]:
    graph = {}
    for producer, consumer in edges + extra:
        graph.setdefault(consumer, set()).add(producer)
    tuple(TopologicalSorter(graph).static_order())
prose = re.sub(r'```.*?```', '', s, flags=re.S)
for target in re.findall(r'\]\(([^)]+)\)', prose):
    if '://' not in target:
        assert (p.parent / target.split('#')[0]).exists(), target
owners = ['geo-1-designed-water', 'spatial-distribution-domain',
          'world-domain-patches-snapshots', 'dag-typing-1',
          'gen-dag-1-post-geo-ws', 'generator-public-bake-reads',
          'generator-public-surface-planning', 'physics-spatial-dynamics',
          'lod-simulation-handoff', 'error-contracts-1', 'time-domain']
for owner in owners:
    assert '](./world-generation-plan-dependency-graph.md)' in (
        p.parent / (owner + '.md')).read_text(encoding='utf-8'), owner
status_sections = s.split('\n### 5.2.', 1)[1].split('## 6.', 1)[0] + s.split('\n### 10.2.', 1)[1].split('### 10.3.', 1)[0]
for vertex in vertices:
    assert re.search(r'^\| (?:\*\*)?' + re.escape(vertex) + r'(?:\*\*)? \|.+\|.+\|', status_sections, re.M), vertex
print('PASS:', len(edges), 'edges;', len(vertices),
      'vertices; base and separate cutover alternatives')
```

**Mermaid ↔ реестр (ручная проверка).** В §3/§4/§4.2 подписи сопоставляются с IDs §5: G10-A/SP-H/SP-*, GEN = GEN-CUTOVER, A = DT-A, B = последовательность DT-B1…B3; BASE = опубликованный SP-3 после SP-P3. Остальные именованные labels сохраняют свои gate IDs. Допустимо опускать транзитивное ребро, если путь уже есть; цепочку можно свернуть только с сохранением порядка и всех внешних входов. Диаграммы — проекции bootstrap/runtime, не полная копия §5: внутренние prerequisites внешнего порта сверяются с определением порта в §1/§5. Нельзя скрывать независимый prerequisite показанного consumer; условие §4.1 всегда остаётся явно указанным рядом. Сверить все стрелки и входы; выполнить Mermaid parse/render доступным renderer. При отсутствии renderer записать «визуальная проверка не выполнена», а не PASS рендеринга.

**Два варианта cutover.** Проверяются раздельно, не объединяются: (A) water включён — SP-R1 и все prerequisites SP-R2 готовы до switch, SP-R2 и GEN-CUTOVER принимаются одним моментом production activation; (B) позднее расширение — добавляется GEN-CUTOVER → SP-R2 только после evidence GEN-P0 (§4.1). Для A не добавлять взаимные рёбра: совместную активацию проверить как один acceptance event с объединением входных условий обоих gates. Проверка топологического порядка выше проверяет лишь необходимые порядки, не атомарность события. Ни один вариант не выбран автоматически. Для PH-AGG-RUNTIME отдельно проверять Q10: отсутствие exact binding не моделируется ложным принятым ребром; PH-LOD acceptance дополнительно требует доказать **нулевые обращения к Grade в FAR/MEDIUM, включая скрытые materialization/fallback**, и bounded Grade-read исключительно в NEAR. После выбора initial/later обновить owning GEN/PH и условные рёбра/проверку, не формируя цикл.

**Семантическая часть.** Для каждого gate сверить owning раздел: кто производит результат, где принимается evidence и кто потребляет его; отличить design-start, contract acceptance и runtime activation. Проверить, что результат шага не записан собственным prerequisite (SP-R0), apply не требует будущего read overlay, generic port не заменяет domain binding, а сокращённая стрелка не объявляет весь план DONE. Проверить §8 на те же входные условия, конфликт файлов и границы атомарного cutover. Неназванный обязательный контракт = OPEN у конкретного consumer, а не придуманное глобальное ребро.

**Legacy-проверка (обязательна до приёмки).** Для каждого owning-плана §1 найти и указать точный раздел его legacy inventory; проверить ссылки на определения классов/методов и callers/registration, различение AS-IS/TARGET/production, gate отключения и evidence. Отсутствие legacy подтверждается поиском в области плана. Проверка ссылок на уровне файла и ацикличность графа не доказывают существование символа или отсутствие legacy runtime. **LEGACY-AC сейчас OPEN:** полная проверка этих реестров не выполнена; предыдущие результаты GRAPH-AC её не покрывают.

**Done проверки:** записаны автоматический результат, сверка диаграмм/семантики и отдельно статус рендеринга; отсутствуют необъяснённые противоречия. Непроверенные пункты GRAPH-AC остаются незакрытыми; при OPEN LEGACY-AC приёмка карты запрещена. Evidence — кратко, без повторного описания архитектуры.

**Адресная проверка 21 и 22.12.2026.** В каждом прогоне прошёл 31 из 32 тестов. Проверены [групповое чтение](../../backend/tests/snapshotCore/storage/artifacts/test_group_read.py), [подготовка Source](../../backend/tests/sourceVersioning/test_capture_preparation.py), [восстановление после потери привязки](../../backend/tests/snapshotCore/storage/publication/test_journal_kinds.py#L152) и [идентичность вызова](../../backend/tests/dag_typing/invocations/test_invocation_identity.py). Единственное падение — [проверка импортов моделей](../../backend/tests/snapshotCore/contracts/test_models.py#L393). Отдельная проба проекции RegistryKey описана в §5.3. Сквозной запуск G0 не выполнялся.

**Дополнительно 22.12.** При сверке графа прошли 19 тестовых методов четырёх модулей жизненного цикла из §5.3, 16 тестов [состава группы](../../backend/tests/dag_typing/invocations/calls/test_group_membership.py#L54) и [захвата checkpoint](../../backend/tests/dag_typing/invocations/calls/test_claim_checkpoint.py#L64), три [проверки маршрутов чата](../../backend/tests/dag_typing/lifecycle/test_chat_routes.py). Методы пересекаются со сценариями координатора. Эти прогоны не закрывают независимое ревью.

**Сверка 18 и 22.12.2026.** В §§5 и 10.3 проверены 112 уникальных обязательных рёбер и 81 вершина. Циклов нет в базовом графе и обоих вариантах §4.1, включая объединение SP-R2 и GEN-CUTOVER для совместной активации. Проверены локальные пути и 11 обратных ссылок из списка выше. Парсер Mermaid разобрал девять диаграмм. В §0.3 все 11 сплошных стрелок совпадают с §5.3. Условное подключение Capture в §§0.2 и 12 остаётся за потребителем. Визуальная проверка не выполнена. GRAPH-AC и LEGACY-AC остаются OPEN.

**Сверка правила (2026-11-01):** `dag-generator-interface.mdc` синхронизирован с Snapshot ТЗ § «Staged artifacts и точки публикации» / § «Путь записи и сбор патчей»: legacy C19/RepairPatchApplier отделены от target lifecycle, до игры Pack, после игры PatchSet/commit Snapshot; атомарная доменная операция сохранена. Правило и карта не объявляют production migration выполненной.

**Evidence v5 (2026-11-01):** встроенная проверка выполнена: 58 уникальных рёбер, 45 вершин; базовый граф и обе альтернативы cutover ацикличны, локальные ссылки и шесть обратных ссылок PASS. Стрелки двух диаграмм сверены с реестром с учётом транзитивных сокращений и внешних gates; семантическая проверка SP-R0/apply/read и §8 не выявила нового противоречия. Совместная активация в варианте A требует объединения входов GEN-CUTOVER/SP-R2; production evidence не проверялось. `git diff --check` PASS. Mermaid render **не выполнен**: локальные mermaid/mermaid-cli отсутствуют. GRAPH-AC не закрыт; Q01/Q07 и exact contracts OPEN.

## 8. Матрица допустимой параллельности: конкретные шаги после gates

**Исторические строки «Сейчас» и уже пройденные этапы ниже относятся к исходному срезу v6 (2026-11-01); действующая очередь и приёмки — §12.** Архитектурные prerequisite-правила таблицы сохраняются, пока их не изменит owning-план.

**Как читать:** «можно параллельно» означает **независимость по архитектурным prerequisites**, не распоряжение запустить несколько кодовых изменений сразу. Каждый code step выполняется по своему owning-плану, с точными contract/POJO/enum/file freeze и отдельным разрешением мастера. Отдельные owners могут вести архитектурный анализ одновременно; code-группы с общими файлами/consumer cutover требуют сверки import/caller map перед стартом. Условный gate `OPEN` не считается выполненным.

| Когда / стартовый gate | Какие конкретные работы можно вести независимо | Где обязательная синхронизация / что ещё запрещено |
|---|---|---|
| **Срез 2026-11-01** | GEO-I11.1, Snapshot 4D2, проектирование SP-P2W. | Очередь в §12. |
| **После приёмки Snapshot 4C2-R/H** | Snapshot **4C2-O** как **один** собственный атомарный code step может идти одновременно с GEO контрактной/кодовой веткой и независимыми SPATIAL SP-0/1/P0 работами (при их собственных gates). | `4C3` не стартует до принятого `4C2-O`. Внутри Snapshot правило «один подшаг за заход» сохраняется, **4C2-O и 4C3 не параллелить**. |
| **После SPATIAL SP-0/1/P0 и принятия exact Pack format/POJO** | `SP-P1` (после собственного P0), затем `SP-P2R` (после P1) может разрабатываться независимо от **GEO G10-A** и последовательной ветки Snapshot `4C3+`; кодовые steps только по отдельным разрешениям. | `SP-P2W` дополнительно ждёт **SN-STAGE**; `SP-P3I` ждёт `SP-H/GEO G10-A` и `SP-P1`. Нельзя начать их из-за одного наличия generic contract. |
| **После GEO-SPATIAL-CONTRACT, GEO G10-A/SP-H и SP-P1** | `SP-P3I` (Hydrology compact facts/index) и `SP-P2R` (Pack read/verify) — **реальные независимые branches**; если к этому моменту уже принят SN-STAGE, `SP-P2W` тоже допустим параллельно, каждый со своей картой файлов и тестами. | `SP-P2` только после P2R+P2W, `SP-P3W` только после P3I+P2 и принятого PACK-ENTRY-CONTRACT; `SP-P3` только после P3W. Не смешивать hydrology source, storage port и writer в один кодовый шаг. |
| **После SN-CORE (до 4C4 включительно), затем 4D1/4D2/4D3/4E2** | **SN-STAGE** после фактической приёмки pregame port может разблокировать `SP-P2W`; **SN-RUNTIME** после `4D2/4E2` и нужных domain handlers может разблокировать `SP-3S` и необходимые runtime GEN-DAG bindings. GEO G10-A/SP-P3I/Pack read остаются независимыми до своих точек схождения. | **Не разрешено** выполнять 4D2 и 4D3 параллельно по текущему Snapshot §8.3.8, хотя их семантика различна. `4D3` ≠ `Snapshot.apply`; `4D2` без принятого composition/domain handler ≠ готовый SN-RUNTIME. |
| **После SP-P3/SP-3, SP-M; runtime Snapshot ещё может быть OPEN** | `SP-4` **bootstrap/base L2** и GEN-DAG read-only/contract design, не зависящий от runtime Snapshot, могут идти независимо. Допустимы собственные независимые SP-A air и SP-G geology architecture steps после их локальных gates. | `SP-3S`, `SP-4R` и `SP-R1` **не** активировать до SN-RUNTIME. Полный GEN production не проводить до GEO и необходимых Snapshot gates. |
| **После SP-3S + принятого SP-R0 (с совместным evidence контрактов) и принятых GEN-DAG runtime prerequisites** | `SP-R1` (typed scene composition) и **независимая** concrete GEN-DAG подготовка по owning-плану могут идти одновременно; production migration зависит от решения §4.1 и не считается независимой от SP-R1 по умолчанию, если их файлы/контракты не пересекаются и каждый gate принят. `SP-4R` отдельно возможен после SP-4+SP-3S. | `SP-R2` обязательно ждёт **SP-R1** и принятый GEN-DAG node binding; `SP-R` E2E — после SP-R2. `SP-4R` не prerequisite для media-only gameplay SP-R. |
| **GEN-P0: совместный дизайн и независимые публичные domain methods** | GEN-NODE-JOINT-REVIEW можно вести параллельно GEN-BAKE-READ R1/R2 по нужным read slices и GEN-SURFACE-PLAN §7 capture/I/O/E/file review. Domain owners отдельно реализуют принятые операции по собственным разрешениям; `generator_public_method` — навигационный реестр, CRUD inventory — AS-IS evidence. | Для per-node contract acceptance нужен принятый domain public contract; для isolated executable binding/GEN-PORTS — проверенная implementation соответствующего метода и применимые Patch/Snapshot ports. Ни один `R0`/draft, AS-IS helper либо generic Snapshot.apply не заменяет accepted binding. Не создавать глобальный барьер `оба owning-плана DONE → GEN-P0` или скрытый surface prepare внутри read. |
| **После принятой GEN-DAG production/bake integration** | **DAG-TYPING B1–B3** handoff/legacy cleanup и **Snapshot SN-B-2** проверка реального bake могут идти как независимые owning acceptance tracks; `SP-R2` — по решению §4.1: в составе cutover либо как явно согласованное позднее расширение после SP-R1. | Не принимать весь DAG-TYPING или Snapshot DONE **до** соответствующего GEN-DAG handoff/E2E. При пересечении engine файлов — отдельная согласованная миграция, не одновременное изменение одних callers. |
| **PH-0 + DT-A: независимый Physics design** | После собственных gates параллельно можно принимать `PH-ARCH` и `PH-ORCH`; затем проектировать `PH-AGG`/`PH-LOCAL`, `PH-LOD`, `PH-HANDOFF`, `PH-PUBLISH`. Доменная структура классов/helpers и material input contract принадлежат PH-ARCH, точная DAG-node binding — PH-ORCH. | Не запускать Physics production по одному DT-A; нельзя закрыть PH-LOD до PH-ORCH, handoff до всех трёх входов или publish до ARCH+ORCH. Эти этапы не prerequisites GEO G10-A/SP Pack/GEN initial cutover. |
| **Будущая PH water-first activation после own architecture + accepted Snapshot/SPATIAL read** | `PH-AGG-RUNTIME` после PH-AGG/ORCH/PUBLISH + SP-3S + SN-RUNTIME; независимо от PH gameplay может готовиться `SP-4R`, затем `PH-LOCAL-RUNTIME` после local LOD/handoff и L2, `PH-GAMEPLAY-E2E` после SP-R. | **OPEN:** exact Physics DAG node + Hydrology/Materials change bindings при применимости, causal deps/atomic effect groups и inclusion в GEN cutover; все acceptance gates до этого BLOCKED. **FAR/MEDIUM: без Grade/SQL даже через fallback; NEAR: только bounded Grade-read через DAG/read API.** Physics не writes canonical Hydrology напрямую, не дублирует Snapshot, не превращает MEDIUM в обязательный третий solver. Runtime Physics не gate существующего SP-R. |
| **Вне критического water path** | **SP-A** air/world-settings и **SP-G** geology architecture, а также расширения Physics за пределами ocean/lake (river-volume/gas/structural/thermal) могут идти по собственным prerequisites. | Не делать Physics, атмосферу, газы или геологию обязательными gates для GEO G10-A, base water Pack/read либо GEN-DAG generator bootstrap. Код — только по exact freeze/разрешению. |

**Явно запрещённые «параллельности» и ложные условия:** `Snapshot 4C2-O || 4C3`, `Snapshot 4D2 || 4D3` в существующем implementation-order, `SP-P3W` до `SP-P3I + SP-P2`, `SP-R2` до `SP-R1`, `DAG-TYPING B` до GEN handoff, `Snapshot B-2` как обязательный вход GEN, `SP-4R` как обязательный вход `SP-R`, full SPATIAL/PHYSICS/air как gate GEO. Изменить такие dependencies вправе только принятие обновлённого owning-плана.

**Правило актуализации:** после закрытия каждого named gate обновить статус/доказательство в owning-плане, затем пересмотреть соответствующую строку этой матрицы; не выводить `DONE` из одной стрелки или тестов другого трека.

### Результат анализа v2 — 2026-11-01

Исправлены потерянные prerequisites SP-M → SP-4 и SP-1/SP-M → SP-R0; SN-CORE приведён к единому охвату до 4C4; реестр разбит на отдельные рёбра. Необоснованный порядок GEN cutover → SP-R2 заменён явным OPEN решением GEN-P0 (§4.1). Статусы owning-планов не закрывались. GRAPH-AC остаётся открытым до приёмки карты; выбор состава cutover — отдельный OPEN gate (уточнение §7.2).

### Результат разбора независимого ревью v3 — 2026-11-01

Q05/Q06/Q08 исправлены документально. Q02/Q03 получили явные acceptance gates, Q04 — ограниченный ocean/lake scope и отложенную river activation; exact контракты не объявлены принятыми. Q01/Q07 сохраняются OPEN с consumer-specific evidence в owning-планах. Проверка ацикличности относится только к перечисленным рёбрам; она не доказывает полноту contract inventory, готовность source binding или production switch. GRAPH-AC и внешние implementation gates не закрыты.

### Результат исправления GRAPH-Q09, v4 — 2026-11-01

Убрана самостоятельная вершина SCENE-READ-FREEZE. Проектирование SP-R0 начинается после SP-1 + SP-M; совместное evidence domain/read и GEN consumer contracts принимается внутри SP-R0. SPATIAL хранит пакет evidence в своей карте §8, domain owners и GEN-P0 owner подтверждают свои части. Принятый SP-R0 передаёт результат downstream, не требует собственного завершения на входе и не ждёт завершения всего GEN-P0. Исправлена семантика графа, а не закрыты OPEN contracts или production gates.

### Интеграция PHYSICS-1 в граф, v6 — 2026-11-01

24 обязательных PH gate edges из owning реестра PHYSICS-1 §6 добавлены в §5; §4.2 и §8 различают архитектурные результаты и будущую water-first runtime acceptance. PH не создаёт обратной зависимости для GEO/SPATIAL water/GEN switch, а Q10 оставляет конкретный engine/Hydrology change binding OPEN. Ацикличность базового графа и двух вариантов water cutover проверяется по реестру; отсутствие цикла не доказывает production readiness. Рендер Mermaid и полная повторная локальная проверка repo links/legacy inventory не выполнены, GRAPH-AC/LEGACY-AC остаются OPEN.

### Сверка PHYSICS-1 Grade-read boundary, v6.1 — 2026-11-01

Актуальный PHYSICS-1 уточнил PH-LOD: FAR/MEDIUM запрещают прямой и косвенный Grade/SQL access, NEAR допускает только bounded Grade-window через DAG-owned typed read, а событийный PH-LOCAL вне NEAR остаётся без Grade. Синхронизированы §1/§4.2/§5.1/§7/§8; новых hard edges и gate IDs нет, схема 82 ребра/56 вершин не меняется. Exact read contract, бюджеты и проверка отсутствия скрытого Grade доступа — OPEN у PH-0/PH-ORCH/PH-LOD. Это запрет обхода Spatial и производительная граница, не дополнительная зависимость от полного SPATIAL DONE.

### Вынесение физических законов из Materials и causal DAG, v6.2 — 2026-11-01

Новый [Physics TZ](../../docs/tz_physics.md) owns физические законы и матрицу material property → process/formula; Materials сохраняет identity/properties/validation и возможность версионированных изменений по своему будущему публичному contract. §4.2/§8 учитывают effects, меняющие material definitions или локальное состояние, и принятое разделение: DAG задаёт причинный междоменный порядок, Physics — внутренние численные substeps. Earthquake/tsunami, fire/material/gas, flood/erosion — runtime сценарии, **не hard edges графа разработки**. Exact NodeContract/deps/commit barriers и property mutation APIs OPEN у PH-ORCH/PH-PUBLISH/GEN; без новых PH gates: реестр остаётся 82 ребра / 56 вершин. GRAPH-AC/LEGACY-AC и production acceptance не закрыты.

### Предварительные legacy-реестры owning-планов — 2026-11-01

Все реестры **OPEN / требуют уточнения**; ссылки на определения и отдельные callers собраны, production closure и отсутствие смешанного runtime не доказаны. LEGACY-AC карты остаётся OPEN.

- [geo-1-designed-water: legacy inventory](./geo-1-designed-water.md#legacy-inventory--предварительный-требует-уточнения)
- [spatial-distribution-domain: legacy inventory](./spatial-distribution-domain.md#legacy-inventory--предварительный-требует-уточнения)
- [world-domain-patches-snapshots: legacy inventory](./world-domain-patches-snapshots.md#legacy-inventory--предварительный-требует-уточнения)
- [dag-typing-1: legacy inventory](./dag-typing-1.md#legacy-inventory--предварительный-требует-уточнения)
- [gen-dag-1-post-geo-ws: legacy inventory](./gen-dag-1-post-geo-ws.md#legacy-inventory--предварительный-требует-уточнения)
- [physics-spatial-dynamics: legacy inventory](./physics-spatial-dynamics.md#legacy-inventory--предварительный-требует-уточнения)

### Уточнение Physics ↔ Hydrology/W/L — 2026-11-01

Bootstrap confluence/fill/spill/merge остаются Hydrology; runtime физическое изменение объёма/потока/пересыхание — Physics; Hydrology принимает water facts, W/L отвечает за membership/identity/history без второго solver. Конкретные символы и callers сведены в раздел «Разделение водных алгоритмов» [PHYSICS](./physics-spatial-dynamics.md), [GEO](./geo-1-designed-water.md) и [W/L](./hydrology-water-systems.md). Нормативная граница — [Hydrology ТЗ](../../docs/tz_terrain_hydrology.md) и [Physics ТЗ](../../docs/tz_physics.md). Это уточнение PH-0/PH-PUBLISH/Q10, не новый hard edge и не закрытие runtime/legacy acceptance. W/L — owning consumer истории, не новый prerequisite генерации воды.

**Evidence v6.3:** совместный gate синхронизирован с GEO/SPATIAL, диаграммой bootstrap, реестром рёбер и статусами. Направление согласовано, exact freeze OPEN; никаких новых runtime API или code changes.


### Сверка порядка и явности контрактов — v6.4, 2026-11-02

Исторический снимок; актуальные статусы заменены v6.7 ниже.

Исправлены рассинхронизация статуса SP-0 (DONE), prerequisite SP-P0 в owning-плане и историческая сокращённая последовательность GEO. Все 11 PH-узлов получили строки статусов по PHYSICS §6; отсутствие приёмки не подменяется статусом «не взят».

| Контракт | Нормативный источник | Фактическая готовность |
|---|---|---|
| Shared window/request/read/result/failure/revision и target files | [SPATIAL §14](./spatial-distribution-domain.md#14-sp-1--exact-shared-read-contract-проект-на-согласование) | Точный проект описан; НА ПРИЁМКЕ, freeze не принят |
| Hydrology output, representation, coordinate/source mapping | [GEO: Контракт исходных фактов Hydrology и Task11](./geo-1-designed-water.md) | EF-1 на приёмке; A/R1/G1/Z выбраны, полный freeze ещё не принят |
| GEO-SPATIAL-CONTRACT | Одноимённые разделы GEO/SPATIAL | Совместное exact review EF-1/SP-1 выполнено; пакет на отдельной приёмке пользователя |
| Pack root/schema/codec/version/migration | [SPATIAL §8, SP-P0](./spatial-distribution-domain.md) | OPEN; отдельный freeze после SP-1 + GEO-SPATIAL-CONTRACT |

Порядок приёмки: SP-0 (DONE) → SP-1 → GEO-SPATIAL-CONTRACT → независимые ветки G10-A и SP-P0 по собственным gates. Совместный дизайн может идти до приёмки SP-1; это не разрешает зависимый код. Внутри joint gate нужно предъявить exact source/read compatibility и ссылки на поля/типы/ошибки/ревизии/файлы и legacy callers, а не только список будущих решений. Root codec остаётся отдельным SP-P0, полного Spatial DONE на вход GEO нет.

Проверка реестра: 57 вершин, 85 рёбер; базовый граф и обе отдельные альтернативы cutover ацикличны; все вершины имеют строки статусов. Это проверка порядка и полноты статусного реестра, не принятие контрактов, production/legacy closure или Mermaid-render. GRAPH-AC/LEGACY-AC остаются OPEN.


### Hydrology legacy/read migration — 2026-11-02

Проверенная карта HSP-01…HSP-10 с явными ссылками на definitions/callers и gate каждого перехода: [SPATIAL: Hydrology → Spatial](./spatial-distribution-domain.md#hydrology--spatial-проверенные-legacy-пути-и-места-перехода-2026-11-02). GEO owns producer cutover G10-A; SP-P3/SP-3 — root/read; SP-M/SP-4 — L2 consumer; SP-3S/SP-4R — runtime. HydrologyWorkingFields и L0 hard corridor являются legacy water source/read, но имеют соседних consumers, поэтому blanket deletion запрещён. NativeFinalWaterQuery не объявлен legacy или готовым Spatial API. Карта статически проверена; exact replacements, dynamic closure и production evidence OPEN. До кода затронутого шага закрыть его HSP dispositions; глобальный LEGACY-AC не закрыт.


**GRAPH-Q11 / GEN-ALIGN-02, уточнение 2026-11-02:** по решению пользователя в DAG-TYPING-1 и tz_engine_node_context.md §8.2 исправлен порядок: новые node I/O/E → error POJO/files → implementation/handoff. Требование миграции ровно 15 ошибок снято; этот нормативный подпункт исправлен. Остальные GEN-ALIGN и общая приёмка GEN-CONTRACTS OPEN.


**Нормативный sync 2026-11-02 — GEN-ALIGN-01/03/05:** после проверки текстов и статических callers исправлены engine-nodes.mdc (generic vs concrete owner), tz_world_generation_dag.md (все старые карты/backlog/G1–G5 — исторические, не автоматический target), project-context.mdc (legacy registration, доступный GEN-P0 и отдельные code/cutover gates). pending_patches/RepairPatchApplier явно отделены от записи мира через World Snapshot; замена запрещена. Эти документальные расхождения исправлены, но новый граф, per-node contracts, runtime/legacy closure и общая приёмка остаются OPEN. SP-R2 не назначен обязательным для первого cutover: решение по сценариям принимает GEN-P0.


### Синхронизация owning evidence — v6.6, 2026-11-02

Исторический снимок; актуальные статусы заменены v6.7 ниже.

Приоритет имеют последние owning-записи, а не исторические статусы выше. Snapshot A принят; B предъявлен на приёмку после принятого amendment, C/D не начаты. На момент сверки catalogStore.py и holderStore.py модифицированы в рабочем дереве: evidence 148 tests / typing 0/50 относится к отчёту агента, не к повторной проверке текущих файлов координатором. Файлы работающего агента не изменялись; полный 4C3 не закрыт.

PH-0 принят в статическом scope, что прямо записано в PH-ARCH P1; P1 только PROPOSED. SP-1, GEO EF-1 и GEO-SPATIAL-CONTRACT — три отдельных результата НА ПРИЁМКЕ, ни один не принят этой картой. GEN-P0 — совместная работа пользователя, включая отдельный gen-dag-node-dependency; draft не является принятым контрактом для Spatial/Physics/других consumers.

**Текущая параллельность:** review Snapshot B; приёмка согласованного GEO/Spatial пакета; документальное review Physics P1; совместное GEN-P0. PH-ORCH может проектироваться по PH-0 + DT-A, но без принятия concrete bindings из draft GEN. Producer и storage после joint acceptance независимы по собственным gates; runtime/Pack activation не разблокированы. Историческая строка «после R/H» описывает уже пройденный порядок, не команду повторять O. После приёмки B следующий Snapshot шаг C, затем D, без параллельного старта 4D2.

Реестр hard edges не изменён. Проверка: все вершины имеют статусные строки; direct prerequisites таблицы сверены с реестром; базовый DAG и обе отдельные cutover-альтернативы проверены на циклы. Локальные file links проверены отдельно без гарантии markdown anchors. Mermaid render, runtime/legacy closure и полная GRAPH-AC приёмка не выполнены; эти gates остаются OPEN. Q12: матрица совместного GEN-P0 актуализирована, полная GRAPH-AC ещё OPEN.

### Синхронизация owning evidence — v6.7, 2026-11-02

Проверены последние записи Spatial §§14.14, 15.9–15.11; GEO EF-1.14 и implementation evidence GEO-I1; Snapshot повторное review REV-1; Physics P1.6/P2; GEN draft status. SP-1, EF-1 и joint приняты отдельно документально. GEO-I1 реализован и НА ПРИЁМКЕ, не закрывает producer G10-A/SP-H. SP-P0 уточнён после findings; пользователь принял только три решения §15.11, полный freeze/verification OPEN. SP-P1 и публикация не разрешены этим статусом.

Snapshot REV-1: повторное review PASS, 25 tests OK / Pyright 0/50 по свежему owning evidence; B не принят пользователем. C/D и 4D2 не начаты. Physics PH-0 принят статически; P1.6 — принятые направления, P2 — актуальный DOCUMENTED PROPOSAL / AWAITING REVIEW. Time — внешний owner; конкретные Time/material/kernel/publication contracts OPEN. Не добавлять из этого неподтверждённые hard edges. GEN остаётся совместным draft, не accepted downstream binding.

Текущая параллельность: приёмка GEO-I1, review SP-P0, документальный SP-M, приёмка Snapshot B, review Physics P2 и совместный GEN-P0. Следующий Snapshot C только после приёмки B, далее D. Producer/storage независимы после принятого joint gate и сходятся на SP-P3I по прежним prerequisites. Непринятые adapters не ready ports.

Координатор прочитал owning evidence, но не повторял runtime/tests и не принимал результаты за пользователя. Изменён только общий граф; код и файлы работающих агентов не изменялись. Реестр hard edges и диаграммы сохранены. GRAPH-AC/LEGACY-AC, production/retention/cutover gates не закрыты.

## 9. Координаторская сверка v6.8 — 2026-11-02

Этот раздел заменяет исторические статусы v6.7. Основание — последние owning-записи, включая Spatial §§15.19/16.16 и Physics P2.10–12, появившиеся после исходного запроса. Координатор не принимает результаты за пользователя. Код не изменялся, тесты повторно не запускались.

### 9.1. Результаты и точные передачи

| Трек | Выполнено / evidence | Пользовательская приёмка | Следующий допустимый шаг / граница |
|---|---|---|---|
| GEO | I1-R1 исправлен; I1.9 independent PASS: 50 tests, Pyright 0/0, 18 negative + 3 positive probes, 351 дополнительный probe. Production source callers отсутствуют по owning review | EF-1/SP-1/joint приняты; отдельная приёмка I1 НЕ записана | Предъявить I1.9; до отдельной приёмки не переходить к зависимому producer code. I1 не G10-A/SP-H |
| SP-P0 | §15.18 завершил producer-backed roster, source 33 types/16 aliases, storage 38; старые 86/89 и broad 57-enum roster исключены | §15.17 принял требования; §15.19 отдельно принял design freeze | SP-P1 preflight по принятому lock, затем отдельное разрешение code. Registration, bounded IO/parser, golden/negative/drift/full replay и retention lifecycle ещё не доказаны |
| SP-M | §§16.9–15 исследовали G1/context/results/callers; §16.16 фиксирует приёмку | Документальный materialization contract принят | SP-R0 design доступен. SP-4 implementation ждёт executable source/readers SP-3, lifetime/IO, batch budgets/error propagation и разрешение |
| Snapshot | A принят; B реализован, REV-1 исправлен, independent PASS. Последнее review: 25 tests, Pyright 0/50; полный 149 — прежнее implementation evidence | B отдельно НЕ принят | Приёмка B → C → D; затем owning sequence 4C4/4D1 integration → 4D2 → 4D3 → 4E2. Принятый изолированный backend не означает integration |
| Physics | P2.8 исправлен; P2.9 нашёл S-aware checkpoint/group-memory/proof gaps и уточнил proposal | P2.10 D1–D5 приняты; P2.11 SI/first water scope; P2.12 DAG выбирает public pipelines | Переработать exact API/file map: отдельные initialise/resume/zero/positive operations, fixed numerical runner. Time/Materials/conversions/kernel laws/effects+continuation acceptance OPEN; код запрещён |
| GEN-BAKE-READ | §§14–16: existing light/full/detailed semantics, domain reader architecture и nested-call exclusion ledger | Архитектура readers принята; concrete API/classes не frozen | Entity→part→minimal-unit reuse matrix, затем exact typed read contracts. Missing/corrupt/error, scope/ref/publication/retention и cold completeness отдельно от Spatial wet/dry/unknown |
| GEN-DAG / public methods / node dependency | Совместные consumer requirements, §16 full→detailed→placement, §17 surface pipeline; inventory и нормативный sync выполнены | Требования не равны принятым NodeContracts/ports/bindings/готовому графу | Совместно с пользователем согласовать сценарии, CALL/RETURN, exact I/O/E и ownership; coordinate API/dispatch, C11 applicability, publication/started UOW OPEN. Не создавать concrete nodes самостоятельно |
| DAG-TYPING | A1–A3 implemented/verified, A3.6: 344 DAG unit + 15 logging, typing positive 0/negative 67 по owning evidence | Общая B3/production приёмка не завершена | Сохранить A; B1 только после concrete GEN handoff, B2 cleanup после него, B3 общая приёмка |

### 9.2. Разрешённые конфликты boundaries

1. **P0 declaration closure ≠ producer allowlist.** §15.18 сохраняет optional diagnostic declarations, но actual admitted runtime_context/reference — None. River failure enum внутри JSON message является строковым payload, не TLV enum branch. Решение owner Spatial/Hydrology: применять narrow admission до fingerprint и повторно на import; неизвестное значение — отказ и отдельное schema review. Не расширять registry по всей SURFACE_MANIFEST. Это принято §15.19, не новый blocker дизайна.
2. **G1 geometry ≠ water XYZ presence.** Actual FineTileContext содержит SurfaceWorkingMaps/TileSurfaceState, ChunkComputeResult — cells/grade; FineRefineResult содержит counts и mutable fine_surface_z, но не source-bound surface/media evidence. Поэтому эти existing результаты не могут доказать canonical dry G1 или durable completeness. Принятое решение SP-M: specialized paired surface+water handoff; fixed_z=вся observed G1, reserved=wet∪shore; sync grade → async projection → bounded admission → persist; whole-candidate refusal для изменения G1, seam-grade refusal. Owner SP-4 использует canonical siblings, не переопределяет legacy API глобально. Climate/Landcover macro consumers сохраняются; river bed не river volume.
3. **Reader со скрытым prepare.** Повторно прочитан actual trace `WildernessRegionReadService.outline → SurfacePlanningEntry.require_plan_inputs → prepare_captured → prepare_captured_bundle`; composition assembler вызывает `PlanningService.get_or_build`. `probe_extent` отдельно capture/report/status. Решение GEN-BAKE-READ: outline исключить из pure-read reuse; подготовку оставить публичному surface pipeline (§17 GEN node dependency), read получает published facts/refs. Не объявлять все progress methods генераторами.
4. **Snapshot destination validation.** Проверен actual holderStore: union(planned,retained_refs) проходит sealed/holder-chain admission до всех acquire, затем release. Исправление соответствует REV-1; borrowed UOW остаётся caller-owned. Это снимает finding, но не пользовательский gate B и не доказывает task drain/GC lifecycle C/D.
5. **Physics orchestration.** P2.12 отменяет generic compute dispatcher, а не numerical loops или D1–D5. Owner Physics готовит фиксированные public operations; GEN совместно выбирает их. Не строить DAG binding из прежнего union request или превращать каждый numerical substep в ноду. SI выбор принят; registry density=100 нельзя молча считать kg/m³.
6. **Старые локальные надписи.** Spatial начало §16 ещё называет P0 proposal; приоритет имеет явная §15.19. В общей карте заменены false BLOCKED SP-M/SP-R0 и статус P0; исторические v6.4–7 оставлены как история. Owner Spatial при следующем документальном sync устраняет старую надпись, не переоткрывая приёмку.

### 9.3. Порядок и готовые задания агентам

Команды ниже — подготовленные задания, не запуск агентов и не предоставленное координатором разрешение реализации.

1. **GEO owner:** «Предъяви пользователю GEO-I1 по I1.9, сохрани отдельные статусы independent PASS и acceptance. Scope: source admission/readmission evidence; не начинать producer/fine P2/G10-A/Pack. После явной приёмки подготовь exact следующий producer slice по owning-плану с diagnostic admission §15.18 и evidence source provenance; остановись перед кодом без отдельного разрешения».
2. **Snapshot owner:** «Предъяви исправленный B и повторный PASS REV-1. Только после явной приёмки B подготовь C по актуальному freeze: exact leases/writer claims/drain scope и tests/callers; D/4D2/composition не включать. Реализация C только по отдельной команде. Не повторять A и не считать SQL fixtures lifecycle integration».
3. **Spatial owner, последовательные задания в одном файле:** «На базе §§15.19/16.16 подготовь SP-P1 code-step preflight: actual schema IDs/lock drift, narrow diagnostics, codec/parser files/tests и dependencies. G10-A не prerequisite дизайна. Затем SP-R0 joint-contract proposal после принятых SP-1/SP-M: scene/read ownership, typed scope/errors/revisions и GEN consumer requirements. Stop: перед кодом, публикацией и объявлением draft GEN accepted; P0/M не пересогласовывать».
4. **Physics owner:** «Пересобери PH-ARCH public operation/file/import map по P2.12, сохрани D1–D5/SI/initial scope. Для каждого pipeline укажи fixed input/output/error, public CRUD/read producers, numerical runner и external acceptance. Удали роль внутреннего dispatcher из target. Stop: документальный proposal; без concrete DAG nodes, kernel implementation или invented Time/Materials ports. Общая архитектура до water-first numerical proposal».
5. **GEN-BAKE-READ owner:** «Продолжи §§15–16: domain entity/part/minimal-unit matrix, existing nested-call reuse/exclusion, exact scope/ref/revision/absence/error contracts; сверь L2/C11/full composition. Не вводи новый bake kind/read_wilderness_l2 как принятое API. Stop: concrete contract proposal перед class/file/code freeze; DAG binding согласовывается с пользователем».
6. **GEN owner совместно с пользователем:** «Согласуй текущие scenario/consumer requirements, включая full→detail→placement, domain read nodes CALL/RETURN и surface prepare. Не назначай новый coordinate dispatch и concrete Physics pipeline без принятого owner contract. Затем per-node I/O/E → errors/files → isolated binding; production только после named GEO/GEN-PORTS/cutover gates. DAG-TYPING B пока не начинать».

Параллельно допустимы пункты 1, 2, 4, 5 и совместный 6; пункт 3 внутренне последовательный. Producer и storage сходятся на SP-P3I после SP-H+SP-P0+SP-P1; transport read P2R не ждёт SN-STAGE, publish P2W ждёт. Base L2 не ждёт runtime Snapshot, runtime overlay ждёт SN-RUNTIME. Snapshot B-2 следует GEN bake, не блокирует его вход. PH/river-volume/geology не gates ocean/lake bootstrap.

**Пересечения файлов:** Spatial P0/M/R0 пишут один spatial-distribution-domain.md — один writer; Physics architecture/numerical proposals — один physics-spatial-dynamics.md; GEN public reads/public methods/node dependency пересекаются по consumer contracts — GEN-BAKE-READ владеет своими двумя файлами, GEN владеет DAG/node-dependency; handoff через evidence без встречных правок. Future SP-4 и GEN reads пересекаются в fineChunkRunner/fineTileContext/fineRefineResult, поэтому общий runtime файл нельзя менять параллельно без согласованного split. GEO source schema и SP-P1 lock должны иметь закреплённую revision; drift возвращает review, не silent registry merge. Общий граф редактирует координатор. На исходной проверке git status чист; это не доказывает отсутствие агентов в других чатах, их текущие назначения не наблюдались.

**Предел проверки:** static source trace и owning evidence; runtime/полная suite/Mermaid render не выполнялись. GRAPH-AC и LEGACY-AC не закрыты. Hard-edge registry сохранён: новые принятые требования не дают оснований придумывать concrete GEN/Physics binding edges.

Проверка v6.8: извлечены 85 hard edges / 57 вершин; topological traversal прошёл для базового реестра и отдельно для каждой из двух cutover-альтернатив. В bootstrap Mermaid добавлено ранее отсутствовавшее прямое SP-P0 → SP-P3I из реестра (транзитивно оно уже следовало через P1). Нового prerequisite нет.

## 10. Time в общем графе — v6.9, 2026-11-02

Источник: [time-domain.md §§1, 8, 10–18](./time-domain.md), включая текущие незакоммиченные owning-уточнения. Time-план координатором не изменялся. Историческое «Time — внешний owner» теперь имеет конкретный owning-план, но не означает готовый runtime port. Приоритет при последующих изменениях — последние owning-записи.

### 10.1. Ответственность, выполнение и приёмка

**Исследовано:** source/writer ledger, proposed публичные API/POJO/file map, coherent capture, OperationLedger reuse, lifecycle walkthrough и storage seam. §18 различает prepare, transaction-local append и durable Snapshot acceptance: `TimeStateAppended` не public accepted receipt, domain writer не имеет commit/rollback. Это документальное evidence, не исполнявшиеся tests или implemented ports.

**Явно принято у owner:** время принадлежит миру и не течёт само без действий; signed int64 seconds + nanos 0..999999999; час=60 минут, минута=60 секунд; hours/day — World setting, default 24. Замена старого hourly-tick baseline разрешена, migration ещё OPEN. Игровое действие имеет положительную длительность от Actions, technical zero допустим. World owns calendar/epochs/versioning; Gregorian default и once-captured UTC+0 start при отсутствии стандартного start, explicit start обязателен для custom calendar. UI показывает точное world time отдельно от turn. A4: изменение hours/day через version/anchor с сохранением допустимой даты/времени, иначе explicit re-anchor. Ни одно из этих решений не принимает целиком A1/A2/A3/A5 или production bindings.

**Открыто:** exact wire/overflow/errors, calendar grammar и foreign start/date schemas, coherent state/init binding, atomic time+effects acceptance, action-duration/turn presentation contracts и legacy writer migration. `World.calendar:dict` подлежит removal по принятому решению только в будущем согласованном cutover; generic World update/import не становится допустимым clock writer. Старые current_tick значения не переинтерпретируются молча.

### 10.2. Статусная таблица Time (часть общего реестра)

Статусы ниже относятся к 02.11. По [плану Time](time-domain.md) и [приёмке от 12.12](time-write-chain-domain-boundaries.md) локальная цепочка записи уже проверена. Её границы приведены в §0.2, дальнейшая интеграция — в §12.

TIME-Tn — aliases существующих Tn owning §8, не новые implementation steps. Стрелка означает prerequisite результата; обсуждение внешней границы может идти раньше. T3 разделён на arithmetic/calendar gates только для точности зависимостей.

| Gate | Входы | Фактический статус / следующий допустимый шаг |
|---|---|---|
| TIME-T0 | Источники/actual callers | Исследован §§3/14; full migration closure OPEN. Уточнять writer/consumer ledger, не объявлять отсутствующие callers удалёнными |
| TIME-T1 | TIME-T0 + пользовательские решения | Основные representation/units решения приняты §1; wire/bounds/migration не frozen. Не пересогласовывать принятую точность |
| TIME-T2 | TIME-T0 + принятый World ownership/N+1 | Calendar foreign proposal §15; exact World schema/start/epoch contract OPEN. Согласовать у World owner |
| TIME-T3A | TIME-T1 | Arithmetic portion T3: proposed point/duration/interval/pure operations §§10–11; A1 на приёмке, не implementation |
| TIME-T3C | TIME-T3A, TIME-T2 | Calendar projection portion T3: exact foreign projection I/O/E OPEN; не блокирует чистую arithmetic |
| TIME-T4 | TIME-T3A + применимые Snapshot ref/read contracts | Coherent current/historical reads/preparation proposal §§14/18. Закрыть Time state/source binding; calendar reads дополнительно требуют TIME-T3C |
| TIME-T5 | TIME-T4 + joint Snapshot acceptance contract | Proposal: atomic time+effects, reuse SNAPSHOT_APPLY/OperationLedger, init/branch и unknown outcome. Concrete handler/storage/init и recovery error translation OPEN |
| TIME-T6 | TIME-T2, TIME-T3C, TIME-T4, TIME-T5 | Walkthrough §12 написаны; итоговое exact review после закрытия применимых contracts ещё OPEN. Наличие walkthrough не runtime proof |
| TIME-T7 | TIME-T6 + явная пользовательская приёмка | Общая архитектурная приёмка OPEN; отдельные A1–A5 decisions не равны whole freeze. Даже T7 не разрешает код автоматически |

### 10.3. Диаграмма и реестр рёбер

Сплошные рёбра ниже — внутренний документальный порядок owning §8. Пунктир — конкретное external agreement/consumer handoff, **не** утверждённый executable binding и не whole-plan prerequisite. Read-only проектирование всех seams доступно сейчас.

```mermaid
flowchart TD
    T0["TIME-T0 audit"] --> T1["TIME-T1 units/representation"]
    T0 --> T2["TIME-T2 World calendar proposal"]
    T1 --> T3A["TIME-T3A pure arithmetic"]
    T3A --> T3C["TIME-T3C calendar projection"]
    T2 --> T3C
    T3A --> T4["TIME-T4 coherent reads/prepare"]
    T4 --> T5["TIME-T5 acceptance/handoff"]
    T2 --> T6["TIME-T6 complete contract review"]
    T3C --> T6
    T4 --> T6
    T5 --> T6
    T6 --> T7["TIME-T7 user acceptance"]
    W["World: exact calendar/start/version"] -.-> T2
    SR["SN-TIME-READ: pinned state"] -.-> RD["T4 production read"]
    SW["SN-TIME-APPLY: target publication + atomic commit"] -.-> WR["T5 production apply"]
    SB["SN-TIME-BRANCH: durable branch outcome"] -.-> BR["Time: создание ветки"]
    T4 -.-> RD
    T5 -.-> WR
    A["Actions: typed duration semantics"] -.-> AC["Интеграция игрового действия с продвижением времени"]
    T3A -.-> PH["Physics: exact Time foreign types"]
    T4 -.-> PH
    T4 -.-> GEN["GEN: concrete Time read/prepare binding"]
    T5 -.-> GEN
```

| From | To |
|---|---|
| TIME-T0 | TIME-T1 |
| TIME-T0 | TIME-T2 |
| TIME-T1 | TIME-T3A |
| TIME-T3A | TIME-T3C |
| TIME-T2 | TIME-T3C |
| TIME-T3A | TIME-T4 |
| TIME-T4 | TIME-T5 |
| TIME-T2 | TIME-T6 |
| TIME-T3C | TIME-T6 |
| TIME-T4 | TIME-T6 |
| TIME-T5 | TIME-T6 |
| TIME-T6 | TIME-T7 |

Этот дополнительный реестр расширяет §5. External arrows не включаются в hard-edge count до принятия конкретных контрактов и точных downstream gates. Не добавлять `TIME-T7 → весь PH-ARCH/GEN`, `Snapshot DONE → TIME-T0` или `GEN-CUTOVER → Time design`.

**Повторная автоматическая проверка 2026-11-06.** Скрипт §7.2 охватывает оба реестра: §5 — 86 рёбер, §10.3 — 12. Всего 98 уникальных рёбер и 67 вершин. Объединённый граф и каждый вариант cutover ацикличны. Локальные ссылки и перечисленные в скрипте обратные ссылки прошли. Рендер Mermaid в этой сверке не выполнялся.

### 10.4. Конкретные внешние handoffs и runtime gates

| Owner / получатель | Что требуется передать / граница |
|---|---|
| World → Time calendar operations | Validated versioned calendar/start/epoch definitions, POJO-first defaults, historical version binding. Time не читает raw dict и не выбирает fallback calendar. Отсутствие grammar блокирует projection freeze, не arithmetic |
| SN-TIME-READ → production read T4 | Snapshot разрешает закреплённое состояние в одном read scope, Time читает clock по точной ссылке. OPEN |
| SN-TIME-APPLY → production apply T5 | Handler получает target publication, Snapshot атомарно принимает Time и эффекты. OPEN |
| SN-TIME-BRANCH → создание ветки | Durable OperationKind/outcome и восстановление результата при retry нужны только branch-сценарию. OPEN. Критерии всех трёх gates — [Snapshot](./world-domain-patches-snapshots.md) и [Time §48](./time-domain.md) |
| Actions → advance consumer | Prepared положительная duration игрового действия; стоимость/классификация остаётся Actions. Technical zero Physics/edit не запрещается этим правилом. Общий Actions DONE не нужен pure Time API |
| Time → Physics external agreement B/C | Accepted point/interval/capture semantics, seconds conversion и capture=start; затем actual runtime read evidence перед dependent activation. Calendar grammar не prerequisite Physics duration. Draft Time types пока не разрешённые imports |
| Time → GEN | Public read/prepare contracts; same-base time section и domain effects передаются Snapshot. Exact invocation/operation identities согласуются отдельно; не добавлены NodeIds/CALL edges. Time не содержит dispatcher, scheduler или чужие CRUD |
| Time/World → consumer migrations | Explicit disposition current_tick, increment_tick, generic World writers/bundle и per-tick Regions/Needs/Rest rates. Legacy removal после verified conversion/caller closure, не по наличию нового файла |

Runtime acceptance позднее требует **конкретных** ready Time state/read/handler + применимой Snapshot composition, adopted consumer contracts и отдельного code authorization. Проверки: precision roundtrip/overflow, concurrent advances, retry/unknown commit, cancellation, branch/restore/calendar history, atomic time+effects+применимая continuation и отсутствие hidden writers. Эти future proofs не маркируются DONE по T6 или tests другого owner.

### 10.5. Матрица параллельности и следующая команда

| Можно параллельно | Условие / stop boundary |
|---|---|
| TIME-T3A core review и TIME-T2 World calendar design | Общие принятые units сохраняются; один writer Time-плана. Calendar grammar не блокирует core arithmetic |
| World calendar agreement и Snapshot Time state/init/acceptance agreement | Раздельные owner files, обмен exact evidence. Snapshot не владеет календарной арифметикой, Time не владеет commit |
| Time/Physics foreign review и совместный GEN design | Не объявлять draft accepted, не начинать dependent bindings; numerical Physics laws и Time state writer не смешивать |
| Time design и GEO/Spatial/GEN-BAKE-READ base path | Time не новый prerequisite initial bake/root/base reads. Runtime time-dependent consumers получают свои local gates |

Файловые пересечения будущей реализации: World model/settings/resolver/bundle; Snapshot section registry/composition; Physics source contracts; GEN call contracts. Для каждого общего файла один owning writer, соседние агенты предъявляют contract requests. Сейчас меняется только эта карта; незавершённый time-domain.md сохраняется.

**Команда Time owner:** «Продолжи time-domain.md §§17–18: предъяви A1/A2/A3/A5, не переоткрывая принятые §1/A4; закрой по отдельным slices World calendar projection и Snapshot state/init/acceptance agreements. Различай public prepare, internal bound append и durable accepted result. Уточни exact errors/imports и legacy migration; затем T6 review/T7 приёмка. Pure arithmetic не ждёт calendar grammar или полного Physics/GEN/Snapshot. Stop: документальный freeze proposal, без кода/DDL/ports/nodes/cutover; межплановые изменения отдельными предложениями».

**Проверка v6.9:** общий hard-edge реестр §5 + §10.3: 98 рёбер / 67 вершин (пересчёт 2026-11-06); базовый граф и обе отдельные cutover-альтернативы ацикличны. Все 9 новых Time aliases имеют статусные строки; 12 внутренних рёбер отражены в Mermaid. External handoffs остаются пунктирными contract requirements. Mermaid render и runtime не проверялись; GRAPH-AC остаётся OPEN.

## 11. LOD-SIM-1 — общий LOD Handoff и проверка неизменности мира (v6.10, 2026-11-03)

**Owning-план:** [LOD-SIM-1](./lod-simulation-handoff.md). Статус **DRAFT / ARCHITECTURE REVIEW**: пользователь согласовал принцип общего канонического мира и сохранения ключевых инвариантов при разной детализации, но **не** конкретные LOD-контракты, классы, приоритеты, численные допуски или код. Этот трек не превращает PHYSICS-1 в LOD Core, а общий LOD Core — в DAG/Spatial/Snapshot оркестратор.

**Аналогия с bake:** light/full формируют L0 при разном coverage, detailed bake уточняет L2 из одного источника; runtime FAR/MEDIUM/NEAR изменяют также частоту и численную точность. LOD read/projection не пишет Snapshot. Активным процессам отдельно нужна поддерживаемая continuation state, а не только уже опубликованные последствия.

### 11.1. Proposed gate slices (не часть принятого hard-edge реестра §5)

| Gate LOD | Owning-результат | Status / external seam |
|---|---|---|
| **LOD-A0** | Reuse/AS-IS inventory: LazySim, bake, Time, Physics, Spatial, Snapshot, GEN | OPEN; read-only можно сейчас |
| **LOD-C1** | Typed generic consumer, три оси LOD, ownership/invariants, exact errors + POJO/file map | OPEN после A0; joint review |
| **LOD-P1** | Policy, causal significance, hysteresis, cadence/budget и Time binding | OPEN после C1; exact Time foreign agreement |
| **LOD-H1** | Generic handoff state machine/commit barrier/continuation; domain transforms остаются у owners | OPEN после C1; PH-HANDOFF, Snapshot/Time agreements |
| **LOD-V1** | Контрактные валидаторы, negative cases, proof of invariant equivalence | OPEN после P1 + H1 |
| **LOD-R1** | Будущая first-consumer runtime/E2E приёмка (water-first кандидат) | BLOCKED: V1 + concrete accepted PH/Snapshot/Spatial/Time/DAG contracts |

```mermaid
flowchart TD
    A["LOD-A0 inventory"] -.-> C["LOD-C1 common contracts"]
    C -.-> P["LOD-P1 policy/scheduling"]
    C -.-> H["LOD-H1 handoff"]
    P -.-> V["LOD-V1 validators"]
    H -.-> V
    V -.-> R["LOD-R1 first runtime E2E"]
    T["Time: coherent interval"] -.-> P
    T -.-> H
    SN["SN-RUNTIME: accepted effects/state"] -.-> R
    SP["SP-3S / SP-4R: pinned reads"] -.-> R
    PH["PH-LOD / PH-HANDOFF + ready solver"] -.-> R
    GEN["GEN: concrete node binding"] -.-> R
```

Все стрелки в §11.1 — **draft prerequisites/agreements**, а не принятые hard edges §5. После review owner-а только подтверждённые обязательные связи добавляются в единый реестр §5 и пересчитываются cycles/статусы. **Текущий hard graph §5 + §10.3 неизменён: 98 рёбер / 67 вершин (пересчёт 2026-11-06)**; LOD-ветка пока не входит в count. Не объявлять LOD-R1 prerequisite для initial GEN-CUTOVER, GEO G10-A, SP-PACK/base reader или Snapshot core.

### 11.2. Параллельность и локальные блокировки

- LOD-A0/reuse и архитектурные исследования P1/H1 могут идти параллельно PH-ARCH, Time, GEN-P0 и SPATIAL без production edits. LOD-C1 фиксируется до exact P1/H1 signatures.
- PH-HANDOFF остаётся **численным процессным** владельцем Physics; generic LOD-H1 задаёт только общую процедуру переключения. Не переносить Physics process state/continuation трансформы в generic LOD и не создавать отдельный storage.
- Для LOD-R1 требуется доказанный snapshot-aware read, applied world revision, согласованный world Time, конкретные domain effects/continuation writers и DAG contract. `PH-AGG-RUNTIME`/`PH-LOCAL-RUNTIME` — future acceptance aliases PHYSICS-1, не готовые implementation steps.
- Не синхронизировать LOD только по расстоянию: приоритет и наблюдаемость включают активные causal processes (дорога A→B, волна, пожар). Нет silent materialization/re-solve события, double commit, unbounded Grade/SQL fallback или зацикливания при пороге.

**Следующий допустимый шаг:** LOD-A0 static inventory и совместное решение LOD-C1 boundary/typed contracts. **Stop:** без кода, новых POJO/enum, DAG-ноды, domain writer, принудительного изменения existing PH-ARCH/Time/Snapshot или утверждения runtime готовности. Правки нормативных границ сначала принимаются в owning-планах; WORLD-PLAN-GRAPH-1 синхронизируется после них.

**Проверка v6.10:** добавлен draft LOD трек и обратные ссылки без изменения hard-edge реестра. Markdown/Mermaid/ссылки и static graph должны быть проверены; implementation/runtime evidence отсутствует, GRAPH-AC остаётся OPEN.

## 12. Очередь работ на 2026-12-22

**Первый приоритет — SC-G0.** Три направления реализации можно вести параллельно до указанных точек интеграции. Локальные результаты и ограничения приведены в §5.3. Открытый вопрос о публичной ошибке чтения относится к конкретному стыку. Порядок CALL и границы попытки сохраняются.

| Ветка | Ближайшая работа | Где требуется интеграция |
|---|---|---|
| Engine и TX-VALUES | Параллельно провести независимую проверку RT-01–03, устранить замечания 18/03 и перепроверить 2C по §5.3. Исправить проекцию RegistryKey с сохранением исходного типа. | Проверить с Artifacts и Source реальные типы входа, результата и отказа при CALL, RETURN и restore. Для приёмки TX-VALUES доказать атомарное хранение свидетельств и привязку конечного ответа. |
| Artifacts и Source | Исправить три P1 и пять групп P2 из §5.3, повторить независимую проверку. Для конфликта дескрипторов учесть решение пользователя после согласования. | Подтвердить доверенный допуск и фактическое чтение всего B. Проверить [два CALL подготовки](dag-multidomain-patch-publication-draft.md#управление-подготовкой-до-попытки-a), их RETURN и отсутствие зависимого вызова при отказе. |
| Snapshot через Publication и TX-K | После локального PASS проверить совместимость схемы и клиентов, защиту K на всех путях вставки и проверку terminal Capture. | На реальных адаптерах с Engine подтвердить резерв A и K, передачу A → A2, последний CAS и чтение исхода после барьера. При занятом K исключить предметный BEGIN. |
| G0 · исполнение на готовых входах | По согласованным контрактам связать режим B и адаптер владельца с допуском A, резервом K, подтверждениями участников, физическим выходом и восстановлением. | Свести шесть входов TX в [Engine §5](dag-transactional-python-node.md#сквозная-проверка). По [правилу жизненного цикла Engine](../rules/engine-lifecycle-tests.mdc) доказать NEW и REPLAY на реальных Engine и SQLite, проверить отмену, потерю ACK, повторную выдачу, стоимость checkpoint и совместимость. До этого SC-G0 OPEN. |
| Source G1, G2, G3 | Использовать результаты инвентаризации §5.3 параллельно с G0. Проверить происхождение B, жизненный цикл защиты и историческое чтение. Учитывать [собственные замечания Source](source-core-remaining-2026-11-24.md). | Перед G4 свести G0–G3 на полном примере. Для G0 [принят пример](source-capture-dag-contracts.md#физические-форматы-первого-примера-g0) с пустой коллекцией, двумя BLOB и отдельным Rw. В G1 дополнительно показать невыбранный mapping. После G4 следует G5. |
| Общая запись | Сохранить §0.2. При изменении общего журнала проверить затронутые пути по TX-K. При изменении режима исполнения проверить совместимость по TX-ENGINE и TX-VALUES. Повторная приёмка локального среза требует доказанного влияния. | [N5](dag-write-nodes-implementation.md) остаётся OPEN. Нужны реальные производители, согласованные секции, регистрация и DI, передача результатов до Snapshot и проверка сценария. Отдельно открыты Physics и production wiring. |
| GEO и Spatial | Параллельно вести публичные контракты GEO, работу над G10-A и оставшуюся интеграцию SP-P2W. Принятые P0/P1 и доказательство SP-H после G10-A нужны SP-P3I. | Публикация SP-P3W ждёт SP-P3I, SP-H, SP-P2 и PACK-ENTRY-CONTRACT. После SP-P3 базовое чтение SP-3 требует также SP-1C и SP-H. Для runtime overlay нужен применимый SN-RUNTIME (§4). |
| Генератор и DAG-TYPING | Параллельно вести GEN-P0, [ответственность операций](generator-dag-transition-responsibilities.md), чтение bake, подготовку поверхности и семейства Cache / Pack / Source. Сверять оставшихся потребителей [legacy](dag-legacy-removal.md#L11) до B1. По принятому срезу пройти GEN-CONTRACTS, затем GEN-PORTS (§0.1). | [Единое переключение](gen-dag-1-post-geo-ws.md) ждёт GEO-ACCEPTED, обязательные сценарии и порты, применимые Pack/Patch/Snapshot и source-version bindings, runtime/session/API continuation, GEN-ALIGN, решение §4.1 и команду пользователя. После него отдельно следуют [B1–B3](dag-typing-1.md) и GEN-BAKE → SN-B-2. |

### Срез на 2026-11-24 — история проверки

Ниже сохранены найденные на ту дату ограничения. Более поздние решения и приёмки §§0, 5.3 и текущая очередь выше имеют приоритет в своей области.

| План | Номер трека | О чём трек | Следующий трек (свой или конкретная внешняя зависимость) |
|---|---|---|---|
| [Source](./source-core-remaining-2026-11-24.md) | АР-2 → АР-3/4 → АР-5 → АР-6 | Композиция исполнения, finalization/prune, configuration, консолидация | Собственная архитектура CHANGES REQUIRED; свести композицию и предъявить целый план. Foreign bindings отдельно; не блокировать Time/Lifecycle завершением Source. |
| [Snapshot](./snapshot-public-methods-contract.md) | BUG-ENUM-01 | Admission direct reuse PatchSet facts | После owning FINAL READY повторить consumer negatives на Pydantic 2.13.4 и 2.14.2. Имеющиеся 19/25 targeted tests и scoped Pyright не закрывают обнаруженный foreign StrEnum failure; полный public apply/ARCH-0 не готов. |
| [Time](./time-domain.md#48-внешние-зависимости-production-интеграции-t4t5-2026-11-03) | T4 / T5 | Coherent read / atomic apply | T4 имеет интеграционное evidence; T5 требует SN-TIME-APPLY и применимого Time/World handler в общем CommitScope. Branch требует отдельного SN-TIME-BRANCH, не historical read. |
| [GEN-DAG Artifacts](./gen-dag-artifacts-node-contracts.md) | prepare_artifact / stage_artifact | Две согласованные роли, проект concrete bindings | ARCH-STAGE и concrete producer → content/format/version → lease issuer → consumer остаются OPEN по сверке 22 ноября. Не регистрировать generic payload или принимать BLOB по умолчанию; это не prerequisite Time/Lifecycle. |

Таблица фиксирует найденные owning evidence, не полную проверку остальных треков и не новую пользовательскую приёмку. Новые междоменные решения остаются у назначенного координатора и пользователя. Общие файлы PatchSet admission, Snapshot mapper/tests и shared validation нельзя считать независимыми параллельными scope без сверки текущего diff. Production-код и owning-планы этим обновлением не меняются.

### Очередь на 2026-11-08 — исторический срез, требует сверки

**После завершения основной очереди:** [LEGACY-POST — поиск оставшихся legacy-путей](./world-generation-post-graph-legacy-audit.md). Трек отложен. При закрытии основных работ координатор фиксирует итоговую ревизию и передаёт её на аудит. LEGACY-POST не входит в условия закрытия основной очереди; локальные проверки legacy у владельцев выполняются в своих срезах.

| Трек | Последнее решение и evidence | Следующая работа |
|---|---|---|
| Water/River / Fields | S1–S4 приняты, S2-FOLLOWUP-ID-1 выполнен. [Отчёт Fields/Encoding](./geo-water-fields-identity-report.md): 64 теста OK на Pydantic 2.13.4. | Учитывать проверенный контракт B в потребителях. |
| [Snapshot](./world-domain-patches-snapshots.md) | SN-TIME-READ используется производственным TimeReader. [Независимая проверка T4](./time-t4-read-verification.md) подтвердила исправление stale rowid и отказ current/pinned при NULL head у SNAPSHOT_APPLY; легальная initial publication читается. | Для T5 проверить Time/World handler в одном CommitScope с CAS. Другие Snapshot consumers требуют собственных acceptance gates; T4 не закрывает SN-RUNTIME или T5. |
| [Spatial](./spatial-distribution-domain.md) | [F6 ACCEPT](./spatial-f6-finality-report.md): DAG+Pack F1–F5 прошли 2/2 интеграционных теста на двух БД, включая FAILED/COMPLETED, reopen, CLOSED/finalized/release и сохранность чужих holds. | Использовать F6 как evidence проверенного среза SP-P2W; это не автоматическая приёмка всего SPATIAL, production binding или deployment. |
| Time | [Независимый повторный review T4](./time-t4-read-verification.md) подтвердил исправление P1/P2 на `8d6e6785`: Time 51/51, SnapshotCore 178 (1 skip), Pyright 0 по 11 файлам. | Следующий T5 — связать Time state и эффекты с target publication в одном CommitScope, доказать rollback и retry; общий Time freeze не закрыт. |
| Physics | Подготовительный Physics I0 и общая маршрутизация прошли [совместную техническую проверку](./artifacts-d2-physics-i0-joint-verification.md). | Production I0 требует конкретной точки вызова и execution correlation. |
| Artifacts | D2 и совместная маршрутизация технически приняты по [отчёту](./artifacts-d2-physics-i0-joint-verification.md). SnapshotCore: 176 тестов, один skip, logging 28/28. | Учитывать этот результат при интеграции. Статус пользовательской приёмки фиксирует владелец. |
| [API-1](./api-1-transport-boundary.md) | Проверено покрытие полей storage и wire. Climate C1 содержит девять scalars, десять после переноса lapse. | Сопоставить вход каждой операции с версией и выходом владельца, включая presence/aliases. |
| [GEN-BAKE-READ](./generator-public-bake-reads.md) | Архитектура публичных domain readers принята (§15); исправленный пакет D1–D7 предъявлен в §17.10.4, **не принят**. Это не production methods. | Получить решение пользователя, затем R1/R2 и последующие R3–R5 **по применимым read operations**. Handoff light, full L0+C23, named и coordinate terrain — §17.10.3; accepted I/O/E → GEN-CONTRACTS, проверенный binding → GEN-PORTS. |
| [GEN-SURFACE-PLAN](./generator-public-surface-planning.md) | Target `ISurfacePlanningPipeline.prepare_surface_plan` и граница surface planning/domain вычислений зафиксированы как требования; exact capture, I/O/E, DI и вся реализация §7 OPEN. | Согласовать capture/prepare, source/freshness и error contracts; затем по отдельному разрешению реализовать и проверить единый public pipeline. Соответствующие preparation-ноды GEN получают contract/binding handoff отдельно от read-ноды и без скрытой оркестрации. |
| [GEN-DAG / GEN-CONTRACTS / GEN-PORTS](./gen-dag-1-post-geo-ws.md) | DT-A реализован; совместный GEN-P0 и карта `node → public domain operation` обсуждаются. GEN-CONTRACTS не принят, GEN-PORTS BLOCKED; GEN-BAKE-READ/GEN-SURFACE-PLAN не равны готовым методам. | По каждому выбранному NodeId утвердить свой public domain contract, затем принять executable read/prepare/CRUD binding и нужные Patch/Snapshot handlers. Только после локальных gates и GEO/cutover prerequisites переходить к production; Q13 OPEN. |
| [DAG invocation и bake admission](./dag-invocations-bake-admission.md) | Итог ревью R6 на 7b6104d7, полный набор 392/392. | Далее R7 по условиям owning-плана. |
| [ERROR-CONTRACTS-1](./error-contracts-1.md) | GEO D1 №1–3 принят; Snapshot D1 metadata принят и реализован. Поправка C0-3 / VARIANT-1 (`VariantSegment(branch: ModelIdentity)`) принята владельцем 2026-11-08 и согласована с текущей реализацией. | GEO предъявляет D2 evidence; другие Snapshot producers требуют отдельной миграции. VARIANT-1 закрыт; TC-22 и остальные локальные D2/I0 остаются открытыми без глобального блокирования независимых доменов. |
| [LOD](./lod-simulation-handoff.md) | §11 учитывает draft и открытые вопросы coherent capture, continuation и неизменности мира | Продолжать согласование с владельцами первого consumer. Конкретные зависимости runtime уточняются по сценарию |

Предложения новых bindings в этих планах не меняют hard-edge реестр автоматически. Исторические команды §9.3 для приёмки I1/B, preflight P1-A и проектирования уже принятой карты Physics заменены этой очередью.

Техническая приёмка Artifacts D2, подготовительного Physics I0 и общей маршрутизации завершена. [Совместный отчёт](./artifacts-d2-physics-i0-joint-verification.md). Первый binding Time TL-B / PROJECT также принят. [Отчёт PROJECT](./time-log-project-report.md).

**Обновление 2026-11-08 после `6b256003`:** F6 и повторная проверка T4 завершены отдельными отчётами; старое указание «можно брать параллельно» утратило актуальность. Следующие срезы определяют owning Spatial и Time, с отдельными contract/acceptance gates. F6 не закрывает весь SP-P2W, а T4 — T5. **Следующий срез Time/Snapshot — T5:** зафиксировать production handler и путь записи до общего commit, включая CAS conflict и повтор по operation_id. Параллельно можно проверить перенос ExecutionInteraction по [плану декомпозиции DAGEngine](./dag-engine-domain-decomposition.md) до следующего переноса.

### 12.1. Параллельная работа по срезам на 2026-11-06

Далее сохранены результаты ревью и решения на указанные даты. Действующая очередь приведена в таблице §12 выше.

| План | Номер трека | О чём трек | Следующий трек или внешняя зависимость |
|---|---|---|---|
| GEO | River diagnostics, подготовка D1 | Digest разобран и первый эталон обновлён, 3 регрессии OK. | Согласовать тип River diagnostic и persisted boundary для оставшихся отказов riverPrepare. |
| Physics | PS-ERROR-1 D2 / P2 | P2 прошёл независимую перепроверку. | Отдельное решение по D2. |
| Spatial / World Pack | SP-P2W / F3 | Карта принята. [Минимальный срез](./spatial-f3-implementation-report.md) добавил стабильный store_id. | Верификация identity, затем production F3. |
| DAG / Pack | F3 вход identity | F1/F2 проверены ранее; добавленный get_store_id требует отдельного прогона. | Reopen, два соединения, разные БД и совпадение с stop intent, затем Pack F3. |
| Time | T3-A / T3-C, подготовка T4 проверена | Арифметика, календарь, World settings, чтение через закреплённые тестовые источники. | STANDARD для 1–3 часов по owning-плану уже согласована и реализована. Production T4 ждёт SN-TIME-READ, T5 — SN-TIME-APPLY, ветвление — SN-TIME-BRANCH. |
| Snapshot | 4D2 / CAS rollback trace | transaction_outcome отделяет сравнения от подтверждённого rollback. | Независимо проверить исправление и случай ошибки rollback. |
| ERROR-CONTRACTS-1 | D2 GEO / Snapshot / Physics | Пять GEO-сценариев и Snapshot metadata проверены. Physics D2 предъявлен. | Каждому срезу — своё ревью и отдельная приёмка. |

API-1 ведёт пользователь. GEN-BAKE-READ после решения по D1–D7 переходит к проектированию R1/R2 по операциям.

### 12.2. ERROR-CONTRACTS-1: горизонтальные gates (v6.14)

**Прикладные зависимости на 6 ноября.** Для следующих River producers нужен scoped D1. Исправление Snapshot rollback trace предъявлено. Artifacts D1 принят в своём направлении и содержит exact freeze F06/F05; D2-1 уже изменяется в рабочем дереве, независимая подготовка logging выделена параллельно. Это не evidence Done. Карта Pack F3 принята, production F3 следует после проверки нового входа store identity. Зависимость F3 от исправления cancel/GC вводится только при подтверждении соответствующего caller в F3.

| Локальный consumer-gate | Непосредственные prerequisite | Что не следует требовать |
|---|---|---|
| **EC-C1 shared core** | Принятые ERROR-CONTRACTS A0 (exact shared file map + полный checkout-backed direct/transitive impact register), C0 (generic contracts, runtime admission, Pydantic version strategy); **если C1 несовместим, scoped D0/D1 каждого реально ломаемого consumer уже приняты** | Завершённые GEO, SPATIAL, Snapshot, GEN-DAG или D0/D1 **незатронутых** доменов. |
| **EC-D2 конкретного домена** | C1 + принятое D0/D1 **этого** домена; для direct consumers несовместимого C1 — D0/D1 приняты **до C1**, для независимых — до их D2 | Новый POJO/enum при достаточном existing; повторный freeze POJO; завершённые D2 остальных доменов. |
| **EC-quick-migrate после несовместимого C1** | Полный перечень непосредственно затронутых callers/carriers/re-exports из A0, принятые до C1 scoped D0/D1, targeted regression **до публикации общего C1/D2** | Временная V1-совместимость, вторая схема `FieldPathError`, сломанный промежуточный master, долгоживущая архитектура либо ожидание глобальной миграции. |
| **EC-I0 затронутой границы** | D2 релевантных producer/consumer, реальные mapper/sink/transcript/DAG correlation tests; **до эксплуатации**, если D1 требует обязательных event/audit sinks | Глобальный `ERROR-CONTRACTS-1 DONE`, когда независимые domain migrations ещё не требуются. |

**Обратная ссылка и SoT:** этот раздел — навигация к [ERROR-CONTRACTS-1 §6](./error-contracts-1.md#6-порядок-согласования-и-реализации). Exact type mappings, status, договорённости о логах и критерии приёмки принадлежат только owning ERROR-CONTRACTS/D0/D1; граф не устанавливает новый порядок реализации независимых функций.

### 12.3. Artifacts — миграция cancel и GC после C1

**Исторический снимок до технической приёмки 2026-11-08.** Ниже сохранены исходные prerequisites и задания; текущая техническая приёмка D2 и подготовительного I0 отражена в §12 и [совместном отчёте](./artifacts-d2-physics-i0-joint-verification.md).

По [уточнённому отчёту](./world-domain-snapshot-rollback-trace.md) семь ошибок cancel возникают в leaseStore.py при создании причины, одна ошибка GC — в artifactGc.py при упаковке исходного отказа удаления. Это два producers. Владелец — artifact lifecycle.

| Шаг | Вход | Результат и передача |
|---|---|---|
| Scoped D1 cancel/GC | Классификация F06/F05 в ERROR-CONTRACTS и trace обоих callers | Определить тип управляющей причины для OperationCancelled.reason и технического отказа для GcReport.failed. Уточнить хранение terminal результата и logging. |
| D2 cancel | Принятый D1 cancel | Мигрировать producer, DTO, OperationTerminalCodec и consumers одним срезом. Проверить запись и восстановление terminal, семь исходных сценариев. |
| D2 GC | Принятый D1 GC | При ошибке physical delete вернуть failed candidate и записать GC_FAILED. Проверить повтор и сохранность catalog/holds по существующему контракту. |

Последующая проверка snapshotCore должна подтвердить устранение исходных восьми ошибок и оценить typing gate. Это отдельный результат от проверки rollback trace.


### 12.4. Artifacts D1 — граница D2 / EC-I0 после ревью 7217ad92

[Owning D1 §9](world-domain-artifacts-cancel-gc-d1.md#9-trace-и-доставка-причины--уточнение-d1) определяет локальный EC-I0 artifact logging **внутри рабочего среза и приёмки D2**. D2 реализует DTO/producers, семантические методы существующего ArtifactLifecycleLog и регистрации route/transcript. Локальный I0 отдельно подтверждает настоящий sink/transcript, traceback, failure correlation и отсутствие дублирования owning emit. В отчёте результаты D2 и локального I0 перечисляются раздельно.

Это не закрывает общий EC-I0 или эксплуатационную готовность отсутствующей production binding. Перед эксплуатацией конкретного entrypoint остаются обязательными назначение runtime/infra root-cause owner, фактическая корреляция и проверка domain/DAG lifecycle без дублирования причин. [D1 §11](world-domain-artifacts-cancel-gc-d1.md#11-принятое-направление-reuse-инфраструктуры-и-доменные-адаптеры-ошибок-и-диагностики) задаёт границу владения. Глобальный ERROR-CONTRACTS DONE не становится prerequisite локального D2. Новая общая инфраструктура и массовая унификация не вводятся. Исторический статус на момент ревью 2026-11-06: D2 и локальный I0 ещё не выполнены. **По техническому отчёту 2026-11-08** локальный D2/подготовительный I0 и общая маршрутизация проверены; эксплуатационный production I0 и пользовательская приёмка остаются самостоятельными gates.

### 12.5. Независимая сверка 2026-11-06

[Отчёт проверки, границы доказательств, задания владельцам и команды](./world-generation-plan-dependency-graph-review-2026-11-06.md). Проверенный HEAD: `a15e502eeb87fe1c51994a08ce0bf1e42071b241`. Структурная проверка: 86 + 12 = 98 уникальных рёбер, 67 вершин, обе отдельные cutover-альтернативы ацикличны. Это датированное evidence, не приёмка implementation. GRAPH-AC остаётся OPEN: полный legacy/caller audit и Mermaid render не выполнены; у Time не найдена Markdown-обратная ссылка на граф.

**Синхронизация 2026-11-08:** отсутствовавшая на HEAD `a15e502e` обратная ссылка Time добавлена в owning `time-domain.md`, а `time-domain` включён в обязательный `owners`-список §7.2. Исторический verdict ревью 6 ноября не переаттестовывается; `GRAPH-AC` и `LEGACY-AC` остаются OPEN до полного повторного прогона.

**Точная передача finality:** проверенные F1/F2 → проверка нового store identity → Pack F3 (durable CLOSED, без release) → DAG F4 (durable finalized и terminal replay) → Pack F5 (release по перечитанному finalized) → F6 (две БД, recovery/retention) → отдельное разрешение production binding. Карта F3 принята; реализация одного get_store_id не закрывает F3. Эти локальные шаги уточняют SP-P2W, не заменяют SN-STAGE.

**Покрытие машинной проверки:** §5 и §10.3 — действующие hard-edge реестры. §11.1 и пооперационные предложения GEN-BAKE-READ §17.10.3 остаются proposals и не включаются в hard count. Локальные F1–F6, EC-D2/I0 и определения внешних портов проверяются семантически: численный PASS сам по себе их не проверяет. Предложение владельцу Time — добавить обратную ссылку; owning-файл этой сверкой не меняется.


### 12.6. Проверка готовности параллельных доменных треков — 2026-11-06

Пользователь разрешил запускать реализацию только готовых независимых треков. Проверены owning-планы и текущий diff; разрешение не заменяет отсутствующий доменный freeze. Новые общие error-механизмы не создаются.

| Трек | Фактическая готовность / запуск | Чего не хватает |
|---|---|---|
| Artifacts D2-1 cancel | Уже выполняется другим исполнителем в рабочем дереве; не запущен повторно | Итоговые tests/evidence и контрольная точка D2-1. Наличие diff не равно Done |
| Artifacts подготовка D2-3 | Выполнена параллельно по 4 независимым logging-файлам; 21 logging-тест OK | Полный D2-3/локальный I0 после D2-2: реальный emitter/failure/cause/correlation; предварительная маршрутизация не закрывает этот gate |
| Artifacts D2-2 GC | Не запущен: общие manifest, models/codec/staging/typing tests с активным cancel | Завершение и контрольная точка D2-1, затем единый локальный GC contract slice |
| River diagnostics D2 | Не запущен | [Owning D1](geo-river-routing-diagnostics-d1.md): принятие D1, exact Planning carrier без «например», codec IDs/shape compatibility, downstream disposition/reporting handoff, атомарная карта команд/Done |
| Physics PS-ERROR D2 | Уже реализован; независимое P2-review сообщает 71/71, повторная реализация не нужна | Отдельная пользовательская приёмка; I0/execution/storage/production bindings остаются самостоятельными gates; для следующего implementation scope требуется собственная exact step/file/test map, которой аудит здесь не выявил |
| Time diagnostics | Уже реализованы resolve_world_time_settings, CalendarFieldIssue и collector; owning evidence 29 Time + 14 resolve | Production binding и SN-TIME-READ/APPLY/BRANCH по owning §48; предыдущие записи графа о неготовности runtime resolver и STANDARD устарели |
| Time TIME-LOG §47 | Архитектура принята, реализация не запущена | Нет атомарного implementation шага с полным набором точных команд/files/Done; §47.3 привязывает integration checks к будущим bindings. Общие loggingConfig.py/generationLogging.py сейчас принадлежат подготовке Artifacts; до запуска согласовать владельца правок |

Одновременные правки общих coreManifest.py и loggingConfig.py/generationLogging.py выполняет один владелец соответствующего среза. Данный запуск не добавляет Time/Physics routes поверх активного artifact logging writer и не стартует Pack F3 под видом error-domain migration. Для новых внешних треков требуется собственная принятая exact map. Статусы и проверки здесь — ограниченный readiness audit, а не новая приёмка доменов.


## Инвариант миграции диагностики: runtime не меняется (2026-11-06)

**Прямое требование пользователя, обязательное для error/logging треков этого домена:** новые типы ошибок, доменные адаптеры, collectors, события и logging integrations не должны переписывать текущую логику runtime. Условия fallback и продолжения обработки не меняются.

- Сохраняются существующие условия допустимости default/None, fallback и выбора альтернативного результата, продолжения batch/независимых проверок, отказа и распространения исключения. Нельзя ужесточать или ослаблять их из-за нового типа диагностики, severity, наличия лога или удобства нового адаптера.
- Сохраняются вычисленные значения/UID, порядок и условия доменных действий, права на запись, commit/rollback, cancellation и retry. Диагностика отражает фактический исход; не становится новой причиной выбора исхода.
- В POJO/import-цепочках переиспользуются ResolveContext/ResolveReport: blocking issues и continuations не смешиваются; collect_only меняет только эмиссию, а validate_only сохраняет принятую политику соответствующего режима. Разрешённое runtime-продолжение не превращается в blocking error после миграции.
- До переключения producer закрепить characterization текущих сценариев: обычный успех, штатный default/None, разрешённый fallback/continuation, blocking отказ и независимая последующая обработка. После переключения сопоставить значения, эффекты и outcome; допустимы только согласованные изменения формы/доставки диагностики. Изменение диагностики в fingerprint проверяется отдельно и не оправдывает изменение доменного payload/маршрута.
- Исправление сломанного конструктора диагностики должно восстановить уже предусмотренную ветвь, а не сохранять случайный TypeError как доменную политику. Где текущая поломка мешает получить результат, evidence берётся из утверждённого доменного контракта, фактов до сбоя и адресных тестов; новый fallback не придумывается.
- Если для реализации требуется изменить runtime-условие, это **отдельный явно согласуемый поведенческий срез**: зафиксировать расхождение и остановить зависимую правку. Не вносить его попутно под названием error migration или logging. Отрицательная проверка нового диагностического контракта не расширяет область перехвата операционных ошибок.

Приёмка каждого затронутого шага включает evidence сохранения runtime-семантики. Это ограничение миграции ошибок и логов, а не запрет ранее согласованной самостоятельной функциональной разработки домена. Статус реализации и пользовательская приёмка этим пунктом не изменяются.


### Уточнение обновлённых треков — 2026-11-06

Предыдущая readiness-таблица §12.6 — датированный снимок. После него появились [TIME-LOG implementation-план](time-log-implementation.md) со срезами TL-1…TL-3 и карта следующего Physics I0 в owning physics-spatial-dynamics.md; River D1 дорабатывается в рабочем дереве. Поэтому прежнее «нет карты» для Time/Physics не является текущим выводом: теперь нужно ревью готовой карты и предусмотренные ею решения. River по заголовку остаётся предложением до согласования. В рабочем дереве уже присутствуют изменения Artifacts GC (DTO/emitter/producer/tests); прежнее «D2-2 не запущен» устарело, но наличие diff не подтверждает Done/приёмку. Чужие code diffs настоящей документальной синхронизацией не менялись.

Обязательный инвариант сохранения runtime добавлен в ERROR-CONTRACTS, owning Artifacts/Snapshot, GEO/River, Physics, Time/TIME-LOG, Spatial/Pack, DAG и GEN-BAKE-READ. Он распространяется на каждый их error/logging срез независимо от параллельного выполнения; новые ошибки не меняют fallback или продолжение обработки. Статусы закрытия подтверждаются только собственным evidence трека.


## Решение пользователя: без legacy-компонентов — 2026-11-07

**Состояние Water/source перед реализацией S3 (история):** S2 принят, S3 открыт. Параллельно доступны A (source schema и shape 60008), B (подготовка storage-части Pack) и C (подготовка codec/retention проверок). Совместная проверка Pack следует за A, запись целевых fixtures — за A+B. Владельцы файлов, команды и критерии передачи результата указаны в [плане S3](geo-water-diagnostics-source-d1.md#s3-после-приёмки-s2--параллельные-треки).

Результат следующего среза: [Water diagnostics / source D1](geo-water-diagnostics-source-d1.md) подготовлен на приёмку; это предложение конкретных Water facts, source/Pack admission и границ отказа/reporting, не разрешение River/Water production cutover. Общие материализаторы и оба режима доставки переводятся целостно, без legacy ветки. Time TL-R реализован отдельно: server route time/operations, 24 logging/generation tests OK; Time transcript registration не добавлялась по согласованному §5, TL-B остаётся отдельным. [Time evidence](time-log-implementation.md#5-отдельная-регистрация-tl-r-после-независимого-среза).

Итог Time: TL-1…TL-3 реализованы в шести новых файлах; 36 unittest OK. Production typing 0 errors; общая область с tests/time содержит 320 ошибок в неизменённом test_time_core.py, поэтому общий typing gate не закрыт. [Evidence и дальнейшие TL-R/TL-B](time-log-implementation.md#evidence-реализации-tl-1tl-3). Runtime wiring не менялся.

Проверка исполнения: Time TL-1…TL-3 разрешён командой пользователя «Делай». Planning/source P1 требует дополнительного freeze concrete water diagnostics и их регистрации: текущий River D1 не определяет замену старого water_issue/source admission. Подробности и воспроизведённый baseline 24 tests / 11 errors / 5 failures — [River D1: проверка допуска P1](geo-river-routing-diagnostics-d1.md#проверка-допуска-planningsource-p1-после-команды-делай). Это независимый от legacy блокер; River D2 и production P2 не запускать до закрытия зависимостей.

Для текущего перехода внутренних error/logging и Planning/source контрактов используется один целевой контракт. Не создавать старые декодеры, compatibility adapters/re-exports, двойные readers или параллельные версии компонентов. Действующих потребителей переводить вместе с контрактом; тестовые fixtures обновлять или пересоздавать. Суффикс v1 сам по себе не означает legacy и не требует ни поддержки старого формата, ни косметического переименования.

Для Planning/source P1 проверяются целевая schema closure, явный diff lock, encode/decode и согласованность fingerprint; поддержка прежнего внутреннего source wire не является критерием Done. Изменения bytes объяснять, а не скрывать регенерацией эталонов. Runtime, условия fallback и продолжение обработки сохраняются.

Это решение не отменяет отдельное требование docs/tz_world_snapshot.md §20 к читаемости snapshot-оболочек и доменных секций. Если переход затрагивает именно эту границу, отдельно показать пересечение; не распространять её автоматически на внутренние контракты движка. Код и сохранённые пользовательские данные этой документальной правкой не удаляются. Остальные gates согласования и реализации сохраняются.
