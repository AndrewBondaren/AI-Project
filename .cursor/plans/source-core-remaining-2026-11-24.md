# Source: остаток архитектуры на 2026-11-24

## CURRENT — ядро и контракты, 2026-12-13

**Решение пользователя по capture-finalize.** Общая атомарная запись принадлежит Publication core. Source отвечает за семантику capture, проверки identity/revisions и собственные строки. [Внутренний проект](source-core-capture-prune-configuration.md#контракт-source-для-capture--2026-12-13) определяет результат, наблюдение и методы хранения. [Пакет междоменной сверки](source-core-public-boundaries.md#обмен-через-публичные-методы) требует только публичных методов через DAG. Предложения не приняты. Открыты конкретные foreign types, способ согласованного чтения и атомарного применения, приёмка. Нижние статусы ревью фиксируют состояние до этой дельты.

**Независимое ревью плана — CHANGES REQUIRED.** Пользователь передал пять findings из видимого review-чата. После них внесены авторские исправления: module suffix открытых pipelines сохранён внутри отдельных папок; after-graph checker возвращает tuple issues (failure собирает runner); лишний SourceRevisionTransitionBuilder исключён в пользу next_revision; scoped finalizer recipe заменён текущей materialized composition; дополнены пропущенные declaration/inspector/store/backend/helper карточки. Это не повторный independent PASS. Остаются собственные OPEN: full transitive roster, exact SourceContractInspector schema diagnostics/signature, finalizer revision-observation check и constructor/executable binding; внешние capability/IO типы отдельно. До закрытия собственных gaps и повторной приёмки переход к новой реализации не обоснован.

**Обязательное представление архитектуры по требованию пользователя:** [каталог классов, методов и POJO](source-core-class-method-pojo-catalog.md). Для каждого класса — описание/ответственность, отдельная папка; для каждого метода — назначение, ссылки на Input/Result/Error POJO и ответственность; для POJO — описание полей и местоположение. Критерии проверяют обязанности и отсутствие запрещённых effects. Existing и целевые пути различаются; код этим документом не переносится. Каталог задаёт актуальное целевое размещение, прежние module paths остаются baseline до согласованного relocation.

Повторное независимое ревью: 1/2/5 PARTIAL, 3/4 CLOSED. Следующая авторская дельта: witness-only финализатор удалён из current architecture/public/matrix; stale dependency revision builder удалена из §9 mutation/matrix. Предъявлен [SourceContractInspector](source-contract-inspector-design.md) с typed declaration diagnostics, pure `check_capture_revisions` в capture-prune CURRENT, дополнены nested path/error/format collaborators. Это проекты на проверку, не независимое закрытие findings. Ещё нужны full finalizer constructor/signature и store/backend/transaction nested graph. Уточнение writer claim: historical trace вызывает store.append → backend.verify, не nested backend.write; двойной claim не доказан как его дефект. Actual backend.write владеет claim, поэтому будущий nested вызов под claim finalizer запрещён. Доступность existing transaction API не равна готовому Source atomic binding.

Поручение пользователя: актуализировать план корректной архитектуры ядра; внутренние контракты — ответственность Source 2, внешние уточнения передаются чату «Source: ноды и интеграция в DAG» (`01a26ac8-c246-7ed2-85a5-30797fa632ad`). Пакет отправлен 12 декабря. Это канал уточнения, не переназначение координатора из AGENTS.md и не принятие чужих контрактов.

Результат — работающее ядро Source и локальная интеграция конкретных public owners через DAG. Генератор, production cutover и вся миграция потребителей не prerequisites локальной интеграции. Порядок сохраняется: полная собственная архитектура АР-1…АР-6 → приёмка → последовательная реализация по основному плану. Выбор READ для объяснения materialized boundary не назначает первую implementation-операцию.

Сверка 12 декабря: базовые values, два encoding-модуля, atomIndex и четыре checker существуют; пять public proof owners, collector и mutation/prune runtime в проверенных Source каталогах отсутствуют. Повторный запуск Source suite — 56 tests OK; пять модулей проверенных примеров review-checklist — 66 tests OK, включая shared error typing. Это авторская regression, не полный Source typing или независимая приёмка архитектуры.

| Шаг в существующей очереди | Собственная работа и точный выход | Gate |
|---|---|---|
| АР-1 proof | Свести request checker → transform → original origins → materialized collector → result для пяти owners. Internal collector/signatures — source-x-read-internal-boundary.md; diagnostics — source-core-error-contract.md; occurrence mapping — source-core-occurrence-mapping.md. Не повторять traversal/semantic checks и не вводить scope | Проекты существуют; нужна проверка согласованности и приёмка. Полный public input ждёт owning типов, затем mapping завершает Source |
| АР-2 mutation | Сверить единственный next_revision, transition operands, state/after-graph checks и §9 composition. Appender выдаёт provisional result; resolver не превращает отсутствие terminal в rollback/replay | Pure проекты есть; executable store/runner/resolver signatures зависят от конкретных write/terminal contracts. Не скрывать их Any/callback |
| АР-3/4 capture/prune | Сверить candidate closure, finalizer, preview/confirm и policy; разделить Source relations от foreign authorization/retention | Собственные проекты предъявлены; constructors и permitted nested effects требуют окончательной сверки |
| АР-5 configuration | Проверить historical descriptor/reader compatibility при immutable composition | Выбор lifecycle закрыт; runtime settings CRUD не нужен |
| АР-6 целостность | Для каждого existing/proposed класса связать путь, методы, Input/Result/Error, collaborators, effects и negative responsibility criterion; устранить устаревшие OPEN | Полный checklist и обязательные DAG-критерии; OPEN исключает приёмку соответствующей границы, авторская сверка не independent PASS |

Внешний пакет: (1) exact materialized BLOB/SQL_ROWS IO/error/evidence и lifetime; (2) producer полного перечислимого retained набора; (3) evidence committed witness finalization; (4) owning format values/required edges и full-ref correlation; отдельно (5) write/terminal/recovery, gameplay serialization и prune authorization. Пункты 1–4 нужны полноценной proof operation, пункт 5 — соответствующим mutation/capture/prune operations, не локальному proof вызову. Target acquisition для публикации и production wiring проверяются отдельно. Source после ответа сам завершает public input и evidence→collector mapping; внешний ответ не означает автоматическое закрытие АР-1.

Готовность локальной интеграции: полный принятый Input/Output/Error конкретной операции, реальный public owner и зависимости, nonempty/historical closure и negative incomplete-input evidence, exact typing и отсутствие dependent effects после refusal. Пустой proof, fake collector или internal checker не заменяют это доказательство. DAG family/CALL/registrations/restore находятся у интеграционного агента; Source не назначает nodes и порядок.

Ответ DAG-агента получен 12 декабря: storage ReadableBlobBackend/ContentAddressedBlobBackend.read_verified существует, но не является public materialized IO/evidence boundary; ArtifactReadOpenPipeline/ArtifactRowsReadOpenPipeline остаются proposals. Producer полного retained набора не подтверждён. Witness construction не удостоверяет committed finalization: Source определяет semantics и mapping, transaction evidence согласуется с Publication/storage. Generic physical verify не доказывает foreign format dependencies. Это inventory интеграционного агента, не owning acceptance. Pure internal design продолжается независимо; для materialized evaluation DB guard не нужен, для реального storage IO нужны authority/protection, target holds нужны только соответствующему publication сценарию.

### Адресное уточнение historical capture и внешних контрактов — 2026-12-12

Зафиксировано по поручению пользователя после чтения ответов Artifacts 2 (`01a26a07-7937-7760-8aa6-5121989a619f`) и Publication (`01a26a07-8e4d-7171-8bb2-f48bd3858b5f`). Пакет передан через Source DAG-агента для междоменной сверки. Это требования потребителя и статусы, не принятие новых API, выбор первого implementation-среза или code-go. Source→Pack metadata exchange и publication completion не prerequisites текущей локальной приёмки.

**Подтверждённый предел existing:** generic public materialized BLOB/SQL_ROWS reader и producer полного retained набора не найдены. Есть physical BLOB backend и специализированный защищённый Pack manifest reader; последний нельзя расширять до Source форматов по аналогии. Publication `OperationLedger.read` подтверждает свой persisted operation/publication outcome, но не связь с exact Source witness row. `OperationRecord + SourceCaptureWitness`, construction POJO и generic seal не доказывают finalization. Повторное общее согласование факта отсутствия не требуется: нужны адресные контрактные дельты ниже.

#### Минимальная форма historical trace

Один world W и непустой historical capture C, без latest substitution. Это форма проверяемого сценария, а не существующий capture fixture с доказанной authority.

| Operand | Existing значение / формат | Что требуется подтвердить |
|---|---|---|
| Rw — witness ref | `SourceCaptureRef(W, Rw)`; SQL_ROWS `source.capture-witness` v1, row_count=1 | Exact committed witness row и её canonical full-ref identity |
| Witness | `SourceCaptureWitness(capture_uid=U, world_uid=W, capture_body=Rc)` | Committed immutable mapping U → W/Rc/Rw; произвольный POJO недостаточен |
| Rc — capture body | BLOB `source.capture` v1 → `SourceCapture` | Physical identity/integrity, world и все exact historical mappings |
| Mapping bodies | `SourceBodyVersion`; при наличии collections — `SourceCollectionVersion` и `SourceCollectionBody` | Все bodies capture, а не только выбранных atoms; full ref/revision/descriptor correlation |
| Required format dependencies | Owning decoded values и required physical edges | Exact parent full ref/format/version, admitted content всех достигнутых refs; строки foreign keys сами не ArtifactRef edges |

Полный набор — Rw, Rc, все mapping bodies C и их обязательные transitive format dependencies. SELECT непустого subset того же capture не сокращает этот capture-v1 closure. Для непустого use нужны и SQL_ROWS witness, и BLOB capture; перечень всех будущих generator formats не нужен. Реальные persisted refs и authoritative producer такого historical набора пока не предъявлены.

Существующий семантический body-кандидат остаётся Terrain: `app.dataModel.terrain.terrainRegistryEntry.TerrainRegistryEntry`. `terrain.source-entry` v1 и manifest reuse 17–23 — **проект** из [Terrain dossier](terrain-source-execution-contract-dossier.md), не готовый принятый Artifacts format binding. Terrain предъявляет codec/registration и required physical edges либо обоснованную leaf semantics своего формата. Source не выводит edges из default_material/category/glossary strings и не декодирует чужую schema. Этот кандидат не меняет ранее утверждённый порядок и не требует полной миграции Terrain для текущей аналитической заявки.

#### Обязанности и адресные результаты

| Владелец | Необходимый результат | Статус / предел |
|---|---|---|
| Producer полного набора, назначение через координацию | Enumerable inventory для C до physical reads, consistency/version и retention на весь разрешённый набор; correlated immutable результаты по каждому ref, отказ conflicting duplicates | Concrete public producer/type не подтверждён. Active-held list не доказательство semantic completeness |
| Artifacts с владельцем authority | Protected exact Rw SQL_ROWS read и Rc/body BLOB read: concrete named IO/error, budgets, correlated content, допустимая authority и protection lifetime | Backend bytes capability существует; public дельта отсутствует. Не вводить Source mirror или caller bool protected |
| Source finalization | Own persisted mapping U → W/Rc/Rw, exact committed read и различение unfinalized/absent identity от удалённого retained content | Собственный store/backend проект есть, runtime не найден. Source отвечает за semantics и internal mapping, не за всё foreign storage |
| Publication / storage boundary | Допустимая atomic transaction/committed observation для Source rows и owning error transport | Snapshot publication commit сам не доказывает Source finalization и не становится обязательным capture prerequisite |
| Terrain / конкретный format owner | Accepted concrete body format, immutable decode и required dependencies с ref correlation | Проект Terrain format не выдаётся за actual; полный future-format roster не требуется |
| Source proof owners | После owning ответов завершить пять public inputs и evidence → internal operands mapping; completeness/origins/collector/result/errors | Внутренний контракт — ответственность Source, не DAG и не внешний producer |

Bounded варианты producer для решения координатора/пользователя: **A** — переиспользовать существующего владельца, если он предъявит persisted complete inventory и retention связь (сейчас не найден); **B** — будущая Source capture assembly определяет exact inventory при finalization, согласованный внешний producer сохраняет/материализует его. B — проектная дельта, не назначенный API/владелец и не разрешение реализации. Hidden IO в collector, DAG discovery loop и новый receipt/framework не альтернативы этим требованиям.

#### Ошибки, lifetime и критерии локальной проверки

- Required operand отсутствует в переданном наборе: collector возвращает typed gap; owner формирует proposed `MATERIALIZED_INPUT_INCOMPLETE` через existing `SourceFailure` с original origins. Код ещё не actual enum. Нет successful/partial closure и hidden read; независимые gaps продолжают собираться. Нормативный проект — [error contract §3](source-core-error-contract.md#3-неполный-materialized-input).
- Authoritative negative finalization observation: `CAPTURE_NOT_FINALIZED` по Source semantics. Отсутствие evidence во входе само по себе не является таким observation.
- Подтверждённое physical missing известного finalized content отличается от input gap; mapping в existing `MISSING_BODY` допустим только после согласования owning negative read contract. `OperationLedger.read=None` не доказывает missing witness; blanket OSError → MISSING_BODY запрещён.
- IO, повреждённые persisted rows, unknown outcome и cancellation сохраняют owning/infrastructure transport. `SourceFailure.operation` фиксирована вызванным owner; чужой operation — contract fault, не исправляемый business refusal.
- Готовые immutable materialized values не требуют живого DB guard для pure evaluation. Authority/protection нужны во время реального physical IO; target publication holds и production wiring — отдельный scope.
- JSON restore проверяет форму, но не создаёт authority. Completed invocation не повторяется ради evidence; pending execution должно удовлетворять окончательным input/evidence preconditions. Нового обязательного READ/VERIFY для всякого restored result не вводится.

Критерии: nonempty historical success с exact refs; missing operand без physical-missing подмены; authoritative unfinalized отдельно; known physical missing отдельно; wrong world/ref/body/format correlation; несколько gaps с original group/use positions; SELECT сохраняет full capture closure; VERIFY различает expected/presented; отсутствие следующего dependent effect после отказа. Pure fixtures проверяют вычисления при заданных preconditions, не аутентифицируют persisted finalization и не заменяют real owner integration.

UUID/JSON: конкретного дефекта existing Source POJO не установлено. Адресный повтор `tests.sourceVersioning.test_values` и `tests.sourceVersioning.test_foundation` — 27 tests OK, включая canonical LibraryMemberId UUID admission и JSON round-trip существующих requests/results/errors/capture values. Это не evidence будущих foreign inputs/checkpoint и не перенос Pack blockers на Source. One/All, CALL/state/registration и их принятие остаются у DAG; этот пакет не принимает их за пользователя.

## Актуальная сверка реализации — 2026-12-10

Проверены actual `backend/app/dataModel/sourceVersioning`, `backend/app/application/worldData/sourceVersioning`, поиск Source исполнителей по `backend/app`, owning tests и акты G1 foundation/A0→D. Это инвентаризация и regression автора, не независимая приёмка всей архитектуры. Таблицы ниже описывают архитектурные gates; их нельзя читать как перечень уже поставленного runtime.

| Часть вне генератора | Actual состояние и остаток |
|---|---|
| Базовые Source values | Есть identities/revisions/body/capture/witness/proof/input/groups/selection/result/errors и shared value rules. Mutation/prune input/outcome POJO из проектов в коде не найдены |
| Encoding | Есть sourceProofSchemaV1.py и sourceProofRequestSchemaV1.py. Это не поставка storage/terminal registration |
| Pure invariants A0→D | Есть atomIndex и четыре checker: world, usage conflict, proof canonical, selection. Независимый PASS ограниченного среза записан в source-core-invariants-implementation.md; не распространяется на отсутствующие компоненты |
| Typed errors | Переход не завершён: actual sourceProofInput/sourceErrors сохраняют manual ValueError/TODO; proposed state/materialized/after-graph codes в runtime enum не найдены |
| Proof execution | Normalization/union/subset, original occurrence mapping, полноценный request/membership/completeness/closure execution и пять public owners в application-коде не найдены. Требуется последовательная реализация после архитектурной приёмки |
| Mutation/recovery | State/after-graph checker, next_revision/builders/transitions, runner/appender/resolver и public apply/recover из проекта не найдены; это остаток реализации, а не готовые классы |
| Capture/history/prune | Candidate checker/finalizer, revision store и public preview/confirm из проекта не найдены. Собственные pure части отделены от external writer/retention/terminal bindings |
| Configuration | Принято разделение composition/immutable definitions/domain revisions/foreign settings; искусственный runtime settings CRUD не требуется. Это не закрывает historical compatibility реализации |
| Artifacts protection — внешняя зависимость | Уже существуют IArtifactStaging.verify_for_publication, ArtifactStagingService.verify_for_publication, IArtifactHolders.protect_for_publication и SqliteArtifactHolders.protect_for_publication. Service выполняет verify внутри protection context и возвращает результат после выхода. Статус «только proposal» для наличия этих методов устарел. Их полная приёмка и Source binding этой проверкой не доказаны |

Команда из backend: `.venv/Scripts/python.exe -B -m unittest discover -s tests/sourceVersioning -p 'test_*.py'` — **56 tests, OK**, 2026-12-10. Typing/shared/Artifacts integration suites в этой сверке не запускались; старые числа не выдаются за новый прогон. Полного нового акта приёмки Source архитектуры в просмотренных owning документах не найдено.

Текущий порядок: завершить консолидацию и приёмку целой собственной архитектуры → реализовать оставшееся ядро по утверждённому порядку → подключить согласованные внешние bindings и принять public runtime. Генератор не входит в этот остаток и не является общим блокером ядра/local protection. Source-specific proof admission, полный materialized input и production correlation остаются отдельными OPEN; local protection code/PASS их автоматически не закрывает.

Единый рабочий список по запросу пользователя. Это консолидация уже выявленных пунктов, не новые требования и не разрешение локальных implementation-срезов. Полная архитектура — CHANGES REQUIRED; внешние интеграции не являются причиной отказа в приёмке независимых контрактов ядра. Новых вопросов пользователю на момент фиксации нет.

## Собственная работа Source

| Пункт | Что осталось | Конкретный результат закрытия |
|---|---|---|
| АР-2: композиция исполнения | Спроектирована; 2026-11-26 after-graph checker включён в общую карту §9.1; нужна приёмка | §9.4 содержит signature, before/after membership, корреляцию surviving_targets с CREATE/UPDATE/DELETE и запрет append при нарушении. §9.1 закрепляет historical execution_version validation. Foreign run/append capability отделён |
| АР-2: единое revision rule | Проект конкретизирован 2026-11-25, нужна приёмка; runtime отсутствует | mutation-contract §2: revision/revisionRule.py::next_revision, exact signature/callers/DELETE precondition и критерии; нет dataModel→application импорта |
| АР-1/2: typed errors | Собственная дельта предъявлена 2026-11-25; требуется координация/приёмка | source-core-error-contract.md: condition→carrier/code/context, три proposed code additions, полнота/localization/postconditions; runtime не изменён |
| АР-3/4: finalization и prune | Исправления F1/F2/F3 предъявлены проектами; требуется повторная приёмка, не повторное проектирование | Candidate closure collect_candidate описан в source-x-read-internal-boundary.md; candidate checker, prune admission/policy, public preview/confirm, Input/ConfirmInput/Preview/Result и operation tags описаны в capture-prune-configuration §1–2. Код/интеграция не заявлены; foreign bindings отдельно |
| АР-5: configuration lifecycle | Архитектурное разграничение принято по предложению пользователя 2026-11-26, §3 capture-prune-configuration | Registry — application composition; definitions — immutable configuration; revisions — domain data; foreign settings — owning CRUD. Runtime settings CRUD Source неприменим. Historical compatibility остаётся критерием реализации; это не PASS всей архитектуры |
| АР-6: консолидация | Синхронизировать signatures, predicates, localizers, actual/proposal/historical статусы | Один нормативный вариант каждого контракта, точные ссылки из матрицы; старый scope/adoption не читается как OPEN задача |
| АР-6: архитектурное ревью | Проверить весь собственный план после консолидации | Для каждого класса/POJO: путь, ответственность, поля/методы/функции, зависимости/эффекты и критерий нарушения; проверены вложенные calls, POJO/error ownership и порядок. Собственная проверка не называется независимой приёмкой |

Подробности: source-core-mutation-contract.md, source-core-capture-prune-configuration.md, source-x-read-internal-boundary.md, source-core-public-boundaries.md и source-core-responsibility-matrix.md. Наличие проектных signatures или тестовых сценариев само по себе не закрывает перечисленные пункты.

## EXTERNAL / DEFERRED

| Зависимость | Владелец | Интеграционный результат |
|---|---|---|
| X-READ materialized transport | Artifacts | Exact BLOB/SQL_ROWS Input/Output/Error; Source затем связывает owning типы с пятью public inputs и internal collector |
| Authority/protection и retention до target | Publication infrastructure / Artifacts | Подтверждённые issuer/evidence/lifetime и handoff; Source не управляет holders |
| Producer полного перечислимого набора | Назначение через координатора | Достаточный исходный набор и consistency/correlation; без hidden Source IO или самовольного DAG loop |
| Owning semantic/format evidence | Соответствующий body/format domain | Exact projection/required dependencies; Source не интерпретирует foreign schema за владельца |
| Writer/terminal/recovery binding | Owning writer + Snapshot/publication/Artifacts в пределах их ответственности | Допустимая write capability, atomicity, terminal registration/read и confirmed/unknown outcomes; без прямого Snapshot→Source adoption |
| Serialization с gameplay start | Owning phase/commit boundary через координатора | Exact authoritative guard и отказ concurrent transition; ранний phase read недостаточен |

Эти зависимости регистрируются в source-technical-debt.md. Они не блокируют собственную детализацию и приёмку независимых контрактов Source, но до их закрытия нельзя объявлять production proof/mutation runtime готовым. Time/Lifecycle nodes не получают prerequisite завершить Source.

## Порядок продолжения

Рабочая очередь — таблица CURRENT АР-1 → АР-2 → АР-3/4 → АР-5 → АР-6 выше: сверить внутренние proof контракты; mutation composition; capture/prune; historical configuration compatibility; затем целостность и приёмка архитектуры. Внешние уточнения идут параллельно и блокируют только зависимые границы. Новая реализация идёт по принятому основному плану через implement-plan, без искусственных локальных срезов. Прогресс фиксируется изменением конкретной строки с evidence, а не общим утверждением «всё закрыто».
