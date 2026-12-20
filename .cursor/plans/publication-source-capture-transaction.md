# Publication core — транзакция capture через публичные контракты

**Решение от 14.12.2026 · редакция 18.12.2026.** Этот план определяет, что Snapshot через Publication подтверждает при допуске, подготовке commit и чтении исхода Capture. [Порядок CALL и граница G0](dag-multidomain-patch-publication-draft.md#маршрут-g0) заданы общей схемой. Имена публичных методов и моделей пока проектные. Реализация не разрешена.

## Решение и пределы

Publication владеет физической транзакцией и записью исхода C. Доступ участников ограничен [правилами Engine](dag-transactional-python-node.md#14-команды-завершения-и-доступ-участников). Publication использует подтверждения участников текущей [попытки A](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки). Самостоятельно читать таблицы Source или Artifacts, запускать их операции через DI, сервисы или callbacks запрещено.

[Идентичности L, C, capture_uid и transaction_uid](dag-transactional-python-node.md#31-что-именно-подтверждает-каждая-идентичность) имеют разные сроки жизни. [Ключ K](publication-operation-exclusivity.md) защищает исходную операцию во всём журнале. Для повтора сохраняются исходные C и запрос.

## Что есть в коде

| Владелец | Реальный контракт и предел |
|---|---|
| [SqlitePublicationCommitStore](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L33) и [SqliteTransactionDriver](../../backend/app/db/repositories/sqlite/shared/transactions/transactionDriver.py#L12) | transaction(operation_id: EntityUid) → AbstractAsyncContextManager[CommitScope]. После BEGIN IMMEDIATE нормальный выход из тела инициирует commit даже при возврате отказа значением. При исключении и активной записи выполняется rollback. См. [проверенный пример отмены при физическом выходе](dag-transactional-python-node-engine-inventory.md#отмена-и-исход-команды-publication). При отсутствии ожидаемой транзакции ветвь отката специально распознаёт потерю подтверждения только для SnapshotCasConflict. |
| [GuardedConnection](../../backend/app/db/guardedConnection.py#L40) и [SqliteScopeRegistry](../../backend/app/db/repositories/sqlite/shared/capabilities/scopeRegistry.py#L40) | Одна task, Database, connection, lifetime и уровень доступа. Чужой или отозванный scope отклоняется. Идентификатор операции не даёт права присоединиться. |
| [DagExecutor](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L152) и [OwnedExecution](../../backend/app/application/engine/runtime/invocations/ownedExecution.py#L42) | Выбранная запись может запускаться отдельной task. Checkpoint сохраняет граф, а не SQLite transaction. Очередная task не получает authority первой. Ожидание той же занятой БД может заблокировать продолжение. |
| [SqliteArtifactCatalog.seal_in_scope](../../backend/app/db/repositories/sqlite/artifacts/catalogStore.py#L193), [SqliteArtifactHolders.acquire](../../backend/app/db/repositories/sqlite/artifacts/holderStore.py#L215), [SqliteArtifactWriter.writer](../../backend/app/db/repositories/sqlite/artifacts/leaseWriter.py#L85) | Внутренние исполнители Artifacts. Seal требует live writer, reservation, writable lease и hold. Writer acquisition/release требуют отдельной незанятой границы. Повторный bind/guard запрещён. Ни один из этих методов не становится междоменной точкой входа. |
| [IOperationStore](../../backend/app/application/publication/contracts/operationStore.py#L16) и [OperationKind](../../backend/app/dataModel/artifacts/lifecycle/operation/kinds.py#L6) | Нет capture terminal или operation kind. Snapshot claim, World CAS и OperationRecord не доказывают capture commit. |

## Публичные операции Publication

**Границы операций.** Один метод соответствует одной исполнительной ноде. [Состав подтверждения L](#привязка-и-результат) согласован отдельно. Физическое завершение относится к [инфраструктуре владельца](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена). Публичные open, commit и rollback исключены.

| Метод | Условие успеха | Проверяемый отказ |
|---|---|---|
| `admit(CaptureTransactionInput)` | После [допуска по K](publication-operation-exclusivity.md#2-порядок-допуска) сверить C и [отпечатки исходного запроса](#отпечатки-операции-capture). Сначала проверить [прежний результат](#привязка-и-результат). Только для нового C [проверить L](#привязка-и-результат), затем внутри A создать operation C → request C → APPLYING и вернуть `CaptureAdmitted`. | При иной привязке, занятости по данным журнала или недопустимой фазе вернуть `CaptureTransactionRefused` до эффекта, без изменения чужой записи. |
| `prepare_commit(CaptureAdmitted)` | По [подтверждениям этой A](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) проверить полноту выбранной ветви. Для NEW требуется успешный возврат seal с завершённым writer под L, для REPLAY — подтверждённая защита H. Записать outcome C → TERMINAL и вернуть [предварительный результат](#подтверждение-команды-для-capture). | Чужая попытка, подмена входа или отсутствие обязательного результата исключают подготовку commit. Проверка writers операции C не подтверждает освобождение writer под L. |
| `read(CaptureTransactionInput)` | По [решению Engine о необходимости R](dag-transactional-python-node.md#44-восстановление-без-гонки) установить [исход C после барьера](#исход-операции-после-барьера). | Не выполнять предметных записей и повторного release writer. |

### Привязка и результат

- **ACCEPTED · 17.12.2026 · направление №10.8.** При восстановлении использовать тот же исходный `CaptureTransactionInput`, что у композиции и `admit`. В нём C (`operation_id: EntityUid`), полная L (`lease: OperationLeaseRef`) и [preparation: SourceCapturePreparation](source-core-capture-prune-configuration.md#sourcecapturepreparation). Не создавать отдельную модель идентичности или запроса чтения. Адрес R, поколение и физический исход A связаны с [допуском восстановления](dag-transactional-python-node.md#44-восстановление-без-гонки) вне предметного Input.
- **ACCEPTED · 16.12.2026 · состав `CaptureAdmitted`.** `operation_id: EntityUid` идентифицирует C, `request_fingerprint: RevisionHex` относится к проверенному запросу C, `lease: OperationLeaseRef` содержит исходную [L](../../backend/app/dataModel/artifacts/lifecycle/lease.py#L12). Отдельный `OperationFacts`, копии полей L и флаги состояния не вводить. Само значение не даёт доступа к БД.
- **Гарантия успешного admit для нового C.** По собственному журналу Publication сверяет все поля L с сохранённой операцией и [актуальным событием](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L67), включая fence. Обязательны PREPARING и отсутствие записи исхода L. Проверить согласованность фазы с наличием исхода. Повреждение журнала остаётся инфраструктурной ошибкой. Подтверждение не удостоверяет OPEN в Artifacts.
- **Срок подтверждения.** От успешного admit до физического выхода из A ни один шаг Capture не вправе изменять жизненный цикл L. Это ограничение допускает работу с артефактами под L. При утрате гарантии исключить дальнейшие предметные эффекты и commit. В A2 заново выполнить admit по исходному запросу. [Engine проверяет происхождение](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) при передаче [проекции в Artifacts](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0).
- `CaptureCommitted` связывает C, исходный fingerprint и точный SourceCaptureRef. При совпадении ранее подтверждённого C с запросом вернуть сохранённый результат после [подтверждения отката новой A и завершения очистки](dag-transactional-python-node.md#44-восстановление-без-гонки). Закрытая или завершённая L этому не препятствует. Не переоткрывать L, не приобретать удержания повторно и не выдавать новое право чтения. Подготовленный ref не заменяет сохранённый результат. При свежем запуске сохраняется обязательный допуск [read_verified](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0) до входа в A. Прежний C сам по себе этот допуск не даёт. Для нового C с прежним capture_uid требуется собственное решение Source.
- Некорректная форма отклоняется до эффекта. Сохранять исходные отказы Source и Artifacts, `PublicationInfrastructureError`, `UnknownCommitOutcome` и отмену. При обработке исключений различать [UnknownCommitOutcome](../../backend/app/application/publication/errors.py#L15) до перехвата базового PublicationInfrastructureError. Окончательный отказ допустим только по [правилам выхода Engine](dag-transactional-python-node.md#44-восстановление-без-гонки).

### Исход операции после барьера

**Единая классификация для R.** По [допуску Engine после барьера](dag-transactional-python-node.md#44-восстановление-без-гонки) открыть [свежий снимок](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L84) на исправном соединении. Сопоставить переданный исход A с записью C по исходному запросу. Наблюдение до барьера использовать нельзя.

| Установленный Engine исход A | Что установлено по C | Результат Publication |
|---|---|---|
| COMMITTED | Подтверждённый результат совпадает с запросом и A | `CaptureCommitted` |
| COMMITTED | Достоверно установлено отсутствие C, несовпадение привязки или противоречие исходу A | Нарушение целостности. Исключить штатный конфликт и повтор. |
| CLOSED_NO_COMMIT | Прежний подтверждённый C соответствует запросу | `CaptureCommitted` по правилу [прежнего результата](#привязка-и-результат) |
| CLOSED_NO_COMMIT | C принадлежит другому запросу | `CaptureTransactionRefused` из-за конфликта привязки. Сохранить C без изменений. |
| CLOSED_NO_COMMIT | После обязательной очистки свежее чтение подтвердило отсутствие C и незавершённых обязательств владельца | `CaptureRetryAllowed`. При [передаче резерва A → A2](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки) для новой попытки обязателен новый [admit](#публичные-операции-publication) с тем же C и повторной проверкой исходного запроса и L. |
| Любой подтверждённый исход A | Доказательств для окончательного вывода недостаточно | `CaptureOutcomeUnresolved`. Повтор записи запрещён. Не подменять установленную порчу данных неопределённостью. |

Отсутствие C само по себе не восстанавливает утраченный отказ или отмену. Потеря ACK и истечение lease не разрешают повтор. Разрешение повтора не резервирует UID и не запускает новую запись. При принятой отмене установить исход без запуска A2. Выдача результата вызывающей стороне подчиняется [правилам Engine](dag-transactional-python-node.md#48-восстановление-ожидающего-caller).

**ACCEPTED · №10.8 · 18.12.2026.** Для `admit` в O допустимы `CaptureAdmitted` и прежний `CaptureCommitted`. Для `read` конкретный O `CaptureReadResult` допускает только `CaptureCommitted`, `CaptureRetryAllowed` и `CaptureOutcomeUnresolved` по таблице. Последний означает недостаточность доказательств по C после установления физического исхода A. Проверять C и [отпечатки](#отпечатки-операции-capture) также при правильных CallKey и CallTarget.

Оба метода передают `CaptureTransactionRefused` исключительно через объявленный E по [правилу адаптера](dag-transactional-python-node.md#исход-публичного-метода-и-return). Различать причины по [контракту метода](#публичные-операции-publication). При конфликте привязки сохранить [OperationBindingMismatch](publication-operation-exclusivity.md#виды-операций-и-чтение) целиком. [Занятость K до BEGIN](dag-transactional-python-node.md#47-защита-исходной-операции) принадлежит композиции.

## Условия реализации и приёмки

**ACCEPTED · журнал · 17.12.2026.** [Общие ограничения, ошибки и виды операций](publication-operation-exclusivity.md#3-совместимость-с-существующими-путями) и [карта влияния](publication-operation-exclusivity.md#5-карта-влияния-по-владельцам) ведутся в плане исключительности. При rollback создание C также откатывается. Защита исходного запроса после отката определена в [Engine §4.3](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки). Долговременное хранение отказа после завершения требует отдельного обоснования. Переиспользовать внутренний порядок [claim_publication](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L127) без вызова его самостоятельной транзакции.

### Отпечатки операции Capture

**ACCEPTED · №10.3 · 18.12.2026.** Snapshot через Publication использует одну внутреннюю функцию для `admit` и `read` с тем же [CaptureTransactionInput](#привязка-и-результат). Для [существующего журнала](../../backend/app/db/migrations/0001_initial.sql#L1522) применять [canonicalCodec](../../backend/app/encoding/canonicalCodec.py#L124) и `schema = merge_manifests(ARTIFACT_CORE_SCHEMA, SOURCE_PROOF_SCHEMA_V1)`. Взять поля [подготовки](source-core-capture-prune-configuration.md#sourcecapturepreparation) в указанном порядке, включая канонически упорядоченные `body_refs`.

```python
P = digest(("source_capture.preparation", 1, (witness, witness_ref, capture, body_refs)), schema).hex()
request_hex = digest(("source_capture", 1, C, L, P), schema).hex()
```

`P` записывается в `publication_operations.preparation_fingerprint` операции C. `request_hex` — общее значение `publication_requests.publication_fingerprint` и `CaptureAdmitted.request_fingerprint`. Включить полную L с её собственным отпечатком и fence. Не подменять P отпечатком L. Третьего хеша, дополнительного UID, повторного чтения тел и предметного кодека в Engine не требуется.

В G0 журнальный вид `source_capture` однозначно задаёт неизменяемую v1 обеих проекций. Отдельная колонка версии не требуется. Версия формата результата относится к декодированию terminal. До появления второй проекции определить устойчивый выбор версии и сохранить воспроизведение v1. Выбор по текущей версии приложения превращает законный повтор в ложный конфликт или ошибку целостности.

**OPEN · интеграция.** В БД повторить [пробу чувствительности](dag-transactional-python-node-engine-inventory.md#привязка-запроса-capture), проверить чтение прежних исходов и [ограничения видов журнала](publication-operation-exclusivity.md#виды-операций-и-чтение). Показать [проверку L](#привязка-и-результат) без загрузки полного OperationRecord. [OperationStore._load](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L101) читает также Artifacts и для этой цели неприменим.

### Подтверждение команды для Capture

**ACCEPTED · 16.12.2026 · вход.** В [контракте попытки Engine](dag-transactional-python-node.md#вход-в-попытку) C берётся из `CaptureTransactionInput.operation_id` по [проекции K](publication-operation-exclusivity.md#1-инвариант-и-границы). Адаптер Publication открывает [transaction(C)](../../backend/app/db/repositories/sqlite/snapshotCore/commitScope.py#L79). Полный проверенный запрос поступает через CALL [Publication.admit](#публичные-операции-publication). В инфраструктуру открытия не передавать полный Input или второй источник C.

**ACCEPTED · 16.12.2026 · успешный результат.** Для обеих команд использовать существующий [SourceCaptureRef](../../backend/app/dataModel/sourceVersioning/sourceCaptureRef.py#L17) из фактического RETURN владельца. До физического выхода Engine сверяет команду, запрос, попытку и точное значение по [§4.6](dag-transactional-python-node.md#исход-публичного-метода-и-return). Повторно собирать ref из входа запрещено.

**ACCEPTED · 17.12.2026 · №10.7.** Для нового C сохранить единственный публичный аргумент `CaptureAdmitted` и предварительный `CaptureCommitPrepared` с одним полем `ref: SourceCaptureRef`. Из fingerprint получить дескриптор нельзя. По подтверждённым фактам текущей A взять точный `ArtifactRef` из RETURN [seal или check_protection](dag-multidomain-patch-publication-draft.md#обязательства-artifacts-в-g0) для соответствующего решения Source. Сверить его с `preparation.witness_ref`, проверить привязку к исходному миру и полному входу ветви. Publication формирует один `SourceCaptureRef` для записи исхода C и возврата в `CaptureCommitPrepared`.

| Путь | Источник успешного значения | Условие выдачи |
|---|---|---|
| Новый C, ветвь NEW или REPLAY | `prepare_commit → CaptureCommitPrepared.ref` для `Commit[O]` | Результат предварительный до подтверждения фиксации и обязательной очистки A. |
| Прежний C того же запроса | `admit → CaptureCommitted.ref` для `Rollback[O]` | Вернуть [сохранённый результат](#привязка-и-результат) после отката новой A и очистки. |

При отказе сохранить исходную диагностику по [правилам выхода](dag-transactional-python-node.md#допуск-commit-и-физический-выход). Сам ref не удостоверяет физический исход и не выражает причину отказа.

**OPEN · проверка реализации.** До записи terminal показать передачу подтверждённых фактов владельцу без вызова чужого хранилища. Отклонить подмену Rw, неполный H, незавершённый writer L и чужую A. При совпадающем C подменить команду, значение или попытку. Исключить выдачу результата и зависимый эффект. Сверить [передачу ACK](dag-transactional-python-node.md#подтверждение-команды-внутри-attempt) с [условиями приёмки Engine](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации).

**OPEN · контракты.** Предложенные каталоги — `backend/app/application/publication/capture/` и `backend/app/dataModel/publication/capture/`. С учётом [состава CaptureAdmitted](#привязка-и-результат) и [проекции успеха](#подтверждение-команды-для-capture) до реализации согласовать классы, модули, зависимости конструкторов, остальные типы входов, конкретные классы и регистрацию [принятых каналов O/E](#исход-операции-после-барьера), переиспользование моделей и сохранение диагностики. После отдельного разрешения соблюдать порядок поставки от контрактов к внутренней записи и согласованным привязкам. Изменения схемы, Engine и чужих модулей этим планом не разрешены.

### Проверки Publication

| Сценарий | Критерий |
|---|---|
| Проверка журнала | Проверить каждую строку [классификации](#исход-операции-после-барьера), включая несовпадение привязки при двух разных исходах A. Отличать достоверное отсутствие строки от невозможности прочитать журнал. |
| Допуск нового C | Проверить отсутствие операции L, несовпадение привязки, устаревший fence и READY при том же значении L. До записи C вернуть различимый отказ. При PREPARING с уже записанным исходом ожидать `PublicationInfrastructureError`. Убедиться, что проверка журнала не вызывает Artifacts. |
| Ошибка после append, на удержании или при освобождении writer | Другая сессия SQLite не видит промежуточных строк. Подтверждённый rollback не оставляет новых фактов A, включая C. Сохраняются более ранние удержания. |
| Возврат прежнего результата | Закрыть L после первоначальной публикации C. Подтвердить тот же C без изменения записей L и удержаний. Чужая привязка должна сохранить прежний результат в журнале. |
