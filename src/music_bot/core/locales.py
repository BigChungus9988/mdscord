"""Translations of the interface and bot texts: English text -> {language: text}.

Every text wrapped in t() in the code (and every slash command description) has an entry here.
To add a language, add its code to i18n.LANGUAGES and a translation to every entry;
tests/test_i18n.py checks that nothing is missing.
"""

MESSAGES: dict[str, dict[str, str]] = {
    "Discord rejected the token. Enter it again on the Settings page.": {
        "uk": "Discord не прийняв токен. Введіть його знову на сторінці «Налаштування».",
        "ru": "Discord не принял токен. Введите его заново на странице «Настройки».",
    },
    "Hosted by {host_name} · /play": {
        "uk": "Хостить: {host_name} · /play",
        "ru": "Хостит: {host_name} · /play",
    },
    "This command only works on a server.": {
        "uk": "Ця команда працює лише на сервері.",
        "ru": "Эта команда работает только на сервере.",
    },
    "Something went wrong. See the bot logs for details.": {
        "uk": "Щось пішло не так. Подробиці в логах бота.",
        "ru": "Что-то пошло не так. Подробности в логах бота.",
    },
    "Error in the settings (.env file):": {
        "uk": "Помилка в налаштуваннях (файл .env):",
        "ru": "Ошибка в настройках (файл .env):",
    },
    "Done: {path}": {
        "uk": "Готово: {path}",
        "ru": "Готово: {path}",
    },
    "Files: {files}, size: {size}.": {
        "uk": "Файлів: {files}, розмір: {size}.",
        "ru": "Файлов: {files}, размер: {size}.",
    },
    "The archive contains the token: don't show it to anyone.": {
        "uk": "В архіві є токен: нікому його не показуйте.",
        "ru": "В архиве лежит токен: никому его не показывайте.",
    },
    "Enter the bot token in the Music Bot window first (Settings page).": {
        "uk": "Спершу введіть токен бота у вікні Music Bot (сторінка «Налаштування»).",
        "ru": "Сначала введите токен бота в окне Music Bot (страница «Настройки»).",
    },
    "Example: music-bot build-exe --repo user/music-bot": {
        "uk": "Приклад: music-bot build-exe --repo user/music-bot",
        "ru": "Например: music-bot build-exe --repo user/music-bot",
    },
    "Warning: {warning}": {
        "uk": "Увага: {warning}",
        "ru": "Внимание: {warning}",
    },
    "Failed: {error}": {
        "uk": "Не вдалося: {error}",
        "ru": "Не получилось: {error}",
    },
    "Done: {built}": {
        "uk": "Готово: {built}",
        "ru": "Готово: {built}",
    },
    "This file contains the bot token: give it only to people you trust and don't post it online.": {
        "uk": "У цьому файлі токен бота: передавайте його лише тим, кому довіряєте, і не викладайте в інтернет.",
        "ru": "В этом файле токен бота: передавайте его только тем, кому доверяете, и не выкладывайте в интернет.",
    },
    "Music bot for Discord. Without a command, the control window opens.": {
        "uk": "Музичний бот для Discord. Без команди відкривається вікно керування.",
        "ru": "Музыкальный бот для Discord. Без команды открывается окно управления.",
    },
    "commands": {
        "uk": "команди",
        "ru": "команды",
    },
    "command": {
        "uk": "команда",
        "ru": "команда",
    },
    "control window (default)": {
        "uk": "вікно керування (за замовчуванням)",
        "ru": "окно управления (по умолчанию)",
    },
    "run only the bot itself, in this console": {
        "uk": "запустити лише самого бота, у цій консолі",
        "ru": "запустить только самого бота, в этой консоли",
    },
    "check that everything works on this computer": {
        "uk": "перевірити, що на цьому комп'ютері все працює",
        "ru": "проверить, что на этом компьютере всё работает",
    },
    "pack the bot into a zip to move it to another computer": {
        "uk": "запакувати бота в zip для перенесення на інший комп'ютер",
        "ru": "упаковать бота в zip для переноса на другой компьютер",
    },
    "put the .env file into the archive": {
        "uk": "покласти файл .env в архів",
        "ru": "положить в архив файл .env",
    },
    "where to save the archive": {
        "uk": "куди зберегти архів",
        "ru": "куда сохранить архив",
    },
    "build the client MusicBot.exe: token inside, code downloaded from GitHub": {
        "uk": "зібрати клієнтський MusicBot.exe: токен усередині, код завантажується з GitHub",
        "ru": "собрать клиентский MusicBot.exe: токен внутри, код скачивается с GitHub",
    },
    "public GitHub repository: owner/name": {
        "uk": "публічний репозиторій GitHub: власник/назва",
        "ru": "публичный репозиторий на GitHub: владелец/название",
    },
    "branch (default: main)": {
        "uk": "гілка (за замовчуванням main)",
        "ru": "ветка (по умолчанию main)",
    },
    "where to save (default: dist\\MusicBot.exe)": {
        "uk": "куди зберегти (за замовчуванням dist\\MusicBot.exe)",
        "ru": "куда сохранить (по умолчанию dist\\MusicBot.exe)",
    },
    "Enter the GitHub repository as owner/name, for example user/music-bot.": {
        "uk": "Вкажіть репозиторій GitHub у вигляді власник/назва, наприклад user/music-bot.",
        "ru": "Укажите репозиторий на GitHub в виде владелец/название, например user/music-bot.",
    },
    "A repository is written as owner/name, for example user/music-bot.": {
        "uk": "Репозиторій записується як власник/назва, наприклад user/music-bot.",
        "ru": "Репозиторий записывается как владелец/название, например user/music-bot.",
    },
    "A branch name may contain only Latin letters, digits and . _ / -": {
        "uk": "Назва гілки може містити лише латиницю, цифри та знаки . _ / -",
        "ru": "Название ветки может содержать только латиницу, цифры и знаки . _ / -",
    },
    "{base} is missing. Build the launcher first: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1": {
        "uk": "немає {base}. Спершу зберіть лаунчер: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1",
        "ru": "нет {base}. Сначала соберите лаунчер: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1",
    },
    "Repository {repo} was not found. It must be public, or the client exe can't download the code.": {
        "uk": "Репозиторій {repo} не знайдено. Він має бути публічним, інакше клієнтський exe не зможе завантажити код.",
        "ru": "Репозиторий {repo} не найден. Он должен быть публичным, иначе клиентский exe не сможет скачать код.",
    },
    "GitHub returned error {code}.": {
        "uk": "GitHub відповів помилкою {code}.",
        "ru": "GitHub ответил ошибкой {code}.",
    },
    "Could not reach GitHub ({error}).": {
        "uk": "Не вдалося зв'язатися з GitHub ({error}).",
        "ru": "Не получилось связаться с GitHub ({error}).",
    },
    "Repository {repo} is private. Make it public.": {
        "uk": "Репозиторій {repo} приватний. Зробіть його публічним.",
        "ru": "Репозиторий {repo} закрытый. Сделайте его публичным.",
    },
    "Branch {branch} has no pyproject.toml in the repository root. Upload the whole project folder there (or check the branch name).": {
        "uk": "У гілці {branch} немає файлу pyproject.toml у корені репозиторію. Завантажте туди всю папку проєкту (або перевірте назву гілки).",
        "ru": "В ветке {branch} нет файла pyproject.toml в корне репозитория. Загрузите туда папку проекта целиком (или проверьте название ветки).",
    },
    "Nothing is playing right now.": {
        "uk": "Зараз нічого не грає.",
        "ru": "Сейчас ничего не играет.",
    },
    "The bot is not in a voice channel. Start music with /play.": {
        "uk": "Бот зараз не в голосовому каналі. Увімкніть музику через /play.",
        "ru": "Бот сейчас не в голосовом канале. Включите музыку через /play.",
    },
    "Join {mention} to control the music.": {
        "uk": "Зайдіть у {mention}, щоб керувати музикою.",
        "ru": "Зайдите в {mention}, чтобы управлять музыкой.",
    },
    "The bot is already playing in {mention}. Join it to add a track.": {
        "uk": "Бот уже грає в {mention}. Зайдіть туди, щоб додати трек.",
        "ru": "Бот уже играет в {mention}. Зайдите туда, чтобы добавить трек.",
    },
    "The bot needs the Connect and Speak permissions in {mention}.": {
        "uk": "Боту бракує дозволів «Підключатися» і «Говорити» в {mention}.",
        "ru": "Боту не хватает прав «Подключаться» и «Говорить» в {mention}.",
    },
    "Could not join the voice channel, please try again.": {
        "uk": "Не вдалося підключитися до голосового каналу, спробуйте ще раз.",
        "ru": "Не получилось подключиться к голосовому каналу, попробуйте ещё раз.",
    },
    "▶️ Playing {line}": {
        "uk": "▶️ Вмикаю {line}",
        "ru": "▶️ Включаю {line}",
    },
    "➕ Queued at position {queue_size}: {line}": {
        "uk": "➕ У черзі під номером {queue_size}: {line}",
        "ru": "➕ В очереди под номером {queue_size}: {line}",
    },
    "➕ Tracks added from the playlist: {added}": {
        "uk": "➕ Додано треків із плейлиста: {added}",
        "ru": "➕ Добавлено треков из плейлиста: {added}",
    },
    "➕ Tracks added: {added}": {
        "uk": "➕ Додано треків: {added}",
        "ru": "➕ Добавлено треков: {added}",
    },
    "Playing now: {title}": {
        "uk": "Зараз грає: {title}",
        "ru": "Сейчас играет: {title}",
    },
    "Added at place {position}: {title}": {
        "uk": "Додано на {position} місце: {title}",
        "ru": "Добавлен на {position} место: {title}",
    },
    "Tracks added: {count}, the first one is playing now": {
        "uk": "Додано треків: {count}, перший уже грає",
        "ru": "Добавлено треков: {count}, первый уже играет",
    },
    "Tracks added: {count}, places {first}–{last}": {
        "uk": "Додано треків: {count}, місця {first}–{last}",
        "ru": "Добавлено треков: {count}, места {first}–{last}",
    },
    ", links skipped: {count}": {
        "uk": ", пропущено посилань: {count}",
        "ru": ", пропущено ссылок: {count}",
    },
    "⚠️ Links not added: {count}. {error}": {
        "uk": "⚠️ Не додано посилань: {count}. {error}",
        "ru": "⚠️ Не добавлено ссылок: {count}. {error}",
    },
    " ({value} more didn't fit: the queue is full)": {
        "uk": " (ще {value} не вмістилися: черга заповнена)",
        "ru": " (ещё {value} не поместились: очередь заполнена)",
    },
    "Play a track or playlist by name or link": {
        "uk": "Увімкнути трек або плейлист за назвою чи посиланням",
        "ru": "Включить трек или плейлист по названию или ссылке",
    },
    "Track name or link: YouTube, SoundCloud, playlist…": {
        "uk": "Назва треку або посилання: YouTube, SoundCloud, плейлист…",
        "ru": "Название трека или ссылка: YouTube, SoundCloud, плейлист…",
    },
    "Join a voice channel first.": {
        "uk": "Спершу зайдіть у голосовий канал.",
        "ru": "Сначала зайдите в голосовой канал.",
    },
    "Stage channels are not supported, join a regular voice channel.": {
        "uk": "Трибуни не підтримуються, зайдіть у звичайний голосовий канал.",
        "ru": "Трибуны не поддерживаются, зайдите в обычный голосовой канал.",
    },
    "The queue is full. Listen to it or clear it with /stop.": {
        "uk": "Черга заповнена. Дослухайте її або очистьте через /stop.",
        "ru": "Очередь заполнена. Дослушайте её или очистите через /stop.",
    },
    "Pause the music": {
        "uk": "Поставити на паузу",
        "ru": "Поставить на паузу",
    },
    "⏸️ Paused. Resume: /resume": {
        "uk": "⏸️ Пауза. Продовжити: /resume",
        "ru": "⏸️ Пауза. Продолжить: /resume",
    },
    "Resume after a pause": {
        "uk": "Продовжити після паузи",
        "ru": "Продолжить после паузы",
    },
    "The music is not paused.": {
        "uk": "Музика не на паузі.",
        "ru": "Музыка не на паузе.",
    },
    "▶️ Resuming.": {
        "uk": "▶️ Продовжую.",
        "ru": "▶️ Продолжаю.",
    },
    "Skip the current track": {
        "uk": "Пропустити поточний трек",
        "ru": "Пропустить текущий трек",
    },
    "⏭️ Skipping **{value}**": {
        "uk": "⏭️ Пропускаю **{value}**",
        "ru": "⏭️ Пропускаю **{value}**",
    },
    "Stop the music and clear the queue": {
        "uk": "Зупинити музику й очистити чергу",
        "ru": "Остановить музыку и очистить очередь",
    },
    "⏹️ Music stopped, queue cleared.": {
        "uk": "⏹️ Музику зупинено, чергу очищено.",
        "ru": "⏹️ Музыка остановлена, очередь очищена.",
    },
    "Show the queue": {
        "uk": "Показати чергу",
        "ru": "Показать очередь",
    },
    "Page number": {
        "uk": "Номер сторінки",
        "ru": "Номер страницы",
    },
    "What is playing now": {
        "uk": "Що зараз грає",
        "ru": "Что сейчас играет",
    },
    "Shuffle the queue": {
        "uk": "Перемішати чергу",
        "ru": "Перемешать очередь",
    },
    "Too few tracks in the queue to shuffle.": {
        "uk": "У черзі замало треків, щоб перемішувати.",
        "ru": "В очереди слишком мало треков, чтобы перемешивать.",
    },
    "🔀 Queue shuffled.": {
        "uk": "🔀 Чергу перемішано.",
        "ru": "🔀 Очередь перемешана.",
    },
    "Remove a track from the queue": {
        "uk": "Прибрати трек із черги",
        "ru": "Убрать трек из очереди",
    },
    "Track number in /queue": {
        "uk": "Номер треку в /queue",
        "ru": "Номер трека в /queue",
    },
    "There is no track number {position} in the queue.": {
        "uk": "У черзі немає треку під номером {position}.",
        "ru": "В очереди нет трека под номером {position}.",
    },
    "🗑️ Removed from the queue: **{value}**": {
        "uk": "🗑️ Прибрано з черги: **{value}**",
        "ru": "🗑️ Убрано из очереди: **{value}**",
    },
    "Repeat the track or the whole queue": {
        "uk": "Повтор треку або всієї черги",
        "ru": "Повтор трека или всей очереди",
    },
    "What to repeat": {
        "uk": "Що повторювати",
        "ru": "Что повторять",
    },
    "Repeat off": {
        "uk": "Вимкнути повтор",
        "ru": "Выключить повтор",
    },
    "Repeat the track": {
        "uk": "Повторювати трек",
        "ru": "Повторять трек",
    },
    "Repeat the queue": {
        "uk": "Повторювати чергу",
        "ru": "Повторять очередь",
    },
    "🔁 Repeat: {label}": {
        "uk": "🔁 Повтор: {label}",
        "ru": "🔁 Повтор: {label}",
    },
    "Make the bot leave the voice channel": {
        "uk": "Вигнати бота з голосового каналу",
        "ru": "Выгнать бота из голосового канала",
    },
    "👋 The bot is leaving the voice channel.": {
        "uk": "👋 Бот виходить із голосового каналу.",
        "ru": "👋 Бот выходит из голосового канала.",
    },
    "The bot token is not set. Open Music Bot and enter the token on the Settings page.": {
        "uk": "Токен бота не налаштовано. Відкрийте Music Bot і введіть токен на сторінці «Налаштування».",
        "ru": "Токен бота не настроен. Откройте Music Bot и введите токен на странице «Настройки».",
    },
    "The bot is already running in another window or program.": {
        "uk": "Бот уже запущено в іншому вікні або в іншій програмі.",
        "ru": "Бот уже запущен в другом окне или в другой программе.",
    },
    "file not found: {target}": {
        "uk": "не знайдено файл {target}",
        "ru": "не найден файл {target}",
    },
    "Windows did not allow creating the shortcut {link}": {
        "uk": "Windows не дозволила створити ярлик {link}",
        "ru": "Windows не дал создать ярлык {link}",
    },
    "WARNING": {
        "uk": "УВАГА",
        "ru": "ВНИМАНИЕ",
    },
    "ERROR": {
        "uk": "ПОМИЛКА",
        "ru": "ОШИБКА",
    },
    "Discord token": {
        "uk": "Токен Discord",
        "ru": "Токен Discord",
    },
    "not entered. Enter it on the Settings page.": {
        "uk": "не введено. Введіть його на сторінці «Налаштування».",
        "ru": "не введён. Введите его на странице «Настройки».",
    },
    "valid, bot “{bot_name}”": {
        "uk": "підходить, бот «{bot_name}»",
        "ru": "подходит, бот «{bot_name}»",
    },
    "Discord rejected it. Get a new token and enter it again.": {
        "uk": "Discord його не прийняв. Отримайте новий токен і введіть його знову.",
        "ru": "Discord его не принял. Получите новый токен и введите его заново.",
    },
    "could not check: {detail}": {
        "uk": "не вдалося перевірити: {detail}",
        "ru": "не получилось проверить: {detail}",
    },
    "Voice": {
        "uk": "Голосовий зв'язок",
        "ru": "Голосовая связь",
    },
    "libraries not installed: {value}": {
        "uk": "не встановлено бібліотеки: {value}",
        "ru": "не установлены библиотеки: {value}",
    },
    "voice encryption (DAVE) is supported": {
        "uk": "шифрування голосу (DAVE) підтримується",
        "ru": "шифрование голоса (DAVE) поддерживается",
    },
    "does not start: {e}": {
        "uk": "не запускається: {e}",
        "ru": "не запускается: {e}",
    },
    "Deno (needed for YouTube)": {
        "uk": "Deno (потрібен для YouTube)",
        "ru": "Deno (нужен для YouTube)",
    },
    "not found: some YouTube videos may not play": {
        "uk": "не знайдено: частина відео з YouTube може не грати",
        "ru": "не найден: часть видео с YouTube может не играть",
    },
    "the track was found, but FFmpeg could not read the audio": {
        "uk": "трек знайшовся, але FFmpeg не зміг прочитати звук",
        "ru": "трек нашёлся, но FFmpeg не смог прочитать звук",
    },
    "YouTube: search and audio": {
        "uk": "YouTube: пошук і звук",
        "ru": "YouTube: поиск и звук",
    },
    "found and read the track “{title}”": {
        "uk": "знайдено й прочитано трек «{title}»",
        "ru": "найден и прочитан трек «{title}»",
    },
    "Check": {
        "uk": "Перевірка",
        "ru": "Проверка",
    },
    "Problems found: {failed}. Fix them and run the check again.": {
        "uk": "Знайдено проблем: {failed}. Виправте їх і запустіть перевірку ще раз.",
        "ru": "Найдено проблем: {failed}. Исправьте их и запустите проверку ещё раз.",
    },
    "No serious problems, but look at the warnings.": {
        "uk": "Серйозних проблем немає, але зверніть увагу на попередження.",
        "ru": "Серьёзных проблем нет, но обратите внимание на предупреждения.",
    },
    "All good: the bot is ready.": {
        "uk": "Усе гаразд: бот готовий до роботи.",
        "ru": "Всё в порядке: бот готов к работе.",
    },
    "Checking everything the bot needs. This takes about half a minute.\n": {
        "uk": "Перевіряю все, що потрібно боту. Це займе близько пів хвилини.\n",
        "ru": "Проверяю всё, что нужно боту. Это займёт около полминуты.\n",
    },
    "no name": {
        "uk": "без імені",
        "ru": "без имени",
    },
    "🔇 Nobody is hosting the bot right now.": {
        "uk": "🔇 Зараз бота ніхто не хостить.",
        "ru": "🔇 Сейчас бота никто не хостит.",
    },
    "🎵 The music is hosted by **{host}** (since <t:{since}:t>).": {
        "uk": "🎵 Музику зараз хостить **{host}** (з <t:{since}:t>).",
        "ru": "🎵 Музыку сейчас хостит **{host}** (с <t:{since}:t>).",
    },
    "\n↪️ {takeover_name} asks to hand over the bot.": {
        "uk": "\n↪️ {takeover_name} просить віддати бота.",
        "ru": "\n↪️ {takeover_name} просит отдать бота.",
    },
    "{headline}\n-# Music Bot service message: the programs use it to see who hosts the bot. Don't delete it.\n`{MARKER}{value}`": {
        "uk": "{headline}\n-# Службове повідомлення Music Bot: за ним програми бачать, хто зараз хостить бота. Не видаляйте його.\n`{MARKER}{value}`",
        "ru": "{headline}\n-# Служебное сообщение Music Bot: по нему программы видят, кто сейчас хостит бота. Не удаляйте его.\n`{MARKER}{value}`",
    },
    "no connection to Discord ({error})": {
        "uk": "немає зв'язку з Discord ({error})",
        "ru": "нет связи с Discord ({error})",
    },
    "Discord sent an unexpected response": {
        "uk": "Discord надіслав незрозумілу відповідь",
        "ru": "Discord прислал непонятный ответ",
    },
    "could not find the owner of the bot": {
        "uk": "не вдалося дізнатися власника бота",
        "ru": "не удалось узнать владельца бота",
    },
    "Discord did not open direct messages with the bot owner": {
        "uk": "Discord не відкрив особисті повідомлення з власником бота",
        "ru": "Discord не открыл личные сообщения с владельцем бота",
    },
    "Discord rejected the token": {
        "uk": "Discord не прийняв токен",
        "ru": "Discord не принял токен",
    },
    "the bot can't send direct messages to its owner: allow them in the server privacy settings or set HOSTING_CHANNEL_ID": {
        "uk": "бот не може написати власнику в особисті повідомлення: дозвольте їх у налаштуваннях приватності сервера або вкажіть канал HOSTING_CHANNEL_ID",
        "ru": "бот не может написать владельцу в личные сообщения: разрешите их в настройках приватности сервера или укажите канал HOSTING_CHANNEL_ID",
    },
    "the bot has no access to the channel for the service message": {
        "uk": "бот не має доступу до каналу для службового повідомлення",
        "ru": "у бота нет доступа к каналу для служебного сообщения",
    },
    "the channel for the service message was not found": {
        "uk": "канал для службового повідомлення не знайдено",
        "ru": "канал для служебного сообщения не найден",
    },
    "Discord asks to wait: too many requests": {
        "uk": "Discord просить зачекати: забагато запитів",
        "ru": "Discord просит подождать: слишком много запросов",
    },
    "Discord returned error {code}": {
        "uk": "Discord відповів помилкою {code}",
        "ru": "Discord ответил ошибкой {code}",
    },
    "could not take the bot": {
        "uk": "не вдалося зайняти бота",
        "ru": "не удалось занять бота",
    },
    "someone": {
        "uk": "хтось",
        "ru": "кто-то",
    },
    "the host did not respond": {
        "uk": "хост не відповів",
        "ru": "хост не ответил",
    },
    "{value} KB": {
        "uk": "{value} КБ",
        "ru": "{value} КБ",
    },
    "{value:.1f} MB": {
        "uk": "{value:.1f} МБ",
        "ru": "{value:.1f} МБ",
    },
    "off": {
        "uk": "вимк.",
        "ru": "выкл.",
    },
    "track": {
        "uk": "трек",
        "ru": "трек",
    },
    "queue": {
        "uk": "черга",
        "ru": "очередь",
    },
    "💤 The queue has been empty for a while, the bot is leaving the voice channel.": {
        "uk": "💤 Черга давно порожня, бот виходить із голосового каналу.",
        "ru": "💤 Очередь давно пуста, бот выходит из голосового канала.",
    },
    "⚠️ Skipping **{value}**: {e}": {
        "uk": "⚠️ Пропускаю **{value}**: {e}",
        "ru": "⚠️ Пропускаю **{value}**: {e}",
    },
    "⚠️ Could not finish **{value}**: playback error.": {
        "uk": "⚠️ Не вдалося дограти **{value}**: помилка відтворення.",
        "ru": "⚠️ Не получилось доиграть **{value}**: ошибка воспроизведения.",
    },
    "⏳ YouTube delays the start of the track by {value} s (instead of ads).": {
        "uk": "⏳ YouTube затримує початок треку на {value} с (замість реклами).",
        "ru": "⏳ YouTube задерживает начало трека на {value} с (вместо рекламы).",
    },
    "👋 Nobody is left in the voice channel, the bot is leaving.": {
        "uk": "👋 У голосовому каналі нікого не лишилося, бот виходить.",
        "ru": "👋 В голосовом канале никого не осталось, бот выходит.",
    },
    "no connection to Discord. Check the internet.": {
        "uk": "немає зв'язку з Discord. Перевірте інтернет.",
        "ru": "нет связи с Discord. Проверьте интернет.",
    },
    "Reason: {text}": {
        "uk": "Причина: {text}",
        "ru": "Причина: {text}",
    },
    "Reason: {last_line}": {
        "uk": "Причина: {last_line}",
        "ru": "Причина: {last_line}",
    },
    "The bot did not stop in time, terminating it.": {
        "uk": "Бот не зупинився вчасно, завершую його примусово.",
        "ru": "Бот не остановился вовремя, завершаю его принудительно.",
    },
    "Internal error while starting the bot": {
        "uk": "Внутрішня помилка запуску бота",
        "ru": "Внутренняя ошибка запуска бота",
    },
    "YouTube asks to confirm the request is not from a bot. Restart the bot to update yt-dlp, and if that doesn't help, take the YouTube cookies from Firefox (“YouTube cookies” in the program).": {
        "uk": "YouTube просить підтвердити, що запит не від бота. Перезапустіть бота, щоб оновити yt-dlp, а якщо не допоможе, візьміть cookies YouTube з Firefox («Cookies YouTube» у програмі).",
        "ru": "YouTube просит подтвердить, что запрос не от бота. Перезапустите бота, чтобы обновить yt-dlp, а если не поможет, возьмите cookies YouTube из Firefox («Cookies YouTube» в программе).",
    },
    "18+ video: YouTube plays it only for a signed-in account. Take the YouTube cookies from Firefox (“YouTube cookies” in the program), then add it again.": {
        "uk": "Відео 18+: YouTube відтворює його лише для акаунта, у який виконано вхід. Візьміть cookies YouTube з Firefox («Cookies YouTube» у програмі) і додайте трек ще раз.",
        "ru": "Видео 18+: YouTube воспроизводит его только для аккаунта, в который выполнен вход. Возьмите cookies YouTube из Firefox («Cookies YouTube» в программе) и добавьте трек ещё раз.",
    },
    "This is a private video.": {
        "uk": "Це приватне відео.",
        "ru": "Это приватное видео.",
    },
    "This video is for channel members only.": {
        "uk": "Відео доступне лише спонсорам каналу.",
        "ru": "Видео доступно только спонсорам канала.",
    },
    "This video is not available in your country.": {
        "uk": "Відео недоступне у вашій країні.",
        "ru": "Видео недоступно в вашей стране.",
    },
    "The track is DRM-protected and can't be played.": {
        "uk": "Трек захищено DRM, його не відтворити.",
        "ru": "Трек защищён DRM, его не воспроизвести.",
    },
    "The premiere has not started yet.": {
        "uk": "Прем'єра ще не почалася.",
        "ru": "Премьера ещё не началась.",
    },
    "The stream has not started yet.": {
        "uk": "Трансляція ще не почалася.",
        "ru": "Трансляция ещё не началась.",
    },
    "This link is not supported.": {
        "uk": "Це посилання не підтримується.",
        "ru": "Эта ссылка не поддерживается.",
    },
    "The video is unavailable: it was deleted or made private.": {
        "uk": "Відео недоступне: його видалили або закрили доступ.",
        "ru": "Видео недоступно: его удалили или закрыли доступ.",
    },
    "There is nothing at this link.": {
        "uk": "За цим посиланням нічого немає.",
        "ru": "По этой ссылке ничего нет.",
    },
    "Could not get the track. See the bot logs for details.": {
        "uk": "Не вдалося отримати трек. Подробиці в логах бота.",
        "ru": "Не удалось получить трек. Подробности в логах бота.",
    },
    "This track has no audio.": {
        "uk": "У цього треку не знайшлося аудіодоріжки.",
        "ru": "У этого трека не нашлось аудиодорожки.",
    },
    "No tracks were found at this link.": {
        "uk": "За цим посиланням не знайшлося треків.",
        "ru": "По этой ссылке не нашлось треков.",
    },
    "Nothing found.": {
        "uk": "Нічого не знайшлося.",
        "ru": "Ничего не нашлось.",
    },
    "The link is a playlist or a channel, not a track.": {
        "uk": "За посиланням виявився плейлист або канал, а не трек.",
        "ru": "По ссылке оказался плейлист или канал, а не трек.",
    },
    "The source takes too long to respond, please try again.": {
        "uk": "Джерело надто довго не відповідає, спробуйте ще раз.",
        "ru": "Источник слишком долго не отвечает, попробуйте ещё раз.",
    },
    "The bot did not start: the token is not set or the .env file has an error.": {
        "uk": "Бот не запустився: токен не налаштовано або у файлі .env помилка.",
        "ru": "Бот не запустился: токен не настроен или в файле .env ошибка.",
    },
    "The bot did not start: Discord rejected the token.": {
        "uk": "Бот не запустився: Discord не прийняв токен.",
        "ru": "Бот не запустился: Discord не принял токен.",
    },
    "uv was not found, so yt-dlp can't be updated. Start the bot with MusicBot.exe.": {
        "uk": "Не знайшов uv і не можу оновити yt-dlp. Запускайте бота через MusicBot.exe.",
        "ru": "Не нашёл uv и не могу обновить yt-dlp. Запускайте бота через MusicBot.exe.",
    },
    "Checking for yt-dlp updates...": {
        "uk": "Перевіряю оновлення yt-dlp...",
        "ru": "Проверяю обновления yt-dlp...",
    },
    "Updated: %s.": {
        "uk": "Оновлено: %s.",
        "ru": "Обновлено: %s.",
    },
    "No updates.": {
        "uk": "Оновлень немає.",
        "ru": "Обновлений нет.",
    },
    "unknown error": {
        "uk": "невідома помилка",
        "ru": "неизвестная ошибка",
    },
    "Could not check for updates (no internet?): %s": {
        "uk": "Не вдалося перевірити оновлення (немає інтернету?): %s",
        "ru": "Не получилось проверить обновления (нет интернета?): %s",
    },
    "Starting the bot with the versions already installed.": {
        "uk": "Запускаю бота з тими версіями, що вже встановлені.",
        "ru": "Запускаю бота с теми версиями, что уже установлены.",
    },
    "Bot stopped.": {
        "uk": "Бота зупинено.",
        "ru": "Бот остановлен.",
    },
    "Starting the bot...": {
        "uk": "Запускаю бота...",
        "ru": "Запускаю бота...",
    },
    "Restarting the bot to update yt-dlp.": {
        "uk": "Перезапускаю бота, щоб оновити yt-dlp.",
        "ru": "Перезапускаю бота, чтобы обновить yt-dlp.",
    },
    "The bot exited with an error (code %s). Restarting in %d s.": {
        "uk": "Бот завершився з помилкою (код %s). Перезапуск через %d с.",
        "ru": "Бот завершился с ошибкой (код %s). Перезапуск через %d с.",
    },
    "Paste the token into the field first.": {
        "uk": "Спершу вставте токен у поле.",
        "ru": "Сначала вставьте токен в поле.",
    },
    "This looks like an Application ID, not a token. The token is on the Bot page, button Reset Token.": {
        "uk": "Це схоже на Application ID, а не на токен. Токен видається на вкладці Bot кнопкою Reset Token.",
        "ru": "Это похоже на Application ID, а не на токен. Токен выдаётся на вкладке Bot кнопкой Reset Token.",
    },
    "This looks like a Public Key, not a token. The token is on the Bot page, button Reset Token.": {
        "uk": "Це схоже на Public Key, а не на токен. Токен видається на вкладці Bot кнопкою Reset Token.",
        "ru": "Это похоже на Public Key, а не на токен. Токен выдаётся на вкладке Bot кнопкой Reset Token.",
    },
    "This looks like a Client Secret from the OAuth2 page. You need the token from the Bot page: button Reset Token.": {
        "uk": "Це схоже на Client Secret з вкладки OAuth2. Потрібен токен із вкладки Bot: кнопка Reset Token.",
        "ru": "Это похоже на Client Secret с вкладки OAuth2. Нужен токен с вкладки Bot: кнопка Reset Token.",
    },
    "This doesn't look like a bot token: it has three parts separated by dots. Copy it with the Copy button right after Reset Token.": {
        "uk": "Це не схоже на токен бота: він складається з трьох частин, розділених крапками. Скопіюйте його кнопкою Copy одразу після Reset Token.",
        "ru": "Это не похоже на токен бота: он состоит из трёх частей, разделённых точками. Скопируйте его кнопкой Copy сразу после Reset Token.",
    },
    "🔴 live": {
        "uk": "🔴 ефір",
        "ru": "🔴 эфир",
    },
    "⏸️ Paused": {
        "uk": "⏸️ На паузі",
        "ru": "⏸️ На паузе",
    },
    "🎶 Now playing": {
        "uk": "🎶 Зараз грає",
        "ru": "🎶 Сейчас играет",
    },
    "Duration": {
        "uk": "Тривалість",
        "ru": "Длительность",
    },
    "Author": {
        "uk": "Автор",
        "ru": "Автор",
    },
    "Requested by": {
        "uk": "Запит від",
        "ru": "Запрос от",
    },
    "In queue: {queue} · repeat: {label}": {
        "uk": "У черзі: {queue} · повтор: {label}",
        "ru": "В очереди: {queue} · повтор: {label}",
    },
    "**Now:** {current} `{current2}`\n": {
        "uk": "**Зараз:** {current} `{current2}`\n",
        "ru": "**Сейчас:** {current} `{current2}`\n",
    },
    "Nothing next. Add tracks with /play.": {
        "uk": "Далі нічого немає. Додайте треки через /play.",
        "ru": "Дальше ничего нет. Добавьте треки через /play.",
    },
    "📜 Queue": {
        "uk": "📜 Черга",
        "ru": "📜 Очередь",
    },
    "Page {page}/{pages} · tracks: {tracks} · total {total} · repeat: {label}": {
        "uk": "Сторінка {page}/{pages} · треків: {tracks} · усього {total} · повтор: {label}",
        "ru": "Страница {page}/{pages} · треков: {tracks} · всего {total} · повтор: {label}",
    },
    "Resume": {
        "uk": "Продовжити",
        "ru": "Продолжить",
    },
    "Pause": {
        "uk": "Пауза",
        "ru": "Пауза",
    },
    "You can control the music only from the same voice channel as the bot.": {
        "uk": "Керувати музикою можна, лише перебуваючи в одному голосовому каналі з ботом.",
        "ru": "Управлять музыкой можно, только находясь в одном голосовом канале с ботом.",
    },
    "Next": {
        "uk": "Далі",
        "ru": "Дальше",
    },
    "Stop": {
        "uk": "Стоп",
        "ru": "Стоп",
    },
    "⏹️ Music stopped, queue cleared. Requested by {mention}.": {
        "uk": "⏹️ Музику зупинено, чергу очищено. Запит від {mention}.",
        "ru": "⏹️ Музыка остановлена, очередь очищена. Запрос от {mention}.",
    },
    "The program hit an error:\n\n{kind}: {error}\n\nDetails were written to the file:\n{value}": {
        "uk": "У програмі сталася помилка:\n\n{kind}: {error}\n\nПодробиці записано у файл:\n{value}",
        "ru": "В программе произошла ошибка:\n\n{kind}: {error}\n\nПодробности записаны в файл:\n{value}",
    },
    "Start music": {
        "uk": "Увімкнути музику",
        "ru": "Включить музыку",
    },
    "Stop music": {
        "uk": "Вимкнути музику",
        "ru": "Выключить музыку",
    },
    "What's your name? Others will see it while the music plays through your computer.": {
        "uk": "Як вас звати? Це ім'я побачать інші, поки музика грає через ваш комп'ютер.",
        "ru": "Как вас зовут? Это имя увидят другие, пока музыка играет через ваш компьютер.",
    },
    "Take over the bot": {
        "uk": "Забрати бота собі",
        "ru": "Забрать бота себе",
    },
    "The music will stop there and start here": {
        "uk": "Музика вимкнеться там і ввімкнеться у вас",
        "ru": "Музыка выключится там и включится у вас",
    },
    "How to listen": {
        "uk": "Як слухати музику",
        "ru": "Как слушать музыку",
    },
    "1. If nobody is hosting the music yet, press “Start music”.": {
        "uk": "1. Якщо музику поки ніхто не хостить, натисніть «Увімкнути музику».",
        "ru": "1. Если музыку пока никто не хостит, нажмите «Включить музыку».",
    },
    "2. Join a voice channel on the server.": {
        "uk": "2. Зайдіть у голосовий канал на сервері.",
        "ru": "2. Зайдите в голосовой канал на сервере.",
    },
    "3. Type /play and a song name or link in the chat.": {
        "uk": "3. Напишіть у чаті /play і назву пісні або посилання.",
        "ru": "3. Напишите в чате /play и название песни или ссылку.",
    },
    "Other commands (/skip, /queue, /stop) show up when you type / in the chat.": {
        "uk": "Інші команди (/skip, /queue, /stop) з'являться, якщо набрати / у чаті.",
        "ru": "Другие команды (/skip, /queue, /stop) появятся, если набрать / в чате.",
    },
    "Change name": {
        "uk": "Змінити ім'я",
        "ru": "Изменить имя",
    },
    "Logs": {
        "uk": "Логи",
        "ru": "Логи",
    },
    "Quit": {
        "uk": "Вийти",
        "ru": "Выйти",
    },
    "Open Music Bot": {
        "uk": "Відкрити Music Bot",
        "ru": "Открыть Music Bot",
    },
    "Quit the program": {
        "uk": "Вийти з програми",
        "ru": "Выйти из программы",
    },
    "Others see you as: {name}": {
        "uk": "Інші бачать вас як: {name}",
        "ru": "Другие видят вас как: {name}",
    },
    "No name set: others will see “no name”.": {
        "uk": "Ім'я не вказано: інші побачать «без імені».",
        "ru": "Имя не указано: другие увидят «без имени».",
    },
    "The new name will show the next time the music is started.": {
        "uk": "Нове ім'я з'явиться, коли музику ввімкнуть наступного разу.",
        "ru": "Новое имя появится, когда музыку включат в следующий раз.",
    },
    "Error in the settings": {
        "uk": "Помилка в налаштуваннях",
        "ru": "Ошибка в настройках",
    },
    "Ask the person who gave you the program to send MusicBot.exe again.": {
        "uk": "Попросіть того, хто дав вам програму, надіслати MusicBot.exe ще раз.",
        "ru": "Попросите того, кто дал вам программу, прислать MusicBot.exe заново.",
    },
    "No bot token": {
        "uk": "Немає токена бота",
        "ru": "Нет токена бота",
    },
    "Music is off": {
        "uk": "Музику вимкнено",
        "ru": "Музыка выключена",
    },
    "Music is playing on {host}'s computer": {
        "uk": "Музика грає в {host}",
        "ru": "Музыка играет у {host}",
    },
    "You can join the voice channel and type /play right away.": {
        "uk": "Можна одразу заходити в голосовий канал і писати /play.",
        "ru": "Можно сразу заходить в голосовой канал и писать /play.",
    },
    "OK": {
        "uk": "OK",
        "ru": "OK",
    },
    "Starting the music…": {
        "uk": "Вмикаю музику…",
        "ru": "Включаю музыку…",
    },
    "Checking for updates.": {
        "uk": "Перевіряю оновлення.",
        "ru": "Проверяю обновления.",
    },
    "Connecting to Discord.": {
        "uk": "Підключаюся до Discord.",
        "ru": "Подключаюсь к Discord.",
    },
    "Failure, will retry soon": {
        "uk": "Збій, скоро спробую знову",
        "ru": "Сбой, скоро попробую снова",
    },
    "{value} Next attempt in {seconds} s.": {
        "uk": "{value} Наступна спроба через {seconds} с.",
        "ru": "{value} Следующая попытка через {seconds} с.",
    },
    "Stopping the music…": {
        "uk": "Вимикаю музику…",
        "ru": "Выключаю музыку…",
    },
    "Stopping…": {
        "uk": "Зупиняється…",
        "ru": "Останавливается…",
    },
    "Join a voice channel and type /play and a song name in the chat.": {
        "uk": "Зайдіть у голосовий канал і напишіть у чаті /play і назву пісні.",
        "ru": "Зайдите в голосовой канал и напишите в чате /play и название песни.",
    },
    "The bot has not been added to any server yet. Ask the person who gave you the program to invite it.": {
        "uk": "Бота ще не додано на жоден сервер. Попросіть того, хто дав вам програму, запросити його.",
        "ru": "Бот ещё не добавлен ни на один сервер. Попросите того, кто дал вам программу, пригласить его.",
    },
    "Music is running through your computer": {
        "uk": "Музика працює через ваш комп'ютер",
        "ru": "Музыка работает через ваш компьютер",
    },
    "{APP_NAME}: music is on": {
        "uk": "{APP_NAME}: музика працює",
        "ru": "{APP_NAME}: музыка работает",
    },
    "{handover_to} took over the bot": {
        "uk": "Бота забрав(ла) {handover_to}",
        "ru": "Бота забрал(а) {handover_to}",
    },
    "The music now plays through that person's computer.": {
        "uk": "Тепер музика грає через комп'ютер цієї людини.",
        "ru": "Теперь музыка играет через компьютер этого человека.",
    },
    "Discord rejected the bot token": {
        "uk": "Discord не прийняв токен бота",
        "ru": "Discord не принял токен бота",
    },
    "Ask the person who gave you the program to send a new MusicBot.exe.": {
        "uk": "Попросіть того, хто дав вам програму, надіслати новий MusicBot.exe.",
        "ru": "Попросите того, кто дал вам программу, прислать новый MusicBot.exe.",
    },
    "Music is already on": {
        "uk": "Музика вже ввімкнена",
        "ru": "Музыка уже включена",
    },
    "It is running in another window.": {
        "uk": "Вона працює в іншому вікні.",
        "ru": "Она работает в другом окне.",
    },
    "Music stopped because of an error": {
        "uk": "Музика вимкнулася через помилку",
        "ru": "Музыка выключилась из-за ошибки",
    },
    "See the logs.": {
        "uk": "Дивіться логи.",
        "ru": "Смотрите логи.",
    },
    "Checking whether someone else has started it.": {
        "uk": "Перевіряю, чи не ввімкнув її хтось інший.",
        "ru": "Проверяю, не включил ли её кто-то ещё.",
    },
    "Checking…": {
        "uk": "Перевіряю…",
        "ru": "Проверяю…",
    },
    "Asking {value} to hand over the bot…": {
        "uk": "Прошу {value} віддати бота…",
        "ru": "Прошу {value} отдать бота…",
    },
    "The music will stop there and start here. This usually takes up to half a minute.": {
        "uk": "Музика вимкнеться там і ввімкнеться у вас. Зазвичай це займає до пів хвилини.",
        "ru": "Музыка выключится там и включится у вас. Обычно это занимает до половины минуты.",
    },
    "Waiting…": {
        "uk": "Чекаємо…",
        "ru": "Ждём…",
    },
    "someone else": {
        "uk": "хтось інший",
        "ru": "кто-то другой",
    },
    "No need to start it a second time: join the voice channel and type /play. If you want the music to run through your computer, take over the bot.": {
        "uk": "Вмикати її вдруге не потрібно: заходьте в голосовий канал і пишіть /play. Якщо хочете, щоб музика йшла через ваш комп'ютер, заберіть бота собі.",
        "ru": "Включать её второй раз не нужно: заходите в голосовой канал и пишите /play. Если хотите, чтобы музыка шла через ваш компьютер, заберите бота себе.",
    },
    "Music is playing. Stop it and close the program?": {
        "uk": "Музика грає. Вимкнути її та закрити програму?",
        "ru": "Музыка играет. Выключить её и закрыть программу?",
    },
    "The music keeps playing. The Music Bot icon is next to the clock. To stop the music and close the program, choose “Quit the program”.": {
        "uk": "Музика продовжує грати. Значок Music Bot є поруч із годинником. Щоб вимкнути музику й закрити програму, виберіть «Вийти з програми».",
        "ru": "Музыка продолжает играть. Значок Music Bot находится рядом с часами. Чтобы выключить музыку и закрыть программу, выберите «Выйти из программы».",
    },
    "The program will close by itself.": {
        "uk": "Програма закриється сама.",
        "ru": "Программа закроется сама.",
    },
    "Checking whether someone else hosts the bot…": {
        "uk": "Дізнаюся, чи хостить бота хтось інший…",
        "ru": "Узнаю, хостит ли бота кто-то ещё…",
    },
    "This computer hosts the bot.": {
        "uk": "Бота хостить цей комп'ютер.",
        "ru": "Бота хостит этот компьютер.",
    },
    "The bot is hosted by {value} now.": {
        "uk": "Зараз бота хостить {value}.",
        "ru": "Сейчас бота хостит {value}.",
    },
    "Nobody is hosting the bot right now.": {
        "uk": "Зараз бота ніхто не хостить.",
        "ru": "Сейчас бота никто не хостит.",
    },
    "Could not find out whether someone else hosts the bot: {detail}.": {
        "uk": "Не вдалося дізнатися, чи хостить бота хтось інший: {detail}.",
        "ru": "Не удалось узнать, хостит ли бота кто-то ещё: {detail}.",
    },
    "internal error: {error}": {
        "uk": "внутрішня помилка: {error}",
        "ru": "внутренняя ошибка: {error}",
    },
    "Start bot": {
        "uk": "Запустити бота",
        "ru": "Запустить бота",
    },
    "Ask whoever hosts the bot now to hand it over to you": {
        "uk": "Попросити того, хто зараз хостить бота, віддати його вам",
        "ru": "Попросить того, кто сейчас хостит бота, отдать его вам",
    },
    "How to use": {
        "uk": "Як користуватися",
        "ru": "Как пользоваться",
    },
    "1. Invite the bot to your Discord server.": {
        "uk": "1. Запросіть бота на свій сервер Discord.",
        "ru": "1. Пригласите бота на свой сервер Discord.",
    },
    "2. Join a voice channel and type /play and a track name or link in the chat.": {
        "uk": "2. Зайдіть у голосовий канал і напишіть у чаті /play і назву треку або посилання.",
        "ru": "2. Зайдите в голосовой канал и напишите в чате /play и название трека или ссылку.",
    },
    "Invite to server": {
        "uk": "Запросити на сервер",
        "ru": "Пригласить на сервер",
    },
    "Copy invite link": {
        "uk": "Скопіювати посилання-запрошення",
        "ru": "Скопировать ссылку-приглашение",
    },
    "Events": {
        "uk": "Події",
        "ru": "События",
    },
    "What happens with the bot will show up here.": {
        "uk": "Тут з'явиться, що відбувається з ботом.",
        "ru": "Здесь появится, что происходит с ботом.",
    },
    "Open logs folder": {
        "uk": "Відкрити папку з логами",
        "ru": "Открыть папку с логами",
    },
    "From {minimum} to {maximum}": {
        "uk": "Від {minimum} до {maximum}",
        "ru": "От {minimum} до {maximum}",
    },
    "Bot token": {
        "uk": "Токен бота",
        "ru": "Токен бота",
    },
    "The token is the bot's password. Discord gives it for free, it takes a couple of minutes.": {
        "uk": "Токен — це пароль бота. Його безкоштовно видає Discord, це займає кілька хвилин.",
        "ru": "Токен — это пароль бота. Его бесплатно выдаёт Discord, это занимает пару минут.",
    },
    "1. Open the Discord developer site and sign in to your account.": {
        "uk": "1. Відкрийте сайт Discord для розробників і увійдіть у свій акаунт.",
        "ru": "1. Откройте сайт Discord для разработчиков и войдите в свой аккаунт.",
    },
    "2. Press New Application, enter the bot name and press Create.": {
        "uk": "2. Натисніть New Application, введіть ім'я бота й натисніть Create.",
        "ru": "2. Нажмите New Application, введите имя бота и нажмите Create.",
    },
    "3. Open the Bot page on the left, press Reset Token, then Copy.": {
        "uk": "3. Ліворуч відкрийте вкладку Bot, натисніть Reset Token, потім Copy.",
        "ru": "3. Слева откройте вкладку Bot, нажмите Reset Token, затем Copy.",
    },
    "4. Paste the token into the field below and press “Check and save”.": {
        "uk": "4. Вставте токен у поле нижче й натисніть «Перевірити та зберегти».",
        "ru": "4. Вставьте токен в поле ниже и нажмите «Проверить и сохранить».",
    },
    "Open the Discord developer site": {
        "uk": "Відкрити сайт Discord для розробників",
        "ru": "Открыть сайт Discord для разработчиков",
    },
    "Paste the token here": {
        "uk": "Вставте токен сюди",
        "ru": "Вставьте токен сюда",
    },
    "Paste": {
        "uk": "Вставити",
        "ru": "Вставить",
    },
    "Paste the token from the clipboard": {
        "uk": "Вставити токен із буфера обміну",
        "ru": "Вставить токен из буфера обмена",
    },
    "Show": {
        "uk": "Показати",
        "ru": "Показать",
    },
    "Check and save": {
        "uk": "Перевірити та зберегти",
        "ru": "Проверить и сохранить",
    },
    "Bot behavior": {
        "uk": "Поведінка бота",
        "ru": "Поведение бота",
    },
    "Your name that others see while the bot runs on your computer:": {
        "uk": "Ваше ім'я, яке бачать інші, поки бот працює у вас:",
        "ru": "Ваше имя, которое видят другие, пока бот работает у вас:",
    },
    "e.g. Anna": {
        "uk": "наприклад, Аня",
        "ru": "например, Аня",
    },
    "Leave the channel when the queue is empty after": {
        "uk": "Виходити з каналу, коли черга порожня, через",
        "ru": "Выходить из канала, когда очередь пуста, через",
    },
    "min": {
        "uk": "хв",
        "ru": "мин",
    },
    "Leave when nobody is in the channel after": {
        "uk": "Виходити, коли в каналі нікого немає, через",
        "ru": "Выходить, когда в канале никого нет, через",
    },
    "sec": {
        "uk": "с",
        "ru": "сек",
    },
    "Start the bot as soon as the program opens": {
        "uk": "Запускати бота одразу після відкриття програми",
        "ru": "Запускать бота сразу при открытии программы",
    },
    "Not selected": {
        "uk": "Не вибрано",
        "ru": "Не выбран",
    },
    "Choose…": {
        "uk": "Вибрати…",
        "ru": "Выбрать…",
    },
    "Save": {
        "uk": "Зберегти",
        "ru": "Сохранить",
    },
    "Hide": {
        "uk": "Сховати",
        "ru": "Скрыть",
    },
    "Check that everything works": {
        "uk": "Перевірити, що все працює",
        "ru": "Проверить, что всё работает",
    },
    "The program checks the token and everything needed for music, then really finds a track on YouTube and reads its audio. This takes about half a minute.": {
        "uk": "Програма перевірить токен і все, що потрібно для музики, а потім по-справжньому знайде трек на YouTube і прочитає його звук. Це займає близько пів хвилини.",
        "ru": "Программа проверит токен и всё, что нужно для музыки, а потом по-настоящему найдёт трек на YouTube и прочитает его звук. Это занимает около полминуты.",
    },
    "Move the bot to another computer": {
        "uk": "Перенести бота на інший комп'ютер",
        "ru": "Перенести бота на другой компьютер",
    },
    "1. Create an archive with the button below and move it to the other computer.": {
        "uk": "1. Створіть архів кнопкою нижче й перенесіть його на інший комп'ютер.",
        "ru": "1. Создайте архив кнопкой ниже и перенесите его на другой компьютер.",
    },
    "2. Unpack the archive there into any folder.": {
        "uk": "2. Розпакуйте там архів у будь-яку папку.",
        "ru": "2. Распакуйте архив там в любую папку.",
    },
    "3. Run MusicBot.exe. It downloads everything it needs by itself, only the internet is required.": {
        "uk": "3. Запустіть MusicBot.exe. Усе потрібне він завантажить сам, знадобиться лише інтернет.",
        "ru": "3. Запустите MusicBot.exe. Всё нужное он скачает сам, понадобится только интернет.",
    },
    "Put the token into the archive so you don't have to enter it again": {
        "uk": "Покласти токен в архів, щоб не вводити його знову",
        "ru": "Положить в архив токен, чтобы не вводить его заново",
    },
    "Don't show the archive with the token to anyone. And don't run the bot on two computers at once: it will answer every command twice.": {
        "uk": "Архів із токеном нікому не показуйте. І не запускайте бота на двох комп'ютерах одразу: він відповідатиме на кожну команду двічі.",
        "ru": "Архив с токеном никому не показывайте. И не запускайте бота на двух компьютерах сразу: он будет отвечать на каждую команду дважды.",
    },
    "Create archive…": {
        "uk": "Створити архів…",
        "ru": "Создать архив…",
    },
    "Show archive in folder": {
        "uk": "Показати архів у папці",
        "ru": "Показать архив в папке",
    },
    "Desktop shortcut": {
        "uk": "Ярлик на робочому столі",
        "ru": "Ярлык на рабочем столе",
    },
    "To start Music Bot from the desktop with one click.": {
        "uk": "Щоб запускати Music Bot із робочого стола одним клацанням.",
        "ru": "Чтобы запускать Music Bot с рабочего стола одним щелчком.",
    },
    "Create shortcut": {
        "uk": "Створити ярлик",
        "ru": "Создать ярлык",
    },
    "Where to download the code from": {
        "uk": "Звідки завантажувати код",
        "ru": "Откуда скачивать код",
    },
    "owner/name, for example user/music-bot": {
        "uk": "власник/назва, наприклад user/music-bot",
        "ru": "владелец/название, например user/music-bot",
    },
    "GitHub repository": {
        "uk": "Репозиторій GitHub",
        "ru": "Репозиторий GitHub",
    },
    "Branch": {
        "uk": "Гілка",
        "ru": "Ветка",
    },
    "The repository must be public, with pyproject.toml in its root. These settings are stored only in the .env file on this computer.": {
        "uk": "Репозиторій має бути публічним, а pyproject.toml має лежати в його корені. Ці налаштування зберігаються лише у файлі .env на цьому комп'ютері.",
        "ru": "Репозиторий должен быть публичным, а pyproject.toml должен лежать в его корне. Эти настройки хранятся только в файле .env на этом компьютере.",
    },
    "This file contains the bot token. Give it only to people you trust and don't post it online, including on GitHub.": {
        "uk": "У цьому файлі лежить токен бота. Передавайте його лише тим, кому довіряєте, і не викладайте в інтернет, зокрема на GitHub.",
        "ru": "В этом файле лежит токен бота. Передавайте его только тем, кому доверяете, и не выкладывайте в интернет, в том числе на GitHub.",
    },
    "Show in folder": {
        "uk": "Показати в папці",
        "ru": "Показать в папке",
    },
    "The file will be saved here: {path}": {
        "uk": "Файл буде збережено сюди: {path}",
        "ru": "Файл сохранится сюда: {path}",
    },
    "{name} is taking over the bot: stopping it here.": {
        "uk": "{name} забирає бота собі: зупиняю його тут.",
        "ru": "{name} забирает бота себе: останавливаю его здесь.",
    },
    "The bot is hosted by {host} now": {
        "uk": "Бота зараз хостить {host}",
        "ru": "Бота сейчас хостит {host}",
    },
    "Two copies of the bot would answer every command twice, so it is not started here. You can take over the bot: then it stops there.": {
        "uk": "Два екземпляри бота відповідали б на кожну команду двічі, тому тут він не запущений. Можна забрати бота собі: тоді він зупиниться там.",
        "ru": "Два экземпляра бота отвечали бы на каждую команду дважды, поэтому здесь он не запущен. Можно забрать бота себе: тогда он остановится там.",
    },
    "The bot is not started: {host} did not hand it over ({detail}).": {
        "uk": "Бот не запущений: {host} не віддав його ({detail}).",
        "ru": "Бот не запущен: {host} не отдал его ({detail}).",
    },
    "Could not check whether someone else hosts the bot ({detail}). Starting anyway.": {
        "uk": "Не вдалося перевірити, чи хостить бота хтось інший ({detail}). Запускаю все одно.",
        "ru": "Не удалось проверить, хостит ли бота кто-то ещё ({detail}). Запускаю всё равно.",
    },
    "The bot is starting…": {
        "uk": "Бот запускається…",
        "ru": "Бот запускается…",
    },
    "Stop bot": {
        "uk": "Зупинити бота",
        "ru": "Остановить бота",
    },
    "This usually takes up to half a minute.": {
        "uk": "Зазвичай це займає до пів хвилини.",
        "ru": "Обычно это занимает до половины минуты.",
    },
    "Fix the .env file in the program folder:\n{config_error}": {
        "uk": "Виправте файл .env у папці програми:\n{config_error}",
        "ru": "Исправьте файл .env в папке программы:\n{config_error}",
    },
    "Token needed": {
        "uk": "Потрібен токен",
        "ru": "Нужен токен",
    },
    "Open Settings and enter the bot token.": {
        "uk": "Відкрийте «Налаштування» і введіть токен бота.",
        "ru": "Откройте «Настройки» и введите токен бота.",
    },
    "Bot stopped": {
        "uk": "Бота зупинено",
        "ru": "Бот остановлен",
    },
    "Press “Start bot”.": {
        "uk": "Натисніть «Запустити бота».",
        "ru": "Нажмите «Запустить бота».",
    },
    "Failure, restarting soon": {
        "uk": "Збій, скоро перезапуск",
        "ru": "Сбой, скоро перезапуск",
    },
    "The bot stopped because of an error. Next attempt in {seconds} s. See the Log page for what happened.": {
        "uk": "Бот зупинився через помилку. Наступна спроба через {seconds} с. Що сталося, видно на сторінці «Журнал».",
        "ru": "Бот остановился из-за ошибки. Следующая попытка через {seconds} с. Что случилось, видно на странице «Журнал».",
    },
    "The bot is stopping…": {
        "uk": "Бот зупиняється…",
        "ru": "Бот останавливается…",
    },
    "Online as “{bot_name}”. Servers: {guilds}.": {
        "uk": "У мережі як «{bot_name}». Серверів: {guilds}.",
        "ru": "В сети как «{bot_name}». Серверов: {guilds}.",
    },
    " The bot has not been added to any server yet: invite it.": {
        "uk": " Бота ще не додано на жоден сервер: запросіть його.",
        "ru": " Бот ещё не добавлен ни на один сервер: пригласите его.",
    },
    "The bot is running": {
        "uk": "Бот працює",
        "ru": "Бот работает",
    },
    "The bot is online as “{bot_name}”. Servers: {guilds}.": {
        "uk": "Бот у мережі як «{bot_name}». Серверів: {guilds}.",
        "ru": "Бот в сети как «{bot_name}». Серверов: {guilds}.",
    },
    "{APP_NAME}: the bot is running": {
        "uk": "{APP_NAME}: бот працює",
        "ru": "{APP_NAME}: бот работает",
    },
    "The music now plays at that person's. You can start it here again with “Start bot”.": {
        "uk": "Тепер музика грає в цієї людини. Запустити тут знову можна кнопкою «Запустити бота».",
        "ru": "Теперь музыка играет у этого человека. Запустить здесь снова можно кнопкой «Запустить бота».",
    },
    "Open Settings, get a new token and save it.": {
        "uk": "Відкрийте «Налаштування», отримайте новий токен і збережіть його.",
        "ru": "Откройте «Настройки», получите новый токен и сохраните его.",
    },
    "The bot is already running": {
        "uk": "Бот уже запущено",
        "ru": "Бот уже запущен",
    },
    "It runs in another window or program.": {
        "uk": "Він працює в іншому вікні або в іншій програмі.",
        "ru": "Он работает в другом окне или в другой программе.",
    },
    "The bot stopped because of an error": {
        "uk": "Бота зупинено через помилку",
        "ru": "Бот остановлен из-за ошибки",
    },
    "See the Log page for what happened.": {
        "uk": "Що сталося, видно на сторінці «Журнал».",
        "ru": "Что случилось, видно на странице «Журнал».",
    },
    "Checking whether someone else hosts the bot.": {
        "uk": "Перевіряю, чи не хостить бота хтось інший.",
        "ru": "Проверяю, не хостит ли бота кто-то ещё.",
    },
    "The bot can't be identified from this token. Enter the token again.": {
        "uk": "За цим токеном не вдається визначити бота. Введіть токен знову.",
        "ru": "По этому токену не удаётся определить бота. Введите токен заново.",
    },
    "The link is open in the browser. Choose your server and press “Authorize”.": {
        "uk": "Посилання відкрито в браузері. Виберіть свій сервер і натисніть «Авторизувати».",
        "ru": "Ссылка открыта в браузере. Выберите свой сервер и нажмите «Авторизовать».",
    },
    "Link copied.": {
        "uk": "Посилання скопійовано.",
        "ru": "Ссылка скопирована.",
    },
    "Checking the token…": {
        "uk": "Перевіряю токен…",
        "ru": "Проверяю токен…",
    },
    "Discord rejected this token. Maybe it was not copied completely or was already reset. Press Reset Token again and paste the new token.": {
        "uk": "Discord не прийняв цей токен. Можливо, його скопійовано не повністю або вже скинуто. Натисніть Reset Token ще раз і вставте новий токен.",
        "ru": "Discord не принял этот токен. Возможно, он скопирован не целиком или уже сброшен. Нажмите Reset Token ещё раз и вставьте новый токен.",
    },
    "Could not reach Discord to check the token ({detail}).\n\nSave the token without checking?": {
        "uk": "Не вдалося зв'язатися з Discord, щоб перевірити токен ({detail}).\n\nЗберегти токен без перевірки?",
        "ru": "Не получилось связаться с Discord, чтобы проверить токен ({detail}).\n\nСохранить токен без проверки?",
    },
    "The token was not saved.": {
        "uk": "Токен не збережено.",
        "ru": "Токен не сохранён.",
    },
    " The bot is called “{bot_name}”.": {
        "uk": " Бот називається «{bot_name}».",
        "ru": " Бот называется «{bot_name}».",
    },
    "The token is valid and saved.": {
        "uk": "Токен підійшов і збережений.",
        "ru": "Токен подошёл и сохранён.",
    },
    "Token saved.": {
        "uk": "Токен збережено.",
        "ru": "Токен сохранён.",
    },
    "{name} It takes effect after the bot restarts.": {
        "uk": "{name} Він почне діяти після перезапуску бота.",
        "ru": "{name} Он начнёт действовать после перезапуска бота.",
    },
    "{name} Now open the Bot page and invite it to a server.": {
        "uk": "{name} Тепер відкрийте сторінку Bot і запросіть його на сервер.",
        "ru": "{name} Теперь откройте страницу Bot и пригласите его на сервер.",
    },
    "YouTube cookies file": {
        "uk": "Файл cookies YouTube",
        "ru": "Файл cookies YouTube",
    },
    "Text files (*.txt);;All files (*)": {
        "uk": "Текстові файли (*.txt);;Усі файли (*)",
        "ru": "Текстовые файлы (*.txt);;Все файлы (*)",
    },
    "Cookies file not found. Choose it again.": {
        "uk": "Файл cookies не знайдено. Виберіть його знову.",
        "ru": "Файл cookies не найден. Выберите его заново.",
    },
    "Could not save: {config_error}": {
        "uk": "Не вдалося зберегти: {config_error}",
        "ru": "Не удалось сохранить: {config_error}",
    },
    "Saved. The changes apply after the bot restarts.": {
        "uk": "Збережено. Зміни застосуються після перезапуску бота.",
        "ru": "Сохранено. Изменения применятся после перезапуска бота.",
    },
    "Saved.": {
        "uk": "Збережено.",
        "ru": "Сохранено.",
    },
    "Fix the error in the .env file first.": {
        "uk": "Спершу виправте помилку у файлі .env.",
        "ru": "Сначала исправьте ошибку в файле .env.",
    },
    "The check failed: {error}": {
        "uk": "Перевірка зірвалася: {error}",
        "ru": "Проверка сорвалась: {error}",
    },
    "Where to save the archive": {
        "uk": "Куди зберегти архів",
        "ru": "Куда сохранить архив",
    },
    "ZIP archive (*.zip)": {
        "uk": "ZIP-архів (*.zip)",
        "ru": "ZIP-архив (*.zip)",
    },
    "Creating the archive…": {
        "uk": "Збираю архів…",
        "ru": "Собираю архив…",
    },
    "The archive has no token: you will need to enter it on the new computer.": {
        "uk": "Токена в архіві немає: на новому комп'ютері його треба буде ввести.",
        "ru": "Токена в архиве нет: на новом компьютере его нужно будет ввести.",
    },
    "Archive ready: {path} ({size}). {note}": {
        "uk": "Архів готовий: {path} ({size}). {note}",
        "ru": "Архив готов: {path} ({size}). {note}",
    },
    "Could not create the archive: {error}": {
        "uk": "Не вдалося створити архів: {error}",
        "ru": "Не удалось создать архив: {error}",
    },
    "Bot token is entered": {
        "uk": "Токен бота введено",
        "ru": "Токен бота введён",
    },
    "No token: enter it on the Settings page": {
        "uk": "Немає токена: введіть його на сторінці «Налаштування»",
        "ru": "Нет токена: введите его на странице «Настройки»",
    },
    "MusicBot.exe is in the program folder": {
        "uk": "MusicBot.exe лежить у папці програми",
        "ru": "MusicBot.exe лежит в папке программы",
    },
    "No MusicBot.exe in the program folder: build it with powershell -ExecutionPolicy Bypass -File launcher\\build.ps1": {
        "uk": "Немає MusicBot.exe у папці програми: зберіть його командою powershell -ExecutionPolicy Bypass -File launcher\\build.ps1",
        "ru": "Нет MusicBot.exe в папке программы: соберите его командой powershell -ExecutionPolicy Bypass -File launcher\\build.ps1",
    },
    "Enter the token on the Settings page first.": {
        "uk": "Спершу введіть токен на сторінці «Налаштування».",
        "ru": "Сначала введите токен на странице «Настройки».",
    },
    "There is no MusicBot.exe in the program folder. Build it with: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1": {
        "uk": "У папці програми немає MusicBot.exe. Зберіть його командою: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1",
        "ru": "В папке программы нет MusicBot.exe. Соберите его командой: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1",
    },
    "Checking the repository and building the file…": {
        "uk": "Перевіряю репозиторій і збираю файл…",
        "ru": "Проверяю репозиторий и собираю файл…",
    },
    "File built: {path}. But there is a problem: {warning}": {
        "uk": "Файл зібрано: {path}. Але є проблема: {warning}",
        "ru": "Файл собран: {path}. Но есть проблема: {warning}",
    },
    "Could not build the file: {error}": {
        "uk": "Не вдалося зібрати файл: {error}",
        "ru": "Не получилось собрать файл: {error}",
    },
    "Could not create the shortcut: {error}": {
        "uk": "Не вдалося створити ярлик: {error}",
        "ru": "Не удалось создать ярлык: {error}",
    },
    "Shortcut created: {link}": {
        "uk": "Ярлик створено: {link}",
        "ru": "Ярлык создан: {link}",
    },
    "Create a Music Bot shortcut on the desktop?": {
        "uk": "Створити ярлик Music Bot на робочому столі?",
        "ru": "Создать ярлык Music Bot на рабочем столе?",
    },
    "The bot is running. Stop it and close the program?": {
        "uk": "Бот працює. Зупинити його та закрити програму?",
        "ru": "Бот работает. Остановить его и закрыть программу?",
    },
    "The bot keeps running. The Music Bot icon is next to the clock. To stop the bot and close the program, choose “Quit the program”.": {
        "uk": "Бот продовжує працювати. Значок Music Bot є поруч із годинником. Щоб зупинити бота й закрити програму, виберіть «Вийти з програми».",
        "ru": "Бот продолжает работать. Значок Music Bot находится рядом с часами. Чтобы остановить бота и закрыть программу, выберите «Выйти из программы».",
    },
    "The bot stopped because of an error.": {
        "uk": "Бот зупинився через помилку.",
        "ru": "Бот остановился из-за ошибки.",
    },
    "the host": {
        "uk": "хоста",
        "ru": "хоста",
    },
    "({listeners} here)": {
        "uk": "({listeners} тут)",
        "ru": "({listeners} здесь)",
    },
    "Add to queue": {
        "uk": "Додати в чергу",
        "ru": "Добавить в очередь",
    },
    "Added to the queue at position {position}: {title}": {
        "uk": "Додано в чергу на позицію {position}: {title}",
        "ru": "Добавлено в очередь на позицию {position}: {title}",
    },
    "Back to: {title}": {
        "uk": "Повертаю: {title}",
        "ru": "Возвращаю: {title}",
    },
    "Could not reach the bot: {error}": {
        "uk": "Не вдалося звернутися до бота: {error}",
        "ru": "Не получилось обратиться к боту: {error}",
    },
    "Link to a track or playlist, or a song name": {
        "uk": "Посилання на трек чи плейлист або назва пісні",
        "ru": "Ссылка на трек или плейлист или название песни",
    },
    "Looking for it…": {
        "uk": "Шукаю…",
        "ru": "Ищу…",
    },
    "No voice channels the bot can join": {
        "uk": "Немає голосових каналів, куди бот може зайти",
        "ru": "Нет голосовых каналов, куда бот может зайти",
    },
    "Nothing is playing. The bot is in {channel}.": {
        "uk": "Нічого не грає. Бот у каналі {channel}.",
        "ru": "Ничего не играет. Бот в канале {channel}.",
    },
    "Nothing is playing.": {
        "uk": "Нічого не грає.",
        "ru": "Ничего не играет.",
    },
    "Now playing: {title}": {
        "uk": "Зараз грає: {title}",
        "ru": "Сейчас играет: {title}",
    },
    "Paste a link or type a song name.": {
        "uk": "Вставте посилання або введіть назву пісні.",
        "ru": "Вставьте ссылку или введите название песни.",
    },
    "Paused.": {
        "uk": "На паузі.",
        "ru": "На паузе.",
    },
    "Paused: {title}": {
        "uk": "На паузі: {title}",
        "ru": "На паузе: {title}",
    },
    "Pick a voice channel for the bot.": {
        "uk": "Виберіть голосовий канал для бота.",
        "ru": "Выберите голосовой канал для бота.",
    },
    "Play now": {
        "uk": "Грати зараз",
        "ru": "Играть сейчас",
    },
    "Play the previous track again": {
        "uk": "Увімкнути попередній трек ще раз",
        "ru": "Включить предыдущий трек ещё раз",
    },
    "Playback": {
        "uk": "Відтворення",
        "ru": "Воспроизведение",
    },
    "Playing again.": {
        "uk": "Знову грає.",
        "ru": "Снова играет.",
    },
    "Playing the playlist, tracks: {added}": {
        "uk": "Вмикаю плейлист, треків: {added}",
        "ru": "Включаю плейлист, треков: {added}",
    },
    "Playing: {title}": {
        "uk": "Грає: {title}",
        "ru": "Играет: {title}",
    },
    "Previous": {
        "uk": "Попередній",
        "ru": "Предыдущий",
    },
    "Sending…": {
        "uk": "Надсилаю…",
        "ru": "Отправляю…",
    },
    "Skipped: {title}": {
        "uk": "Пропущено: {title}",
        "ru": "Пропущено: {title}",
    },
    "Start the bot to use this.": {
        "uk": "Запустіть бота, щоб цим користуватися.",
        "ru": "Запустите бота, чтобы этим пользоваться.",
    },
    "Start the music to use this.": {
        "uk": "Увімкніть музику, щоб цим користуватися.",
        "ru": "Включите музыку, чтобы этим пользоваться.",
    },
    "The bot did not answer. Try again.": {
        "uk": "Бот не відповів. Спробуйте ще раз.",
        "ru": "Бот не ответил. Попробуйте ещё раз.",
    },
    "The bot is not in a voice channel.": {
        "uk": "Бот не в голосовому каналі.",
        "ru": "Бот не в голосовом канале.",
    },
    "There is no previous track yet.": {
        "uk": "Попереднього треку ще немає.",
        "ru": "Предыдущего трека пока нет.",
    },
    "This works on the computer that plays the music. From here, use /play in Discord.": {
        "uk": "Це працює на комп'ютері, через який грає музика. Звідси користуйтеся /play у Discord.",
        "ru": "Это работает на компьютере, через который играет музыка. Отсюда пользуйтесь /play в Discord.",
    },
    "Tracks added from the playlist: {added}": {
        "uk": "Додано треків із плейлиста: {added}",
        "ru": "Добавлено треков из плейлиста: {added}",
    },
    "Voice channel:": {
        "uk": "Голосовий канал:",
        "ru": "Голосовой канал:",
    },
    "Waiting for the bot to come online…": {
        "uk": "Чекаю, поки бот підключиться…",
        "ru": "Жду, пока бот подключится…",
    },
    "the app on the hosting computer": {
        "uk": "застосунок на комп'ютері хоста",
        "ru": "приложение на компьютере хоста",
    },
    "{host} (from the app)": {
        "uk": "{host} (із застосунку)",
        "ru": "{host} (из приложения)",
    },
    "⏮️ Back to **{value}**": {
        "uk": "⏮️ Повертаю **{value}**",
        "ru": "⏮️ Возвращаю **{value}**",
    },
    "Add": {
        "uk": "Додати",
        "ru": "Добавить",
    },
    "And {count} more.": {
        "uk": "І ще {count}.",
        "ru": "И ещё {count}.",
    },
    "Click or drag to jump in the track": {
        "uk": "Клацніть або потягніть, щоб перейти в треку",
        "ru": "Нажмите или потяните, чтобы перейти в треке",
    },
    "Drag to reorder": {
        "uk": "Потягніть, щоб змінити порядок",
        "ru": "Потяните, чтобы поменять порядок",
    },
    "Found: {count}": {
        "uk": "Знайдено: {count}",
        "ru": "Найдено: {count}",
    },
    "Jumped to {time}.": {
        "uk": "Перейшов на {time}.",
        "ru": "Перешёл на {time}.",
    },
    "Live": {
        "uk": "Наживо",
        "ru": "Эфир",
    },
    "Moved to position {position}: {title}": {
        "uk": "Переставив на місце {position}: {title}",
        "ru": "Переставил на место {position}: {title}",
    },
    "Now playing in {channel}": {
        "uk": "Грає в {channel}",
        "ru": "Играет в {channel}",
    },
    "Paused in {channel}": {
        "uk": "На паузі в {channel}",
        "ru": "На паузе в {channel}",
    },
    "Pick a track:": {
        "uk": "Оберіть трек:",
        "ru": "Выберите трек:",
    },
    "Play": {
        "uk": "Грати",
        "ru": "Играть",
    },
    "Remove from the queue": {
        "uk": "Прибрати з черги",
        "ru": "Убрать из очереди",
    },
    "Removed from the queue: {title}": {
        "uk": "Прибрав із черги: {title}",
        "ru": "Убрал из очереди: {title}",
    },
    "Search": {
        "uk": "Пошук",
        "ru": "Поиск",
    },
    "Searching…": {
        "uk": "Шукаю…",
        "ru": "Ищу…",
    },
    "Show a few matches to choose from": {
        "uk": "Показати кілька варіантів на вибір",
        "ru": "Показать несколько вариантов на выбор",
    },
    "That track is no longer in the queue.": {
        "uk": "Цього треку вже немає в черзі.",
        "ru": "Этого трека уже нет в очереди.",
    },
    "The queue is empty.": {
        "uk": "Черга порожня.",
        "ru": "Очередь пуста.",
    },
    "Type a song name to search.": {
        "uk": "Введіть назву пісні для пошуку.",
        "ru": "Введите название песни для поиска.",
    },
    "Up next": {
        "uk": "Далі в черзі",
        "ru": "Дальше в очереди",
    },
    "Volume": {
        "uk": "Гучність",
        "ru": "Громкость",
    },
    "Volume: {percent}%": {
        "uk": "Гучність: {percent}%",
        "ru": "Громкость: {percent}%",
    },
    "This track can't be rewound.": {
        "uk": "Цей трек не можна перемотати.",
        "ru": "Этот трек нельзя перемотать.",
    },
    "Your own YouTube cookies file, if you don't take the cookies from Firefox below.": {
        "uk": "Власний файл cookies YouTube, якщо ви не берете cookies з Firefox нижче.",
        "ru": "Свой файл cookies YouTube, если вы не берёте cookies из Firefox ниже.",
    },
    "YouTube cookies": {
        "uk": "Cookies YouTube",
        "ru": "Cookies YouTube",
    },
    "Needed only if YouTube asks the bot to sign in. Sign in to YouTube in Firefox, better with a spare account, then press the button.": {
        "uk": "Потрібні, лише якщо YouTube просить бота увійти в акаунт. Увійдіть у YouTube у Firefox, краще із запасним акаунтом, і натисніть кнопку.",
        "ru": "Нужны, только если YouTube просит бота войти в аккаунт. Войдите в YouTube в Firefox, лучше с запасным аккаунтом, и нажмите кнопку.",
    },
    "Take cookies from Firefox": {
        "uk": "Взяти cookies з Firefox",
        "ru": "Взять cookies из Firefox",
    },
    "Delete cookies": {
        "uk": "Видалити cookies",
        "ru": "Удалить cookies",
    },
    "Only YouTube's cookies are taken. They are encrypted with Windows (DPAPI) and kept only in the program folder on this computer, and the bot sends them only to YouTube. The file cannot be decrypted on another computer or under another Windows account. Programs running under your own Windows account can decrypt it: that is how the bot reads it.": {
        "uk": "Беруться лише cookies YouTube. Вони шифруються засобами Windows (DPAPI) і зберігаються лише в папці програми на цьому комп'ютері, а бот надсилає їх лише YouTube. Файл неможливо розшифрувати на іншому комп'ютері чи в іншому обліковому записі Windows. Програми, запущені під вашим обліковим записом Windows, можуть його розшифрувати: саме так його читає бот.",
        "ru": "Берутся только cookies YouTube. Они шифруются средствами Windows (DPAPI) и хранятся только в папке программы на этом компьютере, а бот отправляет их только YouTube. Файл невозможно расшифровать на другом компьютере или под другой учётной записью Windows. Программы, запущенные под вашей учётной записью Windows, могут его расшифровать: именно так его читает бот.",
    },
    "Only Firefox works: Chrome and Edge don't let other programs read their cookies on Windows.": {
        "uk": "Працює лише Firefox: Chrome і Edge у Windows не дають іншим програмам читати свої cookies.",
        "ru": "Работает только Firefox: Chrome и Edge в Windows не дают другим программам читать свои cookies.",
    },
    "No cookies taken.": {
        "uk": "Cookies ще не взято.",
        "ru": "Cookies ещё не взяты.",
    },
    "Works only on Windows.": {
        "uk": "Працює лише у Windows.",
        "ru": "Работает только в Windows.",
    },
    "Taken from {browser} on {date}: {count} cookies. The bot uses them.": {
        "uk": "Взято з {browser} {date}: cookies — {count}. Бот їх використовує.",
        "ru": "Взяты из {browser} {date}: cookies — {count}. Бот их использует.",
    },
    "The cookies file chosen above is not used while these are saved.": {
        "uk": "Поки вони збережені, файл cookies, вибраний вище, не використовується.",
        "ru": "Пока они сохранены, файл cookies, выбранный выше, не используется.",
    },
    "Reading the cookies from Firefox…": {
        "uk": "Читаю cookies з Firefox…",
        "ru": "Читаю cookies из Firefox…",
    },
    "Saved and encrypted. The bot uses them after it restarts.": {
        "uk": "Збережено й зашифровано. Бот використає їх після перезапуску.",
        "ru": "Сохранено и зашифровано. Бот использует их после перезапуска.",
    },
    "Saved and encrypted. The bot will use them.": {
        "uk": "Збережено й зашифровано. Бот їх використовуватиме.",
        "ru": "Сохранено и зашифровано. Бот будет их использовать.",
    },
    "Could not take the cookies: {error}": {
        "uk": "Не вдалося взяти cookies: {error}",
        "ru": "Не удалось взять cookies: {error}",
    },
    "Deleted. The bot keeps them in memory until it restarts.": {
        "uk": "Видалено. Бот тримає їх у пам'яті до перезапуску.",
        "ru": "Удалено. Бот держит их в памяти до перезапуска.",
    },
    "Deleted.": {
        "uk": "Видалено.",
        "ru": "Удалено.",
    },
    "Could not read the Firefox cookies. Close Firefox and try again.": {
        "uk": "Не вдалося прочитати cookies Firefox. Закрийте Firefox і спробуйте ще раз.",
        "ru": "Не удалось прочитать cookies Firefox. Закройте Firefox и попробуйте ещё раз.",
    },
    "Taking cookies works only on Windows.": {
        "uk": "Брати cookies можна лише у Windows.",
        "ru": "Брать cookies можно только в Windows.",
    },
    "Firefox was not found on this computer. Install Firefox and sign in to YouTube in it.": {
        "uk": "Firefox не знайдено на цьому комп'ютері. Встановіть Firefox і увійдіть у ньому в YouTube.",
        "ru": "Firefox не найден на этом компьютере. Установите Firefox и войдите в нём в YouTube.",
    },
    "No YouTube sign-in was found in Firefox. Sign in to YouTube in Firefox, then try again. If you are already signed in, close Firefox first.": {
        "uk": "У Firefox не знайдено входу в YouTube. Увійдіть у YouTube у Firefox і спробуйте ще раз. Якщо ви вже увійшли, спершу закрийте Firefox.",
        "ru": "В Firefox не найден вход в YouTube. Войдите в YouTube в Firefox и попробуйте ещё раз. Если вы уже вошли, сначала закройте Firefox.",
    },
    "Windows could not encrypt the cookies.": {
        "uk": "Windows не вдалося зашифрувати cookies.",
        "ru": "Windows не удалось зашифровать cookies.",
    },
    "Could not save the cookies file: {error}": {
        "uk": "Не вдалося зберегти файл cookies: {error}",
        "ru": "Не удалось сохранить файл cookies: {error}",
    },
    "The saved cookies can be read only on Windows.": {
        "uk": "Збережені cookies можна прочитати лише у Windows.",
        "ru": "Сохранённые cookies можно прочитать только в Windows.",
    },
    "Could not read the cookies file: {error}": {
        "uk": "Не вдалося прочитати файл cookies: {error}",
        "ru": "Не удалось прочитать файл cookies: {error}",
    },
    "The saved cookies are damaged. Take them again.": {
        "uk": "Збережені cookies пошкоджені. Візьміть їх знову.",
        "ru": "Сохранённые cookies повреждены. Возьмите их заново.",
    },
    "The saved cookies were taken on another computer or under another Windows account and cannot be decrypted here. Take them again on this computer.": {
        "uk": "Збережені cookies взято на іншому комп'ютері чи в іншому обліковому записі Windows, і тут їх не розшифрувати. Візьміть їх знову на цьому комп'ютері.",
        "ru": "Сохранённые cookies взяты на другом компьютере или под другой учётной записью Windows, и здесь их не расшифровать. Возьмите их заново на этом компьютере.",
    },
    "Could not delete the cookies file: {error}": {
        "uk": "Не вдалося видалити файл cookies: {error}",
        "ru": "Не удалось удалить файл cookies: {error}",
    },
    "The token is the bot's password. Discord gives it for free: open the developer site, press New Application, then on the Bot page press Reset Token and Copy.": {
        "uk": "Токен — це пароль бота. Discord видає його безкоштовно: відкрийте сайт для розробників, натисніть New Application, потім на сторінці Bot натисніть Reset Token і Copy.",
        "ru": "Токен — это пароль бота. Discord выдаёт его бесплатно: откройте сайт для разработчиков, нажмите New Application, затем на странице Bot нажмите Reset Token и Copy.",
    },
    "A token is already saved": {
        "uk": "Токен уже збережено",
        "ru": "Токен уже сохранён",
    },
    "Back": {
        "uk": "Назад",
        "ru": "Назад",
    },
    "Before building": {
        "uk": "Перед збиранням",
        "ru": "Перед сборкой",
    },
    "Build client exe": {
        "uk": "Зібрати клієнтський exe",
        "ru": "Собрать клиентский exe",
    },
    "Client (built on this page)": {
        "uk": "Клієнтський (збирається на цій сторінці)",
        "ru": "Клиентский (собирается на этой странице)",
    },
    "Client file": {
        "uk": "Клієнтський файл",
        "ru": "Клиентский файл",
    },
    "Create a Music Bot shortcut on the desktop": {
        "uk": "Створити ярлик Music Bot на робочому столі",
        "ru": "Создать ярлык Music Bot на рабочем столе",
    },
    "Either one can host the bot, one computer at a time: the windows show who is hosting now.": {
        "uk": "Хостити бота може будь-який з них, але лише один комп'ютер одночасно: вікна показують, хто хостить зараз.",
        "ru": "Хостить бота может любой из них, но только один компьютер одновременно: окна показывают, кто хостит сейчас.",
    },
    "Everything is ready. Press Finish to start the bot, then type /play and a song name in a Discord chat while you are in a voice channel.": {
        "uk": "Усе готово. Натисніть «Готово», щоб запустити бота, потім зайдіть у голосовий канал і напишіть у чаті Discord /play і назву пісні.",
        "ru": "Всё готово. Нажмите «Готово», чтобы запустить бота, затем зайдите в голосовой канал и напишите в чате Discord /play и название песни.",
    },
    "Finish": {
        "uk": "Готово",
        "ru": "Готово",
    },
    "Invite the bot to your server": {
        "uk": "Запросіть бота на свій сервер",
        "ru": "Пригласите бота на свой сервер",
    },
    "Needed only if YouTube asks the bot to sign in. You can skip this step and do it later on the Settings page.": {
        "uk": "Потрібні, лише якщо YouTube просить бота увійти в акаунт. Цей крок можна пропустити й зробити пізніше на сторінці «Налаштування».",
        "ru": "Нужны, только если YouTube просит бота войти в аккаунт. Этот шаг можно пропустить и сделать позже на странице «Настройки».",
    },
    "Not now": {
        "uk": "Не зараз",
        "ru": "Не сейчас",
    },
    "One file for the other people on the server. The token is inside, it downloads the code from GitHub and updates it by itself. Its window has only “Start music” and playback, no settings.": {
        "uk": "Один файл для інших людей на сервері. Токен усередині, код він завантажує з GitHub і оновлює сам. У його вікні лише «Start music» і відтворення, без налаштувань.",
        "ru": "Один файл для других людей на сервере. Токен внутри, код он скачивает с GitHub и обновляет сам. В его окне только «Start music» и воспроизведение, без настроек.",
    },
    "Runs the bot from this project folder. Has every page: token, settings, checks, building. Only you need it.": {
        "uk": "Запускає бота з цієї папки проєкту. Має всі сторінки: токен, налаштування, перевірку, збирання. Потрібен лише вам.",
        "ru": "Запускает бота из этой папки проекта. Есть все страницы: токен, настройки, проверка, сборка. Нужен только вам.",
    },
    "Setup steps": {
        "uk": "Налаштування по кроках",
        "ru": "Настройка по шагам",
    },
    "Start the bot now": {
        "uk": "Запустити бота зараз",
        "ru": "Запустить бота сейчас",
    },
    "Start": {
        "uk": "Запуск",
        "ru": "Запуск",
    },
    "Step {number} of {total}": {
        "uk": "Крок {number} з {total}",
        "ru": "Шаг {number} из {total}",
    },
    "The cookies are encrypted with Windows and can be decrypted only under your Windows account on this computer. Details are on the Settings page.": {
        "uk": "Cookies шифруються засобами Windows, і розшифрувати їх можна лише під вашим обліковим записом Windows на цьому комп'ютері. Подробиці — на сторінці «Налаштування».",
        "ru": "Cookies шифруются средствами Windows, и расшифровать их можно только под вашей учётной записью Windows на этом компьютере. Подробности — на странице «Настройки».",
    },
    "The link opens in the browser. Choose your server and press “Authorize”. This is needed once; skip it if the bot is already on the server.": {
        "uk": "Посилання відкриється в браузері. Виберіть свій сервер і натисніть «Authorize». Це потрібно один раз; пропустіть, якщо бот уже на сервері.",
        "ru": "Ссылка откроется в браузере. Выберите свой сервер и нажмите «Authorize». Это нужно один раз; пропустите, если бот уже на сервере.",
    },
    "Token, invite, cookies and start, one step at a time": {
        "uk": "Токен, запрошення, cookies і запуск, по одному кроку",
        "ru": "Токен, приглашение, cookies и запуск, по одному шагу",
    },
    "Two kinds of MusicBot.exe": {
        "uk": "Два види MusicBot.exe",
        "ru": "Два вида MusicBot.exe",
    },
    "YouTube cookies (optional)": {
        "uk": "Cookies YouTube (необов'язково)",
        "ru": "Cookies YouTube (необязательно)",
    },
    "Yours (this window)": {
        "uk": "Ваш (це вікно)",
        "ru": "Ваш (это окно)",
    },
    "Media keys (play/pause, next, previous) control the music while it plays here": {
        "uk": "Медіаклавіші (пауза, далі, назад) керують музикою, поки вона грає тут",
        "ru": "Медиаклавиши (пауза, дальше, назад) управляют музыкой, пока она играет здесь",
    },
    "While the music plays here, other programs don't get these keys.": {
        "uk": "Поки музика грає тут, інші програми не отримують цих клавіш.",
        "ru": "Пока музыка играет здесь, другие программы не получают эти клавиши.",
    },
    "Check again": {
        "uk": "Перевірити ще раз",
        "ru": "Проверить ещё раз",
    },
    "Checks the token and everything needed for music, about half a minute": {
        "uk": "Перевіряє токен і все потрібне для музики, приблизно пів хвилини",
        "ru": "Проверяет токен и всё нужное для музыки, примерно полминуты",
    },
    "Errors only": {
        "uk": "Лише помилки",
        "ru": "Только ошибки",
    },
    "Events of this window since it opened.": {
        "uk": "Події цього вікна відтоді, як його відкрито.",
        "ru": "События этого окна с момента его открытия.",
    },
    "Events: what this window saw. bot.log: the bot and FFmpeg. launcher.log: starts and restarts. setup.log: installing and updating the code.": {
        "uk": "Події: що бачило це вікно. bot.log: бот і FFmpeg. launcher.log: запуски й перезапуски. setup.log: встановлення й оновлення коду.",
        "ru": "События: что видело это окно. bot.log: бот и FFmpeg. launcher.log: запуски и перезапуски. setup.log: установка и обновление кода.",
    },
    "Everything": {
        "uk": "Усе",
        "ru": "Всё",
    },
    "Filter by text": {
        "uk": "Фільтр за текстом",
        "ru": "Фильтр по тексту",
    },
    "No lines match the filter.": {
        "uk": "Жоден рядок не підходить під фільтр.",
        "ru": "Ни одна строка не подходит под фильтр.",
    },
    "Nothing here yet.": {
        "uk": "Тут поки нічого немає.",
        "ru": "Здесь пока ничего нет.",
    },
    "The end of {name}, updated by itself.": {
        "uk": "Кінець {name}, оновлюється сам.",
        "ru": "Конец {name}, обновляется сам.",
    },
    "Warnings and errors": {
        "uk": "Попередження й помилки",
        "ru": "Предупреждения и ошибки",
    },
    "A playlist named “{name}” already exists. Replace it?": {
        "uk": "Плейлист «{name}» уже є. Замінити його?",
        "ru": "Плейлист «{name}» уже есть. Заменить его?",
    },
    "Clear history": {
        "uk": "Очистити історію",
        "ru": "Очистить историю",
    },
    "Clear the list of recently played tracks?": {
        "uk": "Очистити список нещодавно зіграних треків?",
        "ru": "Очистить список недавно сыгранных треков?",
    },
    "Could not save: {error}": {
        "uk": "Не вдалося зберегти: {error}",
        "ru": "Не удалось сохранить: {error}",
    },
    "Delete the playlist": {
        "uk": "Видалити плейлист",
        "ru": "Удалить плейлист",
    },
    "Delete the playlist “{name}”?": {
        "uk": "Видалити плейлист «{name}»?",
        "ru": "Удалить плейлист «{name}»?",
    },
    "No saved playlists yet. Start some music, then save it here.": {
        "uk": "Збережених плейлистів ще немає. Увімкніть музику, а потім збережіть її тут.",
        "ru": "Сохранённых плейлистов пока нет. Включите музыку, а потом сохраните её здесь.",
    },
    "Nothing is playing to save.": {
        "uk": "Нічого не грає, нема чого зберегти.",
        "ru": "Ничего не играет, сохранять нечего.",
    },
    "Playlist name:": {
        "uk": "Назва плейлиста:",
        "ru": "Название плейлиста:",
    },
    "Recently played": {
        "uk": "Нещодавно грали",
        "ru": "Недавно играли",
    },
    "Recently played and saved": {
        "uk": "Нещодавні та збережені",
        "ru": "Недавние и сохранённые",
    },
    "Save as playlist": {
        "uk": "Зберегти як плейлист",
        "ru": "Сохранить как плейлист",
    },
    "Save what plays as a playlist": {
        "uk": "Зберегти те, що грає, як плейлист",
        "ru": "Сохранить то, что играет, как плейлист",
    },
    "Saved playlists": {
        "uk": "Збережені плейлисти",
        "ru": "Сохранённые плейлисты",
    },
    "Saved “{name}”, tracks: {count} of {total}.": {
        "uk": "Збережено «{name}», треків: {count} з {total}.",
        "ru": "Сохранено «{name}», треков: {count} из {total}.",
    },
    "Only the first {count} of {total} tracks can be saved: the bot reports the start of a long queue. Save them?": {
        "uk": "Можна зберегти лише перші {count} з {total} треків: бот передає тільки початок довгої черги. Зберегти їх?",
        "ru": "Можно сохранить только первые {count} из {total} треков: бот передаёт только начало длинной очереди. Сохранить их?",
    },
    "A playlist holds up to {limit} tracks. Save the first {limit} of {total}?": {
        "uk": "У плейлисті може бути до {limit} треків. Зберегти перші {limit} з {total}?",
        "ru": "В плейлисте может быть до {limit} треков. Сохранить первые {limit} из {total}?",
    },
    "Getting the whole queue…": {
        "uk": "Отримую всю чергу…",
        "ru": "Получаю всю очередь…",
    },
    "Skipped “{title}”: {reason}": {
        "uk": "Пропущено «{title}»: {reason}",
        "ru": "Пропущен «{title}»: {reason}",
    },
    "Could not finish “{title}”: playback error.": {
        "uk": "Не вдалося дограти «{title}»: помилка відтворення.",
        "ru": "Не получилось доиграть «{title}»: ошибка воспроизведения.",
    },
    "Done": {"uk": "Готово", "ru": "Готово"},
    "If YouTube skips a track and asks to sign in:": {
        "uk": "Якщо YouTube пропускає трек і просить увійти в акаунт:",
        "ru": "Если YouTube пропускает трек и просит войти в аккаунт:",
    },
    "Animate the background": {"uk": "Анімований фон", "ru": "Анимированный фон"},
    "Turn it off if the computer is slow: the picture then stays still.": {
        "uk": "Вимкніть, якщо комп'ютер повільний: тоді малюнок стоїть на місці.",
        "ru": "Выключите, если компьютер медленный: тогда картинка стоит на месте.",
    },
    "Queue shuffled.": {
        "uk": "Чергу перемішано.",
        "ru": "Очередь перемешана.",
    },
    "Shuffle": {
        "uk": "Перемішати",
        "ru": "Перемешать",
    },
    "Play now in a random order": {
        "uk": "Увімкнути зараз у випадковому порядку",
        "ru": "Включить сейчас в случайном порядке",
    },
    "Saved “{name}”, tracks: {count}.": {
        "uk": "Збережено «{name}», треків: {count}.",
        "ru": "Сохранено «{name}», треков: {count}.",
    },
    "The current track and the queue after it": {
        "uk": "Поточний трек і черга після нього",
        "ru": "Текущий трек и очередь после него",
    },
    "These tracks have no links to play.": {
        "uk": "У цих треків немає посилань, які можна відтворити.",
        "ru": "У этих треков нет ссылок, которые можно воспроизвести.",
    },
    "Tracks played through this computer will show up here.": {
        "uk": "Тут з'являться треки, що грали через цей комп'ютер.",
        "ru": "Здесь появятся треки, которые играли через этот компьютер.",
    },
    "Tracks: {count}": {
        "uk": "Треків: {count}",
        "ru": "Треков: {count}",
    },
    "You can keep up to {count} playlists.": {
        "uk": "Можна зберігати до {count} плейлистів.",
        "ru": "Можно хранить до {count} плейлистов.",
    },
    "Appearance": {
        "uk": "Вигляд",
        "ru": "Внешний вид",
    },
    "As in Windows": {
        "uk": "Як у Windows",
        "ru": "Как в Windows",
    },
    "Dark": {
        "uk": "Темна",
        "ru": "Тёмная",
    },
    "Light": {
        "uk": "Світла",
        "ru": "Светлая",
    },
    "A whole skin, or dark or light and the color of buttons and highlights.": {
        "uk": "Цілий скін або темна чи світла тема й колір кнопок та виділення.",
        "ru": "Целый скин или тёмная либо светлая тема и цвет кнопок и выделения.",
    },
    "Violet": {
        "uk": "Фіолетовий",
        "ru": "Фиолетовый",
    },
    "Blue": {
        "uk": "Синій",
        "ru": "Синий",
    },
    "Teal": {
        "uk": "Бірюзовий",
        "ru": "Бирюзовый",
    },
    "Green": {
        "uk": "Зелений",
        "ru": "Зелёный",
    },
    "Orange": {
        "uk": "Помаранчевий",
        "ru": "Оранжевый",
    },
    "Pink": {
        "uk": "Рожевий",
        "ru": "Розовый",
    },
    "Skin": {
        "uk": "Скін",
        "ru": "Скин",
    },
    "Standard": {
        "uk": "Звичайний",
        "ru": "Обычный",
    },
    "Stage": {
        "uk": "Сцена",
        "ru": "Сцена",
    },
    "Air": {
        "uk": "Повітря",
        "ru": "Воздух",
    },
    "Bento": {
        "uk": "Бенто",
        "ru": "Бенто",
    },
    "Hi-Fi deck": {
        "uk": "Hi-Fi дека",
        "ru": "Hi-Fi дека",
    },
    "Synthwave": {
        "uk": "Синтвейв",
        "ru": "Синтвейв",
    },
    "Dark or light and the accent color go with the standard skin.": {
        "uk": "Темна чи світла тема й колір працюють зі звичайним скіном.",
        "ru": "Тёмная или светлая тема и цвет работают с обычным скином.",
    },
    "Gift for the Ukrainian interface": {
        "uk": "Подарунок для української мови",
        "ru": "Подарок для украинского языка",
    },
    "Track": {
        "uk": "Трек",
        "ru": "Трек",
    },
    "When the window is in Ukrainian, a gift box shows in it; pressing it adds this track to the queue. It goes into the client file and works in this window too. Untick the box to build without the gift and keep the track for later. The track is saved when the file is built.": {
        "uk": "Коли вікно українською, у ньому з'являється подарунок; натискання додає цей трек у чергу. Він потрапляє у файл клієнта і працює й у цьому вікні. Зніміть позначку, щоб зібрати файл без подарунка й зберегти трек на потім. Трек зберігається під час збирання файлу.",
        "ru": "Когда окно на украинском, в нём появляется подарок; нажатие добавляет этот трек в очередь. Он попадает в файл клиента и работает и в этом окне. Снимите галочку, чтобы собрать файл без подарка и сохранить трек на потом. Трек сохраняется при сборке файла.",
    },
    "Include the gift: in the client file and in this window": {
        "uk": "Додати подарунок: у файл клієнта й у це вікно",
        "ru": "Добавить подарок: в файл клиента и в это окно",
    },
    "The music plays on another computer: open the gift there, or add the track with /play in Discord.": {
        "uk": "Музика грає на іншому комп'ютері: відкрийте подарунок там або додайте трек через /play у Discord.",
        "ru": "Музыка играет на другом компьютере: откройте подарок там или добавьте трек через /play в Discord.",
    },
    "{base} was built before the gift and would leave it out. Build the launcher again: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1. Or turn the gift off.": {
        "uk": "{base} зібрано до появи подарунка, і він його пропустить. Зберіть лаунчер знову: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1. Або вимкніть подарунок.",
        "ru": "{base} собран до появления подарка и пропустит его. Соберите лаунчер заново: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1. Или выключите подарок.",
    },
    "The gift track is one line: a link or a song name, up to 300 characters.": {
        "uk": "Трек для подарунка: один рядок, посилання або назва пісні, до 300 символів.",
        "ru": "Трек для подарка: одна строка, ссылка или название песни, до 300 символов.",
    },
    "A gift: one track to the queue": {
        "uk": "Подарунок: один трек у чергу",
        "ru": "Подарок: один трек в очередь",
    },
    "The gift is on its way to the queue!": {
        "uk": "Подарунок уже летить у чергу!",
        "ru": "Подарок уже летит в очередь!",
    },
    "Start the music first, then open the gift.": {
        "uk": "Спершу увімкніть музику, а потім відкрийте подарунок.",
        "ru": "Сначала включите музыку, а потом откройте подарок.",
    },
    "Wait a moment: the last track is still being added.": {
        "uk": "Хвилинку: попередній трек ще додається.",
        "ru": "Минутку: предыдущий трек ещё добавляется.",
    },
    "davey {davey} does not work with discord.py {discord}: the bot would show as speaking, but nobody would hear it. Update the bot so it installs davey 0.1.": {
        "uk": "davey {davey} не працює з discord.py {discord}: бот світитиметься, ніби говорить, але його ніхто не почує. Оновіть бота, щоб він встановив davey 0.1.",
        "ru": "davey {davey} не работает с discord.py {discord}: бот будет светиться, будто говорит, но его никто не услышит. Обновите бота, чтобы он установил davey 0.1.",
    },
    "Version {value}": {
        "uk": "Версія {value}",
        "ru": "Версия {value}",
    },
    "updated {value}": {
        "uk": "оновлено {value}",
        "ru": "обновлено {value}",
    },
    "GitHub sent an unexpected answer.": {
        "uk": "GitHub надіслав незрозумілу відповідь.",
        "ru": "GitHub прислал непонятный ответ.",
    },
    "GitHub can't find the repository or the branch.": {
        "uk": "GitHub не знаходить репозиторій або гілку.",
        "ru": "GitHub не находит репозиторий или ветку.",
    },
    "Program version": {
        "uk": "Версія програми",
        "ru": "Версия программы",
    },
    "Update and restart": {
        "uk": "Оновити й перезапустити",
        "ru": "Обновить и перезапустить",
    },
    "Check for updates": {
        "uk": "Перевірити оновлення",
        "ru": "Проверить обновления",
    },
    "The last update did not go through: {value}": {
        "uk": "Останнє оновлення не вдалося: {value}",
        "ru": "Последнее обновление не прошло: {value}",
    },
    "Could not check for updates: {error}": {
        "uk": "Не вдалося перевірити оновлення: {error}",
        "ru": "Не получилось проверить обновления: {error}",
    },
    "This is the newest version (checked at {time}).": {
        "uk": "Це найновіша версія (перевірено о {time}).",
        "ru": "Это самая новая версия (проверено в {time}).",
    },
    "A new version is on GitHub: {value}. Press the button to install it.": {
        "uk": "На GitHub є нова версія: {value}. Натисніть кнопку, щоб її встановити.",
        "ru": "На GitHub есть новая версия: {value}. Нажмите кнопку, чтобы её установить.",
    },
    "Close the program (Quit) and start MusicBot.exe again: it installs the new version as it starts.": {
        "uk": "Закрийте програму (Вийти) і запустіть MusicBot.exe знову: він встановить нову версію під час запуску.",
        "ru": "Закройте программу (Выйти) и запустите MusicBot.exe снова: он установит новую версию при запуске.",
    },
    "The music stops while the new version installs (about a minute) and then has to be started again. Update now?": {
        "uk": "Музика зупиниться, поки встановлюється нова версія (приблизно хвилину), і її треба буде запустити знову. Оновити зараз?",
        "ru": "Музыка остановится, пока ставится новая версия (примерно минуту), и её нужно будет запустить снова. Обновить сейчас?",
    },
    "Now playing": {
        "uk": "Зараз грає",
        "ru": "Сейчас играет",
    },
    "Compact": {
        "uk": "Компактний",
        "ru": "Компактный",
    },
    "Like a music app: the cover beside the track": {
        "uk": "Як у музичному застосунку: обкладинка поруч із треком",
        "ru": "Как в музыкальном приложении: обложка рядом с треком",
    },
    "A big cover and the rest under it, in one column": {
        "uk": "Велика обкладинка, а все інше під нею, в одну колонку",
        "ru": "Большая обложка, а всё остальное под ней, в одну колонку",
    },
    "Playback view": {
        "uk": "Вигляд плеєра",
        "ru": "Вид плеера",
    },
    "Player": {
        "uk": "Плеєр",
        "ru": "Плеер",
    },
    "Classic": {
        "uk": "Класичний",
        "ru": "Классический",
    },
    "Everything in one compact card": {
        "uk": "Усе в одній компактній картці",
        "ru": "Всё в одной компактной карточке",
    },
    "Add music": {
        "uk": "Додати музику",
        "ru": "Добавить музыку",
    },
    "added by {name}": {
        "uk": "від {name}",
        "ru": "от {name}",
    },
    "channel {name}": {
        "uk": "канал {name}",
        "ru": "канал {name}",
    },
    "No name": {
        "uk": "Без імені",
        "ru": "Без имени",
    },
    "Bot": {
        "uk": "Бот",
        "ru": "Бот",
    },
    "Settings": {
        "uk": "Налаштування",
        "ru": "Настройки",
    },
    "Client exe": {
        "uk": "Клієнт exe",
        "ru": "Клиент exe",
    },
    "Transfer": {
        "uk": "Перенесення",
        "ru": "Перенос",
    },
    "Log": {
        "uk": "Журнал",
        "ru": "Журнал",
    },
    "Library": {
        "uk": "Бібліотека",
        "ru": "Библиотека",
    },
    "Recent": {
        "uk": "Нещодавні",
        "ru": "Недавние",
    },
    "Playlists": {
        "uk": "Плейлисти",
        "ru": "Плейлисты",
    },
    "Clear": {
        "uk": "Очистити",
        "ru": "Очистить",
    },
    "bot for Discord": {
        "uk": "бот для Discord",
        "ru": "бот для Discord",
    },
    "Host": {
        "uk": "Хост",
        "ru": "Хост",
    },
    "this PC": {
        "uk": "цей ПК",
        "ru": "этот ПК",
    },
    "{name} · this PC": {
        "uk": "{name} · цей ПК",
        "ru": "{name} · этот ПК",
    },
    "Online {time}": {
        "uk": "У мережі {time}",
        "ru": "В сети {time}",
    },
    "The bot is off": {
        "uk": "Бот вимкнений",
        "ru": "Бот выключен",
    },
    "You host it, {name}": {
        "uk": "Хостиш ти, {name}",
        "ru": "Хостишь ты, {name}",
    },
    "Friends see this name": {
        "uk": "Друзі бачать це ім'я",
        "ru": "Друзья видят это имя",
    },
    "{hours} h {minutes} min": {
        "uk": "{hours} год {minutes} хв",
        "ru": "{hours} ч {minutes} мин",
    },
    "{minutes} min": {
        "uk": "{minutes} хв",
        "ru": "{minutes} мин",
    },
    "Link or song name": {
        "uk": "Посилання або назва пісні",
        "ru": "Ссылка или название песни",
    },
    "Tracks: {count} · {minutes} min": {
        "uk": "Треків: {count} · {minutes} хв",
        "ru": "Треков: {count} · {minutes} мин",
    },
    "To the queue": {
        "uk": "У чергу",
        "ru": "В очередь",
    },
    "Nothing is playing": {
        "uk": "Зараз нічого не грає",
        "ru": "Сейчас ничего не играет",
    },
    "Add a link or a song name, and it will play after this one.": {
        "uk": "Додайте посилання або назву пісні, і вона заграє наступною.",
        "ru": "Добавьте ссылку или название песни, и она заиграет следующей.",
    },
    "Lo-fi": {
        "uk": "Лоу-фай",
        "ru": "Лоу-фай",
    },
    "Record": {
        "uk": "Платівка",
        "ru": "Пластинка",
    },
    "Cassette": {
        "uk": "Касета",
        "ru": "Кассета",
    },
    "Sketchbook": {
        "uk": "Скетчбук",
        "ru": "Скетчбук",
    },
    "NOW PLAYING · SIDE A": {
        "uk": "ЗАРАЗ ГРАЄ · СТОРОНА A",
        "ru": "СЕЙЧАС ИГРАЕТ · СТОРОНА A",
    },
    "90 min": {
        "uk": "90 хв",
        "ru": "90 мин",
    },
    "for": {
        "uk": "для",
        "ru": "для",
    },
    "an empty tape…": {
        "uk": "порожня касета…",
        "ru": "пустая кассета…",
    },
    "shall we record something?": {
        "uk": "запишемо щось?",
        "ru": "запишем что-нибудь?",
    },
    "the next song goes here": {
        "uk": "тут буде наступна пісня",
        "ru": "тут будет следующая песня",
    },
    "night tape": {
        "uk": "нічна",
        "ru": "ночное",
    },
    "for Petya": {
        "uk": "для Петі",
        "ru": "для Пети",
    },
    "road trip": {
        "uk": "у дорогу",
        "ru": "в дорогу",
    },
    "winter mix": {
        "uk": "зимовий мікс",
        "ru": "зимний микс",
    },
    "side B": {
        "uk": "сторона Б",
        "ru": "сторона Б",
    },
    "my music notebook": {
        "uk": "мій музичний блокнот",
        "ru": "мой музыкальный блокнот",
    },
    "favourite ♥": {
        "uk": "улюблена ♥",
        "ru": "любимая ♥",
    },
    "louder!": {
        "uk": "гучніше!",
        "ru": "громче!",
    },
    "it's quiet here for now…": {
        "uk": "тут поки тихо…",
        "ru": "тут пока тихо…",
    },
    "add one ↓": {
        "uk": "додай ↓",
        "ru": "добавь ↓",
    },
    "quiet… turn the music on": {
        "uk": "тихо… увімкніть музику",
        "ru": "тихо… включите музыку",
    },
    "SIDE": {
        "uk": "СТОРОНА",
        "ru": "СТОРОНА",
    },
    "SIDE A": {
        "uk": "СТОРОНА A",
        "ru": "СТОРОНА A",
    },
    "Empty": {
        "uk": "Порожньо",
        "ru": "Пусто",
    },
    "Experimental version": {
        "uk": "Експериментальна версія",
        "ru": "Экспериментальная версия",
    },
    "Absurd but fun controls: odd ways to set the volume (click the volume level), a runaway Next button and a chewing-gum track bar. Untick it to get the usual ones back.": {
        "uk": "Абсурдні, але веселі керування: дивні способи змінити гучність (натисніть на відсоток гучності), кнопка «Далі», що тікає, і смуга треку з жуйки. Зніміть галку, і все стане як було.",
        "ru": "Абсурдные, но весёлые управления: странные способы менять громкость (нажмите на процент громкости), убегающая кнопка «Дальше» и полоса трека из жвачки. Снимите галку, и всё станет как было.",
    },
    "Odd ways to set the volume. A click on the volume level opens them too.": {
        "uk": "Дивні способи змінити гучність. Їх також відкриває клік на відсоток гучності.",
        "ru": "Странные способы менять громкость. Их также открывает нажатие на процент громкости.",
    },
    "Nothing to skip 🙃": {
        "uk": "Нема чого пропускати 🙃",
        "ru": "Нечего пропускать 🙃",
    },
    "Fine, press me": {
        "uk": "Гаразд, тисни",
        "ru": "Ладно, жми",
    },
    "Nope!": {
        "uk": "А от і ні!",
        "ru": "А вот и нет!",
    },
    "Missed!": {
        "uk": "Мимо!",
        "ru": "Мимо!",
    },
    "Catch me!": {
        "uk": "Спіймай мене!",
        "ru": "Поймай меня!",
    },
    "Not today": {
        "uk": "Не сьогодні",
        "ru": "Не сегодня",
    },
    "Close": {
        "uk": "Закрити",
        "ru": "Закрыть",
    },
    "The bot's volume now": {
        "uk": "Гучність бота зараз",
        "ru": "Громкость бота сейчас",
    },
    "Louder only goes up smoothly, at most 30% a second.": {
        "uk": "Гучніше стає лише плавно, не більше ніж на 30% за секунду.",
        "ru": "Громче становится только плавно, не больше чем на 30% в секунду.",
    },
    "Saved {value}%: the bot gets it as soon as it runs on this computer.": {
        "uk": "Запам’ятав {value}%: бот отримає цю гучність, щойно запуститься на цьому комп’ютері.",
        "ru": "Запомнил {value}%: бот получит эту громкость, как только запустится на этом компьютере.",
    },
    "Waits for the bot: it gets this level as soon as it runs on this computer.": {
        "uk": "Чекає на бота: він отримає цю гучність, щойно запуститься на цьому комп’ютері.",
        "ru": "Ждёт бота: он получит эту громкость, как только запустится на этом компьютере.",
    },
    "★ {name} now stands in place of the volume slider in the main window.": {
        "uk": "★ {name} тепер стоїть на місці повзунка гучності в головному вікні.",
        "ru": "★ {name} теперь стоит на месте ползунка громкости в главном окне.",
    },
    "The usual volume slider is back.": {
        "uk": "Звичайний повзунок гучності повернувся.",
        "ru": "Обычный ползунок громкости вернулся.",
    },
    "The main way, in place of the volume slider. Press to take the star off": {
        "uk": "Основний спосіб, на місці повзунка гучності. Натисніть, щоб зняти зірочку",
        "ru": "Основной способ, на месте ползунка громкости. Нажмите, чтобы снять звёздочку",
    },
    "Make it the main way: it takes the place of the volume slider": {
        "uk": "Зробити основним: він стане на місце повзунка гучності",
        "ru": "Сделать основным: он встанет на место ползунка громкости",
    },
    "Exchange": {
        "uk": "Біржа",
        "ru": "Биржа",
    },
    "Buy {value}%": {
        "uk": "Купити {value}%",
        "ru": "Купить {value}%",
    },
    "Sell {value}%": {
        "uk": "Продати {value}%",
        "ru": "Продать {value}%",
    },
    "Buy volume to make it louder, sell it to make it quieter. Every deal takes {fee}%.": {
        "uk": "Купуйте гучність, щоб стало гучніше, продавайте, щоб стало тихіше. Кожна угода забирає {fee}%.",
        "ru": "Покупайте громкость, чтобы стало громче, продавайте, чтобы стало тише. Каждая сделка забирает {fee}%.",
    },
    "The neighbour downstairs is unhappy": {
        "uk": "Сусід знизу незадоволений",
        "ru": "Сосед снизу недоволен",
    },
    "Quiet hour announced in the building": {
        "uk": "У будинку оголосили тиху годину",
        "ru": "В доме объявили тихий час",
    },
    "The cat woke up": {
        "uk": "Кіт прокинувся",
        "ru": "Кот проснулся",
    },
    "The neighbours left for the weekend": {
        "uk": "Сусіди поїхали на вихідні",
        "ru": "Соседи уехали на выходные",
    },
    "A new album is out": {
        "uk": "Вийшов новий альбом",
        "ru": "Вышел новый альбом",
    },
    "Headphones got cheaper": {
        "uk": "Навушники подешевшали",
        "ru": "Наушники подешевели",
    },
    "You own all the volume there is": {
        "uk": "У вас уже вся гучність, яка є",
        "ru": "У вас уже вся громкость, какая есть",
    },
    "The broker says no: not enough money, even on credit": {
        "uk": "Брокер відмовив: грошей не вистачає навіть у кредит",
        "ru": "Брокер отказал: денег не хватает даже в кредит",
    },
    "Bought {value}% for {cost}": {
        "uk": "Куплено {value}% за {cost}",
        "ru": "Куплено {value}% за {cost}",
    },
    "Bought on credit: {money} in debt": {
        "uk": "Куплено в кредит: борг {money}",
        "ru": "Куплено в кредит: долг {money}",
    },
    "Nothing to sell: you hold no volume": {
        "uk": "Нема чого продавати: гучності у вас немає",
        "ru": "Нечего продавать: громкости у вас нет",
    },
    "Sold {value}% for {income}": {
        "uk": "Продано {value}% за {income}",
        "ru": "Продано {value}% за {income}",
    },
    "Margin call! The broker sold all your volume and left you {money}": {
        "uk": "Маржин-кол! Брокер продав усю вашу гучність і залишив вам {money}",
        "ru": "Маржин-колл! Брокер продал всю вашу громкость и оставил вам {money}",
    },
    "Expert: BUY!": {
        "uk": "Експерт: КУПУЙ!",
        "ru": "Эксперт: ПОКУПАЙ!",
    },
    "Expert: SELL!": {
        "uk": "Експерт: ПРОДАВАЙ!",
        "ru": "Эксперт: ПРОДАВАЙ!",
    },
    "Money {money} · yours {value}%": {
        "uk": "Гроші {money} · ваші {value}%",
        "ru": "Деньги {money} · ваши {value}%",
    },
    "No news yet. Suspicious.": {
        "uk": "Поки без новин. Підозріло.",
        "ru": "Пока без новостей. Подозрительно.",
    },
    "you": {
        "uk": "ви",
        "ru": "вы",
    },
    "Farm": {
        "uk": "Ферма",
        "ru": "Ферма",
    },
    "Quiet radish": {
        "uk": "Тиха редиска",
        "ru": "Тихий редис",
    },
    "Middle carrot": {
        "uk": "Середня морква",
        "ru": "Средняя морковь",
    },
    "Loud pumpkin": {
        "uk": "Гучний гарбуз",
        "ru": "Громкая тыква",
    },
    "Pick seeds and plant them in a bed, water them and harvest the volume once ripe. It grows even when this window is closed.": {
        "uk": "Виберіть насіння і посадіть на грядку, поливайте і зберіть гучність, коли достигне. Росте навіть із закритим вікном.",
        "ru": "Выберите семена и посадите на грядку, поливайте и соберите громкость, когда созреет. Растёт даже с закрытым окном.",
    },
    "Seeds: {name}": {
        "uk": "Насіння: {name}",
        "ru": "Семена: {name}",
    },
    "A crop rotted in its bed: harvest them in time": {
        "uk": "Урожай згнив на грядці: збирайте вчасно",
        "ru": "Урожай сгнил на грядке: собирайте вовремя",
    },
    "Planted: {name}. Now water it": {
        "uk": "Посаджено: {name}. Тепер полийте",
        "ru": "Посажено: {name}. Теперь полейте",
    },
    "Harvest: {value}%!": {
        "uk": "Урожай: {value}%!",
        "ru": "Урожай: {value}%!",
    },
    "The soil is still wet": {
        "uk": "Земля ще волога",
        "ru": "Земля ещё влажная",
    },
    "Watered. It grows while the soil is wet": {
        "uk": "Полито. Росте, поки земля волога",
        "ru": "Полито. Растёт, пока земля влажная",
    },
    "Empty: plant": {
        "uk": "Порожньо: посадіть",
        "ru": "Пусто: посадите",
    },
    "dry": {
        "uk": "сухо",
        "ru": "сухо",
    },
    "Plus and minus": {
        "uk": "Плюс і мінус",
        "ru": "Плюс и минус",
    },
    "Pendulum": {
        "uk": "Маятник",
        "ru": "Маятник",
    },
    "Hide and seek": {
        "uk": "Хованки",
        "ru": "Прятки",
    },
    "Helper": {
        "uk": "Помічник",
        "ru": "Помощник",
    },
    "Checkboxes": {
        "uk": "Галочки",
        "ru": "Галочки",
    },
    "Plus and minus, {step}% a press. They swap corners after every press.": {
        "uk": "Плюс і мінус, по {step}% за натискання. Після кожного натискання вони міняються кутами.",
        "ru": "Плюс и минус, по {step}% за нажатие. После каждого нажатия они меняются углами.",
    },
    "The slider swings by itself. Press Stop at the right moment.": {
        "uk": "Повзунок гойдається сам. Натисніть «Стоп» у потрібний момент.",
        "ru": "Ползунок качается сам. Нажмите «Стоп» в нужный момент.",
    },
    "Stopped at {value}%": {
        "uk": "Зупинився на {value}%",
        "ru": "Остановился на {value}%",
    },
    "Swing again": {
        "uk": "Гойдати знову",
        "ru": "Качать снова",
    },
    "📢 Advertisement": {
        "uk": "📢 Реклама",
        "ru": "📢 Реклама",
    },
    "⚙ Settings you will never need": {
        "uk": "⚙ Налаштування, які вам ніколи не знадобляться",
        "ru": "⚙ Настройки, которые вам никогда не понадобятся",
    },
    "📋 Terms of use": {
        "uk": "📋 Умови використання",
        "ru": "📋 Условия использования",
    },
    "The slider hides behind one of the cards. Click a card to look behind it: the one that giggles is a good guess.": {
        "uk": "Повзунок ховається за однією з карток. Клацніть картку, щоб зазирнути за неї: та, що хихикає, найкращий здогад.",
        "ru": "Ползунок прячется за одной из карточек. Нажмите на карточку, чтобы заглянуть за неё: та, что хихикает, лучшая догадка.",
    },
    "All ways": {
        "uk": "Усі способи",
        "ru": "Все способы",
    },
    "Usual slider back": {
        "uk": "Повернути звичайний повзунок",
        "ru": "Вернуть обычный ползунок",
    },
    "Takes the star off: the usual volume slider comes back.": {
        "uk": "Знімає зірочку: звичайний повзунок гучності повертається.",
        "ru": "Снимает звёздочку: обычный ползунок громкости возвращается.",
    },
    "The main way to set the volume, in place of the slider": {
        "uk": "Основний спосіб змінювати гучність, на місці повзунка",
        "ru": "Основной способ менять громкость, на месте ползунка",
    },
    "Close (Esc)": {
        "uk": "Закрити (Esc)",
        "ru": "Закрыть (Esc)",
    },
    "Nobody here 🙈": {
        "uk": "Тут нікого 🙈",
        "ru": "Тут никого 🙈",
    },
    "Found it: {value}%": {
        "uk": "Знайшли: {value}%",
        "ru": "Нашли: {value}%",
    },
    "An ordinary slider. Almost.": {
        "uk": "Звичайний повзунок. Майже.",
        "ru": "Обычный ползунок. Почти.",
    },
    "Yes, help me": {
        "uk": "Так, допоможи",
        "ru": "Да, помоги",
    },
    "No": {
        "uk": "Ні",
        "ru": "Нет",
    },
    "Don't show again": {
        "uk": "Більше не показувати",
        "ru": "Больше не показывать",
    },
    "I promised not to show up, but you clearly need help with the volume.": {
        "uk": "Я обіцяв не з’являтися, але вам явно потрібна допомога з гучністю.",
        "ru": "Я обещал не появляться, но вам явно нужна помощь с громкостью.",
    },
    "It looks like you're trying to change the volume. Would you like help?": {
        "uk": "Схоже, ви намагаєтеся змінити гучність. Допомогти?",
        "ru": "Похоже, вы пытаетесь изменить громкость. Помочь?",
    },
    "The helper set {value}%: most people like it": {
        "uk": "Помічник поставив {value}%: так подобається більшості",
        "ru": "Помощник поставил {value}%: так нравится большинству",
    },
    "The helper promised not to show up again": {
        "uk": "Помічник пообіцяв більше не з’являтися",
        "ru": "Помощник пообещал больше не появляться",
    },
    "The volume is how many boxes are ticked. There is no Select all button.": {
        "uk": "Гучність дорівнює кількості галочок. Кнопки «Вибрати все» немає.",
        "ru": "Громкость равна количеству галочек. Кнопки «Выбрать все» нет.",
    },
    "Ticked: {count}": {
        "uk": "Позначено: {count}",
        "ru": "Отмечено: {count}",
    },
    "{count} boxes ticked": {
        "uk": "Галочок: {count}",
        "ru": "Галочек: {count}",
    },
    "Roulette": {
        "uk": "Рулетка",
        "ru": "Рулетка",
    },
    "Catapult": {
        "uk": "Катапульта",
        "ru": "Катапульта",
    },
    "Binary": {
        "uk": "Двійкова",
        "ru": "Двоичная",
    },
    "Dial": {
        "uk": "Диск",
        "ru": "Диск",
    },
    "Level": {
        "uk": "Рівень",
        "ru": "Уровень",
    },
    "Snake": {
        "uk": "Змійка",
        "ru": "Змейка",
    },
    "Captcha": {
        "uk": "Капча",
        "ru": "Капча",
    },
    "Spin!": {
        "uk": "Крутити!",
        "ru": "Крутить!",
    },
    "Spinning…": {
        "uk": "Крутиться…",
        "ru": "Крутится…",
    },
    "Spin the wheel: the volume is wherever it stops.": {
        "uk": "Крутіть колесо: гучність буде там, де воно зупиниться.",
        "ru": "Крутите колесо: громкость будет там, где оно остановится.",
    },
    "The wheel says {value}%": {
        "uk": "Колесо каже: {value}%",
        "ru": "Колесо говорит: {value}%",
    },
    "It landed on": {
        "uk": "Випало",
        "ru": "Выпало",
    },
    "Pull the stone back and let go: the volume is where it lands.": {
        "uk": "Відтягніть камінь і відпустіть: гучність буде там, де він упаде.",
        "ru": "Оттяните камень и отпустите: громкость будет там, где он упадёт.",
    },
    "Wheee…": {
        "uk": "Ууууу…",
        "ru": "Ууууу…",
    },
    "Over the edge! That's 100%": {
        "uk": "Перелетів! Це 100%",
        "ru": "Перелёт! Это 100%",
    },
    "It fell at your feet: 0%": {
        "uk": "Упав під ноги: 0%",
        "ru": "Упал под ноги: 0%",
    },
    "It landed at {value}%": {
        "uk": "Упав на {value}%",
        "ru": "Упал на {value}%",
    },
    "Wind {arrow} {force}": {
        "uk": "Вітер {arrow} {force}",
        "ru": "Ветер {arrow} {force}",
    },
    "Flip the bits: the volume is the number they make (1011010 = 90).": {
        "uk": "Перемикайте біти: гучність — це число, яке вони складають (1011010 = 90).",
        "ru": "Переключайте биты: громкость — это число, которое они составляют (1011010 = 90).",
    },
    "Overflow! {bits} is {value}, so it stops at 100": {
        "uk": "Переповнення! {bits} — це {value}, тож зупиняємось на 100",
        "ru": "Переполнение! {bits} — это {value}, так что останавливаемся на 100",
    },
    "Volume {value}%": {
        "uk": "Гучність {value}%",
        "ru": "Громкость {value}%",
    },
    "More than 100: it stays at 100%": {
        "uk": "Більше за 100: лишається 100%",
        "ru": "Больше 100: остаётся 100%",
    },
    "Put a finger in a hole and turn it clockwise to the stop. Dial the volume digit by digit.": {
        "uk": "Вставте палець в отвір і крутіть за годинниковою стрілкою до упору. Набирайте гучність по цифрі.",
        "ru": "Вставьте палец в отверстие и крутите по часовой стрелке до упора. Набирайте громкость по цифре.",
    },
    "Put a finger in a hole and turn it clockwise to the stop.": {
        "uk": "Вставте палець в отвір і крутіть за годинниковою стрілкою до упору.",
        "ru": "Вставьте палец в отверстие и крутите по часовой стрелке до упора.",
    },
    "Dialed: {number}": {
        "uk": "Набрано: {number}",
        "ru": "Набрано: {number}",
    },
    "All the way to the stop, please": {
        "uk": "До упору, будь ласка",
        "ru": "До упора, пожалуйста",
    },
    "No such number, {number}. Connecting you to 100%": {
        "uk": "Номера {number} не існує. З’єдную зі 100%",
        "ru": "Номера {number} не существует. Соединяю со 100%",
    },
    "Calling {number}… volume {value}%": {
        "uk": "Дзвоню на {number}… гучність {value}%",
        "ru": "Звоню на {number}… громкость {value}%",
    },
    "Number": {
        "uk": "Номер",
        "ru": "Номер",
    },
    "A pause after the last digit sends the number": {
        "uk": "Пауза після останньої цифри — і номер набрано",
        "ru": "Пауза после последней цифры — и номер набран",
    },
    "Shake this window (drag it by the title), or the main window: the volume is where the bubble stops.": {
        "uk": "Потрусіть це вікно (тягніть за заголовок) або головне: гучність там, де зупиниться бульбашка.",
        "ru": "Потрясите это окно (тяните за заголовок) или главное: громкость там, где остановится пузырёк.",
    },
    "The bubble stopped at {value}%": {
        "uk": "Бульбашка зупинилась на {value}%",
        "ru": "Пузырёк остановился на {value}%",
    },
    "Shake the window!": {
        "uk": "Потрусіть вікно!",
        "ru": "Потрясите окно!",
    },
    "Arrows or WASD. Each piece is 5% of volume; a wall or your own tail means silence.": {
        "uk": "Стрілки або WASD. Кожен шматочок — 5% гучності; стіна чи власний хвіст — тиша.",
        "ru": "Стрелки или WASD. Каждый кусочек — 5% громкости; стена или свой хвост — тишина.",
    },
    "Go! Length {length}": {
        "uk": "Поїхали! Довжина {length}",
        "ru": "Поехали! Длина {length}",
    },
    "Yum! Length {length}: volume {value}%": {
        "uk": "Ням! Довжина {length}: гучність {value}%",
        "ru": "Ням! Длина {length}: громкость {value}%",
    },
    "Bang! The snake crashed: silence. An arrow starts again.": {
        "uk": "Бах! Змійка врізалась: тиша. Стрілка — і знову.",
        "ru": "Бах! Змейка врезалась: тишина. Стрелка — и снова.",
    },
    "Length {length} = {value}%": {
        "uk": "Довжина {length} = {value}%",
        "ru": "Длина {length} = {value}%",
    },
    "Silence. An arrow starts again": {
        "uk": "Тиша. Стрілка — і знову",
        "ru": "Тишина. Стрелка — и снова",
    },
    "Press an arrow to start": {
        "uk": "Натисніть стрілку, щоб почати",
        "ru": "Нажмите стрелку, чтобы начать",
    },
    "Prove you are not a robot to make it louder": {
        "uk": "Доведіть, що ви не робот, щоб стало гучніше",
        "ru": "Докажите, что вы не робот, чтобы стало громче",
    },
    "Answer": {
        "uk": "Відповідь",
        "ru": "Ответ",
    },
    "Louder +10": {
        "uk": "Гучніше +10",
        "ru": "Громче +10",
    },
    "Quieter −10 (no questions asked)": {
        "uk": "Тихіше −10 (без питань)",
        "ru": "Тише −10 (без вопросов)",
    },
    "The louder it already is, the harder the sum.": {
        "uk": "Що гучніше вже зараз, то складніший приклад.",
        "ru": "Чем громче уже сейчас, тем сложнее пример.",
    },
    "Type the answer first": {
        "uk": "Спершу введіть відповідь",
        "ru": "Сначала введите ответ",
    },
    "Correct! You are probably not a robot: +10": {
        "uk": "Правильно! Ви, мабуть, не робот: +10",
        "ru": "Верно! Вы, похоже, не робот: +10",
    },
    "Wrong, it was {answer}. Robots get quieter: −5": {
        "uk": "Ні, було {answer}. Роботам тихіше: −5",
        "ru": "Неверно, было {answer}. Роботам тише: −5",
    },
    "Quieter needs no proof": {
        "uk": "Тихіше можна без доказів",
        "ru": "Тише можно без доказательств",
    },
    "Shooting gallery": {
        "uk": "Тир",
        "ru": "Тир",
    },
    "Dice": {
        "uk": "Кості",
        "ru": "Кости",
    },
    "Slots": {
        "uk": "Слоти",
        "ru": "Слоты",
    },
    "Scales": {
        "uk": "Терези",
        "ru": "Весы",
    },
    "Haggling": {
        "uk": "Торг",
        "ru": "Торг",
    },
    "In words": {
        "uk": "Словами",
        "ru": "Прописью",
    },
    "Installer": {
        "uk": "Інсталятор",
        "ru": "Установщик",
    },
    "Shoot a target: the volume is the number you hit.": {
        "uk": "Стріляйте по мішені: гучність дорівнює числу, в яке влучили.",
        "ru": "Стреляйте по мишени: громкость равна числу, в которое попали.",
    },
    "Bullseye! {value}%": {
        "uk": "Влучно! {value}%",
        "ru": "Попал! {value}%",
    },
    "Into the wall": {
        "uk": "У стіну",
        "ru": "В стенку",
    },
    "Pew… miss": {
        "uk": "Пиу… мимо",
        "ru": "Пиу… мимо",
    },
    "Throw two dice: the volume is their sum times 8.": {
        "uk": "Киньте два кубики: гучність дорівнює їхній сумі, помноженій на 8.",
        "ru": "Бросьте два кубика: громкость равна их сумме, умноженной на 8.",
    },
    "Roll": {
        "uk": "Кинути",
        "ru": "Бросить",
    },
    "Rattle rattle…": {
        "uk": "Тарах-тарах…",
        "ru": "Тарах-тарах…",
    },
    "Two sixes! {value}%": {
        "uk": "Дві шістки! {value}%",
        "ru": "Две шестёрки! {value}%",
    },
    "Snake eyes: {value}%": {
        "uk": "Дві одиниці: {value}%",
        "ru": "Две единицы: {value}%",
    },
    "{one} + {two} = {sum}, times 8 is {value}%": {
        "uk": "{one} + {two} = {sum}, помножити на 8 буде {value}%",
        "ru": "{one} + {two} = {sum}, умножить на 8 будет {value}%",
    },
    "Sum × 8": {
        "uk": "Сума × 8",
        "ru": "Сумма × 8",
    },
    "Pull the lever. The first two reels are the number; 🍋 −10, ⭐ +10, 💎 is 100.": {
        "uk": "Смикніть важіль. Перші два барабани дають число; 🍋 −10, ⭐ +10, 💎 — це 100.",
        "ru": "Дёрните рычаг. Первые два барабана дают число; 🍋 −10, ⭐ +10, 💎 — это 100.",
    },
    "Brrrrr…": {
        "uk": "Дррррр…",
        "ru": "Дррррр…",
    },
    "Jackpot! 💎 means 100%": {
        "uk": "Джекпот! 💎 — це 100%",
        "ru": "Джекпот! 💎 — это 100%",
    },
    "A pair! {value}%": {
        "uk": "Пара! {value}%",
        "ru": "Пара! {value}%",
    },
    "The reels say {value}%": {
        "uk": "Барабани кажуть {value}%",
        "ru": "Барабаны говорят {value}%",
    },
    "Put weights on the pan: the volume is what they weigh. Click one again to take it off.": {
        "uk": "Кладіть гирі на шальку: гучність дорівнює їхній вазі. Ще один клік знімає гирю.",
        "ru": "Кладите гири на чашу: громкость равна их весу. Ещё одно нажатие снимает гирю.",
    },
    "On the pan: {weight} kg. Weighing…": {
        "uk": "На шальці {weight} кг. Зважую…",
        "ru": "На чаше {weight} кг. Взвешиваю…",
    },
    "{weight} kg! The scales go off the scale: 100%": {
        "uk": "{weight} кг! Терези зашкалило: 100%",
        "ru": "{weight} кг! Весы зашкалило: 100%",
    },
    "It weighs {weight} kg: volume {weight}%": {
        "uk": "Важить {weight} кг: гучність {weight}%",
        "ru": "Весит {weight} кг: громкость {weight}%",
    },
    "{weight} kg": {
        "uk": "{weight} кг",
        "ru": "{weight} кг",
    },
    "A bit more!": {
        "uk": "Ще трохи!",
        "ru": "Ещё чуть-чуть!",
    },
    "Welcome! Volume, fresh today. How much would you like?": {
        "uk": "Вітаю! Гучність, сьогоднішня, свіжа. Скільки вам?",
        "ru": "Здравствуйте! Громкость, свежая, сегодняшняя. Сколько вам?",
    },
    "Ask for a level. Louder costs some haggling; quieter he gives away.": {
        "uk": "Попросіть рівень. Гучніше доведеться виторгувати, тихіше продавець віддає задарма.",
        "ru": "Попросите уровень. Громче придётся выторговать, тише продавец отдаёт даром.",
    },
    "I want {value}%": {
        "uk": "Хочу {value}%",
        "ru": "Хочу {value}%",
    },
    "Deal at {value}%": {
        "uk": "Беру {value}%",
        "ru": "Беру {value}%",
    },
    "Quieter? Take it, it's free: {value}%": {
        "uk": "Тихіше? Беріть задарма: {value}%",
        "ru": "Тише? Берите даром: {value}%",
    },
    "Quieter costs nothing": {
        "uk": "Тихіше нічого не коштує",
        "ru": "Тише ничего не стоит",
    },
    "{ask}%? Too much. I can do {offer}%, just for you.": {
        "uk": "{ask}%? Забагато. Можу {offer}%, тільки для вас.",
        "ru": "{ask}%? Многовато. Могу {offer}%, только для вас.",
    },
    "You insult me! Now it's {offer}%, take it or leave it.": {
        "uk": "Ви мене ображаєте! Тепер {offer}%, берете чи ні.",
        "ru": "Вы меня обижаете! Теперь {offer}%, берёте или нет.",
    },
    "Fine, fine! {offer}%, you are ruining me.": {
        "uk": "Гаразд, гаразд! {offer}%, ви мене розорите.",
        "ru": "Ладно, ладно! {offer}%, вы меня разорите.",
    },
    "My children need to eat… {offer}%.": {
        "uk": "Мені дітей годувати… {offer}%.",
        "ru": "Мне детей кормить… {offer}%.",
    },
    "Only because I like you: {offer}%.": {
        "uk": "Тільки тому, що ви мені подобаєтеся: {offer}%.",
        "ru": "Только потому, что вы мне нравитесь: {offer}%.",
    },
    "Hmm… {offer}%, and not a percent more.": {
        "uk": "Гм… {offer}%, і ні відсотком більше.",
        "ru": "Хм… {offer}%, и ни процентом больше.",
    },
    "Deal! {value}% is yours. Come again.": {
        "uk": "Домовилися! {value}% ваші. Заходьте ще.",
        "ru": "По рукам! {value}% ваши. Заходите ещё.",
    },
    "Bought {value}%": {
        "uk": "Куплено {value}%",
        "ru": "Куплено {value}%",
    },
    "Volume shop": {
        "uk": "Лавка гучності",
        "ru": "Лавка громкости",
    },
    "Say “one hundred”, not just “hundred”": {
        "uk": "Пишіть «one hundred», а не просто «hundred»",
        "ru": "Пишите «one hundred», а не просто «hundred»",
    },
    "Write the volume in words": {
        "uk": "Напишіть гучність словами",
        "ru": "Напишите громкость словами",
    },
    "No digits! Only words, like a proper letter.": {
        "uk": "Жодних цифр! Тільки словами, як у справжньому листі.",
        "ru": "Никаких цифр! Только словами, как в настоящем письме.",
    },
    "Spelling mistake: “{word}”. Did you mean “{right}”?": {
        "uk": "Помилка в слові «{word}». Може, «{right}»?",
        "ru": "Ошибка в слове «{word}». Может, «{right}»?",
    },
    "There is no such number as “{word}”": {
        "uk": "Числа «{word}» не існує",
        "ru": "Числа «{word}» не существует",
    },
    "Numbers aren't written like that": {
        "uk": "Числа так не пишуть",
        "ru": "Числа так не пишут",
    },
    "For example: {example}": {
        "uk": "Наприклад: {example}",
        "ru": "Например: {example}",
    },
    "Set": {
        "uk": "Встановити",
        "ru": "Установить",
    },
    "Write the volume out in words. Digits are not accepted, and neither are typos.": {
        "uk": "Напишіть гучність словами. Цифри не приймаються, помилки теж.",
        "ru": "Напишите громкость прописью. Цифры не принимаются, ошибки тоже.",
    },
    "The volume now: {words}": {
        "uk": "Зараз гучність: {words}",
        "ru": "Сейчас громкость: {words}",
    },
    "Accepted: {words}. Beautifully written.": {
        "uk": "Прийнято: {words}. Гарно написано.",
        "ru": "Принято: {words}. Красиво написано.",
    },
    "Unpacking the decibels…": {
        "uk": "Розпаковую децибели…",
        "ru": "Распаковываю децибелы…",
    },
    "Checking the percent signs…": {
        "uk": "Перевіряю знаки відсотка…",
        "ru": "Проверяю знаки процента…",
    },
    "Registering the new volume with the system…": {
        "uk": "Реєструю нову гучність у системі…",
        "ru": "Регистрирую новую громкость в системе…",
    },
    "Tuning the speakers…": {
        "uk": "Налаштовую динаміки…",
        "ru": "Настраиваю динамики…",
    },
    "Removing the old volume…": {
        "uk": "Видаляю стару гучність…",
        "ru": "Удаляю старую громкость…",
    },
    "Almost done…": {
        "uk": "Майже готово…",
        "ru": "Почти готово…",
    },
    "About 3 minutes left": {
        "uk": "Лишилося близько 3 хвилин",
        "ru": "Осталось около 3 минут",
    },
    "About 1 minute left": {
        "uk": "Лишилося близько хвилини",
        "ru": "Осталось около минуты",
    },
    "About 12 minutes left": {
        "uk": "Лишилося близько 12 хвилин",
        "ru": "Осталось около 12 минут",
    },
    "About 4 seconds left": {
        "uk": "Лишилося близько 4 секунд",
        "ru": "Осталось около 4 секунд",
    },
    "About 2 hours left": {
        "uk": "Лишилося близько 2 годин",
        "ru": "Осталось около 2 часов",
    },
    "Calculating the time left…": {
        "uk": "Рахую, скільки лишилося…",
        "ru": "Считаю, сколько осталось…",
    },
    "Install": {
        "uk": "Встановити",
        "ru": "Установить",
    },
    "Cancel": {
        "uk": "Скасувати",
        "ru": "Отмена",
    },
    "Pick a level and install it. Installing takes a while, like any good installer.": {
        "uk": "Виберіть рівень і встановіть його. Встановлення трохи триває, як у будь-якого порядного інсталятора.",
        "ru": "Выберите уровень и установите его. Установка занимает время, как у любого порядочного установщика.",
    },
    "New volume: {value}%": {
        "uk": "Нова гучність: {value}%",
        "ru": "Новая громкость: {value}%",
    },
    "Installing volume {value}%…": {
        "uk": "Встановлюю гучність {value}%…",
        "ru": "Устанавливаю громкость {value}%…",
    },
    "Install cancelled. The old volume stays.": {
        "uk": "Встановлення скасовано. Лишається стара гучність.",
        "ru": "Установка отменена. Остаётся старая громкость.",
    },
    "Something went wrong. Rolling back a little…": {
        "uk": "Щось пішло не так. Трохи відкочуюсь…",
        "ru": "Что-то пошло не так. Немного откатываюсь…",
    },
    "Volume {value}% installed. A restart is not needed (this time).": {
        "uk": "Гучність {value}% встановлено. Перезавантаження не потрібне (цього разу).",
        "ru": "Громкость {value}% установлена. Перезагрузка не нужна (в этот раз).",
    },
    "Installed: {value}%": {
        "uk": "Встановлено: {value}%",
        "ru": "Установлено: {value}%",
    },
    "Why didn't you like the song?": {
        "uk": "Чому вам не сподобалася пісня?",
        "ru": "Почему вам не понравилась песня?",
    },
    "Help us get better: six short questions, then the song is skipped.": {
        "uk": "Допоможіть нам стати кращими: шість коротких питань, і пісню буде пропущено.",
        "ru": "Помогите нам стать лучше: шесть коротких вопросов, и песня будет пропущена.",
    },
    "Close (Esc): the song keeps playing": {
        "uk": "Закрити (Esc): пісня гратиме далі",
        "ru": "Закрыть (Esc): песня продолжит играть",
    },
    "Question {number} of {total}": {
        "uk": "Питання {number} з {total}",
        "ru": "Вопрос {number} из {total}",
    },
    "Next question": {
        "uk": "Наступне питання",
        "ru": "Следующий вопрос",
    },
    "Send and skip": {
        "uk": "Надіслати й пропустити",
        "ru": "Отправить и пропустить",
    },
    "What exactly didn't you like?": {
        "uk": "Що саме вам не сподобалося?",
        "ru": "Что именно вам не понравилось?",
    },
    "The tune": {
        "uk": "Мелодія",
        "ru": "Мелодия",
    },
    "The words": {
        "uk": "Слова",
        "ru": "Слова",
    },
    "That it exists at all": {
        "uk": "Сам факт її існування",
        "ru": "Сам факт её существования",
    },
    "My finger slipped": {
        "uk": "Палець зісковзнув",
        "ru": "Палец соскользнул",
    },
    "Rate the song from 1 to 10": {
        "uk": "Оцініть пісню від 1 до 10",
        "ru": "Оцените песню от 1 до 10",
    },
    "1 is the best and 10 the worst. Or the other way round: we haven't decided.": {
        "uk": "1 — найкраще, 10 — найгірше. Або навпаки: ми ще не вирішили.",
        "ru": "1 — лучше всего, 10 — хуже всего. Или наоборот: мы ещё не решили.",
    },
    "How often do you skip songs?": {
        "uk": "Як часто ви пропускаєте пісні?",
        "ru": "Как часто вы пропускаете песни?",
    },
    "Never": {
        "uk": "Ніколи",
        "ru": "Никогда",
    },
    "Sometimes": {
        "uk": "Іноді",
        "ru": "Иногда",
    },
    "Only this one": {
        "uk": "Тільки цю",
        "ru": "Только эту",
    },
    "I skip for a living": {
        "uk": "Пропускати — моя професія",
        "ru": "Пропускать — моя профессия",
    },
    "Describe your feelings": {
        "uk": "Опишіть свої почуття",
        "ru": "Опишите свои чувства",
    },
    "At least {count} characters.": {
        "uk": "Щонайменше {count} символів.",
        "ru": "Не меньше {count} символов.",
    },
    "My feelings are…": {
        "uk": "Мої почуття…",
        "ru": "Мои чувства…",
    },
    "{count} more characters": {
        "uk": "Ще символів: {count}",
        "ru": "Ещё символов: {count}",
    },
    "Would you recommend this song to a friend you don't like?": {
        "uk": "Чи порадили б ви цю пісню другові, якого не любите?",
        "ru": "Порекомендовали бы вы эту песню другу, которого не любите?",
    },
    "Yes": {
        "uk": "Так",
        "ru": "Да",
    },
    "Only on Tuesdays": {
        "uk": "Тільки по вівторках",
        "ru": "Только по вторникам",
    },
    "Are you sure you want to skip it?": {
        "uk": "Ви впевнені, що хочете її пропустити?",
        "ru": "Вы уверены, что хотите её пропустить?",
    },
    "Yes, I'm sure and I take full responsibility for my choice": {
        "uk": "Так, я впевнений і беру на себе повну відповідальність за свій вибір",
        "ru": "Да, я уверен и беру на себя полную ответственность за свой выбор",
    },
    "Fine, the song stays 🎶": {
        "uk": "Гаразд, пісня лишається 🎶",
        "ru": "Ладно, песня остаётся 🎶",
    },
    "The song ended by itself meanwhile 🙃": {
        "uk": "Пісня тим часом скінчилася сама 🙃",
        "ru": "Песня тем временем закончилась сама 🙃",
    },
    "Thank you! Your answers are very important to us 🙃": {
        "uk": "Дякуємо! Ваші відповіді дуже важливі для нас 🙃",
        "ru": "Спасибо! Ваши ответы очень важны для нас 🙃",
    },
    "Clear the queue": {
        "uk": "Очистити чергу",
        "ru": "Очистить очередь",
    },
    "Clear the queue? Tracks waiting: {count}": {
        "uk": "Очистити чергу? Треків у ній: {count}",
        "ru": "Очистить очередь? Треков в ней: {count}",
    },
    "Queue cleared, tracks removed: {count}": {
        "uk": "Чергу очищено, прибрано треків: {count}",
        "ru": "Очередь очищена, убрано треков: {count}",
    },
    "Repeat: {label}": {
        "uk": "Повтор: {label}",
        "ru": "Повтор: {label}",
    },
    "Show or change the volume": {
        "uk": "Показати або змінити гучність",
        "ru": "Показать или изменить громкость",
    },
    "Start the music first.": {
        "uk": "Спершу увімкніть музику.",
        "ru": "Сначала включите музыку.",
    },
    "The new volume, from 0 to 100": {
        "uk": "Нова гучність, від 0 до 100",
        "ru": "Новая громкость, от 0 до 100",
    },
    "The queue is already empty.": {
        "uk": "Черга вже порожня.",
        "ru": "Очередь уже пуста.",
    },
    "Unknown repeat mode.": {
        "uk": "Невідомий режим повтору.",
        "ru": "Неизвестный режим повтора.",
    },
    "🔊 Volume: {percent}%": {
        "uk": "🔊 Гучність: {percent}%",
        "ru": "🔊 Громкость: {percent}%",
    },
    "Repeat: off. Click to repeat the track": {
        "uk": "Повтор: вимкнено. Натисніть, щоб повторювати трек",
        "ru": "Повтор: выключен. Нажмите, чтобы повторять трек",
    },
    "Repeat: the track. Click to repeat the queue": {
        "uk": "Повтор: трек. Натисніть, щоб повторювати чергу",
        "ru": "Повтор: трек. Нажмите, чтобы повторять очередь",
    },
    "Repeat: the queue. Click to turn it off": {
        "uk": "Повтор: черга. Натисніть, щоб вимкнути",
        "ru": "Повтор: очередь. Нажмите, чтобы выключить",
    },
    "Only Spotify tracks, albums and playlists can be played (not artists or podcasts). Send a link to a track, an album or a playlist.": {
        "uk": "Грати можна лише треки, альбоми й плейлисти Spotify (не виконавців і не подкасти). Надішліть посилання на трек, альбом або плейлист.",
        "ru": "Играть можно только треки, альбомы и плейлисты Spotify (не исполнителей и не подкасты). Пришлите ссылку на трек, альбом или плейлист.",
    },
    "Could not read the tracks of this Spotify album. Send them one by one.": {
        "uk": "Не вдалося прочитати треки цього альбому Spotify. Надішліть їх по одному.",
        "ru": "Не получилось прочитать треки этого альбома Spotify. Пришлите их по одному.",
    },
    "Could not read the tracks of this Spotify playlist: it may be private. Make it public, or send the tracks one by one.": {
        "uk": "Не вдалося прочитати треки цього плейлиста Spotify: можливо, він закритий. Зробіть його відкритим або надішліть треки по одному.",
        "ru": "Не получилось прочитать треки этого плейлиста Spotify: возможно, он закрытый. Сделайте его открытым или пришлите треки по одному.",
    },
    "Could not read this track on Spotify. Type its name instead.": {
        "uk": "Не вдалося прочитати цей трек у Spotify. Напишіть його назву.",
        "ru": "Не получилось прочитать этот трек в Spotify. Напишите его название.",
    },
    "This Spotify track was not found on YouTube.": {
        "uk": "Цей трек зі Spotify не знайшовся на YouTube.",
        "ru": "Этот трек из Spotify не нашёлся на YouTube.",
    },
}
