# Домен Time

## Шкала и операции DAG

Точка принадлежит одному миру и одной timeline. Координата состоит из секунд
signed int64 и остатка 0…999999999 наносекунд. Длительность имеет ту же
точность и секунды 0…2^63−1. Нормализация использует floor division.
Проверяется конечный результат. Интервал полуоткрытый, допускает равные концы.
Сравнение и интервал требуют общего scope. Час равен 3600 секундам.

Точные поля входов, результатов, отказов и сигнатуры приведены в
[§§10–11 owning-плана](../.cursor/plans/time-domain.md#10-explicit-proposed-time-pojo-актуальная-детализация-карты-6).
Нулевая длительность допустима на входе prepare_advance и даёт
TimeAdvanceMustBePositive. Положительный результат содержит base и точный
интервал. Он не меняет состояние мира. Current capture привязан к активной
publication, historical capture к snapshot. Head ветки может быть унаследован.

## Календарь и настройки мира

Нормативная схема данных и операций задана §§29–31 с уточнениями §§33, 36,
38–39 и принятой границей §46 owning-плана. Настройки принадлежат конкретному
миру; домен Time владеет операциями над длиной суток, реестрами календарей
и эпох, выбранным календарём и начальным anchor.
Имена календарей, месяцев и эпох расширяются записями реестра. Закрыты только
семантики предикатов, преобразований и режимов. Настройки используют общую
POJO policy для missing/null и REF-W. Проекция и обратное преобразование
работают с одной закреплённой версией и явным бюджетом. Точные поля и
варианты ошибок определены §§29.4 и 36. DAG явно выбирает чтение, подготовку
изменения и последующее принятие. Snapshot атомарно принимает время и эффекты.

Для действия DAG собирает предложение времени и все последствия действия
от одной исходной публикации в один `PatchSet` с общим `operation_id` и
передаёт его в публичный `IWorldSnapshotApply.apply`. Snapshot записывает
секции и меняет голову мира в одной транзакции. Если обработчик секции
отказывает или проверка ожидаемой головы выявляет конфликт, Snapshot
откатывает все изменения этой операции. При потере ответа после commit
повтор с тем же `operation_id` и тем же содержимым возвращает сохранённый
результат.

## Контракт записи clock state и history

Уточнение от 2026-12-09 по сверке TIME IMPL и междоменного координатора,
зафиксированное по поручению пользователя. Это нормативный контракт;
наличие реализации и результаты проверок учитываются отдельно в §44–44.1
owning-плана. Новая публичная операция DAG этим разделом не вводится.

### Граница writer и storage

Сохраняются `ITimeCommitBinding.bind(scope:CommitScope)->IBoundTimeStateWriter`
и `IBoundTimeStateWriter.append(request:TimeStateAppend)` с результатом
`TimeStateAppended | TimeAppendConflict`. `TimeStateAppend` содержит
`operation_id`, назначенный `snapshot`, исходный `patch:TimeAdvancePatch`,
`next_publication` и `source:SectionSourceBinding` из того же Snapshot context.
Source не добавляется в аргументы `bind`; Time не назначает target identities.

`BoundTimeStateWriter` повторно читает accepted base через существующий
required reader в borrowed scope. Несовпадение base возвращает
`TimeAppendConflict` до записи. Application writer зависит от типизированного
внутреннего storage-порта с методом
`append(request:TimeStateAppend, scope:CommitScope)->TimeStateAppended`
(async), реализуемого `SqliteTimeStateStore`. Store не возвращает base conflict:
он отвечает за сериализацию, проверку занятых target keys и обе INSERT.
Domain validation не дублируется в store. Собственные transaction, commit,
retry, upsert и замена существующих rows запрещены.

State хранит `StoredTimeState` в существующем JSON-формате; point равен
`patch.proposal.interval.end`. History хранит исходный `TimeAdvancePatch`,
включая header и proposal. `TimeStateAppended` содержит точные state/history
refs назначенного snapshot и возвращается только после обеих записей.
Acknowledgement и последующий `SectionApplyReceipt` не подтверждают commit.

Занятый точный target key state либо history даёт
`TimeCommitFaultCode.TARGET_COLLISION`, даже при равных bytes. Проверка выполняется
до INSERT в borrowed transaction. Преобразование исключения INSERT в collision
допустимо только при доказанном нарушении соответствующего unique constraint;
общий `IntegrityError`, FK, CHECK и NOT NULL не классифицируются как collision.
Прочие storage failures остаются infrastructure failures с сохранением причины.

### Representation и диагностика history

`TimeHistoryCodec(limits:DecodeLimits)` предоставляет
`encode(patch:TimeAdvancePatch)->bytes` и `decode(payload:bytes)->TimeAdvancePatch`.
Используются существующие `TIME_SECTION_SCHEMA`, root 31107, canonical encode,
`content_digest`, `decode_bounded` и `validate_decode_limits`; новый wire root
не вводится. History format равен 1; checksum вычисляется по точным сохранённым
canonical bytes. Encode проверяет bounded round-trip. Limits явно передаёт
composition; production default этим контрактом не назначается.

Неверная конфигурация limits даёт `TypeError`/`ValueError` при construction.
Отказ bounded decode обозначается `HISTORY_DECODE_REJECTED`
(`time.history.decode_rejected`) с сохранением cause: он не доказывает
повреждение bytes, поскольку `CanonicalEncodingError` включает budget failures.
Разбор текста исключения для различения причин запрещён. Более точное разделение
требует отдельного typed контракта владельца encoding.

Codec отвечает за representation; adapter — за row/version/checksum/provenance.
Version, checksum и decode проверяются последовательно как зависимые стадии.
После успешного decode независимые provenance отношения проверяются вместе.
`TimeHistoryProvenanceMismatch` сохраняет `history_ref:SectionHistoryRef`,
`expected_operation_id:EntityUid`, `stored_snapshot_id:EntityUid`,
`stored_world_uid:EntityUid`, `stored_operation_id:EntityUid` и
`patch:TimeAdvancePatch`. Сверяются row snapshot/world/operation и patch
operation/end world/timeline с ожидаемыми ref/origin. Неполные row-данные
не превращаются в выдуманный полный `WorldSnapshotRef`.

### Граница последующего чтения history

Production consumer `read_history` в текущем срезе не найден. Его подключение
не является prerequisite writer и positive public apply. History не служит
fallback для clock state и не вычисляет clock replay.

Для будущего `read_history(ref:SectionHistoryRef, expected_operation_id:EntityUid,
scope:CommitReadScope)->TimeAdvancePatch` внешний caller получает metadata
точного `ref.snapshot`, проверяет identity и передаёт её `operation_id` как
origin. Current head и `scope.operation_id` читающей операции не заменяют origin.
Time самостоятельно не читает чужую Snapshot metadata. При записи authoritative
operation уже содержится в `TimeStateAppend`; storage tests используют явно
проверенную fixture. Это не доказывает готовность внешнего history-read маршрута.

Admission будущего read: wrong section key/player snapshot — input contract
failure до SQL; unsupported ref version — `UNSUPPORTED_HISTORY_VERSION` до SQL;
после exact lookup отсутствие — `REQUIRED_HISTORY_MISSING`; unsupported row
version — version fault до checksum/decode. Несовпадение поддерживаемых ref/row
versions — несогласованность адреса и строки, без выбора другого decoder.
Exact carrier input-address failure остаётся OPEN до реализации read-маршрута;
state-specific коды для него не переиспользуются.

### Общая транзакция Snapshot

Порядок сохраняется: Time state/history → immediate receipt C2 → Snapshot
metadata/handoff → CAS → terminal → общий commit. State/history FK на snapshot
используют `DEFERRABLE INITIALLY DEFERRED`, operation FK остаётся immediate.
Нет глобального PRAGMA или отдельного commit ради FK. IO, cancellation,
scope revocation и unknown outcome не превращаются в business refusal.
Ошибка COMMIT означает `UnknownCommitOutcome` с quarantine/revoke, а не
доказанный rollback. После подтверждённого commit cancellation не доказывает
отсутствия durable записи. Replay принадлежит Snapshot operation ledger,
повторного domain append при terminal replay нет.

## Размещение и зависимости

Карта пакетов задана §31. Time values не зависят от World settings. Чистые
преобразования календаря читают World POJO. Runtime settings preparation
принадлежит Time: World в существующих именах и путях обозначает scope,
а не foreign owner. Validator/projector/resolver внутри этой операции —
локальные алгоритмы Time. DAG выбирает публичную операцию, но не управляет
её внутренними стадиями. Отдельный принятый initial маршрут передаёт
PreparedInitialSettings через DAG в Time initial preparation. Прямые операции ядра работают
без логгера. Emitter и server route из §47 подключаются при интеграции.

## Правила проекции

Ordinal 0 соответствует первому дню астрономического года 0. Условие
YEAR_MODULO истинно при (year − offset) % modulus == residue.

Календарь задаёт упорядоченный базовый год и список правок. Для каждой правки
должны выполниться все предикаты all_of и ни один из none_of. YEAR_RANGE включает
обе границы. INSERT_SPAN добавляет отсутствующую запись после указанного span
(после null — в начало). REPLACE_SPAN и REMOVE_SPAN требуют существующую цель.
Каждый полученный год содержит хотя бы один день. Валидатор проверяет области
по границам YEAR_RANGE и периодические классы YEAR_MODULO в пределах явного
бюджета. Исчерпание бюджета возвращает CalendarBudgetExceeded.

При NO_YEAR_ZERO внешний −1 соответствует астрономическому 0. Дата привязана
к точной координате anchor вместе со временем суток. Длина суток равна
hours_per_day × 3600 секунд. Дни с counts_in_week=false имеют weekday=None и
пропускаются в счёте недели. В CONTINUOUS счёт ведётся от week_anchor_ordinal,
в RESET_AT_YEAR начинается с week_anchor_index в каждом году. Период выбирается
по последней уже наступившей границе (from_hour, from_minute). Эпоха выбирается по
последнему началу для этого календаря, включая точное совпадение наносекунд.
Реформу отличает version ref. Для исторической подписи DAG запрашивает версию
в том же snapshot, что и часы.

## Публичные границы

| Владелец | Операции и результат |
|---|---|
| TimeArithmetic и TimeConversions | add, compare, interval, elapsed, from_seconds, from_hours. Переполнение и несовместимые scope дают типизированные отказы. |
| TimeReader | read_current проверяет ожидаемую publication через внедрённый источник. read_historical читает один закреплённый snapshot. |
| TimeAdvancePipelineOpenPipeline | prepare_advance принимает operation_id, текущий capture и длительность. Повтор на том же входе даёт тот же proposal. |
| CalendarValidator и CalendarProjector | validate проверяет полные настройки. project и resolve вычисляют дату или координату по явной версии. |
| WorldTimeSettingsReader и WorldCalendarResolver | Текущий или исторический capture включает версию каждого календаря. resolve_at выбирает версию по registry key. |
| Time settings preparation (существующие World* классы) | prepare_calendar_create/update/select/remove, prepare_epoch_create/update/remove и prepare_hours_change возвращают PreparedTimeSettingsChange с before, after, expected publication, effective_at и operation_id. |
| World initialization | prepare_initial получает STANDARD или AUTHORED, заранее захваченный UTC и бюджет. AUTHORED требует явных anchors. В STANDARD отсутствие origin означает использовать переданный UTC. |

Изменение длины суток привязывает каждый календарь к моменту изменения. Для
недопустимого текущего часа требуется явный replacement origin. Выбор новой
версии сохраняет предыдущее представление для исторических чтений. World
предоставляет настройки конкретного мира. Домен Time владеет операциями над ними.
Поле legacy current_tick и номер хода не задают координату нового ядра.

### Публичное управление записями Time

Pure подготовка нескольких команд реализована как
TimeSettingsBatchPipelineOpenPipeline.prepare_batch(PrepareTimeSettingsBatch).
Команды используют один исходный base, исполняются последовательно над рабочими
настройками и расходуют общий календарный бюджет. Успех — один
PreparedTimeSettingsChange; отказ — SettingsBatchInputMismatch с исходными
индексами несовпадающих base либо SettingsBatchRefused с индексом команды и
конкретной причиной. Промежуточные настройки не становятся accepted capture.
TimeSettingsSectionPipelineOpenPipeline.prepare_section(PrepareTimeSettingsSection)
упаковывает готовый change в WorldTimeSettingsSection либо возвращает все
SettingsSectionContextMismatch issues в порядке operation/publication/scope.
Порядок и отсутствие повторных codes проверяет сам carrier; все issues относятся
к одному request. Все восемь одиночных prepare-операций повторно валидируют
свой concrete request до исполнения календарного алгоритма.
Он не повторяет календарную подготовку и не подтверждает commit. Exact методы,
пути, статусы проверки и оставшиеся integration gates приведены в S2–S4 плана.

Time обязан предоставить DAG типизированные публичные методы чтения, записи
(создания и изменения) и удаления доменных записей, включая записи настроек.
Для каждого вида записи контракт определяет идентичность и область действия,
допустимое изменение, результат и причины отказа. SQL-чтение и SQL-запись
выполняются внутри домена через его репозитории. DAG обращается к домену
исключительно через публичные операции. При принятии действия доменная запись
выполняется в общей транзакции Snapshot вместе с остальными эффектами и CAS.
Подготовка proposal и подтверждение записи имеют разные результаты.
Для версионированных настроек удаление из действующей версии сохраняет
данные, необходимые для чтения удерживаемых исторических версий.

Самостоятельное изменение настроек использует тот же путь, что и изменение
в составе действия: доменные операции через DAG подготавливают owning section,
DAG передаёт готовые секции в публичную assembly и затем в Snapshot.apply.
Producer не вызывает Snapshot.apply и не возвращает подтверждение commit.
Подтверждение возвращает Snapshot: COMMITTED и назначенная publication.
Сохраняются операции смены длины суток, создания/обновления/выбора/удаления
календаря и создания/обновления/удаления эпохи. Исторический
TimeSettingsWriteOpenPipeline с вложенным apply отозван. Сами настройки и
восемь существующих prepare-методов сохраняются. Exact proposed producer
секции и отдельный batch-контракт приведены в S2–S4 owning-плана;
они требуют проверки DAG-координатором и решения пользователя. Статусы приведены в
[owning-плане](../.cursor/plans/time-domain.md#публичные-методы-time-для-записей-и-настроек).

При смене длины суток Time проверяет ключи замен и обходит календари в
порядке capture. Для явной замены используется переданный origin, иначе
Time выполняет внутреннюю проекцию прежней версии и проверяет допустимость
часа. При обновлении календаря проекция старой версии предшествует проверке
replacement anchor, включая явную замену. Time валидирует полный кандидат
и возвращает PreparedTimeSettingsChange либо предусмотренный отказ.
Эти вычисления остаются внутри одной публичной операции.

## Части суток

Существующий `resolve_world_time_settings(raw, ctx, budget)` объединяет
structural resolution и semantic validation внутри Time-owned операции.
Разделение этих внутренних стадий через DAG не требуется. В режиме validate
недопустимое переданное значение даёт диагностику с кодом и путём.
В runtime resolver разрешает две замены: ошибочный hours_per_day получает
штатные 24 часа, ошибочный from_minute — 0 минут. Общий resolver
регистрирует WarningError для каждого восстановленного поля. Отсутствие этих
полей применяет тот же default без предупреждения. Остальные обязательные
значения и ссылки при ошибке блокируют получение настроек.

После структурного разрешения resolver передаёт полный кандидат во внутренний
CalendarValidator.validate. Валидатор проверяет весь кандидат,
включая уникальность границ периодов после замены минуты. Независимые
ошибки календарей, выбранного ключа и эпох возвращаются общим отчётом.
Бюджет вычислений принадлежит вызывающей стороне. Эта политика применяется
при чтении полного входного документа; patch сначала требует merge.

Части суток — N+1 записи реестра `CalendarPeriodRegistry` в определении
календаря мира. Мастер задаёт состав, названия и границы периодов.
Каждая запись содержит стабильный ключ `system_period`, подпись
`display_period` и время начала (`from_hour`, `from_minute`). При отсутствии from_minute применяется 0. Допустимы целые значения 0–59. Нужна запись с
началом в 0. Границы уникальны и лежат внутри суток. При проекции Time
возвращает ключ периода с самой поздней уже наступившей границей.
Обычный земной мир получает 24-часовые сутки и стандартный набор World.

Для STANDARD при H ≥ 4 начало ночи равно 0, утра — ceil(H/4), дня —
ceil(H/2), вечера — ceil(3H/4). Значение границы включается в новый период.
Для H=24 это 0, 6, 12 и 18 часов, для H=10 — 0, 3, 5 и 8.
Авторский календарь задаёт свои границы через CalendarPeriodRegistry.
| Длина суток | Начало периодов STANDARD |
|---|---|
| 1 час | 00:00 — утро, 00:20 — день, 00:40 — ночь |
| 2 часа | 00:00 — день, 01:00 — ночь |
| 3 часа | 00:00 — утро, 01:00 — день, 02:00 — ночь |

Стандартный набор World использует русский текст display-полей. Перевод для
языка пользователя принадлежит отдельному механизму представления. Стабильные
system-ключи сохраняются при переводе. Неделя начинается с понедельника.
Сезоны по месяцам: зима — декабрь–февраль, весна — март–май, лето —
июнь–август, осень — сентябрь–ноябрь. Начальный реестр эпох пуст.
Григорианский календарь использует обычные длины месяцев и вековые исключения
високосных лет. Опорный четверг — 1970-01-01. Эти данные определены только
в стандартном наборе World. AUTHORED может задавать другие названия, сезоны,
длину недели и эпохи.

**Требование к будущей реализации.** Мастер мира сможет задать в настройках
календаря зависимость границ периодов от дня внутри сезона. Например, в одном
мире светлая часть суток весной постепенно удлиняется, а в другом длится
одинаково всю весну. World валидирует и версионирует эту настройку через
публичный контракт настроек. Time вычисляет границы для конкретной даты по
закреплённой версии. При отсутствии сезонной зависимости используются
фиксированные границы периодов. Формат зависимости и правила вычисления
предстоит определить при проектировании этого механизма.
