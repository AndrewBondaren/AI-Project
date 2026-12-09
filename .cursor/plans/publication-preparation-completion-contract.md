# Publication preparation completion

## Artifact-bearing apply: принятый local precondition — 2026-12-09

Actual `SqliteOperationStore.claim_publication` может создать APPLYING operation
без artifact lease events; возвращённый PublicationOwner не доказывает CLOSED.
`tests/snapshotCore/support/artifactApply.py::compose_artifacts` предварительно
делает open_operation и finish_preparation, в том числе staged=() для borrowed refs.
Fixture демонстрирует работоспособный precondition, но не назначает production caller.

Пользователь принял prepared CLOSED operation как precondition текущего локального
среза. Конкретный production generator caller относится к последующей интеграции
и НЕ блокирует этот срез, включая borrowed-only refs. Fixture не становится
production authority; отсутствие caller не переоткрывает принятое предусловие.
PublicationOwner по-прежнему не proof CLOSED; guard проверяет актуальное состояние.
Нормативный roster и принятая policy ошибок находятся только в
[Snapshot ТЗ](../../docs/tz_world_snapshot.md#artifacts-protection-и-verification-перед-публикацией);
[delivery G1](artifacts-public-staging-dag.md#причинная-карта-независимого-trace--2026-12-09)
сводит междоменные gates. Пользователь 2026-12-09 принял точный retention пакет
ответом «Ок»; owning ТЗ фиксирует exact freeze и scoped C1–C6 code-go новым
исполнителям. Это включает physical protection из live retention/pin/foreign holds
с сохранением original holds, но не заменяет Pack authentication/Source provenance.
Это не принятие нового completion API или runtime PASS. Auto-staging в Snapshot
и изменение Publication runtime не следуют из принятия precondition.

## G1: owning уточнение producer — 2026-12-09

**AS-IS, проверено поиском callers в backend/app:** durable producer CLOSED+READY —
`db/repositories/sqlite/artifacts/leaseAdmission.py::SqliteArtifactAdmission.finish_preparation`;
public delegation —
`ArtifactStagingService.finish_preparation(lease, refs) -> OperationRecord[R]`.
Он проверяет writable admission, local/full drain, exact operation-wide held set,
sealed refs, затем в одном UOW закрывает admission и пишет READY. Возврат после ACK
доказывает завершение подготовки на тот момент, а не бессрочное разрешение claim.
`open_operation(operation_id, world_uid, kind, preparation_fingerprint) -> OperationLeaseRef`
создаёт PREPARING/open. Сам его повтор может вернуть существующий closed lease;
это не разрешает stage или повторный finish. Finish не является exact replay API.

Реальный application caller finish найден в `worldData/pack/encoding/preparedManifest.py`;
он относится к Pack и не назначается producer Snapshot. Production caller пары
open/finish для Snapshot в проверенном app не найден: есть declarations/delegation,
но полный trace показан только `tests/snapshotCore/support/artifactApply.py`.
Следовательно, механизм CLOSED существует; production вход остаётся later integration,
а не OPEN prerequisite текущего локального среза.

**Принятый local precondition:** preparation boundary
artifact-bearing Snapshot обязана завершить open → необходимые stage → finish
до передачи управления claim. Конкретный production caller уточняется позже
при общей сверке Snapshot/Artifacts/DAG; Publication не добавляет orchestration в Ledger
или claim. Identity из preparation должна совпасть с operation_id/world_uid/kind/
preparation_fingerprint claim; request_fingerprint вычисляется Snapshot отдельно.
Borrowed-only refs также требуют этой подготовки: finish(lease, ()) допустим,
только если target operation действительно не имеет holds; borrowed refs остаются
под исходной protection и не выдаются за staged set. Если target holds уже есть,
пустой tuple отвергается существующей exact-set проверкой. Closed+READY не заменяет
проверку admissibility/protection borrowed refs владельцем Artifacts/Source.

**Ошибки и races без нового carrier:** отсутствие admission у direct operation
само по себе легально. Existing open такой operation даёт ValueError("operation has
no staging lease"), а existing lease admission даёт ArtifactLeaseRefused/LEASE_ABSENT.
Нельзя глобально превратить это в corruption. Для нового protection guard принятая
policy сохраняет ArtifactLeaseRefused с исходным lease/CLOSED/exact code из
admission, включая LEASE_ABSENT и FENCE_MISMATCH. Это не availability, не business
refusal и не разрешение auto-open/retry/cleanup; новый node Error не вводится.
Stale/binding/phase/open/closed нарушения finish сохраняют owning lease refusal;
local/full blocker — OperationBusyError, malformed input — validation, corrupt
persisted facts — infrastructure; Unknown/CancelledError не маскируются.
Cancel после finish и до claim обрабатывается существующим terminal replay;
конкурентный claim — existing busy; несовпавший immutable/request binding — existing
binding mismatch. После successful claim текущая phase/fence/CLOSED проверяются
потребителем в его UOW, а PublicationOwner отдельно proof CLOSED не становится.
Нет автоматического reopen/finish/retry или нового recovery.

**Принятая phase policy (2026-12-09):** после successful CLOSED admission,
при exact current fence phase != APPLYING означает invalid claimed-context invocation
и даёт PublicationInfrastructureError. Это НЕ утверждение persisted corruption;
PHASE_NOT_WRITABLE для CLOSED не применяется. Changed fence отвергается admission
раньше через typed FENCE_MISMATCH. Действующий cancellation adapter отказывает в
APPLYING/RECOVERY_REQUIRED в обеих UOW; production writer RECOVERY_REQUIRED не найден.
Другой обладатель того же owner технически может записать terminal/refusal через
existing operation store, но принятый concurrent workflow этого вида не найден.
Обязательного existing concurrency outcome для guard нет; прежнее предложение
Busy для valid terminal снято. Consumer не пишет новый terminal/refusal, не делает
retry/release при таком fault; Unknown и cancellation не переклассифицируются.
Accepted mapping read_operation_held этим решением не изменяется.

**Disposition:** обязательная runtime дельта Publication не доказана. Local prepared
CLOSED precondition закрыт решением пользователя; generator caller later/nonblocking.
Decision OPEN по retention/phase/admission policy сняты принятым exact freeze ТЗ;
разрешённую C1–C6 реализацию выполняют новые исполнители. Независимые source
provenance, полный production route, N5 и runtime/typing evidence остаются в своих
scope OPEN; чужой PASS не присваивается. Preflight: scope/reuse/границы Publication
согласованы в принятом пакете; новые DTO, DAG-ноды, recovery и второй guard не вводятся. Проверки
wire/новых диагностических адресов и размещения новых тестов N/A: их здесь нет.
Это документальная синхронизация принятого контракта, не runtime приёмка цепочки.

## Решение пользователя — 2026-11-21

Пользователь согласился продолжить с предложенной границей после объяснения кейса переиспользования артефактов Pack. Принято направление: один публичный completion Publication и одна внутренняя scoped-операция Artifacts. Это не приёмка полного контракта, не code-go и не новый blocker независимого переноса записи.

Источник предложения: [Artifacts completion](artifacts-public-staging-dag.md#completion-один-public-entry-и-scoped-acquisitionfinish--proposed-2026-11-21). Этот документ фиксирует решение отдельно; owning Artifacts-файл здесь не переписывается.

## Кейс и гарантия

Исходный Pack содержит A/B, для нового подготовлен C, целевой набор — A/C. Исходная protection удерживает A, staging удерживает C. Completion в одном UOW приобретает target hold для A, проверяет exact target set A/C, сохраняет immutable candidate binding и READY. До confirmed commit внутренний результат provisional. Это завершение подготовки, публикация выполняется отдельной операцией.

Publication владеет authoritative admission, UOW, persisted candidate, replay и recovery. Artifacts выполняет scoped acquisition/finish через существующие primitives без собственного commit, Source calls и release исходной protection. Изменяемые fences/cancel/source lifetime/writers проверяются внутри UOW повторно. Existing standalone finish нельзя присоединить простой обёрткой bind(scope).

Confirmed rollback отменяет новые holds/candidate/READY вместе, сохраняя прежние holds. Unknown outcome требует reconciliation до cleanup. Cancel-first отвергает completion; completion-first означает готовность на момент commit, а последующий cancel подчинён lifecycle. Exact повтор при READY использует persisted binding без повторного acquisition; другой candidate/set конфликтует. Повтор после cancel/publication не создаёт подготовку заново. Освобождение исходной protection — отдельный lifecycle шаг после confirmed outcome и drain.

## Точный owning контракт к предъявлению Publication

1. Модуль/класс/signature public completion; concrete Input/Result/Error с reuse Pack candidate/evidence, без mirror DTO или Any. Разделить business refusal, infrastructure failure, unknown и cancellation.
2. Representation source protection: пригодность OperationLeaseRef, issuer, authority связи source/target, lifetime; какие проверки выполняются до и внутри UOW.
3. Exact persisted candidate binding и результат повторов при READY/cancel/publication; durable evidence для reconciliation после возможного освобождения holds. Membership/fingerprint не заменяют нужное exact comparison.
4. Сопоставить public input с ArtifactPreparationCompletionInput и указать место candidate persistence относительно scoped acquisition/finish внутри единого UOW. Новые NodeId и изменение утверждённого порядка не подразумеваются.

Полные signatures, POJO inventory, errors и runtime evidence остаются OPEN до owning ответа и общей сверки. Проверки реализации: partial acquisition rollback, fault injection до/после COMMIT, concurrent cancel в обеих очередностях, lost ACK, mismatched replay и отсутствие premature cleanup при unknown. Здесь код и тесты не создаются.
