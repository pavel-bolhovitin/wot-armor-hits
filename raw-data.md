# Сырые данные боя

Все входы, из которых сбор может взять данные: вызовы сервера, подписки и API клиента. На каждый вход — таблица всего, что он отдаёт.

Колонки:

- Тип — тип сервера из `entity_defs`, если поле приходит с сервера.
- Пример — из записи `debug` от 2026-11-21.
- Мод — берёт ли поле сбор сейчас. Рекордер `debug` пишет все аргументы вызовов, которые перехватывает.

## Вызовы сервера

### `Vehicle.showDamageFromShot`

Попадание снаряда. Вызов на сущности цели: цель — сама сущность (`entity.id`). Приходит на любое попадание, урон может быть 0. Только по танку, который клиент видит (`isStarted`). `shotID` нет.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `attackerID` | `OBJECT_ID` | `vehicleID` стрелка | 538253792 | да |
| `hitPoints` | `ARRAY` of `VEHICLE_HIT_POINT` | упакованные точки: `networkID`, `segment`, `params`. Разбор — `parseHitPoint` | `[{networkID 0, segment 14226666711372333572, params 307204}]` | да |
| `effectsIndex` | `UINT8` | эффекты снаряда, `vehicles.g_cache.shotEffects` | 41 | нет |
| `prefabEffIndex` | `UINT8` | префаб эффекта | 0 | нет |
| `damage` | `INT32` | урон | 372 | да |
| `damageFactor` | `UINT8` | доля урона | 47 | нет |
| `lastMaterialIsShield` | `BOOL` | последний материал — экран | 1 | нет |
| `shellVelocity` | `FLOAT32` | скорость снаряда, равна длине `velocity` трассера | 853.57 | нет |
| `gunInstallationIndex` | `UINT8` | пушечная установка | 0 | нет |

### `Vehicle.showDamageFromExplosion`

Сплэш фугаса рядом с танком. Вызов на сущности цели. Урон может быть 0.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `attackerID` | `OBJECT_ID` | `vehicleID` стрелка | — | да |
| `center` | `VECTOR3` | центр взрыва, мир | — | да |
| `effectsIndex` | `UINT8` | эффекты снаряда | — | нет |
| `damage` | `INT32` | урон | — | да |
| `damageFactor` | `UINT8` | доля урона | — | нет |
| `gunInstallationIndex` | `UINT8` | пушечная установка | — | нет |

### `PlayerAvatar.showTracer`

Снаряд вылетел: трассер. Приходит и от стрелка, которого клиент не видит.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `shooterID` | `OBJECT_ID` | `vehicleID` стрелка | 538253792 | да |
| `shotID` | `SHOT_ID` (`INT32`) | id снаряда | 13338645 | да |
| `isRicochet` | `BOOL` | продолжение полёта после рикошета | 0 | да |
| `effectsIndex` | `UINT8` | эффекты снаряда | 41 | нет |
| `prefabEffIndex` | `UINT8` | префаб эффекта | 0 | нет |
| `shellTypeIdx` | `UINT8` | тип снаряда, индекс в `SHELL_TYPES_LIST` | 0 | нет |
| `shellCaliber` | `FLOAT32` | калибр | 120.0 | нет |
| `refStartPoint` | `VECTOR3` | старт, мир | [-230.04, 2.40, -75.03] | да |
| `velocity` | `VECTOR3` | скорость при старте, мир | [848.35, 11.19, 93.90] | да |
| `gravity` | `FLOAT32` | гравитация снаряда | 6.28 | да |
| `maxShotDist` | `FLOAT32` | максимальная дальность | 720.0 | нет |
| `gunIndex` | `UINT8` | ствол | 0 | нет |
| `gunInstallationIndex` | `UINT8` | пушечная установка | 0 | нет |

### `PlayerAvatar.stopTracer`

Снаряд закончил полёт. Чаще всего приходит в том же тике, что и хит.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `shotID` | `SHOT_ID` | id снаряда | 13338645 | да |
| `endPoint` | `VECTOR3` | конец, мир | [29.51, 5.53, -46.30] | да |

### `PlayerAvatar.explodeProjectile`

Снаряд взорвался или ударил.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `shotID` | `SHOT_ID` | id снаряда | 13340693 | да |
| `effectsIndex` | `UINT8` | эффекты снаряда | 39 | нет |
| `prefabEffIndex` | `UINT8` | префаб эффекта | 2 | нет |
| `effectMaterialIndex` | `UINT8` | материал, куда попал снаряд | 2 | нет |
| `shellTypeIdx` | `UINT8` | тип снаряда | 2 | нет |
| `shellCaliber` | `FLOAT32` | калибр | 152.0 | нет |
| `endPoint` | `VECTOR3` | конец, мир | [-198.46, 2.50, -80.39] | да |
| `velocityDir` | `VECTOR3` | направление в конце, мир | [-34.74, -0.90, -4.11] | нет |
| `speed` | `FLOAT32` | скорость в конце | 1044.10 | нет |
| `damagedDestructibles` | `ARRAY` of `UINT32` | задетые разрушаемые объекты | [] | нет |

### `PlayerAvatar.onBattleEvents`

События боя, из них клиент строит лог урона.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `events[].eventType` | `UINT8` | тип, `BATTLE_EVENT_TYPE`. Мод берёт `DAMAGE`, `CRIT`, `RECEIVED_DAMAGE`, `RECEIVED_CRIT`, `TANKING` | 9 | да |
| `events[].targetID` | `OBJECT_ID` | другой танк | 538253778 | да |
| `events[].details` | `UINT64` | упакованные данные, ниже | 560750946944528 | да |
| `events[].count` | `UINT16` | число | 1 | нет |

`details` урона, `BATTLE_EVENT_TYPE.unpackDamage`:

| Поле | Что | Мод |
| --- | --- | --- |
| `damage` | урон | нет |
| `attackReasonID` | причина: снаряд, огонь, таран… | да |
| `isBurst` | очередь | нет |
| `shellTypeID` | тип снаряда, `NONE_SHELL_TYPE` у моих хитов | да |
| `shellIsGold` | премиум-снаряд | да |
| `secondaryAttackReasonID` | вторая причина | нет |
| `isRoleAction` | действие роли | нет |
| `isAutoShoot` | автоматическая пушка | нет |
| `attackReasonExtID` | доп. причина | нет |
| `attackerMechanicShotMode` | режим выстрела механики | да |

`details` критов, `BATTLE_EVENT_TYPE.unpackCrits`:

| Поле | Что | Мод |
| --- | --- | --- |
| `critsCount` | число критов | да |
| `attackReasonID` | причина | да |
| `shellTypeID` | тип снаряда | да |
| `shellIsGold` | премиум-снаряд | да |
| `secondaryAttackReasonID` | вторая причина | нет |
| `isAutoShoot` | автоматическая пушка | нет |
| `attackReasonExtID` | доп. причина | нет |
| `attackerMechanicShotMode` | режим выстрела механики | да |

### `PlayerAvatar.showOwnVehicleHitDirection`

Попадание по моему танку. Приходит на каждый такой хит, и от стрелка, которого клиент не видит.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `hitDirYaw` | `FLOAT32` | курс попадания | -0.97 | да |
| `attackerID` | `OBJECT_ID` | стрелок | 538253778 | да |
| `damage` | `UINT16` | урон | 0 | нет |
| `crits` | `UINT32` | маска критов, разбор — `critsParserGenerator` | 65536 | да |
| `isBlocked` | `BOOL` | заблокировано бронёй | 0 | нет |
| `isShellHE` | `BOOL` | фугас | 0 | нет |
| `damagedID` | `OBJECT_ID` | мой `vehicleID` | 538253773 | да |
| `attackReasonID` | `UINT8` | причина, 0 — снаряд | 0 | да |

### `PlayerAvatar.showVehicleDamageInfo`

Повреждение модуля или экипажа моего танка. Это не вызов сервера: клиент вызывает его сам из свойства `vehicleDamageInfoList` компонента `OwnVehicle`, тип `VEHICLE_DAMAGE_INFO`.

| Поле | Тип | Что | Пример | Мод |
| --- | --- | --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | мой танк | 538253773 | да |
| `damageIndex` | `UINT8` | код в `DAMAGE_INFO_CODES` | 4 | да |
| `extraIndex` | `EXTRA_ID` | модуль или член экипажа, `vehicleTypeDescriptor.extras` | 66 | да |
| `entityID` | `OBJECT_ID` | стрелок | 538253778 | да |
| `equipmentID` | `UINT16` | расходник | 0 | нет |
| `ignoreMessages` | — | без сообщения, ставит клиент | false | нет |

В `VEHICLE_DAMAGE_INFO` есть ещё `damageExtIndex` (`INT8`), но в этот вызов клиент его не передаёт.

### Только `debug`

`PlayerAvatar.showShotResults` — результаты моего выстрела:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `results[].vehicleID` | `UINT32` | цель | 538253769 |
| `results[].hitFlags` | `UINT32` | флаги `VEHICLE_HIT_FLAGS`: пробил, рикошет, урон, убил, поджёг… | 1049872 |
| `results[].gunInstallationIndex` | `UINT8` | пушечная установка | 0 |

`PlayerAvatar.updateVehicleHealth` — HP моего танка:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | мой танк | 538253773 |
| `health` | `INT16` | HP | 1800 |
| `deathReasonID` | `INT8` | причина смерти | -1 |
| `isCrewActive` | `BOOL` | экипаж жив | 1 |
| `isRespawn` | `BOOL` | респаун | 0 |

`PlayerAvatar.showOtherVehicleDamagedDevices` — модули другого танка:

| Поле | Тип | Что |
| --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | танк |
| `damagedExtras` | `ARRAY` of `EXTRA_ID` | повреждённые |
| `destroyedExtras` | `ARRAY` of `EXTRA_ID` | уничтоженные |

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

`Vehicle.onHealthChanged` — HP любого танка, который клиент видит:

| Поле | Тип | Что | Пример |
| --- | --- | --- | --- |
| `newHealth` | `INT16` | стало | 2000 |
| `oldHealth` | `INT16` | было | 2000 |
| `attackerID` | `OBJECT_ID` | кто | 0 |
| `attackReasonID` | `UINT8` | причина | 16 |
| `attackReasonExtID` | `INT8` | доп. причина | -1 |

## Подписки

### `g_playerEvents`

| Событие | Аргументы | Что | Мод |
| --- | --- | --- | --- |
| `onAvatarReady` | нет | вход в бой: аватар готов | да |
| `onRoundFinished` | `winnerTeam` (`INT8`), `reason` (`UINT8`, `FINISH_REASON`) | конец раунда: победитель, 0 — ничья, и причина | да |
| `onAvatarBecomeNonPlayer` | нет | выход из боя | да |
| `onAccountShowGUI` | `ctx` | ангар показан | да, без аргумента |

### `arena`

| Событие | Аргументы | Что | Мод |
| --- | --- | --- | --- |
| `onNewVehicleListReceived` | нет | пришёл список игроков | да |
| `onVehicleAdded` | `vehicleID` | игрок добавлен | да |
| `onVehicleUpdated` | `vehicleID` | данные игрока изменились, в том числе танк при респауне | да |
| `onPositionsUpdated` | нет | обновились точки миникарты | нет |
| `onPeriodChange` | период, его конец, длина, доп. данные | сменился период боя | нет |
| `onVehicleKilled` | `victimID`, `killerID`, `equipmentID`, `reasonID`, `numVehiclesAffected` | танк уничтожен | нет |
| `onVehicleHealthChanged` | танк, стрелок, урон | HP изменилось | нет |
| `onVehicleShot` | `vehicleID` | танк выстрелил, только видимый | нет |
| `onVehicleHit` | `vehicleID`, урон | клиент показал хит | нет |

### `g_messengerEvents.serviceChannel.onChatMessageReceived`

Сообщение сервисного канала. Мод берёт результаты боя, они приходят и после выхода из боя.

| Поле | Что | Мод |
| --- | --- | --- |
| `clientID` | id сообщения у клиента | нет |
| `message.type` | тип, `SYS_MESSAGE_TYPE.battleResults` | да |
| `message.data` | словарь результатов, ниже | да |

`message.data` результатов боя:

| Поле | Что | Мод |
| --- | --- | --- |
| `arenaUniqueID` | id боя | да |
| `isWinner` | 1 — моя команда победила, -1 — проиграла, 0 — ничья | да |
| `team` | моя команда. Мод читает, но клиент в своём разборе его не берёт, может не быть | да |
| `arenaTypeID` | карта и геймплей | нет |
| `arenaCreateTime` | время создания боя | нет |
| `bonusType`, `guiType`, `bonusCapsOverrides` | тип боя | нет |
| `playerVehicles` | мои танки боя | нет |
| `xp`, `xpPenalty`, `credits…`, `currencies`, `piggyBank`, `detailedRewards` | награды | нет |
| `fairplayViolations`, `restriction` | нарушения | нет |

## API

### `BigWorld.player()` — PlayerAvatar

| Поле | Тип | Что | Мод |
| --- | --- | --- | --- |
| `name` | `STRING` | моё имя | да |
| `arenaUniqueID` | `ARENA_UNIQUE_ID` | id боя | да |
| `arenaTypeID` | `INT32` | карта и геймплей, битовые поля | да |
| `arenaBonusType` | `UINT8` | тип боя по правилам, `ARENA_BONUS_TYPE` | нет |
| `arenaGuiType` | `UINT8` | режим, `ARENA_GUI_TYPE` | да |
| `arenaExtraData` | `PYTHON` | данные режима | нет |
| `weatherPresetID` | `UINT8` | погода | нет |
| `team` | `UINT8` | моя команда | да |
| `playerVehicleID` | `OBJECT_ID` | мой `vehicleID` | да |
| `isObserverBothTeams`, `observableTeamID` | `BOOL`, `UINT8` | режим наблюдателя | нет |
| `isGunLocked` | `BOOL` | пушка заблокирована | нет |
| `ammo`, `ammoViews` | — | боекомплект | нет |
| `viewpoints` | — | точки обзора | нет |
| `shouldSendKillcamSimulationData` | `BOOL` | kill cam включён | нет |
| `ownVehicleGear`, `ownVehicleAuxPhysicsData`, `ownVehicleHullAimingPitchPacked` | — | физика моего танка | нет |
| `sessionID`, `denunciationsLeft`, `clientCtx`, `customizationDisplayType`, `inBattleQuestNames`, `orderingRoster` | — | прочее | нет |
| `arena` | — | `ClientArena` | да |
| `vehicle` | — | моя сущность, если есть | нет |
| `vehicleTypeDescriptor` | — | мой танк: `gun.shots[].shell` (`kind`, `isGold`, `compactDescr`), `extras[].name` | да |
| `guiSessionProvider.shared.ammo.getCurrentShellCD()` | — | текущий снаряд | да |

### `arena` — ClientArena

| Поле | Что | Мод |
| --- | --- | --- |
| `vehicles` | `{vehicleID: dict}`, все игроки боя, ниже | да |
| `positions` | `{vehicleID: (x, 0, z)}`, точки миникарты, высота всегда 0 | да |
| `period` | период: ожидание, отсчёт, бой, конец (`ARENA_PERIOD`) | да |
| `periodEndTime` | конец периода, в `serverTime` | да |
| `periodLength` | длина периода | да |
| `periodAdditionalInfo` | доп. данные периода | нет |
| `arenaUniqueID`, `arenaType`, `bonusType`, `guiType`, `extraData`, `bonusCapsOverrides` | бой, карта, тип | нет |
| `hasBonusCap(cap)` | возможность боя: `RESPAWN`, `NO_ALLY_DAMAGE`… | нет |
| `isFogOfWarEnabled`, `hasFogOfWarHiddenVehicles` | туман войны | нет |
| `statistics`, `teamBasesData`, `viewPoints`, `arenaInfo`, `teamInfo`, `settings` | прочее | нет |

### `arena.vehicles[vehicleID]` — `VEHICLES_INFO`

| Поле | Тип | Что | Мод |
| --- | --- | --- | --- |
| `vehicleID` | `OBJECT_ID` | ключ, id игрока в бою | да |
| `name` | `STRING` | имя, у бота обработанное | да |
| `fakeName` | `STRING` | имя анонимайзера | нет |
| `clanAbbrev` | `STRING` | клан | да |
| `clanDBID` | `DB_ID` | id клана | нет |
| `team` | `INT8` | команда | да |
| `compDescr` | `STRING` | танк. Клиент заменяет на дескриптор `vehicleType`, у моего с оборудованием | да |
| `isAlive` | `BOOL` | жив | да |
| `accountDBID` | `UINT64` | id аккаунта, 0 у ботов и у многих игроков | нет |
| `maxHealth` | `INT16` | максимум HP | нет |
| `prebattleID`, `isPrebattleCreator` | `OBJECT_ID`, `BOOL` | взвод до боя | нет |
| `isAvatarReady` | `BOOL` | игрок загрузился | нет |
| `isTeamKiller` | `BOOL` | тимкиллер | нет |
| `frags`, `tkills`, `stFrags` | `INT16`, `INT16`, `UINT32` | фраги | нет |
| `deathInfo` | `DEATH_INFO` | данные смерти | нет |
| `respawnID` | `UINT32` | id респауна | нет |
| `fogOfWar` | `UINT8` | скрыт туманом войны | нет |
| `position` | `TUPLE` | точка миникарты. Клиент кладёт её в `arena.positions` | да, через `positions` |
| `outfitCD` | `STRING` | камуфляж | нет |
| `vehPostProgression` | `ARRAY` of `INT32` | полевая модернизация | нет |
| `customRoleSlotTypeId` | `INT8` | роль | нет |
| `avatarSessionID`, `igrType`, `forbidInBattleInvitations`, `badges`, `overriddenBadge`, `ranked`, `prestigeLevel`, `prestigeGradeMarkID`, `botDisplayStatus`, `teamPanelMode`, `personalMissionIDs`, `personalMissionInfo`, `events`, `activePetID` | — | прочее | нет |

### `arenaDP.getVehicleInfo(vehicleID)` — VehicleArenaInfoVO

Тот же игрок, разобранный клиентом. `arenaDP` — `dependency.instance(IBattleSessionProvider).getArenaDP()`.

| Поле | Что | Мод |
| --- | --- | --- |
| `squadIndex` | номер взвода в команде | да |
| `vehicleID`, `team`, `prebattleID` | как в `arena.vehicles` | нет |
| `player` | `accountDBID`, `avatarSessionID`, `name`, `fakeName`, `clanAbbrev`, `igrType`, `isPrebattleCreator`, `isTeamKiller` | нет |
| `vehicleType` | `compactDescr`, `strCompactDescr`, `maxHealth`, `classTag`, `level`, `name`, `shortName`, `guiName`, `nationID`, `role`, `tags`, `isDualGunVehicle`, `isTwinGunVehicle`, `isAutoShootGunVehicle`, `turretYawLimits`… | нет |
| `vehicleStatus`, `playerStatus` | флаги: жив, готов, тимкиллер | нет |
| `ranked`, `badges`, `prestigeLevel`, `teamPanelMode`, `botDisplayStatus` | прочее | нет |

### `BigWorld.entities[vehicleID]` — Vehicle

Есть только у танков, которых клиент видит.

| Поле | Тип | Что | Мод |
| --- | --- | --- | --- |
| `id` | — | `vehicleID` | да |
| `isStarted` | — | сущность готова | да |
| `isAlive()` | — | жив | да |
| `position` | — | позиция, мир | да |
| `matrix` | — | матрица корпуса: `yaw`, `pitch`, `roll` | только `yaw` |
| `typeDescriptor` | — | дескриптор танка без оборудования | да, если в `arena.vehicles` его нет |
| `getAimParams()` | — | (`turretYaw`, `gunPitch`) от модели | да |
| `appearance.collisions` | — | коллизии, для `parseHitPoint` | да |
| `appearance.compoundModel.node(name)` | — | матрица узла: шасси, корпус, башня, пушка | да |
| `dynamicComponents['shellParamsSwitcherController'].publicStatus` | `SHELL_PARAMS_SWITCHER_PUBLIC_STATUS` | `isActive` (`BOOL`), `lastActiveShotTimestamp` (`FLOAT32`) | только `lastActiveShotTimestamp` |
| `health` | `INT16` | HP | нет |
| `getSpeed()` | — | скорость | нет |
| `publicInfo` | `PUBLIC_VEHICLE_INFO` | `name`, `compDescr`, `outfit`, `outfitLevel`, `index`, `team`, `prebattleID`, `marksOnGun`, `crewGroups`, `commanderSkinID`, `maxHealth`, `respawnID`, `stFrags` | нет |
| `isCrewActive` | `BOOL` | экипаж жив | нет |
| `siegeState` | `UINT8` | осадный режим | нет |
| `engineMode` | `TUPLE` of `UINT8` | режим двигателя | нет |
| `gunAnglesPacked` | `UINT16` | углы пушки, упакованные | нет |
| `stunInfo` | `STUN_INFO` | оглушение | нет |
| `damageStickers` | `ARRAY` of `VEHICLE_HIT_POINT` | следы всех попаданий на танке | нет |
| `isHidden`, `isStrafing`, `physicsMode`, `masterVehID`, `avatarID`, `isMyVehicle` | — | прочее | нет |
| `crewCompactDescrs`, `enhancements`, `setups`, `setupsIndexes`, `vehPerks`, `vehPostProgression`, `customRoleSlotTypeId`, `disabledSwitches`, `publicStateModifiers` | — | экипаж, оборудование, модернизация | нет |
| `inspiringEffect`, `healingEffect`, `dotEffect`, `inspired`, `healing`, `healOverTime`, `debuff`, `isSpeedCapturing`, `isBlockingCapture`, `dogTag`, `quickShellChangerFactor`, `onRespawnReloadTimeFactor`, `ownVehiclePosition`, `enableExternalRespawn`, `botDisplayStatus` | — | эффекты и режимы | нет |

### `DamageFromShotDecoder`

`parseHitPoint(hitPoint, collisions)` — одна точка `hitPoints`, кортеж:

| Поле | Что | Мод |
| --- | --- | --- |
| `compIndex` | деталь: шасси, корпус, башня, пушка, колесо | да |
| `hitEffectCode` | результат: пробил, рикошет, непробил… (`VEHICLE_HIT_EFFECT`) | да |
| `start` | вход снаряда, координаты детали | да |
| `end` | выход снаряда, координаты детали | да |
| `hitType` | тип попадания | да |
| `shellType` | тип снаряда | да |
| `caliber` | калибр | да |

`parseHitPoints(hitPoints, collisions)` — все точки, `ShotPoint`:

| Поле | Что | Мод |
| --- | --- | --- |
| `componentName`, `componentIdx` | деталь | нет |
| `matrix` | матрица точки | нет |
| `hitEffectCode`, `hitEffectGroup` | результат | нет |
| `isDynCollision` | динамическая коллизия | нет |
| `hitType`, `shellType`, `caliber` | как выше | нет |
| `normal` | нормаль брони | нет |

### Прочее

| API | Что | Мод |
| --- | --- | --- |
| `BigWorld.serverTime()` | время сервера | да |
| `BigWorld.camera().invViewMatrix` | матрица камеры | только `yaw` |
| `BigWorld.camera().position` | позиция камеры | нет |
| `BattleReplay.isPlaying()` | реплей | да |
| `time.time()` | время компьютера | да |

## Есть, мод не использует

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

### Другие вызовы и события

| Вход | Что |
| --- | --- |
| `Vehicle.showShooting(burstCount, currentGuns, shellType, isPredictedShot)` | анимация выстрела видимого танка, без `shotID` |
| `avatar.projectileMover()` | пул снарядов в полёте у клиента, по `shotID`, со стрелком. Заполняется, только если `userSeesWorld()` |
| `g_playerEvents.onTracerReceived(shotID)` | пришёл трассер |
