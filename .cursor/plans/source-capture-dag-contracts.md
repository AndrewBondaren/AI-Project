# Source Capture в DAG — междоменные контракты и порядок поставки

**G0 · редакция 19.12.2026.** Здесь собраны данные, семантика и критерии приёмки Source. [Общая схема](dag-multidomain-patch-publication-draft.md#маршрут-g0) задаёт порядок CALL при готовых входах. Вариант от 13 декабря с одним вызовом Publication на всю запись снят. В C2 приняты состав подготовки и обмен внутри попытки. Полная приёмка API и подключение остаются OPEN.

## A. Основания и границы

- [Решение о публичном обмене](source-core-public-boundaries.md#обмен-через-публичные-методы) и [порядок подготовки и фиксации](source-core-capture-prune-configuration.md#контракт-source-для-capture--2026-12-13), включая шесть требований непосредственно перед таблицей. Владелец общей атомарной записи — Publication core. Source сохраняет семантику, identity, revisions и собственные строки. Artifacts отвечает за физическую сохранность.
- [Внутренняя проверка Source](source-x-read-internal-boundary.md), [полнота набора](source-closure-operands-2026-11-22.md), [спецификация proof](source-proof-v2-contract-spec.md), [семейство Source](source-dag-family-method-diagrams.md), [общий план DAG](gen-dag-cache-pack-source-families.md). Историческая схема §12.2 с управлением чужой записью из Source отозвана. Нельзя переносить её в новый маршрут через DI.
- [Приёмка плана](../rules/dag-generator-interface.mdc#обязательная-приёмка-плана-любого-домена), [междоменная сверка](../rules/interdomain-contract-coordination.mdc), [единый чеклист](../rules/review-checklist.mdc). Ответы владельцев от 13 декабря — [Source](codex://threads/01a26c1c-607f-71d0-9e9b-77bb1315a7f7), [Artifacts](codex://threads/01a26a07-7937-7760-8aa6-5121989a619f), [Publication](codex://threads/01a26a07-8e4d-7171-8bb2-f48bd3858b5f), [Source DAG](codex://threads/01a26ac8-c246-7ed2-85a5-30797fa632ad), [Engine](codex://threads/01a1d598-f2e7-7fc1-8c3a-f4386cbfa6a6).

ACTUAL означает существующий код. ACCEPTED означает решение пользователя. PROPOSED означает проект для сверки. OPEN указывает недостающий контракт или доказательство. Предмет локальной проверки — создание и отдельное чтение исторического capture. За пределами остаются генератор, production wiring, полный обмен Source ↔ Pack, публикация Snapshot, миграция форматов и изменение Engine. Данные в этом срезе создаются и читаются. Замена immutable identity, удаление, управление настройками и их CRUD не запрашиваются. Проверка уже удалённого содержимого нужна для корректного чтения.

## B. Маршрут создания

Ноды, границы попытки и условия остановки определены в [маршруте G0](dag-multidomain-patch-publication-draft.md#маршрут-g0) и [контракте композиции](dag-transactional-python-node.md#11-общий-контракт-и-композиция). Source получает данные только через DAG. Для Source недопустимы самостоятельный вызов Artifacts или Publication, получение чужого scope и повторный выбор следующей операции внутри pipeline.

**Граница G1.** Возможность начинать с уже защищённых данных без нового чтения потребует доказательства их происхождения и непрерывности защиты. До этого действует вход через Artifacts. Отсутствие внешнего производителя относится к G1 и не отменяет проверки полноты предоставленных данных в G0.

## C. Данные и публичные границы

### C1. Исходный набор и Artifacts

ACTUAL — [SourceCaptureWitness](../../backend/app/dataModel/sourceVersioning/sourceCaptureWitness.py) содержит capture_uid и world_uid типа EntityUid и capture_body типа ArtifactRef. [SourceCapture](../../backend/app/dataModel/sourceVersioning/sourceCapture.py) содержит world_uid и mappings объектов и коллекций. [SourceCaptureRef](../../backend/app/dataModel/sourceVersioning/sourceCaptureRef.py) содержит world_uid и artifact. Из hash нельзя извлечь capture_uid.

| Обозначение | Физический смысл | Новый capture | Historical read |
|---|---|---|---|
| Rw | SQL_ROWS `source.capture-witness/1`, одна строка `SourceCaptureWitness` | Source вычисляет ожидаемый ref. Существующий witness не требуется на входе | Нужна подтверждённая привязка identity к содержимому |
| Rc | BLOB `source.capture/1`, канонические байты `SourceCapture` | Защитить и прочитать | Читать историческую версию |
| Rb | Все тела mappings capture и рекурсивно обязательные физические зависимости форматов | Защитить весь предъявленный набор до первого чтения | Включить также невыбранные mappings |

**ACCEPTED · №10.1 · 18.12.2026.** После [допуска всего B](artifacts-public-staging-dag.md#допуск-исходного-набора-g0) связывающая нода передаёт через [CALL и RETURN Engine DAG](dag-multidomain-patch-publication-draft.md#управление-подготовкой-до-попытки-a) неизменяемое проверенное содержимое по значению с привязкой к каждому полному ref. Source проверяет [точный состав B](source-core-capture-prune-configuration.md#проверки-при-подготовке). Перечень активных holds сам по себе полноту не доказывает.

Переиспользовать `InvocationRecord`, CALL, RETURN и штатный restore с [проверкой происхождения](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок). [Кодирование байтов](artifacts-public-staging-dag.md#групповой-контракт-чтения-g0) принадлежит Artifacts. Не копировать тела в continuation, вход A и запрос восстановления. Сохранить проверяемый terminal производителя. Не вводить отдельный кеш, повторное чтение и изменение общего кодека.

**ACCEPTED · 18.12.2026.** Стоимость checkpoint проверять при [сквозном испытании G0](dag-transactional-python-node.md#сквозная-проверка). Только при доказанном превышении допустимой нагрузки из-за второй копии отдельно рассмотреть восстановление поля входа по проверенному адресу terminal в том же checkpoint. Изменение формата и совместимости не принято.

#### Физические форматы первого примера G0

**ACCEPTED · решение №2 · 19.12.2026.** Для одного мира взять capture без объектов с одной версией коллекции. Вход B содержит два BLOB из [C1](#c1-исходный-набор-и-artifacts) — Rc и единственный Rb. Для Rb принять ключ `source.collection`, версию 1 и канонические байты [SourceCollectionBody](../../backend/app/dataModel/sourceVersioning/sourceCollection.py#L14) с `members=()`. Коллекция сохраняет собственные identity, revision и ref. Один use с зависимостью от этой версии даёт непустой proof. Rw находится вне B и входит в [набор защиты H](dag-multidomain-patch-publication-draft.md#маршрут-g0). Чтение SQL_ROWS во входном наборе этого примера не требуется. Для других mappings состав Rb определяется их форматами.

**ACTUAL.** [SOURCE_PROOF_SCHEMA_V1](../../backend/app/application/worldData/sourceVersioning/encoding/sourceProofSchemaV1.py#L43) уже содержит три модели с ID 71126–71128. [SourceCaptureWitness](../../backend/app/dataModel/sourceVersioning/sourceCaptureWitness.py#L23) и [SourceCaptureRef](../../backend/app/dataModel/sourceVersioning/sourceCaptureRef.py#L23) проверяют форму ссылок Rc и Rw. Физические регистрации всех трёх форматов и их проверка на реальном хранилище остаются **OPEN**.

| Владелец | Обязанность и граница проверки |
|---|---|
| Source — описание форматов | Задать ключи, версии, ожидаемые корневые модели и привязку формата Rb к дескриптору коллекции. Переиспользовать [каноническое кодирование](../../backend/app/encoding/canonicalCodec.py#L109) и [ограниченный разбор](../../backend/app/application/encoding/boundedCanonicalDecode.py#L267) с действующей схемой Source. Сохранить [различие семантического хеша ревизии и хеша физических байтов](source-proof-v2-contract-spec.md#102-точные-identity-и-version-pojo). |
| Artifacts — регистрация в локальной сборке G0 | По описаниям Source связать каждый [ArtifactFormatContract](../../backend/app/application/artifacts/contracts/formatBackend.py#L14) с соответствующим backend через [ArtifactFormatRegistryBinding.register](../../backend/app/application/artifacts/registry/artifactRegistry.py#L24). Для Rc и Rb использовать `content_model=bytes` и [ContentAddressedBlobBackend](../../backend/app/storage/artifacts/blobBackend.py#L25). Для Rw Source предоставляет [проекцию одной строки](source-proof-v2-contract-spec.md#103-один-capture-body-и-один-finalize-witness) с моделью `SourceCaptureWitness`. Регистрация не даёт Artifacts права вызывать store Source или создавать witness обычным staging. |
| Artifacts — физическое чтение | В рамках [одного группового допуска](artifacts-public-staging-dag.md#допуск-исходного-набора-g0) проверить вид, ключ, версию, защиту и лимиты, при чтении сверить длину и хеш. Вернуть проверенные байты с полными refs. Выбор зависимостей принадлежит Source. |
| Source — `prepare_capture` | Разобрать переданные байты по ожидаемой роли. Проверить мир, соответствие коллекции mapping, порядок и допустимые дескрипторы участников через [SourceDescriptorRegistry](../../backend/app/dataModel/sourceVersioning/sourceDescriptor.py#L59). В графе указать ребро Rc → Rb и [явную запись листа](source-x-read-internal-boundary.md#L70) `Rb → ()`. Тело содержит идентификатор коллекции и пустой список участников, физических ссылок в нём нет. Применить [проверку состава B](source-core-capture-prune-configuration.md#проверки-при-подготовке). |
| Engine DAG — исполнение и сохранность | Передать полный RETURN чтения в Source, проверить [происхождение и восстановление](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок). Сохранить [порядок CALL](dag-multidomain-patch-publication-draft.md#маршрут-g0) без дополнительных нод, предметного декодирования в Engine и повторного IO при подтверждённом RETURN. |
| Source, Artifacts и Snapshot через Publication — запись Rw | Source вычисляет [каноническую ссылку](source-core-capture-prune-configuration.md#каноническая-ссылка-на-witness), при NEW записывает и проверяет [фактические строки](#проверка-и-запись-source-в-общей-транзакции). Artifacts отвечает за [reservation, writer, seal и защиту](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0). Snapshot через Publication владеет [физической транзакцией и подтверждением результата](#c3-publication-core). |

### C2. Source

PROPOSED — [публичные классы и размещение](source-core-public-boundaries.md#обмен-через-публичные-методы). Ниже приведены проектные сигнатуры. Принятый состав входа подготовки G0 указан отдельно. Реализация и выбор метода исторического чтения G3 остаются OPEN.

```python
async def prepare_capture(self, request: SourceCapturePreparationInput) -> SourceCapturePreparation | SourceFailure: ...
async def read_witness(self, request: SourceCaptureRef) -> SourceCaptureWitness | SourceFailure: ...
```

**ACCEPTED · 19.12.2026 · вход подготовки G0.** [Связывающая нода SourceCaptureNode](dag-multidomain-patch-publication-draft.md#управление-подготовкой-до-попытки-a) формирует строгий неизменяемый `SourceCapturePreparationInput` с двумя обязательными полями. `witness: SourceCaptureWitness` берётся из [внешнего входа](dag-multidomain-patch-publication-draft.md#внешний-вход-sourcecapturenode). Поле `data: ArtifactGroupReadOutput` сохраняет по значению весь успешный RETURN исполнительной ноды Artifacts, включая `request` и `values`. Source использует [публичный POJO Artifacts](artifacts-public-staging-dag.md#групповой-контракт-чтения-g0) без промежуточного преобразования, второго DTO и скрытого дочитывания. Source сопоставляет содержимое по полному `ArtifactRef`. Для [канонических body_refs](source-core-capture-prune-configuration.md#проверки-при-подготовке) использовать результат одного `collect_candidate`. Порядок чтения не задаёт порядок подготовки. Контракт `data` для [исторического чтения](#d-историческое-чтение-и-восстановление) этим решением не определён.

**ACCEPTED · 17.12.2026 · №10.2.** `Source.prepare_capture` возвращает [SourceCapturePreparation](source-core-capture-prune-configuration.md#sourcecapturepreparation). DAG передаёт полный результат в [композицию](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) для [Publication.admit](publication-source-capture-transaction.md#публичные-операции-publication) и [операций Source внутри A](#проверка-и-запись-source-в-общей-транзакции). При отказе зависимый вызов не запускается.

**ACCEPTED · 18.12.2026.** Для `prepare_capture`, `check_capture` и `append_capture` использовать один объявленный E `SourceCaptureNodeError(error: SourceFailure)` по [правилу адаптера](dag-transactional-python-node.md#исход-публичного-метода-и-return). Сохранять [SourceFailure](../../backend/app/dataModel/sourceVersioning/sourceErrors.py#L74) с операцией FINALIZE_CAPTURE, адресами и порядком независимых диагностик. Для [неполного материала при подготовке](source-core-error-contract.md#3-неполный-materialized-input) применять контракт Source. Точное историческое чтение сохраняет READ_EXACT.

| Предложенный класс | Вложенная работа и допустимые эффекты | Отказ в приёмке |
|---|---|---|
| SourceCapturePreparationPipelineOpenPipeline | Проверяет request и соответствие данных. Получает собственное согласованное наблюдение по uid, для новой попытки также current mappings. Передаёт значения в SourceCaptureFinalizer | Чтение latest для exact replay, запись, управление чужими ресурсами |
| SourceCaptureFinalizationStore и SqliteSourceCaptureFinalizationStore | observe / observe_ref читают собственные identity, content и удаление в одном снимке. append и verify_appended описаны только как внутренние требования к записи | Выдача provisional строки за committed, прямой вызов store из другого домена |
| SourceRevisionReadBinding и SqliteSourceRevisionReadBinding | observe_current возвращает пары ожидаемых и текущих версий объектов и коллекций в порядке mappings | Сам определяет бизнес-допуск либо смешивает разные снимки |
| SourceCaptureFinalizer и SourceProofClosureCollector | Чистый finalize по [внутреннему контракту](source-core-capture-prune-configuration.md). Для новой попытки один collect_candidate, проверка полного набора, отношений и ревизий, сбор независимых ошибок | Скрытый IO, повторный обход того же графа, пропуск ошибок или выдача durable ref |
| SourceCaptureWitnessReadPipelineOpenPipeline | Отдельное чтение по полному ref, observe_ref, проверка world и пересчёт witness, возврат после успешного закрытия снимка | Выдача результата по одному hash, подмена удалённого содержания или обязательный повторный вызов после успешного commit |

### Проверка и запись Source в общей транзакции

**ACCEPTED · 17.12.2026 · №10.4 и №10.6.** Публичные `check_capture` и `append_capture` принадлежат Source, работают в одной попытке A. Отказы определены в [C2](#c2-source). Ветвь по успешному результату проверки выбирает транзакционная нода.

| Публичный вызов | Ответственность | Условия отказа |
|---|---|---|
| `check_capture(SourceCapturePreparation)` | Принять подготовку целиком. В A сверить identity и содержимое witness. Для новой записи через [check_capture_revisions](source-core-capture-prune-configuration.md#pure-revision-observation-predicate--уточнение-собственного-проекта) сопоставить текущие версии объектов и коллекций, отсутствие и body refs. Вернуть `SourceCaptureCheckResult` с единственным обязательным полем `decision: SourceCaptureDecision` (StrEnum, NEW или REPLAY). | Изменение ревизии исключает NEW. Иное содержимое под тем же uid даёт конфликт. Удалённое содержимое не восстанавливать. Для точного исторического совпадения вернуть REPLAY без latest, включая конкурентную фиксацию после подготовки. |
| `append_capture(SourceCaptureAppendInput)` | Записать identity и content. После успешной [проверки verify_appended](source-core-capture-prune-configuration.md#проверка-записанного-witness) вернуть исходную [StagingReservation](../../backend/app/dataModel/artifacts/lifecycle/lease.py#L22) целиком для [Artifacts.seal](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0). | Отсутствие основания NEW или подмена reservation исключает запись. Расхождение фактических данных прерывает A с `PublicationInfrastructureError`. |

**Граница проверок.** Между подготовкой и началом A состояние может измениться. Внутри A повторно проверяются изменяемые факты, без второго обхода графа неизменяемых тел. Проверенные mappings должны сохраняться до append. Внутренняя защита store от конфликта и повторной вставки сохраняется. Она не выбирает ветвь DAG повторно.

**Вход append.** `SourceCaptureAppendInput` содержит `preparation: SourceCapturePreparation` из входа проверки, `decision: Literal[SourceCaptureDecision.NEW]` из её фактического RETURN и `reservation: StagingReservation` из `prepare_write` этой A. Все поля обязательны, без значения NEW по умолчанию. [Внутренний store.append](source-core-capture-prune-configuration.md#внутренние-операции-source) сохраняет свой предварительный `SourceCaptureRef`. Публичный результат подтверждает завершение проверки записи только вместе с [фактическим RETURN метода](dag-transactional-python-node.md#исход-публичного-метода-и-return). Копия reservation в отдельной модели этой гарантии не даёт.

**OPEN · приёмка.** Проверить сужение `decision` через FieldRef и Pyright без приведения типов, отклонение REPLAY, подстановки строки вместо enum до преобразования Python-входа, подставного RETURN и чужой попытки до эффекта. Для трёх операций G0 проверить [перенос E](#c2-source) через RETURN и restore, включая несколько независимых ошибок, адреса и порядок объектов перед коллекциями. Согласовать публичные классы и окончательные сигнатуры.

### C3. Publication core

[Контракт Publication](publication-source-capture-transaction.md#публичные-операции-publication) определяет условия выдачи подтверждённого SourceCaptureRef и допустимость повтора. Предварительная запись Source не подтверждает commit. [Обоснование транзакционной композиции](dag-transactional-python-node.md#2-первый-прецедент--source-capture) описывает, почему один публичный вызов Publication не может заменить участников.

## D. Историческое чтение и восстановление

Для непустого proof v1 каждая использованная версия capture требует подтверждённого finalized witness. Пустой proof не создаёт capture. Создание заканчивается подтверждённым ref. Позднее потребитель через DAG получает защищённые исторические данные и подтверждение происхождения witness. Какой метод первым получает эти данные и нужен ли отдельный read_witness, решается в G3. Не назначать два физических чтения Rw по умолчанию.

| Вход или состояние SourceCaptureObservation | Требуемое различение |
|---|---|
| Не передан обязательный operand | Предложен MATERIALIZED_INPUT_INCOMPLETE. Не утверждать физическое отсутствие, не дочитывать скрыто |
| ABSENT, STAGED_ONLY либо отсутствует exact ref в observe_ref | Для чтения CAPTURE_NOT_FINALIZED. Reservation сама не доказывает staged row |
| PRESENT | Только отдельный успешно завершённый committed read с точной проверкой identity и content подтверждает исторический факт |
| CONTENT_REMOVED | Сначала проверить сохранённую identity. При совпадении MISSING_BODY, при конфликте CAPTURE_ID_CONFLICT. Нельзя восстановить под тем же uid |
| Необъяснимое отсутствие строки, расхождение digest или identity | Ошибка инфраструктуры. Нельзя выдавать за подтверждённое удаление |

Пять [проектных публичных операций Source](source-core-public-boundaries.md#обмен-через-публичные-методы) получают свой существующий request и полные data. admit, read, select возвращают SourceProofResult, admit_groups и verify_groups возвращают SourceProofGroupsResult. Альтернатива — SourceFailure с соответствующей операцией. Выбор операции принадлежит потребителю через DAG. Нет обязательной пары admit_groups → verify_groups, повторной финализации при READ или шестой proof-операции. Подготовка capture отделена от read_source.

Для незавершённой попытки применять [барьер до повтора](dag-transactional-python-node.md#44-восстановление-без-гонки). Сериализация не восстанавливает полномочия. Для нового эффекта требуется проверить актуальность защиты.

Связывающая нода получает результат для ожидаемой цели шага через [транспорт Engine §4.1](dag-transactional-python-node.md#41-граница-типа-и-допуска) и сохраняет предметную диагностику Source. Сохранять только состояние, необходимое для продолжения. Копирование полного child input в parent требует отдельного обоснования. При неизвестном физическом исходе A применять [восстановление Engine](dag-transactional-python-node.md#44-восстановление-без-гонки) и [каналы Publication](publication-source-capture-transaction.md#исход-операции-после-барьера). Само исключение не удостоверяет исход.

## E. Порядок уточнения и критерии закрытия

Порядок проектной работы отделён от [порядка вызовов](dag-multidomain-patch-publication-draft.md#маршрут-g0). G1–G3 можно уточнять параллельно без изменения runtime. До G4 требуется свести результаты на одном полном примере.

| Gate / статус | Ответственный | Конкретный вопрос и результат для закрытия | Проверка отказа |
|---|---|---|---|
| G0 OPEN | Engine, Publication, Source и Artifacts | На готовых входах предъявить [доказательства исполнимости](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации) и точные границы операций C1–C3 | [Локальные проверки идентичности и ревизий](#локальная-проверка-после-согласования) |
| G1 OPEN | Source + владелец входных данных | Кто выдаёт uid и полный кандидат? Решить между заранее предъявленным набором и одним Rw. Для первого указать источник исторических значений, для второго — откуда полная опись до чтения. Тестовая fixture не доказывает наличие публичного producer | Пропустить невыбранный mapping, подменить world или дать conflicting duplicate. Нет успеха, скрытого discovery или latest fallback |
| G2 OPEN | Artifacts + издатель права + Publication | Указать публичные методы и POJO выдачи и завершения защиты. Проверить их совместимость с [контрактом группового чтения `Artifacts.read_verified` в G0](artifacts-public-staging-dag.md#допуск-исходного-набора-g0). Определить состав удержаний, моменты их установки, передачи и освобождения, судьбу предварительных удержаний при отказе, unknown и replay. Не держать общий SQLite guard через несколько CALL | Утрата основания для чтения, GC до первого чтения и в момент передачи, отмена и неизвестный исход. Не терять тела и не разрешать чтение по одному DTO |
| G3 OPEN | Source + общая инфраструктура чтения | Откуда Source получает собственный согласованный снимок без чужого transaction port? Кто один раз удостоверяет Rw? Уточнить тип data, ошибки, происхождение результатов и обязательные format edges | Исключить provisional read, заимствование write scope, подмену witness и успешный возврат после ошибки закрытия снимка |
| G4 OPEN | Владельцы доменов + DAG | Представить по каждому ребру module/class/method, constructor, Input/Output/Error, producer и consumer, вложенные вызовы, эффекты, путь файла и тест. Проверить reuse leaf, NodeId/ContractId/version, registration, continuation, lifecycle, budgets, транспорт unknown и recovery | [Сквозная проверка Engine](dag-transactional-python-node.md#сквозная-проверка) на реальном входе G4 |
| G5 OPEN | Независимый ревьюер, затем пользователь | Проверить сводный план и ТЗ по единому чеклисту. Затем решение пользователя по CALL, restore, One/All и точному порядку. Реализация требует отдельного поручения | Неполные типы, скрытая оркестрация, прямой междоменный вызов, несогласованное изменение порядка либо неизвестный исполнитель исключают приёмку |

### Локальная проверка после согласования

1. Для [первого примера G0](#физические-форматы-первого-примера-g0) предъявить три регистрации, дескриптор коллекции, `collection_order`, допустимый дескриптор участника и лимиты. Проверить восстановление значений из канонических байтов и сохранение единственной зависимости proof. Отдельно отклонить повторную регистрацию ключа, чужой backend, неподдерживаемую версию, подмену типа тела, лишний байт и превышение лимита. Удалить запись листа Rb при наличии самого тела и проверить [неполноту входа](source-core-error-contract.md#3-неполный-materialized-input) до вызова композиции.
2. Проверить на реальных локальных данных создание, отдельное committed-чтение после открытия БД заново и closure Rw/Rc/Rb. Отсутствующий вход Rb отличается от подтверждённого удаления. Один proof в двух группах сохраняет позиции. Этот пример не покрывает невыбранные mappings, непустые объекты или чужие форматы. Для доказательства G1 нужен отдельный согласованный пример с невыбранным mapping.
3. Сменить ревизию между prepare и записью. Отклонить NEW без новых строк, разрешить точный исторический REPLAY без обращения к latest. При двух конкурентных запросах на один uid допустима одна вставка. При ином содержимом ожидать конфликт. Проверить, что удалённое содержимое не восстанавливается.
4. Для Source проверить [фактическую запись и неизменность witness](source-core-capture-prune-configuration.md#проверка-записанного-witness). Для внешних ожиданий и отсутствия промежуточных checkpoint в A применять [границу Engine §4.2](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена). Общие испытания перечислены в [Engine §5](dag-transactional-python-node.md#сквозная-проверка). Конкретные команды и файлы тестов закрепить в G4 по согласованным классам.
5. Проверить [состав B](source-core-capture-prune-configuration.md#проверки-при-подготовке) для новой подготовки и точной исторической версии. В первом примере при дополнительном удержании X под L сохранить в `request.body_refs` исходные `(Rb, Rc, Rc)`. Ожидать по одному чтению каждого тела, `values[*].ref = (Rb, Rc)` и после одного обхода канонические `SourceCapturePreparation.body_refs = (Rc, Rb)` без X. При [конфликтующих дескрипторах](artifacts-public-staging-dag.md#лимиты-набора-g0) ожидать отказ Artifacts до первого чтения тела.
6. Предъявить сверх полного набора два допущенных лишних ref в обратном каноническом порядке, один дважды. Проверить [обе диагностики](source-core-error-contract.md#избыточный-материал-в-g0), их порядок и перенос через E. Отдельно убрать обязательный Rb, оставив лишний ref. Проверить [неполноту](source-core-error-contract.md#3-неполный-materialized-input) без ложного избытка. При отказе подготовки исключить выдачу `SourceCapturePreparation` и вызов композиции.

**Статус.** Сценарии описывают будущие проверки. Вложенные исполнители и контракты ещё требуют подтверждения. Приёмка реализации не проводилась.
