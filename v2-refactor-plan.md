# План рефактора v2

Цель: v2 собирает данные боя и показывает их; логика тестируется без игры; в режиме отладки всё, что приходит из клиента, пишется в трассу, и записи боёв становятся тестовыми сценариями; мод ни в коем случае не ломает игру и другие моды: критическая ошибка мода пишется в `game.log`, игра и другие моды работают дальше (см. «Ошибки»).

Основа решений — стандарты и паттерны из раздела «Стандарты». Нынешний паттерн остаётся, если он уже совпадает со стандартом или лучшей практики нет; если в энтерпрайзе есть практика лучше, берём её.

Рамки первой итерации:

- v2 — отдельный мод внутри того же `.wotmod`: своя точка входа, свой пакет, свои хуки, настройки, логи и папки. Код Python и состояние в рантайме v1 и v2 не делят; что нужно обоим, v2 дублирует. Общие только `build.py`, пакет `.wotmod` и картинки (см. «Общие ресурсы»).
- Всё своё у v2 новое: папки, файлы, имена логгеров, `id` своих ресурсов. Кроме общих картинок, ничего не пересекается с v1 и старым v2 и не перезаписывает их файлы.
- v1 (`sagtary_armor_hits/`) не трогаем. Из него только уходит старый v2: строки v2 из точки входа v1, `collect/`, `store/`, строки `V2_*` из `config.py`.
- Трассеры не собираем и не пишем ни в файл боя, ни в трассу отладки ([tracer-matching.md](tracer-matching.md)).
- Сначала сбор, потом показ.

## Стандарты

| Источник | Что из него в плане |
| --- | --- |
| PEP 8, PEP 257 | стиль, имена, импорты, docstring |
| Percival, Gregory. Architecture Patterns with Python (O'Reilly, 2020) | деление пакета на слои; шина событий; обработчик на событие; фейки хранилищ в тестах |
| Cockburn. Hexagonal Architecture (2005) | интерфейсы и их реализации на границе с внешним миром: клиент вызывает мод (`game/`), мод пишет файлы (`storage/`) |
| Martin. Clean Architecture (2017) | правило зависимостей: импорты идут только внутрь, к `models/` |
| Evans. Domain-Driven Design (2003) | `Battle` — главный объект боя, все изменения боя идут через его методы (aggregate); неизменяемые значения (value object); хранилище (repository); слой перевода данных клиента в события (`game/mapper.py`, Anti-Corruption Layer) |
| Hohpe, Woolf. Enterprise Integration Patterns (2003) | сообщения от клиента — события (Event Message): факты в прошедшем времени, мод их не отвергает |
| Fowler: CQRS, Strangler Fig Application | сбор — сторона записи, показ — сторона чтения; v2 растёт отдельным пакетом рядом с v1 и заменяет его |
| Seemann. Dependency Injection Principles, Practices, and Patterns (2019) | Composition Root: все объекты создаются и связываются в одном месте (`app.py`), глобальных объектов нет |
| PEP 20 (The Zen of Python); Shore. Fail Fast (IEEE Software, 2004) | «Explicit is better than implicit», «Errors should never pass silently», «Simple is better than complex»: ошибка не ловится и не прячется, а падает сразу там, где возникла |
| Ruzek. Effective Java Exceptions (Oracle, 2007): fault barrier | граница ошибок: исключение ловит одно место на входе из клиента, пишет в лог и возвращает управление; как Error Boundary в React |
| Nygard. Release It! (2nd ed., 2018) | Steady State: память и диск не растут без предела |
| Python `logging`: HOWTO, Cookbook | логгер на модуль, уровни, обработчики, строки JSON |
| Cohn, Fowler: Test Pyramid; Meszaros. xUnit Test Patterns (2007); Feathers. Working Effectively with Legacy Code (2004) | много unit-тестов, меньше интеграционных; фейки вместо моков; тесты по записям боёв с ожидаемым результатом `.expected.json` (approval, golden master) |
| Property-based testing (Hypothesis) | случайные искажения порядка событий: инварианты держатся |
| Ford, Parsons, Kua. Building Evolutionary Architectures (2017) | архитектурный тест (fitness function): правило зависимостей проверяется тестом |
| SOLID | модуль отвечает за одно; сервисы зависят от интерфейсов, не от реализаций; интерфейсы маленькие |

Имена папок и классов — привычные в вебе. В Architecture Patterns with Python те же части называются иначе:

| В плане | В вебе | В книге |
| --- | --- | --- |
| `models/` | models, entities: бизнес-логика | `domain/` |
| `services/` | services | `service_layer/` |
| `services/interfaces.py` | `interface` в TypeScript | `ports.py` |
| `EventBus` (`services/event_bus.py`) | `dispatch` в Redux, `EventBus` в `@nestjs/cqrs` | `MessageBus` |
| `storage/` | реализации репозиториев | `adapters/` |
| `game/` | controllers | `entrypoints/` |
| `app.py` | `main.ts` с `bootstrap()` в NestJS | `bootstrap.py` |

Не берём, потому что задачи для них нет (YAGNI):

- Unit of Work: транзакций нет.
- DI-контейнер: хватает ручной сборки в `app.py`.
- События между несколькими главными объектами: главный объект один, `Battle`.
- async: игра однопоточная.
- Event sourcing как хранилище: файл боя — снимок; записи событий нужны только тестам.

### Что из нынешнего кода совпадает со стандартом и остаётся

| Нынешнее | Стандарт | Что делаем |
| --- | --- | --- |
| `ClientHooks` v1: метод клиента обёрнут один раз на всех слушателей, метод клиента вызывается всегда | Decorator | v2 дублирует в своём `game/hooks.py` в простом виде: метод клиента, затем слушатель; ошибку слушателя ловит граница ошибок (см. «Ошибки») |
| Миграции файла: один шаг на файл, без кода мода | версионные миграции схемы (как в Alembic, Django) | для файла v2 после первого выпуска формата |
| Записи `store/` — функции с полным списком полей: пропуск или лишнее поле дают `TypeError` | неизменяемое значение (value object) | форма `collections.namedtuple`: то же и плюс неизменяемость, равенство, `_asdict()` |
| `Battle` с явными методами, массивы только растут | aggregate DDD | правила сбора переходят в методы `Battle` |
| Факты о клиенте в `.claude/rules/battle-modes.md` | единый язык DDD | правила `models/` |

Что заменяется, потому что есть практика лучше:

| Нынешнее | Лучше | Почему |
| --- | --- | --- |
| Модули `collect/` читают клиент посреди правил | слой перевода (`game/mapper.py`) и модели на чистом Python | правила тестируются без игры |
| Две подписки на `onAvatarReady` в разных сборщиках, порядок не задан | одна подписка на событие, одна шина, обработчик на событие | порядок задан |
| `currentBattle()` спрашивает у клиента текущий бой | бой находится по `arena_unique_id` события через хранилище | пропущенное событие не ломает следующие |
| `EventLog`: сырые аргументы без прочитанного в клиенте | события как сообщения, запись событий | по записи бой повторяется |
| Своя схема уровней трассы | stdlib `logging`: уровни, обработчики | стандарт Python, известен любому разработчику |
| `camelCase` в коде мода | PEP 8 `snake_case` | стандарт Python; имена клиента остаются только в `game/` |
| Код v2 внутри пакета v1, общая точка входа, `ClientHooks` и настройки v1 | отдельный мод: своя точка входа и пакет (Strangler Fig) | v2 не зависит от v1, граница видна по импортам и проверяется тестом |

## Ограничения среды

- Клиент WoT — Python 2.7. В рантайме доступны только stdlib и модули клиента. Нет `dataclasses`, `typing`, `enum`, f-strings.
- На машине разработки есть только Python 2.7 (`C:\Python27`). Инструменты разработки — последние версии с поддержкой 2.7.
- Код мода выполняется в главном потоке игры, между кадрами: на хите нет блокирующего I/O, запись файлов буферизуется.
- Исключение, ушедшее из мода в клиент, ломает вызов клиента, а из `init()` мода закрывает клиент (см. «Ошибки»).
- `build.py` компилирует `.pyc` Python 2.7 и пакует `.wotmod`.
- Один метод клиента (`Vehicle.showDamageFromShot`) оборачивают v1, v2 и, возможно, другие моды; порядок загрузки модов не задан. Обёртка v2 вызывает то, что лежало под ней, поэтому чужие обёртки работают.

## Стиль кода

- PEP 8, проверка `flake8`, длина строки 99: верхняя граница PEP 8 по договорённости команды.
- Имена по PEP 8: модули, функции, методы и поля — `snake_case`; классы — `CapWords`; константы — `UPPER_CASE`.
- Имена клиента (`arenaUniqueID`, `showDamageFromShot`) встречаются только в `game/`.
- Ключи JSON в файле боя и в трассе совпадают с именами полей Python (`snake_case`): одно имя на поле, без таблицы перевода.
- В каждом модуле `from __future__ import absolute_import, division, print_function`. Без `unicode_literals`: API клиента в 2.7 ждёт `str`. Синтаксис общий для 2 и 3.
- Внутри пакета — явные относительные импорты (`from ..models import battle`). Пакет не зависит от того, где лежит: `gui.mods` в игре, `src/gui/mods` в тестах.
- `try/except` в v2 только на границе ошибок (см. «Ошибки»). Штатный случай (нет файла настроек, результаты без боя) проверяется условием; всё остальное — исключение (см. «Ошибки»).
- Импорт модуля только определяет имена, ничего не меняет. Глобальных объектов и синглтонов нет: всё создаёт `app.py`.
- Неизменяемые значения — `collections.namedtuple`. Интерфейсы — абстрактные классы `abc.ABCMeta`: ключевого слова `interface` в Python нет.
- Docstring у публичных классов и функций (PEP 257): что делает, не как.
- Типы: mypy требует Python 3, поэтому без проверки типов. Типы полей задают `namedtuple` и docstring.

## Подходит ли лог клиента

Для «писать всё» — нет:

- Он общий для клиента и всех модов. `game.log` 2026-12-05: 18 МБ, 126 693 строки.
- Уровни и формат задаёт клиент. Файла на бой нет, вложенные данные (точки хита, снапшоты) всё равно пришлось бы сериализовать.
- У игроков он нужен для ошибок, своих и других модов.

Решение — два выхода, см. «Логи».

## Архитектура

### Пакет

```text
src/gui/mods/
  mod_sagtary_armor_hits.py         точка входа v1, без строк v2
  sagtary_armor_hits/               v1, не трогаем
  mod_sagtary_armor_hits_v2.py      точка входа v2: init вызывает App.start, fini — App.stop
  sagtary_armor_hits_v2/            v2
    app.py                          старт и стоп: логи, создание объектов, связи
    config.py                       константы v2: папки, лимиты
    models/                         бизнес-логика на чистом Python: без клиента, без файлов
      record.py                     Record: namedtuple с to_dict и from_dict, основа записей и событий
      events.py                     события: что случилось в клиенте, только данные
      battle.py                     Battle, Player, Vehicle, BattleEvent, HitDirection, VehicleAmmo, DamageInfo,
                                    ShotResult, OtherVehicleDamagedDevices
      hits.py                       Hits: хиты колонками; ShotHit, ExplosionHit, HitPoint, SHOT, EXPLOSION
      snapshots.py                  Snapshots: снапшоты колонками; Snapshot, SnapshotVehicle, ShellParamsSwitcher
      columns.py                    Columns, Table: записи колонками, числа в array.array
    services/                       сценарий на каждое событие
      interfaces.py                 BattleRepository, BattleArchive: контракты хранилищ
      handlers.py                   обработчик на событие
      event_bus.py                  EventBus: событие в трассу и в обработчик
    storage/                        реализации контрактов: память и файлы
      memory_repository.py          InMemoryBattleRepository
      json_archive.py               JsonBattleArchive: файл боя, запись и чтение
      json_settings.py              JsonSettings: файл настроек v2
      trace.py                      JsonFormatter, BattleTraceHandler: файлы трассы
    game/                           связь с клиентом; только здесь импорт модулей клиента
      error_boundary.py             граница ошибок для колбэков клиента
      hooks.py                      GameHooks: обёртки методов клиента
      listeners.py                  GameListeners: подписки и хуки, start, stop
      mapper.py                     данные клиента в события
      battle_modes.py               группы режимов боя, копия v1: group_of(arena_gui_type)
      serialize.py                  значения клиента в JSON
    ui/                             страница в ангаре и кнопка, которая её открывает
      lobby_button.py               LobbyButton: пункт списка модов ModsList API или кнопка в футере
      footer_button.py              FooterButton: кнопка в футере ангара через OpenWG Gameface
      optional_mods.py              стоят ли OpenWG Gameface и ModsList API
      texts.py                      свои тексты страницы
      client_names.py               имена карт и танков, тексты результата, дата и время из кэшей клиента
      hits_page/                    страница: модуль на компонент
        hits_page.py                HitsPage: окно, состояние лобби, вид страницы
        hits_page_model.py          HitsPageModel: view model страницы, по view model на компонент
        battle_selector.py          селектор боёв: view models и презентер
    queries/                        чистый код: данные для страницы из боёв
      battle_list.py                список боёв, новые сверху
tests/
  conftest.py                       путь к пакету, заглушки модулей клиента, общие фикстуры
  fakes.py                          FakeArchive, готовые события целого боя
  client_stubs.py                   заглушки модулей клиента и бой на них
  battle_recordings.py              чтение, запись и проигрыш записей боёв
  unit/                             models, services, serialize, JsonFormatter
  integration/                      json_archive и trace во временной папке; mapper и listeners на заглушках
  battles/                          тесты с ожидаемым результатом и property-тесты по записям реальных боёв
    recordings/                     <дата>_<что>.events.jsonl, <дата>_<что>.expected.json
  architecture/                     кто кого импортирует
tools/
  trace_report.py                   что в трассе: события, счёт, ошибки
  trace_to_recording.py             трасса боя в запись событий и ожидаемый файл боя
requirements-dev.txt                инструменты разработки, версии закреплены
setup.cfg                           настройки flake8, pytest, coverage
```

Почему отдельные точка входа и пакет:

- Загрузчик модов клиента грузит каждый `mod_*.py` из `gui/mods` сам, поэтому v2 стартует и падает независимо от v1.
- Граница между v1 и v2 видна по импортам; архитектурный тест проверяет пакет целиком.
- v2 не делит с v1 `config.py`, настройки, хуки и имена.
- Префикс автора нужен, потому что `gui/mods` — общая папка всех модов.
- Когда v1 уйдёт, его точка входа и пакет удаляются; v2 при желании переименовывается одним коммитом.

Почему наверху слои, а не фичи:

- У сбора и показа одна модель `Battle`. Поэтому пакет делится по слоям, как бэкенд: `game/` — контроллеры, `services/` — сервисы, `models/` — модели, `storage/` — репозитории.
- Фичи видны внутри слоёв: запись (сбор) — события и `handlers.py`; чтение (показ) — `queries/` и `ui/` (CQRS).
- Новая фича (например, таймлайн) — это новые события, методы `Battle` и обработчики. Когда `handlers.py` вырастет, он становится пакетом `handlers/` с модулем на фичу.

### Правило зависимостей

| Папка | Может импортировать |
| --- | --- |
| `models` | `models`; stdlib: `abc`, `collections`, `copy`, `functools`, `itertools`, `math`, `re` |
| `services` | `models`, `services`; stdlib как у `models` и `logging` |
| `storage` | `models`, `services.interfaces`, `storage`; stdlib как у `models` и `io`, `json`, `logging`, `logging.handlers`, `os`, `time` |
| `game` | `models.events`, `services.event_bus`, `game`; модули клиента; stdlib |
| `queries` | `models`, `services.interfaces`, `queries`; stdlib как у `models` |
| `ui` | `ui`, `queries`, `services.interfaces`, `game.error_boundary`; модули клиента; stdlib как у `models` и `importlib` |
| `app.py` | всё в пакете v2; `logging` |

Запреты:

- v2 (пакет и точка входа) не импортирует `sagtary_armor_hits` (v1), v1 не импортирует v2.
- Модули клиента импортируют только `game/` и `ui/`.
- `game` не импортирует `storage`: их связывает только `app.py`.

Проверка: `tests/architecture/test_imports.py` разбирает модули v2 через `ast` и сверяет импорты с таблицей. Стандартный инструмент для этого, import-linter, требует Python 3, поэтому тест написан на stdlib 2.7.

### Модели (`models/`)

События (`models/events.py`) — неизменяемые объекты, только данные. Общие поля каждого события: `arena_unique_id` (`None` вне боя) и `server_time` (`None`, когда клиент его не даёт). Для каждого события выполняется `from_dict(event.to_dict()) == event`, поэтому строка трассы с событием и есть само событие.

| Событие | Поля, кроме общих | Обработчик |
| --- | --- | --- |
| `AvatarReady` | `client_version`, `client_realm`, `arena_type_id`, `arena_gui_type`, `is_replay`, `recorder_id`, `players`, `wall_time` | `Battle.start(...)` в хранилище: рекордер первым, затем игроки списка и их танки |
| `ArenaPeriodChanged` | `period` (имя мода: `battle`, `after_battle` и др.), `period_end_time`, `period_length`, `wall_time` | `battle.change_period(...)` |
| `PlayersChanged` | `reason` (`list_received`, `added`, `updated`), `battle_player_id`, `players` | `battle.see_player(...)` на каждого игрока |
| `ShotDamageShown` | аргументы `showDamageFromShot` в `snake_case`, `hit_points` — разобранными (см. «Файл боя»), `players` (цель и стрелок), `snapshot` | `battle.see_player(...)`, `battle.add_shot_hit(...)`, затем `battle.add_snapshot(server_time, snapshot)` |
| `ExplosionDamageShown` | аргументы `showDamageFromExplosion` в `snake_case`, `players`, `snapshot` | `battle.see_player(...)`, `battle.add_explosion_hit(...)`, затем `battle.add_snapshot(server_time, snapshot)` |
| `BattleEventsReceived` | `battle_player_id` (танк компонента), `events` (элементы `BATTLE_EVENT` в `snake_case`) | `battle.add_battle_events(server_time, battle_player_id, events)` |
| `HitDirectionShown` | поля `VEHICLE_HIT_DIRECTION` в `snake_case` | `battle.add_hit_direction(...)` |
| `AmmoChanged` | `battle_player_id`, `ammo` (элементы `VEHICLE_AMMO` в `snake_case`) | `battle.add_vehicle_ammo(server_time, battle_player_id, ammo)` |
| `DamageInfoChanged` | `battle_player_id`, `damage_infos` (элементы `VEHICLE_DAMAGE_INFO` в `snake_case`) | `battle.add_damage_infos(server_time, battle_player_id, damage_infos)` |
| `ShotResultsShown` | `results` (элементы `CLIENT_SHOT_RESULT_DATA` в `snake_case`, `vehicleID` — `target_battle_player_id`) | `battle.add_shot_results(server_time, results)` |
| `OtherVehicleDamagedDevicesShown` | аргументы `showOtherVehicleDamagedDevices` в `snake_case`, `vehicleID` — `target_battle_player_id` | `battle.add_other_vehicle_damaged_devices(server_time, target_battle_player_id, damaged_extras, destroyed_extras)` |
| `RoundFinished` | `winner_team`, `reason` | `battle.finish_round(winner_team)` |
| `AvatarLeft` | — | сохранить бой |
| `BattleResultsReceived` | `is_winner` | `battle.apply_results(is_winner)`; сохранить бой |

У `AvatarLeft` и `BattleResultsReceived` `server_time` — `None`: вне боя `BigWorld.serverTime()` возвращает `-1.0`.

Игрок в бою — `vehicleID` арены (`.claude/rules/battle-modes.md`). Каждое поле с ним называется полным именем: `battle_player_id`, с ролью — `<роль>_battle_player_id` (`target_battle_player_id`, `attacker_battle_player_id`).

Игрок в событии — `PlayerSeen`: `battle_player_id`, `name`, `clan_abbrev`, `team`, `platoon`, `vehicle`. `vehicle` = `VehicleSeen(vehicle_descriptor, max_health)` или `None`, когда клиент танк не знает (туман войны). Дескриптор `mapper` берёт по `.claude/rules/battle-modes.md`: из списка арены, из сущности только когда в списке его нет. Тип танка (`intCD`) отдельно не хранится: сервер его не шлёт, клиент вычисляет из первых байт дескриптора; `models/` считает его так же (`vehicle_type_cd`, см. правила `Battle`). `max_health` — из того же места, значение сервера: `arena.vehicles[vehicleID]['maxHealth']` или `vehicle.publicInfo.maxHealth`; не `typeDescriptor.maxHealth`, его клиент вычисляет из дескриптора. Проверка на записях боёв (шаг 7): меняется ли `maxHealth` без смены дескриптора (режимы с улучшениями танка в бою); если да, правило нового танка учтёт и его.

Правила `Battle`:

- Новый танк игрока: `seen.vehicle is not None and (last is None or vehicle_type_cd(seen.vehicle.vehicle_descriptor) != vehicle_type_cd(last.vehicle_descriptor))`. Строки дескрипторов не сравниваются: у рекордера дескриптор из списка арены с оборудованием, из сущности без него (`.claude/rules/battle-modes.md`).
- `vehicle_type_cd(vehicle_descriptor)` — чистая функция в `models/`, формула клиента (`vehicles.getVehicleTypeCompactDescr`): `header = descriptor[0]`, `nation = header >> 4 & 15`, `vehicle_type_id = descriptor[1] + (descriptor[2] << 8 if header & 2 else 0)`, `vehicle_type_cd = 1 + (nation << 4) + (vehicle_type_id << 8)`. В файл не пишется.
- Слияние полей игрока: новое значение заменяет старое, когда `new_value is not None and (new_value or old_value is None)`.
- Начало боя при `period == 'battle'`: `start_server_time = period_end_time − period_length`, `started_at = wall_time − (server_time − start_server_time)`, оба округлены до миллисекунд. У реплея `started_at` — время просмотра, как в v1.
- Конец боя при `period == 'after_battle'`: `end_server_time = period_end_time − period_length`.
- Итог по `winner_team`: `winner_team == 0` — ничья; `winner_team == recorder.team` — победа; иначе поражение.
- Итог по `is_winner`: `1` — победа, `0` — ничья, `−1` — поражение.
- Итог ставится только при `battle.team_result is None`.

Снапшоты:

- Снапшот (`Snapshot`) — все танки, которые клиент знает в один момент, по `SnapshotVehicle` на танк: где танк, а у видимого ещё поворот, здоровье, поворот башни, наклон орудия и состояние переключателя снарядов; плюс поворот камеры игрока. Только сырые значения, без вычисленного клиентом (см. «Связь с клиентом»). Танка, которого клиент не знает (туман войны), в снапшоте нет.
- На каждом хите (`ShotDamageShown`, `ExplosionDamageShown`), который бой хранит, он получает снапшот: у хита без рекордера снапшота нет.
- Хит хранит только то, что прислал сервер: аргументы метода, точки — разобранными. Всё, что `mapper` дочитывает у клиента в момент хита, лежит в снапшоте. Состояние цели хита — `SnapshotVehicle` снапшота хита с `battle_player_id == hit.target_battle_player_id`; стрелка — с `battle_player_id == hit.attacker_battle_player_id`.
- Цель хита в снапшоте обычно `is_visible == 1`: клиент показывает хит только при `vehicle.isStarted`. Хит по танку без `isStarted` всё равно пишется, полного состояния цели тогда в снапшоте нет.
- Снапшоты лежат отдельно, `battle.snapshots` (`Snapshots`), не внутри хита. Хит и снапшот берут одно время, `event.server_time`, поэтому ссылки нет: снапшот хита — тот, у которого `snapshot.server_time == hit.server_time`.
- Снапшоты хранятся колонками, в файле и в памяти: колонка — список значений одного поля, строка `i` всех колонок — одна запись. Колонки моментов (`server_time`, `camera_rotation_x`, `camera_rotation_y`) — строка на снапшот; колонки танков (`snapshots.vehicles`) — строка на танк снапшота, `snapshot_index` — номер снапшота строки, строки по порядку снапшотов.
- В памяти колонка числа — `array.array` (`Columns` в `models/columns.py`): дробные — `'d'` (8 байт), `battle_player_id`, `snapshot_index`, `health` — `'i'` (4 байта), `is_visible`, `is_alive` — `'b'` (1 байт); `None` — `NaN` в `'d'` и наименьшее число типа в целых. `shell_params_switcher` — обычный список (`None` или запись): он есть у 0.5 % строк. `battle.snapshots[i]` собирает `Snapshot` с его `SnapshotVehicle` при чтении. Большой бой (11 533 строки танков): снапшоты в памяти 6.6 МБ → 1.1 МБ, файл 3.3 МБ → 1.7 МБ.
- Один снапшот на время: `battle.add_snapshot` добавляет снапшот, когда `len(battle.snapshots) == 0 or battle.snapshots[-1].server_time != server_time`. Несколько хитов в одном кадре (сплэш по нескольким танкам) дают один снапшот.
- Сейчас снапшоты только на хитах. Таймлайн боя потом добавит снапшоты по таймеру (новое событие) в тот же список; хиты и связь по времени не меняются. Позиции на момент `t` — последний снапшот с `snapshot.server_time <= t`.

Данные моего танка (компонент `OwnVehicle`): события боя, направление хита по мне, боекомплект, повреждения модулей и экипажа. Из них `queries/` берёт то, чего нет в хите: золотой ли снаряд, криты, режим выстрела (см. «Показ»). `add_battle_events`, `add_vehicle_ammo`, `add_damage_infos` пишут по записи на элемент списка, с `server_time` и `battle_player_id` вызова; `add_hit_direction` — одну запись. Пишутся только записи рекордера: `battle_player_id == recorder.battle_player_id`, в `add_hit_direction` — `target_battle_player_id == recorder.battle_player_id`. После смерти рекордера клиент получает те же данные союзника, за которым он наблюдает: они остаются только в трассе.

Данные моих выстрелов и прицела (методы `PlayerAvatar`): результаты моего выстрела по каждому задетому танку и модули танка в прицеле. `add_shot_results` пишет по записи на элемент `results`, с `server_time` вызова; `add_other_vehicle_damaged_devices` — одну запись на вызов, повторы и `target_battle_player_id == 0` тоже. Только добавление, без разбора.

`models/` не импортирует константы клиента: `mapper` переводит их в имена мода (период арены).

### Сервисы (`services/`)

Интерфейсы (`services/interfaces.py`):

- `BattleRepository`: `add(battle)`, `has(arena_unique_id)`, `get(arena_unique_id)`, `remove(arena_unique_id)`, `all()`.
- `BattleArchive`: `save(battle)`.
- Позже, вместе с показом: `VehicleItems` для `queries/` — снаряды и `extras` из дескриптора (см. «Показ»).

Обработчики (`services/handlers.py`): функция на событие, зависимости — аргументами, например `handle_shot_damage_shown(event, repository)`. `app.py` привязывает зависимости через `functools.partial` (Architecture Patterns with Python, гл. 13).

- `repository.get(arena_unique_id)` для неизвестного боя кидает `BattleNotFound`.
- Единственное исключение — `BattleResultsReceived`: результаты боёв прошлой сессии и вытесненных из памяти приходят штатно, поэтому обработчик проверяет `repository.has(event.arena_unique_id)` и без боя ничего не делает.
- Бой хранится по группе своего режима, как в v1: `saving = settings.battle_modes[group_of(battle.arena_gui_type)]` (см. «Настройки»). `group_of` из `game/battle_modes.py` приходит обработчикам аргументом через `app.py`: `services` не импортирует `game`.
  - `off` — на `AvatarLeft` бой убирается из `repository`, на страницу не попадает. В v1 такой бой не добавляется вовсе; в v2 он собирается в бою как все, иначе каждое его событие падало бы с `BattleNotFound`. Реплей с `off` остаётся в `repository`, как в v1.
  - `session` — бой остаётся в `repository` до закрытия игры или вытеснения (`BATTLES_IN_MEMORY`).
  - `file` — ещё и `archive.save(battle)` на `AvatarLeft` и `BattleResultsReceived`, когда `not battle.is_replay`.

`EventBus.handle(event)`: пишет событие в трассу, находит обработчик по `type(event)`, вызывает его. Исключения не ловит.

### Связь с клиентом (`game/`)

Колбэк каждой подписки и хука проходит путь: сырой вызов клиента в трассу → `mapper` → `EventBus.handle`. Хит без рекордера (`BigWorld.player().playerVehicleID not in (vehicle.id, attackerID)`) и хит по уже уничтоженному танку (`not vehicle.isAlive() and not damage`) остаются только в трассе: `mapper` возвращает `None`, точки хита не разбираются, снапшот не собирается, в бой не идёт ничего. Результаты моих выстрелов по уже уничтоженным (`result.hitFlags & VEHICLE_WAS_DEAD_BEFORE_ATTACK`) `mapper` убирает из `results` по одному: остальные результаты того же вызова остаются.

| Событие клиента | Что читает `mapper` | Событие |
| --- | --- | --- |
| `g_playerEvents.onAvatarReady` | `helpers.getClientVersion()`, `constants.CURRENT_REALM`; `BigWorld.player()`: `arenaUniqueID`, `arenaTypeID`, `arenaGuiType`, `playerVehicleID`; `BattleReplay.isPlaying()`; весь `arena.vehicles`, `squadIndex` из `arenaDP`, дескрипторы; `BigWorld.serverTime()`, `time.time()` | `AvatarReady` |
| `arena.onPeriodChange` | аргументы, `serverTime`, `time.time()` | `ArenaPeriodChanged` |
| `arena.onNewVehicleListReceived`, `onVehicleAdded`, `onVehicleUpdated` | весь список игроков | `PlayersChanged` |
| `Vehicle.showDamageFromShot` (хук) | аргументы; вместо `hitPoints` — `DamageFromShotDecoder.parseHitPoint` каждой точки и `getParentPartIndex` подвижной части у `vehicle.appearance.collisions`; два игрока, снапшот | `ShotDamageShown` |
| `Vehicle.showDamageFromExplosion` (хук) | аргументы, два игрока, снапшот | `ExplosionDamageShown` |
| `OwnVehicle.onBattleEvents` (хук) | `events`, `component.entity.id` | `BattleEventsReceived` |
| `OwnVehicle.showOwnVehicleHitDirection` (хук) | поля `data` | `HitDirectionShown` |
| `OwnVehicle.update_vehicleAmmoList` (хук) | элементы аргумента, `component.entity.id` | `AmmoChanged` |
| `OwnVehicle.update_vehicleDamageInfoList` (хук) | элементы аргумента, `component.entity.id` | `DamageInfoChanged` |
| `PlayerAvatar.showShotResults` (хук) | элементы `results`, кроме попаданий по уже уничтоженным танкам | `ShotResultsShown` |
| `PlayerAvatar.showOtherVehicleDamagedDevices` (хук) | аргументы | `OtherVehicleDamagedDevicesShown` |
| `g_playerEvents.onRoundFinished` | `winnerTeam`, `reason` | `RoundFinished` |
| `g_playerEvents.onAvatarBecomeNonPlayer` | `arenaUniqueID` | `AvatarLeft` |
| `serviceChannel.onChatMessageReceived` | только `battleResults`: `arenaUniqueID`, `isWinner` | `BattleResultsReceived` |

Только для трассы, без событий мода: `onAccountShowGUI`, `PlayerAvatar.resetVehicleAmmo` (смена снаряда в слоте). При выключенной отладке их колбэк сразу возвращается. Из результатов боя в трассе только `arenaUniqueID` и `isWinner`: остальное — данные аккаунта игрока.

Данные моего танка сервер шлёт в компонент `OwnVehicle` танка (`component_defs/OwnVehicle.def`, код в `client_common/OwnVehicleBase.py`; у наблюдателя — наблюдаемого танка). Компонент пересылает их в `PlayerAvatar`, и по дороге клиент меняет часть значений, поэтому хуки стоят на компоненте:

| Сервер шлёт | Метод `PlayerAvatar` | Что клиент меняет по дороге |
| --- | --- | --- |
| метод `onBattleEvents(events)` | `onBattleEvents` | ничего |
| метод `showOwnVehicleHitDirection(data)`, тип `VEHICLE_HIT_DIRECTION` | `showOwnVehicleHitDirection` | ничего: поля `data` — аргументы |
| свойство `vehicleAmmoList`, тип `VEHICLE_AMMO_LIST` | `updateVehicleAmmo` | `timeRemaining = max(endTime − serverTime, 0)` вместо `endTime`; `previousStage = None` при подключении к танку |
| свойство `vehicleDamageInfoList`, тип `VEHICLE_DAMAGE_INFO_LIST` | `showVehicleDamageInfo` | при подключении к танку подменяет `damageIndex`; добавляет свой `ignoreMessages`; отбрасывает `damageExtIndex` |

- Изменение свойства движок сообщает компоненту через `set_`, `setNested_` или `setSlice_`; все три зовут `update_vehicleAmmoList(list)` или `update_vehicleDamageInfoList(list)` со всем списком или изменённой частью. Хук пишет элементы аргумента как есть.
- Мимо `update_vehicleAmmoList` идут: смена снаряда в слоте (`setNested_vehicleAmmoList` с другим `compactDescr` зовёт `avatar.resetVehicleAmmo`) и замена части списка (`setSlice_` с `oldValue`). `resetVehicleAmmo` за 10 случайных боёв 2026-12-17 не вызван ни разу; замену части списка трасса не видит.

`showShotResults` и `showOtherVehicleDamagedDevices` сервер зовёт у `PlayerAvatar` напрямую (`ClientMethods` в `entity_defs/Avatar.def`), без компонента; клиент значения по дороге не меняет, поэтому хуки стоят на `PlayerAvatar`. Мод их только слушает и ничего не вызывает:

- `showShotResults(results)` приходит после каждого моего выстрела, задевшего хотя бы один танк: по элементу `CLIENT_SHOT_RESULT_DATA` (`vehicleID`, `hitFlags`, `gunInstallationIndex`) на задетый танк и снаряд. Несколько элементов в вызове — у сплэша, у залпа двухстволки, у очереди автомата, тогда и по одному танку несколько (в записях v1 — до 35).
- `showOtherVehicleDamagedDevices(vehicleID, damagedExtras, destroyedExtras)` приходит после запроса игры, не мода: при смене танка в прицеле игра зовёт `cell.monitorVehicleDamagedDevices(target.id)`, без танка — `cell.monitorVehicleDamagedDevices(0)`, только когда у игрока есть умение видеть модули врага (`__maySeeOtherVehicleDamagedDevices`, свойство `isOtherVehicleDamagedDevicesVisible` компонента `OwnVehicle`). Пока танк в прицеле, сервер шлёт его состояние при каждом изменении. Мод `monitorVehicleDamagedDevices` не зовёт: это запрос к серверу, и он сменил бы танк, за которым следит панель модулей игры.

- Подписки арены живут от `onAvatarReady` до `onAvatarBecomeNonPlayer`. Вызовы о бое вне этого промежутка — штатный случай: события из них не делаются, в трассе они есть. Пока бой грузится, клиент уже получает вызовы, а состояние моего танка приходит ещё раз сразу после `onAvatarReady` (`vehicle.resetProperties()`).
- Ссылки на сущности клиента живут только внутри колбэка. Модели и хранилище держат только JSON-значения.
- `BigWorld.serverTime()` читается один раз на колбэк, округляется до миллисекунд и идёт в `event.server_time`: у хита и его снапшота одно время. На старте реплея часы клиента ещё не выставлены (`4.59e-72`): после округления `0.0`.

Снапшот (`snapshot`) `mapper` читает из тех же мест, что миникарта клиента, для каждого `vehicleID` из `arena.vehicles`:

| Условие | `is_visible` | `position_x`, `position_y`, `position_z` | `rotation_x`, `rotation_y`, `rotation_z`, `health`, `turret_rotation_y`, `gun_rotation_x` |
| --- | --- | --- | --- |
| `vehicle = BigWorld.entities.get(vehicleID)`, `vehicle is not None and vehicle.isStarted` | `1` | `vehicle.position` | `vehicle.pitch`, `vehicle.yaw`, `vehicle.roll`; `vehicle.health`; `turret_yaw, gun_pitch = decodeGunAngles(vehicle.gunAnglesPacked, vehicle.typeDescriptor.gun.pitchLimits['absolute'])` |
| иначе `vehicleID in arena.positions` | `0` | `arena.positions[vehicleID]`, высота 0, точность миникарты | `None`, кроме `health`: последнее известное клиенту, `BattleFieldCtrl.getVehicleHealthInfo(vehicleID)[0]`; у ещё не виденного танка полное, у уничтоженного и в режиме без контроллера `None` |
| иначе | — | танка в снапшоте нет: клиент его не знает | — |

`is_alive` — `arena.vehicles[vehicleID]['isAlive']` при любом `is_visible`: уничтоженные танки в снапшоте есть.

- Откуда: значение сервера, свойство `vehiclesInfo` компонента `AvatarVehiclesInfo` сущности `AvatarInfo` игрока (`component_defs/AvatarVehiclesInfo.def`: массив `VEHICLES_INFO`, `ALL_CLIENTS`), запись на каждого игрока боя, видимого или нет. Из него клиент собирает `arena.vehicles`.
- Как меняется: сервер меняет `vehiclesInfo[i]['isAlive']`, клиент передаёт это арене (`setNested_vehiclesInfo` → `setVehInfo_isAlive` → `arena.updateVehicleIsAlive`). При `False` — событие `arena.onVehicleKilled(victimID, killerID, equipmentID, reasonID, numVehiclesAffected)`, аргументы из `deathInfo` той же записи; при `True` (возрождение) — `arena.onVehicleUpdated(vehicleID)`.
- `isCrewActive` не пишется: свойство сущности `Vehicle` (`entity_defs/Vehicle.def`, `ALL_CLIENTS`), есть только у танков, сущность которых есть у клиента; отдельного `Event` нет, только хук `Vehicle.set_isCrewActive`. Гибель клиент видит по двум значениям сущности: экипаж — `isCrewActive == False` при `health > 0` (`Vehicle.set_isCrewActive`), урон — `health <= 0` (`Vehicle.onHealthChanged`). `Vehicle.isAlive()` = `isCrewActive and health > 0` — вычислено клиентом. `isAlive` списка арены покрывает всех игроков и обе причины гибели.
- Момент хита: `isAlive`, `health` и хит приходят разными сообщениями сервера, `health` меняется после хита, а `isAlive` списка арены — то до него, то после. Поэтому по `is_alive` снапшота нельзя сказать, был ли танк мёртв до хита: он уже `False` у 51 из 166 добивающих хитов (10 боёв 2026-12-17). Мёртвый до хита — `not vehicle.isAlive() and not damage`. Одного `health <= 0` мало: у утонувшего и у танка без экипажа здоровье остаётся больше 0 (в записях v1 — 527 и 832). Одного `isAlive()` тоже: у хита, который выбил экипаж, он уже `False`, но урон есть (2 хита). В записях v1 (143 тысячи хитов) у 5418 хитов по уничтоженным `damage == 0`; один хит с уроном пришёлся по танку, чей экипаж был мёртв ещё до выстрела (здоровье 1102 → 832): он остаётся. Для моих выстрелов сервер говорит это прямо: флаг `VEHICLE_WAS_DEAD_BEFORE_ATTACK` в `PlayerAvatar.showShotResults`.

`shell_params_switcher` — состояние переключателя снарядов (стандартный / калиброванный режим), только при `is_visible == 1`, иначе `None`. Нужен для режима выстрела, когда события нет (мой хит без урона и крита, хит по мне без события, чужой по чужому), см. «Показ». Компонент сущности `ShellParamsSwitcherController` (`component_defs/ShellParamsSwitcherController.def`, свойства `ALL_CLIENTS`): `component = vehicle.dynamicComponents.get('shellParamsSwitcherController')`, нет компонента (у танка нет механики) — `None`.

| Поле | Откуда | Тип сервера |
| --- | --- | --- |
| `status.state` | `component.status.state` | `UINT8` |
| `status.end_time` | `component.status.endTime` | `FLOAT32`, время сервера |
| `public_status.is_active` | `component.publicStatus.isActive` | `BOOL` |
| `public_status.last_active_shot_timestamp` | `component.publicStatus.lastActiveShotTimestamp` | `FLOAT32`, время сервера |

`status` и `public_status` — каждый может быть `None`, пока сервер его не прислал.

- Мод значения только читает: сервер шлёт их сам, движок сообщает изменение через `set_status`, `set_publicStatus` компонента. Вызовов к серверу и опроса по таймеру нет.
- Стрелка, которого клиент не видит, нет среди `is_visible == 1`: режим его выстрела без события неизвестен.
- Проверка в игре на шаге 5: приходит ли новый `lastActiveShotTimestamp` до хита этого выстрела.
- Режим 3 (досылатель, `BUSTLE_FEED_ACTIVE`) — другой компонент, `BustleFeedController` (`DetailLevel MY_VEHICLE`), не разобран; пока режим 3 только из событий.

`camera_rotation_x`, `camera_rotation_y` — поля снапшота, не танка: камера у клиента одна, после гибели она смотрит с чужого танка. `camera = Math.Matrix(BigWorld.camera().invViewMatrix)`, `camera.pitch`, `camera.yaw`. Крен (`camera.roll`) не пишется: направление взгляда задают `pitch` и `yaw`. Сервер камеру не знает, после боя её не прочитать, поэтому это значение клиента пишется как есть.

Снапшот берёт только сырые значения — то, что прислал сервер: свойства сущности `Vehicle` (`entity_defs/Vehicle.def`: `position`, `yaw`, `pitch`, `roll`, `health`, `gunAnglesPacked`), свойства её компонента `ShellParamsSwitcherController` и списки арены; от клиента — камеру и последнее известное здоровье далёких танков. Вычисленное клиентом не пишется:

- матрицы частей танка (`compoundModel.node`, `collisions.getPartTransform`) — их клиент собирает из матрицы танка, смещений из дескриптора, углов орудия и своей физики подвески и колёс;
- `vehicle.getAimParams()` — углы орудия после фильтра клиента; у своего танка это наводка мышкой (`avatar.gunRotator`), а не значение сервера.

`turret_rotation_y` и `gun_rotation_x` — распакованный `gunAnglesPacked`: `decodeGunAngles` клиента (`common/gun_rotation_shared.py`) — чистая функция, без потерь, поэтому значение остаётся сырым. В `gunAnglesPacked` 16 бит: верхние 10 — поворот башни, шаг `2π / 1024`; нижние 6 — наклон орудия, шаг `(max − min) / 63` между `pitchLimits['absolute']` орудия.

Фильтр сущности (`vehicle.filter`, `BigWorld.WGVehicleFilter`, C++ движка) сглаживает положение и углы танка между пакетами сервера (~10 в секунду), поэтому `vehicle.position` и `vehicle.yaw/pitch/roll` — уже после него; сырее из Python не достать. `gunAnglesPacked` фильтр не трогает: это последнее значение сервера.

- Проверено по отладочным записям v1 (60 боёв, 117 736 состояний танков, из них 52 410 с наклоном): `vehicle.yaw`, `vehicle.pitch`, `vehicle.roll` у сущности читаются и равны углам `Math.Matrix(vehicle.matrix)`, разница 0.

Хуки (`game/hooks.py`), принцип Decorator:

- Метод клиента оборачивается один раз на всех слушателей v2.
- Обёртка сначала вызывает метод клиента, потом слушателей, каждого внутри границы ошибок: ошибка слушателя не мешает игре сделать своё и не уходит в движок.
- `stop()` возвращает атрибут к тому, что лежало под обёрткой, если наша обёртка всё ещё сверху. Если поверх неё обёртка другого мода, метод не трогаем: наша обёртка только передаёт вызов дальше, слушатель молчит.

`serialize.py` переводит значения клиента в JSON: векторы — списком, именованные кортежи и `FixedDict` — объектами, байты не UTF-8 — в hex.

### Запуск (`app.py`)

`App(app_version)` создаёт объекты и ничего не меняет в клиенте: `JsonSettings`, `BattleTraceHandler`, `GameHooks`, `InMemoryBattleRepository`, `JsonBattleArchive`, обработчики, `EventBus`, `GameListeners`. `App.start()`:

1. Читает настройки (`JsonSettings`).
2. Настраивает логи: только ветку v2, уровень трассы — по `debug` (см. «Логгеры»).
3. Читает сохранённые бои (`services/saved_battles.py`): `BATTLES_IN_MEMORY` файлов, записанных последними (по времени изменения файла), в память, по порядку старта боя. Нет папки — боёв нет. Файл другого `format_version` или битый пропускается: ошибка в `game.log`, вместо него читается следующий, до закрытия игры он больше не читается и не считается.
4. `listeners.start()`. Нет метода или события клиента — `AttributeError`, v2 не стартует.

`App.stop()`: подписки, хуки, закрытие трассы.

Точка входа `mod_sagtary_armor_hits_v2.py` импортирует пакет v2, создаёт `App`, вызывает `App.start` в `init()`, `App.stop` в `fini()`, внутри границы ошибок (см. «Ошибки»): ошибка импорта, кроме `ImportError`, закрыла бы клиент.

### Настройки

v2 не читает настройки v1. Свой файл `mods/sagtary_armor_hits_v2/settings.json` (не `mods/sagtary_armor_hits/v2/`: там файлы старого v2):

| Поле | По умолчанию | Что |
| --- | --- | --- |
| `debug` | `false` | трасса пишет всё |
| `show_button_in_mods_menu` | `true`, как в v1 | кнопка, которая открывает страницу: пункт списка модов ModsList API, если он стоит; иначе или при `false` — кнопка в футере ангара, нужен OpenWG Gameface; без обоих модов кнопки нет |
| `show_friendly_fire` | `false`, как в v1 | список хитов показывает огонь по своим: хиты игрока по своей команде без урона |
| `battle_modes` | `{"random": "session", "competitive": "session", "training": "session", "fun": "session", "other": "session"}`, как в v1 | как хранятся бои каждой группы режимов: `off` — не хранится после боя, `session` — в памяти до закрытия игры или вытеснения (`BATTLES_IN_MEMORY`), `file` — ещё и в файле боя |

- Группы режимов — копия `data/battle_modes.py` v1 в `game/battle_modes.py`: `random`, `competitive`, `training`, `fun`, `other`. Тип боя ищется по имени в `constants.ARENA_GUI_TYPE` в момент вызова: режимы добавляют свои типы при старте клиента, после импорта мода. Тип без группы, в том числе режим нового патча, — `other`.
- Группы нет в файле — значение группы по умолчанию: штатный случай, файл от версии мода без этой группы. Неверное значение любой настройки (у группы — не `off`, `session`, `file`) — запись в `game.log`, действует прежнее: на старте это значение по умолчанию, перед боем — то, что в памяти.
- `JsonSettings` читает файл при старте и на каждом `AvatarReady`: правка файла между боями работает без перезапуска игры. Кроме `show_button_in_mods_menu`: кнопка ставится один раз, при старте.
- Файла нет — значения по умолчанию. Файл битый — `ValueError`, его ловит `error_boundary` в `app.py`: все настройки остаются прежними, мод стартует, бой записывается.
- Меню настроек страницы (шестерёнка справа от селектора боёв) меняет `show_friendly_fire`: клик переключает настройку и пишет файл (`JsonSettings.save`), список хитов меняется сразу. Остальные настройки — пока только в файле.

### Поток данных

```mermaid
flowchart LR
  client[клиент WoT] -->|хук, подписка| mapper[mapper]
  mapper -->|событие| bus[EventBus]
  bus -->|DEBUG| trace[файл трассы]
  bus --> handlers[handlers]
  handlers --> battle[Battle]
  handlers --> repo[BattleRepository]
  handlers --> archive[BattleArchive]
  repo -.-> queries[queries, позже]
  recordings[tests/battles/recordings] -.->|проигрыш| bus
```

## Логи

| Выход | Когда | Что |
| --- | --- | --- |
| Лог клиента (`game.log`) | всегда | только критические ошибки v2 (`ERROR` с traceback), их пишет граница ошибок, см. «Ошибки». Строки старта и других сообщений нет. Правило `.claude/rules/logging.md` |
| Трасса (свои файлы JSON Lines) | только при включённой настройке `debug` | всё: события, сырые вызовы клиента (с наблюдаемыми методами), решения мода, старт и стоп мода |

### Логгеры

- В каждом модуле `logging.getLogger(__name__)`: ветка пакета v2. Уровень ветки `ERROR`, `propagate = True`: в обработчики клиента идут только ошибки.
- Ветка трассы `<пакет>.trace`, `propagate = False`, поэтому её строки в лог клиента не попадают:
  - `trace.event`: события, пишет `EventBus`;
  - `trace.game`: сырые вызовы клиента, пишет `GameListeners`;
  - `trace.decision`: решения мода (`trace_started`, `app_started`, `app_stopped`, `battle_started`, `battle_saved`, `results_without_battle`).
- Настройка — вручную в `app.py`, только у логгеров ветки v2: `setLevel`, `propagate`, `addHandler`. `logging.config.dictConfig` не берём: в Python 2.7 он очищает реестр обработчиков всего процесса (`logging._handlers`) и по умолчанию выключает логгеры, созданные до него, то есть логи клиента и других модов.
- Отладка выключена: уровень ветки трассы выше `CRITICAL`. Код проверяет `logger.isEnabledFor(logging.DEBUG)` и не строит данные строки (перевод в JSON, разбор аргументов). Цена в релизе — одна проверка на вызов.
- `debug` читается на `AvatarReady`: смена посреди боя действует со следующего боя, трасса боя не обрывается на середине.

### Строка трассы

`JsonFormatter`, одна строка — один JSON-объект:

```json
{"time": 12.3456, "server_time": 734.21, "level": "DEBUG", "kind": "event", "name": "ShotDamageShown", "data": {...}}
```

- `time`: секунды от начала файла по часам ПК (`record.created`).
- `server_time`: из `extra` строки; `null`, когда его нет.
- `kind`: последняя часть имени логгера ветки трассы: `event`, `game`, `decision`.

### Файлы трассы

- Папка `logs/sagtary_armor_hits_v2/` в папке игры.
- `BattleTraceHandler` открывает файл старта сессии, затем новый файл на каждый `AvatarReady`. Файл боя идёт до следующего боя, потому что результаты боя приходят уже в ангаре.
- Имя: `trace_<дата>_<время>_<номер>_<start|battle>[_<arena_unique_id>].jsonl`.
- Первая строка файла — решение `trace_started`: версия мода, версия клиента, настройки.
- Steady State: хранятся последние `TRACE_BATTLES_KEPT = 20` файлов.
- Запись построчная, как у `logging.FileHandler`: строка, которая предшествовала исключению, уже на диске.
- Объём: трасса боя в 1.2–1.4 раза больше файла боя, 1.0–2.1 МБ (10 случайных боёв 2026-12-17).

## Ошибки

Главное правило: мод ни в коем случае не ломает игру и другие моды — ни их код, ни их логи.

Логирование максимально простое, без своей системы: критическая ошибка (мод повёл себя неверно) пишется в `game.log` каждый раз, как случилась. Ошибка, которая сыплется постоянно, тоже пишется каждый раз: без подавления, порогов и счётчиков, так её проще найти.

| Что | Куда |
| --- | --- |
| Критическая ошибка — неверное поведение мода (исключение v2) | `game.log`, всегда: `ERROR` с traceback |
| Всё остальное: старт и стоп мода, решения мода, штатные случаи (нет файла настроек, результаты без боя) | только трасса, при `debug` |

Клиент сам ошибки мода не гасит (код клиента):

| Где клиент вызывает мод | Что клиент делает с исключением |
| --- | --- |
| импорт `mod_*.py`, `init()` | `gui/mods/__init__.py` пропускает только `ImportError` и, молча, `AttributeError`; остальное доходит до `game.init`, там `BigWorld.quit()`: клиент закрывается |
| `fini()` | исключение прерывает `fini()` остальных модов |
| подписка на `Event` | `common/Event.py`: пишет исключение в лог и бросает дальше; слушатели после мода не вызываются, исключение уходит в код игры, который вызвал событие (например, вход в бой) |
| хук метода клиента | метод клиента уже отработал (обёртка вызывает его первым); исключение уходит в движок |

Поэтому в v2 есть граница ошибок (fault barrier, как Error Boundary в React) — единственное место с `try/except`, ровно на входах из клиента:

- точка входа: импорт пакета v2 и создание `App`, `App.start` в `init()`, `App.stop` в `fini()`;
- колбэк каждой подписки (`GameListeners`);
- слушатель каждого хука (`GameHooks`), после вызова метода клиента;
- в `ui/`: нажатие кнопки, слушатели `g_eventBus` и настройщики машины состояний лобби (`HitsPage`), кнопка в каждом футере (хук `_initChildren` через `GameHooks`).

Граница делает одно: пишет исключение с traceback в `game.log` (`logger.exception`) и возвращает управление клиенту. Ошибка при старте: v2 останавливает то, что успел запустить, и не работает до перезапуска игры. Ошибка в бою: пропадает событие, на котором она случилась, следующие идут; если они зависели от пропавшего (упал `AvatarReady` — боя в хранилище нет), падают и они, каждое со своей строкой в `game.log`.

Внутри границы — Fail Fast (PEP 20, Shore): код явный, ошибок не ловит и не прячет; своих перехватчиков, порогов, счётчиков ошибок и запасных значений нет. Ошибка — это баг, который ловят тесты до выпуска.

- Код кидает исключение там, где увидел ошибку: неизвестный бой — `BattleNotFound`, нет метода клиента — `AttributeError`, битый файл настроек — `ValueError` (дальше `app.py` он не идёт), сбой записи файла — `IOError`. Нет футера режима, который знает `ui/footer_button.py`, — `ImportError` или `AttributeError`: v2 не стартует, как без метода клиента.
- Проверка в игре на шаге 6: исключение, брошенное нарочно в `init()`, в подписке и в хуке, пишется в `game.log`, игра и v1 работают.
- При `debug` последняя строка трассы перед ошибкой — событие, которое её вызвало. Запись этого боя в тесте повторяет ошибку.

Steady State, без отдельной логики:

- в памяти только JSON-значения, без ссылок на сущности клиента;
- боёв в памяти не больше `BATTLES_IN_MEMORY`;
- файлов трассы не больше 20;
- файл боя пишется только на `AvatarLeft` и `BattleResultsReceived`, не в бою.

## Тесты

Окружение разработки: `.venv` (virtualenv для 2.7; модуля `venv` в 2.7 нет), в `.gitignore`. `requirements-dev.txt` — последние версии с поддержкой 2.7:

```text
pytest==4.6.11
pytest-cov==2.12.1
coverage==5.5
hypothesis==4.57.1
flake8==3.9.2
```

Запуск: `.venv\Scripts\python.exe -m pytest`. `build.py` перед сборкой запускает `flake8` по v2 и тестам, затем `pytest`; упало — пакет не собирается. Тесты идут секунды: `build.py --install` после каждой правки.

### Пирамида

| Уровень | Что проверяет | Подмены |
| --- | --- | --- |
| unit | правила `Battle`, обратимость `to_dict`/`from_dict` событий и боя, обработчики, `EventBus`, `serialize`, `JsonFormatter`; что и где кидает исключение | настоящий `InMemoryBattleRepository`, `FakeArchive` |
| integration | `JsonBattleArchive` и `BattleTraceHandler` во временной папке; `mapper` и `GameListeners` на заглушках клиента | заглушки модулей клиента в `sys.modules`: `BigWorld`, `Math`, `PlayerEvents`, `Vehicle`, арена |
| battles | expected: записи событий реальных боёв через `EventBus`, результат сравнивается с `.expected.json`; property: случайные искажения записей | `FakeArchive` |
| architecture | правило зависимостей | — |

- Фейки вместо моков: тест проверяет состояние (бой, сохранённые бои), а не порядок вызовов.
- Контрактный тест: один набор тестов `BattleArchive` гоняется на `FakeArchive` и на `JsonBattleArchive`, поэтому фейк ведёт себя как настоящий.
- Заглушки клиента мелкие: `game/` тонкий, а настоящее поведение клиента проверяют записи реальных боёв.
- Покрытие: `models` и `services` не ниже 95 % ветвей (`--cov-fail-under`). Меньше — значит, тест забыт.

### Тесты по записям боёв

Ожидаемый файл боя `.expected.json`, один раз проверенный глазами, лежит в репозитории; тест проигрывает запись событий и сравнивает результат с ним. Приём тот же, что `toMatchSnapshot()` в Jest.

1. Сыграть бой с включённой настройкой `debug`.
2. `tools/trace_to_recording.py <трасса> <дата>_<что>` пишет в `tests/battles/recordings/`: строки `kind == "event"` одного боя идут в `.events.jsonl`, их проигрыш — в `.expected.json`.
3. Проверить `.expected.json` глазами и закоммитить: это одобрение.
4. Правило поменялось намеренно: `pytest --update-expected` переписывает `.expected.json` (как `jest -u`), разница видна в `git diff`.

Полнота трассы: трасса и файл боя, записанные в одной игре (в настройках `debug` и `file` у группы режима). Проигрыш трассы равен файлу без `format_version`, `app_version`. Это доказывает, что трасса хранит все входы.

Property-тесты (Hypothesis) на каждой записи — искажения, которые клиент может дать штатно: событие игроков удвоено или переставлено с соседним, хвост боя обрезан (выход из игры), результаты пришли без боя. Свойства: исключений нет, инварианты держатся. Искажение, которого клиент дать не может (хит до `AvatarReady`), даёт явное исключение.

Инварианты боя:

- `battle_player_id` в `players` уникален; рекордер один и первый, если был `AvatarReady`.
- Соседние танки игрока: `vehicle_type_cd(vehicles[i].vehicle_descriptor) != vehicle_type_cd(vehicles[i + 1].vehicle_descriptor) and vehicles[i].server_time <= vehicles[i + 1].server_time`.
- Хит ссылается на игроков из `players`: `hit.target_battle_player_id` всегда, `hit.attacker_battle_player_id` когда `hit.attacker_battle_player_id != 0`.
- В каждом хите рекордер — цель или стрелок: `recorder.battle_player_id in (hit.target_battle_player_id, hit.attacker_battle_player_id)`.
- `team_result`, став не `None`, не меняется.
- `battle_player_id` в `battle_events`, `vehicle_ammo`, `damage_infos` и `target_battle_player_id` в `hit_directions` — рекордер.
- Снапшоты идут по времени: `snapshots[i].server_time < snapshots[i + 1].server_time`.
- У каждого хита есть снапшот: `any(snapshot.server_time == hit.server_time for snapshot in battle.snapshots)`.
- В снапшоте `battle_player_id` уникален и есть в `players`.
- Записи `battle_events`, `hit_directions`, `vehicle_ammo`, `damage_infos`, `shot_results`, `other_vehicle_damaged_devices` идут по времени: `records[i].server_time <= records[i + 1].server_time`.
- `archive.save` вызывается только при `settings.battle_modes[group_of(battle.arena_gui_type)] == 'file' and not battle.is_replay`.
- После `AvatarLeft` боя с `settings.battle_modes[group_of(battle.arena_gui_type)] == 'off' and not battle.is_replay` нет в `repository`.
- `json.dumps(battle.to_dict())` без ошибки и `Battle.from_dict(battle.to_dict()) == battle`.

Реплей игры для проверки `mapper`: один и тот же `.wotreplay` даёт те же вызовы сервера. Значит, события в трассах реплея до и после правки `mapper` совпадают, кроме `server_time` и `snapshot`: кадры клиента в двух просмотрах приходятся на разное время (разница до 3 мс), положение танков между пакетами сглаживает фильтр.

Набор записей:

- случайный бой до конца;
- выход до конца боя и результаты потом;
- учебный бой с ботами (имена не уникальны);
- режим с туманом войны (`arena.hasFogOfWarHiddenVehicles`);
- режим с возрождением (`arena_gui_type` 103);
- взвод, собранный в бою;
- реплей.

## Файл боя

- JSON, ключи `snake_case`. `FORMAT_VERSION = 1` не выпущен, поэтому формат меняется на месте, без конвертера (`.claude/rules/battle-file-format.md`).
- Записи событий хранят все входы, поэтому любой бой пересобирается новыми моделями из записи: смена состава файла для разработки ничего не теряет.
- Без сжатия и без компактного формата. gzip — когда таймлайн сделает файл большим: `zlib` встроен в клиент, `gzip` есть в его `common/Lib`.

### Структура

Файл `mods/sagtary_armor_hits_v2/battles/battle_<arena_unique_id>.json`, пишется в одну строку; ниже отформатирован для чтения:

```json
{
  "format_version": 1,
  "app_version": "2.0.0",
  "client_version": "v.2.4.2.1 #1011",
  "client_realm": "EU",
  "battle": {
    "arena_unique_id": 3112245891209364,
    "arena_type_id": 1245,
    "arena_gui_type": 1,
    "is_replay": false,
    "started_at": 1765012345.6,
    "start_server_time": 120.0,
    "end_server_time": 545.3,
    "team_result": "win"
  },
  "players": {
    "battle_player_id": [7, 12],
    "is_recorder": [1, 0],
    "name": ["Sagtary", "Enemy"],
    "clan_abbrev": ["", "ABC"],
    "team": [1, 2],
    "platoon": [0, 1]
  },
  "vehicles": {
    "battle_player_id": [7, 12],
    "server_time": [3.2, 3.2],
    "vehicle_descriptor": ["01141401140101010114010002002d0038004e00", "..."],
    "max_health": [1650, 1300]
  },
  "hits": {
    "kind": [0, 1],
    "server_time": [301.52, 315.08],
    "target_battle_player_id": [7, 7],
    "attacker_battle_player_id": [12, 12],
    "effects_index": [3, 5],
    "prefab_eff_index": [0, null],
    "damage": [240, 60],
    "damage_factor": [1, 1],
    "last_material_is_shield": [0, null],
    "shell_velocity": [950.0, null],
    "gun_installation_index": [0, 0],
    "center_x": [null, 101.9],
    "center_y": [null, 8.0],
    "center_z": [null, -31.5],
    "hit_points": {
      "hit_index": [0],
      "part_index": [1],
      "parent_part_index": [null],
      "start_x": [0.1], "start_y": [1.2], "start_z": [2.3],
      "end_x": [0.1], "end_y": [1.1], "end_z": [2.1],
      "hit_effect_code": [4],
      "hit_type": [4],
      "shell_type": [0],
      "caliber": [100.0]
    }
  },
  "snapshots": {
    "server_time": [301.52, 315.08],
    "camera_rotation_x": [0.12, 0.1],
    "camera_rotation_y": [1.45, 1.52],
    "vehicles": {
      "snapshot_index": [0, 0, 1],
      "battle_player_id": [7, 12, 7],
      "is_visible": [1, 0, 1],
      "is_alive": [1, 1, 1],
      "position_x": [102.4, 240.0, 103.9],
      "position_y": [8.1, 0.0, 8.2],
      "position_z": [-33.0, 115.5, -30.1],
      "rotation_x": [0.02, null, 0.02],
      "rotation_y": [1.571, null, 1.6],
      "rotation_z": [0.0, null, 0.0],
      "health": [1450, 1650, 1450],
      "turret_rotation_y": [0.3682, null, 0.3682],
      "gun_rotation_x": [-0.0465, null, -0.0465],
      "shell_params_switcher": [
        {"status": {"state": 1, "end_time": 0.0}, "public_status": {"is_active": 1, "last_active_shot_timestamp": 301.4}},
        null,
        {"status": {"state": 1, "end_time": 0.0}, "public_status": {"is_active": 1, "last_active_shot_timestamp": 301.4}}
      ]
    }
  },
  "battle_events": {
    "server_time": [301.52],
    "battle_player_id": [7],
    "event_type": [10],
    "target_battle_player_id": [12],
    "details": [2243011773726992],
    "count": [1]
  },
  "hit_directions": {
    "server_time": [301.52],
    "hit_dir_yaw": [-1.80265],
    "attacker_battle_player_id": [12],
    "damage": [240],
    "crits": [0],
    "is_blocked": [0],
    "is_shell_he": [0],
    "target_battle_player_id": [7],
    "attack_reason_id": [0]
  },
  "vehicle_ammo": {
    "server_time": [299.1],
    "battle_player_id": [7],
    "compact_descr": [1290],
    "quantity": [29],
    "quantity_in_clip": [1],
    "previous_stage": [0],
    "end_time": [0.0],
    "total_time": [-1],
    "index": [0]
  },
  "damage_infos": {
    "server_time": [301.52],
    "battle_player_id": [7],
    "extra_index": [167],
    "damage_index": [4],
    "attacker_battle_player_id": [12],
    "equipment_id": [0],
    "damage_ext_index": [0]
  },
  "shot_results": {
    "server_time": [302.4],
    "target_battle_player_id": [12],
    "hit_flags": [1048848],
    "gun_installation_index": [0]
  },
  "other_vehicle_damaged_devices": [
    {"server_time": 302.9, "target_battle_player_id": 12, "damaged_extras": [64, 66], "destroyed_extras": []},
    {"server_time": 305.1, "target_battle_player_id": 0, "damaged_extras": [], "destroyed_extras": []}
  ]
}
```

- Ключи — имена полей `namedtuple`, в их порядке. `null` — клиент значение не знает.
- Записи — колонками, в файле и в памяти: `players`, `vehicles`, `hits`, `snapshots`, `battle_events`, `hit_directions`, `vehicle_ammo`, `damage_infos`, `shot_results`. Колонка — список значений одного поля, строка `i` всех колонок — одна запись. Списком объектов — только `other_vehicle_damaged_devices`: в полях списки разной длины (`damaged_extras`, `destroyed_extras`), записей единицы (15 в 16 боях).
- `hits` — одни колонки на оба вида: `kind` — `0` выстрел (`SHOT`), `1` взрыв (`EXPLOSION`); поле, которого у вида нет, — `null` (`center_*` у выстрела; `hit_points`, `prefab_eff_index`, `last_material_is_shield`, `shell_velocity` у взрыва). Точки выстрелов — свои колонки `hits.hit_points`, строка на точку, `hit_index` — номер её хита, строки по порядку хитов и точек; точка, которую клиент не разобрал, — строка из `null`. `battle.hits[i]` собирает `ShotHit` с кортежем `hit_points` или `ExplosionHit` при чтении. Большой бой (685 хитов): в памяти 600 КБ → 126 КБ, в файле 327 КБ → 104 КБ.
- В памяти колонки — `Table` (`models/columns.py`), читается и меняется как список записей: запись собирается при чтении. Колонка числа — `array.array` с типом из `TYPES` записи: дробные — `'d'` (8 байт), целые — `'i'` (4 байта), флаги 0/1 — `'b'` (1 байт), маски из 32 бит (`crits`, `hit_flags`) — `'I'` (беззнаковое, 4 байта). Остальное — обычный список: строки (`name`, `clan_abbrev`, `vehicle_descriptor`), `details` (бывает больше `2^53`, 64-битного целого у `array.array` в Python 2.7 нет), `shell_params_switcher`. `None` — `NaN` в `'d'`, наименьшее число в целых со знаком, наибольшее в беззнаковых. Большой бой: эти 7 списков в памяти 485 КБ → 114 КБ, в файле 337 КБ → 98 КБ.
- Записи растут в порядке прихода. На месте меняется только строка `players` (слияние полей, «Правила `Battle`»): чего клиент не знает — `null`, потом дописывается.
- `client_version` — версия клиента, записавшего бой, строкой как есть (`helpers.getClientVersion()`: поле `version` файла `version.xml` клиента); `client_realm` — регион игры (`constants.CURRENT_REALM`: `EU`, `NA`, `ASIA`, `CT` — общий тест, `SB` — песочница и др.). В маппинге не участвуют: показ переводит номера в имена по таблицам запущенного клиента, старых таблиц у мода нет. Нужны, чтобы знать, те ли это таблицы: `extra_index`, `damaged_extras`, `destroyed_extras`, `damage_index`, `event_type`, биты `hit_flags`, `arena_gui_type`, id модулей в `vehicle_descriptor` — индексы в таблицах клиента, патч может их сдвинуть, а на общем тесте и в песочнице таблицы другие.
- Поддерживается только актуальная версия игры: код мода пишется и работает под неё. Бой, записанный другой версией игры (`client_version`, `client_realm`), мода (`app_version`) или файла (`format_version`), показ переводит по таблицам запущенного клиента и показывает с предупреждением, что часть данных может отображаться неверно.
- Время: каждый `server_time` — по часам сервера (`BigWorld.serverTime()`); `started_at` — Unix-время ПК. Любое время — секунды с точностью до миллисекунд, в JSON без степени (`to_time` в `game/serialize.py`): `server_time`, `started_at`, `end_time`, `last_active_shot_timestamp`, `period_end_time`, `wall_time`. Исключение — сырые аргументы вызовов клиента в трассе (`kind == "game"`): они как пришли.
- Дробные числа округляются при сборе (`to_rounded` в `game/serialize.py`) до знаков, ниже которых `float32` клиента или упаковка сервера ничего не несут; хвост из 17 цифр — след перевода `float32` в `double`. Метры (`position_*`, `center_*`, `start_*`, `end_*`) — 4 знака: `float32` на координатах 256–512 м хранит позицию с шагом 0.03 мм, точки хита приходят долями 0–255 от размера части, шаг 0.4–5.7 см. Углы корпуса и камеры (`rotation_x`, `rotation_y`, `rotation_z`, `camera_rotation_x`, `camera_rotation_y`) и `hit_dir_yaw` — 5: непрерывные `float32`. `turret_rotation_y`, `gun_rotation_x` — 4: 10 и 6 бит `gunAnglesPacked`, шаг 0.006–0.008 рад. `caliber` — 1: упакован с шагом 0.1 мм. `shell_velocity` — 2. В 11 боях v2 это 13.3 МБ → 10.5 МБ, с gzip — 1.70 → 0.83 МБ. Сырые аргументы в трассе — как пришли.
- Флаги клиента (`is_alive`, `is_active`, `last_material_is_shield`, `is_blocked`, `is_shell_he`) — `0` или `1`: тип `BOOL` в клиенте — `UINT8`. `is_visible` снапшота и `is_recorder` игрока — тоже `0` или `1`: так они ложатся в колонку `'b'`. Флаг мода `is_replay` объекта `battle` — `true` или `false`.
- Оси BigWorld: X — вправо, Y — вверх, Z — вперёд. Вектор — по полю на ось, суффикс `_x`, `_y`, `_z`: `position_x`, `position_y`, `position_z`, `center_*`, `start_*`, `end_*`; так они ложатся в колонки. Поворот — угол вокруг каждой оси в радианах: у корпуса `rotation_x` (`pitch`), `rotation_y` (`yaw`), `rotation_z` (`roll`); у башни, орудия и камеры — только нужные оси (`turret_rotation_y`, `gun_rotation_x`, `camera_rotation_x`, `camera_rotation_y`). Применяются, как в BigWorld, сначала `yaw`, потом `pitch`, потом `roll` (`Matrix.setRotateYPR((rotation_y, rotation_x, rotation_z))`). Имена как у объекта сцены three.js (`Object3D.position`, `Object3D.rotation`).
- Связи:
  - `vehicles[].battle_player_id`, `snapshots.vehicles.battle_player_id[]`, `hits[].target_battle_player_id`, `hits[].attacker_battle_player_id` указывают на `players[].battle_player_id`; `attacker_battle_player_id == 0` — стрелка нет;
  - танк игрока в хите — последний `vehicles[]` этого игрока с `vehicle.server_time <= hit.server_time`;
  - снапшот хита — номер `i` с `snapshots.server_time[i] == hit.server_time`, его танки — строки с `snapshots.vehicles.snapshot_index[j] == i`;
  - `battle_player_id`, `target_battle_player_id`, `attacker_battle_player_id` в `battle_events`, `hit_directions`, `vehicle_ammo`, `damage_infos`, `shot_results`, `other_vehicle_damaged_devices` указывают на `players[].battle_player_id`, когда не `0`;
- Процент здоровья сервер по танку не шлёт (только по команде, `arena.onTeamHealthPercentUpdate`). Показ считает его сам: `health` танка из снапшота, делённое на `max_health` его танка в `vehicles[]`. Пример: `1450 / 1650 ≈ 0.88`.
- `hit_points` — точки хита, разобранные в момент хита: каждая точка аргумента `hitPoints` (`networkID`, `segment`, `params`) через `DamageFromShotDecoder.parseHitPoint` клиента. Сырые точки в файл не пишутся, только в трассу (сырой вызов клиента). Разбору нужен живой компонент коллизий цели (`vehicle.appearance.collisions`): `getBoundingBox` части — перевести доли 0–255 из `segment` в метры, `maxStaticPartIndex`, `getParentPartIndex`, номер части по `networkID` через объект сцены. После хита его не прочитать, а разобранная точка содержит всё, что было в сырой. Точка, которую клиент разобрать не может, — `null`; у цели без коллизий — все.
- `part_index` — номер части в компоненте коллизий, как `partIndex` в `getPartName`: `0..maxStaticPartIndex` — статичная часть (корпус, башня и др.), отрицательный — подвижная по `segment` (`convertComponentIndex`), больше `maxStaticPartIndex` — подвижная по `networkID`. `parent_part_index` — `getParentPartIndex(part_index)` при `part_index > maxStaticPartIndex` (у такой части нет своего имени, игра берёт имя родителя), иначе `null`. `hit_effect_code` — `VEHICLE_HIT_EFFECT`; `hit_type`, `shell_type`, `caliber` — из `params` (`HitParamsEncoder.decode`).
- Точка, которую `parseHitPoint` не разобрал, — `null` (в колонках `hit_points` — строка из `null`); у цели без `isStarted` (компонента коллизий нет) — все точки `null`.
- `position_*` и `rotation_*` — в мире. `turret_rotation_y` — поворот башни относительно корпуса вокруг Y (`yaw`), одно число: других осей у башни нет; у машин без башни — поворот орудия по горизонтали в секторе `gun.turretYawLimits` (башня у них в описании есть, но невидима). `gun_rotation_x` — наклон орудия относительно башни вокруг X (`pitch`, минус — вверх), одно число. Клиент строит матрицы башни и орудия из тех же углов: `createRTMatrix(Vector3(turretYaw, 0, 0), ...)`, `createRTMatrix(Vector3(0, gunPitch, 0), ...)` (`AimingSystems`; там `Vector3` — `(yaw, pitch, roll)`, а не оси). Пример: `gunAnglesPacked == 36647` при `pitchLimits['absolute'] == (-0.349, 0.1396)` даёт `turret_rotation_y == 0.3682`, `gun_rotation_x == -0.0465`.
- `battle_events`, `hit_directions`, `vehicle_ammo`, `damage_infos` — данные моего танка (компонент `OwnVehicle`), значения сервера как есть, по записи на элемент списка. `battle_player_id` (в `hit_directions` — `target_battle_player_id`) всегда рекордер: данных союзника, за которым он наблюдает после смерти, в файле нет.
- `battle_events[].target_battle_player_id` — второй танк события: в событиях по мне (`event_type` 5 `TANKING`, 9 `RECEIVED_CRIT`, 10 `RECEIVED_DAMAGE`) это стрелок, в событиях моих хитов (6 `CRIT`, 7 `DAMAGE`) — цель.
- `details` — упакованные поля события (`BattleFeedbackCommon.BATTLE_EVENT_TYPE.packDamage`, `packCrits`). В примере: урон `details >> 25 & 65535 == 240`, тип снаряда `details >> 9 & 127 == 0`, золотой `details >> 8 & 1 == 1`. Тип снаряда здесь по `BATTLE_LOG_SHELL_TYPES`, не по `SHELL_TYPES_LIST` хита, см. «Показ». `details` бывает больше `2^53`: Python читает его точно, `JSON.parse` в JS — нет, поэтому `ui/` получает из `queries/` готовые значения, не `details`.
- В событиях моих хитов (6, 7) тип снаряда всегда `NONE_SHELL_TYPE` (127) и бит золота 0: проверено на 369 записях боёв (5930 событий). Золото своего снаряда — только по `vehicle_ammo`.
- `crits` в `hit_directions`: `crits & 4095` — повреждённые модули, `crits >> 12 & 4095` — уничтоженные, `crits >> 24 & 255` — выбывший экипаж (`crits_mask_parser.critsParserGenerator`). `is_blocked`, `is_shell_he` — `BOOL` сервера, приходит числом.
- `damage_index` — индекс в `DAMAGE_INFO_CODES` (в примере 4 — `DEVICE_DESTROYED_AT_SHOT`); `extra_index` — индекс в `extras` дескриптора танка `battle_player_id`.
- `shot_results` — результаты моих выстрелов (`PlayerAvatar.showShotResults`), значения сервера как есть, по записи на элемент `results`; записи одного вызова имеют один `server_time`. Результатов по уже уничтоженным танкам (бит `VEHICLE_WAS_DEAD_BEFORE_ATTACK`) в файле нет. Стрелок — рекордер: в 424 записях боёв среди 16 871 результата цель-рекордер 0 раз. `hit_flags` — биты `VEHICLE_HIT_FLAGS`; в примере `1048848` = `ATTACK_IS_DIRECT_PROJECTILE` (1048576) + `DEVICE_PIERCED_BY_PROJECTILE` (256) + `MATERIAL_WITH_POSITIVE_DF_PIERCED_BY_PROJECTILE` (16). Среди битов: `VEHICLE_KILLED`, `VEHICLE_WAS_DEAD_BEFORE_ATTACK`, `FIRE_STARTED`, `STUN_STARTED`, `RICOCHET`, пробития брони и модулей, повреждения модулей, гусениц и орудия, прямое попадание или сплэш. Имена битов — в `queries/`.
- `other_vehicle_damaged_devices` — модули танка в прицеле (`PlayerAvatar.showOtherVehicleDamagedDevices`), значения сервера как есть, запись на каждый вызов. `damaged_extras`, `destroyed_extras` — индексы в `extras` дескриптора танка `target_battle_player_id`, весь список на момент вызова; `target_battle_player_id == 0` — игра перестала следить. Повторяются; приходят только при умении видеть модули врага (в записях — 19 боёв из 424).
- `end_time` в `vehicle_ammo` — время сервера; при `end_time > 0` клиент показывает остаток `max(end_time − serverTime, 0)`.
- `start_*` и `end_*` в `hit_points` лежат в системе части `part_index`: для показа хита на модели танка этого хватает. В мир точку переводит показ: смещения частей — из `vehicle_descriptor` танка хита, положение и повороты — `position_*`, `rotation_*`, `turret_rotation_y`, `gun_rotation_x` цели из снапшота хита. Подвеску и колёса так не восстановить: это физика клиента, сервер её не шлёт.

## Показ, после сбора

Только экран в ангаре; в бою v2 ничего не показывает. Сторона чтения (CQRS), детали — отдельным планом:

- `queries/`: чистый код, из `Battle` в данные экрана: список боёв, строки хитов, правила фильтра, шаг выбора хита, место танка на миникарте по `bounding_box`. Сюда же смысл сырых значений: сторона хита, результат, тип снаряда.
- `ui/`: представления и view models Gameface (MVVM), ангар, камера, `DebugDrawer`; имена танков и карт из кэшей клиента. Тонкий слой: команда страницы — запрос в `queries/` — view model.
- Код Python, страница, скрипты, стили и компоненты Gameface у v2 свои; с v1 общие только картинки, см. «Общие ресурсы».
- Страница строится заново, как страница брони клиента (Vehicle Hub): окно Gameface (`WindowImpl`) в слое `SUB_VIEW` со своим alias, своё состояние лобби (`SFViewLobbyState`, дочернее `SubScopeSubLayerState`), вход в него открывает окно. Флага `HANGAR` у состояния нет, поэтому лобби показывает шапку страницы: кнопка «В ангар» закрывает страницу. Страница прозрачная и поддерживает полноэкранный режим (`viewEnv.setFullscreenModeSupported(true)`): шапка и футер поверх неё, ангар виден.
- Кнопка, которая открывает страницу: пункт списка модов ModsList API или кнопка в футере ангара; какая — по настройке `show_button_in_mods_menu` и модам, которые стоят. Кнопку в футер ставит OpenWG Gameface (`gf_mod_inject`): футер рисует только своих детей.
- Стоят ли чужие моды, `ui/` узнаёт по файлам в ресурсах игры (`ResMgr.isFile`), а не по `ImportError`: штатный случай — `if`, не исключение.
- Страница собирается из компонентов, как в React. Компонент — это:
  - модуль `ui/hits_page/<компонент>.py`: его view models и презентер. Презентер получает данные из `queries/` и заполняет свою часть view model страницы (`HitsPageModel`);
  - папка `HitsPage/components/<Компонент>/` страницы Gameface: скрипт и стиль. `mount<Компонент>(parent)` один раз делает узлы компонента и отдаёт `{ paths, draw }`: пути view model, которые компонент читает, и отрисовку. `HitsPage.js` монтирует компоненты, а `common/model.js` перерисовывает компонент, когда меняется его путь; изменение пути клиент сообщает только подписчикам этого пути, не путей выше.
  - Общие куски интерфейса (`ScrollView` и т. п.) — тоже компоненты; в `common/` только не-UI помощники (`dom.js`, `model.js`).
- Селектор боёв: бои из памяти (`BattleRepository.all()`: прочитанные при старте из файлов и бои этой сессии), новые сверху, выбран самый новый. Карточка и строка списка: картинка и имя карты (`ArenaType.g_cache[arena_type_id]`: `name`, `geometryName`), результат текстом клиента, первый танк рекордера в бою и сколько ещё (`vehicle_type_cds`; у болванки карт-тренинга — имя танка, который она копирует), время; список по дням (`backport.getShortDateFormat`). У боя без старта (`started_at is None`) дня и времени нет. Страница читает бои при открытии: бой, закончившийся при открытой странице, появится при следующем открытии.
- Тесты: `.expected.json` записей боёв на входе, ожидаемые данные экрана на выходе.

`shell_type` хита — из `hit_points`; у `explosion` его нет, для него правило 1 и условие на тип снаряда пропускаются. Модули клиента `queries/` не импортирует, поэтому дескриптор и снаряд читает через интерфейс `VehicleItems` (`services/interfaces.py`): снаряды орудия, снаряд по `compact_descr`, `extras` танка. Реализация на `items.vehicles` клиента — в `ui/`, в тестах — подделка.

Золотой ли снаряд, первое сработавшее правило:

1. `shells = [shot.shell for shot in VehicleDescr(attacker_vehicle.vehicle_descriptor).gun.shots if shot.shell.kindIdx == hit.shell_type]`, где `attacker_vehicle` — танк стрелка в хите (см. «Связи»); при `len(shells) == 1` — `shells[0].isGold`.
2. Хит по мне: событие этого хита с `event_type in (5, 9, 10)` и `(event.details >> 9 & 127) in LOG_SHELL_TYPES[hit.shell_type]` — `event.details >> 8 & 1`.
3. Мой хит: `isGold` снаряда `compact_descr` выстрела этого хита в `vehicle_ammo`.
4. Иначе `None`.

`LOG_SHELL_TYPES` — соответствие типов хита (`SHELL_TYPES_LIST`) типам событий (`BATTLE_LOG_SHELL_TYPES`):

| Снаряд | `SHELL_TYPES_LIST` | `BATTLE_LOG_SHELL_TYPES` |
| --- | --- | --- |
| `HOLLOW_CHARGE` | 0 | 0 |
| `HIGH_EXPLOSIVE` | 1 | 5 `HE_MODERN`, 6 `HE_LEGACY_STUN`, 7 `HE_LEGACY_NO_STUN` |
| `ARMOR_PIERCING` | 2 | 1 |
| `ARMOR_PIERCING_HE` | 3 | 2 |
| `ARMOR_PIERCING_CR` | 4 | 3 |
| `SMOKE` | 5 | 4 |

Правило 1 решает не всё: у 158 орудий есть обычный и золотой снаряд одного типа, и эффекты (`effectsIndex`) у них одинаковые. Игра сама показывает золото только для хитов по мне, из тех же событий (`damage_log_panel._getShellTypeBg`, `isShellGold()`).

Остальное из записей моего танка:

- Криты моего хита (`queries/dealt_crits.py`): число — его событие `event_type == 6`, `value = event.details >> 24 & 65535`; `value == event.count` — по одному у каждого хита события, `event.count > 1` и `value > event.count` — число у хита неизвестно. Число считает типы модулей и роли экипажа, не штуки. Гусеница, орудие и пожар — `hit_flags` его `shot_results`; повреждён модуль или уничтожен, клиент не знает.
- Криты хита по мне: маска `crits` его `hit_directions`; модуль или член экипажа `extras[extra_index]` моего танка из его `damage_infos`.
- Направление хита по мне, когда стрелка не видно: `hit_directions[].hit_dir_yaw`.
- Режим выстрела стрелка: событие хита — `details >> 51 & 31` у урона, `details >> 49 & 31` у критов (`BATTLE_LOG_MECHANIC_SHOT`).
- Режим выстрела без события: `shell_params_switcher.public_status.last_active_shot_timestamp` стрелка в снапшоте хита. v1 считает выстрел калиброванным при `abs(hit.server_time − last_active_shot_timestamp) <= 1.0`; окно проверено на шаге 5. Событие, если есть, важнее.

Строка списка хитов (`queries/hit_rows.py`), как в v1:

- Сторона: `hits[].target_battle_player_id == recorder` — по мне, иначе — мой хит.
- Результат: `hits[].damage > 0` — урон; иначе по `hit_effect_code` последней разобранной точки: `VEHICLE_HIT_EFFECT.RICOCHETS` — рикошет, `PIERCED_HITS` — пробитие без урона, остальное — блок; у `explosion` и хита без разобранных точек — блок.
- Тип снаряда на плашке: `shell_type` первой разобранной точки; у `explosion` — `HIGH_EXPLOSIVE`.
- Огонь по своим: `players[].team` стрелка `== players[].team` цели и `hits[].damage == 0`; скрыт, пока `show_friendly_fire == false`.
- Время — от начала боя: `hits[].server_time − start_server_time`; без начала боя — пусто.

## Общие ресурсы

С v1 общие только картинки: иконки, миникарта, хиты, модули, снаряды, сцена, страница мода (`resources/gui/maps/sagtary_armor_hits/`), одна копия на оба мода. Всё остальное у v2 своё.

- Картинки принадлежат пакету `.wotmod`, а не v1: когда v1 уйдёт, они остаются.
- Пока жив v1, картинка меняется только совместимо: новую можно добавить; если меняется существующая, экран v1 проверяется в игре. Несовместимое изменение — новый файл рядом.
- Свои у v2: страницы, скрипты, стили и компоненты Gameface (`resources/gui/gameface/mods/sagtary_armor_hits_v2/`), их объявления (`resources/gui/gen_resources/sagtary_armor_hits_v2.json`, `id` `R.mods.sagtary_armor_hits_v2.views.*`), view models, тексты в Python. Компоненты v1 (`CheckBox`, `DropMenu`, `ScrollView` и др.) v2 не берёт.
- Скрипты OpenWG Gameface (`gui/gameface/mods/libs/`) — чужого мода, не v1: v2 ими пользуется.

## Шаги

Каждый шаг оставляет мод рабочим (Strangler Fig): собирается, ставится (`build.py --install`), v1 работает как раньше. Старый v2 (`collect/`, `store/`) пишет файл боя до шага 6, затем удаляется.

Состояние на 2026-12-17: код и тесты шагов 1–6, `tools/` и документы шага 8 готовы, старый v2 убран. На 10 случайных боях (версия 2.4.2.2) пройдена проверка шага 5, проверена полнота трассы (проигрыш равен файлу у всех 10) и сделаны замеры шага 7. После этих боёв добавлены отсев хитов по уничтоженным и данных союзника: в игре ещё не проверены. Осталось: исключения шага 6 в игре, записи боёв шага 7.

1. Инструменты: `.venv`, `requirements-dev.txt`, `setup.cfg`, `.gitignore`; `tests/conftest.py`, архитектурный тест. `build.py` запускает `flake8` и `pytest` перед сборкой.
2. `models/`: события, `Battle` с правилами, инварианты; unit-тесты. Код новый; из старого v2 берутся только факты о клиенте (`.claude/rules/battle-modes.md`, формулы периодов).
3. `services/`: интерфейсы, обработчики, `EventBus`; unit-тесты с `FakeArchive`.
4. `storage/`: `InMemoryBattleRepository`, `JsonBattleArchive`, `JsonFormatter`, `BattleTraceHandler`; интеграционные и контрактные тесты.
5. `game/`: `hooks`, `serialize`, `mapper`, `GameListeners` с хуками только для трассы; тесты на заглушках клиента. Проверка в игре (счёт по трассе даёт `tools/trace_report.py <трасса>`):
   - сервер не зовёт `PlayerAvatar.onBattleEvents`, `showOwnVehicleHitDirection`, `updateVehicleAmmo`, `showVehicleDamageInfo` напрямую: каждый вызов пришёл из компонента `OwnVehicle`; четыре хука для этой проверки убраны;
   - `update_vehicleAmmoList` получает изменённый элемент, при переходе наблюдателя к другому танку — весь список; смены снаряда в слоте (`resetVehicleAmmo`) не было ни разу;
   - на выстрел `quantity` снаряда в `vehicle_ammo` меньше на 1, на залп двухстволки — сразу на 2;
   - новый `publicStatus.lastActiveShotTimestamp` компонента `ShellParamsSwitcherController` приходит до хита этого выстрела: `hit.server_time − last_active_shot_timestamp` от −0.04 до 0.36 с, следующее значение — 8.65 с, окно 1.0 с подходит.
6. `app.py`, `config.py`, `JsonSettings`, точка входа `mod_sagtary_armor_hits_v2.py`. Из v1 убрать старый v2: строки v2 в `mod_sagtary_armor_hits.py`, `collect/`, `store/`, `V2_*` в `config.py`. Проверить в игре: v1 работает как раньше, v2 пишет файл боя (в настройках у групп `battle_modes` — `file`: по умолчанию `session`, файла нет), при `debug` пишется трасса; исключение, брошенное нарочно в `init()`, в подписке и в хуке, пишется в `game.log`, а игра и v1 работают (см. «Ошибки»).
7. Реальные бои с `debug` и `file` у групп `battle_modes` в настройках: набор записей; `tools/`; тесты по записям боёв, полнота трассы, property-тесты; замер объёма трассы и файла боя со снапшотами.
8. Документы:
   - раздел v2 в `docs/architecture.md`;
   - `.claude/rules/logging.md`: у v2 в лог клиента только критические ошибки, всё остальное — трасса при `debug`;
   - новое правило `.claude/rules/python-style.md` для v2 из раздела «Стиль кода»;
   - пометка в [architecture-plan.md](architecture-plan.md), что его «Шаги» заменены этим планом.
9. Показ в ангаре — отдельным планом. Итерации:
   1. Кнопка и пустая страница поверх ангара (см. «Показ»), без камеры брони и переезда танка. Код и тесты на заглушках готовы 2026-12-19; в игре не проверено.
   2. Селектор боёв: карточка выбранного боя и список боёв сессии, как в v1. Код и тесты на заглушках готовы 2026-12-19; в игре не проверено.
   3. Список хитов слева, без миникарты: выбор боя в селекторе показывает его хиты; фильтр сторон и результатов, как в v1, держится до закрытия игры; выбор хита, стрелки, позиция «1 / 90»; клик по хиту только выбирает его. Сопоставление записей с хитами, золото, криты и режим выстрела — в `queries/`. Меню настроек с `show_friendly_fire`. Код и тесты на заглушках готовы 2026-12-19; в игре не проверено.
   4. Танк хита в ангаре (`ui/hangar/`). Ангар остаётся как на главной: танк не переезжает, камера та же. Выбранный хит показывает танк цели с модулями боя (`HitRow.target_vehicle_descriptor`), без хита (хитов не показано, также из-за фильтра) — ангар пустой; танк боя, как в v1, без камуфляжа и стиля, только национальные эмблемы, и без отметок на стволе (клиент нарисовал бы там твои отметки этого типа); больше ничего от хита (поза, линии, камера по снаряду) пока нет. Камера свободная, как в v1: без коллизий, наклон ±1.5 рад; неподвижная: idle-облёт и параллакс клиента выключены; мышь над сценой её крутит, выбор хита её не двигает. Код и тесты на заглушках готовы 2026-12-19; в игре проверено 2026-12-19 (сценарии L и I), кроме скрытия отметок и пустого ангара без хита.
   5. Оверлей брони внизу страницы, как в v1, пока без кнопок и тогглов сцены: выпадающий список типов страницы брони клиента (без оверлея, номинальная броня, вероятность пробития; тексты клиента), при открытии страницы — вероятность пробития. Внизу по центру экрана — полоса сцены: список первым, кнопки сцены лягут в ту же полосу справа от него. Оверлей — компонент брони клиента на танке ангара (`ui/hangar/armor.py`); вероятность пробития — по выстрелу выбранного хита: первый выстрел пушки стрелка (`HitRow.attacker_vehicle_descriptor`) с типом снаряда хита и его голдовостью (любой, если не известна); без выстрела — номинальная броня. Код и тесты на заглушках готовы 2026-12-20; в игре не проверено.
   6. Escape на странице без открытого меню закрывает её (состояние страницы идёт назад, `goBack`), как кнопка ангара в шапке; открытое меню Escape закрывает первым. Код и тесты на заглушках готовы 2026-12-20; в игре проверено 2026-12-20.
   7. Меню настроек по варианту C дизайна: заголовок «Settings» (текст клиента); чекбоксы `show_friendly_fire`, `show_button_in_mods_menu` (с подписью о перезапуске), `debug`; хранение боёв по группам режимов — значение справа в строке группы, выбор в списке под ним; сохранить выбранный бой на диск; удалить все бои, в памяти и на диске, с вопросом на месте строки и кнопками клиента; внизу ссылка на страницу мода с жуком и лайком. Итог сохранения и удаления — сообщение клиента (`SystemMessages`). Выбранный тип оверлея запоминается в файле настроек (`armor_overlay`), в меню его нет. Код и тесты на заглушках готовы 2026-12-20; в игре проверено 2026-12-20 (сценарии F, M3).
   8. Траектория выбранного хита на танке, как в v1 (`ui/hangar/shot.py`, `hit_way.py`, `shapes.py`, `shell_model.py`; данные — `queries/hit_scene.py`, `HitRow.scene`). Башня и орудие повёрнуты, как у цели в снапшоте хита (`turret_rotation_y`, `gun_rotation_x`). Линии — `DebugDrawer` поверх оверлея: сплошная до первой точки, пунктир после рикошета и разнесённой брони и наружу после последнего рикошета, у фугаса только до первой точки, разрыв рядом — шар, пунктир на 1 м вверх и фугас вертикально над ним (центр разрыва переводится в систему танка по `position_*`, `rotation_*` цели; калибр — у фугаса орудия стрелка; вида стрелка нет: откуда прилетел снаряд, неизвестно). В начале линии своя модель снаряда по типу из простых фигур, широкая полоса цвета фона иконки клиента, ширина — калибр, не меньше 100 мм, у неизвестного — 170 мм. Камера при выборе хита летит к первой точке: по умолчанию вид стрелка со сдвигом вбок и вверх, чтобы видеть линию; тоггл вида стрелка — вдоль линии, вместо модели снаряда прицел (меняет их только тоггл). Справа от списка оверлея — тоггл вида стрелка и сброс камеры (иконки v1, подсказки — `showTooltip` OpenWG Gameface). Код и тесты на заглушках готовы 2026-12-22; в игре не проверено.
   9. Тултип брони под мышью, как в v1 (`ui/hangar/armor_tooltip.py`): окно клиента `ArmorTooltipWindow`, как на странице брони. Обновляется по событиям мыши игры (`g_mouseEventHandlers`), пока клиент держит мышь над танком (`onMouseEnter`, `onMouseExit`, `lockVehicleSelectable`) и над сценой; таймеров нет. Окно создаётся только там, где луч мыши встречает броню, и заполняется до `load()`: пустое окно клиент показывает через 3 с («Size calculation timeout»). Тип оверлея и параметры снаряда — от `HangarArmor`. После ошибки тултип выключен до следующего открытия страницы. Код и тесты на заглушках готовы 2026-12-22; в игре не проверено.
   10. Миникарта внизу левой панели, под списком хитов, как в v1 (`queries/minimap.py`, `ui/hits_page/minimap.py`, `ui/battle_atlas.py`, `components/Minimap/`): карта клиента сверху и танки из снапшота выбранного хита (момент попадания; момент выстрела бой не хранит), иконки — из атласа боя клиента. Слои сверху вниз: рекордер, второй участник хита, взводные, враги, союзники; внутри стороны — ЛТ, ПТ, СТ, САУ, ТТ. Арки направления орудия (`rotation_y + turret_rotation_y`) — в том же порядке, все под всеми иконками. Рядом с иконкой, кроме рекордера, — короткое название танка цвета кольца здоровья его стороны с мягкой тенью, без плашки, над арками и под всеми иконками. Линия выстрела упрощённая, трассеров бой не хранит: прямая от места стрелка до места цели в снапшоте хита, зелёная у моего хита, красная у хита по мне; если стрелка в снапшоте нет — гаснущий луч от цели до края карты по `hit_directions[].hit_dir_yaw + π` (`hit_dir_yaw` — направление полёта снаряда в мире: на 1720 хитах с видимым стрелком медиана отклонения 0.4°); если нет цели — луч от стрелка по орудию. Уничтоженные не показаны, кроме участников хита. У взводных свой цвет, золотой; в v1 они зелёные. Арка — белая картинка маской, цвет стороны из CSS: у танка с кольцом от края кольца (`gun_corner.png`), у танка без кольца из центра (`turret_player.png`). Вокруг иконки — кольцо здоровья, у рекордера белое: `health` снапшота минус урон этого хита и хитов перед ним в тот же момент (здоровье в снапшоте — до урона всех хитов его момента: 96 боёв, 7394 хита) к `max_health` из `vehicles[]`; с нулём остаётся только тёмная подложка с тенью, без известного здоровья кольца нет. Кольцо — две картинки 128×128 без цвета стороны: подложка с тенью (`health_back.png`) и белая маска (`health_ring.png`), цвет и доля из кода. Масштаб — кнопки `x1 x2 x4` в заголовке (`components/ToggleGroup/`) и перемещение карты мышью; смена масштаба и другой хит (`hitKey`) ставят в середину рекордера, в границах карты; масштаб держится, пока открыта страница; автозума и центрирования на выстреле нет. Код и тесты на заглушках готовы 2026-12-23; в игре не проверено.
   11. Детали хита в правой колонке, как в v1 (`queries/hit_details.py`, `queries/device_damage.py`, `ui/hits_page/hit_details.py`, `vehicle_card.py`, `damaged_devices.py`, `ui/hangar/hit_armor.py`, `components/HitDetails/`, `VehicleCard/`, `DamagedDevices/`): карточки стрелка и цели, урон, пробитие, броня, угол, дистанция, криты: у хита по мне схема модулей и экипажа, у хита по врагу (`queries/dealt_crits.py`) строки с иконками «гусеница(-ы)» или «колесо(-а)», «орудие», «пожар» и «модуль или экипаж» для остальных, без иконки, с числом от двух. Отличия от v1: нет отклонения урона в процентах, нет пояснения под критами. Броня, угол и шанс пробития считаются на танке ангара, в бою их нет. Код и тесты на заглушках готовы 2026-12-23; в игре не проверено.

## Решения

- Показ только в ангаре.
- v2 — отдельный мод: с v1 общие только картинки; код Python, страницы и компоненты Gameface свои.
- `BATTLES_IN_MEMORY = 50` (сырой бой 0.2–2.5 МБ, до ~100 МБ в клиенте). Замер на 10 случайных боях 2026-12-17: файл боя со снапшотами 0.8–1.7 МБ, почти всё — снапшоты; трасса 1.0–2.1 МБ. Если память в клиенте велика — меньше `BATTLES_IN_MEMORY`.
- Снапшот хранит только сырые значения сервера (`position_*`, `rotation_*`, `health`, `turret_rotation_y` и `gun_rotation_x` из `gunAnglesPacked`, `shell_params_switcher` из компонента `ShellParamsSwitcherController`), без матриц частей и `getAimParams()`: их клиент вычисляет. Точку хита в мир переводит показ из `vehicle_descriptor` и снапшота. От клиента — `camera_rotation_x`, `camera_rotation_y` (камеру сервер не знает) и `health` танка с `is_visible` 0: последнее, которое клиент видел сам. Отдельного поля нет: по `is_visible` ясно, точное оно или последнее известное.
- `max_health` — в `vehicles[]` рядом с дескриптором, значение сервера из списка арены; процент здоровья считает показ.
- Трассеры не хранятся ни в файле боя, ни в трассе отладки: `showTracer`, `stopTracer` не перехватываются.
- Данные моего танка — четыре списка `battle_events`, `hit_directions`, `vehicle_ammo`, `damage_infos`, сырыми значениями компонента `OwnVehicle`, не методов `PlayerAvatar`: там клиент часть значений вычисляет. Только рекордера: данные союзника, за которым он наблюдает после смерти, в бой не идут. Золотой ли снаряд, криты и режим выстрела вычисляет `queries/`: сначала дескриптор, потом записи.
- Результаты моих выстрелов (`shot_results`) и модули танка в прицеле (`other_vehicle_damaged_devices`) — сырыми аргументами методов `PlayerAvatar`, по хуку. Мод их только слушает: `cell.monitorVehicleDamagedDevices` не зовёт, по таймеру ничего не опрашивает.
- Позиции и состояние танков — отдельно, снапшоты `snapshots` колонками, связь с хитом только по `server_time`. Снапшот только на хитах; снапшоты по таймеру — вместе с таймлайном.
- Хит хранит только данные сервера (аргументы, точки — разобранными); всё, что дочитано у клиента, — в снапшоте.
- Хиты по уже уничтоженным танкам и результаты моих выстрелов по ним в бой не идут, как хиты в v1: урона у них нет. Отсев при сборе, в `mapper`, а не в показе.
- В бой идут только хиты рекордера: он стрелок или цель. Клиент получает хиты по всем танкам, которые знает, и в 11 боях 2026-12-17/18 чужие хиты — 1576 из 1768, а их снапшоты — 80% файла. Отсев в `mapper`: для чужого хита не разбираются точки и не собирается снапшот.
- Точки хита в файле — только разобранные (`part_index`, `parent_part_index`, `start_*`, `end_*`, `hit_effect_code`, `hit_type`, `shell_type`, `caliber`): разбор возможен только в момент хита, а сырая точка не даёт ничего сверх разобранной. Сырые точки — только в трассе.
- Файл боя — JSON без сжатия; gzip — когда понадобится.
- Хранение боёв по группам режимов, как в v1 (`battle_modes`: `off`, `session`, `file`); новый режим патча попадает в `other`. Отличия от v1: бой `off` собирается в бою и убирается из памяти на `AvatarLeft`; при неверном значении группы действует прежнее, на старте — значение по умолчанию.
- Мод ни в коем случае не ломает игру и другие моды: граница ошибок на входах из клиента пишет исключение в `game.log` и возвращает управление. В `game.log` только критические ошибки мода, каждая каждый раз, без подавления повторов; всё остальное — в трассе при `debug`.
- Поддерживается только актуальная версия игры. Бои другой версии игры, мода или файла показываются по текущим таблицам с предупреждением.
- Все имена v2 новые: папки (`mods/sagtary_armor_hits_v2/`, `logs/sagtary_armor_hits_v2/`), файлы, логгеры, `id` своих ресурсов не пересекаются с v1 и старым v2; общие только картинки.
- Внутри границы код максимально простой и явный: ошибки не ловятся, порогов и счётчиков ошибок нет (Fail Fast).
- Показ v2 — своя страница Gameface из своих компонентов, не разметка и не компоненты v1: UI v2 меняется, не задевая v1. Страница строится как страница брони клиента.
- Имена папок и классов — привычные в вебе (`models`, `services`, `storage`, `game`, `app.py`, `EventBus`); соответствие книге — в «Стандартах».
