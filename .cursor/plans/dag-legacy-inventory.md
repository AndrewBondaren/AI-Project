# Единый реестр legacy Engine DAG

**140 меток в 49 файлах** после снятия старого прохода. В таблицах собраны 67 классов, 62 метода, 7 функций, 2 переменные уровня модуля и 2 точки импорта. Ссылки в колонке определений ведут к старому коду. Ссылки под заголовком «Целевой код» ведут к существующим компонентам нового движка. [Дополнительные зависимости](#зависимости-за-пределами-меток) и [уточнения в документах](#актуализация-документов) перечислены отдельно.

**Путь чата через старый DAG удалён.** Сняты `ChatService`, `LLMExecutionEngine` (L30), `DAGExecutor` из `engine/dag` (L11) вместе с L09, L10, L12–L14, L16 и пятью фабриками DI. [POST /chat](../../backend/app/api/routes/chat.py#L111) возвращает `ok=false`, [POST /chat/stream](../../backend/app/api/routes/chat.py#L118) — событие `error`, в том числе при resume. Новый граф к чату не подключён. Ниже метки «чат» обозначают прежнюю принадлежность. Цепочки вызовов описывают старую реализацию и её оставшиеся зависимости. Для новой разработки ориентироваться на [DAGEngine.run](../../backend/app/application/engine/runtime/dagEngine.py#L56), [контракты Engine](../../docs/tz_engine_node_context.md#L85) и [роли GEN](gen-dag-node-dependency.md#L7).

## Что проверить перед удалением

| Наблюдение | Код и граница вывода |
|---|---|
| Старые план и диагностика удалены | В `application/engine/dag` больше нет исходников. Удалены также старые `GraphCompiler` и `NodeRunner`. [Исполнение DAG](#исполнение-dag) содержит ссылки на типизированные реализации. |
| Удалено после проверки вызовов | `NodeRuntimeState` (M29), `NodeRegistry.context_fields_union`, псевдоним `register` и [поле context_fields](#регистрация-и-компиляция). [Декораторы чата](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) сохранены. [Тест общего статуса](../../backend/tests/dag_typing/registry/test_metadata.py#L205) проверяет начальное значение в типизированном исполнении. |
| Вне рабочего графа | [PrepareAnalysisContextNode](../../backend/app/application/engine/nodes/pojo/python/prepareAnalysisContextNode.py#L16), [PythonFilterNode](../../backend/app/application/engine/nodes/pojo/python/pythonFilterNode.py#L18) и [дубль SceneInitNode](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L44). В реестр попадает [версия из scene](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L44). |
| Регистрация без исполнения | [generate_climate](../../backend/app/application/engine/nodes/pojo/python/climate/generateClimateNode.py#L31) и [recalculate_climate](../../backend/app/application/engine/nodes/pojo/python/climate/recalculateClimateNode.py#L23) не попали ни в один из 29 планов. |
| Остались строковые ссылки | Для дубля SceneInitNode есть [имя логгера](../../backend/app/core/logging/contracts.py#L51) и [маршрут](../../backend/app/core/logging/routes.py#L55). Для [таблицы выходов](../../backend/app/application/engine/responseResolver.py#L37) не найдены исполнители пяти ID из семи. |
| Удалено вне B2 | `engine/graphs/executionPlan.py` содержал только комментарии. Импортов нет. Прежний `dag/executionPlan.py` удалён в L10. Из [contracts.py](../../backend/app/application/contracts/contracts.py#L24) убраны пять закомментированных схем, из [LLMAggregateExecutor](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L137) — старый закомментированный цикл. [Парсер и модель ответа](#чат-и-контракты-llm) также удалены. |

**Группы.** L01–L33 соответствуют [реестру B2.1](dag-typing-1.md#L227). Удалены L06, L09–L14, L16 и L30. Для оставшихся 24 модулей действует прежний порядок. GEN обозначает старые ноды и привязки, которые снимает владелец [GEN-CUTOVER](gen-dag-1-post-geo-ws.md#L25). DI и API обозначают сохраняемые точки подключения, где меняется зависимость. В L01–L03 сняты неиспользуемые члены, сами модули участвуют в регистрации. [Изменение регистрации](dag-legacy-removal.md#L5) остаётся предложением.

## Навигация

[Исполнение DAG](#исполнение-dag) · [Вход чата и сборка движка](#вход-чата-и-сборка-движка) · [Регистрация и компиляция](#регистрация-и-компиляция) · [Базовые типы и исполнители](#базовые-типы-и-исполнители) · [Сцена и выбор локации](#сцена-и-выбор-локации) · [Ландшафт, поселения и погода](#ландшафт-поселения-и-погода) · [LLM-ноды и их контракты](#llm-ноды-и-их-контракты) · [Построение и проверка запросов](#построение-и-проверка-запросов) · [Исправление ответа и публикация](#исправление-ответа-и-публикация) · [Ответ, ошибки и продолжение сессии](#ответ-ошибки-и-продолжение-сессии) · [Вне планов или без найденных вызовов](#вне-планов-или-без-найденных-вызовов) · [Данные и совместимость](#совместимость-данных-в-текущем-движке) · [Генерация вне чата](#генерация-за-пределами-чата)

## Исполнение DAG

Снята прежняя цепочка компиляции и исполнения. Целевые реализации находятся в `runtime`. Ссылки на старые `GraphCompiler` и `NodeRunner` в комментариях прежних нод описывают историю до удаления.

**Целевой код**

- **L11** [`DAGExecutor.run_python_phase`](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L137) и [`DAGExecutor.run_llm_phase`](../../backend/app/application/engine/runtime/dag/dagExecutor.py#L123)
- **L10** [`ExecutionPlan`](../../backend/app/application/engine/runtime/dag/executionPlan.py#L34) и [`LLMGroup`](../../backend/app/application/engine/runtime/dag/executionPlan.py#L26)
- **L12** [`ExecutionState`](../../backend/app/application/engine/runtime/dag/executionState.py#L24) и [`DAGContext.publish`](../../backend/app/application/engine/runtime/dag/context/dagContext.py#L188)
- **L13** [`ExecutionTrace.from_outcome`](../../backend/app/application/engine/runtime/dag/executionTrace.py#L27)
- **L14** [`ExecutionLevelSnapshot`](../../backend/app/application/engine/runtime/dag/executionLevelSnapshot.py#L31)

**Что удалено**

| Позиции | Прежняя роль | Что проверено |
|---|---|---|
| **L09 и L10** | Компилятор и план с группами LLM | Удалены вместе с фабрикой `graph_compiler` |
| **L11 и L30** | Проход и управление чатом | [Маршруты чата](../../backend/tests/dag_typing/lifecycle/test_chat_routes.py) возвращают отказ без записи в историю |
| **L12–L14** | Состояние, журнал и снимок уровня | [События](../../backend/app/application/engine/diagnostics/executionEvents.py#L62) используют типы из `runtime/dag` |
| **L16** | Запуск Python-нод | Удалены фабрика `node_runner` и маршрут логирования старого исполнителя |

## Вход чата и сборка движка

Фабрики `EngineWiring.graph_compiler`, `EngineWiring.node_runner`, `EngineWiring.dag_executor`, `EngineWiring.llm_engine` и `SessionWiring.chat_service` удалены. В таблице оставлены существующие фабрики. [Проверки маршрутов](../../backend/tests/dag_typing/lifecycle/test_chat_routes.py) покрывают отказ отправки и продолжения с сохранением снимка, отмену, историю, pending и настройки.

[Тест в чистом процессе](../../backend/tests/dag_typing/registry/test_binding.py#L204) проверяет отсутствие пяти прежних фабрик DI.

**Целевой код**

- **L30** [`DAGEngine.run`](../../backend/app/application/engine/runtime/dagEngine.py#L56) и [`LifecycleBinding`](../../backend/app/application/engine/contracts/executionBindings.py#L73)

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| DI | [`EngineWiring.payload_builder`](../../backend/app/core/container/engine.py#L84) | [`llm_aggregate_executor`](../../backend/app/core/container/engine.py#L144) и [`repair_orchestrator`](../../backend/app/core/container/engine.py#L121) → [`LLMGroupPayloadBuilder`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L14). |
| DI | [`EngineWiring.node_validator`](../../backend/app/core/container/engine.py#L96) | [`llm_validator`](../../backend/app/core/container/engine.py#L102) → [`NodeValidator`](../../backend/app/application/engine/validation/nodeValidator.py#L10) с доступом к старому state. |
| DI | [`EngineWiring.llm_validator`](../../backend/app/core/container/engine.py#L102) | [`llm_aggregate_executor`](../../backend/app/core/container/engine.py#L144) и [`repair_orchestrator`](../../backend/app/core/container/engine.py#L121) → [`LLMValidator`](../../backend/app/application/engine/validation/llmValidator.py#L10). |
| DI | [`EngineWiring.repair_patch_applier`](../../backend/app/core/container/engine.py#L115) | [`RepairPatchApplier`](../../backend/app/application/engine/repair/repairPatchApplier.py#L2) для `pending_patches`. |
| DI | [`EngineWiring.repair_orchestrator`](../../backend/app/core/container/engine.py#L121) | [`llm_aggregate_executor`](../../backend/app/core/container/engine.py#L144) → [`RepairOrchestrator`](../../backend/app/application/engine/repair/repairOrchestrator.py#L24) с [`RepairBuilder`](../../backend/app/application/engine/repair/repairBuilder.py#L11) и [`DSLFailureProjector`](../../backend/app/application/engine/repair/dslFailureProjector.py#L9). |
| DI | [`EngineWiring.python_node_executor`](../../backend/app/core/container/engine.py#L138) | [`executors`](../../backend/app/core/container/engine.py#L157) → [`PythonNodeExecutor`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L12) для старых декораторов. |
| DI | [`EngineWiring.llm_aggregate_executor`](../../backend/app/core/container/engine.py#L144) | [`LLMAggregateExecutor`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L22) для старого формата группы. |
| DI | [`EngineWiring.executors`](../../backend/app/core/container/engine.py#L157) | Возвращает таблицу Python-исполнителей. Прежний потребитель `_build_context` удалён. |
| DI | [`EngineWiring.response_resolver`](../../backend/app/core/container/engine.py#L167) | [`ResponseResolver`](../../backend/app/application/engine/responseResolver.py#L23) с таблицей [`_OUTPUT_NODE`](../../backend/app/application/engine/responseResolver.py#L37). |

## Регистрация и компиляция

GEN снимает регистрацию через импорты при переходе на явный вызов `register_production_nodes` в `engine/registration/productionNodes.py`. Этот файл пока отсутствует. Импорт [Cache](../../backend/app/application/engine/nodes/cache/registration.py#L60) в чистом процессе уже загружает старый реестр через родительский пакет.

**Целевой код**

- **L01** [`NodeRegistration`](../../backend/app/application/engine/registration/nodeRegistration.py#L51)
- **L02** [`NodeRegistry.register_python`](../../backend/app/application/engine/registration/nodeRegistry.py#L40) и [`NodeRegistry.register_llm`](../../backend/app/application/engine/registration/nodeRegistry.py#L83)
- **L09** [`GraphCompiler.compile`](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L55)

**Удалено после проверки.** Вызовов `context_fields_union` и импортов псевдонима `register` не найдено. У всех 15 зарегистрированных нод `context_fields` был пуст. Поле удалено из `BaseNode`, двух LLM-деклараций и `NodeRegistration` вместе с копированием при [регистрации](../../backend/app/application/engine/nodes/nodeRegistry.py#L88). Потребители записи в старом компиляторе и исполнителе сняты. [Сборщик LLM](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L41) получает контекст по `node.deps`. [Фильтрация полей персонажей](../../docs/project_data_storage_tz.md#L266) остаётся отдельным требованием.

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| GEN | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L5) | Импорт пакета в [`core/container/engine.py`](../../backend/app/core/container/engine.py#L22) и при загрузке [`nodes.cache`](../../backend/app/application/engine/nodes/cache/registration.py#L60) запускает старые декораторы. |
| GEN | [`nodes/pojo/llm/__init__.py`](../../backend/app/application/engine/nodes/pojo/llm/__init__.py#L2) | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L5) → импорт [`IntentDetectionNode`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L15) и [`ContextSnapGathererNode`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/contextSnapGathererNode.py#L15) → [`register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L120). |
| L01 | [`NodeRegistration`](../../backend/app/application/engine/nodes/nodeRegistration.py#L13) | [NodeRegistry._register](../../backend/app/application/engine/nodes/nodeRegistry.py#L37) создаёт запись при импорте деклараций. |
| L02 | [`NodeRegistry`](../../backend/app/application/engine/nodes/nodeRegistry.py#L14) | Хранит старые регистрации. Прежние потребители L09 и L16 удалены. |
| L02 | [`NodeRegistry.__init__`](../../backend/app/application/engine/nodes/nodeRegistry.py#L17) | Экземпляр создаётся ниже при импорте модуля как [`NODE_REGISTRY`](../../backend/app/application/engine/nodes/nodeRegistry.py#L108). |
| L02 | [`NodeRegistry.register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L21) | Декоратор [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → регистрация класса ноды и её `executor_cls`. |
| L02 | [`NodeRegistry.register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L29) | Декоратор [`register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L120) передаёт класс декларации для [`LLMAggregateExecutor`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L22). |
| L02 | [`NodeRegistry._register`](../../backend/app/application/engine/nodes/nodeRegistry.py#L37) | Общий путь [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L21) и [`register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L29) до записи в `_nodes`. |
| L02 | [`NodeRegistry.get`](../../backend/app/application/engine/nodes/nodeRegistry.py#L97) | Прежний вызов из L16 снят. |
| L02 | [`NodeRegistry.all`](../../backend/app/application/engine/nodes/nodeRegistry.py#L103) | Проверка [исходного набора ID](../../backend/tests/dag_typing/registry/test_binding.py#L213) читает список регистраций. |
| L02 | [`NODE_REGISTRY`](../../backend/app/application/engine/nodes/nodeRegistry.py#L108) | Импорт [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L5) активирует декораторы, в том числе при загрузке новых семейств. |
| L02 | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) | Импорт Python-нод из [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L5) → декоратор → [`NODE_REGISTRY.register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L21). |
| L02 | [`register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L120) | Импорт [`nodes.pojo.llm`](../../backend/app/application/engine/nodes/pojo/llm/__init__.py#L2) → декоратор → [`NODE_REGISTRY.register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L29). |

## Базовые типы и исполнители

В старой цепочке Python-нода возвращает NodeResult. В целевой цепочке она возвращает собственный тип O, а движок хранит исход в NodeOutcome. Общие NodeKind, NodeCost и NodeStatus сохраняются.

**Целевой код**

- **L03** [`BaseNode.prepare_input`](../../backend/app/application/engine/nodeTypes/baseNode.py#L33)
- **L04** [`PythonNode.execute`](../../backend/app/application/engine/nodeTypes/pythonNode.py#L28)
- **L05** [`LLMNode`](../../backend/app/application/engine/nodeTypes/llmNode.py#L18)
- **L06** [`CompiledNode`](../../backend/app/application/engine/nodeTypes/compiledNode.py#L18)
  - Старый `nodes/pojo/compiledNode.py` удалён после снятия L09 и L10. [GraphCompiler](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L49) создаёт тип из `nodeTypes`, [ExecutionPlan](../../backend/app/application/engine/runtime/dag/executionPlan.py#L38) хранит его в `nodes`.
- **L07** результат O и [`NodeOutcome`](../../backend/app/application/engine/runtime/execution/nodeOutcome.py#L57)
- **L08** [`PythonNodeError`](../../backend/app/application/engine/runtime/execution/pythonNodeError.py#L10) и [`NodeContract`](../../backend/app/application/engine/contracts/nodeContract.py#L54)
- **L16** [`NodeRunner.run`](../../backend/app/application/engine/runtime/execution/nodeRunner.py#L135)
- **L15** [`PythonNodeExecutor.execute`](../../backend/app/application/engine/runtime/execution/pythonNodeExecutor.py#L12)
- **L17** [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/runtime/execution/llmAggregateExecutor.py#L53)

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| L03 | [`BaseNode`](../../backend/app/application/engine/nodes/pojo/baseNode.py#L14) | Базовый класс для [`PythonNode`](../../backend/app/application/engine/nodes/pojo/pythonNode.py#L13) и [`LLMNode`](../../backend/app/application/engine/nodes/pojo/llmNode.py#L12). |
| L04 | [`PythonNode`](../../backend/app/application/engine/nodes/pojo/pythonNode.py#L13) | [NodeRegistry._register](../../backend/app/application/engine/nodes/nodeRegistry.py#L37) проверяет тип старой Python-ноды. |
| L04 | [`PythonNode.execute`](../../backend/app/application/engine/nodes/pojo/pythonNode.py#L19) | **Заглушка.** [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) вызывает реализации нод. Прямых вызовов базового метода не найдено. |
| L05 | [`LLMNode`](../../backend/app/application/engine/nodes/pojo/llmNode.py#L12) | База двух деклараций LLM. Группировка в старом компиляторе удалена. |
| L07 | [`NodeResult`](../../backend/app/application/engine/nodes/pojo/nodeResult.py#L11) | Формат результата старых Python-нод. Разбор через L16 снят. |
| L08 | [`PythonNodeError`](../../backend/app/application/engine/nodeTypes/support/pythonNodeError.py#L14) | Тип ошибок из `nodes.pojo.python`. Прежняя проверка `possible_errors` снята с L16. |
| L15 | [`PythonNodeExecutor`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L12) | [`EngineWiring.executors`](../../backend/app/core/container/engine.py#L157) связывает `executor_cls` старых Python-нод с экземпляром. |
| L15 | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) | Вызывает `node.execute(state, context)`. Старый вызов из L16 удалён. Импорт `NodeResult` нужен только для проверки типов. |
| L17 | [`LLMAggregateExecutor`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L22) | [`EngineWiring.llm_aggregate_executor`](../../backend/app/core/container/engine.py#L144) → `DAGExecutor.execute` (удалён) для температурной группы. |
| L17 | [`LLMAggregateExecutor.__init__`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L35) | [`EngineWiring.llm_aggregate_executor`](../../backend/app/core/container/engine.py#L144) связывает router, DSL, проверку и repair. |
| L17 | [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) | `DAGExecutor.execute` (удалён) → `client.chat` → проверка группы → `node_results` и `pending_patches`. |
| L17 | [`LLMAggregateExecutor._validate_all`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L155) | [`execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) проверяет первичный ответ через [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18) перед возможным repair. |

## Сцена и выбор локации

GEN перерабатывает роль `check_scene`. Остальные старые реализации снимаются после подтверждения покрытия сценариев по [графу входа в мир](gen-dag-node-dependency.md#L75) и [прямому выбору через chat/stream](gen-dag-node-dependency.md#L539). Конкретные замены остаются OPEN.

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| GEN | [`SceneNotFoundError`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L21) | [`CheckSceneNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L78) при отсутствии сцены → переход к `SCENE_INIT`. |
| GEN | [`SceneLocationSelectPendingError`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L30) | [`CheckSceneNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L78) при `location_uid`=None → переход к `SCENE_START_LOCATION_SELECT`. |
| GEN | [`LocationNotFoundError`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L39) | [`CheckSceneNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L78) при отсутствии локации по UID. |
| GEN | [`CheckSceneNode`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L54) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `check_scene` перед LLM или проверкой ландшафта. В GEN роль требует переработки. |
| GEN | [`CheckSceneNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L78) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → `scene_repo.get` → gate либо запись сцены в `shared_context`. |
| GEN | [`_find_ancestor_at_depth`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L20) | [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L57) ищет регион домашней локации для списка вариантов. |
| GEN | [`NoLocationsAvailableError`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L34) | [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L57) при отсутствии вариантов старта. |
| GEN | [`SceneInitNode`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L44) | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L10) импортирует именно этот модуль для `scene_init` и `SCENE_INIT`. |
| GEN | [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L57) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → `scene_repo.upsert` черновика → `select_child` для [`ResponseResolver`](../../backend/app/application/engine/responseResolver.py#L23). |
| GEN | [`InvalidLocationError`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L23) | [`SceneLocationChildrenNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L112) при неизвестном UID или другом мире. |
| GEN | [`NoAvailableChildrenError`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L31) | [`SceneLocationChildrenNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L112) при отсутствии доступных дочерних локаций. |
| GEN | [`LocationNotAccessibleError`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L38) | [`SceneStartLocationSelectNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L208) отклоняет недоступную конечную локацию. |
| GEN | [`_resolve_type_display`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L50) | [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L57) и [`SceneLocationChildrenNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L112) заполняют `type_display` вариантов. |
| GEN | [`can_start`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L58) | [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L57) и [`SceneLocationChildrenNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L112) фильтруют варианты старта. |
| GEN | [`SceneLocationChildrenNode`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L90) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `scene_location_children` в начале `SCENE_START_LOCATION_SELECT`. |
| GEN | [`SceneLocationChildrenNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L112) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → чтение UID из `state.message` → данные для `scene_start_location_select`. |
| GEN | [`SceneStartLocationSelectNode`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L189) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `scene_start_location_select` после `scene_location_children`. |
| GEN | [`SceneStartLocationSelectNode.execute`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneLocationSelectNode.py#L208) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → `select_child` либо `scene_repo.upsert` и `scene_ready` для [`ResponseResolver`](../../backend/app/application/engine/responseResolver.py#L23). |

## Ландшафт, поселения и погода

GEN снимает реализации после согласования операций [Terrain](terrain-dag-transition.md), [Settlement](settlement-dag-transition.md) и [Climate](climate-dag-transition.md). Конкретные вызывающие ноды и контракты остаются OPEN. Обе регистрации климата без исполнения вынесены в последний раздел.

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| GEN | [`TerrainLocationMissingError`](../../backend/app/application/engine/nodes/pojo/python/terrain/checkTerrainNode.py#L17) | [`CheckTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/checkTerrainNode.py#L62) при отсутствии локации сцены. |
| GEN | [`TerrainLocationNoCoordinatesError`](../../backend/app/application/engine/nodes/pojo/python/terrain/checkTerrainNode.py#L25) | [`CheckTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/checkTerrainNode.py#L62) при неполных координатах. |
| GEN | [`CheckTerrainNode`](../../backend/app/application/engine/nodes/pojo/python/terrain/checkTerrainNode.py#L35) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `check_terrain` после `check_scene` в планах сцены и `LOCAL_SCENE_ANALYSIS`. |
| GEN | [`CheckTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/checkTerrainNode.py#L62) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → `has_cells_for_location` → результат для `eager_terrain` и `lazy_terrain`. |
| GEN | [`EagerTerrainEmptyError`](../../backend/app/application/engine/nodes/pojo/python/terrain/eagerTerrainNode.py#L17) | [`EagerTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/eagerTerrainNode.py#L50) при пустом чтении существующего ландшафта. |
| GEN | [`EagerTerrainNode`](../../backend/app/application/engine/nodes/pojo/python/terrain/eagerTerrainNode.py#L27) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `eager_terrain` на одном уровне с `lazy_terrain` после `check_terrain`. |
| GEN | [`EagerTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/eagerTerrainNode.py#L50) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → `get_by_location` при `has_terrain`, иначе результат с признаком skipped. |
| GEN | [`LazyTerrainWorldMissingError`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L20) | [`LazyTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L61) при отсутствии мира. |
| GEN | [`LazyTerrainGenerationError`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L28) | [`LazyTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L61) при пустом результате `generate_minimal`. |
| GEN | [`LazyTerrainNode`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L38) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `lazy_terrain` после `check_terrain`, до `terrain_context` и `lazy_settlement`. |
| GEN | [`LazyTerrainNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L61) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) при отсутствии ландшафта → `generate_minimal` → `insert_bulk_ignore`. |
| GEN | [`LazySettlementWorldMissingError`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L24) | [`LazySettlementNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L67) при отсутствии мира. |
| GEN | [`LazySettlementGenerationError`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L31) | [`LazySettlementNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L67) при отсутствии локации или сбое генерации. |
| GEN | [`LazySettlementNode`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L40) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `lazy_settlement` после `check_terrain` и `lazy_terrain`. |
| GEN | [`LazySettlementNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L67) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → проверка типа и `needs_geometry` → при необходимости `generate_map_cells` и запись. |
| GEN | [`TerrainContextNode`](../../backend/app/application/engine/nodes/pojo/python/terrain/terrainContextNode.py#L18) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `terrain_context` после `check_terrain`, `eager_terrain` и `lazy_terrain`. |
| GEN | [`TerrainContextNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/terrainContextNode.py#L41) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) → `shared_context`["terrain"] для `terrain_summary` и `resolve_weather`. |
| GEN | [`TerrainSummaryNode`](../../backend/app/application/engine/nodes/pojo/python/terrain/terrainSummaryNode.py#L26) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `terrain_summary` в планах сцены и `LOCAL_SCENE_ANALYSIS`. |
| GEN | [`TerrainSummaryNode.execute`](../../backend/app/application/engine/nodes/pojo/python/terrain/terrainSummaryNode.py#L51) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) читает `shared_context`["terrain"] после `terrain_context` и возвращает [`NodeResult`](../../backend/app/application/engine/nodes/pojo/nodeResult.py#L11). |
| GEN | [`ResolveWeatherNode`](../../backend/app/application/engine/nodes/pojo/python/climate/resolveWeatherNode.py#L24) | [`register_python`](../../backend/app/application/engine/nodes/nodeRegistry.py#L112) → `resolve_weather` для `SCENE_NARRATION`, `SCENE_COMBAT` и `LOCAL_SCENE_ANALYSIS`. |
| GEN | [`ResolveWeatherNode.execute`](../../backend/app/application/engine/nodes/pojo/python/climate/resolveWeatherNode.py#L43) | [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) после `terrain_context` → `resolve_weather` → `shared_context`["weather"]. |

## LLM-ноды и их контракты

Обе декларации входят в одну группу INTENT_DETECTION. GEN и [владельцы LLM-ролей](llm-roles-design.md) определяют новое покрытие. После перехода снять старые привязки. Перед удалением контрактов и валидаторов повторно проверить использование. Конкретные замены остаются OPEN.

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| GEN | [`ContextSnapGathererNode`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/contextSnapGathererNode.py#L15) | [`register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L120) → `INTENT_DETECTION` после `check_scene` → [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) вместе с `intent_detection`. |
| GEN | [`IntentDetectionNode`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L15) | [`register_llm`](../../backend/app/application/engine/nodes/nodeRegistry.py#L120) → `INTENT_DETECTION` после `context_snap_gatherer` → `LLMExecutionEngine._apply_task_transition` (удалён). |
| GEN | [`ActorSnapshot`](../../backend/app/application/contracts/contracts.py#L8) | [`ContextSnapContract.actors`](../../backend/app/application/contracts/contracts.py#L15) → схема и проверка ответа `context_snap_gatherer`. |
| GEN | [`ContextSnapContract`](../../backend/app/application/contracts/contracts.py#L15) | [`ContextSnapGathererNode.contract_json`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/contextSnapGathererNode.py#L20) → [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) и [`ContractValidator.validate`](../../backend/app/application/engine/validation/contractValidator.py#L15). |
| GEN | [`IntentDetectionContract`](../../backend/app/application/contracts/contracts.py#L24) | [`IntentDetectionNode.contract_json`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L20) → [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) и [`ContractValidator.validate`](../../backend/app/application/engine/validation/contractValidator.py#L15). |
| GEN | [`ContextSnapGathererValidator`](../../backend/app/application/engine/validation/validators/contextSnapGathererValidator.py#L7) | [`ContextSnapGathererNode.validator`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/contextSnapGathererNode.py#L19) → [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18) → [`NodeValidator.validate`](../../backend/app/application/engine/validation/nodeValidator.py#L13). |
| GEN | [`ContextSnapGathererValidator.validate`](../../backend/app/application/engine/validation/validators/contextSnapGathererValidator.py#L10) | [`NodeValidator.validate`](../../backend/app/application/engine/validation/nodeValidator.py#L13) проверяет поля контекста при первом ответе и при repair. |
| GEN | [`IntentDetectionValidator`](../../backend/app/application/engine/validation/validators/intentDetectionValidator.py#L10) | [`IntentDetectionNode.validator`](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L19) → [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18) → [`NodeValidator.validate`](../../backend/app/application/engine/validation/nodeValidator.py#L13). |
| GEN | [`IntentDetectionValidator.validate`](../../backend/app/application/engine/validation/validators/intentDetectionValidator.py#L13) | [`NodeValidator.validate`](../../backend/app/application/engine/validation/nodeValidator.py#L13) проверяет intents при первом ответе и при repair. |

## Построение и проверка запросов

Общий DSL, статусы валидации и типы ошибок нод остаются вне перечня B2. Целевые проверки описаны в [ТЗ §§8.3–8.5](../../docs/tz_engine_node_context.md#L259).

**Целевой код**

- **L22** [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/runtime/prompt/llmGroupPayloadBuilder.py#L42)
- **L23** [`NodeSection`](../../backend/app/application/engine/runtime/prompt/pojo/nodeSection.py#L15)
- **L24** [`LLMPayload.to_dict`](../../backend/app/application/engine/runtime/prompt/pojo/llmPayload.py#L47)
- **L18** [`ContractValidator.validate`](../../backend/app/application/engine/runtime/validation/contractValidator.py#L75)
- **L19** [`NodeValidator.validate`](../../backend/app/application/engine/runtime/validation/nodeValidator.py#L13)
- **L20** [`LLMValidator.validate`](../../backend/app/application/engine/runtime/validation/llmValidator.py#L21)
- **L21** [`NodeValidationContext`](../../backend/app/application/engine/runtime/validation/nodeValidationContext.py#L15)

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| L22 | [`LLMGroupPayloadBuilder`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L14) | [`EngineWiring.payload_builder`](../../backend/app/core/container/engine.py#L84) → [`LLMAggregateExecutor`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L22) и [`RepairBuilder`](../../backend/app/application/engine/repair/repairBuilder.py#L11). |
| L22 | [`LLMGroupPayloadBuilder.__init__`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L17) | [`EngineWiring.payload_builder`](../../backend/app/core/container/engine.py#L84) передаёт DSLResolver. |
| L22 | [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) | [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) и [`RepairBuilder.build`](../../backend/app/application/engine/repair/repairBuilder.py#L19) запрашивают [`LLMPayload`](../../backend/app/application/engine/prompt/pojo/llmPayload.py#L12). |
| L22 | [`LLMGroupPayloadBuilder._collect_deps`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L41) | [`build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) собирает `context_data` для [`NodeSection`](../../backend/app/application/engine/prompt/pojo/nodeSection.py#L10) из результатов зависимостей. |
| L23 | [`NodeSection`](../../backend/app/application/engine/prompt/pojo/nodeSection.py#L10) | [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) → [`LLMPayload.sections`](../../backend/app/application/engine/prompt/pojo/llmPayload.py#L12) для запроса группы. |
| L24 | [`LLMPayload`](../../backend/app/application/engine/prompt/pojo/llmPayload.py#L12) | [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) → [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) и [`RepairBuilder.build`](../../backend/app/application/engine/repair/repairBuilder.py#L19). |
| L24 | [`LLMPayload.to_dict`](../../backend/app/application/engine/prompt/pojo/llmPayload.py#L20) | [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) без системной роли и [`LLMRepairPayload.to_dict`](../../backend/app/application/engine/prompt/pojo/llmRepairPayload.py#L19) вне ECONOMY. |
| L24 | [`LLMPayload.to_user_dict`](../../backend/app/application/engine/prompt/pojo/llmPayload.py#L32) | [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) отделяет `global_dsl` для провайдеров с системной ролью. |
| L18 | [`ContractValidator`](../../backend/app/application/engine/validation/contractValidator.py#L12) | [`EngineWiring.llm_validator`](../../backend/app/core/container/engine.py#L102) передаёт этот экземпляр в [`LLMValidator`](../../backend/app/application/engine/validation/llmValidator.py#L10). |
| L18 | [`ContractValidator.validate`](../../backend/app/application/engine/validation/contractValidator.py#L15) | [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18) вызывает `contract.model_validate` при наличии `contract_json`. |
| L19 | [`NodeValidator`](../../backend/app/application/engine/validation/nodeValidator.py#L10) | [`EngineWiring.node_validator`](../../backend/app/core/container/engine.py#L96) → [`LLMValidator`](../../backend/app/application/engine/validation/llmValidator.py#L10). |
| L19 | [`NodeValidator.validate`](../../backend/app/application/engine/validation/nodeValidator.py#L13) | [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18) → `ctx.node.validator`().validate при заданном валидаторе. |
| L20 | [`LLMValidator`](../../backend/app/application/engine/validation/llmValidator.py#L10) | [`EngineWiring.llm_validator`](../../backend/app/core/container/engine.py#L102) → [`LLMAggregateExecutor`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L22) и [`RepairOrchestrator`](../../backend/app/application/engine/repair/repairOrchestrator.py#L24). |
| L20 | [`LLMValidator.__init__`](../../backend/app/application/engine/validation/llmValidator.py#L13) | [`EngineWiring.llm_validator`](../../backend/app/core/container/engine.py#L102) передаёт [`ContractValidator`](../../backend/app/application/engine/validation/contractValidator.py#L12) и [`NodeValidator`](../../backend/app/application/engine/validation/nodeValidator.py#L10). |
| L20 | [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18) | [`LLMAggregateExecutor._validate_all`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L155) и [`RepairOrchestrator._validate_failed`](../../backend/app/application/engine/repair/repairOrchestrator.py#L175) проверяют ответ ноды. |
| L21 | [`NodeValidationContext`](../../backend/app/application/engine/validation/nodeValidationContext.py#L11) | Контекст создают [`LLMAggregateExecutor._validate_all`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L155) и [`RepairOrchestrator._validate_failed`](../../backend/app/application/engine/repair/repairOrchestrator.py#L175). |

## Исправление ответа и публикация

Старый RepairPatchApplier повторяет запись результатов в память после проходов. Удаление этой записи относится к GEN. За [публикацию результатов](../../backend/app/application/engine/runtime/dag/levelPublication.py#L26) в новом движке отвечает runtime. Конкретные эффекты ещё требуют привязки. World Snapshot решает отдельную задачу.

**Целевой код**

- **L28** [`RepairOrchestrator.repair`](../../backend/app/application/engine/runtime/repair/repairOrchestrator.py#L30)
- **L27** [`RepairBuilder.build`](../../backend/app/application/engine/runtime/repair/repairBuilder.py#L19)
- **L26** [`DSLFailureProjector.project`](../../backend/app/application/engine/runtime/repair/dslFailureProjector.py#L21)
- **L29** [`NodeFailureContext`](../../backend/app/application/engine/runtime/repair/pojo/nodeFailureContext.py#L19)
- **L25** [`LLMRepairPayload.to_dict`](../../backend/app/application/engine/runtime/prompt/pojo/llmRepairPayload.py#L44)

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| L28 | [`RepairOrchestrator`](../../backend/app/application/engine/repair/repairOrchestrator.py#L24) | [`EngineWiring.repair_orchestrator`](../../backend/app/core/container/engine.py#L121) → [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44). |
| L28 | [`RepairOrchestrator.__init__`](../../backend/app/application/engine/repair/repairOrchestrator.py#L38) | [`EngineWiring.repair_orchestrator`](../../backend/app/core/container/engine.py#L121) связывает DSLResolver, [`RepairBuilder`](../../backend/app/application/engine/repair/repairBuilder.py#L11) и [`LLMValidator`](../../backend/app/application/engine/validation/llmValidator.py#L10). |
| L28 | [`RepairOrchestrator.repair`](../../backend/app/application/engine/repair/repairOrchestrator.py#L44) | [`LLMAggregateExecutor.execute`](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L44) вызывает для неуспешных нод после `_validate_all`. |
| L28 | [`RepairOrchestrator._validate_failed`](../../backend/app/application/engine/repair/repairOrchestrator.py#L175) | [`repair`](../../backend/app/application/engine/repair/repairOrchestrator.py#L44) повторно проверяет ответы через [`LLMValidator.validate`](../../backend/app/application/engine/validation/llmValidator.py#L18). |
| L28 | [`RepairOrchestrator._get_last_validation`](../../backend/app/application/engine/repair/repairOrchestrator.py#L226) | [`repair`](../../backend/app/application/engine/repair/repairOrchestrator.py#L44) запрашивает последнюю проверку ноды для [`DSLResolver.resolve_patches`](../../backend/app/application/engine/prompt/dslResolver.py#L30). |
| L27 | [`RepairBuilder`](../../backend/app/application/engine/repair/repairBuilder.py#L11) | [`EngineWiring.repair_orchestrator`](../../backend/app/core/container/engine.py#L121) → сборка повторного запроса. |
| L27 | [`RepairBuilder.__init__`](../../backend/app/application/engine/repair/repairBuilder.py#L14) | [`EngineWiring.repair_orchestrator`](../../backend/app/core/container/engine.py#L121) передаёт построитель группы и [`DSLFailureProjector`](../../backend/app/application/engine/repair/dslFailureProjector.py#L9). |
| L27 | [`RepairBuilder.build`](../../backend/app/application/engine/repair/repairBuilder.py#L19) | [`RepairOrchestrator.repair`](../../backend/app/application/engine/repair/repairOrchestrator.py#L44) → [`LLMGroupPayloadBuilder.build`](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L21) и [`DSLFailureProjector.project`](../../backend/app/application/engine/repair/dslFailureProjector.py#L12). |
| L26 | [`DSLFailureProjector`](../../backend/app/application/engine/repair/dslFailureProjector.py#L9) | [`EngineWiring.repair_orchestrator`](../../backend/app/core/container/engine.py#L121) передаёт проектор в [`RepairBuilder`](../../backend/app/application/engine/repair/repairBuilder.py#L11). |
| L26 | [`DSLFailureProjector.project`](../../backend/app/application/engine/repair/dslFailureProjector.py#L12) | [`RepairBuilder.build`](../../backend/app/application/engine/repair/repairBuilder.py#L19) запрашивает [`NodeFailureContext`](../../backend/app/application/engine/repair/pojo/nodeFailureContext.py#L10) для неуспешных нод. |
| L26 | [`DSLFailureProjector._get_error_codes`](../../backend/app/application/engine/repair/dslFailureProjector.py#L24) | [`project`](../../backend/app/application/engine/repair/dslFailureProjector.py#L12) извлекает коды ошибок для [`NodeFailureContext.error_codes`](../../backend/app/application/engine/repair/pojo/nodeFailureContext.py#L10). |
| L29 | [`NodeFailureContext`](../../backend/app/application/engine/repair/pojo/nodeFailureContext.py#L10) | [`DSLFailureProjector.project`](../../backend/app/application/engine/repair/dslFailureProjector.py#L12) → [`RepairBuilder.build`](../../backend/app/application/engine/repair/repairBuilder.py#L19) → [`LLMRepairPayload.to_dict`](../../backend/app/application/engine/prompt/pojo/llmRepairPayload.py#L19). |
| L25 | [`LLMRepairPayload`](../../backend/app/application/engine/prompt/pojo/llmRepairPayload.py#L14) | [`RepairBuilder.build`](../../backend/app/application/engine/repair/repairBuilder.py#L19) → [`RepairOrchestrator.repair`](../../backend/app/application/engine/repair/repairOrchestrator.py#L44). |
| L25 | [`LLMRepairPayload.to_dict`](../../backend/app/application/engine/prompt/pojo/llmRepairPayload.py#L19) | [`RepairOrchestrator.repair`](../../backend/app/application/engine/repair/repairOrchestrator.py#L44) сериализует повторный запрос с учётом `RepairMode`. |
| GEN | [`RepairPatchApplier`](../../backend/app/application/engine/repair/repairPatchApplier.py#L2) | [`EngineWiring.repair_patch_applier`](../../backend/app/core/container/engine.py#L115) → `LLMExecutionEngine.run` (удалён) после проходов. |
| GEN | [`RepairPatchApplier.apply`](../../backend/app/application/engine/repair/repairPatchApplier.py#L12) | `LLMExecutionEngine.run` (удалён) перед [`ResponseResolver.resolve`](../../backend/app/application/engine/responseResolver.py#L48) передаёт накопленные `pending_patches`. |
| GEN | [`RepairPatchApplier._apply_patch`](../../backend/app/application/engine/repair/repairPatchApplier.py#L33) | [`apply`](../../backend/app/application/engine/repair/repairPatchApplier.py#L12) повторно записывает результат LLM в `state.node_results`. |

## Ответ, ошибки и продолжение сессии

Старый механизм сохранения снимков при отмене не вызывается. [Удаление сессии](../../backend/app/api/routes/sessions.py#L49) по-прежнему очищает запись в памяти. Данные pending сохранены.

**Целевой код**

- **L31** [`ResponseResolver.resolve`](../../backend/app/application/engine/runtime/responseResolver.py#L24) и [`ResponseBinding.resolve`](../../backend/app/application/engine/contracts/executionBindings.py#L47)
- **L32** [`SessionSnapshot`](../../backend/app/application/cancellation/typed/sessionSnapshot.py#L23)
- **L33** [`SnapshotStore.load`](../../backend/app/application/cancellation/typed/snapshotStore.py#L29)

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| L31 | [`ResolveResult`](../../backend/app/application/engine/responseResolver.py#L16) | [`ResponseResolver.resolve`](../../backend/app/application/engine/responseResolver.py#L48) → `LLMExecutionEngine.run` (удалён) читает ok, data и error. |
| L31 | [`ResponseResolver`](../../backend/app/application/engine/responseResolver.py#L23) | [`EngineWiring.response_resolver`](../../backend/app/core/container/engine.py#L167) → `LLMExecutionEngine` (удалён) после последнего прохода. |
| L31 | [`ResponseResolver.resolve`](../../backend/app/application/engine/responseResolver.py#L48) | `LLMExecutionEngine.run` (удалён) → [`RepairPatchApplier.apply`](../../backend/app/application/engine/repair/repairPatchApplier.py#L12) → выбор выхода по [`_OUTPUT_NODE`](../../backend/app/application/engine/responseResolver.py#L37). |
| API | [`UserInputError`](../../backend/app/application/engine/errors.py#L3) | Оставшийся вызов в [RepairOrchestrator](../../backend/app/application/engine/repair/repairOrchestrator.py#L175). Текущий чат не запускает repair. |
| API | [`UserInputError.__init__`](../../backend/app/application/engine/errors.py#L5) | [`RepairOrchestrator._validate_failed`](../../backend/app/application/engine/repair/repairOrchestrator.py#L175) передаёт сообщение при `ValidationStatus.USER_ERROR`. |
| L32 | [`SessionSnapshot`](../../backend/app/application/cancellation/sessionSnapshot.py#L10) | Тип для `SnapshotStore`. Чат больше не восстанавливает его из pending. |
| L33 | [`SnapshotStore`](../../backend/app/application/cancellation/snapshotStore.py#L9) | Хранилище остаётся доступным для очистки при удалении сессии. |
| L33 | [`SnapshotStore.__init__`](../../backend/app/application/cancellation/snapshotStore.py#L12) | Создание [`snapshot_store`](../../backend/app/application/cancellation/snapshotStore.py#L29) при импорте модуля. |
| L33 | [`SnapshotStore.save`](../../backend/app/application/cancellation/snapshotStore.py#L16) | Вызов при отмене удалён вместе с L30. |
| L33 | [`SnapshotStore.load`](../../backend/app/application/cancellation/snapshotStore.py#L20) | Потребители `ChatService` и прежний обработчик resume сняты. |
| L33 | [`SnapshotStore.delete`](../../backend/app/application/cancellation/snapshotStore.py#L24) | [delete_session](../../backend/app/api/routes/sessions.py#L49) удаляет снимок по session_id. Отправка сообщения его не очищает. |
| L33 | [`snapshot_store`](../../backend/app/application/cancellation/snapshotStore.py#L29) | Используется при [удалении сессии](../../backend/app/api/routes/sessions.py#L49). |

## Вне планов или без найденных вызовов

Для первых двух нод реестр создаёт записи, но удалённый компилятор отсеивал их по [списку задач](../../backend/app/application/engine/rules/taskRuleHandler.py#L5). Следующие три модуля не дают нод рабочему графу. Снятие этих пяти модулей относится к GEN.

| Группа | Определение в старом пути | Кто использует и при каких условиях |
|---|---|---|
| GEN | [`GenerateClimateEmptyMapError`](../../backend/app/application/engine/nodes/pojo/python/climate/generateClimateNode.py#L21) | [`GenerateClimateNode.execute`](../../backend/app/application/engine/nodes/pojo/python/climate/generateClimateNode.py#L46) предусматривает отказ при пустой карте. Нода вне планов. |
| GEN | [`GenerateClimateNode`](../../backend/app/application/engine/nodes/pojo/python/climate/generateClimateNode.py#L31) | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L18) регистрирует `generate_climate`. Пустой `supported_tasks` исключает её из планов чата. |
| GEN | [`GenerateClimateNode.execute`](../../backend/app/application/engine/nodes/pojo/python/climate/generateClimateNode.py#L46) | Регистрация сохранена. Вызовов не найдено. До удаления L09 нода отсеивалась по пустому `supported_tasks`. |
| GEN | [`RecalculateClimateNode`](../../backend/app/application/engine/nodes/pojo/python/climate/recalculateClimateNode.py#L23) | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L19) регистрирует `recalculate_climate`. Пустой `supported_tasks` исключает её из планов чата. |
| GEN | [`RecalculateClimateNode.execute`](../../backend/app/application/engine/nodes/pojo/python/climate/recalculateClimateNode.py#L38) | Регистрация сохранена. Вызовов не найдено. До удаления L09 нода отсеивалась по пустому `supported_tasks`. |
| GEN | [`prepare_analysis_context`](../../backend/app/application/engine/nodes/pojo/python/prepareAnalysisContextNode.py#L7) | Ссылка только в [`PrepareAnalysisContextNode.handler`](../../backend/app/application/engine/nodes/pojo/python/prepareAnalysisContextNode.py#L16). Вызовов обработчика не найдено. |
| GEN | [`PrepareAnalysisContextNode`](../../backend/app/application/engine/nodes/pojo/python/prepareAnalysisContextNode.py#L16) | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L8) импортирует модуль, но `prepare_context` не зарегистрирован в [`NODE_REGISTRY`](../../backend/app/application/engine/nodes/nodeRegistry.py#L108). |
| GEN | [`PythonNode`](../../backend/app/application/engine/nodes/pojo/python/pythonFilterNode.py#L10) | База только для [`PythonFilterNode`](../../backend/app/application/engine/nodes/pojo/python/pythonFilterNode.py#L18). [`NodeRegistry._register`](../../backend/app/application/engine/nodes/nodeRegistry.py#L37) проверяет тип из [`pojo/pythonNode.py`](../../backend/app/application/engine/nodes/pojo/pythonNode.py#L13). |
| GEN | [`PythonFilterNode`](../../backend/app/application/engine/nodes/pojo/python/pythonFilterNode.py#L18) | Декоратор есть, но [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L5) не импортирует этот модуль. В реестре чата `python_filter_node` нет. |
| Дубль | [`_find_ancestor_at_depth`](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L20) | Вызывает только локальный [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L57) в дубле. |
| Дубль | [`NoLocationsAvailableError`](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L34) | Использует только локальный [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L57) в дубле. |
| Дубль | [`SceneInitNode`](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L44) | [`nodes/__init__.py`](../../backend/app/application/engine/nodes/__init__.py#L10) загружает другую версию из [`scene/sceneInitNode.py`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L44). |
| Дубль | [`SceneInitNode.execute`](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L57) | Вызовов этой версии не найдено. [`PythonNodeExecutor.execute`](../../backend/app/application/engine/execution/pythonNodeExecutor.py#L15) вызывает реализацию из [`scene/sceneInitNode.py`](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L44). |

**M29 удалён.** Вызовов `NodeRuntimeState.__init__` не найдено. Старое состояние L12 также удалено. [Типизированный ExecutionState](../../backend/app/application/engine/runtime/dag/executionState.py#L30) инициализирует статусы через общий `NodeStatus.IDLE`. [Тест](../../backend/tests/dag_typing/registry/test_metadata.py#L210) проверяет тождество значения enum вместо чтения исходника удалённого `engine/nodes/nodeRuntimeState.py`.

## Проверка охвата

Рабочее дерево поверх `3982274f` с локальными изменениями. Граница первых таблиц — пометки `# LEGACY [` в Python-коде backend/app для старого Engine DAG и его потребителей. Для каждой метки проверено следующее определение, присваивание или импорт через AST. Для L01–L33 сверены обе стороны перехода. Общие классы и новые семейства нод не помечены целиком из-за того, что их импорт загружает старый реестр.

- Сверка меток из корня репозитория — `rg -n '^\s*# LEGACY \[' backend/app -g '*.py'`. При изменении кода перепроверить номера строк и вызывающие методы.
- В чистом процессе при импорте Cache в sys.modules появился старый nodeRegistry. До удаления L09 проверка компиляции с отдельным ExecutionState для каждого [TaskType](../../backend/app/application/engine/taskType.py#L4) показала 15 регистраций, 13 разных ID в планах, 8 непустых и 21 пустой план. Наличие в плане не доказывает запуск ноды в конкретном запросе.
- Для пяти отсутствующих выходов — `scene_narration`, `scene_combat`, `scene_change_location`, `local_scene_analysis`, `local_region_analysis` — требуется решение по сценариям GEN. Старые имена выходов не задают состав нового графа.
- Для основного перечня проверены исходники, импорт и компиляция планов. Сервер, реальные запросы LLM и операции с пользовательскими данными не запускались. [Порядок отключения и проверки](dag-legacy-removal.md#L125) ведётся в плане удаления.

## Зависимости за пределами меток

**Границы проверки.** Вызовы LLM, результаты компиляции и ошибки repair ниже воспроизводились до удаления L11 и L30. Оставшиеся модули можно вызывать изолированно. Маршруты генерации через другие HTTP-входы и скрипты имеют собственных потребителей.

### Чат и контракты LLM

| Где проходит зависимость | Что подтверждено | Что учитывать при отключении |
|---|---|---|
| [LLMTaskType и IntentItem.task_type](../../backend/app/application/contracts/intentItem.py#L7) → [IntentDetectionContract.intents](../../backend/app/application/contracts/contracts.py#L25) → [IntentDetectionNode.contract_json](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L20) | Enum собирается из нетехнических TaskType. Этот вложенный контракт остался вне 49 файлов. [LLMGroupPayloadBuilder.build](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L27) запрашивает схему, [ContractValidator.validate](../../backend/app/application/engine/validation/contractValidator.py#L15) проверяет ответ. | GEN должен учесть оба символа при замене intent. Общий [TaskType](../../backend/app/application/engine/taskType.py#L4) сохраняется. |
| [DSL intent_detection](../../backend/app/dsl/intent_detection/intent_detection.txt#L4) ← [context_snap_gatherer](../../backend/app/dsl/context_snap_gatherer/context_snap_gatherer.txt) | Обе ноды имеют температуру 0.2. В прежнем плане было два уровня одной группы. [LLMAggregateExecutor.execute](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L46) собирает их в один запрос. [Сборщик зависимостей](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L41) читает только имеющиеся node_results. На первом проходе отдельного готового результата соседней ноды ещё нет. | В [новом GraphCompiler](../../backend/app/application/engine/runtime/graphs/graphCompiler.py#L137) запрещено чтение Output производителя в той же LLM-группе. Этот запрет касается чтения, сама запись в deps не доказывает его. Не переносить старую схему механически. |
| [ValidationResult.reason](../../backend/app/application/engine/validation/validationStatus.py#L34) | Свойство совместимости берёт только первый код. Оба чтения в старом исполнителе сняты с L16. В типизированном исполнении обращений к этому свойству не найдено. | Проверять отдельно от всего ValidationResult. [Новый валидатор](../../backend/app/application/engine/runtime/validation/llmValidator.py#L21) пользуется общим типом. |
| Удалены `llm/response/responseParser.py` (`ResponseParser.parse`) и `llm.models.LLMResponse` | Парсер не имел вызывающих, модель использовал только парсер. JSON разбирают [исполнитель чата](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L104) и [типизированный исполнитель](../../backend/app/application/engine/runtime/execution/llmAggregateExecutor.py#L93). | [ChatMessage и normalize_messages](../../backend/app/application/llm/models.py#L6) нужны [runtime](../../backend/app/application/engine/runtime/execution/llm/llmRequest.py#L9) и [клиентам](../../backend/app/application/llm/clients/qwenClient.py#L7). [ValidationError и ValidationResult](../../backend/app/application/llm/models.py#L23) не имеют найденных внешних импортов, сохранены отдельно по [E06](error-contracts-1.md#L872). |

### Отсутствующие файлы исправления LLM

[Декларация контекста](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/contextSnapGathererNode.py#L29) и [декларация intent](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L30) содержат семь ключей. Найден один файл. Путь вызова — [сохранение кодов ошибки](../../backend/app/application/engine/execution/llmAggregateExecutor.py#L120) → [RepairOrchestrator.repair](../../backend/app/application/engine/repair/repairOrchestrator.py#L80) → [DSLResolver.resolve_patches](../../backend/app/application/engine/prompt/dslResolver.py#L30) → [RepairBuilder.build](../../backend/app/application/engine/repair/repairBuilder.py#L19) → [DSLResolver.resolve](../../backend/app/application/engine/prompt/dslResolver.py#L49) → [DSLRegistry.get](../../backend/app/application/engine/prompt/dslRegistry.py#L9).

| Проверка | Файл относительно backend/app/dsl | Наблюдение |
|---|---|---|
| Пустая строка location | `context_snap_gatherer/repair_location.txt` | missing_location → FileNotFoundError |
| Пустая строка situation | `context_snap_gatherer/repair_situation.txt` | missing_situation → FileNotFoundError |
| Пустая строка player_state | `context_snap_gatherer/repair_player_state.txt` | missing_player_state → FileNotFoundError |
| Пустой список intents | `intent_detection/repair_missing_intent.txt` | missing_intent → FileNotFoundError |
| Строка вместо списка actors | `context_snap_gatherer/repair_actors.txt` | Файл отсутствует. Проверка схемы вернула schema_mismatch до invalid_actors. Обращения к файлу в этой проверке не было. |
| tone_violation | `intent_detection/repair_tone.txt` | Файл отсутствует. Источник кода ошибки в проверенных валидаторах не найден. |
| confidence = 0.1 | [intent_detection/repair_confidence.txt](../../backend/app/dsl/intent_detection/repair_confidence.txt) | low_confidence → файл прочитан, выполнен второй вызов клиента. |

Проверка использовала старые GraphCompiler, LLMAggregateExecutor, валидаторы, сборщики и реальные файлы DSL. Для INTENT_DETECTION задан результат check_scene, одна попытка исправления и подставной клиент, повторяющий один и тот же JSON. Валидный контроль прошёл за один вызов. В четырёх случаях FileNotFoundError возник до повторного вызова. Отсутствующее поле situation, в отличие от пустой строки, дало schema_mismatch. При неизменном ошибочном ответе повтор исчерпал лимит. Реальный провайдер не вызывался. Содержание отсутствующих файлов и правила обработки ошибок остаются у владельцев [GEN C1–C6](gen-dag-1-post-geo-ws.md#L191). Шаблон [llm_group.txt](../../backend/app/dsl/llm_group.txt) используют оба сборщика запросов — [старый](../../backend/app/application/engine/prompt/llmGroupPayloadBuilder.py#L10) и [типизированный](../../backend/app/application/engine/runtime/prompt/llmGroupPayloadBuilder.py#L15).

### Маршруты за пределами Engine

| Граница | Проверенный путь | Решение при переходе |
|---|---|---|
| Продолжение сессии | [chat_stream](../../backend/app/api/routes/chat.py#L118) при `resume` отдаёт одно событие ошибки. Нет чтения, удаления и перезаписи снимка. | Сохранённые [pending](../../backend/app/api/routes/chat.py#L94) доступны для чтения. |
| Отмена | [cancel_stream](../../backend/app/api/routes/chat.py#L105) вызывает [CancellationRegistry.cancel](../../backend/app/application/cancellation/cancellationRegistry.py#L12). Новые запросы чата не регистрируют токен. | Реестр привязан к чату. Тип токена также принимает [RequestPlanWait](../../backend/app/application/cancellation/requestPlanWait.py#L12). В [bake_world_pack](../../backend/app/api/routes/map.py#L175) передаётся unbounded с token=None. Это не подтверждает передачу токена из чата в bake. |
| Клиент и SSE | [useChatStream.runStream](../../frontend/src/features/send-message/model/useChatStream.ts#L95) → [выбор адаптера](../../frontend/src/shared/api/client.ts#L5) → [legacyApi.streamMessage](../../frontend/src/shared/api/legacy/adapter.ts#L107) → [streamChat](../../frontend/src/shared/api/legacy/chatApi.ts#L7). На обратном пути [decodeLegacyEvent](../../frontend/src/shared/api/legacy/adapter.ts#L27) и [normalizeResponse](../../frontend/src/shared/api/legacy/adapter.ts#L8) разбирают node_status, thinking, select_child и scene_ready. | Проверить промежуточный выбор, результат, ошибку и отмену. В чате сейчас отправляется только `error`. ThinkingEvent также отправляют [Qwen](../../backend/app/application/llm/clients/qwenClient.py#L122) и [Anthropic](../../backend/app/application/llm/clients/anthropicClient.py#L98). Не снимать весь eventBus по одному потребителю. |
| Строковые имена модулей | [LogConsumer](../../backend/app/core/logging/contracts.py#L44) → [таблица маршрутов](../../backend/app/core/logging/routes.py#L48) → [route_for](../../backend/app/core/logging/routes.py#L221). Найдено 16 точных совпадений со старыми модулями, включая обе версии SceneInitNode. | При снятии каждого модуля проверять и имя, и маршрут. Строка логгера сама по себе не доказывает вызов. |

### Генерация за пределами чата

В четырёх файлах Pack найдены **шесть явных меток LEGACY REMOVE(GEN-DAG-1)**. Область удаления — конкретные вызовы внутри методов. Их нельзя считать закрытыми после удаления engine/dag. Порядок перехода определяют [GEN](gen-dag-1-post-geo-ws.md#L22), [Planning](planning-dag-transition.md#L19) и [Regions](regions-dag-transition.md). Ниже показаны фактические маршруты.

| Вход | Цепочка до зависимого вызова | Что должно сохраниться |
|---|---|---|
| Прогресс загрузки, 1 метка | [get_loading_progress](../../backend/app/api/routes/map.py#L57) и [ответ bake_world_pack](../../backend/app/api/routes/map.py#L183) → [PackLoadingProgressFacade.get_loading_progress](../../backend/app/application/worldData/pack/read/packLoadingProgressFacade.py#L127) → [SurfacePlanningEntry.probe_extent](../../backend/app/application/worldData/planning/composition/surfacePlanningEntry.py#L53) | При переданных locations и наличии тайлов классификатору нужен статус покрытия. Аналогичный запрос есть в [list_bootstrap_tiles](../../backend/app/api/routes/map.py#L82) → [plan_bootstrap_tiles](../../backend/app/application/worldData/materialize/surface/worldSurfaceMaterializationOrchestrator.py#L183). |
| Контур wilderness, 2 метки | [get_wilderness_region_outline](../../backend/app/api/routes/map.py#L750) → [WildernessRegionReadService.outline](../../backend/app/application/worldData/pack/read/wildernessRegionReadService.py#L45) → [require_plan_inputs](../../backend/app/application/worldData/planning/composition/surfacePlanningEntry.py#L86) и [load_region_state_snapshot](../../backend/app/application/worldData/regions/regionStateSnapshot.py#L11) | Для отрисовки нужны входы Planning и соответствующий снимок Regions. Проверка существования региона предшествует вычислениям. |
| Light и full, 2 метки | [bake_world_pack](../../backend/app/api/routes/map.py#L165) → [WorldSurfaceMaterializationOrchestrator.bake_pack](../../backend/app/application/worldData/materialize/surface/worldSurfaceMaterializationOrchestrator.py#L85) → [light](../../backend/app/application/worldData/materialize/surface/worldSurfaceMaterializationOrchestrator.py#L211) или [full](../../backend/app/application/worldData/materialize/surface/worldSurfaceMaterializationOrchestrator.py#L232) → [PackMaterializationOrchestrator._materialize_l0_pack](../../backend/app/application/worldData/pack/bake/l0/packMaterializationOrchestrator.py#L176) → capture_view, prepare_captured и [чтение Regions](../../backend/app/application/worldData/pack/bake/l0/packMaterializationOrchestrator.py#L186) | Тот же набор входов на запрос. Отдельный [CLI _run](../../backend/scripts/bake_world_pack.py#L47) вызывает light напрямую. Проверка только HTTP его пропустит. |
| Публикация L0, 1 метка | [Вызов publisher](../../backend/app/application/worldData/pack/bake/l0/packMaterializationOrchestrator.py#L260) → [PackBakePublisher.publish](../../backend/app/application/worldData/pack/bake/finalize/packBakePublisher.py#L44) → [SourcePublicationGuard.require_fresh](../../backend/app/application/worldData/planning/guards/sourcePublication.py#L20) | Сохранить проверку актуальности внутри границы публикации до финализации. Отдельно учитывать переход хранилища V1. |

**Та же зависимость без локальной метки GEN-DAG-1.** [materialize_pack_detailed](../../backend/app/application/worldData/materialize/surface/worldSurfaceMaterializationOrchestrator.py#L264) сам получает Planning и Regions, запускает detailed, затем [проверяет актуальность и сохраняет manifest](../../backend/app/application/worldData/materialize/surface/worldSurfaceMaterializationOrchestrator.py#L280). [refine_from_entry_route](../../backend/app/api/routes/map.py#L500), [refine_chunk_route](../../backend/app/api/routes/map.py#L605) и [schedule_chunk_refine_route](../../backend/app/api/routes/map.py#L677) напрямую получают входы Planning, затем читают снимок Regions. [coarse_snapshot](../../backend/scripts/smoke_hydrology_hy12.py#L52) вызывает prepare_captured в проверочном скрипте. Эти места требуют проверки у владельцев, решение об удалении всего метода из этого не следует.

**Planning и Cache V1.** [SurfacePlanningEntry.prepare_captured](../../backend/app/application/worldData/planning/composition/surfacePlanningEntry.py#L63) → [SurfacePlanningAssembler.prepare_captured_bundle](../../backend/app/application/worldData/planning/composition/surfacePlanningAssembler.py#L147) → prepare → [_build](../../backend/app/application/worldData/planning/composition/surfacePlanningAssembler.py#L52) → [PlanningService.get_or_build](../../backend/app/application/planning/service/planningService.py#L213). На попадании возвращается проверенный результат [CacheService.get](../../backend/app/application/cache/service/legacyCacheService.py#L71). При промахе возможны присоединение к текущему вычислению или запуск [_build](../../backend/app/application/planning/service/planningService.py#L165) → [PlanRegistry.build](../../backend/app/application/planning/providers/planRegistry.py#L71) → [запись через CacheService.put](../../backend/app/application/planning/service/planningService.py#L185). [WorldDataWiring.planning_service](../../backend/app/core/container/worldData.py#L151) использует [planning_cache_service](../../backend/app/core/container/worldData.py#L117) с [LegacyMemoryCache](../../backend/app/application/cache/backends/memoryCache.py#L117) и [LegacyCacheBackend](../../backend/app/application/cache/contracts/cacheBackend.py#L37). Создание [planning_v2_cache_service](../../backend/app/core/container/worldData.py#L137) само по себе эту цепочку не переключает. [План Planning](planning-dag-transition.md#L65) выделяет снятие старой оркестрации после P4.

**Другие смежные пути с отдельными условиями снятия**

- **Pack V1.** [WorldPackWriter.save_manifest](../../backend/app/application/worldData/pack/io/worldPackWriter.py#L440) → [PackManifestStore.save](../../backend/app/application/worldData/pack/io/packManifestStore.py#L26) → [encode_legacy_manifest и require_legacy_manifest](../../backend/app/application/worldData/pack/encoding/packManifestCodec.py#L51). Это один прослеженный путь из семейства SP-P-V1-REMOVE. Его завершение зависит от замены записи и чтения V1.
- **PA-3.** Вызовы [finish_pack_preparation](../../backend/app/application/worldData/pack/encoding/preparedManifest.py#L17) и создание [StagedClimateFields](../../backend/app/application/worldData/pack/encoding/stagedClimateFields.py#L19) найдены в [тестах климата](../../backend/tests/spatial_pack/test_climate_field_format.py#L98), для helper также в [проверках pins](../../backend/tests/spatial_pack/test_execution_pins.py#L86) и [manifest](../../backend/tests/spatial_pack/test_manifest_format.py#L38). Прямых production-вызовов в backend не найдено. Семантические проверки Pack сохраняются.
- **Отладочная карта.** Когда [MapCellService.pack_read_services](../../backend/app/application/worldData/mapCells/mapCellService.py#L71) возвращает None, [MapGridRenderService](../../backend/app/application/worldData/render/mapGridRenderService.py#L24) использует [LegacyMapGridRender](../../backend/app/application/worldData/render/legacyMapGridRender.py#L20) для [мира](../../backend/app/api/routes/map.py#L326), [тайлов](../../backend/app/api/routes/map.py#L354), [локаций](../../backend/app/api/routes/map.py#L375) и [одной локации](../../backend/app/api/routes/locations.py#L68). [Wilderness L2](../../backend/app/application/worldData/render/mapGridRenderService.py#L104) работает только через Pack. Для [persist_result_from_import](../../backend/app/application/worldData/materialize/surface/materializationContext.py#L21) вызовов в backend не найдено.

### Совместимость данных в текущем движке

Эти пути требуют собственной политики хранения и миграции. Удаление модулей B2 не снимает поддержку записанных данных.

| Формат | Кто читает и пишет | Проверка |
|---|---|---|
| [CheckpointVersion 2, 3, 4](../../backend/app/application/engine/contracts/invocation/executionStore.py#L33) | [SQLiteExecutionStore._read](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L58) различает активные, останавливаемые и завершённые записи. [finalize](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L137) сохраняет переход 3 → 4. [checkpoint](../../backend/app/db/repositories/sqlite/dagExecutions/executionStore.py#L153) пишет ACTIVE 5. | [Тест v2](../../backend/tests/dag_typing/invocations/calls/test_claim_checkpoint.py#L78) различает потерю состава принятого CALL и корректный свежий граф. [Тест v3/v4](../../backend/tests/dag_typing/invocations/calls/test_claim_checkpoint.py#L187) проверяет повторное открытие. Номер версии сам по себе не гарантирует восстановление. |
| Текст старой ошибки bake | [SQLiteBakeOperations.read](../../backend/app/db/repositories/sqlite/bakeOperations/operationStore.py#L64) и [модель SQLite](../../backend/app/db/models/bakeOperation.py#L26) → [BakeError.decode](../../backend/app/dataModel/world/bakeOperation/record.py#L75). Текст получает вид LEGACY, новые значения encode пишет как байты. | [Тест чтения прежнего текста](../../backend/tests/dag_typing/invocations/test_bake_operations.py#L249). Не смешивать с SessionPending.snapshot. |

### Актуализация документов

В перечисленных разделах уточнены границы старого чата и прежних проектов DAG. Порядок перехода и требования доменов сохранены. Названия нод в эскизах не назначают новые NodeId.

| Источник | Что уточнено | С чем сверять |
|---|---|---|
| [Хранение данных, вход через IntentDetectionNode](../../docs/project_data_storage_tz.md#L1056) | Сценарий с дочерними контекстными нодами отмечен как ранний эскиз. | `task_type` сохранён в форме запроса. Запуск задач отключён. У [IntentDetectionNode](../../backend/app/application/engine/nodes/pojo/llm/intentDetection/intentDetectionNode.py#L27) есть зависимость context_snap_gatherer. |
| [Locations, CheckSceneNode](../../docs/tz_locations.md#L1749) | Выделен маршрут старого чата через replan. Интерпретация location_uid=None описывает старый [CheckSceneNode.execute](../../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L78). | [Первый вход и проверка сцены](gen-dag-node-dependency.md#L75), [wilderness без NamedLocation](gen-dag-node-dependency.md#L224), [прямой выбор через chat/stream](gen-dag-node-dependency.md#L539). |
| [Terrain, загрузка ячеек](../../docs/tz_terrain_generation.md#L1377) | Разделены действующая загрузка по локации и прежний проект загрузки колонок. | В [LazyTerrainNode.execute](../../backend/app/application/engine/nodes/pojo/python/terrain/lazyTerrainNode.py#L85) используется insert_bulk_ignore. Покрытие проверять по [Terrain DAG](terrain-dag-transition.md#L15). |
| [Climate, ноды и context](../../docs/tz_climate.md#L224) | [Пересчёт](../../docs/tz_climate.md#L192) и генерация климата не участвуют в графах чата. Уточнены прямые записи и путь resolve_weather. | [Фактический вызов климата](../../backend/app/application/engine/nodes/pojo/python/climate/generateClimateNode.py#L57), [погода](../../backend/app/application/engine/nodes/pojo/python/climate/resolveWeatherNode.py#L60) и [Climate DAG](climate-dag-transition.md#L31). |
| [City, данные для LLM](../../docs/tz_city_generation.md#L443) | Уточнены фактические поля результата lazy_settlement и граница подготовки данных LLM. | [Старая запись ячеек](../../backend/app/application/engine/nodes/pojo/python/terrain/lazySettlementNode.py#L110), [CITY-T-1b](../../docs/tz_generator_technical_debt.md#L366) и [Settlement DAG](settlement-dag-transition.md). |
| [Hydrology, схема будущих нод](../../docs/tz_terrain_hydrology.md#L1320) | Убран декоратор @register_llm из эскиза U13. Для llm_name_procedural_locations и llm_name_cave_locations определений в backend/app не найдено. | Фактические декораторы через [импорты LLM](../../backend/app/application/engine/nodes/pojo/llm/__init__.py#L2) и [целевое разделение регистрации](../../docs/tz_engine_node_context.md#L365). |
| [Правило engine-nodes, post_llm](../rules/engine-nodes.mdc#L27) | Уточнены валидация обеих Python-фаз, повторная запись результата и выбор ответа. | [RepairPatchApplier._apply_patch](../../backend/app/application/engine/repair/repairPatchApplier.py#L33) меняет состояние исполнения в памяти. Отдельные записи конкретных нод проверять самостоятельно. |

[Engine flow](../../docs/tz_engine_flow.md#L10) и [World generation DAG](../../docs/tz_world_generation_dag.md#L9) уже обозначены как исторические. [LEG-01–03](../../docs/tz_dag_duplication_technical_debt.md#L83) связывают старый путь с ложным DONE, повторной записью результатов и дублированием SceneInitNode. После разметки [две](../../backend/app/application/engine/nodes/pojo/python/sceneInitNode.py#L44) [копии](../../backend/app/application/engine/nodes/pojo/python/scene/sceneInitNode.py#L44) имеют одинаковые AST, но разные байты. Вывод о дублировании сохраняется.

### Границы дополнительной проверки

- При снятии L11 и L30 проверены импорты 3 422 Python-файлов из backend/app, backend/scripts, backend/tests и корня backend. Импортов трёх удалённых модулей нет. В контейнере нет фабрик `chat_service`, `llm_engine`, `dag_executor`. Внешние потребители за пределами репозитория не проверялись.
- В backend/app проверены шесть меток GEN-DAG-1, шесть CACHE-V1-BINDING и четыре PA-3. Из 44 меток SP-P-V1-REMOVE показан связанный с сохранением manifest маршрут. Полная инвентаризация Pack V1 и остальных доменов за пределами цепочки Engine в этот срез не входит.
- После удаления L09, L10, L12–L14 и L16 проверены импорты 3 416 Python-файлов. Внешних импортов этих модулей нет. Все 15 старых ID остаются зарегистрированными. Прошло 340 тестов `registry`, `execution`, `lifecycle`, `llm` и `logging`. Сервер и внешние LLM не запускались.
- После удаления L06 проверены 3 415 Python-файлов. Все шесть прямых импортов `CompiledNode` ведут к типизированному классу. Регистрация 15 прежних ID сохранена. Прошли 306 тестов `registry`, `execution`, `lifecycle` и `llm`.
