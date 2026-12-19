# Снапшоты: как хранить меньше

Замер на реальном бою `battle_2310009344036851592.json`: 661 момент, 11 533 состояния машин, 102 машины. Поля: `battle_player_id`, `source`, `is_alive`, `position`, `rotation`, `health`, `turret_rotation_y`, `gun_rotation_x`; без `camera_rotation` и `shell_params_switcher`. Диск: JSON без пробелов, без zlib. RAM: Python 2.7 64-bit, объект со всем содержимым.

В примерах 2 машины, 3 момента и только поля `health`, `position`, `source`.

## 0. Оригинал (как сейчас)

Диск 2 330 701 · RAM 6 453 808

```json
[
 {"server_time": 301.52, "vehicles": [
   {"battle_player_id": 101, "health": 1450, "position": [12.3, 4.1, 20.5], "source": "visible"},
   {"battle_player_id": 102, "health": 980, "position": [-40.5, 3.0, 8.2], "source": "visible"}]},
 {"server_time": 302.4, "vehicles": [
   {"battle_player_id": 101, "health": 1450, "position": [12.3, 4.1, 20.5], "source": "visible"},
   {"battle_player_id": 102, "health": 980, "position": [-38.2, 3.0, 8.4], "source": "visible"}]},
 {"server_time": 315.08, "vehicles": [
   {"battle_player_id": 101, "health": 1210, "position": [15.0, 4.2, 22.1], "source": "minimap"},
   {"battle_player_id": 102, "health": 0, "position": [-38.2, 3.0, 8.4], "source": "visible"}]}
]
```

```python
[Snapshot(server_time=301.52, vehicles=[
    SnapshotVehicle(battle_player_id=101, health=1450, position=(12.3, 4.1, 20.5), source=u'visible'),
    SnapshotVehicle(battle_player_id=102, health=980, position=(-40.5, 3.0, 8.2), source=u'visible')]),
 ...]
```

# Приёмы

## 1. Колонки

Один список на поле, строка `i` во всех списках — одно состояние.

Диск 1 099 220 (−53 %) · RAM 6 556 788 (+2 %)

```json
{
 "moments":          [301.52, 302.4, 315.08],
 "moment":           [0, 0, 1, 1, 2, 2],
 "battle_player_id": [101, 102, 101, 102, 101, 102],
 "health":           [1450, 980, 1450, 980, 1210, 0],
 "position":         [[12.3, 4.1, 20.5], [-40.5, 3.0, 8.2], [12.3, 4.1, 20.5], [-38.2, 3.0, 8.4], [15.0, 4.2, 22.1], [-38.2, 3.0, 8.4]],
 "source":           ["visible", "visible", "visible", "visible", "minimap", "visible"]
}
```

```python
{'moments': [301.52, 302.4, 315.08],
 'moment': [0, 0, 1, 1, 2, 2],
 'health': [1450, 980, 1450, 980, 1210, 0],
 ...}
```

## 2. `array.array`

Только для RAM, на колонках. Числа лежат в массиве, без объекта на каждое. JSON как в 1.

Диск 1 099 220 (−53 %) · RAM 948 335 (−85 %)

```python
{'moments': array('d', [301.52, 302.4, 315.08]),
 'moment': array('h', [0, 0, 1, 1, 2, 2]),
 'battle_player_id': array('i', [101, 102, 101, 102, 101, 102]),
 'health': array('h', [1450, 980, 1450, 980, 1210, 0]),
 'position': [array('d', [12.3, -40.5, ...]),   # x
              array('d', [4.1, 3.0, ...]),      # y
              array('d', [20.5, 8.2, ...])],    # z
 'source': [u'visible', u'visible', ...]}       # один объект на слово
```

## 3. Фиксированная точка

Число целым: × 10^знаков (`position` × 10 000, `rotation` × 100 000, время в мс).

Диск 2 174 939 (−7 %) · RAM 6 185 512 (−4 %)

```json
{"server_time": 301520, "vehicles": [
  {"battle_player_id": 101, "health": 1450, "position": [123000, 41000, 205000], "source": "visible"}, ...]}
```

```python
Snapshot(server_time=301520, vehicles=[
    SnapshotVehicle(battle_player_id=101, health=1450, position=(123000, 41000, 205000), source=u'visible'), ...])
```

## 4. Только изменения

Поле пишется, только если поменялось с прошлого состояния машины. Нет поля — значение прежнее.

Диск 988 485 (−58 %) · RAM 3 460 864 (−46 %)

```json
[
 {"server_time": 301.52, "vehicles": [
   {"battle_player_id": 101, "health": 1450, "position": [12.3, 4.1, 20.5], "source": "visible"},
   {"battle_player_id": 102, "health": 980, "position": [-40.5, 3.0, 8.2], "source": "visible"}]},
 {"server_time": 302.4, "vehicles": [
   {"battle_player_id": 101},
   {"battle_player_id": 102, "position": [-38.2, 3.0, 8.4]}]},
 {"server_time": 315.08, "vehicles": [
   {"battle_player_id": 101, "health": 1210, "position": [15.0, 4.2, 22.1], "source": "minimap"},
   {"battle_player_id": 102, "health": 0}]}
]
```

```python
SnapshotVehicle(battle_player_id=102, health=None, position=(-38.2, 3.0, 8.4), source=None)
```

## 5. Дельты

Число — разница с прошлым состоянием машины. Первое состояние целиком.

Диск 2 103 431 (−10 %) · RAM 6 261 040 (−3 %)

```json
 {"server_time": 315.08, "vehicles": [
   {"battle_player_id": 101, "health": -240, "position": [2.7, 0.1, 1.6], "source": "minimap"},
   {"battle_player_id": 102, "health": -980, "position": [0.0, 0.0, 0.0], "source": "visible"}]}
```

```python
SnapshotVehicle(battle_player_id=101, health=-240, position=(2.7, 0.1, 1.6), source=u'minimap')
```

## 6. Словарь

Слово один раз в `words`, в данных его номер.

Диск 2 238 481 (−4 %) · RAM 5 716 272 (−11 %)

```json
{"words": ["minimap", "visible"],
 "snapshots": [{"server_time": 301.52, "vehicles": [
   {"battle_player_id": 101, "health": 1450, "position": [12.3, 4.1, 20.5], "source": 1}, ...]}]}
```

```python
SnapshotVehicle(battle_player_id=101, health=1450, position=(12.3, 4.1, 20.5), source=1)
```

## 7. По машинам

Состояния лежат в записи машины `vehicles[i]`, момент — номер в `moments`.

Диск 2 126 832 (−9 %) · RAM 6 253 529 (−3 %)

```json
{
 "moments": [301.52, 302.4, 315.08],
 "vehicles": [
  {"battle_player_id": 101, "vehicle_descriptor": "...", "snapshots": [
    {"moment": 0, "health": 1450, "position": [12.3, 4.1, 20.5], "source": "visible"},
    {"moment": 1, "health": 1450, "position": [12.3, 4.1, 20.5], "source": "visible"},
    {"moment": 2, "health": 1210, "position": [15.0, 4.2, 22.1], "source": "minimap"}]},
  {"battle_player_id": 102, "vehicle_descriptor": "...", "snapshots": [...]}
 ]
}
```

```python
vehicles[0].snapshots == [VehicleSnapshot(moment=0, health=1450, position=(12.3, 4.1, 20.5), source=u'visible'), ...]
```

# Комбинации

Во всех RAM одна схема: числа целыми (3) в `array.array` (2), `source` номером (6). В JSON числа и слова как в оригинале, кроме E.

## A. Колонки + `array.array` + фиксированная точка + словарь

JSON как в 1.

Диск 1 099 220 (−53 %) · RAM 443 340 (−93 %)

```python
{'moments': array('i', [301520, 302400, 315080]),
 'moment': array('h', [0, 0, 1, 1, 2, 2]),
 'battle_player_id': array('i', [101, 102, 101, 102, 101, 102]),
 'health': array('h', [1450, 980, 1450, 980, 1210, 0]),
 'position': [array('i', [123000, -405000, ...]), array('i', [...]), array('i', [...])],
 'source': array('b', [1, 1, 1, 1, 0, 1])}
```

## B. По машинам + колонки

Диск 994 218 (−57 %) · RAM 475 292 (−93 %)

```json
{
 "moments": [301.52, 302.4, 315.08],
 "vehicles": [
  {"battle_player_id": 101, "vehicle_descriptor": "...", "snapshots": {
    "moment":   [0, 1, 2],
    "health":   [1450, 1450, 1210],
    "position": [[12.3, 4.1, 20.5], [12.3, 4.1, 20.5], [15.0, 4.2, 22.1]],
    "source":   ["visible", "visible", "minimap"]}},
  {"battle_player_id": 102, "vehicle_descriptor": "...", "snapshots": {
    "moment":   [0, 1, 2],
    "health":   [980, 980, 0],
    "position": [[-40.5, 3.0, 8.2], [-38.2, 3.0, 8.4], [-38.2, 3.0, 8.4]],
    "source":   ["visible", "visible", "visible"]}}
 ]
}
```

```python
vehicles[0].snapshots == {
    'moment': array('h', [0, 1, 2]),
    'health': array('h', [1450, 1450, 1210]),
    'position': [array('i', [123000, 123000, 150000]), array('i', [...]), array('i', [...])],
    'source': array('b', [1, 1, 0])}
```

## C. По машинам + только изменения, пары `[момент, значение]`

Диск 445 250 (−81 %) · RAM 391 032 (−94 %)

```json
{
 "moments": [301.52, 302.4, 315.08],
 "vehicles": [
  {"battle_player_id": 101, "vehicle_descriptor": "...", "snapshots": {
    "health":   [[0, 1450], [2, 1210]],
    "position": [[0, 12.3, 4.1, 20.5], [2, 15.0, 4.2, 22.1]],
    "source":   [[0, "visible"], [2, "minimap"]]}},
  {"battle_player_id": 102, "vehicle_descriptor": "...", "snapshots": {
    "health":   [[0, 980], [2, 0]],
    "position": [[0, -40.5, 3.0, 8.2], [1, -38.2, 3.0, 8.4]],
    "source":   [[0, "visible"]]}}
 ]
}
```

```python
vehicles[0].snapshots == {
    'health': (array('h', [0, 2]), array('h', [1450, 1210])),
    'position': (array('h', [0, 2]), [array('i', [123000, 150000]), array('i', [41000, 42000]), array('i', [205000, 221000])]),
    'source': (array('h', [0, 2]), array('b', [1, 0]))}

moments, values = vehicles[0].snapshots['health']
values[bisect.bisect_right(moments, 1) - 1]   # health в момент 1: 1450
```

## D. По машинам + только изменения, списки `moment` и `value`

RAM как в C.

Диск 439 489 (−81 %) · RAM 391 032 (−94 %)

```json
{
 "moments": [301.52, 302.4, 315.08],
 "vehicles": [
  {"battle_player_id": 101, "vehicle_descriptor": "...", "snapshots": {
    "health":   {"moment": [0, 2], "value": [1450, 1210]},
    "position": {"moment": [0, 2], "value": [[12.3, 4.1, 20.5], [15.0, 4.2, 22.1]]},
    "source":   {"moment": [0, 2], "value": ["visible", "minimap"]}}},
  {"battle_player_id": 102, "vehicle_descriptor": "...", "snapshots": {
    "health":   {"moment": [0, 2], "value": [980, 0]},
    "position": {"moment": [0, 1], "value": [[-40.5, 3.0, 8.2], [-38.2, 3.0, 8.4]]},
    "source":   {"moment": [0], "value": ["visible"]}}}
 ]
}
```

## E. D + фиксированная точка + дельты + словарь в JSON

RAM как в C. Числа в файле глазами не читаются.

Диск 307 737 (−87 %) · RAM 391 032 (−94 %)

```json
{
 "moments": [301520, 302400, 315080],
 "words": ["minimap", "visible"],
 "vehicles": [
  {"battle_player_id": 101, "vehicle_descriptor": "...", "snapshots": {
    "health":   {"moment": [0, 2], "value": [1450, -240]},
    "position": {"moment": [0, 2], "value": [[123000, 41000, 205000], [27000, 1000, 16000]]},
    "source":   {"moment": [0, 2], "value": [1, 0]}}}
 ]
}
```

# Итог

| | приём | диск | меньше | RAM | меньше |
| --- | --- | --- | --- | --- | --- |
| 0 | оригинал | 2 330 701 | — | 6 453 808 | — |
| 1 | колонки | 1 099 220 | 53 % | 6 556 788 | −2 % |
| 2 | `array.array` | 1 099 220 | 53 % | 948 335 | 85 % |
| 3 | фиксированная точка | 2 174 939 | 7 % | 6 185 512 | 4 % |
| 4 | только изменения | 988 485 | 58 % | 3 460 864 | 46 % |
| 5 | дельты | 2 103 431 | 10 % | 6 261 040 | 3 % |
| 6 | словарь | 2 238 481 | 4 % | 5 716 272 | 11 % |
| 7 | по машинам | 2 126 832 | 9 % | 6 253 529 | 3 % |
| A | колонки + `array.array` + фикс. точка + словарь | 1 099 220 | 53 % | 443 340 | 93 % |
| B | по машинам + колонки | 994 218 | 57 % | 475 292 | 93 % |
| C | по машинам + изменения, пары | 445 250 | 81 % | 391 032 | 94 % |
| D | по машинам + изменения, списки | 439 489 | 81 % | 391 032 | 94 % |
| E | D + фикс. точка + дельты + словарь | 307 737 | 87 % | 391 032 | 94 % |
