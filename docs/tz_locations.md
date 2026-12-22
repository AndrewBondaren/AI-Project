---
name: tz-locations
description: "ТЗ по системе локаций — два уровня карты, иерархия, terrain, климат, ресурсы, состояния, engine flow, фронтенд"
metadata: 
  node_type: memory
  type: project
  originSessionId: 633eddca-8d16-4119-94ab-ef548d071851
---

## Граница домена Locations

**Решение пользователя от 2026-12-14.** Locations — единый домен. Settlement, District, Area, Building и Structure (включая помещения) являются его подсистемами. Внутренние дороги, ограждения и связи поселения входят в эту иерархию в части локальных вычислений. Владение внешними маршрутами, переходами и общими helpers проверяется отдельно по потребителям. Название каталога, отдельный план или наличие публичного метода сами по себе не создают междоменной границы.

- Поддержать создание локации без застройки и с застройкой. В первом случае не требуется запуск генерации зданий. Во втором сохранить связи создаваемых объектов с локацией и действующие проверки иерархии. Самостоятельный чертёж может существовать без экземпляра в мире.
- Обеспечить публичные Create, Read, Update и Delete для каждого самостоятельного объекта и настроек у соответствующего владельца. Отдельно обеспечить CRUD целого чертежа через владельца шаблонов и адресный CRUD блока конкретного здания. Правка блока сохраняет целостность конструкции, не требует полной перегенерации и не меняет исходный чертёж, другие экземпляры или незатронутые блоки. Проверить повторным чтением и отказом без частичной записи. Не дублировать хранилища и контракты.
- DAG напрямую вызывает публичные линейные OpenPipeline одной операции. Внутренние вычисления, циклы и алгоритмические условия остаются в подсистемах. Выбор и запуск самостоятельных операций, включая выбор сценария застройки, и передача данных другим доменам принадлежат DAG. Скрытые вызовы публичных пайплайнов запрещены. Иерархия сборки не задаёт цепочку CALL.
- Порядок вычислений и действующие границы публикации сохраняются. Точные методы, типы, отказы, адресацию блока и внешние границы сверить по [плану Locations](../.cursor/plans/locations-dag-transition.md) и [плану Building, §3.5](../.cursor/plans/building-dag-transition.md) до реализации. Эта запись не утверждает новые NodeId, схему хранения или готовность runtime.

## Package layout

`dataModel/locations/` — корень домена «локации»: одна сущность
`named_locations` покрывает всю иерархию `ScopeLevel`
(settlement → district → area → building → room), поэтому поддомены
живут под одним зонтиком, а не соседними корнями.

| Подпакет | Содержание |
|---|---|
| `namedLocation/` | `BundleNamedLocation` — wire-модель NL |
| `context/` | `ScopeLevel` (локационная ось), `LocationContext`, `cascadeParams` |
| `locationType/` | `worlds.location_type_registry` POJO |
| `enums/` | `borderCategory`, `entryRole`, `geographicSubtype` |
| `locationFootprintPolicy.py` | политика fine-footprint |
| `settlement/` | поселение/район/участок: skeleton, district/area templates, enums |
| `structure/` | структуры: building/room/barrier шаблоны, enums (вкл. `buildingPurpose`) |

`dataModel/cascade/` — домен-нейтральный механизм каскада (любая ось
`ScopeAxis`), **не** часть домена: локационная ось и параметры
объявлены в `locations/context/`.

## Два уровня карты

**Уровень 1 — `map_cells`** — сырая матрица местности (sparse 3D grid):
```sql
map_cells (
  world_uid, x, y, z,                  -- PK; z глобальный, 1 единица = 1м; отрицательный = ниже уровня моря
  system_terrain,                       -- nullable ref → worlds.terrain_registry; тип рельефа (plains, forest, liquid_body, ...)
  system_building_element,             -- nullable; тип строительного элемента (floor, wall, door, staircase, ...); см. §Building elements
  system_material,                      -- nullable ref → worlds.material_registry; null = материал implicit в terrain
  is_structural,                        -- bool; несущая ячейка; учитывается в расчёте обрушения здания
  travel_modifier_override,             -- nullable; перекрывает terrain_registry.travel_modifier
  system_danger_level_override,         -- nullable; перекрывает terrain_registry.danger_level
  gap_width_override,                   -- nullable int (метры); перекрывает terrain_registry.gap_width
  temperature_base,                     -- nullable int; заполняется нодой генерации из climate_zone + z; null для indoor
  rainfall,                             -- nullable int 0–100; null для indoor
  location_uid,                         -- nullable FK → named_locations
  railing_sides,                        -- nullable JSON array; стороны с перилами: ["N"], ["E","N"], ...
  system_facing,                        -- nullable; cardinal direction (north/south/east/west); куда смотрит/движется элемент
  display_facing                        -- nullable; локализованная метка facing ("север", "к выходу", ...)
)
PRIMARY KEY (world_uid, x, y, z)
INDEX (world_uid, location_uid, z)
INDEX (world_uid, x, y)
```
Весь мир — единое 3D-пространство. z=0 = уровень моря. Поверхностный terrain, подземелья, интерьеры — все в одной системе координат. **x = y = z = 1м на ячейку** — единая шкала без конвертаций. Этаж здания = 3 z-юнита (конвенция). LLM сырую матрицу не получает — только `named_locations`.

**Технический шов pack** (макро-тайл / chunk / `ColumnRect`) **не** граница локации. Город или `named_location` **могут** сидеть на ребре двух тайлов или на грани чанка — это норма. Один `location_uid`, один `territory_volume` в мировых координатах; layout/улицы/здания не режутся по сетке bake. Pack: один `locations/l.{uid}.terrain.zst` на весь volume; wilderness mask на каждом пересечённом тайле (WP-19). Grade на шве — catalog `face_key`, не второй uid «для локации». SoT: [`tz_terrain_relief_v1_superseded.md`](./tz_terrain_relief_v1_superseded.md) **C29**. Две разные локации у ребра — их volumes (WP-21), не `face_key`.

### `system_terrain` vs `system_building_element`

Два независимых слоя описания ячейки:

| Поле | Назначение | Реестр | Примеры |
|---|---|---|---|
| `system_terrain` | Тип рельефа — наружная природная среда | `worlds.terrain_registry` | `plains`, `forest`, `liquid_body`, `crevice` |
| `system_building_element` | Строительный элемент — indoor геометрия | фиксированный enum движка | `floor`, `wall`, `door`, `staircase`, `stair_floor`, `void`, `archway` |

**Правила заполнения:**
- Outdoor ячейки (terrain) → `system_terrain` заполнен, `system_building_element = null`
- Indoor ячейки (здание) → `system_building_element` заполнен, `system_terrain = null`
- Оба null → аномалия; движок логирует WARNING
- Оба заполнены → не используется; зарезервировано под будущие terrain-overrides зданий

**Фиксированный список `system_building_element`** (не расширяется пользователем):

| Значение | Описание | `system_facing` используется? |
|---|---|---|
| `floor` | Напольная плита | нет |
| `wall` | Стена | нет |
| `roof` | Крыша — верхняя поверхность, открыта погоде | нет |
| `door` | Дверь | нет |
| `window` | Окно | нет |
| `archway` | Арочный проём — пассивно проходим | нет |
| `void` | Пустое пространство внутри шахты / pseudo-column | нет |
| `open_space` | Открытое пространство (воздух) | нет |
| `staircase` | Ступень лестницы | **да** — указывает на следующую ступень вверх |
| `stair_anchor` | Первая ступень лестницы (якорь входа) | **да** — указывает на следующую ступень |
| `stair_floor` | Горизонтальная площадка (landing) между маршами | **да** — указывает на следующий элемент в цепи |

`system_facing` на лестничных элементах реализует **linked-list chain**: каждый элемент смотрит на следующий в пути. В угловой ячейке (двух стенок рядом) направление обязано меняться.

### Стратегия инициализации `map_cells`

**Eager — при создании/загрузке мира:**
1. **Surface** — поверхностный heightmap; 1 ячейка на (x, y) для каждой named_location
2. **Структурные объекты** — здания, заборы, стены, деревья, камни и прочие основные объекты (ячейки выше surface z)
3. **Буфер ±10 z** — все ячейки в диапазоне `[min_z_location − 10, max_z_location + 10]` для каждой named_location; покрывает мелкие подвалы, высокие постройки, первый уровень подземелья (±10 × 3м = ±30м)

**Lazy — по первому требованию:**
- Всё за пределами буфера ±10 z: глубокие пещеры, шахты, высокие горные пики без структур
- Триггер: первый вход персонажа / боевая сцена / явная генерация мира
- Lazy-генерация идёт z-срезами (все (x,y) на одном z), не ячейками по одной

**Порядок генерации:**
- Активная локация → блокирующая генерация (SceneInitNode ждёт)
- Соседние локации → фоновая, опционально (v1: не реализуется; добавляется если генерация окажется узким местом)

**Индексы `map_cells`:**
- PRIMARY: `(world_id, x, y, z)` — точечные запросы
- Дополнительный: `(world_id, location_uid, z)` — запросы по уровню локации при lazy-инициализации и загрузке сцены
- R-tree (SQLite rtree) — отложено до реализации боёвки (AoE, line-of-sight)

`named_locations` без единой ячейки в `map_cells` — валидное состояние; локация существует нарративно.

### Именованные объекты карты (`NamedLocation`)

**`NamedLocation` — опционально (U11).** Geometry не требует location.

**`NamedLocation`** — единая сущность «именованное место»: `display_name` + anchor (`map_x/y/z`) + `system_location_type`.

| Источник location | Когда | Кто |
|---|---|---|
| Master declare | import bundle | editor / import |
| **U13 materialize** | `materialize_named_locations: true` в **world template** | **`llm_name_procedural_locations`** (LLM) → python persist |
| Default autoresolve | geometry без declare | **нет** location |

Generators **не** пишут в `named_locations` и **не** вызывают LLM — только DAG ([`tz_world_generation_dag.md`](./tz_world_generation_dag.md)).

| Семейство | `NamedLocation` | Без location (autoresolve) |
|---|---|---|
| **География** | declare + имя | surface peak/lake/plain; **подземная** вода — cave systems (U12), не surface heightmap |
| **Озёра / море (declare)** | имя + **`world.hydrology.declared_*`** | `declared_lakes` / `declared_coastlines` (U20/U21, U23); coast = точка на sea path (U26) |
| **Реки** | optional имя | **`declared_rivers[]`** (`segments` / `endpoints` / `via_locations`, U27); routing graph — emit autoresolve |
| **Поселения** | обычно есть | minimal repair — исключение |

| Семейство | Примеры `display_name` | Роль | Geometry / persist |
|---|---|---|---|
| **Поселения** (иерархия § ниже) | «Королевский порт», «Деревня Заречье» | SceneInit, layout, economy | `map_cells` + footprint по морфологии × ранг размера (**LOC-T-2**) |
| **География** (optional) | «Гора Белая», «Озеро Лунное» | declare / **LLM U13** | anchor + **`world.hydrology.declared_*`** (U20/U21/U27) |
| **Линейные** (optional) | «Река Волга» | имя русла | declare `declared_rivers[]` → bed carve; routing — `ConnectionEdge` emit (U18) |
| **Климат / админ** | `climate_pole`, zone override на territory | Pole / Voronoi / zone field | point anchor; см. [`tz_climate.md`](./tz_climate.md) |

**Правило declare · autoresolve · opt-out:** нет `NamedLocation` → autoresolve geometry **без имени**. Opt-out — явный флаг в template ([`tz_terrain_hydrology.md`](./tz_terrain_hydrology.md) U10).

**Горы / леса / равнины / овраги (terrain masks):** declare геометрии — **`world.terrain_masks.declared_*[]`** (полные Spec, подход A — как hydro). Procedural без location — норма.  
`NamedLocation` — **поверх** объекта маски (имя пика, храм на горе, святилище в лесу…), optional `location_uid` на declare entry.  
Geographic subtype **не** является SoT declare маски ([`tz_map_light_bake.md`](./tz_map_light_bake.md) § Surface mask domains).  
Состав растительности леса / луга — [`tz_flora.md`](./tz_flora.md) (`FloraGenerator`), не location.

**Реки:** declare — `world.hydrology.declared_rivers[]`; routing polyline — **`ConnectionEdge`** после carve/emit (U9/U18). **Имя optional** (`location_uid` на declare entry).

**Уровень 2 — `named_locations`** — агрегат ячеек с именем.
Ниже — целевой контракт typed host (**NL-P1**); текущий DDL ещё
хранит type-specific поля отдельными колонками, их перенос выполняется
по плану `nl-typed-host-payload-done.md` (P2–P3).
```sql
named_locations (
  location_uid, world_uid,
  display_name,                   -- обязательное, отображаемое имя
  system_location_type,           -- ref → worlds.location_type_registry.system_type
  system_location_subtype,        -- nullable ref → location_type_registry[type].subtypes
  created_at,                     -- ISO timestamp
  parent_location_uid,            -- nullable FK → self (дерево иерархии, NULL у корней)
  system_description, display_description,
  glossary_ref, tag_refs,         -- JSON array
  is_discovered,                  -- bool default False; скрыта до исследования
  is_accessible,                  -- bool default True; управляется движком через события
  is_selectable,                  -- bool default True; False = локация недоступна для выбора игроком в SceneInit/drill-down
  entry_difficulty,               -- nullable int 0–100; физическое препятствие входа
  guard_level,                    -- nullable int 0–100; охраняемость
  system_location_mood,           -- nullable; LLM-нарратив атмосферы на основе location_states
  display_location_mood,          -- "Город охватила паника. На улицах пусто."
  owner_uid,                      -- nullable FK → character_sheet; персональный владелец
  system_climate_zone,            -- nullable ref → worlds.climate_zone_registry; null = наследует от parent
  state_uid,                      -- nullable; soft ref → states; orphan = ничейная, движок логирует
  location_payload,              -- nullable TEXT JSON; контракт по location_type_registry[].payload_kind.
                                  -- Authored + type-stamped поля типа, включая system_city_size; не generic каналы.
  system_economic_tier,           -- nullable ref → worlds.economic_tier_registry; null = наследует от parent; если у всех предков null → медианный тир (index = floor(count/2) по base_value ASC) + лог WARNING
  is_public,                      -- bool default False; публичная локация — NPC-занятость не блокирует старт игрока
  is_forbidden,                   -- bool default False; restricted-зона — location_faction_access переходит в режим allowlist
  is_outdoor,                     -- nullable bool; override поверх location_type_registry.is_outdoor; null = берётся из реестра
  is_sheltered,                   -- bool default False; навес над outdoor-локацией; non-penetrating погода не влияет
  is_transit,                     -- bool default False; транзитная локация — движок не создаёт SessionScene; LLM описывает как часть перехода
  is_mobile,                      -- bool default False; локация может перемещаться (корабль, дирижабль); позиция через map_x/y/z
  map_x, map_y, map_z,            -- nullable int; глобальные координаты локации на карте мира.
                                  -- Omit `map_z` = pin z 0 (`TerritoryVolumePolicy.pin_map_z_fallback`).
                                  -- Писать `map_z` только для ненулевого пина (подземный/hive/плато). `0` на wire = то же, что omit.
  system_template_uid,            -- nullable FK → building_templates; из какого шаблона сгенерировано здание
  parent_wall_material,           -- nullable MaterialKey → material_registry; стены здания (из шаблона). Omit/null → None; "" → reject.
  parent_floor_material           -- nullable MaterialKey → material_registry; полы. Как dominant_material. Не заполнять wood/stone на import.
)
-- __update_exclude__ = {"world_uid"} — world_uid неизменяем при update
-- Инвариант: is_public=true AND is_forbidden=true — невалидная комбинация; движок логирует WARNING
```

#### Payload per type — NL как typed host (**NL-P1**, целевое)

`NamedLocation` — **generic host**: identity, иерархия, geometry/occupancy,
generic-флаги и generic stamped-каналы каскада. Type-семантика живёт в
**payload по `payload_kind`**, а не плоскими колонками на NL-строке.

```text
named_locations
  …generic колонки…                -- как сейчас, минус settlement overlay
  location_payload TEXT            -- JSON, валидируется payload-моделью
```

**Привязка:** `location_type_registry[].payload_kind` (новое поле,
`null` = generic без payload) → builtin payload-контракт в коде.
Type-ключи — данные мастера (N+1); payload-контракты — код. Мастер может
объявить `system_type:"elven_city", payload_kind:"settlement"` — получает
settlement-семантику без смены имени типа. `subtype` остаётся рецептом
морфологии внутри типа (`city`/`village` — один `SettlementPayload`).

**P1 — контракт модели:** `PayloadKind` перечисляет builtin-контракты
`settlement` / `district`; неизвестное значение на `LocationTypeEntry`
отклоняется валидацией. `LocationPayload.model_for(kind)` возвращает
модель, `LocationPayload.validate(kind, value)` — валидированный POJO.
Для известного kind `None` создаёт пустой payload с дефолтами модели;
для `kind=None` допустим только `value=None`. Dispatch не зависит от
имени типа локации. `fixture_identity()` сохраняет `payload_kind`;
при overlay world→engine отсутствующее поле наследует engine-контракт,
а явно заданное значение (включая `null`) имеет приоритет.

Payload-модели используют общие определения полей со старым skeleton
(`SettlementPayloadFields`), сохраняя wire-имена
(`structure_counts` / `structure_priority` сняты 2026-10-18, только `plot_*`). Generic `economic_tier` и
`system_location_mood` остаются в skeleton, не входят в settlement payload.
До P4 каскадные аннотации остаются на skeleton; новые payload-модели
не создают дополнительных узлов каскада. Перенос import/persist и SQL —
следующие шаги, наличие POJO ещё не означает сохранение payload в БД.

**P1b — выбор pipeline:** `is_settlement_map_site` проверяет
`entry.payload_kind == settlement`; `uses_settlement_fine_footprint`
допускает settlement и district payload. Subtype и size rank не выбирают
pipeline; неизвестный type и generic type не проходят этот gate.
Policy принимает `registry=WorldLocationTypeRegistry`; без аргумента
использует builtin engine registry. World-caller передаёт результат
`location_types(world)`: occupancy, territory volumes, C6/packing,
detailed bake, layout geometry и L0 contributor учитывают world-контракт.
Renderer использует переданный ему registry для отбора location marks
и легенды всех типов с settlement payload. Legacy тип `city` больше
не является исключением; мастер может объявить его с нужным payload_kind.

**P2a — хранилище:** в `0001_initial.sql` и DB-модели `NamedLocation`
добавлено `location_payload`: nullable TEXT JSON / `dict | None` через
`json_nullable_col`. `None` хранится как SQL NULL, пустой объект — как
`{}`; они различаются при чтении. Legacy type-колонки сохраняются до
переноса import/persist-потребителей P3 и cascade-каналов P4, затем
удаляются в P2b. На этом шаге импортер ещё пишет прежние колонки.
Схема проверяется на новой временной БД из основной миграции; существующая
dev БД этим шагом не пересоздаётся.

**P3 — перенос потребителей:** плоские wire-ключи `locations[]` сохраняются.
`BundleNamedLocation` выбирает payload-модель через registry из validation
context (без world — builtin registry), валидирует type-поля и aliases
ею; `to_db_fields()` сериализует их только внутри `location_payload`.
Generic tier, mood и parent materials сохраняются на NL. Recipe default
`is_inhabited` применяется при импорте, явное значение имеет приоритет.
CRUD проходит тот же контракт, частичное обновление сливает текущий payload
и новые поля, включая явную очистку поля до `None`.

`settlement_payload` / `district_payload` валидируют сохранённый JSON при
чтении. До P2b при `location_payload=None` использовались legacy-колонки;
этот временный fallback удалён в P2b. Skeleton,
footprint/occupancy, locations index и topology читают payload через эти
адаптеры. Новые district freezes создаются в `DistrictPayload`, persist
выполняет read–validate–merge перед записью в своей транзакции.

**P4 — cascade channels:** размер, density и dominant material объявлены
на `SettlementPayload` (SETTLEMENT). NL-узлы этих параметров и их рёбра
к skeleton удалены; `source_wire` удалён. Settlement caller передаёт
отдельные source-POJO: generic NL, typed payload и skeleton POJO для
неизменённого generic economic-tier fallback. `CITY_SIZE` и
`DOMINANT_MATERIAL` имеют по одному payload-узлу; density — цепочку
`DistrictTemplateEntry.density → SettlementPayload.settlement_density`.
Provenance authored type-значений теперь указывает `SettlementPayload.field`.
Fold/default, наследование ниже settlement и generic stamp-приоритеты
сохраняются. Legacy DB-колонки и read fallback удалены в P2b.

**P2b — единое type-хранилище:** из `0001_initial.sql` и DB-модели
`NamedLocation` удалены 11 прежних type-колонок (10 settlement-полей и
`district_topology`); они хранятся только в `location_payload`.
Generic tier, mood, parent materials и геометрия остаются на NL.
Адаптеры чтения используют только payload; SQL NULL создаёт пустой POJO
с его дефолтами, без поиска одноимённых атрибутов на runtime-объекте.
CRUD больше не переносит старые колонки при частичном обновлении:
он сливает текущий payload с wire-обновлением через прежний validator.
Плоские wire-ключи и aliases импорта сохранены. Fixtures и debug-вызовы
DB-модели переведены на payload. Синхронность SQL/model, отсутствие type
колонок, NULL/empty/nested roundtrip и CRUD проверяются на новой временной
БД из основной схемы; существующая dev-БД не пересоздаётся автоматически.

**P5 — единый POJO скелета:** assembler-потребители используют
`SettlementSkeleton` из dataModel без зеркального `CitySkeleton` dataclass.
Application-адаптер `settlementSkeletonAccess` строит authored source-view
из typed payload и generic tier/mood NL, а resolved view — с явно переданными
результатами каскада (включая None). `dominant_material` в assembler-view
остаётся None, как до зачистки: итоговый материал берётся из каскада/fold.
Overlay-таблиц имён и алиасов между NL и skeleton нет. `BundleNamedLocation`
содержит generic поля и typed payload; плоские type wire keys/aliases принимает
его before-validator по payload-модели. Persist-сериализация не фильтрует
удалённые flat-поля. Generic economic-tier source и приоритеты не меняются.

**Граница полей:**

| Класс | Где | Поля |
|---|---|---|
| generic identity/content/access/geometry | NL-колонки | `location_uid`, `display_name`, `system_location_type/subtype`, `parent_location_uid`, descriptions, glossary/tag refs, discovery/access/state флаги, `owner_uid`, `system_climate_zone`, mood-пара, `map_x/y/z`, `is_outdoor/sheltered/transit`, `is_mobile`, `system_template_uid`, `created_at` |
| generic stamped cascade-каналы | NL-колонки | `system_economic_tier`, `parent_wall_material`, `parent_floor_material` — stamped-узлы для локации **любого** типа на любом scope (room данжа тоже имеет tier) |
| type-specific (authored + type-stamped) | `location_payload` JSON | по `payload_kind` — см. таблицу ниже |

**Payload-контракты (builtin):**

| `payload_kind` | Модель | Поля |
|---|---|---|
| `settlement` | `SettlementPayload` | `system_city_size`, `settlement_density`, `dominant_material`, `architectural_style`, `frontage_type_order`, `plot_counts`, `plot_priority`, `perimeter_barrier`, `typical_districts`, `system_settlement_specializations`, `is_inhabited: bool = False` |
| `district` | `DistrictPayload` | `district_topology` (C23 stamped freeze) |
| `null` | — | building / room / region / territory / geographic / climate_pole / declare-only типы |

**Тип локации и контракт payload — разные оси:**

| `system_type` | `payload_kind` | Морфология / семантика |
|---|---|---|
| `settlement` | `settlement` | живое поселение; `city`, `village`, `underground_city` |
| `location_complex` | `settlement` | комплекс; `crypt`, `mine`, `ruins`, `fortress`, `lair`; настройка типа `is_inhabited=false` |
| `district` | `district` | район поселения или комплекса |
| building / room / region / territory / geographic / climate_pole | `null` | generic host без payload |

`location_complex` — отдельный `system_type`, **не** subtype поселения.
Он использует тот же pipeline footprint → district topology → plot packing
и тот же `SettlementPayload`. Каждый subtype комплекса задаёт свой рецепт
на `LocationTypeSubtypeEntry`: `typical_district_types`, `footprint_by_size`,
`required_structure_types`. Отдельный `DungeonPayload` не нужен.
Subtype `dungeon` у `settlement` удаляется; `underground_city` остаётся:
это рецепт живого города. Поверхность / подземелье / воздух задаются
`map_z`, а не типом. `underground_city` задаёт морфологию и описание,
его рецепт не заменяется координатой z.

`is_inhabited` — authored-флаг **payload конкретной локации**. Дефолт
модели — `False`. `LocationTypeEntry.is_inhabited: bool = False` задаёт
настройку типа; builtin `settlement` явно задаёт `True`, включая экземпляры
без subtype. Комплекс и пользовательские типы по умолчанию необитаемы.
Приоритет: явное bool экземпляра → bool subtype → настройка типа → базовый
False. Поле объявлено в SettlementPayloadFields и наследуется skeleton.
Флаг гейтит специализации и settlement-planner; economic gate пока не
подключён. Комментарий непосредственно у поля фиксирует это назначение
и требует перепроверить подключение перед реализацией economic gate.
При `is_inhabited=false` непустой `system_settlement_specializations` —
ошибка контракта `SettlementPayload`: импорт и CRUD отвергают данные;
`None` и пустой список допустимы. Runtime проверяет тот же POJO-контракт.
Settlement-planner сохраняет authored `typical_districts`, морфологическую
добивку и required-структуры рецепта, но отключает специализации и
автоматический подбор районов без рецепта. Рецепт выбирается по фактическим
`system_location_type` и `system_location_subtype`, без списка имён типов.
Lazy-settlement DAG-нода
также должна учитывать живость; её wiring и economy planner — leftovers,
не входят в эту имплементацию и остаются под gate DAG.

На `LocationTypeSubtypeEntry` поле `is_inhabited: bool | None = None` —
optional override; None наследует тип. Builtin recipes наследуют тип.
World-overlay сохраняет engine-настройку при отсутствии поля; explicit
bool переопределяет её, explicit None на subtype возвращает наследование.
Сериализация POJO сохраняет отсутствие override и при normalize_world roundtrip.
Импорт разрешает default только при отсутствии поля экземпляра и сохраняет
итоговый bool в payload. CRUD сохраняет уже записанный bool при частичном
обновлении. Прямое чтение payload без поля использует базовый False;
автоматической миграции прежних строк нет. Explicit None экземпляра запрещён.

**Правила:**

- Payload = authored (import) + type-stamped (результаты генерации домена
  типа: `district_topology`, `system_city_size`). Generic stamped-каналы
  каскада остаются на NL — cascade-узлы type-параметров переезжают на
  payload-класс, дубль «NL→skeleton» исчезает.
- SQL-запросов по payload-полям нет (как и сейчас по overlay); при
  появлении — `json_extract` или проекционная колонка точечно.
- Wire-ключи `locations[]` не меняются: type-поля валидируются payload-моделью,
  выбранной по `payload_kind` типа строки.
- Pipeline застройки (`is_settlement_map_site`, C23 topology, C24 packing)
  выбирается по `payload_kind == "settlement"`, независимо от строки
  type/subtype и живости. `system_` в имени поля не означает NL-колонку:
  `system_city_size` — type-stamped поле payload.
- Type-stamped запись — read-modify-write `location_payload` через
  payload-модель (`model_copy(update=…)` → dump) в persist-сервисе,
  одна запись на NL-строку. Генератор возвращает данные, payload не пишет.
- Граничное поле `architectural_style` — сейчас settlement-authored; если
  станет generic для зданий — промоутится на NL отдельным решением.

#### Иерархия NL и каскад полей (**NL-P1**, целевое)

Вложенность локаций — **произвольное дерево** `parent_location_uid`, не
фиксированная линейная ось: wilderness-ветки (`region → territory →
forest → glade → cave`) и urban-ветки (`… → settlement → district →
building → room`) — одно дерево; комплекс может висеть под городом или под
лесом. Допустимые формы вложенности — **данные мастера**: `parent_types`
в `location_type_registry` (`forest → glade/cave`, …).

Каскад (`tz_cascade_context.md` §2) — отдельный **linked list полей POJO**.
Его порядок и приоритет задаются `CascadeLink.above/below`, не
`parent_location_uid`, `parent_types` или enum-порядком. Движок сам
разворачивает объявленные связи в runtime-проход на параметр.
`ScopeLevel` отмечает домен узла; отсутствующий runtime-объект не удаляет
объявленные промежуточные звенья. Generic stamped-каналы NL
`parent_wall_material` / `parent_floor_material` становятся level-agnostic:
одна декларация с маркером «repeat on every tag», поскольку цепочка
содержит только NL-узлы (отдельный шаг S2 со сменой контракта).
`ECONOMIC_TIER` сохраняет явную цепочку: между NL-узлами есть
`DistrictTemplateEntry` / `PlotLayoutTemplate`, которые не укладываются
в повтор одного NL-канала. Settlement-каналы остаются привязаны к тегу
`SETTLEMENT` и переезжают на payload-класс.

**Одна scope-ось.** `location_complex` имеет тег `SETTLEMENT`, его районы —
`DISTRICT`, здания — `BUILDING`, помещения — `ROOM`. Отдельной оси
`DUNGEON→LEVEL→ROOM` нет. Уровни комплекса задаются `map_z` и
`parent_location_uid`, а не новым scope-тегом. Generic обход предков,
теги `GEOGRAPHIC` / `TERRITORY` и lazy NL над масками — отдельный
план parent-цепочки, не часть переноса payload.

**Требования parent-цепочки:**

- `parent_location_uid` — **явное семантическое ребро** (authored на
  import или назначенное генератором в момент размещения, когда домен
  знает смыслового хоста). Никогда не выводится из координат: spatial
  overlap ≠ containment.
- **z-стекинг независим:** одна колонка `(x,y)` на разных `z` — разные
  ветки. Таверна на z=0 — саблокация леса; пещерная сеть под ней —
  саблокация горы рядом; лес и гора могут не пересекаться.
- **Маска без NL — не scope-узел.** `terrain_masks.declared_*` сами по
  себе не звенья: лес-маска без именованной локации прозрачна для
  цепочки (`world → mountain-NL → cave`; лес не входит). NL над маской
  (`location_uid` на declare entry) — вот scope-узел; генератор,
  ставящий POI внутрь маски, либо использует существующий NL маски,
  либо создаёт его, когда объекту нужен semantic parent.
- `parent_types` в реестре — схема легальных веток («building/POI может
  висеть под geographic» — объявляется мастером, не кодом).
- **Глубина и смешение веток произвольны:** например,
  `forest → location_complex(ruins) → district → building → room`.
  Мастер может объявить другой type с `payload_kind:"settlement"` —
  payload_kind отделяет контракт данных от имени типа.
- **Semantic parent ≠ physical entry.** `parent_location_uid` задаёт
  каскадную ветку; физические входы/переходы — отдельный домен
  `Transition(hatch|tunnel)` ([tz_location_transitions.md](tz_location_transitions.md)).
  Связь комплекса с физическим хостом через переход не создаёт parent-ребро.
  Входов может быть несколько (здание в руинах + расщелина в лесу),
  semantic parent — один.
- **Lazy NL для procedural-масок (решено).** Генератор, ставящий объект
  внутрь маски без NL (`declared_*` без `location_uid`), **эмитит**
  synthetic NL маски — объект пишет persist-слой, генератор не пишет SQL
  (сужение правила «generators не пишут в named_locations»: запрет на
  persist-вызовы, не на emit). Fallback: маски-хоста нет → parent =
  ближайший предок-NL. Synthetic NL — кандидат на U13-именование;
  `display_name` — placeholder до него. Выбор parent при overlapping
  масках — явный, в момент размещения.

---

## Размер поселения (**LOC-T-2**)

Две оси, два словаря. Писать **оба** поля — нормально, если токены **разные**.

| Ось | Wire | Что это | Канон |
|---|---|---|---|
| Морфология | `system_location_subtype` | вид места (рецепт районов, глиф L0) | settlement: `village`, `city`, `underground_city`; location_complex: `crypt`, `mine`, `ruins`, `fortress`, `lair` |
| Ранг размера | `system_settlement_size` | **относительный** масштаб **в контексте** морфологии | `small`, `medium`, `large` (+ N+1) |

| Wire | Вердикт |
|---|---|
| `subtype: village` + `size: small` | ✅ маленькая деревня |
| `subtype: city` + `size: small` | ✅ маленький город |
| `subtype: village` + `size: village` | ❌ один токен на двух осях |
| `subtype: city` + `size: city` | ❌ то же |

Ошибка — **дублирование значения** (одна и та же строка в subtype и size), не пара «морфология + ранг». Import: оба заданы и равны (trim, case-insensitive) → **422**. N+1 size registry не должен брать ключи морфологии (`village`, `city`, `crypt`, …); канон рангов — `small` / `medium` / `large`. Код до impl ещё хранит `hamlet`…`megalopolis` в `city_size_registry` — это как раз сломанный словарь размера.

Инвариант абсолютного footprint (метры): **малый город всегда больше большой деревни.**  
`footprint(city, small) > footprint(village, large)` при любом N+1, пока мастер не сломает таблицы — тогда **422** на import реестра.

### Контекст

Один и тот же ранг `small` — разный смысл:

- `village` + `small` — маленькая деревня (хутор)
- `city` + `small` — маленький город (городок)
- `location_complex` / `crypt` + `small` — маленькая крипта

Столица — не размер и не морфология (`states.capital_location_uid`). Geographic / лес: ранг поселения **не** задаёт pin; omit `system_settlement_size`. Лес — terrain, не size.

Omit ранга на settlement → канон **`medium`** (обычный для этой морфологии). Не выводить ранг из subtype.

Невалидный ранг на **городе/поселении** (не строка или неизвестный ключ) — unresolved по [общей политике](tz_runtime_world_edit_policy.md): WarningError без подстановки `medium` в runtime; диагностика без runtime-лога при validate_only. Omit/SQL NULL/пустая строка — штатный `medium` без warning (E6, 2026-10-08). Дубль subtype==size остаётся ошибкой контракта.

### `worlds.settlement_size_registry` (N+1)

Только **упорядоченные ранги** (identity + display). **Нет** `footprint_multiplier` на строке ранга.

```json
[
  { "system_size": "small",  "display_size": "Малый" },
  { "system_size": "medium", "display_size": "Средний" },
  { "system_size": "large",  "display_size": "Большой" }
]
```

Порядок в массиве = порядок rank (как `WorldCitySizeRegistry.rank` сейчас). Код/колонка до impl: `city_size_registry` + токены `hamlet`…`megalopolis`.

### Абсолютный footprint

`footprint_m = footprint_by_size[subtype][size] × fine_cells_per_map_cell`

Таблица множителей — на **`location_type_registry`**, subtype типа с
`payload_kind:"settlement"` (`subtypes[].footprint_by_size`), не на ранге.
Ранг хранится в `SettlementPayload.system_city_size`; историческое целевое
имя `system_settlement_size` в LOC-T-2 не меняет wire в этом плане.
Hex/square — число метров стороны квадрата v1, не форма.

Канон (полосы не пересекаются: max village < min city):

| subtype \ size | `small` | `medium` | `large` |
|---|---|---|---|
| `village` | 0.25 | 0.50 | 0.75 |
| `city` | 1.00 | 2.00 | 4.00 |
| `underground_city` | 1.00 | 2.00 | 4.00 |

Комплексы используют тот же размерный контракт; конкретные множители
`crypt` / `mine` / `ruins` / `fortress` / `lair` задаются их рецептами
при P1. Старый рецепт settlement-subtype `dungeon` (0.25 / 0.50 / 1.00)
не становится автоматически общим рецептом всех комплексов.

При `fine_cells_per_map_cell=3000`: большая деревня 2250 м, малый город 3000 м. N+1 может сдвинуть числа, **не** инвариант village≺city. `huge` и др. — только N+1; если ключ есть в size registry, он должен быть в `footprint_by_size` этого subtype или import 422.

Omit ранга на settlement → **`medium`**. Неизвестный токен ранга, нет `footprint_by_size` у subtype, нет строки для этого ранга → **422** (не молчаливый `hamlet`).

**Не** специализация и не `district_type`. SoT осей generate: [`tz_city_generation.md`](./tz_city_generation.md) **§1.1–§1.2**.

Условия шаблонов (`min_settlement_size`): ранг хоста ≥ порога `size` на чертеже. «Только города» = subtype `city`, не size. Leftover wire `min_city_size` — тот же enum.

---

## Иерархия локаций

```
region       (depth 0) — корень, не показывается игроку при выборе стартовой локации
territory    (depth 1)
settlement   (depth 2)
district     (depth 3) — outdoor: городские кварталы, площади, рынки
building     (depth 4) — indoor: строение; leaf иерархии если нет rooms; якорь `SessionScene.location_uid`, не объём сцены
room         (depth 5) — indoor: комната внутри building; leaf иерархии; типичный якорь, если rooms есть
```

Глубина не хранится. Вычисляется через `WITH RECURSIVE` CTE по `parent_location_uid` on-demand — всегда точно, нет проблемы синхронизации.

**Три чётких понятия:**

| Тип | Пример | outdoor? | leaf? | Источник |
|---|---|---|---|---|
| `district` | Торговый квартал, Портовый район | `true` | нет | вручную / LLM |
| `building` | Таверна, Арсенал, Особняк | `false` | нет (если есть rooms) | библиотека шаблонов мира (membership) |
| `room` | Общий зал, Кухня, Подвал | `false` | **да** | `room_type_registry` внутри building |

Строение без внутренних комнат (`room`) — `building` сам является leaf в дереве. **Якорь** `SessionScene.location_uid` = этот leaf; **объём сцены** (карта вокруг игрока, события за окном) — не этот uid. SoT: [`tz_settlement_outdoor.md`](./tz_settlement_outdoor.md) **C18**.

Общественная площадь (тег `plaza` в `structure_types`) и любое другое назначение шаблона — **NamedLocation** под районом. Площадь: `is_outdoor=true`, состав из шаблона. Не новый `location_type` **участка** (outdoor **C3**: area uid только в pack). В SQL-дереве parent = район (**C4**). Не тип ребра графа (connections §1).

### `worlds.location_type_registry` (N+1)

Runtime-контракт семейства ключей: `LocationTypeKey = RegistryKey[WorldLocationTypeRegistry]`.
`LocationTypeEntry.system_type` — собственный ключ этого реестра,
`parent_types` — `list[LocationTypeKey | None]` (`None` означает отсутствие
родителя). `BundleNamedLocation.system_location_type` — `StrictOnWire[LocationTypeKey]`.
`display_type` остаётся локализованным текстом. JSON и SQL остаются строковыми;
membership проверяется на существующих границах REF-W, а не при создании
номинального ключа. Цикл entry↔registry разрывается через `TYPE_CHECKING`
и `model_rebuild` до создания canonical-записей. При построении REF-W vocabulary
списки ссылок не становятся identity-ключами; допустимый `null` в списке
родителей не проверяется как ссылка. Historical pins — snapshot по
[`tz_world_pack_storage.md`](./tz_world_pack_storage.md) § Locations index.

```json
[
  { "system_type": "region",     "display_type": "Регион",     "parent_types": [null],                       "is_outdoor": true,  "subtypes": [] },
  { "system_type": "territory",  "display_type": "Территория", "parent_types": ["region"],                   "is_outdoor": true,  "subtypes": [
      { "system_subtype": "island",       "border_category": "liquid" },
      { "system_subtype": "mountain",     "border_category": null     },
      { "system_subtype": "underground",  "border_category": null     }
  ]},
  { "system_type": "settlement", "display_type": "Поселение", "payload_kind": "settlement", "parent_types": [null, "territory", "region"], "is_outdoor": true, "subtypes": [
      { "system_subtype": "city",             "border_category": null },
      { "system_subtype": "village",          "border_category": null },
      { "system_subtype": "underground_city", "border_category": null }
  ]},
  { "system_type": "location_complex", "display_type": "Комплекс", "payload_kind": "settlement", "parent_types": ["territory", "geographic", "settlement", null], "is_outdoor": true, "subtypes": [
      { "system_subtype": "crypt",    "border_category": null },
      { "system_subtype": "mine",     "border_category": null },
      { "system_subtype": "ruins",    "border_category": null },
      { "system_subtype": "fortress", "border_category": null },
      { "system_subtype": "lair",     "border_category": null }
  ]},
  { "system_type": "district", "display_type": "Район", "payload_kind": "district", "parent_types": ["settlement", "location_complex"], "is_outdoor": true, "subtypes": [
      { "system_subtype": "extract",     "border_category": null },
      { "system_subtype": "process",     "border_category": null },
      { "system_subtype": "manufacture", "border_category": null },
      { "system_subtype": "culture",     "border_category": null },
      { "system_subtype": "farm",        "border_category": null },
      { "system_subtype": "livestock",   "border_category": null }
  ]},
  { "system_type": "building",   "display_type": "Строение",   "parent_types": ["settlement","location_complex","district"], "is_outdoor": false, "subtypes": [
      { "system_subtype": "residential", "border_category": null },
      { "system_subtype": "commercial",  "border_category": null },
      { "system_subtype": "military",    "border_category": null },
      { "system_subtype": "religious",   "border_category": null }
  ]},
  { "system_type": "room",       "display_type": "Помещение",  "parent_types": ["building"],                 "is_outdoor": false, "subtypes": [
      { "system_subtype": "porch",           "border_category": null },
      { "system_subtype": "entrance_steps",  "border_category": null }
  ]},
  { "system_type": "geographic", "display_type": "География",  "parent_types": ["region","territory",null],  "is_outdoor": true,  "subtypes": [
      { "system_subtype": "mountain",     "border_category": null },
      { "system_subtype": "peak",         "border_category": null },
      { "system_subtype": "plain",        "border_category": null },
      { "system_subtype": "hill",         "border_category": null },
      { "system_subtype": "lake",         "border_category": "liquid" },
      { "system_subtype": "sea",          "border_category": "liquid" },
      { "system_subtype": "ocean",        "border_category": "liquid" },
      { "system_subtype": "inland_sea",   "border_category": "liquid" },
      { "system_subtype": "island",       "border_category": "liquid" },
      { "system_subtype": "coast",        "border_category": null },
      { "system_subtype": "river",        "border_category": null }
  ]},
  { "system_type": "climate_pole", "display_type": "Климатический полюс", "parent_types": [null], "is_outdoor": true, "subtypes": [] }
]
```

L0 debug-карта: глиф footprint — `subtypes[].l0_map_symbol` (optional; city=`u`, village=`n`, underground_city=`g`; глифы subtypes комплекса задаются его рецептами). SoT identity = строка `named_locations`, не pack. Контракт overlay — [`tz_pack_ascii_render.md`](./tz_pack_ascii_render.md) § L0 identity. Специализация поселения (`extract` / `farm` / …) — **не** этот subtype и не глиф; SoT [`tz_city_generation.md`](./tz_city_generation.md) §1.2. NL района: `system_location_subtype` = `district_subtype` чертежа (`extract`, `culture`, …), не `civic`.

`porch` и `entrance_steps` — субтипы `room` с `is_outdoor` override на уровне `NamedLocation` (поле `is_outdoor` на записи, не из реестра). `entrance_steps` дополнительно имеет `is_transit=true`.

- `system_type` — immutable ключ движка; `display_type` — редактируемое имя; N+1 — пользователь добавляет свои типы
- `is_outdoor: true` — применяются weather, travel_ticks, danger_level, terrain-правила
- `is_outdoor: false` — indoor: нет weather, навигация через `location_passages`, ячейки типа floor/wall/door
- `border_category` — граничные ячейки локации должны быть этой terrain_category
- `subtypes[].l0_map_symbol` — world-overlay: отсутствие поля или `null` наследуют
  символ engine-subtype; строка из ровно одного символа переопределяет его.
  `null` не отключает отображение. POJO допускает `None`; ограничение длины
  применяется только к строке. Контракт сохраняется после normalize → JSON → read.
- `is_public` / `is_forbidden` — живут на `building`; на `room` — переопределения для конкретных комнат
- Пользователь добавляет кастомные типы на любом уровне
- `settlement` может быть корнем (`parent_location_uid = null`) либо находиться
  под `territory` или `region`. Непустой world-список `parent_types` заменяет
  engine-список целиком; отсутствие или `[]` сохраняют engine-список согласно
  действующему overlay. Разрешение родителя не создаёт связь автоматически,
  не меняет linked list каскада и не добавляет наследование footprint от родителя.

**Правила валидации:**
- `named_locations.parent.location_type` обязан входить в `child.location_type_registry.parent_types`
- `location_subtype` обязан существовать в `location_type_registry[location_type].subtypes`
- `room` без `building`-родителя — невалидно
- **`geographic`** — map anchor; **не** обязан иметь детей в иерархии settlement; может быть корнем (`parent_types` включает `null`) или child territory
- **`geographic.river`** — **optional** имя русла; polyline / bed — `ConnectionEdge` (`location_uid` может быть `null`)
- **`climate_pole`** — max 1 manual на мир (validator); отдельный type, не subtype `geographic`
- **Три оси city generate** (не смешивать ключи): морфология поселения (`city`/`village`/…) ≠ **специализация** на шаблоне поселения (`extract`/`farm`/…) ≠ `district_type` (ткань) ≠ `district_subtype` (те же ключи, что специализация; NL района) ≠ `structure_type` библиотеки. Subtype **здания** в этом реестре (`residential`/…) — только дерево NL. Ранг размера (`small`/`medium`/`large`) — **LOC-T-2**, не морфология. SoT: [`tz_city_generation.md`](./tz_city_generation.md) §1.1–§1.2

### Import wire: `system_location_type` vs `system_location_subtype` (**LOC-T-1**)

Мастер не обязан писать оба поля, если subtype однозначно задаёт type. SQL `named_locations.system_location_type` остаётся **NOT NULL** — fill на import, не nullable persist.

Реестр для lookup: `location_types(world)` = world overlay **`merged_with_engine()`**. `canonical_engine()` без world **недостаточен** (N+1 subtype мира может быть уникальным или создать коллизию).

| Wire | Поведение |
|---|---|
| type есть, subtype omit | OK (`region`, `continent`, `climate_pole`, …) |
| type + subtype | subtype обязан принадлежать **этому** type; иначе 422 |
| type omit, subtype есть | ровно **один** owner-type в merged-реестре → fill этим type; 0 или 2+ owner → 422 |
| оба omit | 422 |
| legacy `system_location_type: "city"` (subtype omit) | остаётся валидным (`_LEGACY_FOOTPRINT_SYSTEM_TYPES`); не требовать subtype |

**Не выводить type** из `system_settlement_size` и не из `parent_location_uid`. Ранг `small` ≠ морфология. Subtype `village` ≠ size (LOC-T-2).

**Неуникальные subtype (канон engine):** `mountain` и `island` живут и на `territory`, и на `geographic`. Без явного type → **422**. `city` уникален у `settlement`. World N+1 может сделать уникальный ключ коллизией (тогда тоже 422, пока type не указан явно) или добавить уникальный subtype (тогда infer работает).

Слой: typed helper на `WorldLocationTypeRegistry` + fill в import/`NamedLocationService` (world уже в bundle до `locations`). **Не** в генераторах. **Не** `world.fetch` внутри Pydantic-модели. `normalize_world` локации не трогает — это не world-slice.

Код ⬜ — план: [`.cursor/plans/infer-location-type-from-subtype-done.md`](../.cursor/plans/infer-location-type-from-subtype-done.md).

### Вертикальное наложение локаций

Две named_locations могут иметь одинаковый (x,y) footprint, но **разный занятый интервал Z с запасом** — это валидно. Каждая ячейка `(x, y, z)` уникальна и принадлежит ровно одной named_location.

```
Наземный город:    pin map_z=0    → location_uid = "city_surface"
Подземный город:   pin map_z=-83  → location_uid = "city_underground"
```

Числа пина — **пример** при каноне `settlement_z_above=32`, `map_subsurface_depth=0`: volume наземного `[0, 32]`, подземного `[-83, -51]`; пустых клеток между интервалами 50. `|Δmap_z| = 50` **не** достаточный зазор (см. **LOC-T-3** ниже).

- `named_locations.state_uid` — отдельное поле на каждой; наземный и подземный город могут принадлежать разным государствам
- Вход с поверхности в подземный город — `location_entry_points` на z входного этажа поверхности с `leads_to_level_uid` подземного города
- Нарративный пример: оккупированная поверхность (государство A) + подземное сопротивление (государство B) — полностью в рамках схемы, если объёмы проходят **LOC-T-3**

### Разведение поселений (**LOC-T-3**)

Два **settlement map-site** (`is_settlement_map_site`: корень поселения, не district/building/geographic) не могут занимать один и тот же объём и не могут стоять **вплотную**. Сверяем AABB `territory_volume` (тот же, что pack WP-21 / `territory_volume_for_location`), не пины и не `deck` района.

`deck` района — packing внутри одного города ([`tz_city_generation.md`](./tz_city_generation.md) §9.2). Не ярус мира, не этот предикат, не climate z-band.

**Объём.** XY — settlement fine footprint (`settlement_fine_rect` → inclusive AABB). Z — от пина: `z0 = max(world_z_min, pin_z − n_base)`, `z1 = pin_z + settlement_z_above`. Omit `map_z` = pin 0. Канон: `n_base` ← `map_subsurface_depth` (default 0), `settlement_z_above=32` (`TerritoryVolumePolicy`).

**Зазор.** Границы AABB **включительные**. Пустые клетки между интервалами оси: если A левее B и интервалы не пересекаются — `x0_B − x1_A − 1`; пересечение или касание граней → `0`. Встык (0 пустых) запрещён на той оси, где требуемый запас > 0.

| Ось | POJO (`TerritoryVolumePolicy`) | Default | Смысл |
|---|---|---|---|
| XY | `min_settlement_separation_xy` | **1** | ≥1 пустая fine-клетка между footprint; встык нельзя |
| Z | `min_settlement_separation_z` | **50** | ≥50 пустых клеток между занятыми интервалами Z |

N+1: overlay тех же полей на политике мира, если задана; иначе `canonical_defaults()`. Литералы `50` / `1` в import/generate **запрещены** (`dataModel-no-hardcode`).

**Предикат (separating axis).** Конфликт, если после запаса пересекаются **X и Y и Z**:

```
separated_x = empty_x >= min_xy   # то же для y, z с min_z
conflict    = not separated_x and not separated_y and not separated_z
```

Один разделённый оси достаточно: соседи по XY на одном `map_z` — ок при `empty_xy ≥ 1`; co-located (один footprint XY) — ок при `empty_z ≥ 50`. Pack-тайл (макро / light) **не** единица разведения: два поселения на одном `Gx,Gy` при достаточном Z-зазоре — норма WP-21.

**Пин ≠ зазор.** При `n_base=0`, `settlement_z_above=32` наземный pin 0 занимает `[0, 32]`. Чтобы подземный/верхний прошёл порог 50, его `z0` (ниже) или `z1` (выше) должен отстоять на `1 + 50` от чужого интервала: верхний pin ≥ `32 + 51` = **83**, не `+50`.

**Гейт.** Мир **создаётся** (import 200, не 422). Обе строки `named_locations` пишутся. Столкновение — **ERROR** в sink [`tz_logging.md`](./tz_logging.md) `jsonValidation` / `resolve`. Не HTTP 422.

Текст **и** `extra` — одна пара на событие. Префикс `json_validation | settlement_volume_separation`. Обязательно **uid, размер, z** обоих; без этого лог неполный.

| Ключ | Что |
|---|---|
| `winner_uid` / `loser_uid` | `location_uid` |
| `winner_name` / `loser_name` | `display_name` |
| `winner_subtype` / `loser_subtype` | морфология (`city` / `village` / …) |
| `winner_size` / `loser_size` | ранг (`small` / `medium` / `large`; omit → resolved `medium`) |
| `winner_side_fine` / `loser_side_fine` | `footprint_side_fine` |
| `winner_map_z` / `loser_map_z` | пин (omit → 0) |
| `winner_z0` `winner_z1` / `loser_z0` `loser_z1` | занятый интервал volume |
| `empty_x` `empty_y` `empty_z` | пустые клетки между AABB |
| `min_xy` `min_z` | порог из POJO |
| `reason` | `footprint` \| `declaration_order` |

Пример текста (числа с полей, не литералы в коде):

```text
json_validation | settlement_volume_separation winner=loc-city-ironhold-002 loser=loc-city-amberport-002 reason=declaration_order size=city/medium side=2000 vs city/medium side=2000 map_z=0 volume_z=[0,32] vs map_z=0 volume_z=[0,32] empty_xy=0 empty_z=0 min_xy=1 min_z=50
```

**Приоритет (occupancy, не удаление строки):**

1. **Большее** — больше `footprint_side_fine` (абсолют, морфология×ранг×`fine_cells_per_map_cell`, тот же helper generate). Не ранг в одиночку: `city`+`small` (1000) больше `village`+`large` после пола 1000? равны → п.2. `city`+`medium` (2000) бьёт любой 1000.
2. Одинаковая сторона — **первее в `locations[]`** (меньший индекс bundle). Не `location_uid`, не `created_at`.

Жадный выбор: сортировка победитель-первый, затем посадка; следующий **проигрывает карту**, если его AABB+запас конфликтует с уже принятым. Проигравший: пин в SQL как у мастера; **не** L0 `location_pin`, **не** `territory` mask, **не** C11/C23, пока пин не разведут. Клетка `(x,y,z)` — один occupant.

Create/update одной строки против уже лежащих в мире — тот же предикат и лог; новая строка пишется; occupancy пересчитывается. Bake **не** второй tie-break и не `location_uid`. Не-settlement — leftover WP-21 warning.

**Не этот контракт:** дети одного поселения (district/building) внутри родительского volume; один город на нескольких макро-тайлах (C29).

---

## Terrain

### Open-land hills (L2, overlay локации)

Не mask domain. Helper + consumers — [`tz_world_pack_storage.md`](./tz_world_pack_storage.md) § L2 open-land hills.

**Resolve (locked):** POJO `canonical_defaults` → настройки мира (`terrain_masks.default_plains` / `default_forests`) → **настройки локации перекрывают мир**.

Overlay холмов локации — отдельный целевой контракт, **не существующая
колонка `named_locations`**: в `0001_initial.sql` и DB-модели `hills` нет.
Этот план не добавляет хранение hills. Предполагаемый `IgnoreOnWire` JSON
не тот же объект, что `default_plains.hills`: на локации это карта
`{plains?, forest?}`, внутри — те же ключи POJO (`min_spacing`, `radius`,
`height`, `shapes`). Ключа нет → не автозаполняем. Частичный объект:
только указанные поля. Цепочка parent, если у ребёнка ключа нет.

Пример (только то, что мастер хочет сменить):

```json
"hills": {
  "plains": { "min_spacing": 2000 }
}
```

Применяется к meter-клеткам **внутри объёма** этой локации (и потомков, пока свой overlay не задан). Indoor без outdoor volume — no-op.

---

### `worlds.danger_level_registry` (N+1)

Владелец семантики реестра — **Locations** (явно установлен 2026-11-14 по поручению пользователя). Locations определяет identity `system_danger`, числовой порядок `priority` и смысл сравнения опасности ячеек/маршрутов. Terrain и определения состояний используют ссылки на этот реестр; Source владеет только versioning/proof, Artifacts — хранением. Это назначение ответственности не объявляет существующим typed CRUD или DAG-контракт и не вводит новый runtime-модуль.

```json
[
  { "system_danger": "none",   "display_danger": "Безопасно", "priority": 0 },
  { "system_danger": "low",    "display_danger": "Низкая",    "priority": 1 },
  { "system_danger": "medium", "display_danger": "Средняя",   "priority": 2 },
  { "system_danger": "high",   "display_danger": "Высокая",   "priority": 3 }
]
```

`priority` — числовой порядок; движок вычисляет `danger_level` маршрута через `max(segment.priority)`.  
N+1: пользователь добавляет кастомные уровни (sci-fi: `"irradiated"` priority=2, `"lethal"` priority=4).

---

### `worlds.terrain_category_registry` (N+1)
```json
[
  { "system_category": "solid",   "passable": true,  "jumpable": false, "climbable": false, "breakable": false },
  { "system_category": "liquid",  "passable": false, "jumpable": false, "climbable": false, "breakable": false },
  { "system_category": "aerial",  "passable": false, "jumpable": false, "climbable": false, "breakable": false },
  { "system_category": "crevice", "passable": false, "jumpable": true,  "climbable": false, "breakable": false },
  { "system_category": "barrier", "passable": false, "jumpable": false, "climbable": true,  "breakable": true  }
]
```
`underground` убран — ячейка при z < 0 уже физически под землёй; категория дублировала z.
- `passable: false` → непроходимо без спец. способности (`terrain_access`)
- `jumpable: true` → jump action через gap_width; `aerial` terrain_access обходит все категории
- `climbable: true` → climb action; возможна без спец. способности, модифицируется статами
- `breakable: true` → break/destroy action; `map_cells.system_terrain` → `"rubble"`; `cell_state` → `"destroyed"`; `cell_material` не меняется; если `is_structural=true` → движок пересчитывает структурную целостность здания

**Структурная целостность здания:**
```
total_structural   = COUNT(map_cells WHERE location_uid=X AND is_structural=true AND system_terrain != "rubble")
avg_strength       = AVG(material_registry[cell_material].structural_strength
                         for is_structural=true AND system_terrain != "rubble" cells)
collapse_threshold = max(1, round(total_structural × avg_strength))
destroyed_count    = COUNT(map_cells WHERE location_uid=X AND is_structural=true AND system_terrain = "rubble")

if destroyed_count >= collapse_threshold:
    → все ячейки location_uid выше foundation z → "rubble"
    → location_state: "destroyed"
    → урон персонажам внутри (fall_formula × g)
else:
    → локальный расчёт: ячейки над разрушенной без боковой опоры → "rubble"
```
`structural_strength` default при создании нового материала = `0.1` (консервативный).

### `worlds.material_registry` (N+1)

Библиотека defaults подключается автоматически: при полном импорте отсутствующий
реестр или `[]` дают канонический реестр. Частичный список дополняется по
`system_material`; явно указанные поля мира переопределяют канон, отсутствующие
поля совпавшей записи наследуют канон. N+1 материалы добавляются к библиотеке.
Полный результат сохраняется в мире; runtime использует ту же семантику.
Подробный контракт import/partial update — `tz_json_validation.md`, раздел WorldSlice.

**`material_category`** — фиксированный enum движка, **не расширяется пользователем**. Движок строит физику на этих трёх категориях:

| `material_category` | Физика движка |
|---|---|
| `solid` | падает если `g > 0` и нет опоры снизу; всплывает если `density < liquid.density`; горит если `flammable`; замерзает если `freezable`; разрушается кислотой если `corrodible`; плавится от жара если `meltable`; добывается если `mineable`; имеет прозрачность `transparent` процентов (0 — непрозрачен, 100 — полностью прозрачен) |
| `liquid` | течёт вниз по z; слоение: более плотная жидкость опускается ниже; утопание; температурный урон если `temp_damage`; блокирует видимость если `vision_block` |
| `gas` | движение по z определяется `density` относительно соседей: тяжелее → оседает вниз, легче → поднимается; блокирует видимость если `vision_block`; токсичность если `temp_damage` |

Конкретные материалы — N+1; пользователь добавляет любые, указывая **одну из трёх** фиксированных категорий.  
При создании материала пользователем — дефолты если поле не указано:

| Поле | Default | Логика |
|---|---|---|
| `flammable` | `false` | только явно горючие материалы горят |
| `freezable` | `false` | только явно замерзаемые замерзают |
| `corrodible` | `true` | большинство материалов поддаются коррозии |
| `meltable` | `false` | только явно плавкие плавятся |
| `mineable` | `false` | только явно добываемые добываются |
| `transparent` | `0` | материал непрозрачен по умолчанию |

В БД все поля всегда хранятся явно — пустых значений нет.

```json
[
  { "system_material": "stone",     "display_name": "Камень",        "glossary_ref": null, "material_category": "solid",  "tags": ["construction", "mineral"],          "use_type": ["wall", "floor", "column"], "economic_tier": "standard", "hardness": 3, "density": 250, "structural_strength": 0.8,  "flammable": false, "freezable": false, "corrodible": true,  "meltable": false, "mineable": true,  "transparent": 0, "components": null },
  { "system_material": "wood",      "display_name": "Дерево",        "glossary_ref": null, "material_category": "solid",  "tags": ["construction", "organic"],           "use_type": ["wall", "floor", "door", "railing"], "economic_tier": "basic", "hardness": 2, "density": 60,  "structural_strength": 0.3,  "flammable": true,  "freezable": false, "corrodible": true,  "meltable": false, "mineable": false, "transparent": 0, "components": null },
  { "system_material": "iron",      "display_name": "Железо",        "glossary_ref": null, "material_category": "solid",  "tags": ["metal", "mineral"],                  "use_type": ["wall", "door", "gate", "railing"], "economic_tier": "standard", "hardness": 4, "density": 800, "structural_strength": 0.9,  "flammable": false, "freezable": false, "corrodible": true,  "meltable": true,  "mineable": false, "transparent": 0, "components": null },
  { "system_material": "earth",     "display_name": "Земля",         "glossary_ref": null, "material_category": "solid",  "tags": ["raw", "mineral"],                    "use_type": ["floor"], "economic_tier": "poor", "hardness": 1, "density": 150, "structural_strength": 0.2,  "flammable": false, "freezable": false, "corrodible": true,  "meltable": false, "mineable": true,  "transparent": 0, "components": null },
  { "system_material": "crystal",   "display_name": "Кристалл",      "glossary_ref": null, "material_category": "solid",  "tags": ["mineral", "magic"],                  "use_type": ["wall", "floor"], "economic_tier": "premium", "hardness": 3, "density": 260, "structural_strength": 0.4,  "flammable": false, "freezable": false, "corrodible": false, "meltable": false, "mineable": false, "transparent": 100, "components": null },
  { "system_material": "water",     "display_name": "Вода",          "glossary_ref": null, "material_category": "liquid", "tags": [],                                    "use_type": [], "economic_tier": null, "hardness": null, "density": 100, "structural_strength": null, "flammable": false, "freezable": true,  "corrodible": false, "meltable": false, "temp_damage": false, "vision_block": false, "components": null },
  { "system_material": "lava",      "display_name": "Лава",          "glossary_ref": null, "material_category": "liquid", "tags": [],                                    "use_type": [], "economic_tier": null, "hardness": null, "density": 270, "structural_strength": null, "flammable": false, "freezable": false, "corrodible": false, "meltable": false, "temp_damage": true,  "vision_block": false, "components": null },
  { "system_material": "air",       "display_name": "Воздух",        "glossary_ref": null, "material_category": "gas",    "tags": [],                                    "use_type": [], "economic_tier": null, "hardness": null, "density": 1,   "structural_strength": null, "flammable": false, "freezable": false, "corrodible": false, "meltable": false, "temp_damage": false, "vision_block": false, "components": null },
  { "system_material": "smoke",     "display_name": "Дым",           "glossary_ref": null, "material_category": "gas",    "tags": [],                                    "use_type": [], "economic_tier": null, "hardness": null, "density": 2,   "structural_strength": null, "flammable": false, "freezable": false, "corrodible": false, "meltable": false, "temp_damage": false, "vision_block": true,  "components": null },
  { "system_material": "toxic_gas", "display_name": "Токсичный газ", "glossary_ref": null, "material_category": "gas",    "tags": [],                                    "use_type": [], "economic_tier": null, "hardness": null, "density": 3,   "structural_strength": null, "flammable": true,  "freezable": false, "corrodible": false, "meltable": false, "temp_damage": true,  "vision_block": true,  "components": null }
]
```

### `worlds.terrain_registry` (N+1)

Для L2 на записи также: `hills: HillPolicy | None`,
`supports_open_land_grade: bool = False`,
`open_land_profile: Literal["plains", "forest"] | None = None`.
Допуск требует явно выбранного профиля; при выключенном допуске профиль отсутствует.
Физическая `terrain_category` сохраняет свой смысл. Контракт и transitional
источник builtin hills — `tz_world_pack_storage.md` § L2 open-land hills.

Как у material_registry: автоматическое подключение канонической библиотеки и
overlay явно указанных world-полей по `system_terrain`. Канонические shore_*
доступны defaults гидрологии без повторения их определений в fixture.
Явный `[]` подключает канон, а отсутствие ключа при partial update не меняет мир.

Структурный тип ячейки. `cell_material` на `map_cells` указывает из чего сделан. `has_state: true` — ячейка имеет динамическое состояние.

```json
[
  { "system_terrain": "plains",      "glossary_ref": "terrain_plains",      "terrain_category": "solid",   "travel_modifier": 1.5, "danger_level": "none",   "has_state": false, "default_state": null,     "default_material": "earth"  },
  { "system_terrain": "forest",      "glossary_ref": "terrain_forest",      "terrain_category": "solid",   "travel_modifier": 2.5, "danger_level": "medium", "has_state": false, "default_state": null,     "default_material": "wood"   },
  { "system_terrain": "liquid_body", "glossary_ref": "terrain_liquid_body", "terrain_category": "liquid",  "travel_modifier": null,"danger_level": "high",   "has_state": false, "default_state": null,     "default_material": "water"  },
  { "system_terrain": "crevice",     "glossary_ref": "terrain_crevice",     "terrain_category": "crevice", "travel_modifier": null,"danger_level": "high",   "has_state": false, "default_state": null,     "default_material": "stone", "gap_width": 2 },
  { "system_terrain": "floor",       "glossary_ref": "terrain_floor",       "terrain_category": "solid",   "travel_modifier": 1.0, "danger_level": "none",   "has_state": false, "default_state": null,     "default_material": null     },
  { "system_terrain": "roof",        "glossary_ref": "terrain_roof",        "terrain_category": "solid",   "travel_modifier": 1.0, "danger_level": "none",   "has_state": false, "default_state": null,     "default_material": null     },
  { "system_terrain": "wall",        "glossary_ref": "terrain_wall",        "terrain_category": "barrier", "travel_modifier": null,"danger_level": "none",   "has_state": false, "default_state": null,     "default_material": null     },
  { "system_terrain": "door",        "glossary_ref": "terrain_door",        "terrain_category": "barrier", "travel_modifier": null,"danger_level": "none",   "has_state": true,  "default_state": "closed", "default_material": null     },
  { "system_terrain": "gate",        "glossary_ref": "terrain_gate",        "terrain_category": "barrier", "travel_modifier": null,"danger_level": "none",   "has_state": true,  "default_state": "closed", "default_material": null     },
  { "system_terrain": "window",      "glossary_ref": "terrain_window",      "terrain_category": "barrier", "travel_modifier": null,"danger_level": "none",   "has_state": true,  "default_state": "closed", "default_material": null     },
  { "system_terrain": "open_space",  "glossary_ref": "terrain_open_space",  "terrain_category": "aerial",  "travel_modifier": null,"danger_level": "none",   "has_state": false, "default_state": null,     "default_material": null     },
  { "system_terrain": "rubble",      "glossary_ref": "terrain_rubble",      "terrain_category": "solid",   "travel_modifier": 2.0, "danger_level": "low",    "has_state": false, "default_state": null,     "default_material": null     }
]
```

**Эффективный материал:**
```
effective_material = cell_material ?? terrain_registry[terrain].default_material
```
Если оба null — движок считает ячейку non-flammable, non-mineable. Interior terrain (floor, wall, door, gate, window) — материал всегда задаётся явно при генерации здания; `default_material: null`. Outdoor terrain — резолвится через `default_material` (forest → wood → flammable: true; liquid_body → water → flammable: false). Пользователь может переопределить liquid_body с `cell_material = "oil"` — тогда водоём горит.

`roof` vs `floor`: оба solid, проходимы. `floor` — indoor; `roof` — внешняя поверхность, открыта погоде. Без `roof`-ячейки на верхнем z здания — крыша отсутствует, `open_space` выше.  
**Потолок** — не terrain type. Потолок комнаты = нижняя грань solid-ячейки на z+1. Имплицитен в 3D-сетке.

`has_state: true` — terrain нативно интерактивен (door, gate, window); при создании ячейки движок вставляет запись в `cell_states` с `system_state = default_state`.  
Fallback: если `cell_states` пуст для `has_state: true` ячейки — движок использует `default_state` из реестра и логирует WARNING. Environmental-состояния (пожар, затопление, разрушение) — в `cell_states` для **любой** ячейки независимо от `has_state`.

- `travel_modifier: null` → непроходимо по умолчанию; `display_terrain` из `lore_registry` по `glossary_ref`
- Переопределения на уровне ячейки: `map_cells.travel_modifier_override`, `danger_level_override`, `gap_width_override`

**Эффективный модификатор:**
```
base_modifier      = map_cells.travel_modifier_override ?? terrain_registry[terrain].travel_modifier
state_delta        = Σ(cell_state_registry[s].travel_modifier_delta
                       for s in active_cell_states WHERE travel_modifier_delta IS NOT NULL)
effective_modifier = base_modifier + state_delta   -- если base_modifier = null → остаётся null (terrain непроходим)

effective_danger_level = max(
  map_cells.danger_level_override ?? terrain_registry[terrain].danger_level,
  max(cell_state_registry[s].danger_level for s in active_cell_states WHERE danger_level IS NOT NULL)
)  -- сравнение через danger_level_registry.priority
```

### `cell_states` — состояния ячеек

```sql
cell_states (
  id,
  world_uid,
  x, y, z,        -- composite ref → map_cells (world_uid, x, y, z)
  system_state,   -- ref → worlds.cell_state_registry
  display_state,
  started_at,     -- игровое время; nullable = с начала мира
  ended_at        -- nullable = активное состояние
)
INDEX (world_uid, x, y, z)
```

- Одна ячейка может иметь несколько одновременных состояний (дверь `broken` + `burning`)
- Активные = `ended_at IS NULL`; история сохраняется для нарратива
- Работает для любой ячейки — не только `has_state: true` terrain
- Soft ref → `map_cells`: orphan-tolerant. В штатном флоу orphan невозможен — событие на ячейке требует присутствия персонажа, которое гарантирует инициализацию `map_cells`.
- Orphan recovery (аномальный случай):
  ```
  similar_neighbors   = COUNT(map_cells WHERE system_terrain = orphan_terrain
                              AND distance(x,y,z) <= 1 AND world_uid = orphan.world_uid)
  substitution_chance = min(similar_neighbors / 4, 1.0)

  roll < substitution_chance → перенос cell_state на ближайшую похожую ячейку; лог INFO
  roll >= substitution_chance → состояние игнорируется; лог WARNING
  ```

### `worlds.cell_state_registry` (N+1)

```json
[
  { "system_state": "open",      "display_state": "Открыто",    "state_category": "interactive",   "travel_modifier_delta": null, "danger_level": null   },
  { "system_state": "closed",    "display_state": "Закрыто",    "state_category": "interactive",   "travel_modifier_delta": null, "danger_level": null   },
  { "system_state": "locked",    "display_state": "Заперто",    "state_category": "interactive",   "travel_modifier_delta": null, "danger_level": null   },
  { "system_state": "broken",    "display_state": "Сломано",    "state_category": "interactive",   "travel_modifier_delta": null, "danger_level": null   },
  { "system_state": "boarded",   "display_state": "Заколочено", "state_category": "interactive",   "travel_modifier_delta": null, "danger_level": null   },
  { "system_state": "damaged",   "display_state": "Повреждено", "state_category": "environmental", "travel_modifier_delta": 0.3,  "danger_level": null   },
  { "system_state": "burning",   "display_state": "Горит",      "state_category": "environmental", "travel_modifier_delta": 1.0,  "danger_level": "high" },
  { "system_state": "flooded",   "display_state": "Затоплено",  "state_category": "environmental", "travel_modifier_delta": 0.5,  "danger_level": "low"  },
  { "system_state": "collapsed", "display_state": "Обрушено",   "state_category": "environmental", "travel_modifier_delta": null, "danger_level": "low"  },
  { "system_state": "destroyed", "display_state": "Разрушено",  "state_category": "environmental", "travel_modifier_delta": null, "danger_level": null   }
]
```

`travel_modifier_delta` — аддитивная добавка к `base_modifier`; null = нет механического эффекта (fallback = 0)  
`danger_level` — ref → `worlds.danger_level_registry`; null = не меняет danger ячейки  
`state_category: "interactive"` — нативный для конкретного terrain type (door, window); проходимость управляется движком отдельно  
`state_category: "environmental"` — любая ячейка; пожар, потоп, радиация, магическое проклятие  
Пользователь добавляет свои через N+1 (sci-fi: `irradiated`, `depressurized`; fantasy: `cursed`)

---

### Проходимость (terrain_access)

Три источника; движок агрегирует:
```
character_terrain_access = union(race.terrain_access, active_perks[].terrain_access, equipped_items[].terrain_access)
can_traverse(category)   = category.passable OR category IN character_terrain_access
```

**Прыжок через расщелину** (jumpable=true):
```
effective_gap_width = map_cells.gap_width_override ?? terrain_registry[terrain].gap_width
jump_result         = jump_formula(character_stats)    -- из worlds.action_formulas; null = отключено
```
- `jump_result >= effective_gap_width` → перепрыгивает
- `jump_result < gap_width` → assessment event ("персонаж оценивает как невозможный"); попытка доступна → падение → `fall_formula`
- NPC решает через `system_npc_goal` + `system_traits`
- `aerial` terrain_access → обходит расщелину без прыжка

### Magma antipode — переход через планету (M-3)

> Edge case **круглой планеты**. Генерация magma band и `antipode_xy` — [tz_terrain_generation.md § Planet topology](tz_terrain_generation.md#planet-topology-круглая-планета-voxel-grid). **Impl ⬜** после TR-1; не блокирует vertical slice.

Movement resolver обрабатывает **technical teleport** при пробое magma band — не magic teleport и не fall-through void.

**Нормальное вертикальное движение (outdoor):**

| Intent | Δz | Условие |
|---|---|---|
| «глубже» / down | −1 | target cell существует, проходима |
| «выше» / up | +1 | target cell существует, проходима |

**Magma band (сторона A):** те же правила в колонке `(gx, gy)`; все cells band = `system_terrain: magma`.

**Trigger `magma_antipode_teleport`:**

```
IF cell at (gx, gy, z) is magma
AND z == z_magma_bottom(gx, gy)
AND (intent == deeper OR target z-1 has no map_cell)
THEN
  (gx', gy') = antipode_xy(gx, gy, world_bounds)
  z'         = z_magma_bottom(gx', gy')
  position   = (gx', gy', z')
  emit       magma_antipode_crossing
  apply      vertical_intent_flip = true   // до выхода из magma band на B
```

**±z flip (утверждено):** после teleport игрок логически «вышел на другую сторону планеты». Пока `z ≤ z_magma_top(gx', gy')` на antipode:

| Intent игрока | На стороне A (до bottom) | На стороне B (после teleport) |
|---|---|---|
| «глубже» | Δz **−1** | Δz **+1** (к surface antipode) |
| «выше» | Δz **+1** | Δz **−1** |

Когда `z > z_magma_top(gx', gy')` — flip снимается, обычная семантика z.

**Pathfinding:** A* не строит рёбра в void под `z_magma_bottom`. Единственный выход вниз с bottom — `magma_antipode_teleport`. Обратный путь (surface B → magma → bottom B → teleport → magma A) — симметричное правило при достижении bottom B.

**Narration:** `magma_antipode_crossing` — отдельный payload для LLM (`from`, `to`, optional heat/damage); не смешивать с `location_passages` / magic `access_mechanic: teleport`.

---

## Точки входа

### `location_entry_points` — прежняя схема

**Целевой SoT:** [переходы](./tz_location_transitions.md) §2–§4, §8.1.
Схема и правила чтения ниже — legacy до переключения callers. Новые входы —
Transition с builtin `main_entrance`/`service_entrance` через `behaves_as`;
`destination_side.owner` — входимая локация, отдельной оси `entry_role` нет.
Стороны — `transition_sides`; внешнее пространство может быть `surface`
без NL. Parent/child не требуется. Discovery, pathfinding и выбор входа —
контекст движка, вне текущей миграции генератора.
Таблица удаляется после переключения callers.

```sql
location_entry_points (
  entry_uid,
  location_uid,                -- FK → named_locations; к какой локации относится вход
  x, y, z,                    -- координата ячейки в map_cells (физическая позиция входа)
  leads_to_level_uid,          -- nullable FK → location_levels; куда попадаем; null = входной этаж (z_offset=0), не surface terrain
  entry_role,                  -- 'front' | 'service'; SoT: tz_settlement_outdoor C20. Колонки в SQL ещё нет — при impl
  display_name,                -- "Северные ворота", "Пролом в стене"
  entry_difficulty_override,   -- nullable int 0–100
  guard_level_override,        -- nullable int 0–100
  is_discovered,               -- туман войны
  is_accessible,               -- управляется движком
  glossary_ref, tag_refs
)
```

**Effective значения:**
```
effective_entry_difficulty = entry_point.entry_difficulty_override ?? location.entry_difficulty ?? 0
effective_guard_level      = entry_point.guard_level_override      ?? location.guard_level      ?? 0
```

**Семантика:**
- `entry_difficulty` — физическое препятствие: стены, засов, узкий лаз; action-путь: climbing, lockpick
- `guard_level` — охраняемость: стража, ловушки, барьер; action-путь: stealth, social, combat
- `effective = 0` → обычное передвижение без action
- `leads_to_level_uid = null` → входной этаж здания (`z_offset=0` / [`tz_settlement_outdoor.md`](./tz_settlement_outdoor.md) **C17**). **Не** `min(z) ≥ terrain` у клетки входа — вход может быть под землёй.
- `entry_role`: `front` (парадный, ≥1 на здание) / `service` (чёрный, ≥0). Default путь — объявленные входы, предпочтение `front`. Ad-hoc не запрещён (**C20**).

**Pathfinding:**
- К локации → ближайший `is_discovered AND is_accessible` entry point → A* цель по (x, y, z)
- Несколько известных entry points → движок передаёт все варианты с difficulty/guard_level; выбор за игроком/NPC
- Нет известных entry points → A* по центроиду ячеек локации; z = среднее z всех ячеек (outdoor territory)
- Ad-hoc (перелезть стену, окно другого этажа) — не обязан быть в этой таблице заранее. Клетка + action; см. [`tz_settlement_outdoor.md`](./tz_settlement_outdoor.md) O3. После успеха можно **добавить** entry.

---

## Дороги

> Модель дорог перенесена в [tz_structure_connections.md](tz_structure_connections.md).  
> `worlds.road_type_registry` и таблица `roads` упразднены — заменены графом `ConnectionNode` / `ConnectionEdge`.  
> `travel_modifier` вычисляется из `road_settings.base_travel_modifier`, `economic_tier_registry.road_tier_bonus` и `edge.condition` — см. раздел 3.7 в `tz_structure_connections.md`.

### Маршрутный отчёт LLM

Движок считает оба варианта, LLM не навигирует граф самостоятельно:
```json
{
  "direct": { "terrain_sequence": ["plains","forest","swamp"], "danger_level": "high", "travel_ticks": 24 },
  "road":   { "waypoints": ["Деревня","Перекрёсток","Столица"], "road_names": ["Тракт"], "danger_level": "low", "travel_ticks": 16 }
}
```
`danger_level` маршрута = максимальный по всем сегментам пути.

---

## Внутренние пространства (interior)

Локации с `is_outdoor: false` (building, room) — в той же 3D-системе координат что и terrain. Ячейки `map_cells` с `location_uid` образуют физическое пространство уровня.

**Правило `map_cells.location_uid` для interior:**

| Ячейка | `location_uid` | Логика |
|---|---|---|
| wall, roof, `is_structural=true` | **building** | несущие и общие элементы; граница между комнатами |
| floor/потолок комнаты | **room** | физическая граница конкретной комнаты |
| open_space внутри здания | **building** | не принадлежит ни одной комнате |

Здание — родитель. Комната — дочерний именованный объём. Физический объём здания = `map_cells WHERE location_uid = building_uid` + union всех `map_cells WHERE location_uid IN (child_room_uids)`.

`room.map_cells` — физическая граница комнаты: SceneContextBuilderNode запрашивает `WHERE location_uid = room_uid` чтобы знать размер и форму комнаты для scene context.

Structural integrity formula не меняется: `COUNT(map_cells WHERE location_uid = building_uid AND is_structural=true ...)` — несущие ячейки всегда принадлежат зданию.

### `location_levels` — уровни (этажи) локации
```sql
location_levels (
  level_uid,
  location_uid,   -- FK → named_locations ON DELETE CASCADE
  z,              -- int; глобальный абсолютный; тот же масштаб что map_cells.z (1 ед. = 3м)
  display_name,   -- "Подвал", "Первый этаж", "Крыша"
  is_accessible   -- bool; управляется движком
)
```
- `z` абсолютный в том же масштабе, что `map_cells.z`. Входной этаж (`z_offset=0`) = `building.map_z` улицы/двора этого поселения, **не** обязательно wilderness surface. Пример надземного дома: terrain 100 → входной этаж `z=100`, второй `103`, подвал `97`. Подземный город: улица на 28 → входной этаж тоже 28, даже если над ним скала/другой город.
- Размер уровня (ширина/высота) implicit из принадлежащих ему `map_cells` ячеек
- Локация без `location_levels` → только нарратив, без позиционирования

### `location_passages` — переходы между локациями

**Целевой SoT:** [`tz_location_transitions.md`](./tz_location_transitions.md).
Схема ниже описывает прежнее хранение, заменяемое единым Transition;
новые portal-контракты из неё не выводятся. Портал — один builtin-тип
с двумя реализациями (§3.4 целевого ТЗ): `graph` учитывает граф перемещения
и блокирующий маршрут специальный барьер; `coordinate` буквально
телепортирует между точками, игнорируя граф. Назначением может быть локация,
не только фиксированные xyz/node UID. Реализация и вид назначения — разные
понятия. Данные портала — SQL transitions, стороны — отдельная
transition_sides; правила прибытия и проекции назначения-локации
остаются вопросами §10 целевого ТЗ.

```sql
location_passages (
  passage_uid, world_uid,
  from_level_uid, from_x, from_y,   -- позиция входа (уровень + локальные координаты)
  to_level_uid,   to_x,   to_y,     -- позиция выхода
  is_bidirectional,
  passage_type,                     -- ref → worlds.passage_type_registry
  display_name,                     -- "Дубовая дверь", "Лестница на крышу", "Верёвка"
  glossary_ref, tag_refs
)
```
- Вертикальные переходы (лестница, верёвка): from_level.z ≠ to_level.z
- Горизонтальные (дверь, коридор): from_level.z = to_level.z
- Нет `travel_ticks` — interior-переходы логические, без временной стоимости

### `worlds.passage_type_registry` (N+1) — прежний реестр

Целевой реестр — `worlds.transition_type_registry` с обязательным
`behaves_as: TransitionType`, единый для проходов и входов
([SoT](./tz_location_transitions.md) §3.1).
Пример ниже — legacy, его поля не копируются в новый реестр.

```json
[
  { "system_type": "door",      "display_type": "Дверь"               },
  { "system_type": "doorway",   "display_type": "Дверной проём"       },
  { "system_type": "archway",   "display_type": "Арочный проём"       },
  { "system_type": "corridor",  "display_type": "Коридор"             },
  { "system_type": "staircase", "display_type": "Лестница"            },
  { "system_type": "ladder",    "display_type": "Лестница-стремянка"  },
  { "system_type": "rope",      "display_type": "Верёвка"             },
  { "system_type": "bridge",    "display_type": "Мост / переход"      },
  { "system_type": "portal",    "display_type": "Портал"              },
  { "system_type": "fall",      "display_type": "Провал"              }
]
```
`fall` — однонаправленный; создаётся движком при разрушении пола/появлении ямы в бою.

### `placement_type_registry` (глобальный фиксированный)

Движок строит физику размещения на этих типах. Не расширяется пользователем.

```json
[
  { "system_placement": "floor",          "default_takeable": true,  "needs_direction": false, "needs_parent": false },
  { "system_placement": "wall",           "default_takeable": true,  "needs_direction": true,  "needs_parent": false },
  { "system_placement": "ceiling",        "default_takeable": false, "needs_direction": false, "needs_parent": false },
  { "system_placement": "embedded_wall",  "default_takeable": false, "needs_direction": true,  "needs_parent": false },
  { "system_placement": "embedded_floor", "default_takeable": false, "needs_direction": false, "needs_parent": false },
  { "system_placement": "embedded_ceil",  "default_takeable": false, "needs_direction": false, "needs_parent": false },
  { "system_placement": "on_object",      "default_takeable": true,  "needs_direction": false, "needs_parent": true  }
]
```

`embedded_*` — вделано в поверхность (фреска, роспись, мозаика, витраж); не берётся, часть интерьера.  
`on_object` — на/в другом объекте; требует `parent_object_uid`.

### `location_objects` — статические объекты
```sql
location_objects (
  object_uid,
  level_uid,              -- FK → location_levels ON DELETE CASCADE
  display_name,           -- "Полка с книгами", "Картина «Закат»"
  x, y,                   -- локальная позиция внутри footprint уровня
  placement_type,         -- ref → placement_type_registry
  wall_direction,         -- nullable; "north"|"south"|"east"|"west"; для wall/embedded_wall
  height_offset,          -- nullable int; z-единицы над полом; для wall и ceiling объектов
  parent_object_uid,      -- nullable FK → location_objects; только для on_object
  display_as_group,       -- bool; true = LLM видит только display_name, дети скрыты до взаимодействия
  system_description, display_description,
  is_interactive,         -- bool
  is_takeable,            -- bool; дефолт из placement_type.default_takeable; можно переопределить
  item_uid,               -- nullable FK → items
  is_accessible           -- bool
)
```

**Логика рендеринга для LLM:**
```
Объекты без parent_object_uid (корневые):
  display_as_group = false → LLM видит объект + description сразу
  display_as_group = true  → LLM видит только display_name ("Полка с книгами")
    └─ дети (on_object) скрыты; раскрываются при is_interactive + действии игрока
```

Принцип: не грузить детей пока не нужно — тот же паттерн что lazy-инициализация map_cells.

**Пример LLM-контекста комнаты:**
```
north wall: "Закат над морем" (картина)
floor (2,1): Полка с книгами (интерактивна)
floor (3,1): Стойка с оружием (интерактивна)
embedded_floor: Мозаика с гербом (не берётся)
ceiling: Железная люстра
```

Игрок: "посмотрю что на полке" → движок достаёт детей по `parent_object_uid` → LLM получает список с названиями и описаниями.

`items.placement_types` (JSON array) — куда предмет CAN быть размещён; движок валидирует при создании `location_objects`.  
Примеры: картина `["wall","embedded_wall"]`; люстра `["ceiling"]`; книга `["floor","on_object"]`; мозаика `["embedded_floor"]`.

---

## Экономические уровни

### `worlds.economic_tier_registry` (N+1)

Универсальная шкала ценности — работает в любом сеттинге. `display_tier` пользователь переименовывает под мир (фэнтези: "Крестьянский/Благородный"; sci-fi: "Базовый имплант/Военная разработка").

```json
[
  { "system_tier": "poor",        "display_tier": "Хлам",          "base_value": 0    },
  { "system_tier": "basic",       "display_tier": "Базовый",        "base_value": 1    },
  { "system_tier": "standard",    "display_tier": "Стандартный",    "base_value": 10   },
  { "system_tier": "quality",     "display_tier": "Качественный",   "base_value": 100  },
  { "system_tier": "premium",     "display_tier": "Премиальный",    "base_value": 500  },
  { "system_tier": "exceptional", "display_tier": "Исключительный", "base_value": 2000 }
]
```

`display_tier` — редактируемое название, пользователь переименовывает под сеттинг.  
Порядок тиров всегда определяется `base_value` ASC — никакой сортировкой по имени.

`base_value` — в базовых единицах валюты мира. Пользователь добавляет свои уровни через N+1.

**Использование:**
- `items.item_value_tier` — ценность предмета
- `named_locations.economic_tier` — ценовой уровень локации/здания
- `economic_tier_range` на теле шаблона здания/участка — диапазон при генерации

**Фактическая цена** (отложено до системы экономики):
```
price = tier.base_value × location.economic_modifier × supply_demand_modifier × currency_conversion
```

---

## Генерация структур

Три режима генерации — не взаимоисключающие, компонуются:

| Режим | Как работает |
|---|---|
| **Import** | Пользователь поставляет готовый JSON мира/локации/здания; движок парсит → map_cells; валидация на входе |
| **LLM** | Пользователь описывает словами → LLM получает terrain/material/template реестры в контексте → генерирует JSON ячеек → валидация → repair loop |
| **Template engine** | Пользователь выбирает шаблон + параметры → движок рандомизирует в рамках диапазонов → генерирует map_cells |

Шаблоны — всегда per-world (ссылаются на `material_registry` мира).

### `worlds.room_type_registry` (N+1)

Реестр типов комнат. Чисто семантический — только ключ и лор для LLM. Механические правила (размер, смежность, уровень, доступ) — в шаблоне здания, не здесь.

```json
[
  { "system_room": "entrance",    "glossary_ref": "room_entrance"    },
  { "system_room": "common_hall", "glossary_ref": "room_common_hall" },
  { "system_room": "kitchen",     "glossary_ref": "room_kitchen"     },
  { "system_room": "guest_room",  "glossary_ref": "room_guest"       },
  { "system_room": "cellar",      "glossary_ref": "room_cellar"      },
  { "system_room": "corridor",    "glossary_ref": "room_corridor"    },
  { "system_room": "balcony",     "glossary_ref": "room_balcony"     }
]
```

`display_name` и описание типа комнаты → `lore_registry[glossary_ref]`.

**Роль реестра:** валидация при импорте шаблона в мир — `room_type` каждой комнаты шаблона должен существовать в реестре. Неизвестный тип → `ImportError`.

**`is_public` / `is_forbidden`** — определяются в шаблоне на каждой комнате, не в реестре. Один и тот же `room_type = "common_hall"` может быть публичным в таверне и закрытым в частном доме.

### Шаблоны зданий — библиотека (N+1; было `worlds.building_template_registry`, удалено в B7)

Чертежи зданий с interior — тела библиотечных шаблонов; availability в мире — pack membership (`tz_template_library_packs`), не колонка `worlds`. Загружаются из JSON-файлов. Template engine создаёт `named_location` типа `building` (с `is_public` / `is_forbidden` из `default_*` шаблона) + дочерние `named_location` типа `room` по `room_type_registry` (с `is_public` / `is_forbidden` из `default_*` типа комнаты).

```json
[
  {
    "system_type": "inn",          "glossary_ref": "building_inn",
    "levels":    { "min": 1, "max": 3 },
    "footprint": { "width": { "min": 5, "max": 12 }, "depth": { "min": 5, "max": 10 } },
    "wall_material":  { "pick_from": ["stone", "wood"] },
    "floor_material": { "pick_from": ["wood"] },
    "default_is_public":   true,
    "default_is_forbidden": false,
    "rooms": [
      { "system_room": "entrance",    "required": true,  "count": { "min": 1, "max": 2 } },
      { "system_room": "common_hall", "required": true,  "count": { "min": 1, "max": 1 } },
      { "system_room": "kitchen",     "required": false, "count": { "min": 0, "max": 1 } },
      { "system_room": "guest_room",  "required": false, "count": { "min": 0, "max": 8 } }
    ],
    "perimeter_barrier": { "template": null, "probability": 0 },
    "economic_tier_range": { "min": "basic", "max": "premium" }
  },
  {
    "system_type": "manor",        "glossary_ref": "building_manor",
    "levels":    { "min": 2, "max": 4 },
    "footprint": { "width": { "min": 8, "max": 20 }, "depth": { "min": 8, "max": 20 } },
    "wall_material":  { "pick_from": ["stone"] },
    "floor_material": { "pick_from": ["wood", "stone"] },
    "default_is_public":   false,
    "default_is_forbidden": false,
    "rooms": [
      { "system_room": "entrance",    "required": true,  "count": { "min": 1, "max": 1 } },
      { "system_room": "common_hall", "required": true,  "count": { "min": 1, "max": 1 } },
      { "system_room": "kitchen",     "required": true,  "count": { "min": 1, "max": 1 } },
      { "system_room": "cellar",      "required": false, "count": { "min": 0, "max": 1 } },
      { "system_room": "guest_room",  "required": false, "count": { "min": 0, "max": 6 } }
    ],
    "perimeter_barrier": { "template": "stone_fence", "probability": 0.8 },
    "economic_tier_range": { "min": "quality", "max": "exceptional" }
  }
]
```

`perimeter_barrier.template` — ref → `barrier_template_registry.system_type` (`BarrierTemplateKey`, [POJO-C-6](./tz_pojo_city_typing.md)). **Нет поля**, или поле есть и `template` **null** / `""` — инстанса нет (скип как нет поля).  
`perimeter_barrier.probability` — поле **класса**; читает только владелец-участок (roll 0.0–1.0). Владельцы поселение и район не крутят.  
`perimeter_barrier.sides` — какие прямые bbox **этого** инстанса включены: кардиналы `north`/`south`/`east`/`west` (`Facing`, [POJO-C-9](./tz_pojo_city_typing.md)). v1: каждая включённая грань — **прямая** вдоль этой грани (толщина — `width_cells` чертежа **этого** инстанса). Нет поля / `null` / пустой список `[]` → **все четыре** прямые этого bbox. Непустой список — только эти грани. Intercardinal и unknown — unresolved всей операции по общей runtime/worldEdit политике; элементы не фильтруются (E6). Не синглтон: три хоста — три объекта, зоны не пересекаются.

**Класс один:** `PerimeterBarrier`. Владельцы — **разные инстансы**, не shared object. Толщина прямой — `barrier_template_registry.width_cells` (дефолт **1**).

| Владелец инстанса | Периметр (чьи прямые) | Контракт инстанса | Клетки |
|---|---|---|---|
| поселение (`SettlementSkeleton.perimeter_barrier`) | грани **footprint** поселения, не bbox района | нет поля / `template` null → скип. Поле + `template` → всегда, без roll. Нет `sides` / `null` / `[]` → четыре прямые footprint | `SettlementLayout.barrier_cells`. Пишет **`SettlementAssembler`**. До generate района этот слой **вычитает** свои прямые (`footprint ∩ DistrictSlot`) из площади района, чтобы слот не заходил на клетки поселения. Чертёж может быть `city_wall` — это `template`, не другой класс |
| `DistrictTemplateEntry.perimeter_barrier` | грани **уже урезанного** `DistrictSlot` | нет поля / `template` null → скип. Поле + `template` → всегда, без roll. `sides` — прямые **слота** | `DistrictLayout.barrier_cells`. Пишет **`DistrictAssembler`** (TODO generate). **v1 packing:** вычесть прямые района из слота. Не пишет список поселения; xy с поселением не делит (зоны) |
| шаблон здания `perimeter_barrier` | грани **участка** | roll `probability` → `_build_barrier` | `AreaLayout.barrier_cells` |

**Инвариант зон:** три инстанса, три списка клеток, общая xy запрещена. Не flatten last-write. Край footprint: сначала вычет поселения из площади района, потом прямые района по новому краю слота, участок — внутри слота.

**Не этот класс:** стены здания (`StructureLayout` / `system_building_element` wall).

**Порядок генерации (template engine):**
1. Рандомизировать footprint и количество уровней в диапазоне
2. Выбрать материалы из `pick_from`
3. Разместить required комнаты по правилам `room_type_registry` (adjacency, level_constraint, perimeter)
4. Заполнить optional комнаты в оставшемся пространстве
5. Сгенерировать стены, двери, переходы между комнатами → map_cells + location_levels + location_passages
6. Инстанс `perimeter_barrier` **этого** шаблона здания: `probability` → roll → при успехе барьер вокруг участка (`AreaLayout.barrier_cells`, `_build_barrier`). Не стены комнат (шаг 5). Не инстанс района.

### `worlds.barrier_template_registry` (N+1)

**Opt-out global canonical attach (library-packs, шаг 7, 2026-10-16):**
barrier templates остаются inline world-реестром. Источник —
`WorldBarrierTemplateRegistry.canonical_defaults()` + world entries,
identity — `system_type`; runtime T-29 объединяет канон и overrides по этому
ключу. SQL library/FS-паков и global spec нет. Перенос в pack library —
отдельная deferred per-domain миграция; текущую семантику WorldSlice не менять.

Чертежи барьеров без interior. Любой инстанс `PerimeterBarrier.template` ссылается сюда (`wooden_fence`, `stone_fence`, **`city_wall`** — шаблон для **поселения**, не «вместо» класса). Не несущие стены комнат.

```json
[
  {
    "system_type": "wooden_fence", "glossary_ref": "barrier_wooden_fence",
    "wall_material":  { "pick_from": ["wood"] },
    "height_levels":  { "min": 1, "max": 1 },
    "width_cells": 1,
    "gates": { "min": 1, "max": 2 }
  },
  {
    "system_type": "stone_fence",  "glossary_ref": "barrier_stone_fence",
    "wall_material":  { "pick_from": ["stone"] },
    "height_levels":  { "min": 1, "max": 2 },
    "width_cells": 1,
    "gates": { "min": 1, "max": 4 }
  },
  {
    "system_type": "city_wall",    "glossary_ref": "barrier_city_wall",
    "wall_material":  { "pick_from": ["stone"] },
    "height_levels":  { "min": 2, "max": 5 },
    "width_cells": 1,
    "gates":   { "min": 1, "max": 6 },
    "towers":  { "min": 0, "max": 20 }
  }
]
```

`width_cells` — толщина в клетках для **любого** инстанса (поселение / район / участок). Нет поля → **1**.

Барьер **поселения** — прямые footprint; клетки `SettlementLayout.barrier_cells`; вычет из площади района до packing. Барьер **района** — прямые `DistrictSlot`; v1 packing вычитает их из уже урезанного слота. Барьер **участка** — прямые участка. Зоны не пересекаются.

**Связь с relief:** шаблоны обочин ([`tz_terrain_relief_v1_superseded.md`](./tz_terrain_relief_v1_superseded.md) R28) могут нести `structure_refs: [system_type, …]`. Stamp вдоль ribbon — bake `ribbonBarrierApply` (**RELIEF-BAR-1 ✅**), не в relief generators.

---

## Динамика мира — состояния локаций

### `location_states`
```sql
location_states (
  id,
  location_uid,                -- FK → named_locations ON DELETE CASCADE
  level_uid,                   -- nullable FK → location_levels; null = весь location, not null = конкретный уровень
  system_state,                -- ref → worlds.location_state_registry
  display_state, system_description, display_description,
  need_modifiers,              -- nullable JSON; { "safety": -50, "social": -30 }
  created_at
)
```
- `need_modifiers` — аддитивны; движок суммирует по всем активным состояниям локации
- Локация может иметь несколько состояний одновременно (`besieged` + `plague`)
- При изменении `location_states` → `named_locations.system_location_mood` помечается для перегенерации

### `worlds.location_state_registry` (N+1)

| `system_state` | `display_state` | `need_modifiers` (пример) | Описание |
|---|---|---|---|
| `besieged` | Осада | safety:-60, food:-30 | Город окружён врагом, снабжение перекрыто |
| `occupied` | Оккупация | safety:-40, social:-50 | Контролируется чужими войсками; законы оккупанта |
| `riot` | Бунт | safety:-70, social:-60 | Активные уличные столкновения, власть теряет контроль |
| `uprising` | Восстание | safety:-50, social:-40 | Организованное вооружённое сопротивление власти |
| `martial_law` | Военное положение | safety:+20, social:-60 | Армия патрулирует улицы; комендантский час, ограничения |
| `curfew` | Комендантский час | safety:+10, social:-30 | Запрет на передвижение ночью; торговля сокращена |
| `blockade` | Блокада | food:-40, trade:-50 | Экономическая или военная блокада; товары не поступают |
| `strike` | Забастовка | trade:-40, social:-20 | Работники прекратили труд; производство и услуги остановлены |
| `famine` | Голод | food:-80, health:-40 | Критическая нехватка продовольствия |
| `plague` | Эпидемия | health:-70, social:-50 | Массовое заболевание; карантинные меры |
| `quarantine` | Карантин | social:-40, trade:-30 | Изоляция по медицинским причинам; въезд/выезд ограничен |
| `rebel_controlled` | Под контролем повстанцев | safety:-30, social:-20 | Повстанцы вытеснили законную власть |
| `autonomous` | Автономия | social:+10 | Самоуправление в рамках государства; особый статус |
| `destroyed` | Разрушен | safety:-90, food:-70 | Масштабные разрушения; локация почти непригодна |
| `fire` | Пожар | safety:-80, health:-30 | Активный пожар; эвакуация, паника |
| `flooding` | Наводнение | safety:-50, food:-30 | Затопление; передвижение и торговля затруднены |
| `economic_boom` | Экономический подъём | trade:+50, social:+30 | Рост торговли, занятости, настроений |
| `economic_collapse` | Экономический коллапс | trade:-60, food:-30, social:-50 | Крах торговли, безработица, голод |

### `location_faction_influence`
```sql
location_faction_influence (
  id, location_uid,            -- FK → named_locations ON DELETE CASCADE
  faction_uid,                 -- FK → factions
  influence                    -- int 0–100
)
INDEX (location_uid)
```
`SUM(influence) WHERE location_uid = X = 100`; 0 записей = независима. LLM получает через `intensity_level_registry`.

### `location_faction_access`
```sql
location_faction_access (
  location_uid, faction_uid,
  is_allowed,                  -- семантика зависит от named_locations.is_forbidden
  PRIMARY KEY (location_uid, faction_uid)
)
```

**Двойной режим в зависимости от `is_forbidden`:**

| `is_forbidden` | Режим таблицы | Семантика `is_allowed` |
|---|---|---|
| `false` | **denylist** | `false` = фракция запрещена; всех остальных пускают |
| `true`  | **allowlist** | `true` = фракция допущена; все остальные — нарушители |

`owner_uid` всегда имеет доступ независимо от `is_forbidden`.  
Нарушитель в `is_forbidden`-зоне → guard_level-проверка; NPC реагируют враждебно.

**Точка расширения:** когда появится система рангов фракций, добавить `min_rank: nullable` — допуск только от определённого ранга внутри фракции. Сейчас достаточно фракционного уровня.

### `world_history`
```sql
world_history (
  id, world_id, location_uid,  -- nullable; событие глобальное или привязано к локации
  system_world_date, display_world_date,
  system_event_type,           -- "war" | "cataclysm" | "destruction" | ... N+1
  display_event_type, system_description, display_description, created_at
)
```
Мутация terrain (лес → пепелище) — мутация `map_cells.system_terrain` по диапазону (x, y, z), фиксируется в `world_history`. Снапшот захватывает `location_states` + затронутые `map_cells`.

---

## Ресурсы локаций

### `worlds.resource_type_registry` (N+1)

Каталог **добываемых** ресурсов для роли `extract`. Экземпляр — N+1 (`iron_ore`, `timber`, …). **Тип добычи** — ENUM-E `resource_kind`: `ore` \| `stone` \| `timber` \| `liquid`. Не путать с `material_registry` (`iron` — слиток/стройматериал, не extract).

```json
[
  { "system_resource": "iron_ore", "resource_kind": "ore", "is_renewable": false, "base_regen_per_tick": null, "default_yield": 10, "yield_item_uid": "item_iron_ore" },
  { "system_resource": "copper_ore", "resource_kind": "ore", "is_renewable": false, "default_yield": 10, "yield_item_uid": "item_copper_ore" },
  { "system_resource": "timber", "resource_kind": "timber", "is_renewable": true, "base_regen_per_tick": 5, "default_yield": 5, "yield_item_uid": "item_log" }
]
```
`display_*` — из `lore_registry` / поле `display_name`. Builtin канон — POJO `WorldResourceTypeRegistry` **только если колонка мира пустая**. Непустой реестр мира — только его ключи; generate не подставляет `iron_ore`, если его нет у мастера. Шаблон здания: `resource_kind` того же ENUM-E; `subjects` на extract-чертеже — ключи **этого** реестра того же kind. Пустой subject на роли extract — RNG из мира того же kind + packing log. SoT: [`tz_city_generation.md`](./tz_city_generation.md) §1.2.1.

### `worlds.crops_registry` (N+1)

Каталог **культур** для роли `farm`. Экземпляр — N+1 (`wheat`, `flax`, …). **Вид культуры** — ENUM-E `crop_kind`: `grain` \| `vegetable` \| `fruit` \| `fiber` \| `fodder`. Внутри `FloraKind.crops` ([tz_flora.md](./tz_flora.md)); скот не crop. Не путать с extract `resource_type_registry`.

Builtin канон — POJO `WorldCropsRegistry` только на пустой колонке; непустой мир — только его культуры. Шаблон фермы: `crop_kind` того же ENUM-E; `subjects` — ключи этого реестра того же kind. Пустой farm-subject — RNG из мира + log ([tz_city_generation.md](./tz_city_generation.md) §1.2.1). Location-bind REF-W для farm subjects — ещё не wired.

### `worlds.livestock_registry` (N+1)

Каталог **скота** для роли `livestock` (не `farm`). Экземпляр — N+1 (`cow`, `horse`, …). **Предназначение** — ENUM-E `livestock_kind`: `meat` \| `dairy` \| `fiber` \| `draft` \| `mount`. Яйца — yield, не kind. Постройка не следует из kind (птичник / хлев / конюшня — N+1 чертеж). Дикая фауна — later.

Канон: `pig`/`chicken` meat, `cow` dairy, `sheep` fiber, `ox`/`donkey` draft, `horse` mount — только если колонка мира пустая. Builtin чертёж `livestock` — generic, без `livestock_kind`. Пустой livestock-subject — RNG из мира + log ([tz_city_generation.md](./tz_city_generation.md) §1.2.1). Location-bind REF-W для livestock subjects — ещё не wired.

### `location_resources`
```sql
location_resources (
  id,
  location_uid,                -- FK → named_locations ON DELETE CASCADE
  level_uid,                   -- nullable FK → location_levels; null = весь location; not null = ресурс на конкретном уровне (руда на z=-5)
  system_resource,             -- ref → worlds.resource_type_registry
  quantity, max_quantity,      -- текущий запас и ёмкость
  regen_override,              -- nullable int; перекрывает base_regen_per_tick
  is_discovered, is_accessible
)
```
- Добыча: `yield = extract_formula ?? default_yield`; `quantity -= yield` (не ниже 0)
- `is_renewable: true` → регенерация до `max_quantity` за тик

---

## Климат и погода

### `worlds.climate_zone_registry` (N+1)
```json
[
  { "system_climate": "arctic",    "base_temperature": -25, "temperature_variance": 8,  "base_rainfall": 20, "rainfall_variance": 10 },
  { "system_climate": "temperate", "base_temperature": 12,  "temperature_variance": 8,  "base_rainfall": 55, "rainfall_variance": 20 }
]
```
`display_*` — из `lore_registry`. Без ограничений на значения (поддержка любого сеттинга).

**Наследование `climate_zone` по дереву:**
```
resolve_climate(location):
  if location.climate_zone != null → return location.climate_zone
  if location.parent_location_uid != null → return resolve_climate(parent)
  return worlds.default_climate_zone
```
Регион задаёт климат — все вложенные локации наследуют. Явный `climate_zone` перезаписывает для себя и детей.

**Нода генерации (per cell):**
```
temperature_base = zone.base_temperature
                 - elevation_lapse_rate × (z / 100)   -- z в метрах (1 юнит = 1м); выше = холоднее
                 + Σ(neighbor_zone.base_temperature × w(dist))
                 + random(±zone.temperature_variance)
```

### `worlds.map_settings`

```json
{
  "z_max":                 8849,       -- в единицах worlds.measurement_system (метры или футы); Эверест = 8849м
  "z_min":               -11000,       -- минимальная точка; отрицательный (Марианская впадина = -11000м)
  "elevation_lapse_rate":    0.65,     -- снижение температуры на 100м подъёма (°C); всегда в метрах
  "default_climate_zone": "temperate"  -- NOT NULL; фолбек resolve_climate() когда нет climate_zone у локации и нет родителя; ref → worlds.climate_zone_registry
}
```

**Конвертация (движок, при сохранении):**
```
metric:   z = value_m              -- 1 юнит = 1м, прямое хранение
imperial: z = round(value_ft × 0.3048)
```
- Пользователь вводит в `measurement_system` мира (метры / футы)
- Движок хранит метры внутри; LLM получает обратно в `measurement_system` мира
- `z_max` / `z_min` — жёсткие границы в метрах: ячейка вне диапазона не создаётся, движок логирует

### `worlds.season_temp_offsets`
```json
{ "spring": 3, "summer": 12, "autumn": -2, "winter": -18 }
```
`effective_temperature = map_cells.temperature_base + season_temp_offsets[current_season]`

### `worlds.weather_type_registry` (N+1)
```json
[
  { "system_weather": "blizzard",  "temp_max": -5,  "rainfall_min": 60, "check_order": 1,  "travel_modifier": 3.0, "need_modifiers": { "warmth": 70 }, "penetrates_shelter": true  },
  { "system_weather": "storm",     "temp_max": null,"rainfall_min": 70, "check_order": 2,  "travel_modifier": 2.5, "need_modifiers": { "warmth": 20 }, "penetrates_shelter": true  },
  { "system_weather": "rain",      "temp_max": 25,  "rainfall_min": 40, "check_order": 4,  "travel_modifier": 1.3, "need_modifiers": { "warmth": 10 }, "penetrates_shelter": false },
  { "system_weather": "clear",     "temp_max": null,"rainfall_min": null,"check_order": 99, "travel_modifier": 1.0, "need_modifiers": {},               "penetrates_shelter": false }
]
```

`penetrates_shelter: true` — погода проникает под навес (ветер, метель, ливень); при `is_sheltered=true` на локации эффект всё равно применяется.  
`penetrates_shelter: false` — навес полностью блокирует (обычный дождь, снег без ветра).
Движок перебирает по `check_order` ASC → первое совпадение = текущая погода. `clear` — фолбек.  
`check_order` ≠ `danger_level_registry.priority`: здесь меньше = проверяется первее (порядок), там больше = опаснее (агрегация через MAX).
`need_modifiers` — тот же формат что `location_states.need_modifiers`, аддитивны.
`intensity` масштабирует: `effective_modifier = 1 + (travel_modifier - 1) × intensity / 100`

### `location_weather`
```sql
location_weather (
  location_uid,    -- FK → named_locations ON DELETE CASCADE; только settlement и выше
  system_weather,  -- ref → worlds.weather_type_registry
  intensity,       -- int 0–100
  remaining_ticks  -- через сколько тиков пересчитать
)
```

Записи хранятся только для `settlement` и выше (region, territory, settlement). Все дочерние `is_outdoor: true` локации (district) наследуют погоду через:
```
resolve_weather(location):
  if location_weather EXISTS for location_uid → return it
  if parent_location_uid != null → return resolve_weather(parent)
  return null  -- погода не определена
```
Indoor-локации (`is_outdoor: false`) не имеют weather-записи; температура внутри — нарратив LLM на основе outdoor-климата родителя.

> **Вариант B (отложено):** вычисление погоды на пространственной группе локаций (chunk 3×3 ячеек по footprint). Позволяет микроклимат — долина vs холм в одном городе. Сложнее: требует spatial-группировки и раздельных `location_weather` на district-уровне. Апгрейд поверх варианта A без ломки схемы.

**Climate LOD (утверждено):** medium/far — `location_weather` из **`SurfaceClimateField` field cache** ([`tz_climate.md`](./tz_climate.md)). **World snapshot** на каждый ход — отдельный модуль [`tz_world_snapshot.md`](./tz_world_snapshot.md), не climate-only слепок.

---

## Версионирование карты

`worlds.world_map_version` = `hash(terrain_category_registry + terrain_registry + cell_state_registry + road_type_registry + location_type_registry)`

При переименовании типов → `registry_migrations` применяет маппинг к `map_cells`, `roads`, `named_locations` в одной транзакции → пересчитывается хеш. Не влияет на `schema_version` (персонажи не хранят ссылки на terrain/road напрямую).

---

## NPC и локации

**Поля привязки персонажей** (на `character_sheet`):
- `system_home_location_uid` — nullable FK → named_locations (building/room); где живёт/спит/возвращается в idle; `null` = бездомный; у **NPC** — фильтрует стартовые варианты игрока; у **игрока** — определяет стартовую глубину в SceneInit
- `system_home_settlement_uid` — nullable FK → named_locations (тип settlement); родной город; независим от home_location; персонаж может быть бездомным но иметь родной город
- `work_location_uid` — FK → named_locations; рабочее место
- `spawn_location_uid` — FK → named_locations; первое появление; null = совпадает с home
- `respawn_location_uid` — FK → named_locations; явная точка возрождения
- `system_location` / `display_location` — текущая локация персонажа (FK → location_uid)
- `local_level_uid` — nullable FK → location_levels; на каком уровне (этаже) персонаж; null = вне interior-пространства
- `local_x`, `local_y` — nullable int; позиция внутри footprint уровня; null = вне interior-пространства

**Абсолютная высота персонажа:** `local_level_uid → location_levels.z` = метры над уровнем моря (z уже в метрах). Используется движком для расчёта падения, line-of-sight, тактического преимущества высоты.

**Idle поведение:** `system_current_target = { target_type: "idle", target_uid: system_home_location_uid }`

**Инициализация мира:** `NPC.system_location = spawn_location_uid ?? system_home_location_uid`

**`get_home_occupied_uids(world_uid, location_uids) → set[str]`** — SQL-запрос: NPC с `system_home_location_uid IN (...)` → используется при фильтрации стартовой локации для игрока (здание занято NPC — игрок не может там начать).

---

## SessionScene — состояние сцены

`location_uid` / `level_uid` — **якорь** (где персонаж числится в дереве и на каком этаже), не bounding box карты и не радиус событий. Карта: здание **добавляется**, соседство **остаётся**. События: радиус от игрока (величина наружу) — отдельное ТЗ. Не телепорт на участок. SoT: [`tz_settlement_outdoor.md`](./tz_settlement_outdoor.md) **C18**.

```sql
session_scenes (
  session_id,       -- FK → game_sessions; 1:1
  location_uid,     -- FK → named_locations; NULL = draft (локация не выбрана)
  level_uid,        -- nullable FK → location_levels; на каком уровне сцена; null = outdoor или не определён
  description,
  actors,           -- JSON array of character_uid; персонажи присутствующие в сцене
  created_at, updated_at
)
```

---

## Engine flow

### Guard `CheckSceneNode` и сценарии старого чата

Ниже до раздела «Фронтенд» описан legacy. [CheckSceneNode](../backend/app/application/engine/nodes/pojo/python/scene/checkSceneNode.py#L61) включается для `INTENT_DETECTION`, `SCENE_NARRATION`, `SCENE_COMBAT`, `SCENE_CHANGE_LOCATION`, `LOCAL_SCENE_ANALYSIS`, `LOCAL_REGION_ANALYSIS`.

1. `session_scene` не существует → `SceneNotFoundError` → replan → `SCENE_INIT`
2. `session_scene.location_uid = None` (draft) → `SceneLocationSelectPendingError` → replan → `SCENE_START_LOCATION_SELECT`
3. `session_scene.location_uid` указывает на несуществующую локацию → `LocationNotFoundError` (requires_replan=**False**; данные повреждены — не восстанавливаемо)
4. OK → `state.shared_context["scene"] = scene` (полный объект `SessionScene`); возвращает `NodeResult(data={ "location": display_name, "description": scene.description, "actors": scene.actors })`

`skip_on_replan = False` — нода перезапускается на каждом pass (читает из БД).
В старом графе это путь через replan. [ChatService](../backend/app/application/chat/chatService.py#L25) также принимает явную задачу. В [плане GEN](../.cursor/plans/gen-dag-node-dependency.md#L224) первый вход проверяет `check_world_entry`, а `check_scene` сообщает факты сцены. В wilderness допустимо отсутствие `NamedLocation`. [Выбор через POST /chat/stream](../.cursor/plans/gen-dag-node-dependency.md#L539) планируется адресовать прямо `select_start_location`.

### Таск `SCENE_INIT` → `SceneInitNode`

1. Берёт `character_id` из `state.session.meta`; читает `player_repo.get_by_id(character_id)`
2. **Определение стартовой глубины** через `WITH RECURSIVE` CTE:
```sql
WITH RECURSIVE tree(uid, depth) AS (
  SELECT location_uid, 0 FROM named_locations
    WHERE parent_location_uid IS NULL AND world_uid = :world_uid
  UNION ALL
  SELECT n.location_uid, t.depth + 1
    FROM named_locations n JOIN tree t ON n.parent_location_uid = t.uid
)
SELECT uid, depth FROM tree
```
   - `player.system_home_location_uid` (`home_uid`) — FK → named_locations; `null` = бездомный
   - Если `home_uid` задан → `target_depth = tree[home_uid].depth`; выбрать все uid где `depth = target_depth`
   - Если `home_uid = null` AND `system_home_settlement_uid` задан → `target_depth = tree[settlement_uid].depth + 1`; дочерние settlement
   - Если оба null → `target_depth = min(depth WHERE depth > 0)`
3. Фильтр по `target_depth`: `is_accessible = True`; применить тот же `can_start(location, player)` что в `SceneLocationChildrenNode`; сортировка: home первым, алфавит. `is_discovered` не проверяется — SceneInit преигровой выбор, логика discovery не применяется
4. Upsert `SessionScene(location_uid=None)` — создаёт draft
5. Output: `{ type: "select_child", parent: null, children: [{uid, name, is_home}] }`

**Поля home у персонажа** (на `character_sheet`):
- `system_home_location_uid` — FK → named_locations; `null` = бездомный; указывает на конкретное строение (building) или комнату (room); не меняется при ходьбе
- `system_home_settlement_uid` — nullable FK → named_locations (тип settlement); родной город; независим от `system_home_location_uid`; персонаж может быть бездомным но иметь родной город

Бездомный + есть родной город: SceneInit идёт в `system_home_settlement_uid` → дочерние локации. Бездомный + нет ни того ни другого: SceneInit → min-depth flow.

Ошибка: `NoLocationsAvailableError` (requires_replan=False).

### Таск `SCENE_START_LOCATION_SELECT` — drill-down

Input: `state.message` = `location_uid`.

**`SceneLocationChildrenNode`** (deps: []):
1. Валидирует uid — существует + принадлежит миру
2. `get_children(location_uid)` → фильтр `is_accessible`
3. Если дочерние есть — применить фильтр доступности для игрока:
```
can_start(location, player):
  # Фракционный доступ
  if location.is_forbidden:          # allowlist mode
    allowed = (player.faction_uid IN location_faction_access[is_allowed=true])
              OR (player.uid == location.owner_uid)
    if NOT allowed → exclude

  else:                              # denylist mode
    banned = player.faction_uid IN location_faction_access[is_allowed=false]
    if banned → exclude

  # NPC-занятость (только для приватных)
  if NOT location.is_public:
    if location.uid IN npc_home_occupied_uids → exclude

  → include
```
   - `NoAvailableChildrenError` если все отфильтрованы
4. Если дочерних нет (leaf) → возвращает `children: []` без ошибки
5. Output: `{ location_uid, location_name, location_description, children: [{uid, name}] }`

`location_description = display_description ?? system_description ?? ""`  
Ошибки: `InvalidLocationError`, `NoAvailableChildrenError` (оба requires_replan=False).

**`SceneStartLocationSelectNode`** (deps: ["scene_location_children"]):
- Children непустые → `{ type: "select_child", parent: {uid, name}, children }`
- Children пустые (leaf) → проверить `is_transit`:
  - `is_transit = true` → транзитная локация; **не останавливать сцену**:
    ```
    passage = LocationPassage WHERE from_level → this location (входящий)
    next_location = passage.to_level → NamedLocation
    рекурсивно обработать next_location как новый leaf
    LLM получает transit_description для описания прохода в контексте движения
    ```
  - `is_transit = false` → определить `level_uid`:
    - leaf = **building** → этаж входа: `z_offset=0` / `entry_point.leads_to_level_uid` (**не** `min(z) ≥ terrain` — подземный вход). SoT: [`tz_settlement_outdoor.md`](./tz_settlement_outdoor.md) **C17**
    - leaf = **room** → `location_levels WHERE location_uid=parent_building AND z = room_cells.z`
    - upsert `SessionScene` с `location_uid` + `level_uid` (**якорь**, не выгрузка улицы; **C18**); `scene.description = display_description ?? system_description ?? ""`
    → `{ type: "scene_ready", location: {uid, name, description} }`

**Транзитная локация** (`is_transit=true`): существует в БД (ячейки, объекты, описание), но движок никогда не создаёт `SessionScene` на ней. LLM описывает её как часть перехода ("поднимаетесь по ступеням и входите в..."), не как отдельную сцену.

### Фрагмент [EngineWiring.llm_engine](../backend/app/core/container/engine.py#L224) в старом чате
```python
repositories = {
    "scene_repo":    SqliteSceneRepository,
    "location_repo": SqliteNamedLocationRepository,
    "player_repo":   SqlitePlayerRepository,
    "npc_repo":      SqliteNpcRepository,
}
```

---

## Фронтенд

**Старый [ResponseResolver](../backend/app/application/engine/responseResolver.py#L37)** сопоставляет `SCENE_INIT → scene_init` и `SCENE_START_LOCATION_SELECT → scene_start_location_select`.

**Рендеринг (`MessageList.jsx`):**
- `type: "select_child"` → `<LocationSelectMessage>` — кнопки выбора
- `type: "scene_ready"` → `<SceneReadyMessage>` — карточка созданной сцены

**`LocationSelectMessage`:**
- `parent = null` → "Выберите локацию:"; `parent` есть → "Выберите место в {parent.name}:"
- Кнопка с `is_home=true` получает тег "дом"
- Только последнее data-сообщение интерактивно; disabled во время стриминга
- Клик → `send(child.uid, child.name)` — uid в `state.message`, name как displayText

---

## Открытые вопросы / не реализовано

| Элемент | Статус |
|---|---|
| `SCENE_CHANGE_LOCATION` | TaskType есть, ноды нет. Обсуждение отложено |
| Система путешествий | `4/8-directional`, `base_ticks_per_cell`, расчёт travel_ticks — отложено; ложится поверх географии отдельно |
| 3D combat queries | line-of-sight через map_cells по z; высотное преимущество в бою — логика не реализована |
| Динамические уровни | создание `location_level` + `location_connection(fall)` в рантайме (яма в бою) — отложено |
| Туман войны | `is_discovered` на ячейках vs только на `named_locations` — не решено |
| `is_discovered` на локациях | поле есть, логика discovery не реализована |
| Текущая локация в UI | нет заголовка/хлебной крошки в чате |
| Нода генерации мира | вычисление `temperature_base`, `rainfall`, `location_resources` при процедурной генерации |
| Система построек | добыча ресурсов через постройки (шахта, лесопилка) — отложено |
| Magma antipode (M-3) | movement resolver: bottom→bottom teleport, ±z flip — контракт в § Magma antipode; impl ⬜ (TR-M) |
| Магия как terrain access | магическое передвижение = действие, не пассивный перк — отложено до системы магии |
| Система последствий событий | логика `is_accessible = false` при катаклизмах — отложено до событийной системы |
| Coordinate bridging local↔global | `location_passages.(from_x, from_y)` и `location_objects.(x, y)` — локальные координаты; offset = MIN(map_cells.x/y WHERE location_uid=X AND z=Z); нигде не хранится, вычисляется при выходе из interior |
| Ранги доступа в `is_forbidden`-зонах | `location_faction_access.min_rank` — не реализовано; отложено до системы рангов фракций |
| Fallback для бездомного + hometown при пустых детях | Если все дочерние `system_home_settlement_uid.depth+1` отфильтрованы `can_start()` — `NoLocationsAvailableError`. Нет fallback на глубину+2 или другой settlement. Требует решения совместно с UI-флоу. |
| **LOC-T-1** Infer `system_location_type` из уникального subtype | Контракт locked (этот §). Код ⬜: omit type + `subtype=city` сейчас 422 (`BundleNamedLocation` StrictOnWire). Не CITY-T-5. |
| **LOC-T-2** Ранг размера поселения vs морфология | Контракт locked (§ Размер поселения): omit/blank → medium; type/unknown rank → unresolved по общей политике (E6). Код: POJO `WorldSettlementSizeRegistry` ⬜ rename SQL `system_city_size`. Не CITY-T-5. План: [`.cursor/plans/loc-t-2-settlement-size-done.md`](../.cursor/plans/loc-t-2-settlement-size-done.md). |
| **LOC-T-3** Разведение поселений (объём + запас) | Контракт locked (§ Разведение поселений): AABB + запас; import **200** + ERROR лог; occupancy: больше `footprint_side_fine`, иначе раньше в `locations[]`. Не 422. Код ⬜. План: [`.cursor/plans/loc-t-3-settlement-volume-separation-done.md`](../.cursor/plans/loc-t-3-settlement-volume-separation-done.md). Команда: [`/impl-loc-t-3`](../.cursor/commands/impl-loc-t-3.md). |
