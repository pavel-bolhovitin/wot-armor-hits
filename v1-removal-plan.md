# Удаление v1 и переименование v2

План. Порции 1, 2 и 3 сделаны, остальные ещё нет.

## Задача

v2 заменяет v1 целиком. Сначала v1 удаляем, потом v2 получает имя v1. Игроки с v1 сохраняют настройки, но не старые бои.

Решено:

- Настройки: берём файл v1 `mods/configs/sagtary_armor_hits/config.json`, его поля используем дальше, поля v2 добавляем к ним.
- Файлы боёв v1 не читаем, не переводим и в селекторе не показываем. У v2 свои папка и имя файла, поэтому фильтр в селекторе не нужен.
- Формат файла боя: 5. У v1 последний 4, у мода одна история форматов.
- Работа идёт порциями, каждая отдельным коммитом. После каждой порции мод собирается и работает.

## Порция 1. Устойчивость v2

v1 ещё на месте. Сейчас одна плохая запись выключает весь v2. Это проверено на заглушках клиента, а не в игре; случаи с неизвестным танком и занятым файлом взяты из чтения кода.

| Случай | Сейчас | Должно быть |
|---|---|---|
| Файл боя битый, пустой или с другим `format_version` | мод не стартует | файл пропущен, остальные прочитаны |
| `settings.json` битый или с неверным значением, старт игры | мод не стартует | вместо неверного значения берётся значение по умолчанию; файл не читается совсем — все по умолчанию |
| То же перед боем | бой не записывается | бой записывается, действуют настройки, которые уже в памяти |
| Карты боя нет в клиенте | список боёв пустой | бой в списке, вместо картинки карты чёрный прямоугольник без названия, миникарта скрыта |
| Танка из боя нет в клиенте | не проверено, вероятно то же | бой и хиты показываются, этот танк неизвестен: без названия и без модели в ангаре |
| При «Удалить бои» один файл занят | удаление останавливается, сообщения нет | остальные файлы удалены, сообщения нет |

- Каждая такая ошибка пишется в `game.log`, как все ошибки мода.
- Плохой файл боя остаётся на диске, мод его не меняет.
- Сейчас исключения ловят только `game/error_boundary.py` и входной файл, это проверяет `test_errors_are_caught_only_at_the_boundary`, а `storage` не может импортировать `game` (`test_imports`). Поэтому `storage` продолжает кидать исключение на один файл, а ловит его граница, которую передаёт `app.py`.

Готово, когда: на каждый случай из таблицы есть тест; в игре мод стартует с битым файлом в папке боёв и с опечаткой в `settings.json`.

## Порция 2. Удаление v1

Удалить:

- `src/gui/mods/mod_sagtary_armor_hits.py`
- `src/gui/mods/sagtary_armor_hits/`
- `resources/gui/gameface/mods/sagtary_armor_hits/`
- `resources/gui/gen_resources/sagtary_armor_hits.json`
- картинки в `resources/gui/maps/sagtary_armor_hits/`, которые нужны только v1: `icon.png`, `settings.png`, `scene/lines.png`, `scene/lines_on.png`, `modPage/like.png`, `minimap/turret_ally.png`, `minimap/turret_enemy.png`

Остальную папку `resources/gui/maps/sagtary_armor_hits/` не трогать: v2 берёт картинки оттуда.

Исправить:

- `build.py`: `MOD_SCRIPT = 'mod_sagtary_armor_hits_v2'`, из этого файла берётся версия. Без правки сборка остановится.
- `tests/architecture/test_imports.py`: убрать `test_version_1_does_not_import_version_2`.

Пакет станет `sagtary.armor_hits_2.0.0.wotmod`. `build.py --install` сам убирает прежний пакет из папки игры.

Готово, когда: тесты и сборка проходят; в пакете нет файлов v1; в ангаре одна кнопка мода.

## Порция 3. Переименование v2 в v1

Только имена. Поведение и пути к файлам игрока не меняются, поэтому поломку легко найти.

| Что | Сейчас | Станет |
|---|---|---|
| Входной файл | `mod_sagtary_armor_hits_v2.py` | `mod_sagtary_armor_hits.py` |
| Пакет | `sagtary_armor_hits_v2` | `sagtary_armor_hits` |
| Страницы | `gui/gameface/mods/sagtary_armor_hits_v2/` | `gui/gameface/mods/sagtary_armor_hits/` |
| Объявление ресурсов | `gen_resources/sagtary_armor_hits_v2.json`, `R.mods.sagtary_armor_hits_v2.*` | то же без `_v2` |
| `NAME` в `ui/texts.py`, `<title>` в `FooterButton.html` и `HitsPage.html` | `Armor Hits v2` | `Armor Hits` |
| `MODS_LIST_ID` | `sagtary_armor_hits_v2` | `sagtary_armor_hits` |
| `MODEL_NAME`, также в `FooterButton.js` | `SagtaryArmorHitsV2FooterButton` | `SagtaryArmorHitsFooterButton` |
| `PAGE_ALIAS`, `STATE_ID` | `sagtaryArmorHitsV2Page`, `sagtaryArmorHitsV2` | `sagtaryArmorHitsPage`, `sagtaryArmorHits` |
| Класс кнопки в `FooterButton.css` и `FooterButton.js` | `sagtaryArmorHitsV2Button` | `sagtaryArmorHitsButton` |
| Картинки | `icon_v2.png`, `icon_v2_source.webp`, `settings_v2.png` | `icon.png`, `icon_source.webp`, `settings.png` |

Имя пакета поправить ещё в `build.py` (`MOD_SCRIPT`, `CHECKED`), `setup.cfg` (`--cov`), `tests/`, `tools/`, а также в `.claude/rules/python-style.md` (`paths`), иначе правило перестанет действовать.

Порядок с порцией 2 важен: имена v1 должны быть уже свободны.

Готово, когда: `git grep -i "armor_hits_v2\|ArmorHitsV2\|Armor Hits v2"` находит только пути файлов игрока в `config.py` и тексты из порции 5; в игре открываются кнопка, страница, миникарта и меню настроек.

## Порция 4. Конфиг v1 и файлы боёв

v2 переходит на конфиг v1 `mods/configs/sagtary_armor_hits/config.json`: 4 поля v1 используются как есть, 2 поля v2 добавляются к ним. Свой `settings.json` v2 больше не читает и не пишет.

| Что | Сейчас | Станет |
|---|---|---|
| Настройки | `mods/sagtary_armor_hits_v2/settings.json` | `mods/configs/sagtary_armor_hits/config.json` |
| Бои | `mods/sagtary_armor_hits_v2/battles/battle_<id>.json` | `mods/sagtary_armor_hits/battles/battle_<id>.json` |
| Трасса | `logs/sagtary_armor_hits_v2` | `logs/sagtary_armor_hits` |
| `FORMAT_VERSION` | 1 | 5 |

### Конфиг

| Ключ в файле | Поле в коде | Откуда |
|---|---|---|
| `battleModes` | `battle_modes` | v1 |
| `debug` | `debug` | v1 |
| `showButtonInModsMenu` | `show_button_in_mods_menu` | v1 |
| `showFriendlyFire` | `show_friendly_fire` | v1 |
| `showBattleTimerTime` | `show_battle_timer_time` | новое |
| `armorOverlay` | `armor_overlay` | новое |

- Группы `battleModes` и их значения `off`, `session`, `file` у v1 и v2 одинаковые, переводить нечего.
- Новых ключей в файле v1 нет: берётся значение по умолчанию. В файл они попадут при первой смене настройки.
- Раньше порции 2 переходить на этот файл нельзя: v1 и v2 писали бы в него оба.
- Порция 1 обязательна до этой: у игроков уже есть свои файлы, их могли править руками.

### Бои

- Имя `battle_<id>.json` и папку `battles/` не менять на `hits_<id>.json` и `hits/` от v1. Иначе старые файлы попадут в чтение и каждый даст ошибку в `game.log`.
- «Удалить бои» удаляет и старые `mods/sagtary_armor_hits/hits/hits_*.json`: мод их больше не показывает, иначе они останутся на диске навсегда. Удаляются только файлы с таким именем.
- Кнопка доступна, когда в памяти есть бой. Если новых боёв нет, старые файлы ею не удалить, пока не появится первый новый бой.

### Мои файлы

Разовый скрипт, в мод и в репозиторий не входит: копирует бои v2 в новую папку с `format_version` 5 и переносит значения `settings.json` в `config.json`. Старая папка остаётся, пока новая не проверена в игре.

Готово, когда: в игре видны перенесённые бои; мод работает с настоящим `config.json` от v1 и сохраняет его значения; новый бой записан в новую папку с форматом 5.

## Порция 5. Тексты

- `README.md`: возможности, версия игры (сейчас 2.4.1.0), ответ о хранении боёв (сейчас неверно: по умолчанию до конца сессии хранятся бои всех режимов).
- `docs/architecture.md`: убрать v1, описание v2 сделать основным.
- `docs/wgmods-page.html`: папка боёв, картинка кнопки.
- `docs/v2-hit-matching.md`, `docs/v2-in-game-tests.md`: переименовать без `v2-`, исправить ссылки на них.
- `.github/ISSUE_TEMPLATE/bug_report.yml`: файл `battle_<number>.json` из `mods/sagtary_armor_hits/battles/`.
- `.claude/rules/`: `battle-modes.md` (`data/vehicle_catalog.py` больше нет), `battle-file-format.md` (`data/migrations/`), `logging.md` (правила v1).
- Описание релиза: бои, записанные старыми версиями, больше не отображаются; старый `.wotmod` нужно удалить из папки игры, иначе загрузятся оба.

Готово, когда: `git grep` не находит в этих файлах имён и путей v1 и v2.

## Проверка в игре

После порций 1, 3 и 4. После порции 2 хватит запуска: мод стартует, кнопка одна. Порция 5 кода не меняет.

## Не переносим из v1

- Линии всех хитов по мне сразу.
- Предупреждение о старой записи боя.
- Поиск снаряда по другим пушкам танка, когда пушка стрелка неизвестна.
- Иконку лайка в карточке страницы мода: текст в v2 есть.
