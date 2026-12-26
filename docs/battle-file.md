# Файл боя

`mods/sagtary_armor_hits/battles/battle_<arena_unique_id>.json` в папке игры, один бой — один файл. JSON в одну строку, без сжатия. Формат 5 (`FORMAT_VERSION` в `storage/json_archive.py`), правила смены формата — `.claude/rules/battle-file-format.md`. Файл — это `Battle.to_dict()` (`models/battle.py`) и две версии перед ним.

Откуда клиент берёт эти данные — [client-data.md](client-data.md).

## Структура

Ниже файл отформатирован для чтения:

```json
{
  "format_version": 5,
  "app_version": "2.0.0",
  "client_version": "v.2.4.2.2 #1018",
  "client_realm": "EU",
  "battle": {
    "arena_unique_id": 3112245891209364,
    "arena_type_id": 1245,
    "arena_gui_type": 1,
    "is_replay": false,
    "started_at": 1765012345.6,
    "start_server_time": 120.0,
    "end_server_time": 545.3,
    "time_limit": 900.0,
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
      "health": [1450, 1300, 1210],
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
  ],
  "vehicle_deaths": {
    "server_time": [340.7],
    "battle_player_id": [12],
    "health": [0],
    "attacker_battle_player_id": [7],
    "attack_reason_id": [0]
  }
}
```

## Общие правила

- Ключи — имена полей Python, в их порядке. `null` — клиент значение не знает.
- Записи лежат колонками: колонка — список значений одного поля, строка `i` всех колонок — одна запись. Списком объектов — только `other_vehicle_damaged_devices`: в его полях списки разной длины, а записей единицы.
- `vehicle_deaths` есть в файле, только когда он не пуст: рекордер кого-то уничтожил. Остальные списки есть всегда.
- Записи растут в порядке прихода. На месте меняется только строка `players`: чего клиент не знал, дописывается потом. Новое значение заменяет старое, когда `new is not None and (new or old is None)`.
- Стороны хита, результата, золотого ли снаряда, критов и режима выстрела в файле нет: их считает `queries/` при показе. Не от сервера в файле только камера и последнее известное здоровье танка, которого клиент не видит (см. «Снапшоты»).
- Флаги клиента (`is_alive`, `is_active`, `last_material_is_shield`, `is_blocked`, `is_shell_he`), `is_visible` и `is_recorder` — `0` или `1`. Флаг мода `is_replay` — `true` или `false`.
- В памяти колонки — `Table` и `Columns` (`models/columns.py`): числа в `array.array` с типом из `TYPES` записи, запись собирается при чтении. `None` — `NaN` у дробных, наименьшее число типа у целых со знаком, наибольшее у беззнаковых. Обычным списком — строки, `details` (бывает больше `2^53`, 64-битного целого у `array.array` в Python 2.7 нет) и `shell_params_switcher`.

## Числа

- Время — секунды с точностью до миллисекунд. `server_time`, `start_server_time`, `end_server_time`, `end_time`, `last_active_shot_timestamp` — по часам сервера (`BigWorld.serverTime()`), `started_at` — Unix-время компьютера; у реплея это время просмотра.
- Дробные округляются при сборе (`to_rounded` в `game/serialize.py`) до знаков, ниже которых `float32` клиента или упаковка сервера ничего не несут:

| Поля | Знаков | Почему |
| --- | --- | --- |
| `position_*`, `center_*`, `start_*`, `end_*`, метры | 4 | `float32` на координатах 256–512 м хранит шаг 0.03 мм; точки хита приходят долями 0–255 от размера части, шаг 0.4–5.7 см |
| `rotation_*`, `camera_rotation_*`, `hit_dir_yaw`, радианы | 5 | непрерывные `float32` |
| `turret_rotation_y`, `gun_rotation_x`, радианы | 4 | 10 и 6 бит `gunAnglesPacked`, шаг 0.006–0.008 |
| `caliber`, мм | 1 | упакован с шагом 0.1 |
| `shell_velocity`, м/с | 2 | |

- Оси BigWorld: X — вправо, Y — вверх, Z — вперёд. Вектор — по полю на ось, суффикс `_x`, `_y`, `_z`.
- Поворот — угол вокруг каждой оси: `rotation_x` (`pitch`), `rotation_y` (`yaw`), `rotation_z` (`roll`). Применяются как в BigWorld, сначала `yaw`, потом `pitch`, потом `roll`: `Matrix.setRotateYPR((rotation_y, rotation_x, rotation_z))`.

## Связи

- Игрок в бою — `players[].battle_player_id`, это `vehicleID` арены (`.claude/rules/battle-modes.md`). На него указывает каждое поле `*battle_player_id`; `0` — игрока нет.
- Рекордер — игрок с `is_recorder == 1`, он первый в `players`.
- Танк игрока в хите — последняя запись `vehicles[]` этого игрока с `vehicle.server_time <= hit.server_time`.
- Снапшот хита — тот, у которого `snapshot.server_time == hit.server_time`. Его танки — строки `snapshots.vehicles` с `snapshot_index`, равным его номеру. Состояние цели и стрелка — строки с `battle_player_id`, равным `hit.target_battle_player_id` и `hit.attacker_battle_player_id`.

## Бой

- `client_version` — `helpers.getClientVersion()`, `client_realm` — `constants.CURRENT_REALM` (`EU`, `NA`, `ASIA`, `CT` — общий тест, `SB` — песочница и др.). Многие числа файла — индексы в таблицах клиента: `extra_index`, `damaged_extras`, `destroyed_extras`, `damage_index`, `event_type`, биты `hit_flags`, `arena_gui_type`, id модулей в `vehicle_descriptor`. Патч может их сдвинуть, а на общем тесте и в песочнице таблицы другие. Показ переводит их по таблицам запущенного клиента, старых таблиц у мода нет.
- `start_server_time` — начало периода боя, `period_end_time − period_length`; `end_server_time` — начало периода после боя; `time_limit` — сколько секунд даётся на бой; `started_at = wall_time − (server_time − start_server_time)`.
- `team_result` — `win`, `draw`, `lose` или `null`. Берётся из конца раунда (`winner_team`, `0` — ничья) или из результатов боя (`isWinner`: `1`, `0`, `−1`), что придёт первым; потом не меняется.

## Игроки и танки

- Новая запись в `vehicles` — когда у игрока сменился тип танка (`vehicle_type_cd`), а не строка дескриптора: у одного танка она бывает с оборудованием и без него (`.claude/rules/battle-modes.md`).
- `vehicle_descriptor` — компактный дескриптор в hex. `max_health` — значение сервера из списка арены, а не вычисленное клиентом `typeDescriptor.maxHealth`.
- Танка, которого клиент не знает (туман войны), в `vehicles` нет.

## Хиты

- В бою только хиты рекордера: он цель или стрелок. Клиент получает хиты по всем танкам, которые знает: в 11 боях 2026-12-17/18 чужих было 1576 из 1768, а их снапшоты занимали 80 % файла.
- Нет хитов по уже уничтоженным танкам: `not vehicle.isAlive() and not damage`. Одного `health <= 0` мало: у утонувшего и у танка без экипажа здоровье остаётся больше 0. Одного `isAlive()` тоже: у хита, который выбил экипаж, он уже `False`, но урон есть.
- `kind` — `0` выстрел (`showDamageFromShot`), `1` взрыв рядом (`showDamageFromExplosion`). Поле, которого у вида нет, — `null`: `center_*` у выстрела; `prefab_eff_index`, `last_material_is_shield`, `shell_velocity` у взрыва.
- `center_*` — центр взрыва в мире.

`hit_points` — точки выстрелов, строка на точку, `hit_index` — номер её хита. Их разбирает клиент в момент хита (`DamageFromShotDecoder.parseHitPoint`): для разбора нужна модель столкновений живой цели, потом её не прочитать. Точка, которую разобрать нельзя, — строка из `null`; у цели без модели такие все. Сырые точки есть только в трассе.

- `part_index` — номер части в модели столкновений: `0..maxStaticPartIndex` — статичная часть (шасси, корпус, башня, орудие и др.), отрицательный — подвижная по `segment`, больше `maxStaticPartIndex` — подвижная по `networkID`. У последней нет своего имени, поэтому есть `parent_part_index`, иначе он `null`.
- `start_*`, `end_*` — в осях части `part_index`. Для показа на модели этого хватает; в мир точку переводят смещения частей из `vehicle_descriptor` и поза цели из снапшота. Подвеску и колёса так не восстановить: это физика клиента. Где на этом отрезке броня — [client-data.md](client-data.md), «Где броня на отрезке точки хита».
- `hit_effect_code` — `VEHICLE_HIT_EFFECT` (пробил, рикошет, не пробил и др.); `shell_type` — индекс в `SHELL_TYPES_LIST`.

## Снапшоты

Снапшот — все танки, место которых клиент знает в момент хита, и поворот камеры. Один на момент: несколько хитов одного кадра делят один снапшот. Сейчас снапшоты есть только на хитах.

| Танк | `is_visible` | `position_*` | `rotation_*`, `turret_rotation_y`, `gun_rotation_x` | `health` |
| --- | --- | --- | --- | --- |
| сущность есть у клиента (`vehicle.isStarted`) | `1` | `vehicle.position` | значения сущности | `vehicle.health` |
| сущности нет, есть точка миникарты (`arena.positions`) | `0` | точка миникарты, `position_y` всегда 0 | `null` | последнее, которое клиент видел (`BattleFieldCtrl.getVehicleHealthInfo`); у ещё не виденного полное; у уничтоженного и в режиме без контроллера `null` |
| ни того, ни другого | — | танка в снапшоте нет | — | — |

- `health` — до урона хитов этого момента: новое здоровье приходит клиенту после них.
- `is_alive` — `arena.vehicles[vehicleID]['isAlive']`, есть и у невидимых. По нему нельзя сказать, был ли танк уничтожен до хита: сервер меняет его то до хита, то после (уже `0` у 51 из 166 добивающих хитов, 10 боёв 2026-12-17).
- `turret_rotation_y` — поворот башни относительно корпуса; у машин без башни — поворот орудия в секторе. `gun_rotation_x` — наклон орудия относительно башни, минус — вверх. Это распакованный `gunAnglesPacked`, последнее значение сервера: верхние 10 бит — башня, шаг `2π / 1024`; нижние 6 — орудие, шаг `(max − min) / 63` между `pitchLimits['absolute']`. Пример: `36647` при `(−0.349, 0.1396)` — это `0.3682` и `−0.0465`. `vehicle.getAimParams()` не берётся: это углы после фильтра клиента, а у своего танка — наводка мышью.
- `position_*` и `rotation_*` видимого танка уже сглажены фильтром движка (`WGVehicleFilter`) между пакетами сервера; сырее из Python не достать.
- `camera_rotation_x`, `camera_rotation_y` — камера игрока. Сервер её не знает, после боя её не прочитать. Крен не пишется: направление взгляда задают эти два угла.
- `shell_params_switcher` — переключатель снарядов танка (обычный и калиброванный режим), `null` у танка без него и у невидимого. Нужен для режима выстрела, когда события боя о нём нет: `public_status.last_active_shot_timestamp` приходит до хита этого выстрела, от −0.04 до 0.36 с.

Процент здоровья в файле не лежит: `health` снапшота, делённое на `max_health` танка в `vehicles[]`.

## Мой танк

`battle_events`, `hit_directions`, `vehicle_ammo`, `damage_infos` — значения сервера из компонента `OwnVehicle`, по записи на элемент списка. Только танк рекордера: после его смерти клиент получает те же данные союзника, за которым рекордер наблюдает, они остаются в трассе.

- `battle_events[].target_battle_player_id` — второй танк события: в событиях по мне (5 `TANKING`, 9 `RECEIVED_CRIT`, 10 `RECEIVED_DAMAGE`) это стрелок, в событиях моих хитов (6 `CRIT`, 7 `DAMAGE`) — цель.
- `battle_events[].details` — упакованные поля, разбор в `queries/codes.py`. В примере: урон `details >> 25 & 65535 == 240`, тип снаряда `details >> 9 & 127 == 0`, золотой `details >> 8 & 1 == 1`. Тип снаряда здесь по `BATTLE_LOG_SHELL_TYPES`, а не по `SHELL_TYPES_LIST`, как у хита. В событиях моих хитов тип всегда `NONE_SHELL_TYPE` (127) и бит золота 0 (369 боёв, 5930 событий): свой золотой снаряд виден только по `vehicle_ammo`.
- `hit_directions[].hit_dir_yaw` — направление полёта снаряда в мире, есть и у стрелка, которого клиент не видит. `crits`: биты 0–11 — повреждённые модули, 12–23 — уничтоженные, 24–31 — выбывший экипаж.
- `vehicle_ammo[].end_time` — конец перезарядки по часам сервера. На выстрел `quantity` снаряда меньше на 1, на залп двухстволки — сразу на 2.
- `damage_infos[].damage_index` — индекс в `DAMAGE_INFO_CODES` (4 — `DEVICE_DESTROYED_AT_SHOT`), `extra_index` — в `extras` дескриптора моего танка.

## Мои выстрелы

- `shot_results` — что сделал мой выстрел, запись на каждый задетый танк и снаряд; записи одного вызова имеют один `server_time`. Результатов по уже уничтоженным танкам (`VEHICLE_WAS_DEAD_BEFORE_ATTACK`) нет. `hit_flags` — биты `VEHICLE_HIT_FLAGS`; в примере `1048848` = `ATTACK_IS_DIRECT_PROJECTILE` (1048576) + `DEVICE_PIERCED_BY_PROJECTILE` (256) + `MATERIAL_WITH_POSITIVE_DF_PIERCED_BY_PROJECTILE` (16).
- `other_vehicle_damaged_devices` — модули танка в прицеле, запись на каждый вызов, повторы тоже: весь список на этот момент, индексы в `extras` дескриптора цели. `target_battle_player_id == 0` — игра перестала следить. Приходят только при умении видеть модули врага (19 боёв из 424).
- `vehicle_deaths` — танки, которые уничтожил рекордер. `health` — `0` или код меньше нуля, который говорит, что уничтожило танк (`SPECIAL_VEHICLE_HEALTH`: топливо, боеукладка, таран или падение).

## Чего в файле нет

- Трассеров: `showTracer` и `stopTracer` мод не слушает ([tracer-matching.md](../tracer-matching.md)).
- Сырых точек хита, матриц частей танка, чужих хитов.

## Размер

Половина из 140 файлов на 2026-12-26 — до 60 КБ, девять из десяти — до 173 КБ, самый большой — 1.4 МБ. Около 80 % занимают снапшоты.

Сжатия нет и не будет. Отложено, пока файлы малы:

- Целые вместо дробных: число × 10^знаков в массивах `'i'`. На бою с 11 533 состояниями танков память меньше ещё вдвое (948 КБ → 443 КБ), файл того же размера.
- Только изменения: по танкам, поле пишется, когда поменялось, рядом номер момента. На том же бою файл меньше в 2.5 раза (1099 КБ → 439 КБ), но состояние танка в момент придётся искать.
