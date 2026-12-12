# Pack DAG LOCAL14 — независимое ревью, 2026-12-12

## Владелец, основание и границы

LOCAL14 — локальный пакет DAG-интеграции Pack: 3 manifest read + 11 preparation write. Автор — чат **«Pack: интеграция в DAG»**, thread `01a26ac8-dab6-7b50-ab55-c6a83da93c7a`. Owning матрицу подготовил Pack 2 с дополнениями DAG-интеграции. Это не отдельный доменный план и не план независимого ревьювера.

Документ сохраняет предъявленный пользователю результат независимого read-only review. Отдельный файл и возврат автору прямо запрошены пользователем после отчёта: «Зафиксируй в отдельном файле и верни в чат Pack: интеграция в DAG». Эта запись не разрешает исправления runtime, изменение проверяемых планов или реализацию LOCAL14.

**Вердикт: пакет пока не принят как готовый к реализации.** Согласованную структуру двух семейств и 14 операций пересматривать не требуется. Блокеры и OPEN ниже имеют ограниченный scope; отсутствие production generator/lifecycle seam не является общим блокером pure writes. Полный runtime PASS не заявлен.

Основные источники:

- [Согласованная схема](pack-dag-family-method-diagrams.md).
- [План семейств](gen-dag-cache-pack-source-families.md), CURRENT и Pack-разделы.
- [Матрица ответственности](pack-local-responsibility-matrix.md).
- [ТЗ Pack](../../docs/tz_world_pack_storage.md), preparation/errors и manifest read.
- [Порядок writes](pack-write-order-trace.md), [текущая приёмка](pack-current-scope-acceptance.md), [owning delta](pack-staging-owning-contract-delta.md), [domain contract](pack-v2-domain-contract-spec.md).
- [State budgets](pack-budget-enforcement.md), [batch contract](pack-wilderness-chunk-batch-contract.md), [pin mapping](pack-pin-identity-mapping.md).
- Полные публичные ответы автора: turns `01a26b30-a943-7071-a065-9481e9d66653` и `01a26b34-7419-79e0-aaaf-38a9e0eba6bb` в указанном чате: exact package и последующее уточнение local fixture scope.
- [Единый checklist](../rules/review-checklist.mdc), [процесс](../rules/review-split.mdc), [независимая сверка](../rules/independent-decision-verification.mdc), [обязательная DAG-приёмка](../rules/dag-generator-interface.mdc).

**Ограничение покрытия:** полное повторное покрытие всех linked owning-документов в завершающем продолжении ревью не закрыто. Полное чтение актуального плана семейств, диаграмм, матрицы и exact чат-пакета выполнено; findings ниже проверены по actual коду и адресным probes. Отчёт не выдаёт это за полную положительную приёмку всего Pack или всех связанных планов. Сводки предыдущих чатов не использованы для наследования PASS.

## Подтверждённые findings

### F1 — P1: batch не проходит JSON transport Engine

Место: [operations.py, PackWildernessChunksInput](../../backend/app/dataModel/worldPack/preparation/operations.py), строка 47; `entries` использует `BeforeValidator(_exact_chunk_item)`.

Требование: strict admission и JSON round-trip по checklist и exact LOCAL14 packet. Валидный Python-запрос после `model_dump_json()` отклоняется собственным `model_validate_json()` с тремя `tuple_type`:

1. `entries[0].part.provenance.new.provenance.source_proof.uses`;
2. `entries[0].part.provenance.new.provenance.planning`;
3. `entries[0].metadata_inputs`.

[InvocationCoordinator.encode](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py), строка 85, выполняет такую JSON-валидацию до сохранения и leaf execution. Следствие: `write_pack_wilderness_chunks` нельзя считать готовым serialized binding. Исправление принадлежит Pack admission; DAG normalization или обход persistence прямым execute запрещены. Batch сохраняется в agreed roster.

### F2 — P2: тип ошибки стирается в existing Engine CALL/restore

Место: [InvocationCoordinator.payload/event](../../backend/app/application/engine/runtime/invocations/invocationCoordinator.py), строки 75/325, и [DAGExecutor](../../backend/app/application/engine/runtime/dag/dagExecutor.py), строка 357.

`payload(expected: type[BaseModel]) -> BaseModel` не сохраняет generic связь. В `event` результат передаётся в `CallFailure`, требующий NodeError; аналогичная потеря проявляется при `close_error`. Требование — типизация всей цепочки, включая helpers и return types.

Pyright воспроизвёл четыре связанные диагностики: `reportArgumentType` в dagExecutor:357, `reportUnknownVariableType` и `reportArgumentType` в invocationCoordinator:325, `reportUnknownArgumentType` в invocationCoordinator:328. Отдельная пятая диагностика — `reportPossiblyUnboundVariable` для `live` в dagExecutor:366.

Это existing Engine debt, влияющий на typing gate Pack integration. **Runtime-потеря ошибки, достижимый сбой live или утечка pin не доказаны.** UUID-исправление и его локальная приёмка не переоткрываются. Исправления Engine этим отчётом не поручаются.

### F3 — P2: negative batch test ожидает неправильный diagnostic variant

Место: [test_preparation_wilderness_chunks.py](../../backend/tests/spatial_pack/test_preparation_wilderness_chunks.py), `test_forged_batch_aggregates_before_transition`, строка 231.

Ожидается WireShapeIssue, actual — JsonFieldError. Прямой probe подтвердил ровно четыре ошибки в порядке: structural planning → format mismatch → foreign proof world → duplicate address. `apply_wilderness_chunks` не вызван. Первая ошибка имеет typed path к объявленному planning с variant PackNewPartProvenance, пустой location и wire_path `entries, 0, part, provenance, provenance, planning` без discriminator-сегмента new.

Это соответствует различию field path и wire location в ТЗ/checklist. Следствие — падающий acceptance test с устаревшим ожиданием. Нельзя менять runtime diagnostic под этот assertion. Owning исправление должно проверять variant, typed path и wire location, затем сохранение полного payload при transport.

## Недостающие сведения — не подтверждённые runtime-дефекты

| ID | Граница | OPEN и условие закрытия |
|---|---|---|
| O1 | Local recovery fixture | `create → actual root → encode → store.create → acquire → run_invocation` не описывает создание lifecycle session/cursor/metadata. Нужен точный setup existing mechanisms для заявленных recovery-проверок, без нового production facade |
| O2 | Registration/composition | IDs/version/policies предъявлены, но не завершены места объявления targets/registrations, composition/factory signatures и phase. Эти решения нельзя молча додумать при реализации exact contracts |
| O3 | State transport/resources | Serialized путь установлен; применимые transport limits, число одновременно удерживаемых states и memory evidence не предъявлены. manifest_max_bytes автоматически state не ограничивает. Массовые benchmarks относятся к массовому implementation-срезу, не запрещают любой одиночный write |
| O4 | Документальная синхронизация | CURRENT/матрица/чат-пакет описывают LOCAL14, а §6.5 families сохраняет исторические unions 5/25 и One/All. Нужны однозначные current declarations и historical disposition перед freeze; это не доказательство дефекта нового предложения |

Доказательство O1: [read_header](../../backend/app/application/engine/runtime/invocations/recovery/checkpointHeader.py), строка 16, отклоняет graph без session, затем проверяет metadata и cursor. [ExecutionRecovery](../../backend/app/application/engine/runtime/invocations/recovery/executionRecovery.py) проверяет header до обработки stop intent. Голый InvocationGraph не становится lifecycle checkpoint из-за наличия committed stop.

[ExecutionPins.acquire](../../backend/app/db/repositories/sqlite/worldPack/executionPins.py) проверяет существование checkpoint, но не membership invocation в graph. Fixture должна связать original pin с actual root через Engine records; child не подменяет owner. [run_invocation](../../backend/app/application/engine/runtime/dag/dagExecutor.py) выполняет scheduling/drain и claim release, не весь lifecycle.

Existing durable цепочка: PassExecution → OwnedExecution.stop → committed stop intent → ExecutionRecovery → confirm_closed (close/read_closed) → store.finalize. Cleanup отдельно требует matching finalized stop и CLOSED; cancellation checkpoint или terminal invocation сами этого не обеспечивают. Completed bytes используются без IO; pending read повторно проходит guard с original identity. Public persist-root/acquire/first-CALL seam остаётся OUT текущей доставки.

## Архитектурные решения и статусы

| Решение | Оценка |
|---|---|
| read_pack/write_pack → Engine CALL → operation leaf → один owning method | Соответствует согласованной схеме |
| Три manifest read + 11 preparation write | Соответствует actual public inventory; наличие методов не доказывает готовность binding |
| Batch — один public call | Соответствует; не цикл single leaf calls |
| Owning request/result/error внутри DAG wrappers | Соответствует назначению; повторные state/proof/error schemas не нужны |
| 28 operation + 4 family + 2 pending + 1 adapter = 35 POJO | Обоснованный proposed roster, не runtime acceptance |
| Pending хранит только operation | Допустимо для одного CALL при key/target/concrete Output/kind correlation |
| Read refusal — value; write failure — existing NodeError adapter | Семантически соответствует; сквозной typing gate открыт |
| lifecycle=None для materialized completed outcome | Допустимое предложение без нового IO; не подтверждает live pin |
| One-command, IDs, continuation, policies | Требуют решения пользователя; общая схема их автоматически не принимает |
| All, generator, production seam, Source exchange, prepare/activate/release | OUT или отдельный OPEN, не blanket blocker pure writes |

Owning поля не копируются. 16 proposed executable classes: ReadPackNode, WritePackNode и 14 operation Node classes из матрицы. Leaf зависит от одного public Pack owner; parent от Pack service не зависит. Read E=Never/error_types=(); ManifestReadRefusal сохраняется в value. Write перехватывает только PackPreparationFailure и сохраняет PackPreparationError через PackPreparationNodeError/PythonNodeError. Cancellation/runtime failure не становятся success/refusal.

По write-order trace следующий вызов получает предыдущий state; две независимо изменённые копии исходного state не объединяются. Новая генераторная sequence, автоматический cache workflow и распараллеливание не назначены.

## Единый checklist

| Ось | Статус | Evidence/ограничение |
|---|---|---|
| Scope и источники | OPEN полной приёмки | LOCAL14 отделён от historical/production; ограничение полного повторного чтения указано выше |
| Размещение тестов | PASS проверенного набора | spatial_pack, validation, dag_typing; новых файлов тестов нет |
| Ответственность и маршруты | PASS схемы / OPEN composition | Parent CALL, leaf delegation; O1/O2 |
| Reuse и контракт | PASS назначения / OPEN freeze | Owning POJO reuse, exact registration composition не завершена |
| Типизация всей цепочки | FAIL | F2 |
| Смысл ошибки и адреса | PASS проверенного сценария | JsonFieldError, typed variant path, wire location различены |
| Агрегация и перенос | PASS owning aggregation / OPEN adapter transport | Четыре ошибки, порядок, no transition; будущий adapter не проверен |
| Runtime и wire | FAIL batch / OPEN LOCAL14 | F1; UUID tests прошли |
| Поведение и эксплуатация | OPEN | O1/O3; manifest tests не прошли setup |
| Доказательства | Частичные | Реальные команды/результаты ниже, runtime PASS семейства отсутствует |

Примеры A–D checklist применены по их границам: field path не смешан с wire location или schema address; owning variants не заменены строками; aggregation и static typing проверены раздельно. Прежние результаты примеров не перенесены на Pack как готовый PASS.

## Обязательная приёмка DAG

| Критерий | Статус |
|---|---|
| Нет pipeline с выбором следующих public операций | PASS схемы |
| Нет скрытой orchestration через facade/callback/worker | PASS схемы |
| Нет прямых public междоменных вызовов | PASS схемы LOCAL14 |
| Каждый класс: ответственность/dependencies/effects/DoD | OPEN: основной roster есть, composition/lifecycle setup не завершены |
| Public contract / implementation | PASS локальной границы; owning admission/алгоритмы в Pack |
| Неизменность утверждённого порядка | PASS схемы; новая generator sequence не назначена |
| CRUD данных отдельно | PASS mapping выбранных операций; полный Pack CRUD OUT |
| CRUD настроек отдельно | N/A новых операций LOCAL14; exceptions не расширяются |
| Междоменный протокол | OPEN окончательного freeze exact contracts и решения пользователя |
| POJO/field/logic errors без дублей | PASS назначения / OPEN полной transport-приёмки |

Шесть критериев нод: роль/уровень — PASS; public цель — PASS inventory; Input/Output/Error — OPEN; вложенная логика — PASS схемы; порядок/effects — OPEN lifecycle; итог — приёмка не пройдена. Отсутствие реализации само по себе не объявлено архитектурным дефектом.

## Диаграммы

Принятая схема:

```mermaid
flowchart LR
    R["read_pack"] -->|"Engine CALL: выбранная операция"| RL["3 manifest leaf"]
    RL -->|"один public call"| MR["PinnedManifestReader"]
    MR -->|"owning value / refusal"| RL
    RL -->|"результат CALL"| R
    W["write_pack"] -->|"Engine CALL: выбранная операция"| WL["11 preparation leaf"]
    WL -->|"один public call"| PS["PackPreparationService"]
    PS -->|"state / PackPreparationFailure"| WL
    WL -->|"результат / adapter"| W
```

Proposed continuation, не freeze:

```mermaid
flowchart TD
    I["Family Input: concrete command"] --> S["start: exact target"]
    S --> C["Call: key operation + исходный Input"]
    C --> P["Durable Pending: только operation"]
    P --> E["Engine исполняет leaf"]
    E --> R["resume: CallResults.get(key, exact target)"]
    R --> V{"Concrete Output и kind соответствуют?"}
    V -->|Да| O["Complete: Family Output"]
    V -->|Нет| F["Runtime contract failure"]
    R --> D["Declared failure / cancel / runtime failure"]
    D --> X["Сохранить исход; следующий CALL не запускать"]
```

Local pin boundary и existing durable lifecycle; production caller не назначен:

```mermaid
flowchart TD
    G["Fixture: create graph → actual root"] --> I["Typed input и encode до persistence"]
    I --> S["store.create"]
    S --> A["acquire: original PinIntent"]
    A --> R["run_invocation: CALL → guarded read → drain"]
    R --> M["Completed bytes: без IO"]
    R -. "setup связи не предъявлен" .-> L["Lifecycle checkpoint: session + cursor + metadata"]
    L --> T["OwnedExecution.stop: committed intent"]
    T --> E["ExecutionRecovery"]
    E --> C["confirm_closed: close / read_closed"]
    C --> F["store.finalize"]
    F --> U["cleanup: matching finalized stop + CLOSED"]
```

## Воспроизведение и snapshot

Из backend:

```text
.venv/Scripts/python.exe -B -m unittest tests.validation.test_immutable_uuid tests.dag_typing.invocations.test_uuid_transport tests.spatial_pack.test_preparation_wilderness_chunks tests.spatial_pack.test_pinned_manifest_reader
```

Результат: 20 tests; 17 passed, 1 failure (F3), 2 errors. Оба errors — setup manifest fixture, FileNotFoundError при tempfile.mkstemp в temporary artifact path. Это не доказательство reader defect и не runtime PASS. Сервер не запускался.

Из корня:

```text
node node_modules/pyright/index.js -p backend/tests/dag_typing/typing/pyrightconfig.json
```

Результат: 5 errors, 0 warnings; точные места/правила перечислены в F2. Read-only stdin probe с existing WildernessChunkTransitionTests fixture отдельно воспроизвёл F1 и inspected полный diagnostic payload F3. Новые test-файлы не создавались.

SHA-256 на момент отчёта, повторная проверка основных документов не выявила изменений:

| Файл | SHA-256 |
|---|---|
| pack-dag-family-method-diagrams.md | 27F9005137AE1B4A5073BA681750F7E6AB431B0DCDFE51298A94131BB813D502 |
| gen-dag-cache-pack-source-families.md | 0A41301278B1C2FC4877E0CB5A9E636D075BE2363416818ACBDC027E5FC50CF9 |
| pack-local-responsibility-matrix.md | 2E95DB6355A9E36AE7FD2E78BCF378A05E8B27FE8F2FED7847A7FE8029FBF795 |
| backend/app/dataModel/worldPack/preparation/operations.py | 4401464DA2432D7D1BF7C96B59A5D309D6C47049E9747EBDD1193D7BEB970C42 |
| backend/app/dataModel/validation/immutableValue.py | 548017F3D60AC1C07FC49B30E63AD420810E257E0A39990C6FBB52AEA5174CB0 |

## Минимальное продолжение и решения пользователя

Адресная документальная дельта: current exact LOCAL14 declarations и historical disposition; registration/composition/phase; законный existing lifecycle setup fixture; transport/resource acceptance; отдельные gates batch и Engine typing. Новый facade, второй executor, перенос existing классов и production расширение не обоснованы.

Будущий roster сохраняется: 16 новых node classes в `application/engine/nodes/pack/C/implementation.py`; 35 POJO в `dataModel/engine/nodes/pack/read|write/C/model.py` и `errors/PackPreparationNodeError/model.py`. Конкретные registration/composition/test-файлы завершить в плане до кода. Existing классы не переносить. Owning batch и Engine typing исправления — отдельные задачи соответствующих владельцев.

Два настоящих решения пользователя: (1) one-command exact contract package; (2) root-owner policy только для local fixture. Они не заменяют техническое закрытие O1–O3 и не означают code-go. All и public production seam сохраняют отдельный scope. Snapshot/H3, Time write, Artifacts C1–C6 и mixed Time/Lifecycle не переоткрываются и не выдаются за Pack PASS.

В ходе ревью runtime/планы не менялись, отчёт первоначально предъявлен в чате. По последующему прямому поручению пользователя создан только этот файл для передачи автору; commit/push и исправления не выполняются.
