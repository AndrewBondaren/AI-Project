# Source Capture в DAG — междоменные контракты и порядок поставки

**G0 · редакция 16.12.2026.** Здесь собраны данные, семантика и критерии приёмки Source. [Общая схема](dag-multidomain-patch-publication-draft.md#маршрут-g0) задаёт порядок CALL при готовых входах. Вариант от 13 декабря с одним вызовом Publication на всю запись снят. Публичные сигнатуры и подключение остаются OPEN.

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
| Rw | SQL_ROWS source.capture-witness/1, row_count=1 | Source вычисляет ожидаемый ref. Существующий witness не требуется на входе | Нужна подтверждённая привязка identity к содержимому |
| Rc | BLOB source.capture/1, точный capture_body | Защитить и прочитать | Читать историческую версию |
| Rb | Все тела mappings capture и рекурсивно обязательные физические зависимости форматов | Защитить весь предъявленный набор до первого чтения | Включить также невыбранные mappings |

[Обязательства Artifacts](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0) определяют допуск к чтению. **PROPOSED** — Source получает неизменяемое содержимое с точной привязкой к каждому полному ref. Artifacts проверяет вид хранения, формат и версию, hash, размер и применимый row_count. Противоречивые дубликаты недопустимы. Семантическую полноту определяет Source. Полный список активных holds сам по себе её не доказывает.

OPEN — публичный класс, метод, Input/Output/Error, издатель права, проверка срока и способ завершения защиты. Различить invalid/expired authority, физическое отсутствие, corruption, unsupported format, превышение бюджета и инфраструктурный сбой. Отмена и неизвестный исход сохраняются. Существующие verify_for_publication и VerifiedArtifactRef не возвращают содержимое. Pack pin не даёт общего права чтения Source.

### C2. Source

PROPOSED — [публичные классы, пути и типы](source-core-public-boundaries.md#обмен-через-публичные-методы). Новый код этих операций не предъявлен. Ниже приведены проектные сигнатуры.

```python
async def prepare_capture(self, request: SourceCapturePreparationInput) -> SourceCapturePreparation | SourceFailure: ...
async def read_witness(self, request: SourceCaptureRef) -> SourceCaptureWitness | SourceFailure: ...
```

SourceCapturePreparationInput содержит witness и обязательные материализованные данные. Точный тип данных OPEN. Не подменять его Any, словарём, необязательным полем или локальной копией внешнего результата.

[SourceCapturePreparation](source-core-capture-prune-configuration.md#sourcecapturepreparation) формирует `Source.prepare_capture`. DAG передаёт успешный RETURN в [транзакционную композицию](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) для [Publication.admit](publication-source-capture-transaction.md#публичные-операции-publication) и [Source.check_capture](#проверка-и-запись-source-в-общей-транзакции). Только в ветви NEW проверенные данные требуются также для Source.append_capture. При отказе зависимый вызов не запускается.

[SourceFailure](../../backend/app/dataModel/sourceVersioning/sourceErrors.py) сохраняет операцию и исходные адреса ошибок. Для подготовки предусмотрен FINALIZE_CAPTURE, для точного чтения READ_EXACT.

| Предложенный класс | Вложенная работа и допустимые эффекты | Отказ в приёмке |
|---|---|---|
| SourceCapturePreparationPipelineOpenPipeline | Проверяет request и соответствие данных. Получает собственное согласованное наблюдение по uid, для новой попытки также current mappings. Передаёт значения в SourceCaptureFinalizer | Чтение latest для exact replay, запись, управление чужими ресурсами |
| SourceCaptureFinalizationStore и SqliteSourceCaptureFinalizationStore | observe / observe_ref читают собственные identity, content и удаление в одном снимке. append и verify_appended описаны только как внутренние требования к записи | Выдача provisional строки за committed, прямой вызов store из другого домена |
| SourceRevisionReadBinding и SqliteSourceRevisionReadBinding | observe_current возвращает пары ожидаемых и текущих версий объектов и коллекций в порядке mappings | Сам определяет бизнес-допуск либо смешивает разные снимки |
| SourceCaptureFinalizer и SourceProofClosureCollector | Чистый finalize по [внутреннему контракту](source-core-capture-prune-configuration.md). Для новой попытки один collect_candidate, проверка полного набора, отношений и ревизий, сбор независимых ошибок | Скрытый IO, повторный обход того же графа, пропуск ошибок или выдача durable ref |
| SourceCaptureWitnessReadPipelineOpenPipeline | Отдельное чтение по полному ref, observe_ref, проверка world и пересчёт witness, возврат после успешного закрытия снимка | Выдача результата по одному hash, подмена удалённого содержания или обязательный повторный вызов после успешного commit |

### Проверка и запись Source в общей транзакции

**PROPOSED.** Владелец операций — Source. Ссылки на нижележащие классы приведены в таблице C2. Оба метода возвращают результат в DAG, сохраняют [SourceFailure](../../backend/app/dataModel/sourceVersioning/sourceErrors.py#L74) с операцией FINALIZE_CAPTURE и выполняются в одной попытке A.

| Публичный вызов | Ответственность | Условия отказа |
|---|---|---|
| `check_capture(SourceCaptureCheckInput)` | По актуальным фактам Source в A сверить identity и содержимое witness. Для новой записи повторно сравнить изменяемые ревизии объектов и коллекций, отсутствие и body refs. Вернуть `SourceCaptureNew` либо `SourceCaptureReplay` для точного исторического совпадения. | Изменившаяся ревизия исключает NEW. Иное содержимое под тем же uid даёт конфликт. Удалённое содержимое не восстанавливать. При точном REPLAY исключить latest. |
| `append_capture(SourceCaptureAppendInput)` | Требовать исходный вход проверки, её результат NEW и подтверждённую reservation из `prepare_write` этой A. Записать identity и content. Только после успешной [проверки verify_appended](source-core-capture-prune-configuration.md#проверка-записанного-witness) вернуть предварительный `SourceCaptureAppended` для [Artifacts.seal](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0). | Отсутствие основания NEW или подмена reservation исключает запись. Расхождение фактических данных прерывает A с `PublicationInfrastructureError`. |

**Граница проверок.** Между подготовкой и началом A состояние может измениться. Внутри A повторно проверяются изменяемые факты, без второго обхода графа неизменяемых тел. Проверенные mappings должны сохраняться до append. Внутренняя защита store от конфликта и повторной вставки сохраняется. Она не выбирает ветвь DAG повторно.

**ACCEPTED · 2026-12-16.** Результат append относится к исходной [StagingReservation](../../backend/app/dataModel/artifacts/lifecycle/lease.py#L22) целиком. Повторять её поля в отдельной модели не требуется. DAG передаёт в seal подтверждение append и соответствующую reservation. Один сериализованный результат не удостоверяет их связь с A.

**OPEN.** Показать привязку фактических RETURN к входу seal по [правилам Engine](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок). Согласовать публичные классы и сигнатуры, перенос field_issues и logic_issues через NodeError без потери адресов и порядка objects → collections.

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

Связывающая нода получает результат для ожидаемой цели шага через [транспорт Engine §4.1](dag-transactional-python-node.md#41-граница-типа-и-допуска) и сохраняет предметную диагностику Source. Сохранять только состояние, необходимое для продолжения. Копирование полного child input в parent требует отдельного обоснования. Отображение UnknownCommitOutcome в различимый публичный исход OPEN. Само исключение такой гарантии через CALL не даёт.

## E. Порядок уточнения и критерии закрытия

Порядок проектной работы отделён от [порядка вызовов](dag-multidomain-patch-publication-draft.md#маршрут-g0). G1–G3 можно уточнять параллельно без изменения runtime. До G4 требуется свести результаты на одном полном примере.

| Gate / статус | Ответственный | Конкретный вопрос и результат для закрытия | Проверка отказа |
|---|---|---|---|
| G0 OPEN | Engine, Publication, Source и Artifacts | На готовых входах предъявить [доказательства исполнимости](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации) и точные границы операций C1–C3 | [Локальные проверки идентичности и ревизий](#локальная-проверка-после-согласования) |
| G1 OPEN | Source + владелец входных данных | Кто выдаёт uid и полный кандидат? Решить между заранее предъявленным набором и одним Rw. Для первого указать источник исторических значений, для второго — откуда полная опись до чтения. Тестовая fixture не доказывает наличие публичного producer | Пропустить невыбранный mapping, подменить world или дать conflicting duplicate. Нет успеха, скрытого discovery или latest fallback |
| G2 OPEN | Artifacts + издатель права + Publication | Назвать public методы и модели чтения и завершения защиты, список holds, момент начала, передачи и освобождения. Определить судьбу предварительных holds при отказе, unknown и replay. Не держать общий SQLite guard через несколько CALL | Отозванное право, GC до первого чтения и в момент передачи, отмена и неизвестный исход. Не терять тела и не разрешать чтение по одному DTO |
| G3 OPEN | Source + общая инфраструктура чтения | Откуда Source получает собственный согласованный снимок без чужого transaction port? Кто один раз удостоверяет Rw? Уточнить тип data, ошибки, происхождение результатов и обязательные format edges | Исключить provisional read, заимствование write scope, подмену witness и успешный возврат после ошибки закрытия снимка |
| G4 OPEN | Владельцы доменов + DAG | Представить по каждому ребру module/class/method, constructor, Input/Output/Error, producer и consumer, вложенные вызовы, эффекты, путь файла и тест. Проверить reuse leaf, NodeId/ContractId/version, registration, continuation, lifecycle, budgets, транспорт unknown и recovery | [Сквозная проверка Engine](dag-transactional-python-node.md#сквозная-проверка) на реальном входе G4 |
| G5 OPEN | Независимый ревьюер, затем пользователь | Проверить сводный план и ТЗ по единому чеклисту. Затем решение пользователя по CALL, restore, One/All и точному порядку. Реализация требует отдельного поручения | Неполные типы, скрытая оркестрация, прямой междоменный вызов, несогласованное изменение порядка либо неизвестный исполнитель исключают приёмку |

### Локальная проверка после согласования

1. PROPOSED — один world, capture без объектов, одна версия коллекции и [SourceCollectionBody](../../backend/app/dataModel/sourceVersioning/sourceCollection.py) с members=(). Один use с зависимостью от этой версии даёт непустой proof. Source должен предъявить descriptor, collection_order, member descriptor и физический формат Rb с key/version, codec и регистрацией. Пустой состав сохраняет собственные revision и ref. Отсутствие исходящих физических зависимостей нужно обосновать.
2. Проверить на реальных локальных данных создание, отдельное committed-чтение после открытия БД заново и closure Rw/Rc/Rb. Отсутствующий вход Rb отличается от подтверждённого удаления. Один proof в двух группах сохраняет позиции. Этот пример не покрывает невыбранные mappings, непустые объекты или чужие форматы. Для доказательства G1 нужен отдельный согласованный пример с невыбранным mapping.
3. Сменить ревизию между prepare и записью. Отклонить NEW без новых строк, разрешить точный исторический REPLAY без обращения к latest. При двух конкурентных запросах на один uid допустима одна вставка. При ином содержимом ожидать конфликт. Проверить, что удалённое содержимое не восстанавливается.
4. Для Source проверить [фактическую запись и неизменность witness](source-core-capture-prune-configuration.md#проверка-записанного-witness). Для внешних ожиданий и отсутствия промежуточных checkpoint в A применять [границу Engine §4.2](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена). Общие испытания перечислены в [Engine §5](dag-transactional-python-node.md#сквозная-проверка). Конкретные команды и файлы тестов закрепить в G4 по согласованным классам.

**Статус.** Сценарии описывают будущие проверки. Вложенные исполнители и контракты ещё требуют подтверждения. Приёмка реализации не проводилась.
