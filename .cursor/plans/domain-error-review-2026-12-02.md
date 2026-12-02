# Ревью ошибок основных доменов — 2026-12-02

Отдельная фиксация по прямому поручению пользователя. Это отчёт и постановка исследований, не план реализации и не разрешение менять код или контракты. Проверялись текущие пути диагностики/admission Time, Artifacts, Pack, Lifecycle, Source, Physics, Snapshot. Полная приёмка доменов и production DAG не выполнена.

Источник критериев: [единый чеклист](../rules/review-checklist.mdc), [агрегация](../../.agents/skills/implement-plan/SKILL.md#агрегация-ошибок-валидации). Нахождения ниже подлежат независимой проверке actual; исторический отчёт не заменяет доказательство.

## Time — TIME-ERR-01, TIME-ERR-02

- **TIME-ERR-01, P2:** [_validate_definition](../../backend/app/application/time/calendar/validation.py) прерывается на первом нарушении. Воспроизведение: `custom_settings()` из `tests.time.test_time_core`, JSON dump; в `calendars.entries[0].definition` добавить копию первого элемента `base_year`, затем установить `rules[0].after = "missing_anchor"`; восстановить через `WorldTimeSettings.model_validate_json` и вызвать `CalendarValidator.validate` с бюджетом 100/100. Получен только `CalendarInvalid` с путём `calendars.entries.0.definition.base_year` и сообщением `duplicate occurrence`. Независимая ошибка ссылки не возвращена. Основание: [ТЗ Time](../../docs/tz_time.md), раздел «Части суток», общий отчёт независимых ошибок.
- **TIME-ERR-02, P2:** `record` в том же модуле и [InvalidCalendar](../../backend/app/application/time/calendar/rules.py) передают доменные пути через `tuple[str | int, ...]`. [CalendarFieldIssue.at](../../backend/app/dataModel/world/calendar/projection/errors.py) превращает их в validated path только в конце. Это ручные пути, не внешние Pydantic loc; нужны гарантии owning FieldRef/CheckedPath на всей цепочке. CommandSchemaSegment сюда автоматически не переносить.
- Исследовать все calendar/settings producers и consumers, независимость проверок, правильность root/owners и сохранение отказов. Проверить первоначальное предположение о вычислениях вне try в CalendarProjector: оно **не подтверждено как дефект** и не включено в число находок. Async read-часть остаётся непроверенной.

## Snapshot — SNAPSHOT-ERR-01

- **P2:** [SnapshotMetadataRelationIssue.address](../../backend/app/dataModel/worldSnapshot/metadata/metadataIssues.py) — `tuple[str | int, ...]`; [SnapshotMetadataBuilder.report](../../backend/app/application/worldSnapshot/service/snapshotMetadataBuilder.py) принимает такой же tuple и разбирает его через `path[0]`/`path[1:]`.
- Воспроизведение: `SnapshotMetadataRelationIssue(code=SnapshotMetadataCode.MISSING_PLAYER, location="validation", address=("misspelled_field", -9), message="x")` успешно создаётся и сериализуется. Адрес не различает field/key/index и допускает отрицательный индекс. Основание — семантическая типизация и адреса диагностики из чеклиста.
- Исследовать весь roster metadata field/relation issues, producers, carrier, codec/JSON и consumers; отделить обещанные гарантии от отсутствующей проверки пути. Не подменять relation адрес фиктивным FieldPathError. Изменение публичного адреса требует согласования, здесь оно не разрешено.

## Physics — PHYSICS-ERR-01

- **P3, архитектурное несоответствие:** [_read_full_input](../../backend/app/application/physics/settings/input.py) использует `list`, `append` и `tuple(dict.fromkeys(issues))` вместо обязательного ValidatorAggregationHelper. Функциональная потеря диагностики этим пунктом не доказана; текущие тесты проходят.
- Исследовать input/capture/prepare/reporting, причины локальной дедупликации, concrete issue admission, смешанные ошибки, runtime fallback и различение доменных отказов/инфраструктурных ошибок. Проверить, не закреплено ли отдельное принятое исключение в актуальном ТЗ; если да, предъявить его, а не объявлять finding автоматически подтверждённым.

## Artifacts — подтверждённых находок нет

Проверены [ArtifactInputAdmission](../../backend/app/application/artifacts/staging/artifactInputAdmission.py), [owning diagnostics](../../backend/app/dataModel/artifacts/staging/inputErrors.py), exception carriers и [OpenPipeline](../../backend/app/application/artifacts/staging/artifactOpenPipeline.py). Typed paths и порядок admission до write подтверждены в проверенном scope. Исследовать оставшиеся stage-attempt/storage/lifecycle error paths, потерю primary error при cleanup, JSON transport и distinction expected refusal/infrastructure/unknown outcome. Полный crash recovery не проверен; отсутствие находок не означает PASS всего домена.

## Pack — подтверждённых находок нет

Проверены [preparation errors](../../backend/app/application/worldData/pack/preparation/errors.py) и [PackPreparationValidator](../../backend/app/application/worldData/pack/preparation/packPreparationValidator.py): общий collector, смешанная диагностика, wire location, отказ до зависимой работы. Исследовать остальные metadata/state/encoding/storage boundaries, owning типы вложенных issues, стабильность адресов и причины отказов. Полный Pack lifecycle не проверен.

## Lifecycle — подтверждённых находок нет

Проверены [LifecycleTransitionValidator](../../backend/app/application/lifecycle/validation/transitionValidator.py), owning field/relation issues, preparation binding и подготовка. Проверка нескольких независимых ошибок подтверждает отсутствие вызова builder. Исследовать state/evidence/section validation и publication handler: какие ValueError/TypeError являются programming/infrastructure faults, а какие могут скрывать ожидаемый доменный отказ; проверить typed carriers и полный путь до caller. Persistence/apply целиком не принят.

## Source — подтверждённых находок нет

Проверены [sourceErrors](../../backend/app/dataModel/sourceVersioning/sourceErrors.py) и [proof checkers](../../backend/app/application/worldData/sourceVersioning/proof/validation/sourceSelectionChecker.py): canonical/selection/world/conflict, исходные индексы, typed paths и агрегация. Исследовать producers/consumers единого SourceFailure, phase/operation mapping, registration/finalize, durable capture/retention и границы infrastructure faults. Сверять с актуальным [Source contract spec](source-proof-v2-contract-spec.md), различая implemented/proposed/open. Не принимать существование интерфейса за наличие реализации.

## Выполненные проверки и ограничения

Из `backend` выполнены две команды (113 PASS суммарно):

```text
.venv/Scripts/python.exe -B -m unittest -v tests.snapshotCore.storage.artifacts.test_content_identity tests.spatial_pack.test_preparation_diagnostics tests.lifecycle.test_preparation tests.sourceVersioning.test_core_atom_selection tests.sourceVersioning.test_core_invariants tests.physics.test_settings_core tests.physics.test_settings_policy tests.snapshotCore.contracts.test_snapshot_admission
# 73 PASS
.venv/Scripts/python.exe -B -m unittest tests.time.test_time_core.TimeCoreTests tests.time.test_time_core.CalendarTests tests.time.test_time_core.WorldOperationTests tests.time.test_time_core.AdmissionTests tests.time.test_time_core.InitializationTests tests.time.settings.test_preparation tests.physics.test_settings_typing tests.errorContracts.test_typing
# 40 PASS, включая positive/negative typing
```

Первый общий запуск с целым `tests.time.test_time_core` перестал выдавать прогресс на async-части и был прерван. Причина не установлена; это не подтверждённый дефект домена. В корне `backend/tests/` обнаружен только служебный `__init__.py`, критерий размещения PASS. Полная проверка DAG, всех consumers и эксплуатационных отказов OPEN. Git diff/status недоступны с ошибкой `this operation must be run in a work tree`; исследовался actual filesystem, без гарантии состава изменений относительно HEAD.

## Задание семи видимым чатам

По одному чату на каждый домен. Только чтение, воспроизведения и адресные проверки; без правок кода/ТЗ/планов, коммитов, backend-сервера, скрытых подагентов и сообщений другим чатам без отдельного разрешения. Начать с AGENTS.md, review-checklist и источников своего домена. Перед отчётом сверить actual заново: рабочая папка общая, другие исполнители могут менять файлы.

Выдать источники, проверенный scope, для каждой исходной находки CONFIRMED/REFUTED/OPEN с доказательством; новые дефекты отдельно. Для каждого дефекта — точный файл/символ/строки, причина, воспроизведение, последствия, затронутые consumers, направление исправления без реализации. По чеклисту — PASS/FAIL/OPEN/N/A; проходящие тесты не заменяют архитектурную приёмку. Новые междоменные контракты не принимать: назначенный координатор `Between domain operations`, ID `01a218a4-bfc5-7012-b18b-8ed986cc786d`; вопросы подготовить пользователю для координации.
