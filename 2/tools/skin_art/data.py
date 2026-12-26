"""Sample data shown in every mockup (made up, plausible for a friends' server)."""

from kit import cover

NOW = {"title": "Группа крови", "artist": "Кино", "elapsed": "1:47", "total": "4:46", "pos": 107 / 286}
NOW_COVER = cover(3, 600)
CHANNEL = "Общий"
VOLUME = 72
BOT_NAME = "MusicBot#4821"
SERVER = "Ламповая"

QUEUE = [
    ("Instant Crush", "Daft Punk", "5:37", 6),
    ("Хочешь?", "Земфира", "3:44", 8),
    ("Blinding Lights", "The Weeknd", "3:20", 2),
    ("Do I Wanna Know?", "Arctic Monkeys", "4:32", 7),
    ("Выхода нет", "Сплин", "3:54", 4),
    ("Numb", "Linkin Park", "3:07", 9),
    ("Midnight City", "M83", "4:03", 1),
    ("Звезда по имени Солнце", "Кино", "3:45", 10),
]
QUEUE_TOTAL = 14
QUEUE_COVERS = {seed: cover(seed, 200) for *_, seed in QUEUE}

HISTORY = [
    ("Smells Like Teen Spirit", "Nirvana", 11),
    ("Батарейка", "Жуки", 5),
    ("Take On Me", "a-ha", 0),
    ("Кукла колдуна", "Король и Шут", 7),
    ("Get Lucky", "Daft Punk", 6),
]
HISTORY_COVERS = {seed: cover(seed + 20, 200) for *_, seed in HISTORY}
PLAYLISTS = [("Пятничный вечер", 23, 12), ("Рок на кухне", 41, 13), ("Спокойное", 17, 14)]
PLAYLIST_COVERS = {seed: cover(seed, 200) for *_, seed in PLAYLISTS}

EVENTS = [
    ("21:04", "Бот подключился к Discord как MusicBot#4821", "ok"),
    ("21:05", "Аня: /play группа крови", "info"),
    ("21:05", "Играет «Группа крови» в канале Общий", "info"),
    ("21:06", "Добавлено в очередь: 8 треков из плейлиста", "info"),
    ("21:09", "YouTube попросил подождать, повтор через 5 с", "warn"),
]
