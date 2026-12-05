# Закрытие evidence gaps Time — 2026-12-06

Поручение пользователя: записать план, делегировать выполнение и представить отчёт.
Scope и правила ответственности не расширяются. Целевой рубеж 2026-12-07 —
приёмка доменов записи; этот план закрывает только остаток Time, не объявляет
готовность остальных доменов или генератора.

## Источники и ограничения

- AGENTS.md, implement-plan, review-checklist.mdc, review-split.mdc,
  interdomain-contract-coordination.mdc и обязательные критерии dag-generator-interface.mdc.
- docs/tz_time.md, docs/tz_time_settings_command_envelope.md (приёмка 4–8 и
  compatibility), docs/tz_command_union_admission.md; текущий actual имеет приоритет
  перед устаревшими сведениями о наличии реализации.
- Независимое ревью 2026-12-05: OPEN по трём группам evidence; подтверждённых
  runtime-дефектов в просмотренном срезе нет. Не переоткрывать принятые контракты.

Разрешены адресные tests/typing fixtures/config для Time и необходимые проверки.
Production-код, общий verifier, Engine runtime, single DTO, публичные контракты,
версии, маршруты, классовая ответственность и порядок исполнения не меняются.
Если тест обнаруживает дефект, предъявить конкретное нарушение координатору;
не расширять реализацию под видом тестового исправления.
OUT: другие домены, новый gate/service/node/workflow, persistence/N5, activation,
миграция/удаление checkpoints, backend start, commits/push и реализация генератора.

## Порядок исполнения

1. Сверить текущие tests и actual с ТЗ; сохранить существующее покрытие. До правок
   проверить применимые mandatory criteria. Каждый патч — отдельный apply_patch,
   после него отдельный показ diff во встроенном review. Не менять чужие правки.
2. Time-specific Pyright: positive всех восьми пар и batch; negative неправильных
   kind/DTO, несовместимых специализаций и широкого enum на alias/batch boundary.
   Проверить отсутствие open generic в публичных annotations. Общий generic не
   обязан знать Time mapping. Без cast/Any/ignore. Negative acceptance требует
   ожидаемых diagnostic locations/codes, а не просто ненулевого exit code.
3. Дополнить существующий actual Engine стенд: mismatch output обоих workflows
   после JSON/restore с полным request и exact indices; success/refusal/error/
   cancellation/runtime failure, single8 и mixed many с сохранением target/key/
   correlation, без retries и лишних CALL. Не заменять Engine route TypeAdapter
   или direct-step mocks. Использовать existing проверки budget и отказов.
4. Отдельная compatibility матрица: Time в registry без Time records; unchanged
   registry без Time; continuation-only bump; применимые session restore paths.
   Несовместимость отклоняется до callbacks и частичного результата; unaffected
   registry восстанавливается. Не изменять existing Engine guards.
5. Запустить адресные тесты и typing checks; зафиксировать точные команды,
   результаты и ограничения. MemoryExecutionStore не доказывает crash recovery.
6. Остановить правки, показать итоговый diff и новые файлы. Передать inventory и
   evidence видимому независимому ревьюверу 01a23750-a186-7491-9819-6ed78e201320.
   После его проверки представить итог пользователю и координатору
   01a218a4-bfc5-7012-b18b-8ed986cc786d. Незакрытые критерии оставить OPEN.

## Неизменные границы ответственности

Time enum/alias задаёт восемь пар; CommandEnvelope валидирует значение;
CommandContractVerifier проверяет явно предъявленную схему. Time composition
останавливает подключение с полным typed result до registry mutations.
Parent выбирает single CALL либо один batch CALL; leaf напрямую вызывает Time
pipeline. Pipeline выполняет существующую атомарную операцию с одним candidate,
общим Work и исходными indices. Engine владеет transport/restore/lifecycle.
Тесты наблюдают эти границы и не создают новый production API или второй mapping
для runtime. Прямые междоменные вызовы и скрытая оркестрация запрещены.

Критерий завершения: три evidence gaps закрыты воспроизводимыми проверками и
независимым ревью либо перечислены конкретные оставшиеся блокеры. Локальный PASS
Time не равен приёмке всей цепочки записи; общая приёмка остаётся у координатора
и пользователя. Решение operational судьбы старых запусков сюда не входит.
