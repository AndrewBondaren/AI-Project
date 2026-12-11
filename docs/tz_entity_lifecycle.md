# Жизненный цикл сущностей: актуальность, замещение и история

**Актуальность статусов, 2026-12-11.** Локальный scope варианта А реализован и прошёл независимую приёмку; единый реестр actual evidence и границ PASS — [основной план](../.cursor/plans/entity-lifecycle.md#сведение-критериев-и-actual-evidence--2026-12-10). Утверждения датированных проектных разделов ниже «fixture-код ещё не создан», «реализация не разрешена», «код не разрешён», а также OPEN локальных exact unions/registrations/evidence/atomic binding описывают этап до реализации и superseded указанным сведением. `mock_lifecycle_world` существует в test-support; generic core, native/terminal bindings и joint SQLite composition реализованы. Это обновление статуса, не изменение нормативных схем или требований. Production producers/adapters, самостоятельные proposed read API, Transformation, вариант Б, bulk, overlapping chains и checkpoint/recovery не объявляются реализованными; общий C1–C6/N5 здесь не принимается. Исторические реестры LC-C/LS-Q ниже не являются новым списком блокеров принятого локального scope.

**Решение пользователя о границе доказательств, 2026-11-21:** Lifecycle владеет собственными apply predicates, типами и достаточностью их operands, exact источниками и сохранением typed evidence через prepare_section. Предметный смысл подтверждений проверяет предметный владелец. Snapshot не достраивает Lifecycle evidence; он отвечает за общую transaction/lifetime, expected publication, assigned refs, admitted boundaries, receipt/CAS/commit/rollback/unknown и совместимость объявленного доступа. Карта каждого predicate и минимальные предложенные native/capability дельты — [owning контракт](../.cursor/plans/entity-lifecycle-binding-apply-contract.md). Решение о владельцах не принимает новые DTO или доступы автоматически; проверка ведётся на готовых synthetic A/B inputs и mock_lifecycle_world, без требования реальных producers/SQL.

**D1–D7 приняты пользователем через координатора, 2026-11-21.** Активные схемы локальной v1 описаны в entity-lifecycle-local-contracts.md: Prepared без header; singleton Create/End/Reactivate и многосоставной Replacement; explicit many-to-many coverage; NoDomainMutation запрещён для всех видов/операций (required prepared domain patches); synthetic Reactivate после End, отказ после Replacement; test-support mock_lifecycle_world («mock-мир Lifecycle») с typed facts, начатым состоянием и одним timeline только в fixture. Порядок участников каждой стороны Replacement незначим для domain semantic retry equality, но входной порядок представления сохраняется. Publication exact request fingerprint и patch order/ordinal не меняются. Эти решения закрывают прежние пользовательские OPEN по D1–D7 и пунктам 4–5 в локальной v1; production-выводы из mock не делаются. Exact union/registrations/atomic boundary проходят техническую сверку. Fixture-код ещё не создан, реализация не разрешена.

Локальная конкретизация варианта А по заданию координатора: [предложение exact контрактов](../.cursor/plans/entity-lifecycle-local-contracts.md), 2026-11-21. Предложенная граница представления: PreparedLifecycle — чистая запись перехода и базы, без PatchHeader; native wrapper на основе PatchData создаётся prepare_section и содержит prepared без копирования полей. Это устраняет прежнее смешение prepared/native; D1–D7 приняты; exact схемы и bindings проходят техническую сверку координатора. Production producers/adapters вне этого задания.

Актуальная документальная сверка: [finite roster и сквозные критерии варианта А](../.cursor/plans/entity-lifecycle-mock-roster.md). Старые POJO ниже помечены superseded; production Hydrology/W3, SQL/adapters, read API и полный CRUD не являются условиями старта варианта А. Наличие карты не означает выполненных codec/runtime проверок новой section.domain_evidence.

## Критическое требование пользователя — границы приёмки и реализации

2026-11-21: текущий план Lifecycle принимается и реализуется в согласованном scope. Детализация контрактов и интеграции, вынесенные пользователем в отдельный план, не блокируют его приёмку. Нельзя расширять критерии текущего плана задачами будущих работ без решения пользователя. Требование архитектуры до реализации относится к текущему объёму, а не ко всем будущим возможностям домена. Необходимые детали текущей реализации конкретизируются без расширения scope.

Это уточнение имеет приоритет над прежними общими gate-формулировками этого ТЗ: OPEN отдельного плана остаётся отложенной задачей, не препятствием текущей приёмке. Обязательные критерии проверяются внутри согласованных границ; правило не объявляет автоматический PASS, production readiness или code-go. Подробный критерий проверки соблюдения scope закреплён в основном плане.

## Актуальный скоуп по сверке координатора — 2026-11-21

Источник решений пользователя: [основной план, вариант А](../.cursor/plans/entity-lifecycle.md#текущий-скоуп-dag--вариант-а-развитие-б-отдельно); апдейт назначенного координатора Between domain operations. Этот раздел уточняет исторические OPEN ниже: отсутствие реальных предметных producers/adapters больше не блокирует локальное проектирование на готовых типизированных входах. Exact generic contracts и atomic boundary остаются обязательными. Это не code-go и не полная приёмка Lifecycle.

### Текущий маршрут А

Под существующей prepare_changes проектируются самостоятельные operation leaf prepare_lifecycle_create/replacement/end/reactivate/section. Первые четыре непосредственно вызывают соответствующие Lifecycle*PipelineOpenPipeline.prepare_* с PrepareLifecycle*[T] и возвращают PreparedLifecycle*[T] либо LifecycleFieldError/LifecycleLogicError. Последний вызывает LifecycleSectionPipelineOpenPipeline.prepare_section(PrepareLifecycleSection) и возвращает LifecycleSection либо concrete owning section refusal. Наличие этих имён не закрывает полные схемы ошибок, public IO, NodeId или engine binding; точная карта — в основном плане.

prepare_changes передаёт готовую typed коллекцию переходов вместе с operation_id, expected_world и domain_evidence в подготовку секции. Между leaf нет скрытых CALL; сервис Lifecycle не хранит mutable накопитель. Уже готовые результаты не готовятся повторно. Отказ прекращает зависимый путь. Success маршрута — LifecycleSection → общий assemble_patch_set → apply_snapshot. Подготовка не является commit; проверки актуальности/применения Snapshot не отменяются наличием prepared результата.

Вариант Б — родитель prepare_lifecycle_changes над теми же leaf — вынесен в [lifecicle-todo.md](../.cursor/plans/lifecicle-todo.md). А и Б могут сосуществовать для разных сценариев, для одного набора выбирается один маршрут. Б не реализуется сейчас и не блокирует локальный контракт А. Это не другая доменная реализация и не разрешение перекрывающихся переходов.

### Проверки на синтетических типах и массовые результаты

Реальные предметные домены/объекты, конкретные внешние producers и storage adapters вне текущего scope. Контракты предъявляются на моках и синтетических специализациях: generic typed input/evidence/output/refusal и граница атомарности должны быть определены полностью. Production readiness моками не доказывается. Предметная история остаётся у предметного владельца; Lifecycle хранит собственные факты существования/преемственности. Физическое удаление рассматривается отдельно; искусственные настройки и произвольное редактирование истории в текущий маршрут не вводятся. Read current/history не добавляются автоматически в write flow.

| Синтетический случай | Подготовка | Native результат | Эффект успешного атомарного применения |
|---|---|---|---|
| 100 независимых Create[Npc] | Typed коллекция 100 PreparedLifecycleCreate[Npc] в changes | Одна LifecycleSection, 100 patches | 100 history operations и соответствующие lifecycle-проекции вместе с остальным PatchSet |
| Один допустимый Replacement со 100 участниками | Один prepared transition | Один patch | Одна history operation со всеми участниками и соответствующие проекции |

Npc — синтетический вид, не объявление существующего домена. Полные предметные payload в Lifecycle не копируются. До apply это prepared POJO в outputs/состоянии DAG и затем PatchSet, не опубликованная история. Число объектов не определяет число patches.

OPEN: отдельные вызовы против будущего bulk API (bulk не принят); exact mixed-type closed union; численные limits; checkpoint/persistence промежуточных результатов и restart recovery; полные evidence/refusal схемы и допустимая atomic apply chain. Автоматическое дробление атомарного набора на несколько commits запрещено без решения. Независимость переходов и отказ пересечения typed участников сохраняются; overlapping chains — [отдельный план](../.cursor/plans/entity-lifecycle-overlapping-transitions.md).

Критерии локальной проверки: typed prepared collection без Any/dict/callback; нет скрытого накопления; соблюдены два массовых примера; полный NPC payload отсутствует; до apply не появляется опубликованная история; отказ не даёт частичную секцию; одна секция не добавляется дважды; ordinal не подменяет цепочку состояний. Synthetic tests не заменяют будущую проверку реальных адаптеров. Пункты coverage/no-domain-patch решаются сначала на точных синтетических контрактах; реальные сценарии не являются gate локальной карты. Архитектура до реализации, без срезов.

## Решения пользователя 2026-11-21 — пункты 6–11

Приняты следующие принципы предложенного контракта. Они имеют приоритет над прежними OPEN по этим принципам; конкретные схемы и междоменная интеграция автоматически не принимаются.

| Пункт | Принято | Проверяемый критерий |
|---|---|---|
| 6. Вход секции | PrepareLifecycleSection содержит operation_id, expected_world, непустой changes из конкретно типизированных prepared-переходов и domain_evidence. Не копировать весь PatchSetData. Unknown, absent и inactive различаются; неполный capture отвергается | Базы переходов/evidence согласованы; нет latest fallback, Any/dict или необоснованного зеркала общего контекста |
| 7. Headers/dependencies | Lifecycle формирует собственные headers и необходимые dependencies. Атомарная совместная публикация сама по себе не требует dependency. Fingerprint проверенного payload поступает через публичный owning контракт | DAG не рассчитывает hashes/headers; Lifecycle не вызывает чужие codecs/validators; PatchRef и fingerprint не подменяют доказательство предметной допустимости |
| 8. Identity/retry | change_uid идентифицирует переход, operation_id — публикацию. PatchRef использует общий operation_id, зарегистрированный Lifecycle section_key и индекс во входном наборе как ordinal. Порядок сохраняется. Повтор change_uid внутри batch — отказ. Опубликованный повтор с тем же смыслом не создаёт историю, с другим смыслом — конфликт | Ordinal не трактуется как последовательность состояний; новый operation_id не сбрасывает проверку change_uid; чистый producer не заявляет опубликованный успех без подтверждённого состояния; общий UID назначается владельцем намерения один раз |
| 9. Ошибки | Разделить форму входа и логические отказы: неполный capture, несовпадение базы, duplicate change_uid, пересечение участников, недопустимое исходное состояние, неполное coverage, противоречивое evidence, mismatch identity/payload binding, конфликт существующего change_uid | Диагностика типизированно адресует поля/переходы/участников; ошибки подготовки не смешаны с apply; exact POJO/codes/paths ещё согласуются без дублей existing diagnostics |
| 10. Read/history/write | Lifecycle владеет моделями проекции и истории, чтение привязано к exact publication. Одна immutable запись на переход, история сущности — выборка по участию. История/проекция/связанные предметные изменения публикуются атомарно. Lifecycle не выполняет отдельный commit; Snapshot проверяет актуальность базы и управляет атомарным применением | Нет частичной публикации и latest rebase; unknown apply outcome разрешается контрактом общей операции, без нового UID. Exact разрешённая storage/handler/binding chain остаётся OPEN; registry не разрешает прямые междоменные вызовы |
| 11. Каталог/codec | Декларативный каталог фиксируется при composition: identifier, конкретный тип, owner и информация поддерживаемого представления. Без factories/handlers/domain callbacks. Обновление binding контролируемое, без переосмысления старой истории. Codec сохраняет concrete тип, основание, участников и identity; неизвестная версия — отказ | Round-trip без потери смысла; нет неявной миграции; registration связывает совместимые schema/codec/behavior по общему контракту. Exact классы/versions/registration ещё OPEN |

Остаток: owning producers X-ID/X-BASE/fingerprints, exact schemas/unions/errors, защита и lifetime чтения, storage/retention/apply binding и проверка координатором DAG. Пункты 4–5 (отсутствие предметного patch и кардинальность coverage) остаются OPEN по synthetic evidence-контракту; production-проверки отдельно. По актуальному scope А физическое удаление отдельно, искусственные настройки не вводятся; отдельный producer включён в карту А, exact контракт OPEN. Полная архитектура предшествует реализации, без срезов; код не разрешён.

**Принято пользователем 2026-11-21 (пункты 2–3):** один lifecycle-переход соответствует одному native patch на основе PatchData и одной записи истории. Replacement сохраняет всех участников в одной операции. На публикацию — не более одной непустой секции Lifecycle. Текущий scope допускает только независимые переходы от общей захваченной базы, без пересечения typed entity refs между переходами. Ordinal не задаёт последовательность состояний. Расширение с пересечением участников проектируется отдельно: [план](../.cursor/plans/entity-lifecycle-overlapping-transitions.md). Exact schemas/errors и междоменная приёмка остаются OPEN. Отдельный prepare_section включён в вариант А; exact контракт OPEN. Допустимость отсутствия предметного patch и кардинальность entity↔domain patch не приняты: пользователь поручил сначала проверить реальные записи.

Решение разработчика 2026-10-20: механизм устаревания выделяется в отдельный общий домен. Гидрология — первый рассматриваемый consumer, но контракт не ограничивается водой. Статус: целевая архитектура и проект контракта до реализации; миграция существующих доменов пока не выполнена.

## Расположение и ответственность

- `backend/app/dataModel/lifecycle/` — общие POJO жизненного цикла.
- `backend/app/application/lifecycle/` — общий consumer переходов жизненного цикла и их проверки.
- `backend/app/application/worldData/hydrology/systems/` — доменный consumer связности воды; определяет необходимость merge/split и новые параметры систем, возвращает предложение перехода DAG. DAG передаёт его публичной операции Lifecycle; прямой вызов из гидрологии запрещён.

Lifecycle владеет актуальностью сущности, связями с предшественниками и сохранением истории замещения. Доменные параметры, связность, физика, размещение и выбор основного объекта остаются в своих доменах. Устаревание здесь означает замещение сущности, а не течение времени или физический износ.

## Классы, папки и видимость — проект архитектуры

Требование пользователя 2026-11-17: архитектура домена первична. До кода принимается полная архитектура, включая данные, публичные и внутренние методы, ошибки, CRUD, чтение/историю и физическую публикацию. Затем она реализуется целиком по плану без частичных срезов. Наличие согласованного pure-контракта не разрешает начать его реализацию при открытой обязательной storage/publication архитектуре. Кандидаты классов ниже уточняются при этой общей приёмке, не становятся обязательными только потому, что перечислены в дереве.

Уточнение 2026-11-17. Ниже конкретное предложение структуры, а не описание существующих Python-классов и не приёмка новых DAG-нод. Публичность означает разрешённого caller-а, а не только отсутствие `_` в имени метода. Все новые типы принадлежат Lifecycle; используемые identity, publication и Snapshot-контракты остаются у своих владельцев. Состав полей новых запросов и результатов проходит отдельную POJO-приёмку L1 до кода.

```text
backend/app/
  dataModel/lifecycle/
    entityLifecycle.py                   EntityLifecycle
    lifecycleReplacement.py              LifecycleReplacement (предложение)
    reads/request.py                     LifecycleReadRequest, LifecycleHistoryReadRequest
    reads/capture.py                     LifecycleCapture, LifecycleHistory
    operations/create.py                 PrepareLifecycleCreate[T]
    operations/replacement.py            PrepareLifecycleReplacement[T]
    operations/end.py                    PrepareLifecycleEnd[T]
    operations/reactivate.py             PrepareLifecycleReactivate[T]
    operations/transformation.py         PrepareLifecycleTransformation[From, To] (TODO)
    changes/preparedCreate.py            PreparedLifecycleCreate[T]
    changes/preparedReplacement.py       PreparedLifecycleReplacement[T]
    changes/preparedEnd.py               PreparedLifecycleEnd[T]
    changes/preparedReactivate.py         PreparedLifecycleReactivate[T]
    changes/preparedTransformation.py    PreparedLifecycleTransformation[From, To] (TODO)
    results/errors.py                    LifecycleFieldError, LifecycleLogicError
    publication/section.py               LifecycleSection (интеграция OPEN)
    publication/prepareSection.py        PrepareLifecycleSection (exact schema OPEN)
    publication/patch.py                 LifecycleTransitionPatch(PatchData)
  application/lifecycle/
    reads/reader.py                      LifecycleReader
    reads/sourcePort.py                  ILifecycleReadSource
    changes/createPipelineOpenPipeline.py
      ILifecycleCreatePipelineOpenPipeline, LifecycleCreatePipelineOpenPipeline
    changes/replacementPipelineOpenPipeline.py
      ILifecycleReplacementPipelineOpenPipeline, LifecycleReplacementPipelineOpenPipeline
    changes/endPipelineOpenPipeline.py
      ILifecycleEndPipelineOpenPipeline, LifecycleEndPipelineOpenPipeline
    changes/reactivatePipelineOpenPipeline.py
      ILifecycleReactivatePipelineOpenPipeline, LifecycleReactivatePipelineOpenPipeline
    changes/transformationPipelineOpenPipeline.py (TODO)
      ILifecycleTransformationPipelineOpenPipeline, LifecycleTransformationPipelineOpenPipeline
    validation/transitionValidator.py    LifecycleTransitionValidator
    changes/changeBuilder.py             LifecycleChangeBuilder
    publication/sectionHandler.py        LifecycleSectionHandler (binding OPEN)
    publication/sectionPipelineOpenPipeline.py
      LifecycleSectionPipelineOpenPipeline (exact IO/refusal OPEN)
    publication/sectionCodec.py          LifecycleSectionCodec (native codec)
    storage/writePort.py                 ILifecycleWritePort
    composition/factory.py               фабрики wiring, без исполнения операций
```

Папки `reads`, `changes` группируют классы по ответственности. Публичные pipeline не помещаются в универсальный LifecycleService с `execute(kind, payload)`. Класс размещается в собственном модуле; Protocol конкретного pipeline допустим рядом с его реализацией, как в существующем Time. Внутренние классы не реэкспортируются как API для DAG. Конкретный SQLite adapter и pregame Pack adapter назначаются в L3 после выбора storage-контракта, а не создаются по предположению о схеме.

### Публичные методы для прямого вызова из DAG

**Принято пользователем 2026-11-17: отдельная generic-операция Reactivate[T].** Общего запрета реактивации завершённой записи нет. `End[T]` завершает активность сущности по доменному решению без удаления identity и истории. `Reactivate[T]` восстанавливает ту же сущность с прежним UID и предметным видом, если это допускается конкретными доменными правилами. Смерть/разрушение/засуха сами по себе не означают автоматического End; решение о переходе принадлежит предметному домену и поступает через DAG.

Публичный метод — `LifecycleReactivatePipelineOpenPipeline.prepare_reactivate[T](self, request: PrepareLifecycleReactivate[T]) -> PreparedLifecycleReactivate[T] | LifecycleFieldError | LifecycleLogicError`; соответствующий Protocol `ILifecycleReactivatePipelineOpenPipeline` имеет ту же сигнатуру. Caller — непосредственно DAG с конкретизированным T; зависимости — внутренние validator/builder и публичные POJO, без IO/commit/чужих callbacks. Внутренние `validate_reactivate` и `build_reactivate` не открываются DAG. Правило одного вида для Create/Replacement/End ниже распространяется также на Reactivate.

Предметный домен возвращает типизированное предложение допустимой реактивации и необходимые факты; DAG передаёт их Lifecycle. Lifecycle проверяет identity, исходную revision/publication, допустимость перехода по предъявленным фактам и ограничения истории, не вызывает домен и не заменяет его решение флагом `allow_reactivation=True`. Точная схема proposal/evidence и owning публичные методы ещё OPEN.

Обычное завершение и закрытие предшественника при Replacement различаются по причине и истории. Разрешение Reactivate после End не означает автоматического разрешения Reactivate после Replacement: существующие преемники и предметные ограничения должны быть проверены. Принятое правило водных систем сохраняется: восстановление прежнего состава создаёт новую систему; исторический родитель не реактивируется. Это ограничение конкретного сценария, не всех сущностей.

Каждый цикл End → Reactivate сохраняется в истории; реактивация не стирает прошлое завершение и не переписывает создание сущности. Принятая 2026-11-18 минимальная проекция содержит ссылку на сущность, активность и ссылку на последний переход; она не заменяет полную историю. Поле ended_by_change_uid исключено из обязательного состава проекции. В L1 требуется определить записи/переходы истории, причины завершения и связь с публикацией, исключив дубль execution journal Snapshot/Publication; окончательная модель хранения ещё OPEN.

Проверяемые критерии Reactivate: прежние UID и T сохранены; два последовательных End/Reactivate не теряют ни одного перехода; exact retry не добавляет повторную запись; конфликт payload/старая revision отвергаются; ограничения преемников не обходятся; запрет восстановления исторической водной системы соблюдён; реактивация и сопутствующее доменное состояние публикуются атомарно. Отказ при новом UID вместо восстановления, стирании завершения, безусловном разрешении после Replacement или доменном callback внутри Lifecycle. Подготовка чистая; физическая модель и точные ошибки принимаются в составе полной архитектуры до кода.

**Принято 2026-11-17: сохранить Replacement и добавить Transformation как возможность расширения с TODO.** Replacement[T] — замещение внутри одного предметного вида. Transformation[From, To] — отдельный явный контракт перехода между предметными видами; правило одного T ниже относится к Create/Replacement/End. Типы From/To не являются доменными payload или выбором алгоритма. Предметный домен рассчитывает преобразование; Lifecycle получает его через DAG и готовит общую историю по отдельно принятым правилам.

```python
# TODO LIFECYCLE-TRANSFORMATION: согласовать semantics, identity, cardinality,
# source completion, history, evidence, errors и publication до реализации.
# Только проект контракта; не исполняемая заглушка и не принятая DAG-нода.
def prepare_transformation[From, To](
    self, request: PrepareLifecycleTransformation[From, To],
) -> PreparedLifecycleTransformation[From, To] | LifecycleFieldError | LifecycleLogicError: ...
```

Публичный владелец — `LifecycleTransformationPipelineOpenPipeline`, Protocol — `ILifecycleTransformationPipelineOpenPipeline`, модуль `application/lifecycle/changes/transformationPipelineOpenPipeline.py`. Разрешённый будущий caller — DAG с конкретизированными From/To. Эффект подготовки — только immutable результат, без IO/commit/чужих calls. До закрытия TODO не реализуется runtime-заглушка и не регистрируется операция. Приёмка требует явных разрешённых пар, сохранения обоих типов при validation/codec, проверяемой истории и атомарности; конкретные проверочные сценарии определяются вместе с семантикой. Не считать любую пару автоматически допустимой, не сводить к Any или union и не заимствовать правила Replacement молча. Сохранение либо смена UID здесь ещё не решены.

**Принятое уточнение 2026-11-17: T обозначает предметный вид сущности, не домен.** Внутри одного домена возможны несколько видов сущностей с раздельными специализациями Lifecycle. Домен владеет предметным определением вида; Lifecycle использует его для связывания ссылок/предложения/evidence/результата, не получает весь предметный объект и не выбирает алгоритм по этому виду. Общая метка домена не заменяет вид. Конкретное переиспользуемое представление вида и его runtime schema определяются после инвентаризации, не придумываются вторым реестром.

Проверка приёмки: два различных UID одного вида допускаются типизацией с дальнейшей проверкой инвариантов; смешение двух видов даже одного домена отклоняется. Для существующих сущностей принадлежность UID подтверждается захваченными фактами конкретной публикации, поступившими через DAG: обёртка правильного generic-типа над UID чужого вида не является доказательством. Для новых сущностей проверяется соответствие вида принятому предложению и domain evidence; exact контракт ещё OPEN. Lifecycle не делает междоменных запросов для такой проверки. Native serialization/validation должна сохранять различимость видов, одной Python-аннотации недостаточно.

**Принято пользователем 2026-11-17: отдельные операции с типизированными generic-контрактами.** Create, Replacement и End сохраняют отдельные публичные методы и типы запросов/результатов. Параметр `T` связывает принадлежность ссылок на сущности во входе и выходе; это не domain payload и не выбор предметного алгоритма. На каждую операцию существует одна общая реализация правил Lifecycle. Методы `replace_water_systems`/`replace_states`, ветвления по T с доменными алгоритмами и универсальный `execute(kind, payload)` не вводятся.

Используются имена семейства Lifecycle из этого ТЗ: `PrepareLifecycleCreate[T] → PreparedLifecycleCreate[T]`, `PrepareLifecycleReplacement[T] → PreparedLifecycleReplacement[T]`, `PrepareLifecycleEnd[T] → PreparedLifecycleEnd[T]`. Они соответствуют обсуждённым CreateRequest/ReplacementRequest/EndRequest; параллельные классы-синонимы не создаются. Ранее предложенный единый `PreparedLifecycleChange` заменён этими отдельными результатами, не остаётся четвёртым публичным envelope. Упоминание prepared change ниже обозначает смысл подготовленного изменения, а не дополнительный класс.

Параметризация должна сохраняться во вложенных ссылках, предложении замещения и evidence, иначе generic был бы только декоративным. Конкретный существующий или новый тип ссылки, представление T, ограничения/invariance и runtime discriminator определяются общей POJO-приёмкой без копий EntityUid/PatchRef. Нельзя подставить `Any`, стереть T на публичной границе или считать одну аннотацию Python достаточной для runtime-проверки. Полная схема ещё OPEN; решение использовать generic принято.

На границе каждой согласованной DAG-ноды используются конкретизированные Input/Output/Error, например для водной системы; незамкнутый T в регистрации запрещён. Это не назначает новые NodeId. DAG вызывает prepare целиком; validator/builder закрыты. Гидрология вычисляет предметные параметры и возвращает их через DAG, Lifecycle не принимает доменные callbacks/strategies и не запускает чужую реализацию.

Проверяемые критерии принятого решения: (1) смешанные типы предшественников/преемников отвергаются статической проверкой; (2) неверно типизированный сериализованный вход отклоняется runtime-validation; (3) результат сохраняет конкретный T после native codec round-trip; (4) незамкнутый generic не допускается регистрацией; (5) две специализации используют одну реализацию операции, без domain imports/dispatch; (6) публичный контракт не раскрывает validator/builder/storage. Это требования будущей реализации, тесты не выполнены. Конкретные runtime/codec механизмы согласуются до кода.

Полные сигнатуры ниже — предлагаемый Python-контракт; названия POJO конкретны, но их полная схема ещё OPEN. `LifecycleFieldError | LifecycleLogicError` обозначает типизированные результаты отказа, не строку и не произвольный словарь. Чтение асинхронно; подготовка чистая и синхронная. Ни один prepare-метод не читает БД и не публикует состояние.

| Конкретный класс | Публичный метод | Смысл и эффект |
|---|---|---|
| `LifecycleReader` | `async def read_current(self, request: LifecycleReadRequest) -> LifecycleCapture | LifecycleFieldError | LifecycleLogicError` | Чтение запрошенных сущностей на согласованной публикации; только read |
| `LifecycleReader` | `async def read_history(self, request: LifecycleHistoryReadRequest) -> LifecycleHistory | LifecycleFieldError | LifecycleLogicError` | Чтение истории по явному scope и границе выборки; только read |
| `LifecycleCreatePipelineOpenPipeline` | `def prepare_create[T](self, request: PrepareLifecycleCreate[T]) -> PreparedLifecycleCreate[T] \| LifecycleFieldError \| LifecycleLogicError` | Подготовка первоначального создания, без предшественников |
| `LifecycleReplacementPipelineOpenPipeline` | `def prepare_replacement[T](self, request: PrepareLifecycleReplacement[T]) -> PreparedLifecycleReplacement[T] \| LifecycleFieldError \| LifecycleLogicError` | Подготовка merge/split/замещения: закрыть предшественников и создать преемников |
| `LifecycleEndPipelineOpenPipeline` | `def prepare_end[T](self, request: PrepareLifecycleEnd[T]) -> PreparedLifecycleEnd[T] \| LifecycleFieldError \| LifecycleLogicError` | Отдельная generic-операция завершения принята; точные условия OPEN, это не физическое удаление истории |
| `LifecycleReactivatePipelineOpenPipeline` | `def prepare_reactivate[T](self, request: PrepareLifecycleReactivate[T]) -> PreparedLifecycleReactivate[T] \| LifecycleFieldError \| LifecycleLogicError` | Восстановление прежних UID/T с сохранением всех переходов; без IO |

Каждый `I…OpenPipeline` повторяет ровно соответствующую публичную сигнатуру. DAG получает экземпляр через composition, вызывает одну принятую операцию и получает результат. Домены не получают эти экземпляры через DI. `prepare_end` не используется для засухи/временной потери функции.

Данные запроса должны содержать identity операции и scope, захваченные исходные lifecycle-факты с revision/publication evidence и конкретное намерение операции. `PrepareLifecycleReplacement[T]` ссылается на типизированное предложение `LifecycleReplacement[T]`, не копирует его поля. Capture содержит записи EntityLifecycle, а не вторую модель актуальности; связывание вложенных ссылок с T должно быть явным. Отдельные PreparedLifecycleCreate/Replacement/End[T] содержат только рассчитанные lifecycle-изменения и доказательства исходной версии; не доменные параметры, не чужие patches и не общий PatchSet. Представление patch должно переиспользовать принятую native Patch-модель; точный состав OPEN до сверки L1. Создание отдельного дублирующего envelope запрещено.

`WorldPublicationRef` уже существует в `dataModel/worldSnapshot/identity/publication.py` и является кандидатом на переиспользование для captured publication; новый аналог revision/head/world binding не вводится. Достаточность capture для проверки циклов и идемпотентности, правила полноты history read и конкретные коды обоих видов ошибок должны быть установлены в L1. Неполные факты не дают права на успешную подготовку и не вызывают скрытый дочитывающий callback.

### Внутренние методы и ответственность классов

`LifecycleSectionPipelineOpenPipeline.prepare_section(request: PrepareLifecycleSection)` возвращает LifecycleSection либо concrete owning refusal (exact тип OPEN). Caller — prepare_lifecycle_section варианта А. Ответственность: на переданной typed коллекции проверить общую базу, identity, независимость участников и coverage по принятому evidence-контракту, затем сформировать native patches/headers/dependencies и секцию. Внутренняя последовательность: проверка набора → построение результата; при отказе частичная секция не возвращается. Собственные классы/методы этой внутренней реализации и точные diagnostics ещё OPEN, их не следует подменять повторным запуском четырёх публичных prepare. Допустимы только POJO и собственная чистая валидация/построение; IO, чужие callbacks/codecs, mutable накопитель и commit запрещены. Критерии: 100 независимых Create дают 100 patches, один Replacement со 100 участниками — один; сохраняется порядок, повтор UID/пересечение/неполное evidence отвергаются. Это описание ответственности, не приёмка незавершённого exact контракта.

| Класс / порт | Методы и caller | Допустимые зависимости / эффекты | Проверка приёмки и признак нарушения |
|---|---|---|---|
| `LifecycleReader` | `read_current`, `read_history`; caller — DAG | Только `ILifecycleReadSource`, POJO; read собственного состояния | Возвращает данные одной подтверждённой версии; отказ, если смешивает версии или вызывает чужой pipeline |
| Четыре `Lifecycle…PipelineOpenPipeline` и их интерфейсы | По одному prepare-методу выше; caller — DAG | Validator, builder, POJO; без IO | Один вход → один результат, отсутствие изменений входа; отказ при выборе следующей внешней операции или persist |
| `LifecycleTransitionValidator` | `validate_create(request)`, `validate_replacement(request)`, `validate_end(request)`, `validate_reactivate(request)`; caller — соответствующий pipeline | Только переданные факты, типизированные diagnostics; без IO | Проверяет scope, identity, актуальность и применимые инварианты; отказ при дочитывании чужого состояния или создании доменных данных |
| `LifecycleChangeBuilder` | `build_create(request)`, `build_replacement(request)`, `build_end(request)`, `build_reactivate(request)`; caller — pipeline после успешной проверки | Только прошедшие проверку входы и POJO; без IO | Детерминированный change, история не теряется; отказ при публикации, генерации геометрии или выборе режима исполнения |
| `ILifecycleReadSource` | `read_current(request)`, `read_history(request)` с результатами Reader; caller — Reader | Binding чтения собственного хранилища; read | Одна захваченная версия и проверяемая полнота фактов; отказ при чужих внутренних SQL-таблицах или инициировании записи |
| `LifecycleSectionHandler` | `validate`, `apply`; кандидат behavior-binding, caller и вложенная цепочка OPEN | Только принятая граница behavior; без codec | Прямой Snapshot → чужой acceptance/writer не считается разрешённым через internal/DI/callback; до проверки native binding подключение запрещено |
| `LifecycleSectionCodec` | `encode`, `decode`; caller — PatchSetCodec после принятия binding | Native schema/canonical codec; без IO и behavior | Отказ при validate/apply, legacy conversion или второй схеме полей |
| `ILifecycleWritePort` | Контракт записи подготовленной секции в bound scope — точная сигнатура OPEN L3; caller — handler | Только собственное storage в переданной границе транзакции | Ошибка откатывает общую публикацию; отказ, если порт открывает независимый commit или вычисляет новый переход |

Внутренние методы validator/builder не являются отдельными операциями DAG. Их последовательность — «проверить вход → построить результат» внутри одной атомарной операции; детализация алгоритма и порядок независимых проверок фиксируются в L1/L2. При отказе builder не запускается. Это не новый порядок междоменных стадий.

Текущий Python уже разделяет behavior `DomainSectionHandler.validate/apply` и `SectionCodec.encode/decode`; `SectionRegistry.register(contract, handler, codec)` регистрирует их совместно с одним SectionContract. Это подтверждено чтением кода 2026-11-21. Общая инфраструктура реализована, но concrete Lifecycle binding и разрешённая nested chain остаются OPEN. Методы Lifecycle ниже — кандидаты, не приёмка подключения.

```python
# LifecycleSectionHandler: behavior only; nested invocation gate OPEN.
async def validate(self, section: LifecycleSection, context: SnapshotValidationContext) -> SectionValidation: ...
async def apply(self, section: LifecycleSection, context: SnapshotApplyContext) -> SectionApplyReceipt | SectionRefused: ...
# LifecycleSectionCodec: codec only.
def encode(self, section: LifecycleSection) -> bytes: ...
def decode(self, payload: bytes, version: FormatVersion) -> LifecycleSection: ...
```

Эти методы — кандидаты интеграции, не публичный CRUD-вход для DAG и не разрешение прямого междоменного вызова. Общие `SectionContract`, context, result и version не копируются в Lifecycle. Существующий `IWorldSnapshotApply.apply(PatchSet) -> SnapshotApplyResult` остаётся входом публикации; добавлять `Lifecycle.commit()` или вызывать handler из DAG запрещено. Наличие общей handler-инфраструктуры не разрешает Snapshot → Lifecycle acceptance/writer автоматически. Требуется отдельная проверка target nested chain и native binding; общий handler-протокол этим не отменяется. Pregame Pack binding также OPEN.

### Требования к интеграции Snapshot — proposed, не принятый binding

#### Подтверждённые контракты Snapshot и ограничения повторного использования

Сверено по current Python и ответу владельца Snapshot 2026-11-17; это статическая проверка наличия, не runtime evidence. Пути ниже относительно `backend/app/`. Accepted target отдельно указан и не выдается за уже работающий код.

| Статус / путь | Конкретный контракт в наличии | Что покрывает / чего не доказывает |
|---|---|---|
| Current `application/worldSnapshot/contracts/applyPort.py` | `IWorldSnapshotApply.async apply[S: DomainSection](self, patch_set: PatchSet[S]) -> SnapshotApplyResult` | Единый runtime publication-вход; нет нужды в Lifecycle.commit |
| Current `dataModel/patch/request/patchSet.py` | `PatchSet`: `format_version: FormatVersion`, `operation_id: EntityUid`, `preparation_fingerprint: RevisionHex`, `world_uid: EntityUid`, `timeline_id: EntityUid`, `turn_id: int` (strict, ≥1), `expected_world: WorldPublicationRef`, `expected_players: tuple[PlayerHeadExpectation, ...]`, `sections: tuple[S, ...]` | Идентичность подготовки, ожидания и секции; generic evidence поля нет и его добавление не обосновано |
| Current `dataModel/patch/changes/header.py` | `PatchRef(operation_id: EntityUid, section_key: SectionKey, ordinal: PatchOrdinal)`; `PatchHeader(ref: PatchRef, format_version: FormatVersion, depends_on: tuple[PatchRef, ...], artifacts: tuple[ArtifactRef, ...])` | Адресация patches/зависимостей/artifacts; не смысл entity_uid и не защита от подмены payload при прежнем ref |
| Current `dataModel/patch/sections/dependency.py` | `PreparedSectionDependency(section_key: SectionKey, section_fingerprint: RevisionHex)`; `PublishedSectionDependency(section_ref: SectionStateRef)` — значимые поля, discriminator сохраняется из существующей модели | Привязка к подготовленной/опубликованной секции; fingerprint не проверяет предметную согласованность UIDs |
| Current `application/patch/registry/sectionRegistry.py` | `SectionRegistry.register[S: DomainSection](self, contract: SectionContract[S], handler: DomainSectionHandler[S], codec: SectionCodec[S]) -> None` | Общая регистрация раздельных behavior/codec реализована; Lifecycle binding этим не принят |
| Реализованный общий контракт ARCH-DEC-1/2, сверка 2026-11-21 | Один SectionContract, отдельные DomainSectionHandler и SectionCodec | Повторная реализация split или второй registry Lifecycle не нужны; owning schema/manifest/errors остаются OPEN |
| Current `application/worldSnapshot/contracts/context.py` | `SnapshotApplyContext(validation: SnapshotValidationContext, world_snapshot: WorldSnapshotRef, player_snapshots: tuple[PlayerSnapshotRef, ...], scope: CommitScope, next_publication: WorldPublicationRef)` | Snapshot назначает Q/refs; домен не создаёт competing Q и не публикует под исходной P; context не публичный prepare Input |
| Current `application/worldSnapshot/storage/publicationStore.py` | `IWorldPublicationStore.async compare_append(self, scope: CommitScope, expected: WorldPublicationRef, next_publication: WorldPublicationRef) -> WorldCasResult` | Общий CAS-контракт достаточен; отдельный CAS/commit Lifecycle не нужен |
| Current `dataModel/patch/results/sectionResult.py` | `SectionRefused(category: SnapshotApplyOutcomeKind, diagnostics: tuple[FieldPathError, ...])`, минимум одна диагностика, категория COMMITTED запрещена | Concrete FieldPathError с настоящим path совместим; произвольный LogicError не принят автоматически |
| Current тот же модуль | `SectionApplyReceipt(section_key: SectionKey, states: tuple[SectionStateRetention, ...], history: tuple[SectionHistoryRetention, ...], changed: tuple[PatchRef, ...])` | Ссылки результата применения, не подтверждение commit; новый Lifecycle receipt не требуется |
| Current `dataModel/worldSnapshot/sections/retention.py` | `SectionStateRetention(state: SectionStateRef, artifacts: tuple[ArtifactRef, ...])`; `SectionHistoryRetention(history: SectionHistoryRef, artifacts: tuple[ArtifactRef, ...])` | Типы и проверки дублей существуют; полнота closure не вычисляется автоматически |

Current `WorldSnapshotService._apply_to_target(self, scope: CommitScope, validation: SnapshotValidationContext, sections: tuple[DomainSection, ...], snapshot: WorldSnapshotRef, players: tuple[PlayerSnapshotRef, ...]) -> AsyncIterator[tuple[SnapshotApplyContext, tuple[SectionApplyReceipt, ...]]]` в `application/worldSnapshot/service/worldSnapshotService.py` вызывает зарегистрированные handlers, предоставляет участок metadata/handoff и выполняет CAS. Это факт реализации общего механизма, не разрешение новой цепочки Snapshot → Lifecycle writer. Полная готовность public apply и concrete Lifecycle integration этим не утверждается.

**Архитектурные выводы из проверки владельца Snapshot:**

- `LifecycleEntityPatchBinding(entity_uid, patch_ref)` имеет отдельную семантику и не копирует PatchRef. Один patch может создавать несколько сущностей: повтор ref в bindings не должен автоматически запрещаться. Нужно согласовать кардинальность и exact coverage преемников, допустимость нескольких patches на entity и binding на fingerprint именно проверенной domain section. Соответствие только PatchRef недостаточно при замене его payload.
- Hydrology подтверждает свой публичный output и смысл domain facts. Lifecycle получает их через DAG; Snapshot не начинает вычислять гидрологическую семантику. Owning validator и admission path должны быть названы до принятия архитектуры. Минимальная generic Snapshot delta пока не доказана; сначала проектируется native lifecycle section с existing dependencies.
- Несколько change_uid в одной operation_id допустимы моделью patches/ordinal, принято mapping: один переход — один patch, ordinal — индекс входа. Publication retry не выявляет автоматически повтор change_uid в другой operation_id. Полнота capture и semantic uniqueness определяются Lifecycle без второго execution ledger.
- Pure prepare ошибки возвращаются DAG и не обязаны проходить SectionRefused. Для publication-boundary сначала перечисляются конкретные ошибки. Отношение без настоящего field path нельзя маскировать FieldPathError; при необходимости предлагается точный admitted union/carrier/codec delta владельцу Snapshot.
- Historical domain payload остаётся ответственностью своего владельца. Authoritative state/history closure нельзя вывести из одного receipt или metadata-ref. Новый retention POJO не требуется до доказанного недостатка существующего контракта.
- Разрешённая atomic write chain, физическое представление и pregame binding остаются архитектурными OPEN; initial gameplay-state registration не переносится автоматически на runtime. Общий протокол handler не отменяется, но его наличие не закрывает запрет прямого чужого acceptance/writer.

До закрытия этих вопросов не начинается реализация отдельного pure consumer, codec или writer. Сначала полная архитектура Lifecycle, затем реализация по плану без срезов.

По сверке 2026-11-17 current `PatchSet`, `PatchRef`, `SectionRefused` и `SectionApplyReceipt` существуют; разделение handler/codec принято как target ARCH-DEC-1/2; Lifecycle POJO, admission evidence и concrete write chain ниже предложены и остаются OPEN. Чужие контракты этим текстом не меняются.

**Предлагаемая передача через DAG.** Hydrology публично возвращает типизированные связи созданных доменных сущностей с подготовленными patch refs. DAG передаёт эти факты и lifecycle capture в публичный `prepare_replacement`. Lifecycle проверяет соответствие множеств предшественников/преемников и возвращает подготовленное изменение с конкретным binding к этим фактам. DAG передаёт результат в Snapshot вместе с доменными секциями. Snapshot проверяет identity/publication и привязку evidence к реально поданным refs/fingerprints; не рассчитывает гидрологию и не вызывает Lifecycle для повторного semantic acceptance. Кто и как записывает подготовленные lifecycle-данные в общей транзакции без запрещённого чужого writer — OPEN owning gate; автоматический callback не является решением.

Предлагаемые уточнения Input/Output/Error для L1 (модули относительно `dataModel/lifecycle/`):

| POJO / модуль | Предлагаемый состав и смысл | Ограничение |
|---|---|---|
| `LifecycleReadRequest`, `reads/request.py` | `publication: WorldPublicationRef`, `entity_uids: tuple[EntityUid, ...]` | Scope и exact version обязательны; runtime CommitReadScope не входит в запрос |
| `LifecycleCapture`, `reads/capture.py` | `publication: WorldPublicationRef`, `records: tuple[EntityLifecycle, ...]`, evidence полноты истории/операций | Evidence полноты ещё OPEN; отсутствие записи не доказывает отсутствие предка или повтора |
| `LifecycleEntityPatchBinding`, `publication/entityPatchBinding.py` | `entity_uid: EntityUid`, `patch_ref: PatchRef` | Предлагаемая связь с domain patch, не копия payload; кардинальность и reuse существующего типа проверяются в L1 |
| `LifecycleDomainEvidence`, `publication/domainEvidence.py` | `publication: WorldPublicationRef`, `operation_id: EntityUid`, `predecessor_uids: tuple[EntityUid, ...]`, `successors: tuple[LifecycleEntityPatchBinding, ...]`, зависимости `PreparedSectionDependency`/`PublishedSectionDependency` | Данные публичного owning результата через DAG; fingerprint сам по себе не доказывает согласованность UIDs; точная union/schema OPEN |
| `PrepareLifecycleReplacement[T]`, `operations/replacement.py` | `operation_id: EntityUid`, capture, `replacement: LifecycleReplacement[T]`, domain evidence с тем же T | Предложенные поля; конкретная типизация вложенных ссылок и owning Hydrology output ещё требуют приёмки |
| `PreparedLifecycleReplacement[T]`, `changes/preparedReplacement.py` | Чистый prepared record: base и transition, без native header; конкретная схема предложена в локальном контракте D1 | Native wrapper создаёт prepare_section, payload не копируется. Не PatchSet и не execution journal; D1 принят, exact representation проходит техническую сверку |

**Принято пользователем 2026-11-17: identity перехода и публикации различаются.** `change_uid` обозначает один логический переход Lifecycle; `PatchSet.operation_id` — общую публикационную операцию, которая может содержать несколько lifecycle-переходов и изменения других доменов. Они не приравниваются. `PatchRef(operation_id, section_key, ordinal)` адресует patch, не заменяет change_uid; точное mapping переходов на patches ещё OPEN. `preparation_fingerprint` остаётся общей идентичностью подготовки. `EntityUid` в новых предложениях — существующий тип; историческое исключение str в EntityLifecycle не меняется молча.

Принятые правила повторов: тот же change_uid с тем же смысловым содержимым — повтор без второй записи перехода; тот же change_uid с другим содержимым — типизированный конфликт. Новый change_uid означает новое намерение, заново проверяемое по актуальному состоянию. Изменение operation_id не делает прежний change_uid новым переходом. Уже состоявшийся lifecycle-переход не означает успеха всей новой публикации: остальные изменения, publication preconditions и атомарность проверяются отдельно. Проверка состоявшегося перехода опирается на предметную историю Lifecycle, а не второй журнал попыток исполнения; attempts/recovery остаются у Publication/Engine.

**Принято пользователем 2026-11-17: change_uid назначается при формировании доменного намерения, до вызова Lifecycle.** Формирующий намерение владелец использует существующий identity-механизм проекта; DAG передаёт готовый UID в Lifecycle. Повторные попытки того же намерения сохраняют этот UID, включая смену публикационной operation_id. Lifecycle не генерирует change_uid при каждом prepare и не подменяет переданный UID. Конкретный класс/метод назначения и способ сохранения identity намерения ещё выбираются по существующим контрактам; новый генератор или журнал автоматически не вводится. Приёмка: повторное исполнение одного намерения передаёт прежний UID, новое намерение получает новую identity, чистые prepare не вызывают генератор UID.

Для LC-C01 ещё OPEN: конкретный класс/метод назначения и сохранения change_uid на стороне намерения; scope уникальности; точные сравниваемые поля/канонизация семантического payload, отличие от publication metadata; конкурентное обнаружение повтора и binding к опубликованной истории; exact типизированные результаты повтор/конфликт. Приёмка требует same-ID/same-content без дубля, same-ID/different-content с отказом, сохранения этих правил между разными operation_id, нового намерения с проверкой текущего состояния и отсутствия автоматического успеха остальных patches при повторе. Это спецификация будущих проверок, не выполненные тесты.

Текущий предложенный перечень pure-отказов находится в локальном контракте, results/issues.py: отсутствующий обязательный capture fact — REQUIRED_FACT_MISSING, явный unknown — UNKNOWN_FACT, несовместимая база — BASE_MISMATCH, недопустимое состояние — INVALID_STATE. Старые синонимы неполного capture не вводятся. CHANGE_PAYLOAD_CONFLICT относится к authoritative retry admission, а не к чистому prepare без ledger. Это предложенные owning codes, не зарегистрированные enums. Ошибки формы отделяются от логических relations; пути относятся к реальным полям. Snapshot SectionRefused не принимает произвольный LifecycleLogicError: mapping apply carrier сверяет Snapshot, без строки-заглушки и дублей diagnostics.

**Запрашиваемые уточнения Snapshot, не готовые изменения его API:** (1) admission binding подготовленного lifecycle evidence к точным domain patch refs/section dependencies и expected publication; (2) допустимая atomic write chain без прямого чужого acceptance/writer, включая владельца consistency-check; (3) native section registration с разделёнными behavior/codec; (4) admitted transport конкретных lifecycle ошибок; (5) полный state/history retention closure. Если существующий контракт закрывает требование, расширение не нужно; новая универсальная система криптографических доказательств не требуется.

Публикация проверяет stale-between-prepare-and-commit целиком; новую публикацию Q назначает Snapshot через `SnapshotApplyContext.next_publication`, домен не назначает конкурирующую Q и не пишет под старой P. Receipt не означает commit. Semantic refusal возвращается только после подтверждённого rollback; `UnknownCommitOutcome` не превращается в отказ или повторную генерацию. Принятый apply order Snapshot не меняется.

History Lifecycle не дублирует snapshot metadata. Используются существующие `SectionStateRetention`, `SectionHistoryRetention`, `SectionStateRef`, `SectionHistoryRef`, `ArtifactRef` и `SectionApplyReceipt(states, history, changed)`. Полный closure исторических payload/artifacts и его владелец OPEN; одна metadata-ссылка недостаточна. Запрет удаления истории не запрещает очистку временного staging; holds/GC остаются у shared owners.

Фабрики `make_lifecycle_reader`, `make_lifecycle_create_pipeline`, `make_lifecycle_replacement_pipeline`, `make_lifecycle_end_pipeline` собирают зависимости один раз в composition. Они не исполняют запросы и не выбирают операции. Точные constructor-signatures зависят от принятого read/storage binding и фиксируются до реализации.

### CRUD и границы незавершённого дизайна

Четыре prepare-операции выражают допустимые переходы; read_current/read_history — отдельное чтение. Prepare не публикует данные, End не является физическим Delete. По scope А физическое удаление рассматривается отдельно; искусственные SettingsService и произвольная правка истории не вводятся. Exact IO/Error и atomic boundary остаются обязательными; concrete production adapters не блокируют локальный синтетический контракт.

## Общий контракт — проект POJO

### LC-C04 — обязательное типизированное основание, принято 2026-11-18

**Принятое уточнение 2026-11-18: основания поступают от owning-доменов уже типизированными и предметно проверенными, через DAG.** Lifecycle не конструирует основание за домен, не угадывает его вид по payload и не решает во время обработки, нужна ли history-ссылка. Конкретный доменный тип задаёт либо достаточные самостоятельные факты, либо обязательную типизированную ссылку на предметную history-запись, если основание опирается на неё. Универсальный reason с необязательным history_ref=None для всех случаев не вводится. Каталог Lifecycle содержит декларации типов и структурную association, не создателей оснований/доменные validators.

Глобального требования history-ссылки для каждого перехода нет: её необходимость определяется контрактом конкретного основания. Если ссылка обязательна, отсутствие/null отклоняются по этому контракту; подтверждение её разрешимости, scope/publication и необходимой полноты поступает по принятой DAG-цепочке, без прямого запроса Lifecycle к чужому домену. Полный предметный payload не копируется. Exact типы оснований/ссылок, declaration/admission/codec и retention ещё согласуются до кода.

Критерии приёмки: конкретное основание без history-ссылки проходит при принятой схеме; основание со ссылкой не принимается без неё; неизвестный или подменённый тип отклоняется, а не классифицируется эвристикой; Lifecycle не вызывает доменную фабрику/validator/read через каталог; исходное основание сохраняется в prepared/history. Структурная валидация не объявляется доказательством предметной допустимости — требуется подтверждённый owning output. Exact evidence-контракт остаётся OPEN в LC-C05.

**Владелец каталога согласован пользователем 2026-11-18: Lifecycle.** Lifecycle владеет общим каталогом деклараций identifier → parameter type → owning-domain. Предметные домены владеют конкретными типами оснований и их смыслом/предметной проверкой. Владение каталогом не переносит эти типы в Lifecycle и не разрешает вызов их validators через DI/callback. Каталог не хранит handlers и не выбирает маршруты. Эта фиксация закрывает прежний owner OPEN; exact класс/папка, registration и codec ещё OPEN. Критерий: объявления разных доменов принимаются через согласованный composition-контракт без доменной orchestration; runtime каталог только описывает/проверяет структурную association, не исполняет предметные операции.

Каждый переход Create, Replacement, End и Reactivate обязан содержать типизированное основание. Оно объясняет, почему переход допустим в предметной ситуации, а не повторяет имя lifecycle-операции. Это обязательная часть prepare-входа, подготовленного результата и immutable записи перехода; история сохраняет то основание, которое было проверено при подготовке. Transformation остаётся TODO: при его будущей конкретизации также нельзя вводить переход без основания, но сама семантика преобразования этим не принимается.

Состав основания по смыслу: идентификатор причины из общего каталога и параметры конкретного именованного POJO, принадлежащего owning-домену. Каталог связывает идентификатор с типом параметров и владельцем, не выбирает обработчик. Точная wire-форма association/discriminator, version и registration ещё OPEN; не дублировать owner/type полями каждого экземпляра без необходимости и не создавать второй каталог. Основание может иметь ноль параметров, если его вид исчерпывающе выражает смысл; это конкретный тип без параметров, не произвольный пустой dict.

Недопустимы отсутствие основания, None, свободная строка, Any/dict вместо конкретного типа, неизвестный идентификатор, несовпадение идентификатора с типом параметров и автоматическое «unknown/default reason». Первоначальная генерация и технически инициированный переход тоже требуют конкретного основания; фиктивная причина только ради прохождения обязательного поля запрещена. Человекочитаемый текст может быть представлением, но не authoritative контрактом причины.

Граница ответственности:

| Владелец | Обязанность | Недопустимое поведение |
|---|---|---|
| Предметный домен | Определить тип основания и минимальные объясняющие факты/refs, проверить предметную допустимость, вернуть typed результат DAG | Передать непроверенную произвольную причину или вызвать Lifecycle напрямую |
| DAG | Передать основание и связанные source facts/evidence в публичный prepare Lifecycle | Вычислять доменную причину, изменять её параметры, вызывать внутренний validator |
| Lifecycle | Проверить обязательность и структурную согласованность типа/каталога, общие инварианты перехода и связь с предъявленными фактами; сохранить основание в результате | Выполнять доменные проверки через callback/DI/dispatch по reason или T, подставлять default |
| Общий каталог (владелец Lifecycle) | Объявлять association identifier → parameter type → owning-domain для admission/codec | Присваивать предметные типы Lifecycle, хранить handlers или маршрутизировать исполнение |
| Принятая publication/storage boundary | Атомарно сохранить подготовленный переход вместе с основанием и изменением проекции | Подменять основание или выдавать успех при сохранении только части перехода |

Примеры смысла, не новые утверждённые enums/классы: Create при первоначальной генерации; Replacement после изменения связности воды; End вследствие конкретного завершающего события; Reactivate вследствие доменного события восстановления. Одна и та же lifecycle-операция может иметь разные типы предметных оснований. Перечень допустимых оснований/операций/видов, конкретные классы и проверенные owning outputs согласуются до реализации, не выводятся из этих примеров.

Основание участвует в принятом смысловом сравнении повторов: изменение его вида или смысловых параметров при том же change_uid — конфликт, не исправление исторической записи. Exact канонизация остаётся OPEN; одинаковость нельзя проверять по display-тексту. Хранение основания не означает обязательной ссылки на отдельную предметную history-запись: необходимость и exact тип такой ссылки — самостоятельный OPEN. Полный domain before/after не копируется в основание; если оно содержит refs, их разрешение и retention должны быть определены общим binding до кода.

Критерии приёмки LC-C04: (1) отсутствие/null/строка/неизвестный ID и неверный тип параметров отклоняются до builder и публикации; (2) конкретное основание без параметров допускается при принятой декларации; (3) ID/type/owner сохраняются при native codec round-trip без подмены; (4) prepare/result/history содержат то же смысловое основание; (5) exact retry не создаёт дубликат, изменение основания при прежнем change_uid даёт typed конфликт; (6) call graph не содержит доменных callbacks/handlers в каталоге или Lifecycle; (7) rollback не оставляет переход без основания либо новую проекцию без полного перехода. Конкретные ошибки полей/логики, admission POJO и codec реализуются только после общей архитектурной приёмки.

Статус LC-C04 — PARTIAL: обязательность и границы приняты; путь каталога (owner — Lifecycle), exact classes/signatures, регистрация, native schema/codec, owning evidence и конкретные ошибки ещё OPEN. Это решение имеет приоритет над историческими пометками «обязательность не решена» ниже; оно не закрывает полный контракт каталога.

**Принято пользователем 2026-11-18: минимальная текущая проекция `EntityLifecycle[T]`** (frozen POJO, `dataModel/lifecycle/entityLifecycle.py`) содержит три смысловых поля:

- типизированная ссылка на сущность — UID и предметный вид T через общий identity-контракт;
- активность — активна ли сущность сейчас;
- ссылка на последний lifecycle-переход — какой переход сформировал это состояние.

Названия/типы двух ссылок ещё требуют exact POJO-приёмки; новый аналог EntityUid не создаётся. Ранее предложенные created_by_change_uid, ended_by_change_uid и predecessor_uids не входят автоматически в текущую запись. Причины, создание, предшественники и все End/Reactivate сохраняются в истории операций; дополнительные поля проекции допустимы только после подтверждения потребности чтения и отдельного согласования. Предметных параметров и копии Snapshot metadata в проекции нет. Publication/version binding принадлежит контракту чтения/подготовки.

Проекция читается без replay всей истории и публикуется атомарно с переходом. Критерии приёмки: после Create/End/Reactivate активность и last-transition соответствуют последней опубликованной операции с участием сущности; ссылка не может вести на чужой переход или невидимую в выбранной публикации историю; повтор не изменяет её новым фиктивным переходом; failure не оставляет проекцию без соответствующей записи истории. History read сохраняет предшественников и все прошлые циклы, хотя этих полей нет в проекции. Это уточнение состава, не готовая физическая схема; LC-C02 остаётся PARTIAL до exact refs/invariants и read/publication binding.

### Superseded: первоначальная схема LifecycleReplacement

Прежняя схема с change_uid:str, predecessor_uids и successors:tuple[EntityLifecycle,...] отменена и не является нормативным POJO. Исключение для str UID из этого старого описания также отменено. Не реализовывать её рядом с generic моделью и не вводить адаптер/зеркальный POJO.

Единственное актуальное определение полей: [локальный контракт — intents, requests и prepared outputs](../.cursor/plans/entity-lifecycle-local-contracts.md#канонические-intents-и-четыре-requests). LifecycleReplacement[T,R] содержит typed refs и обязательное R; participants с before/after принадлежат отдельному LifecycleTransition. Exact named замыкания и сериализуемая closure заданы в [owning mock roster](../.cursor/plans/entity-lifecycle-mock-roster.md#3-полный-новый-owning-wire-roster). Настоящий раздел ссылается на это определение, не дублирует его поля.

## Инварианты

### Общий UID API — локальный генератор запрещён

Уточнение пользователя 2026-11-17: локальный генератор Lifecycle — антипаттерн. Ни отдельный LifecycleUidGenerator, ни локальные uuid4/uuid5/hash/string formulas не вводятся. Общий публичный API уже существует в `app.ids`: `runtime_uid() -> str` и `entity_uid(world_uid: str, kind: UidKind, **keys) -> str`, реализация — `backend/app/ids/deterministicIds.py`, экспорт — `backend/app/ids/__init__.py`.

По действующему identity SoT (`project_data_storage_tz.md`, runtime identity; `tz_patch_system.md`, runtime IDs) новое runtime-намерение получает change_uid через общий `app.ids.runtime_uid()` на стороне формирования намерения **один раз**; значение сохраняется и передаётся через DAG, при retry не генерируется заново. Lifecycle prepare не назначает UID. Конкретный класс caller и durable binding намерения ещё OPEN; выбор общего runtime helper не требует новой локальной детерминированной формулы.

Детерминированный `entity_uid(..., UidKind.LIFECYCLE_CHANGE, ...)` уже используется `app.ids.waterSystemIdentity.initial_water_change_uid` для первого bake/preview гидрологии. Этот bootstrap-сценарий не заменяет runtime identity и не применяется к новым dry/refill или другим runtime-намерениям. Тонкая существующая обёртка над общим helper не является разрешением собственного UID-алгоритма Lifecycle.

Критерии отказа: локальный UUID/hash-generator в Lifecycle или его consumer вместо общего API; повторный runtime_uid на retry того же намерения; использование bootstrap UID для нового runtime-события; генерация change_uid внутри prepare. Проверить фактические imports/callers, сохранение назначенного значения и повтор после восстановления, а не только совпадение имени функции. Технический storage scope/uniqueness и правила веточной видимости остаются отдельными вопросами.

### Принцип сравнения повторов — принято 2026-11-17

#### Видимость истории и ветвление — результат сверки Snapshot 2026-11-17

Различаются **уникальность change_uid** и **видимость уже выполненного перехода**. Наличие перехода рассматривается относительно точной исходной публикации и цепочки её предков. После разветвления наследуется история до закреплённой точки ветвления, а не вся последующая история родительского timeline. Переход только в соседней ветке не считается автоматически выполненным в целевой ветке. Это не разрешает автоматически применить там то же намерение с тем же UID.

Основания сверки:

- Current `dataModel/worldSnapshot/metadata/envelope.py: WorldSnapshotMetadata.parent: WorldSnapshotRef | None` хранит точного родителя. Проверяется принадлежность миру; родитель не обязан иметь тот же timeline. ТЗ Snapshot § «Staged artifacts и точки публикации» и описание metadata допускают явно закреплённую точку ветвления. Parent history не копируется в каждый новый snapshot.
- [ТЗ Patch, § «Timelines: нет cross-timeline sync»](./tz_patch_system.md#timelines-нет-cross-timeline-sync): изменения после разветвления не распространяются между ветками; активный timeline один.
- Current `db/repositories/sqlite/snapshotCore/publications/worldPublicationValidation.py: validate_transition` сохраняет active timeline и отклоняет его смену; TODO SNAPSHOT-TIMELINE откладывает branch/attach до отдельного принятого контракта. Это отличие current runtime от целевой модели ветвления.
- `application/worldSnapshot/storage/historyStore.py: ISnapshotHistoryStore.read(ref, *, scope) -> SnapshotEnvelope | None` предоставляет metadata envelope. Сам по себе этот метод не возвращает lifecycle-переходы и не доказывает полноту их истории.

Следствия для архитектуры: фильтра только по текущему timeline_id недостаточно — он пропустит унаследованные переходы. Глобальный поиск UID без учёта видимости тоже недостаточен — он смешает независимые ветки. Lifecycle не вводит собственные правила ancestry и не дочитывает Snapshot через скрытый междоменный callback; необходимый exact-publication/ancestry результат поступает через принятый DAG-контракт владельца.

**Принято пользователем 2026-11-17: самостоятельное выполнение в другой ветке — новое намерение с новым change_uid.** Повтор попытки в исходной ветке сохраняет change_uid. Уже состоявшийся переход до точки ветвления наследуется с прежним UID и не выполняется заново; наследование не является новым намерением. Переход, выполненный только в A после fork, не считается выполненным в B; самостоятельное действие в B получает новую identity и проверяется по её исходным условиям. Незавершённое намерение автоматически между ветками не переносится. Возможная причинная связь разных намерений не подменяет их identity и не вводится новым контрактом этим решением.

Критерии приёмки: same-branch retry сохраняет UID; inherited transition сохраняет исходный UID без новой записи; самостоятельное действие в sibling/child branch получает другой UID даже при одинаковом описании действия; pending intent не запускается автоматически в другой ветке. Передача прежнего UID как нового выполнения в другой ветке не должна обходить правило через смену operation_id. Конкретный binding намерения к исходной ветке и диагностика нарушения определяются до реализации.

**Остаются OPEN (LC-C01/07/08/10):** технический scope уникальности change_uid; конкретное отображение identity на branch-visible историю и проверяемый origin binding намерения; публичный контракт получения полной lifecycle-истории с ancestors до точной точки ветвления, owner/caller и ошибки неполноты. Семантика самостоятельного выполнения между ветками закрыта решением выше; exact схема ещё не принята. Не выбирать автоматически ни глобальную uniqueness, ни `(timeline_id, change_uid)` как достаточное storage-решение.

Будущее evidence: переход до fork видим обеим веткам; переход после fork только в A не считается выполненным в B; поздний переход родительского timeline после точки fork не наследуется дочерним; неполная ancestry/history не трактуется как отсутствие перехода. До принятия branch-контракта это требования проверки целевой модели, не выполненные runtime-тесты и не объявление готовности ветвления.

При одинаковом change_uid сравнивается смысл перехода: lifecycle-операция, предметные виды и UID участников, исходные условия, запрошенные изменения и типизированное основание. Номер попытки исполнения и публикационный operation_id в смысловое сравнение не входят. Смена этих технических атрибутов сама по себе не создаёт новый переход и не вызывает конфликт содержимого.

Это принятие принципа, не готовой схемы сравнения: exact поля, канонизация, значимость порядка участников и представление исходных условий фиксируются после определения POJO. Обязательность основания каждой операции этим решением не устанавливается; если основание предусмотрено входом, его смысловое содержимое участвует в сравнении. Нельзя сравнивать сериализацию всего request без отделения публикационных атрибутов или исключить исходные условия под видом технических данных. Binding к patch refs/fingerprints и проверки публикации остаются самостоятельными требованиями.

Проверяемые критерии: одинаковое смысловое содержимое при другой попытке/operation_id распознаётся как повтор без новой истории; изменение любого смыслового компонента при прежнем change_uid даёт типизированный конфликт; успешное распознавание повтора не отменяет проверку публикационных preconditions и других patches. Изменение исходных условий нельзя молча принять как тот же смысл. Структура сравниваемого представления и конкретные диагностики ещё OPEN в LC-C01; новая копия domain payload или второй execution ledger не вводятся.

При merge/split создаются новые сущности с новыми UID и актуальными доменными параметрами. Каждая ссылается на своих предшественников. Предшественники переводятся в неактивный исторический статус и не удаляются; их прежние параметры сохраняются. Merge даёт несколько предшественников одному преемнику; split — одного предшественника нескольким преемникам.

Создание преемников, смена статусов предшественников и сохранение доменных параметров публикуются атомарно: после gameplay через Snapshot, до gameplay через staged Pack publication/activation. Pure consumer не выполняет persist. Отдельный application writer в обход этих границ не допускается. Повтор операции с тем же change_uid не создаёт новые сущности; расхождение payload той же операции диагностируется. Ссылки предшественников не могут образовывать циклы или пересекать недопустимый scope; UID преемника не совпадает с UID предшественника. Историческая запись не участвует в разрешении текущего состава системы, но доступна для истории.

## Оркестрация и публикация (актуализация 2026-11-17)

Единственный владелец оркестрации — engine DAG. Открытые доменные pipeline вызываются непосредственно из согласованных DAG-нод. Домен не выбирает следующую самостоятельную операцию и не запускает другой домен через фасад, DI, callback, событие или worker. Локальные алгоритмы внутри одной атомарной операции остаются внутри реализации.

Предметный домен возвращает DAG свои подготовленные данные и предложение замещения. DAG передаёт предложение и необходимые актуальные lifecycle-факты публичной операции Lifecycle. Lifecycle возвращает подготовленное изменение истории либо типизированный отказ. Чужие данные получаются публичной операцией владельца через DAG, а не чтением его внутреннего хранилища. Это требования к потоку данных, не назначение новых NodeId, deps или порядка графа; bindings остаются OPEN до совместной приёмки GEN-NODE-JOINT-REVIEW.

После gameplay только DAG собирает PatchSet из согласованных доменных результатов. Только Snapshot применяет его через доменные handlers и выполняет commit; Snapshot не запускает materialization или повторное вычисление перехода. До gameplay публикуется immutable pack manifest@hash через Pack activation без snapshot от bake. Bulk-данные передаются artifact refs. Основание: [Snapshot](./tz_world_snapshot.md), § «Staged artifacts и точки публикации» и § «Путь записи и сбор патчей».

При публикации проверяются исходные revision/scope, identity операции и соответствие lifecycle-перехода доменным изменениям: у преемников должны быть соответствующие доменные данные, обе части относятся к одной операции и согласованной исходной версии. Предварительная проверка не заменяет транзакционную проверку актуальности. Конкретные POJO, проверяющий handler и способ связывания секций — OPEN в L1/L3; без них интеграция не принимается. Отказ одной части не оставляет опубликованную вторую часть.

Lifecycle не владеет scheduler, retry исполнения, lease, staging, GC или состояниями публикации. Эти обязанности остаются у Engine, Publication и Artifacts. Lifecycle отвечает за смысл и идемпотентность перехода сущностей, используя подтверждённые общие identity/revision-контракты без второго журнала исполнения.

Публичные контракты принадлежат Lifecycle; POJO входа, результата и ошибок находятся в dataModel. По актуальному scope А требуются точные prepare-контракты и общая atomic boundary на синтетических данных; read-контракты рассматриваются отдельно. Искусственные Settings CRUD и произвольное редактирование истории не вводятся, физическое удаление — отдельная задача. Это не закрывает exact IO/Error, storage semantics или production-интеграцию.

### Доменное состояние и существование сущности (решение мастера 2026-10-21)

Временное прекращение доменной функции не завершает lifecycle существующей сущности. В частности, пересохшее озеро сохраняет UID и продолжающийся lifecycle; сухость/повторное наполнение относятся к гидрологическому состоянию. `is_active` общего lifecycle означает актуальность записи сущности, а не наличие в ней воды. Исключение объекта из текущего состава системы не является удалением объекта.

При изменении состава или merge/split водных систем историзируются замещаемые системы, а не автоматически все их участники. Возвращение прежнего состава после засухи создаёт новую систему с новым UID и ссылками на непосредственных предшественников; исторический родитель не реактивируется. Сохранившиеся участники имеют прежние UID и lifecycle. Уничтожение самого участника — отдельная явная операция. Детали водного состояния и связности принадлежат гидрологии: [пересыхание и восстановление](./tz_terrain_hydrology.md#пересыхание-и-восстановление-водоёма-решение-мастера-2026-10-21).

Прецеденты для согласования миграции: [государства](./tz_states.md) (`is_active=false`), [состояния ячеек](./tz_locations.md) (`ended_at`), [структурные мутации](./tz_structural_mutations.md) (операция, before-image, world_history). Эти механизмы не объявляются уже мигрированными или полностью эквивалентными общему lifecycle. Lifecycle не подменяет world snapshot/rollback или журнал мутаций; связь с ними определяется в плане интеграции.

Первый consumer — [динамические водные системы](./tz_terrain_hydrology.md#контракты-домена-динамических-водных-систем--проект). Порядок поставки: инвентаризация → контракт → общий consumer → первый доменный adapter и интеграция записи в Pack/Snapshot → приёмка истории, идемпотентности и атомарности. Этот порядок не задаёт runtime-граф. Состав HY-12 не расширяется молча на миграцию всех сущностей.

## Границы Lifecycle / Snapshot: открытые решения и вопросы (2026-11-17)

Первоначальная фиксация OPEN дополнена последующими решениями пользователя ниже. Принята семантика модели истории; конкретные POJO, классы и bindings остаются OPEN. Это не полная приёмка архитектуры и не разрешение реализации.

### Принятая модель истории и оснований (2026-11-17)

1. Каждый домен определяет свою модель состояния, переходов и предметной истории. Lifecycle владеет историей существования и преемственности сущностей (Create/Replacement/End/Reactivate), не историей всех предметных параметров. Snapshot связывает версии доменных состояний и историй общей публикацией. Собственная модель истории не разрешает самостоятельный commit.
2. Одна неизменяемая запись соответствует целой lifecycle-операции. Replacement содержит всех предшественников и преемников; история сущности — выборка операций с её участием. Каждый End/Reactivate добавляет запись, сохраняя UID/T и прошлую историю.
3. Запись содержит lifecycle-состояния до и после каждого участника: Create — подтверждённое отсутствие → active; End — active → ended; Reactivate — ended → active; Replacement — завершение предшественников и создание преемников. Предметные before/after остаются у владельца. Подтверждённое отсутствие отличается от неизвестности/неполной выборки; неизвестность не разрешает переход.
4. Текущая проекция производна от принятой истории. При отдельном хранении она публикуется атомарно с переходом; независимое изменение с расхождением истории запрещено. Это не выбор event sourcing и не требование replay всей истории на каждом read.
5. Принят общий каталог причин: идентификатор причины связан с конкретным типом параметров и owning-доменом. Домен определяет смысл, типизированные параметры и допустимость основания. Основание содержит минимальные объясняющие факты и ссылки; полный предметный payload остаётся у владельца. Произвольные dict/Any вместо именованных POJO не допускаются.
6. Каталог не выбирает обработчики/алгоритмы. Lifecycle сохраняет основание и проверяет общие инварианты без доменного dispatch по причине или T. Предметное основание проверяет владелец до передачи результата через DAG; прямые calls, DI/callback и hidden дочитывание запрещены. Одна общая реализация каждой принятой операции сохраняется.

**Уточнение ответственности типов:** фраза «все новые типы принадлежат Lifecycle» в раннем проекте дерева относится только к перечисленным lifecycle-типам. Типы предметных оснований принадлежат предметным доменам; общий каталог принадлежит Lifecycle, размещение и exact регистрация ещё OPEN. Структурная проверка typed данных не разрешает вызов предметной бизнес-проверки через registry.

**Оставшиеся архитектурные обязательства:** exact history/projection/reason POJO, registration/serialization/schema каталога Lifecycle, source-publication evidence и подтверждение доменной проверки. Для каждого класса нужны обязанности, зависимости, effects и критерий отказа; для public метода — конкретные Input/Output/FieldError/LogicError, scope и DoD. Текущее дерево классов неполно и не становится принятым контрактом благодаря этому разделу. Новые DAG-ноды/ветвления/оркестраторы не назначены. CRUD данных/настроек, read/write binding, retention и разрешённая atomic chain остаются обязательными OPEN до кода.

**Не приняты автоматически:** универсальная обязательная ссылка каждого перехода на предметную историю (не вводится; необходимость определяется concrete основанием); exact тип ссылки, физическое хранение и write chain. Разделение change_uid/operation_id и правила повторов теперь приняты отдельно (см. требования к интеграции Snapshot); назначение UID, состав сравнения и конкретный binding остаются OPEN.

Статусы исходного реестра ниже уточняются так: **LS-D1 — ACCEPTED semantics / binding OPEN; LS-Q1 и LS-Q3 — PARTIAL, остаток OPEN**. Для LS-Q1 принята принадлежность моделей доменам, остаётся concrete read/persistence/retention ownership. Для LS-Q3 принята модель из этого раздела, остаются exact POJO/инварианты, каталог и identity/publication binding. Остальные LS-D/LS-Q остаются OPEN. Эти уточнения имеют приоритет над первоначальными формулировками вопросов ниже.

### Открытые решения — предложения для согласования

#### LC-C03 — структура участников принята 2026-11-18

Одна immutable запись описывает весь lifecycle-переход: change_uid, конкретную операцию (Create/Replacement/End/Reactivate), участников с типизированной ссылкой и состояниями до/после, обязательное типизированное основание (LC-C04, решение 2026-11-18). Default вместо основания запрещён. Предметные параметры участников не копируются в lifecycle before/after.

| Операция / участник | До | После |
|---|---|---|
| Create | Подтверждённое отсутствие сущности | Активна |
| End | Активна | Неактивна |
| Reactivate | Неактивна | Активна |
| Replacement: предшественник | Активен | Неактивен |
| Replacement: преемник | Подтверждённое отсутствие сущности | Активен |

Подтверждённое отсутствие не равно существованию неактивной сущности. Неизвестность/неполная выборка не являются состоянием «отсутствует» и не допускают успешной подготовки. Before/after используют общий контракт lifecycle-состояния, согласованный с минимальной проекцией LC-C02; зеркальные модели тех же полей не вводятся. Отсутствие представляется явно типизированно, конкретный POJO/discriminator ещё OPEN. Ссылка на последний/текущий переход является identity/ref, не вложенной записью операции; рекурсивный объект, содержащий сам себя, запрещён.

Критерии приёмки: сценарии таблицы сохраняют соответствующие before/after; неактивная существующая сущность не принимается как отсутствующая для Create; неполный capture не позволяет построить запись; Replacement хранится одной операцией для всех участников, выборка истории каждого участника возвращает её без копий; after.last-transition разрешается в текущую операцию с согласованными участниками без рекурсивной сериализации; предметные before/after не оказываются внутри lifecycle-state. Точные имена/модули классов, cardinality, порядок участников и ограничения связей ещё OPEN в LC-C03/06. Принятие структуры не означает завершения POJO-приёмки или разрешения кода.

| ID | Статус | Предложение |
|---|---|---|
| LS-D1 | ACCEPTED semantics; binding OPEN | Каждый домен владеет собственной моделью истории; Lifecycle — смыслом своих переходов, проекцией и историей существования/преемственности. Предметный домен владеет допустимостью сценария; evidence передаётся через DAG. |
| LS-D2 | OPEN | Lifecycle владеет предметным чтением, семантикой запросов и полнотой истории. Snapshot предоставляет publication/snapshot metadata и refs, не интерпретирует lifecycle payload. |
| LS-D3 | OPEN | Authoritative lifecycle state/history сохраняются через domain-owned persistence в общей publication boundary. Snapshot владеет общей metadata и атомарной публикацией; конкретный физический формат и вложенная цепочка записи ещё не выбраны. |
| LS-D4 | OPEN | Lifecycle определяет состав полной сохраняемой предметной истории; общая инфраструктура обеспечивает удержание заявленного artifact closure. Receipt не доказывает полноту closure или commit. |
| LS-D5 | OPEN | Сохранить ответственность LifecycleReader; ILifecycleReadSource оставить только как порт собственного persistence. Не превращать его в прямой вызов Snapshot/Pack или чужих таблиц. |
| LS-D6 | OPEN | Заменить неопределённую декларацию ILifecycleWritePort точным scoped persistence-контрактом после согласования владельца и caller. LifecycleSectionHandler оставить кандидатом без разрешения подключения; codec отделить от behavior согласно принятому Snapshot split. |
| LS-D7 | OPEN | Сохранить validator и builder при самостоятельной ответственности проверки и построения prepared изменения. Они не читают storage, не публикуют и не собирают общий PatchSet. |

Основания статической проверки (пути относительно `backend/app/`): `application/worldSnapshot/storage/historyStore.py`, `ISnapshotHistoryStore.append(scope, metadata, receipts)` / `read(ref, *, scope)` работают с `SnapshotEnvelope`; `db/repositories/sqlite/snapshotCore/history/snapshotHistoryStore.py`, `SqliteSnapshotHistoryStore` сохраняет metadata, не предметные переходы. `application/worldSnapshot/service/acceptedStateReader.py`, `resolve_publication` / `resolve_snapshot` разрешают `SectionStateRef`, не lifecycle payload. `application/worldSnapshot/contracts/commitScope.py`, `IDomainCommitBinding.bind(scope)` предоставляет scoped binding без commit authority. `dataModel/patch/results/sectionResult.py`, `SectionApplyReceipt` содержит states/history retention и changed PatchRef. Это current evidence, не готовый Lifecycle history contract.

Accepted target Snapshot: [ARCH-DEC-1/2](../.cursor/plans/world-domain-patches-snapshots.md) разделяет public metadata reads/apply и handler/codec с atomic registration; concrete domain binding требует отдельной проверки. Предложение «всё хранение и чтение истории передать Snapshot» этой проверкой не подтверждено. Предметная история, execution/publication ledger и event sourcing — разные понятия; требование сохранить переходы не выбирает event sourcing или replay всех событий.

### Открытые вопросы — отдельный список для решения

| ID | Статус | Вопрос и необходимый результат |
|---|---|---|
| LS-Q1 | PARTIAL; остаток OPEN | Владение доменными моделями истории принято. Остались concrete read/persistence/retention ownership LS-D2–D4 и допустимые bindings. |
| LS-Q2 | OPEN | Какая конкретная atomic write chain совместима с запретом прямых междоменных вызовов, включая internal/DI/callback? Назвать владельцев, классы, методы, зависимости и effects. Snapshot → Lifecycle handler → storage пока не разрешён; переименование в shared core не является ответом. |
| LS-Q3 | PARTIAL; остаток OPEN | Приняты запись на операцию, before/after участников, производная проекция и каталог типизированных оснований. Остались exact POJO/инварианты, owner/registration/codec каталога, обязательность причин/ссылок и identity/publication binding. |
| LS-Q4 | OPEN | Где физически находятся state/history, как выполняются exact-publication reads, запросы/индексы по UID, pagination и доказательство полноты фактов? Нужны конкретные read/write signatures, scope и ошибки; hidden дочитывание запрещено. |
| LS-Q5 | OPEN | Каков полный retention closure lifecycle и связанных historical domain payload; кто формирует и проверяет его полноту, включая pregame Pack binding? |
| LS-Q6 | OPEN | Где проверяются entity↔patch cardinality/coverage, fingerprint именно проверенного payload, source revision и идемпотентность? Как pure-prepare ошибки отделяются от publication ошибок с реальными field paths или согласованным relation carrier? |
| LS-Q7 | OPEN | Каков окончательный состав reader/read-port/write-port/handler/codec/validator/builder и конкретный публичный CRUD данных/настроек? Для каждого нужны обязанности, вложенные вызовы и критерии отказа. |

Вопросы закрываются в рамках полной архитектуры до реализации, а не переносятся на будущий срез. Порядок L0 → L1 → L2 → L3/W3 сохраняется; новые DAG-ноды и runtime-порядок не назначены. Наличие любого обязательного OPEN исключает полную приёмку плана.

## Реестр несогласованных контрактов и POJO (LC-C, ревизия 2026-11-17)

Все строки имеют статус **OPEN по exact контракту**, даже если их семантика принята. Пути относительно `backend/app/`; названия без подтверждённого модуля не объявляются новыми классами. Это реестр потребностей, не разрешение создавать по POJO на строку. До закрытия каждой строки нужны полные поля/типы, модуль и owner, конкретные классы/сигнатуры, Input/Output/FieldError/LogicError, scope/effects, допустимая вложенная цепочка, критерий отказа и доказательство отсутствия дублей с existing/planned POJO. Неизвестные элементы явно остаются OPEN.

| ID | Потребность / owner | Известный проект или reuse | Что необходимо закрыть |
|---|---|---|---|
| LC-C01 | Identity и вид сущности; Lifecycle + владелец вида/намерения | Existing `dataModel/identity/uid.py: EntityUid`, `dataModel/patch/changes/header.py: PatchRef`; T, различие identity, повторы и назначение change_uid до Lifecycle при формировании намерения приняты | Typed reference, runtime discriminator/invariance, подтверждение вида; конкретный метод назначения/сохранения UID, scope, состав сравнения, patch mapping и конкурентный history binding; str-поля сверить с identity SoT |
| LC-C02 | Текущая проекция; Lifecycle — PARTIAL | `dataModel/lifecycle/entityLifecycle.py: EntityLifecycle[T]`; 2026-11-18 принят минимальный состав: typed entity ref, активность, last-transition ref | Exact типы/имена ссылок, invariants и read/publication binding; без дублирования истории и metadata; атомарность проекции/перехода |
| LC-C03 | Запись операции и состояния участников; Lifecycle — PARTIAL | Приняты одна immutable операция, change_uid/вид операции, typed участники с before/after, место для основания; таблица переходов уточнена 2026-11-18 | Exact классы/модули, общий state/ref без дубля LC-C02, typed absence, cardinality/порядок/связи, отсутствие рекурсивного payload; обязательность основания принята; exact типы OPEN |
| LC-C04 | Основание и каталог — PARTIAL; каталог принадлежит Lifecycle, типы оснований — доменам | Приняты обязательность основания, association identity/type/owner, владелец каталога и доставка готовых typed оснований от доменов через DAG; history-ссылка обязательна по конкретному типу, не глобально | Exact typed parameters/classes/refs, путь каталога, declaration/registration, native codec/schema, evidence/errors/retention; запрет dispatch/default/callbacks и универсального optional history_ref |
| LC-C05 | Предметные доказательства; producer — owning-домен | Existing `WorldPublicationRef` в `dataModel/worldSnapshot/identity/publication.py`; exact Hydrology output OPEN | Публичный метод владельца, поля output → Lifecycle input, проверенные основание/вид/source revision, полнота, stale/mismatch ошибки; передача через DAG |
| LC-C06 | Четыре prepare-контракта; Lifecycle | Proposed `dataModel/lifecycle/operations/{create,replacement,end,reactivate}.py`, `changes/prepared*.py`, `lifecycleReplacement.py`; public signatures выше | Полные Prepare/Prepared схемы, ссылки без копирования proposal, before/after и основание; native patch representation, точные результаты validator/builder |
| LC-C07 | Read data; Lifecycle | Proposed `reads/request.py: LifecycleReadRequest, LifecycleHistoryReadRequest`; `reads/capture.py: LifecycleCapture, LifecycleHistory` | Exact publication/scope, границы/порядок выборки, pagination при необходимости, полнота, unknown/absent; не вводить вторую модель состояния |
| LC-C08 | Read implementation boundary; Lifecycle | Proposed `application/lifecycle/reads/reader.py: LifecycleReader`, `sourcePort.py: ILifecycleReadSource`; методы выше | Полные port signatures, adapter и consistent read binding; чтение только собственного payload, внешние refs/evidence через DAG; query/index contract OPEN |
| LC-C09 | Publication section и semantic binding; Lifecycle + Snapshot | Proposed `publication/section.py: LifecycleSection`, `LifecycleEntityPatchBinding`; reuse PatchSet/PatchRef/section dependencies | Entity↔patch cardinality/coverage, fingerprint проверенного payload, owning admission и errors; отдельный generic Snapshot envelope не обоснован |
| LC-C10 | Scoped запись; owner/binding OPEN | Proposed `application/lifecycle/storage/writePort.py: ILifecycleWritePort`; reuse `IDomainCommitBinding.bind(scope)` | Physical state/history, конкретные методы/POJO/adapter/caller, одна transaction и атомарность проекции/истории; отсутствие самостоятельного commit |
| LC-C11 | Handler и codec; concrete binding OPEN | Proposed `LifecycleSectionHandler`, `LifecycleSectionCodec`; accepted Snapshot split; candidate signatures выше | Разрешённая nested chain, native schema/format и ошибки, atomic registration; existing registry не разрешает междоменный writer |
| LC-C12 | Retention и pregame publication; Lifecycle/Artifacts/Pack/Snapshot | Reuse `SectionApplyReceipt`, `SectionStateRetention`, `SectionHistoryRetention`, artifact refs | Полный closure state/history и ссылок оснований, owner проверки, exact Pack methods/input/output/errors; receipt не commit |
| LC-C13 | Диагностика; Lifecycle + owning publication errors | Proposed `dataModel/lifecycle/results/errors.py: LifecycleFieldError, LifecycleLogicError`; existing SectionRefused/FieldPathError | Конкретные коды/поля, pure prepare vs publication errors, реальные field paths или согласованный relation carrier; без дублирования ошибок |
| LC-C14 | Операции данных и конфигурация; Lifecycle | Typed prepare и read; каталог при composition | Exact public IO/Error, scope/effects/DoD ещё OPEN. Искусственный SettingsService и произвольное редактирование истории не вводятся; физическое удаление отдельно от текущего маршрута |

Transformation[From, To] остаётся документированным TODO расширения, не пятой обязательной реализацией текущего плана. Реестр не подменяет полную инвентаризацию типов других владельцев: LC-C05/09/11/12 закрываются только после проверки их actual/accepted контрактов.

### Результат повторной архитектурной ревизии

- Исправлено расхождение таблиц: Reactivate включён в публичную таблицу и validator/builder; принятое число операций — четыре. Обновлены непосредственные статусы LS-D1/LS-Q1/LS-Q3.
- **Три запрета DAG: gate OPEN.** Pure prepare не содержит IO/dispatch; принят запрет маршрутизации в каталоге. Но exact evidence/read/publication chains не доказаны (LC-C05/08/10/11/12); Snapshot → Lifecycle handler не принят.
- **Ответственность каждого класса: gate OPEN.** Дерево — проект; классы history/reason/catalog и storage binding не определены, существующие зависимости не охвачены полным class-by-class DoD (LC-C03/04/10/11).
- **Public/internal границы и междоменный CRUD: gate OPEN.** Public prepare signatures есть, exact поля/ошибки и owning evidence output отсутствуют. Reader/handler нельзя считать принятыми только по названию (LC-C05–11/13).
- **Операции и POJO: gate OPEN.** Нужны exact схемы и доказательство отсутствия дублей (LC-C01–14). В текущем scope А не требуются искусственные Settings CRUD, физическое удаление и реальные adapters. Общие typed evidence/errors и atomic boundary обязательны; production-интеграция отдельно.
- **Порядок сохранён:** сначала полная архитектурная приёмка, затем реализация L0 → L1 → L2 → L3/W3; новые DAG-ноды/зависимости не назначены. Упоминания детализации внутри L1/L3 не разрешают начать L2 до согласования всей архитектуры.

**Вердикт:** семантические решения сохранены; полная приёмка плана отклонена до закрытия обязательных OPEN. Ревизия статическая, не runtime evidence и не разрешение частичной реализации.

## План и межплановые зависимости

План реализации: [entity-lifecycle.md](../.cursor/plans/entity-lifecycle.md). Первый consumer: [hydrology-water-systems.md](../.cursor/plans/hydrology-water-systems.md). Общие контракты и consumer L0–L2 разрабатываются независимо от HY-12; L3 интегрируется с W3 после готовности pure consumer систем и producers воды. Карта: [plan-dependency-graph.md](../.cursor/plans/plan-dependency-graph.md).
