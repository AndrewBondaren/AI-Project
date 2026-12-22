# TX-VALUES 2C. История повторных исправлений

**Три пункта потребовали доработки после первой попытки исправления.** В №05 остался необработанный вариант входа, в №07 сохранился другой путь доступа к чужим данным, в №09 обнаружилась прежняя ошибка второго прохода. Для каждого пункта подтверждён переход от частичного результата к закрытию. Повторное появление уже устранённого бага на тех же входах ни для одного из трёх не доказано.

## Как установлена последовательность

1. В версии реестра из коммита `3982274f` все три пункта имели статус OPEN. Команда проверки приведена ниже.
2. [Промежуточная сверка](../../docs/tz_dag_contract_technical_debt.md#L497) [отметила все три пункта как частично исправленные](../../docs/tz_dag_contract_technical_debt.md#L505). В разделах ниже приведены зафиксированные тогда входы и результаты.
3. В проверенном рабочем дереве поверх `3982274f` реестр отмечает все три пункта как CLOSED. При подготовке этой справки отдельно запущены семь адресных тестов. Все семь прошли.

Промежуточное состояние подтверждается записями ревью. Отдельного снимка кода этого этапа в проверке нет. Тесты подтверждают поведение рабочего дерева. По этим данным нельзя установить число отдельных патчей или коммитов. Ссылки с номерами строк относятся к проверенному рабочему дереву.

## №05. Потеря независимых ошибок CALL

**Что уже работало.** Пустой или повторяющийся ключ перестал скрывать ошибки состояния группы и входов. Сохранялись индексы запросов.

**Что потребовало доработки.** В [промежуточной пробе](../../docs/tz_dag_contract_technical_debt.md#L421) у первого запроса удалили поле `key`, второму дали неверный вход, а группе передали неверное состояние. В обоих режимах чтение отсутствующего поля выбрасывало `AttributeError`. Диагностики STATE и INPUT терялись, checkpoint оставался прежним.

**Что проверено после доработки.** [Закрытие №05](../../docs/tz_dag_contract_technical_debt.md#L419) подтверждают проверки [некорректных ключей](../../backend/tests/dag_typing/invocations/calls/test_admission.py#L231), [отсутствующего ключа](../../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L181) и [неполной группы](../../backend/tests/dag_typing/invocations/calls/test_step_admission.py#L59). Последний сценарий связан с №20 и отдельно в итог не включён.

## №07. Доступ к данным соседнего экземпляра плана

**Что уже работало.** Прямое чтение и запись через слот отклоняли отделённую копию записи.

**Что потребовало доработки.** В [промежуточной пробе](../../docs/tz_dag_contract_technical_debt.md#L445) копии `call-1/merge` передали зависимости `call-6/merge`. Хотя `graph.owns(copy)` вернул `False`, через `view(copy).require(...)` получили тот же объект `call-6/left`, что подтвердило сравнение по `is`. Прямой вызов воспроизвёл дефект с ProtectedValues и без него. Достижимость через штатный scheduler не установлена.

**Что проверено после доработки.** [Закрытие №07](../../docs/tz_dag_contract_technical_debt.md#L443) подтверждают [проверка прямого доступа](../../backend/tests/dag_typing/invocations/calls/test_admission.py#L295) и [проверка всех привязок до чтения первого значения](../../backend/tests/dag_typing/invocations/calls/test_call_binding.py#L64). При построении представления [bound_dependencies](../../backend/app/application/engine/runtime/dag/workflow/dependencies.py#L83) проверяет принадлежность потребителя и локальность каждой зависимости.

## №09. Повторное использование адреса успешной попытки при отказе

**Что уже работало.** При [первой сверке переходов](../../docs/tz_dag_contract_technical_debt.md#L471) обход определял причину отказа, координатор применял переход. Проверка первого прохода прошла.

**Что потребовало доработки.** В [пробе двух проходов](../../docs/tz_dag_contract_technical_debt.md#L473) обе ноды `source → left` успешно завершили проход 0. В проходе 1 с ревизией 2 производитель отказал. Диагностики SUCCESS и FAILED у `left` ссылались на один адрес `root/left`, попытку 1 и ревизию 1. Реестр относит это к прежнему дефекту адреса попытки.

**Что проверено после доработки.** [Закрытие №09](../../docs/tz_dag_contract_technical_debt.md#L469) подтверждают [тест первого перехода](../../backend/tests/dag_typing/invocations/calls/test_admission.py#L338) и [тест второго прохода с восстановлением](../../backend/tests/dag_typing/invocations/calls/test_pass.py#L31). Второй тест моделирует отмену производителя на уровне координатора. Он проверяет новую попытку, ревизию 2, сохранение истории и отсутствие повторного перехода при следующем вызове `ready()`. Полный исходный сценарий через `DAGEngine.run` при подготовке справки отдельно не запускался.

## Что исключено из подсчёта

- [№25](../../docs/tz_dag_contract_technical_debt.md#L689), [№30](../../docs/tz_dag_contract_technical_debt.md#L719) и [SRP-09](../../docs/tz_dag_contract_technical_debt.md#L599) касаются актуальности результатов. У явного rerun, неподтверждённой доменной ревизии и смены прохода с `skip_on_replan=False` разные условия запуска. Оснований считать их тремя исправлениями одного сценария нет.
- [№03](../../docs/tz_dag_contract_technical_debt.md#L391) и [№18](../../docs/tz_dag_contract_technical_debt.md#L617) связаны с незавершённой группой CALL. Потеря записи ребёнка отложена пользователем. Повторное исправление этого случая не подтверждено.

## Как проверить

Из корня проекта в PowerShell проверить исходные статусы в Git и промежуточную запись в рабочем дереве.

```powershell
git show 3982274f:docs/tz_dag_contract_technical_debt.md | Select-String '^## DAG-TX-VALUES-0[579]$' -Context 0,2
Select-String -Path docs/tz_dag_contract_technical_debt.md -Pattern 'FAIL частично|остаток P1' -Encoding UTF8
```

Из каталога `backend` выполнить адресные тесты. В проверенном дереве результат составил `Ran 7 tests`, `OK`. Для воспроизведения нужны в том числе новые файлы тестов из рабочего дерева.

```powershell
$p = 'tests.dag_typing.invocations.calls'
.venv/Scripts/python.exe -B -m unittest -v `
  "$p.test_admission.CallAdmissionTests.test_key_state_and_indexed_inputs_are_reported_before_encoding" `
  "$p.test_call_binding.CallBindingTests.test_missing_key_and_independent_failures_are_reported_together" `
  "$p.test_step_admission.StepAdmissionTests.test_missing_group_field_keeps_independent_errors_and_indices" `
  "$p.test_admission.CallAdmissionTests.test_detached_slot_cannot_poison_proof_or_read_live_input" `
  "$p.test_call_binding.CallBindingTests.test_view_admits_all_local_bindings_before_reading_any_payload" `
  "$p.test_admission.PublicationTests.test_join_moves_once_and_failed_dependency_uses_supplied_clock" `
  "$p.test_pass.PassTests.test_prerequisite_failure_gets_one_new_identity_across_ready_and_restore"
```
