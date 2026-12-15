# Publication core — транзакция capture через публичные контракты

**Решение от 14.12.2026 · редакция 15.12.2026.** Этот план определяет, что Snapshot через Publication подтверждает при допуске, подготовке commit и чтении исхода Capture. [Порядок CALL и граница G0](dag-multidomain-patch-publication-draft.md#маршрут-g0) заданы общей схемой. Имена публичных методов и моделей пока проектные. Реализация не разрешена.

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

**PROPOSED.** Один метод соответствует одной исполнительной ноде. Ранний вариант с публичными open, commit и rollback снят. Физическое завершение относится к [инфраструктуре владельца](dag-transactional-python-node.md#42-срок-жизни-checkpoint-и-отмена).

| Метод | Условие успеха | Проверяемый отказ |
|---|---|---|
| `admit(CaptureTransactionInput)` | После [допуска по K](publication-operation-exclusivity.md#2-порядок-допуска) сверить C и полную привязку исходного запроса. Сначала проверить [прежний результат](#привязка-и-результат). Только для нового C подтвердить действующую L, PREPARING, fence и отсутствие terminal L. Внутри A создать operation C → request C → APPLYING и вернуть `CaptureAdmitted`. | При иной привязке, занятости по данным журнала или недопустимой фазе вернуть `CaptureTransactionRefused` до эффекта, без изменения чужой записи. |
| `prepare_commit(CaptureAdmitted)` | По [подтверждениям этой A](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) проверить полноту выбранной ветви. Для NEW требуется успешный возврат seal с завершённым writer под L, для REPLAY — подтверждённая защита H. Записать outcome C → TERMINAL и вернуть предварительный `CaptureCommitPrepared`. | Чужая попытка, подмена входа или отсутствие обязательного результата исключают подготовку commit. Проверка writers операции C не подтверждает освобождение writer под L. |
| `read` по исходному запросу | По [решению Engine о необходимости R](dag-transactional-python-node.md#44-восстановление-без-гонки) установить [исход C после барьера](#исход-операции-после-барьера). | Не выполнять предметных записей и повторного release writer. |

### Привязка и результат

- `CaptureTransactionInput` содержит C (`operation_id: EntityUid`), полную `OperationLeaseRef` L и [SourceCapturePreparation](source-capture-dag-contracts.md#c2-source). Проверять исходные значения без копирования полей в параллельные модели. Для read рассмотреть тот же запрос. Отдельная модель идентичности требует доказательства дополнительной гарантии.
- `CaptureAdmitted` подтверждает проверенную L для C в A. Предложение владельца — передавать C, request_fingerprint и исходную L. Подлинность результата удостоверяет Engine. Доступ к БД из этих данных не следует.
- `CaptureCommitted` связывает C, исходный fingerprint и точный SourceCaptureRef. При совпадении ранее подтверждённого C с запросом вернуть сохранённый результат после [подтверждения отката новой A и завершения очистки](dag-transactional-python-node.md#44-восстановление-без-гонки). Закрытая или завершённая L этому не препятствует. Не переоткрывать L, не приобретать удержания повторно и не выдавать новое право чтения. Подготовленный ref не заменяет сохранённый результат. Для нового C с прежним capture_uid требуется собственное решение Source.
- Некорректная форма отклоняется до эффекта. Сохранять исходные отказы Source и Artifacts, `PublicationInfrastructureError`, `UnknownCommitOutcome` и отмену. Окончательный отказ допустим только по [правилам выхода Engine](dag-transactional-python-node.md#44-восстановление-без-гонки).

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

## Условия реализации и приёмки

**OPEN · журнал.** Для SOURCE_CAPTURE в существующем журнале проверить [OperationKind](../../backend/app/dataModel/artifacts/lifecycle/operation/kinds.py), [OperationRecord](../../backend/app/dataModel/artifacts/lifecycle/operation/record.py), [StoredTerminalCodec](../../backend/app/db/repositories/sqlite/snapshotCore/operations/terminalCodec.py), [проверку evidence](../../backend/app/db/repositories/sqlite/snapshotCore/operations/publicationEvidence.py) и [SQL-инварианты](../../backend/app/db/migrations/0001_initial.sql#L1522). При rollback создание C также откатывается. Защита исходного запроса после отката определена в [Engine §4.3](dag-transactional-python-node.md#43-атомарный-допуск-и-исход-попытки). Долговременное хранение отказа после завершения требует отдельного обоснования. Переиспользовать внутренний порядок [claim_publication](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L127) без вызова его самостоятельной транзакции. Согласовать версию и каноническую проекцию fingerprint, совместимость с прежними исходами и проверку только собственных фактов L. [OperationStore._load](../../backend/app/db/repositories/sqlite/snapshotCore/operations/operationStore.py#L111) читает также Artifacts и для этой цели неприменим.

### Подтверждение команды для Capture

**PROPOSED.** В [контракте попытки Engine](dag-transactional-python-node.md#вход-в-попытку) сначала проверить вариант с C из `CaptureTransactionInput.operation_id` через [объявленную проекцию K](publication-operation-exclusivity.md#1-инвариант-и-границы). Адаптер открывает `transaction(C)`. Полный запрос поступает в `admit`, где Publication сверяет привязку к C и L. Вариант владельца `attempt(A, input: I)` с исходным типизированным входом вместо отдельной передачи C рассматривать, если до admit требуется дополнительный факт из I. Не передавать два независимых источника C.

Для `Commit[O]` основанием служит фактический RETURN `prepare_commit` этой A. Для `Rollback[O]` с прежним успехом — сохранённый результат, проверенный `admit`. При откате с отказом сохранить соответствующий подтверждённый отказ. Publication задаёт допустимое значение O, Engine сверяет его с [фактическим результатом](dag-transactional-python-node.md#46-происхождение-подготовки-и-порядок) до выхода. Запрещены повторная сборка ref из неподтверждённого входа и выдача предварительного результата как окончательного.

**OPEN.** Согласовать выбор входа и точную проекцию RETURN в O. Проверить подмену команды, значения или попытки при совпадающем C. Требования к [допуску участника](dag-transactional-python-node.md#одноразовый-допуск-участника), [физическому выходу](dag-transactional-python-node.md#допуск-commit-и-физический-выход) и [передаче ACK](dag-transactional-python-node.md#подтверждение-команды-внутри-attempt) ведутся в Engine. Приёмка исполнения — по [§5](dag-transactional-python-node.md#5-что-закрыть-до-решения-о-реализации).

**OPEN · контракты.** Предложенные каталоги — `backend/app/application/publication/capture/` и `backend/app/dataModel/publication/capture/`. До реализации согласовать классы, модули, зависимости конструкторов, входы, результаты и ошибки, переиспользование моделей и сохранение диагностики. После отдельного разрешения соблюдать порядок поставки от контрактов к внутренней записи и согласованным привязкам. Изменения схемы, Engine и чужих модулей этим планом не разрешены.

### Проверки Publication

| Сценарий | Критерий |
|---|---|
| Проверка журнала | Проверить каждую строку [классификации](#исход-операции-после-барьера), включая несовпадение привязки при двух разных исходах A. Отличать достоверное отсутствие строки от невозможности прочитать журнал. |
| Ошибка после append, на удержании или при освобождении writer | Другая сессия SQLite не видит промежуточных строк. Подтверждённый rollback не оставляет новых фактов A, включая C. Сохраняются более ранние удержания. |
| Возврат прежнего результата | Закрыть L после первоначальной публикации C. Подтвердить тот же C без изменения записей L и удержаний. Чужая привязка должна сохранить прежний результат в журнале. |
