# Сопоставление записей с хитами

Какая запись файла боя относится к какому хиту — правила для `queries/`. Пишутся сравнениями полей записей: `список[].поле` — поле записи списка (в файле списки из чисел лежат колонками, `queries/` читает их записями). `recorder` — `players[].battle_player_id` у игрока с `players[].is_recorder == 1`. Хит занят, если к нему уже отнесена запись того же списка (у `battle_events` — событие того же `event_type`).

У каждого списка основное правило и запасное, с окном по времени шире. Запасное идёт после того, как основное прошло по всем записям списка: только для записей, которым основное хита не нашло, и только среди незанятых хитов. В записях боёв оно почти не срабатывает и нужно на случай, если время записей и хитов когда-нибудь разойдётся сильнее. Расширить окно основного правила вместо этого нельзя: под очередью запись тогда берёт соседний хит, и следующие записи уже не сходятся.

Списки разбираются по порядку: `hit_directions`, `damage_infos`, `shot_results`, `vehicle_ammo`, `battle_events`. Событиям нужны хиты `hit_directions` и `shot_results`. `vehicle_deaths` разбираются последними, им нужны `shot_results`. `other_vehicle_damaged_devices` к хитам не привязаны.

Проверено на записях 1.x (470 боёв, 2026-10-28 — 2026-12-18) и на 11 боях 2.0.0 (2026-12-17, 2026-12-18), среди них бой с автоматом (LPT-67 Šelma).

## `hit_directions`

Направления разбираются по порядку `hit_directions[].server_time`. Хит направления — незанятый хит по рекордеру от того же стрелка, от выстрела:

```text
hit_directions[].attack_reason_id == 0
hits[].target_battle_player_id == hit_directions[].target_battle_player_id == recorder
hits[].attacker_battle_player_id == hit_directions[].attacker_battle_player_id
```

1. Основное правило — хит того же момента; если таких несколько, по порядку в `hits`:

   ```text
   hits[].server_time == hit_directions[].server_time
   ```

2. Запасное — ближайший по времени хит:

   ```text
   abs(hit_directions[].server_time − hits[].server_time) <= 1.5
   ```

3. Нет и такого — у направления хита нет. Так бывает со снарядом в уже уничтоженный танк рекордера: его хит в `hits` не пишется.

В записях 1.x у всех 8269 направлений есть хит того же момента от того же стрелка, в том числе под очередью автомата. Правило 1 нашло хит у 8144; 124 — снаряды в уже уничтоженный танк рекордера, такого хита в `hits` нет (правило 3); у одного хита два направления одного момента (урон 23 и блок 20), второму хита не осталось. В 2.0.0 правило 1 нашло хит у 38 из 39 направлений, 39-е — правило 3. Сервер присылает хит и направление в одном кадре, хит первым. Чужой хит правило 2 не возьмёт: у каждого хита по рекордеру своё направление, и прошлые хиты к этому времени уже заняты.

## `damage_infos`

Хит записи — хит по рекордеру от того же стрелка, запись — от снаряда:

```text
DAMAGE_INFO_CODES[damage_infos[].damage_index].endswith('_SHOT')
hits[].target_battle_player_id == damage_infos[].battle_player_id == recorder
hits[].attacker_battle_player_id == damage_infos[].attacker_battle_player_id
```

Коды от снаряда: 3 `DEVICE_CRITICAL_AT_SHOT`, 4 `DEVICE_DESTROYED_AT_SHOT`, 7 `TANKMAN_HIT_AT_SHOT`, 8 `DEATH_FROM_DEVICE_EXPLOSION_AT_SHOT`, 25 `DEATH_FROM_SHOT`, 26 `DEATH_FROM_INACTIVE_CREW_AT_SHOT`. Хит не занимается: один снаряд повреждает несколько модулей и членов экипажа, и у хита бывает несколько записей.

1. Основное правило — хит того же момента; если таких несколько — первый в `hits`:

   ```text
   hits[].server_time == damage_infos[].server_time
   ```

2. Запасное — ближайший по времени хит:

   ```text
   abs(damage_infos[].server_time − hits[].server_time) <= 1.5
   ```

3. Нет и такого — у записи хита нет.

Правило 1 нашло хит у 1332 из 1333 записей от снаряда в записях 1.x (118 из них — сплэш, `hits[].kind == EXPLOSION`) и у 19 из 19 в 2.0.0. Одна без хита — правило 3: `DEATH_FROM_SHOT`, повторённый сервером через 15.9 с после хита (`ignoreMessages`). Правило 2 не сработало ни разу; под очередью оно может взять соседний хит того же стрелка.

У 120 хитов 1.x по 2–4 записи. Хитов одного момента от одного стрелка бывает несколько — залп или два сплэша (у 32 записей 1.x): какому из них запись, по ней не узнать, правило 1 берёт первый.

## `shot_results`

Пачка — записи с одним `shot_results[].server_time` (один вызов клиента) и одним `shot_results[].target_battle_player_id`; результаты сплэша — отдельная пачка. Пачки разбираются по порядку `shot_results[].server_time`. Хит записи — незанятый хит рекордера по той же цели, того же вида:

```text
hits[].attacker_battle_player_id == recorder
hits[].target_battle_player_id == shot_results[].target_battle_player_id
(hits[].kind == EXPLOSION) == (shot_results[].hit_flags & ATTACK_IS_EXTERNAL_EXPLOSION != 0)
```

1. Основное правило — пачке из N записей N самых ранних хитов:

   ```text
   0 <= shot_results[].server_time − hits[].server_time <= 6.0
   ```

2. Запасное — записям пачки без хита ближайшие по времени хиты:

   ```text
   abs(shot_results[].server_time − hits[].server_time) <= 1.5
   ```

3. Нет и таких — у записи хита нет.

Порядок записей в пачке не совпадает с порядком хитов, поэтому хиты пачки раздаются записям по флагам, по шагам; на каждом шаге записи берут хиты по порядку `hits[].server_time`:

1. Запись с `shot_results[].hit_flags & VEHICLE_KILLED != 0` — последний хит с `hits[].damage > 0`.
2. Запись — первый хит, у которого совпадают оба признака:

   ```text
   (hits[].damage > 0) == (shot_results[].hit_flags & HEALTH_DAMAGED != 0)
   (hits[].hit_points[].hit_effect_code in (5, 6)) == (shot_results[].hit_flags & MODULE_DAMAGED != 0)
   ```

3. Остальные записи — первый хит, у которого совпадает урон (первое сравнение).
4. Остальные — оставшиеся хиты.

Флаги — `VEHICLE_HIT_FLAGS` клиента: `HEALTH_DAMAGED = MATERIAL_WITH_POSITIVE_DF_PIERCED_BY_PROJECTILE | MATERIAL_WITH_POSITIVE_DF_PIERCED_BY_EXPLOSION | MATERIAL_WITH_POSITIVE_DF_NOT_PIERCED_WITH_DAMAGE_BY_PROJECTILE`. `IS_ANY_DAMAGE_MASK` клиента не подходит: в ней есть `DEVICE_PIERCED_BY_PROJECTILE`, а он стоит и у рикошета за пробитой гусеницей. Коды эффекта — `VEHICLE_HIT_EFFECT`: `CRITICAL_HIT` (5), `ARMOR_PIERCED_DEVICE_DAMAGED` (6), хотя бы у одной точки хита; у `explosion` точек нет, признак ложный.

Проверка признаков на 106 боях 2.0.0 (2026-12-23), пачки из одной записи: урон совпал у 753 из 765, модуль — у 759 из 765. По всем 5636 хитам рекордера с записью: урон не совпал у 30, модуль — у 6. Порядок записей в пачке ничего не говорит: у пачек из разных по урону хитов прямой порядок встречается почти так же часто, как обратный (94 и 72).

Правило 1 нашло хит у 16 701 из 17 126 записей 1.x и у 154 из 157 в 2.0.0 (в бою с автоматом 86 из 86); правило 2 — ни у одной. Без хита: цель, которую клиент не видел, — её хитов рекордера в `hits` нет совсем (168 1.x, 3 2.0.0) или нет рядом по времени (142); хитов этого вида в окне меньше, чем записей в пачке (115). Среди записей без хита 11 — только оглушение (`STUN_STARTED` без битов урона). Хитов рекордера без записи — 31 из 16 732 в 1.x и 0 из 154 в 2.0.0.

Результат приходит позже хита на 0–2.9 с. Окно правила 1 от 3 до 10 с даёт то же самое.

## `vehicle_ammo`

Выстрел рекордера — запись, в которой снарядов меньше, чем в прошлой записи того же снаряда (`previous` — прошлая запись с тем же `vehicle_ammo[].compact_descr`); залп двухстволки отнимает 2 одной записью:

```text
vehicle_ammo[].quantity < previous.quantity
```

Выстрел хита — выстрел снаряда того же типа, для хита рекордера:

```text
hits[].attacker_battle_player_id == recorder
shell_kind(vehicle_ammo[].compact_descr) == hits[].hit_points[].shell_type
```

`shell_kind` — тип снаряда по `compact_descr` из `VehicleItems`. У `explosion` и у хита без разобранных точек типа нет: условие на тип пропускается. Выстрел не занимается: от одного выстрела бывает несколько хитов (сплэш).

1. Основное правило — последний выстрел до хита:

   ```text
   0 <= hits[].server_time − vehicle_ammo[].server_time <= 10.0
   ```

2. Запасное — ближайший по времени выстрел:

   ```text
   abs(hits[].server_time − vehicle_ammo[].server_time) <= 1.5
   ```

3. Нет и такого — у хита выстрела нет.

Правило 1 нашло выстрел у 154 из 154 хитов рекордера в 2.0.0 (в бою с автоматом 86 из 86); в записях 1.x `vehicle_ammo` нет. Запись выстрела приходит в одном кадре с хитом у 109 из 154 хитов (близкая цель), у остальных — раньше хита, до 1.3 с; признаков, что она приходит позже своего хита, нет. У каждого `compact_descr` в этих боях один `shell_type` хитов. Под очередью последний выстрел до хита — соседний выстрел той же очереди, а не тот, что попал; снаряд у них один, а выстрел нужен ради снаряда.

## `battle_events`

События типов 5 `TANKING`, 6 `CRIT`, 7 `DAMAGE`, 9 `RECEIVED_CRIT`, 10 `RECEIVED_DAMAGE`, причина — выстрел:

```text
battle_events[].details >> 17 & 255 == 0    у 5, 7, 10
battle_events[].details >> 16 & 255 == 0    у 6, 9
```

Хиты события — незанятые хиты его пары танков:

```text
у 5, 9, 10 (по мне):  hits[].target_battle_player_id == recorder
                      hits[].attacker_battle_player_id == battle_events[].target_battle_player_id
у 6, 7 (мои):         hits[].attacker_battle_player_id == recorder
                      hits[].target_battle_player_id == battle_events[].target_battle_player_id
```

Серию (автомат, магазин, залп) игра складывает в одно событие: у события `battle_events[].count` хитов. Хиты события — набор из `battle_events[].count` хитов с ненулевым значением хита, сумма значений которых равна значению события. Золотой ли снаряд и режим выстрела из события относятся ко всем его хитам.

| `event_type` | Значение события | Значение хита |
| --- | --- | --- |
| 10, 7 | `battle_events[].details >> 25 & 65535` | `hits[].damage` |
| 5 | `battle_events[].details >> 25 & 65535` | `hit_directions[].damage` его направления при `hit_directions[].is_blocked == 1` |
| 9 | `battle_events[].details >> 24 & 65535` | число единичных битов `hit_directions[].crits` его направления |
| 6 | `battle_events[].count` | 1 при `shot_results[].hit_flags & MODULE_DAMAGED != 0` у его записи `shot_results` |

`MODULE_DAMAGED = DEVICE_DAMAGED_BY_PROJECTILE | CHASSIS_DAMAGED_BY_PROJECTILE | GUN_DAMAGED_BY_PROJECTILE | DEVICE_DAMAGED_BY_EXPLOSION | CHASSIS_DAMAGED_BY_EXPLOSION | GUN_DAMAGED_BY_EXPLOSION` (`VEHICLE_HIT_FLAGS`). У `CRIT` своей суммы нет: число критов события — не число хитов.

Если подходящих наборов несколько — самый поздний: с самым поздним хитом, при равенстве — с самым поздним из остальных, и так далее. Самый поздний набор от ширины окна не зависит. Самый ранний зависит: в окне до 10 с он у 10 событий 1.x брал старый хит без своего события, за 6–9 с до события, вместо хита за 0.1 с.

События разбираются по порядку `battle_events[].server_time`, каждое правило — по всем событиям, ещё оставшимся без хитов:

1. Основное правило — хиты в окне:

   ```text
   0 <= battle_events[].server_time − hits[].server_time <= 6.0
   ```

2. Запасное — хиты в окне шире:

   ```text
   -1.5 <= battle_events[].server_time − hits[].server_time <= 7.5
   ```

3. Только у `TANKING`, когда набора нет и по правилу 2, — `battle_events[].count` самых поздних хитов пары с `hits[].damage == 0`, сначала в окне правила 1, потом правила 2. Направление такого хита бывает с `hit_directions[].is_blocked == 0` и `hit_directions[].damage == 0`, хотя событие блок засчитало.
4. Нет и такого — у события хитов нет.

| `event_type` | 1.x | 2.0.0 |
| --- | --- | --- |
| 10 `RECEIVED_DAMAGE` | 3025 из 3385 | 33 из 33 |
| 7 `DAMAGE` | 5648 из 6087 | 70 из 71 |
| 5 `TANKING` | 854 из 933 | — |
| 9 `RECEIVED_CRIT` | 935 из 1064 | 15 из 15 |
| 6 `CRIT` | 1361 из 1524 | 25 из 25 |

В бою с автоматом все 22 события нашли хиты. Правило 2 нашло 2 события 1.x: у одного `TANKING` последний хит клиент получил через 0.6 с после события. Правило 3 нашло 109 `TANKING`. Хиты раньше события на 0–5.7 с. Окно правила 1 до 10 с даёт то же самое.

Без хитов:

- События по мне после смерти рекордера: 357 `RECEIVED_DAMAGE`, 79 `TANKING`, 128 `RECEIVED_CRIT`. В 1.x это события союзника, за которым рекордер наблюдал; 2.0.0 их не пишет.
- Мои события, у пары которых хитов нет: в `hits` совсем — цель клиент не видел (363 `DAMAGE`, 138 `CRIT`, 1 `DAMAGE` в 2.0.0), или в окне (68 `DAMAGE`, 23 `CRIT`).
- Хиты в окне есть, набора нет: 8 `DAMAGE`, 2 `CRIT`.
- Хитов стрелка по рекордеру в `hits` нет: 3 `RECEIVED_DAMAGE`, 1 `RECEIVED_CRIT`.

## `vehicle_deaths`

Здоровье цели после смерти — для хита рекордера, который её уничтожил:

```text
shot_results[].hit_flags & VEHICLE_KILLED != 0    у записи хита
```

1. Основное правило — наименьшее `vehicle_deaths[].health` среди записей:

   ```text
   vehicle_deaths[].battle_player_id == hits[].target_battle_player_id
   abs(vehicle_deaths[].server_time − hits[].server_time) <= 1.5
   ```

2. Запасное — `health` цели в первом снапшоте после хита, где она видна, если она там уничтожена:

   ```text
   snapshots[].server_time > hits[].server_time
   snapshots[].vehicles[].battle_player_id == hits[].target_battle_player_id
   snapshots[].vehicles[].is_visible == 1
   ```

3. Нет и такого — здоровье после смерти неизвестно.

Боеукладка уничтожена (`SPECIAL_VEHICLE_HEALTH.IS_AMMO_BAY_DESTROYED` клиента; -5 — выгорела, -13 — взорвалась, -29 — взорвалась и сорвала башню):

```text
health < 0
health | -5 == -5
```

В 137 боях 2.0.0 (2026-12-24, `vehicle_deaths` в них ещё нет) правило 2 нашло взрыв боеукладки у одного хита рекордера. Правило 1 на записях боёв не проверено.
