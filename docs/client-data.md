# Данные клиента о бое

Все входы, из которых мод может взять данные о бое: вызовы сервера, подписки, API клиента. На каждый вход — всё, что он отдаёт, и что о нём проверено. Что из этого лежит в файле боя — [battle-file.md](battle-file.md), какой вызов какое событие мода делает — `game/listeners.py` и `game/mapper.py`.

Тип — тип сервера из `entity_defs`. Пример — из записи боя от 2026-11-21.

## Вызовы, которые мод слушает

### `Vehicle.showDamageFromShot`

Попадание снаряда. Вызов на сущности цели: цель — сама сущность (`entity.id`). Приходит на любое попадание, урон может быть 0. Только по танку, сущность которого есть у клиента. `shotID` нет.

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `attackerID` | `OBJECT_ID` | `vehicleID` стрелка | 538253792 |
| `hitPoints` | `ARRAY` of `VEHICLE_HIT_POINT` | упакованные точки: `networkID`, `segment`, `params`. Разбор — `parseHitPoint` | `[{networkID 0, segment 14226666711372333572, params 307204}]` |
| `effectsIndex` | `UINT8` | эффекты снаряда, `vehicles.g_cache.shotEffects` | 41 |
| `prefabEffIndex` | `UINT8` | префаб эффекта | 0 |
| `damage` | `INT32` | урон | 372 |
| `damageFactor` | `UINT8` | доля урона | 47 |
| `lastMaterialIsShield` | `BOOL` | последний материал — экран | 1 |
| `shellVelocity` | `FLOAT32` | скорость снаряда, равна длине `velocity` трассера | 853.57 |
| `gunInstallationIndex` | `UINT8` | пушечная установка | 0 |

### `Vehicle.showDamageFromExplosion`

Сплэш фугаса рядом с танком. Вызов на сущности цели. Урон может быть 0.

| Поле | Тип | Что |
| --- | --- | --- |
| `attackerID` | `OBJECT_ID` | `vehicleID` стрелка |
| `center` | `VECTOR3` | центр взрыва, мир |
| `effectsIndex` | `UINT8` | эффекты снаряда |
| `damage` | `INT32` | урон |
| `damageFactor` | `UINT8` | доля урона |
| `gunInstallationIndex` | `UINT8` | пушечная установка |

### `Vehicle.onHealthChanged`

Здоровье любого танка, сущность которого есть у клиента. Приходит после хита. `newHealth` меньше нуля — код того, что уничтожило танк (`SPECIAL_VEHICLE_HEALTH`).

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `newHealth` | `INT16` | стало | 2000 |
| `oldHealth` | `INT16` | было | 2000 |
| `attackerID` | `OBJECT_ID` | кто | 0 |
| `attackReasonID` | `UINT8` | причина | 16 |
| `attackReasonExtID` | `INT8` | доп. причина | -1 |

### Компонент `OwnVehicle`

Данные моего танка (у наблюдателя — наблюдаемого). Сервер шлёт их в компонент сущности (`component_defs/OwnVehicle.def`, код в `client_common/OwnVehicleBase.py`), компонент пересылает в `PlayerAvatar`, и по дороге клиент меняет часть значений. Поэтому мод слушает компонент:

| Сервер шлёт | Метод компонента | Метод `PlayerAvatar` | Что клиент меняет по дороге |
| --- | --- | --- | --- |
| `onBattleEvents(events)` | `onBattleEvents` | `onBattleEvents` | ничего |
| `showOwnVehicleHitDirection(data)` | `showOwnVehicleHitDirection` | `showOwnVehicleHitDirection` | ничего: поля `data` — аргументы |
| свойство `vehicleAmmoList` | `update_vehicleAmmoList` | `updateVehicleAmmo` | `timeRemaining = max(endTime − serverTime, 0)` вместо `endTime`; `previousStage = None` при подключении к танку |
| свойство `vehicleDamageInfoList` | `update_vehicleDamageInfoList` | `showVehicleDamageInfo` | при подключении к танку подменяет `damageIndex`; добавляет свой `ignoreMessages`; отбрасывает `damageExtIndex` |

- Изменение свойства движок сообщает через `set_`, `setNested_` или `setSlice_`; все три зовут `update_…` со всем списком или с изменённой частью.
- Мимо `update_vehicleAmmoList` идут смена снаряда в слоте (`setNested_vehicleAmmoList` зовёт `avatar.resetVehicleAmmo`) и замена части списка (`setSlice_` с `oldValue`). `resetVehicleAmmo` за 10 случайных боёв 2026-12-17 не вызван ни разу.
- Состояние моего танка приходит ещё раз сразу после `onAvatarReady` (`vehicle.resetProperties()`).

`BATTLE_EVENT` — события боя, из них клиент строит лог урона:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `events[].eventType` | `UINT8` | тип, `BATTLE_EVENT_TYPE`. Мод берёт `DAMAGE`, `CRIT`, `RECEIVED_DAMAGE`, `RECEIVED_CRIT`, `TANKING` | 9 |
| `events[].targetID` | `OBJECT_ID` | другой танк | 538253778 |
| `events[].details` | `UINT64` | упакованные данные, ниже | 560750946944528 |
| `events[].count` | `UINT16` | число | 1 |

`details` урона, `BATTLE_EVENT_TYPE.unpackDamage`:

| Поле | Что |
| --- | --- |
| `damage` | урон |
| `attackReasonID` | причина: снаряд, огонь, таран… |
| `isBurst` | очередь |
| `shellTypeID` | тип снаряда, `NONE_SHELL_TYPE` у моих хитов |
| `shellIsGold` | премиум-снаряд |
| `secondaryAttackReasonID` | вторая причина |
| `isRoleAction` | действие роли |
| `isAutoShoot` | автоматическая пушка |
| `attackReasonExtID` | доп. причина |
| `attackerMechanicShotMode` | режим выстрела механики |

`details` критов, `BATTLE_EVENT_TYPE.unpackCrits`:

| Поле | Что |
| --- | --- |
| `critsCount` | число критов |
| `attackReasonID` | причина |
| `shellTypeID` | тип снаряда |
| `shellIsGold` | премиум-снаряд |
| `secondaryAttackReasonID` | вторая причина |
| `isAutoShoot` | автоматическая пушка |
| `attackReasonExtID` | доп. причина |
| `attackerMechanicShotMode` | режим выстрела механики |

`VEHICLE_HIT_DIRECTION` — попадание по моему танку. Приходит на каждый такой хит в одном кадре с ним, хит первым, и от стрелка, которого клиент не видит:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `hitDirYaw` | `FLOAT32` | курс попадания | -0.97 |
| `attackerID` | `OBJECT_ID` | стрелок | 538253778 |
| `damage` | `UINT16` | урон | 0 |
| `crits` | `UINT32` | маска критов, разбор — `critsParserGenerator` | 65536 |
| `isBlocked` | `BOOL` | заблокировано бронёй | 0 |
| `isShellHE` | `BOOL` | фугас | 0 |
| `damagedID` | `OBJECT_ID` | мой `vehicleID` | 538253773 |
| `attackReasonID` | `UINT8` | причина, 0 — снаряд | 0 |

`VEHICLE_AMMO` — снаряд или расходник: `compactDescr`, `quantity`, `quantityInClip`, `previousStage`, `endTime`, `totalTime`, `index`.

`VEHICLE_DAMAGE_INFO` — повреждение модуля или экипажа:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `damageIndex` | `UINT8` | код в `DAMAGE_INFO_CODES` | 4 |
| `extraIndex` | `EXTRA_ID` | модуль или член экипажа, `vehicleTypeDescriptor.extras` | 66 |
| `entityID` | `OBJECT_ID` | стрелок | 538253778 |
| `equipmentID` | `UINT16` | расходник | 0 |
| `damageExtIndex` | `INT8` | доп. код | -1 |

### `PlayerAvatar.showShotResults`

Результаты моего выстрела, после каждого, который задел хотя бы один танк: по элементу на задетый танк и снаряд. Несколько элементов — у сплэша, залпа двухстволки и очереди автомата, тогда и по одному танку их несколько (до 35).

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `results[].vehicleID` | `UINT32` | цель | 538253769 |
| `results[].hitFlags` | `UINT32` | флаги `VEHICLE_HIT_FLAGS`: пробил, рикошет, урон, убил, поджёг… | 1049872 |
| `results[].gunInstallationIndex` | `UINT8` | пушечная установка | 0 |

### `PlayerAvatar.showOtherVehicleDamagedDevices`

Модули танка в прицеле. Приходит после запроса игры: при смене танка в прицеле она зовёт `cell.monitorVehicleDamagedDevices(target.id)`, без танка — с `0`, и только когда у игрока есть умение видеть модули врага (`isOtherVehicleDamagedDevicesVisible` компонента `OwnVehicle`). Пока танк в прицеле, сервер шлёт его состояние при каждом изменении. Мод сам `monitorVehicleDamagedDevices` не зовёт: он сменил бы танк, за которым следит панель модулей игры.

| Поле | Тип | Что |
| --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | танк |
| `damagedExtras` | `ARRAY` of `EXTRA_ID` | повреждённые |
| `destroyedExtras` | `ARRAY` of `EXTRA_ID` | уничтоженные |

## Вызовы, которые мод не использует

### Трассеры

Почему не берутся — [tracer-matching.md](../tracer-matching.md).

`PlayerAvatar.showTracer` — снаряд вылетел. Приходит и от стрелка, которого клиент не видит:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `shooterID` | `OBJECT_ID` | `vehicleID` стрелка | 538253792 |
| `shotID` | `SHOT_ID` (`INT32`) | id снаряда | 13338645 |
| `isRicochet` | `BOOL` | продолжение полёта после рикошета | 0 |
| `effectsIndex` | `UINT8` | эффекты снаряда | 41 |
| `prefabEffIndex` | `UINT8` | префаб эффекта | 0 |
| `shellTypeIdx` | `UINT8` | тип снаряда, индекс в `SHELL_TYPES_LIST` | 0 |
| `shellCaliber` | `FLOAT32` | калибр | 120.0 |
| `refStartPoint` | `VECTOR3` | старт, мир | [-230.04, 2.40, -75.03] |
| `velocity` | `VECTOR3` | скорость при старте, мир | [848.35, 11.19, 93.90] |
| `gravity` | `FLOAT32` | гравитация снаряда | 6.28 |
| `maxShotDist` | `FLOAT32` | максимальная дальность | 720.0 |
| `gunIndex` | `UINT8` | ствол | 0 |
| `gunInstallationIndex` | `UINT8` | пушечная установка | 0 |

`PlayerAvatar.stopTracer` — снаряд закончил полёт. Чаще всего приходит в том же тике, что и хит:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `shotID` | `SHOT_ID` | id снаряда | 13338645 |
| `endPoint` | `VECTOR3` | конец, мир | [29.51, 5.53, -46.30] |

`PlayerAvatar.explodeProjectile` — снаряд взорвался или ударил:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `shotID` | `SHOT_ID` | id снаряда | 13340693 |
| `effectsIndex` | `UINT8` | эффекты снаряда | 39 |
| `prefabEffIndex` | `UINT8` | префаб эффекта | 2 |
| `effectMaterialIndex` | `UINT8` | материал, куда попал снаряд | 2 |
| `shellTypeIdx` | `UINT8` | тип снаряда | 2 |
| `shellCaliber` | `FLOAT32` | калибр | 152.0 |
| `endPoint` | `VECTOR3` | конец, мир | [-198.46, 2.50, -80.39] |
| `velocityDir` | `VECTOR3` | направление в конце, мир | [-34.74, -0.90, -4.11] |
| `speed` | `FLOAT32` | скорость в конце | 1044.10 |
| `damagedDestructibles` | `ARRAY` of `UINT32` | задетые разрушаемые объекты | [] |

### Здоровье и итог боя

`PlayerAvatar.updateVehicleHealth` — здоровье моего танка:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | мой танк | 538253773 |
| `health` | `INT16` | HP | 1800 |
| `deathReasonID` | `INT8` | причина смерти | -1 |
| `isCrewActive` | `BOOL` | экипаж жив | 1 |
| `isRespawn` | `BOOL` | респаун | 0 |

`PlayerAvatar.battleEventsSummary` — итог боя для меня, `BATTLE_EVENTS_SUMMARY`:

| Поле | Тип | Что |
| --- | --- | --- |
| `damage` | `UINT32` | урон |
| `trackAssist` | `UINT32` | помощь гусеницей |
| `radioAssist` | `UINT32` | помощь светом |
| `stunAssist` | `UINT32` | помощь оглушением |
| `smokeAssist` | `UINT32` | помощь дымом |
| `inspireAssist` | `UINT32` | помощь вдохновением |
| `tankings` | `UINT32` | заблокировано бронёй |
| `lastKillerID` | `OBJECT_ID` | кто убил |
| `lastDeathReasonID` | `UINT8` | причина смерти |
| `attackReasonExtID` | `INT8` | доп. причина |

### Другие

| Вход | Что |
| --- | --- |
| `Vehicle.showShooting(burstCount, currentGuns, shellType, isPredictedShot)` | анимация выстрела видимого танка, без `shotID` |
| `avatar.projectileMover()` | пул снарядов в полёте у клиента, по `shotID`, со стрелком. Заполняется, только если `userSeesWorld()` |
| `g_playerEvents.onTracerReceived(shotID)` | пришёл трассер |

### `vehicle.killCamData.capturedKillCamData` — `KILL_CAM_DATA`

Приходит на мой танк, когда его убивают, если в режиме есть kill cam (`statusCode` = `SUCCESS`). Это единственное место, где хит связан со `shotID`.

| Часть | Поле | Тип |
| --- | --- | --- |
| — | `statusCode` | `UINT8` |
| `attacker` | `attackerID` | `OBJECT_ID` |
| `attacker` | `mechanicsInfo` | `PYTHON` |
| `attacker.spottedData` | `position`, `rotation`, `velocity`, `angVelocity` | `VECTOR3` |
| `attacker.spottedData` | `gunAngles` | `VECTOR2` |
| `attacker.unspottedData` | `health` | `UINT16` |
| `attacker.unspottedData` | `vehicleType` | `STRING` |
| `victim` | `position`, `rotation` | `VECTOR3` |
| `victim` | `health` | `UINT16` |
| `victim` | `relativeArmor` | `FLOAT` |
| `victim` | `victimIsNotSpotted` | `BOOL` |
| `victim` | `siegeState` | `UINT16` |
| `victim` | `damageStickers` | `ARRAY` of `VEHICLE_HIT_POINT` |
| `victim` | `causeOfDeath` | `STRING` |
| `victim` | `mechanicsInfo` | `PYTHON` |
| `projectile.unspottedData` | `shotID` | `SHOT_ID` |
| `projectile.unspottedData` | `trajectoryData` | `ARRAY` of `ARRAY` |
| `projectile.unspottedData` | `gravity` | `FLOAT` |
| `projectile.unspottedData` | `impactPoint`, `velocity`, `triNormal` | `VECTOR3` |
| `projectile.unspottedData` | `isExplosion`, `hasProjectilePierced`, `hasNonPiercedDamage`, `hasDistanceFalloff` | `BOOL` |
| `projectile.unspottedData` | `explosionRadius`, `nominalArmor`, `angleGain`, `hitAngleCos`, `ricochetAngleCos`, `effectiveShellDamage`, `damageRandomizationFactor`, `maxPenetrationAngle`, `armorProtectionHE`, `spallLinerProtectionHE`, `piercingPower`, `nominalPiercingPower`, `shellDamageBurstHE`, `distanceLossHE`, `averageDamageOfShell` | `FLOAT` |
| `projectile.unspottedData` | `ricochetCount`, `impactType` | `UINT16` |
| `projectile.unspottedData` | `gunInstallationIndex`, `gunIndex` | `UINT8` |
| `projectile.unspottedData` | `shellCompDescr` | `INT32` |
| `projectile.unspottedData` | `segments` | `ARRAY` of `VEHICLE_HIT_POINT` |
| `projectile.spottedData` | `distanceOfShot`, `damageDistanceModifier` | `FLOAT` |

## Подписки

### `g_playerEvents`

Мод слушает все четыре.

| Событие | Аргументы | Что |
| --- | --- | --- |
| `onAvatarReady` | нет | вход в бой: аватар готов |
| `onRoundFinished` | `winnerTeam` (`INT8`), `reason` (`UINT8`, `FINISH_REASON`) | конец раунда: победитель, 0 — ничья, и причина |
| `onAvatarBecomeNonPlayer` | нет | выход из боя |
| `onAccountShowGUI` | `ctx` | ангар показан |

### `arena`

Мод слушает первые три и `onPeriodChange`, от `onAvatarReady` до `onAvatarBecomeNonPlayer`.

| Событие | Аргументы | Что |
| --- | --- | --- |
| `onNewVehicleListReceived` | нет | пришёл список игроков |
| `onVehicleAdded` | `vehicleID` | игрок добавлен |
| `onVehicleUpdated` | `vehicleID` | данные игрока изменились, в том числе танк при респауне |
| `onPositionsUpdated` | нет | обновились точки миникарты |
| `onPeriodChange` | период, его конец, длина, доп. данные | сменился период боя |
| `onVehicleKilled` | `victimID`, `killerID`, `equipmentID`, `reasonID`, `numVehiclesAffected` | танк уничтожен |
| `onVehicleHealthChanged` | танк, стрелок, урон | HP изменилось |
| `onVehicleShot` | `vehicleID` | танк выстрелил, только видимый |
| `onVehicleHit` | `vehicleID`, урон | клиент показал хит |

### `g_messengerEvents.serviceChannel.onChatMessageReceived`

Сообщение сервисного канала: `clientID` и `message` с `type` и `data`. При `SYS_MESSAGE_TYPE.battleResults` в `data` — результаты боя, они приходят и после выхода из боя. Мод берёт из них только `arenaUniqueID` и `isWinner`: остальное — данные аккаунта игрока.

| Поле | Что |
| --- | --- |
| `arenaUniqueID` | id боя |
| `isWinner` | 1 — моя команда победила, -1 — проиграла, 0 — ничья |
| `team` | моя команда. Мод читает, но клиент в своём разборе его не берёт, может не быть |
| `arenaTypeID` | карта и геймплей |
| `arenaCreateTime` | время создания боя |
| `bonusType`, `guiType`, `bonusCapsOverrides` | тип боя |
| `playerVehicles` | мои танки боя |
| `xp`, `xpPenalty`, `credits…`, `currencies`, `piggyBank`, `detailedRewards` | награды |
| `fairplayViolations`, `restriction` | нарушения |

## API

### `BigWorld.player()` — PlayerAvatar

| Поле | Тип | Что |
| --- | --- | --- |
| `name` | `STRING` | моё имя |
| `arenaUniqueID` | `ARENA_UNIQUE_ID` | id боя |
| `arenaTypeID` | `INT32` | карта и геймплей, битовые поля |
| `arenaBonusType` | `UINT8` | тип боя по правилам, `ARENA_BONUS_TYPE` |
| `arenaGuiType` | `UINT8` | режим, `ARENA_GUI_TYPE` |
| `arenaExtraData` | `PYTHON` | данные режима |
| `weatherPresetID` | `UINT8` | погода |
| `team` | `UINT8` | моя команда |
| `playerVehicleID` | `OBJECT_ID` | мой `vehicleID` |
| `isObserverBothTeams`, `observableTeamID` | `BOOL`, `UINT8` | режим наблюдателя |
| `isGunLocked` | `BOOL` | пушка заблокирована |
| `ammo`, `ammoViews` | — | боекомплект |
| `viewpoints` | — | точки обзора |
| `shouldSendKillcamSimulationData` | `BOOL` | kill cam включён |
| `ownVehicleGear`, `ownVehicleAuxPhysicsData`, `ownVehicleHullAimingPitchPacked` | — | физика моего танка |
| `sessionID`, `denunciationsLeft`, `clientCtx`, `customizationDisplayType`, `inBattleQuestNames`, `orderingRoster` | — | прочее |
| `arena` | — | `ClientArena` |
| `vehicle` | — | моя сущность, если есть |
| `vehicleTypeDescriptor` | — | мой танк: `gun.shots[].shell` (`kind`, `isGold`, `compactDescr`), `extras[].name` |
| `guiSessionProvider.shared.ammo.getCurrentShellCD()` | — | текущий снаряд |

### `arena` — ClientArena

| Поле | Что |
| --- | --- |
| `vehicles` | `{vehicleID: dict}`, все игроки боя, ниже |
| `positions` | `{vehicleID: (x, 0, z)}`, точки миникарты, высота всегда 0 |
| `period` | период: ожидание, отсчёт, бой, конец (`ARENA_PERIOD`) |
| `periodEndTime` | конец периода, в `serverTime` |
| `periodLength` | длина периода |
| `periodAdditionalInfo` | доп. данные периода |
| `arenaUniqueID`, `arenaType`, `bonusType`, `guiType`, `extraData`, `bonusCapsOverrides` | бой, карта, тип |
| `hasBonusCap(cap)` | возможность боя: `RESPAWN`, `NO_ALLY_DAMAGE`… |
| `isFogOfWarEnabled`, `hasFogOfWarHiddenVehicles` | туман войны |
| `statistics`, `teamBasesData`, `viewPoints`, `arenaInfo`, `teamInfo`, `settings` | прочее |

### `arena.vehicles[vehicleID]` — `VEHICLES_INFO`

Клиент собирает его из свойства `vehiclesInfo` компонента `AvatarVehiclesInfo`: запись на каждого игрока боя, видимого или нет. Смена `isAlive` на `False` — событие `arena.onVehicleKilled`, на `True` (возрождение) — `arena.onVehicleUpdated`.

| Поле | Тип | Что |
| --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | ключ, id игрока в бою |
| `name` | `STRING` | имя, у бота обработанное |
| `fakeName` | `STRING` | имя анонимайзера |
| `clanAbbrev` | `STRING` | клан |
| `clanDBID` | `DB_ID` | id клана |
| `team` | `INT8` | команда |
| `compDescr` | `STRING` | танк. Клиент заменяет на дескриптор `vehicleType`, у моего с оборудованием |
| `isAlive` | `BOOL` | жив |
| `accountDBID` | `UINT64` | id аккаунта, 0 у ботов и у многих игроков |
| `maxHealth` | `INT16` | максимум HP |
| `prebattleID`, `isPrebattleCreator` | `OBJECT_ID`, `BOOL` | взвод до боя |
| `isAvatarReady` | `BOOL` | игрок загрузился |
| `isTeamKiller` | `BOOL` | тимкиллер |
| `frags`, `tkills`, `stFrags` | `INT16`, `INT16`, `UINT32` | фраги |
| `deathInfo` | `DEATH_INFO` | данные смерти |
| `respawnID` | `UINT32` | id респауна |
| `fogOfWar` | `UINT8` | скрыт туманом войны |
| `position` | `TUPLE` | точка миникарты. Клиент кладёт её в `arena.positions` |
| `outfitCD` | `STRING` | камуфляж |
| `vehPostProgression` | `ARRAY` of `INT32` | полевая модернизация |
| `customRoleSlotTypeId` | `INT8` | роль |
| `avatarSessionID`, `igrType`, `forbidInBattleInvitations`, `badges`, `overriddenBadge`, `ranked`, `prestigeLevel`, `prestigeGradeMarkID`, `botDisplayStatus`, `teamPanelMode`, `personalMissionIDs`, `personalMissionInfo`, `events`, `activePetID` | — | прочее |

### `arenaDP.getVehicleInfo(vehicleID)` — VehicleArenaInfoVO

Тот же игрок, разобранный клиентом. `arenaDP` — `dependency.instance(IBattleSessionProvider).getArenaDP()`.

| Поле | Что |
| --- | --- |
| `squadIndex` | номер взвода в команде |
| `vehicleID`, `team`, `prebattleID` | как в `arena.vehicles` |
| `player` | `accountDBID`, `avatarSessionID`, `name`, `fakeName`, `clanAbbrev`, `igrType`, `isPrebattleCreator`, `isTeamKiller` |
| `vehicleType` | `compactDescr`, `strCompactDescr`, `maxHealth`, `classTag`, `level`, `name`, `shortName`, `guiName`, `nationID`, `role`, `tags`, `isDualGunVehicle`, `isTwinGunVehicle`, `isAutoShootGunVehicle`, `turretYawLimits`… |
| `vehicleStatus`, `playerStatus` | флаги: жив, готов, тимкиллер |
| `ranked`, `badges`, `prestigeLevel`, `teamPanelMode`, `botDisplayStatus` | прочее |

### `BigWorld.entities[vehicleID]` — Vehicle

Есть только у танков, которых клиент видит. `isAlive()` = `isCrewActive and health > 0`. `position` и углы корпуса сглажены фильтром движка между пакетами сервера (~10 в секунду), `gunAnglesPacked` — нет.

| Поле | Тип | Что |
| --- | --- | --- |
| `id` | — | `vehicleID` |
| `isStarted` | — | сущность готова |
| `isAlive()` | — | жив |
| `position` | — | позиция, мир |
| `matrix` | — | матрица корпуса: `yaw`, `pitch`, `roll` |
| `typeDescriptor` | — | дескриптор танка без оборудования |
| `getAimParams()` | — | (`turretYaw`, `gunPitch`) от модели |
| `appearance.collisions` | — | коллизии, для `parseHitPoint` |
| `appearance.compoundModel.node(name)` | — | матрица узла: шасси, корпус, башня, пушка |
| `dynamicComponents['shellParamsSwitcherController'].publicStatus` | `SHELL_PARAMS_SWITCHER_PUBLIC_STATUS` | `isActive` (`BOOL`), `lastActiveShotTimestamp` (`FLOAT32`) |
| `health` | `INT16` | HP |
| `getSpeed()` | — | скорость |
| `publicInfo` | `PUBLIC_VEHICLE_INFO` | `name`, `compDescr`, `outfit`, `outfitLevel`, `index`, `team`, `prebattleID`, `marksOnGun`, `crewGroups`, `commanderSkinID`, `maxHealth`, `respawnID`, `stFrags` |
| `isCrewActive` | `BOOL` | экипаж жив |
| `siegeState` | `UINT8` | осадный режим |
| `engineMode` | `TUPLE` of `UINT8` | режим двигателя |
| `gunAnglesPacked` | `UINT16` | углы пушки, упакованные |
| `stunInfo` | `STUN_INFO` | оглушение |
| `damageStickers` | `ARRAY` of `VEHICLE_HIT_POINT` | следы всех попаданий на танке |
| `isHidden`, `isStrafing`, `physicsMode`, `masterVehID`, `avatarID`, `isMyVehicle` | — | прочее |
| `crewCompactDescrs`, `enhancements`, `setups`, `setupsIndexes`, `vehPerks`, `vehPostProgression`, `customRoleSlotTypeId`, `disabledSwitches`, `publicStateModifiers` | — | экипаж, оборудование, модернизация |
| `inspiringEffect`, `healingEffect`, `dotEffect`, `inspired`, `healing`, `healOverTime`, `debuff`, `isSpeedCapturing`, `isBlockingCapture`, `dogTag`, `quickShellChangerFactor`, `onRespawnReloadTimeFactor`, `ownVehiclePosition`, `enableExternalRespawn`, `botDisplayStatus` | — | эффекты и режимы |

### `DamageFromShotDecoder`

`parseHitPoint(hitPoint, collisions)` — одна точка `hitPoints`, кортеж; `None`, если разобрать нельзя:

| Поле | Что |
| --- | --- |
| `compIndex` | деталь: шасси, корпус, башня, пушка, колесо |
| `hitEffectCode` | результат: пробил, рикошет, непробил… (`VEHICLE_HIT_EFFECT`) |
| `start` | вход снаряда, координаты детали |
| `end` | выход снаряда, координаты детали |
| `hitType` | тип попадания |
| `shellType` | тип снаряда |
| `caliber` | калибр |

`parseHitPoints(hitPoints, collisions)` — все точки, `ShotPoint`:

| Поле | Что |
| --- | --- |
| `componentName`, `componentIdx` | деталь |
| `matrix` | матрица точки |
| `hitEffectCode`, `hitEffectGroup` | результат |
| `isDynCollision` | динамическая коллизия |
| `hitType`, `shellType`, `caliber` | как выше |
| `normal` | нормаль брони |

### Прочее

| API | Что |
| --- | --- |
| `BigWorld.serverTime()` | время сервера |
| `BigWorld.camera().invViewMatrix` | матрица камеры |
| `BigWorld.camera().position` | позиция камеры |
| `BattleReplay.isPlaying()` | реплей |
| `time.time()` | время компьютера |

`BattleFieldCtrl.getVehicleHealthInfo(vehicleID)` (`IBattleSessionProvider.dynamic.battleField`) — последнее здоровье танка, которое клиент видел; полное у ещё не виденного.

`BigWorld.serverTime()` вне боя возвращает `-1.0`, на старте реплея часы ещё не выставлены (`4.59e-72`).

## Где броня на отрезке точки хита

Открытый вопрос. Точка хита (`Vehicle.showDamageFromShot`, `hitPoints[].segment`) — отрезок `start → end` в осях детали, сжатый до 0..255 по каждой оси bounding box детали (`helpers_common.decodeSegment`). Клиент сам ищет на нём броню: `collideLocal(compIdx, start, end)` в `DamageFromShotDecoder.collideHitPoint`.

Гипотеза: сервер шлёт кусок линии снаряда длиной 1 м, броня `X` — его середина: `[X − 0.5, X + 0.5]`, обрезанный по bounding box детали. Код сервера недоступен, это вывод из данных.

4144 точки из боёв на 2026-11-22, `L` — длина отрезка. Координата 0 или 255 в `segment` — точка на грани bounding box.

```text
оба конца внутри bbox:        n = 1583,  L = 1.00 м  (q1 0.97, q99 1.01)
start на грани, end внутри:   n = 2449,  0.45 ≤ L ≤ 1.02, скопление 0.49..0.51
```

Вывод: если `X` на расстоянии `a` от начала куска, то кусок `[X − a, X + 1 − a]`; броня внутри bbox, значит у обрезанного куска `L ≥ 1 − a`; в данных `min L ≈ 0.5`, значит `a ≈ 0.5`.

Если верно:

```text
L ≈ 1.0:   (start + end) / 2 = X
L < 1.0:   (start + end) / 2 − X = (1 − L) / 2, внутрь детали, до 0.25 м
всегда:    X ≈ end − 0.5 м · normalize(end − start)
```

Мод берёт `(start + end) / 2` как точку на броне (`hit_way` в `ui/hangar/hit_way.py`): верно только при `L ≈ 1.0`.

Сверка с концом трассера `E` (`stopTracer.endPoint`) на 2981 хите с найденным трассером, `M = (start + end) / 2`, точки переведены в мир матрицей детали в момент хита:

```text
L > 0.95 (n 1145):  |E − M| p10 0.013, p50 0.103, p90 0.546 м
L < 0.9  (n 1836):  |E − M| p10 0.096, p50 0.244, p90 0.665 м
                    |E − (end − 0.5 м · dir)| p10 0.016, p50 0.133, p90 0.647 м
```

Лучшие случаи (p10) за гипотезу: у обрезанных кусков `end − 0.5 м` ближе к `E`, чем середина. Разброс большой: вероятно, позиция танка на клиенте в момент хита отстаёт от серверной, когда танк едет. Не доказано: неизвестно, что `E` — это точка брони.

Как проверить: в бою для каждой точки вызвать `collideLocal(compIdx, start, end)` и сравнить расстояние от `start` до брони с `L / 2` и с `L − 0.5`.
