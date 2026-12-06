# Междоменные контрактные долги DAG

## DAG-SNAPSHOT-01 — публичная цепочка apply (OPEN, 2026-12-06)

Зафиксировано по поручению пользователя отдельно от ближайшей миграции generic bounds.
Это реестр архитектурных контрактных разрывов, не разрешение реализации новых API.
Координатор: Between domain operations, 01a218a4-bfc5-7012-b18b-8ed986cc786d.
Owning источник: [Snapshot.apply и порядок проверок](tz_world_snapshot.md#snapshotapply-результаты-и-порядок-проверок).
Порядок работ: [основной план нод](../.cursor/plans/dag-write-nodes-implementation.md).

Actual trace: apply-нода вызывает IWorldSnapshotApply.apply; WorldSnapshotService
содержит внутренние этапы, но публичный apply и application composition caller
не найдены. Тесты соединяют этапы самостоятельно. Component PASS не закрывает
публичную цепочку и не разрешает перенос транзакционной оркестрации в DAG.

| ID / статус | Незакрытый контракт | Владельцы и граница ответственности | Критерий закрытия |
|---|---|---|---|
| DAG-SNAPSHOT-01A / IMPLEMENTED, приёмка реализации OPEN | Контракт принят 2026-12-07; read_operation_held(scope, lease) реализован в IArtifactHolders/SqliteArtifactHolders, существующий Snapshot helper подключён. Только staged CLOSED/APPLYING | Artifacts владеет holds/read admission; Snapshot потребляет exact refs при handoff; DAG не читает storage | Локальный trace append → held lookup → closure intersection → handoff проверен; 62 runtime tests PASS и typing PASS, без объявления full apply. Контракт, границы и evidence: [scoped-held plan](../.cursor/plans/artifacts-scoped-held-refs-contract.md). Независимое ревью и пользовательская приёмка реализации остаются OPEN |
| DAG-SNAPSHOT-01B / OPEN | Section source binding и metadata текущей попытки: proposed SectionSourceRequest/Binding/resolver не реализованы | Snapshot владеет attempt context и source binding; владельцы источников — своим internal read port. AcceptedStateReader не является автоматически заменой полного binding | Приняты operands и source-required policy для конкретного сценария; exact reads в том же scope до validate, reuse metadata, полный refusal/fault trace. Не переносить политику Time на Lifecycle |
| DAG-SNAPSHOT-01C / OPEN | Expected heads/gameplay/pack/timeline/turn guard и назначение snapshot refs не соединены в публичный apply | Snapshot владеет порядком и проверкой контекста; existing storage ports — authoritative reads/CAS | Exact constructor/composition зависимости, согласованный порядок и отказы до handlers, корректные branch/turn правила и assigned refs. Foreign timeline сам по себе не доказывает допустимую ветку |
| DAG-SNAPSHOT-01D / OPEN | Извлечение/проверка artifact refs и защита holds до publication transaction | Snapshot задаёт operands из принятого запроса; Artifacts владеет integrity/format/admission/holds | Полный producer → owning verification → protected refs → consumer trace и negatives. catalog.read/is_sealed/is_held по отдельности не доказывают integrity и формат |

Общий gate закрытия: exact contracts и class responsibilities приняты через
координатора и пользователя; реализован existing public apply с transaction owner,
expected/source checks, validate, pinned bases, apply/C2, metadata/handoff, CAS,
terminal и confirmed commit в порядке ТЗ. Replay предшествует target reads;
refusal persistence только после confirmed rollback; unknown не превращается в retry.
Нельзя закрыть долг заглушкой, пустым source binding, чтением latest вместо exact,
прямым вызовом публичных Source/Pack/Cache pipelines или новым Engine механизмом.

## Ближайший отдельный пакет — только current-result bounds

Пользователь поручил продолжить без расширения scope. Миграция существующих
generic declarations R/T: SnapshotApplyResult → SnapshotApplyResult[BaseModel]
не закрывает DAG-SNAPSHOT-01A–D и не включает реализацию apply.
Inventory: WorldSnapshotService; PublicationResultBinding, IOperationStore,
OperationLedger; IArtifactLeases, OperationRecord, PublicationTerminal,
PublicationBusy, OperationClaim; StoredTerminalCodec, SqlitePublicationEvidence,
SqliteOperationStore, SqliteArtifactLeases, SqliteStageAttemptStore.
Сохранить exact concrete T, default результата, поля, методы, nominal guards,
wire IDs и transaction semantics. Проверить positive/negative typing,
concrete schema/JSON, binding и terminal persistence/replay.
OUT: новые public ports из таблицы, новые ноды/workflows, Source/Pack/Cache
реализация, Stage2/recovery, Engine transport/lifecycle, activation/N5.
