# Music Bot

A Discord music bot that plays music in a voice channel by name or link. It is meant for a small
group sharing one server: the bot runs on the computer of whoever is online, not on a rented
server. YouTube works more reliably from a home IP address.

- `/play` with a track name or a link: YouTube, SoundCloud, playlists, live streams and anything
  else [yt-dlp](https://github.com/yt-dlp/yt-dlp) supports.
- Queue, previous and next, pause, repeat the track or the queue, shuffle, and buttons under the
  "Now playing" message (when chat posts are on, see below).
- A window with a start button, so nobody needs the command line. From the window you can also
  paste a link or search for a song, see the cover and the progress of the current track, jump
  in it, change the volume, and reorder the queue by dragging.
- A separate client `MusicBot.exe`: one file with the token inside and one "Start music" button.
- The bot never runs on two computers at once: the program sees who is already running it and can
  take it over. The bot's status in Discord shows whose computer plays ("Hosted by Anna").
- Interface in English, Ukrainian or Russian, with an EN / UA / RU switch in the window.

## Client MusicBot.exe: how to use it

1. Get `MusicBot.exe` from the bot owner and run it. If Windows warns about a file from the
   internet, click "More info" → "Run anyway".
2. On the first start the program downloads everything it needs. This needs internet and takes a
   few minutes.
3. The program asks for your name: others see it while the music plays through your computer.
4. Press **Start music**. If someone else has already started it, the program says so: just join
   the voice channel. **Take over the bot** moves the bot to your computer.
5. Join a voice channel and type `/play` and a song name or link in the chat.

While the music runs through your computer, the **Playback** card in the window works too:

- **Now playing:** the cover, the title and the progress bar. Click or drag the bar to jump in the
  track (not for live streams). The slider next to 🔊 sets the volume; it stays for the next tracks.
- **⏮ ⏸ ⏭:** the previous track, pause or resume, and skip.
- **The field:** paste a link and press **Play now** or **Add to queue** (Enter adds it). Type a
  song name and press **Search** (or Enter) to see about five matches, then press **Play** or
  **Add** next to the one you want. If the bot is not in a voice channel yet, pick one from the
  list (channels with people in them come first). A link dragged from the browser onto the
  window goes into the queue too.
- **Up next:** the queue, with a cover on every row. Drag a row to move it, press × to remove
  it, and press the crossed arrows to shuffle it. The two arrows in a loop are the repeat: one
  click repeats the track (a 1 beside the arrows), the next the whole queue, the next turns it
  off. The bin clears the queue after a question; the current track plays on.

When the bot skips a track it can't play (an 18+ video, a deleted or private one), the window says
which track and why. If YouTube asks to sign in, the **YouTube cookies** link under "How to listen"
takes the cookies from Firefox, as described in [YouTube cookies](#youtube-cookies).

On a computer that does not host the bot the card is disabled: use `/play` in Discord there.

If you close the window while music is playing, the program goes to the icon next to the clock.
To turn everything off, use **Quit** in the window or **Quit the program** in the icon menu. The
program updates itself when it starts.

## For the bot owner

### First start

1. Build `MusicBot.exe` (once, and again after changing the launcher):
   `powershell -ExecutionPolicy Bypass -File launcher\build.ps1`.
   Only Windows is needed: the C# compiler comes with .NET Framework. If there is no icon yet,
   run `uv run python tools\make_icon.py` first.
2. Run `MusicBot.exe` from the project folder. On the first start it downloads
   [uv](https://docs.astral.sh/uv/), Python and the libraries into `.venv`.
3. While no token is saved, the window opens **Setup steps**: the token (with where to get it:
   <https://discord.com/developers/applications> → New Application → Bot → Reset Token), the
   invite to your server, YouTube cookies (optional) and the start. The **Setup steps** button
   in the sidebar opens them again later. Everything there is also on the Settings and Bot pages, and the name others see is set on the
   Settings page.

To make sure nobody else can add the bot to their server: in the application settings, on the
Installation tab choose Install Link → None, and on the Bot tab turn off Public Bot.

### Pages of the window

| Page | What it has |
|---|---|
| Bot | Start and stop, who hosts the bot now, Take over the bot, the self-check, Playback (current track, seek, volume, link and search, queue), recently played and saved playlists, invite link, logs |
| Settings | Token, the name others see, whether and when to leave the channel, start on open, media keys, YouTube cookies (from Firefox or a file), appearance |
| Client exe | How your `MusicBot.exe` and the client one differ; repository, branch, gift track, Build client exe |
| Transfer | A zip archive to move the bot to another computer, desktop shortcut |

The language switch (EN / UA / RU) is in the sidebar of the main window and at the top of the
client window. The choice is saved as `LANGUAGE` in `.env`.

The look is chosen under **Appearance** on the Settings page (in the client window: the
**Appearance** link at the bottom): dark, light or as in Windows (it follows Windows when you
switch it there), and one of six accent colors for buttons and highlights. It changes at once
and is saved as `THEME` and `ACCENT` in `.env`.

Above them is the **skin**: a whole look for both windows. Standard is the look above; the
others are Stage, Air, Bento, Hi-Fi deck and Synthwave, each with its own
colors (the dark/light and accent choice then waits for the standard skin). The skin is saved
as `SKIN` in `.env`. The skin pictures are drawn by `tools/skin_art` (see its README).

In the player views two skins also draw their own parts. **Hi-Fi deck** shows the track on an
amber display with two VU meters (they swing with the music's rhythm; the window doesn't hear the
sound itself), a progress bar of lit segments, square metal keys and a volume knob (drag around
it, or use the arrow keys when it has focus). **Synthwave** puts a moving sunset behind the
track (the floor runs toward you, the stars twinkle and the sun glows) and shows the volume as
rising bars. In both, the menu and the card titles are in capitals.

The sunset moves only while the window is on the screen: it stops when the window is minimized
or hidden in the tray. On a slow computer it draws fewer frames a second by itself.
**Animate the background** (shown in Appearance with the Synthwave skin) keeps it still; it is
saved as `ANIMATION=false` in `.env`.

**Playback view** in the same place sets how the music part of both windows looks:

- **Player** (the default) is laid out like a music app: the cover on the left, the track, the
  progress bar and the buttons beside it, then the queue and "Add music" in two columns, with the
  recent tracks and playlists under "Add music". The queue and the library reach down to the
  bottom of the window, and the cover grows with a wide window.
- **Compact** keeps everything in one column: a big cover with the track and buttons under it.
- **Classic** puts everything in one small card.

Picking a view also gives the window that view's size, and each view has its own smallest size,
so making the window smaller can't squeeze the cards. The Player view has no largest size: it can
be maximized to fill any screen (the track and the progress bar then stay a comfortable length).
Compact and Classic are narrow views with a largest size, so Windows greys out their Maximize
button:

| View | Music Bot (client) window | Main window |
| --- | --- | --- |
| Player | 1200 × 860; from 1000 × 680, maximizes | 1440 × 900; from 1240 × 720, maximizes |
| Compact | 580 × 900; from 500 × 700 up to 760 × 1320 | 1040 × 880; from 900 × 640 up to 1240 × 1320 |
| Classic | 560 × 860; from 480 × 600 up to 760 × 1320 | 1040 × 860; from 880 × 600 up to 1240 × 1320 |

On a smaller screen the window keeps within it, and when a language or skin needs a wider card
the smallest width grows to fit it. The voice channel list (and the lists on the Log page) don't
change when the mouse wheel turns over them: the wheel scrolls the page.

It is saved as `LAYOUT` in `.env`. In both player views the bot's state on the Bot page is one
line across the top, with "Check" and "Start bot" beside it. While the volume slider is dragged,
the bot hears the new level as it moves.

### Experimental version

The **Experimental version** box at the bottom of the window (under the cards in the client
window, under the menu in the main window) swaps in absurd but fun controls. It is off by
default; untick it and everything is as before. It is saved as `EXPERIMENTAL=true` in `.env`.

- **Odd ways to set the volume**: click the volume level beside the volume control (or the 🧪
  under the box) to open a small window with twenty-one of them, in three rows of tabs:
  - toys: a roulette wheel, a catapult (pull the stone back; the wind changes each time), seven
    bit switches (1011010 is 90), a rotary phone dial (a pause after the last digit sends the
    number), a spirit level (shake that window or the main one and the bubble rolls) and a snake
    (each piece is 5%; a wall or its own tail means silence);
  - games: a shooting gallery (the target you hit is the volume), two dice (their sum times 8),
    a slot machine (the first two reels are the number; 🍋 −10, ⭐ +10, 💎 is 100), scales (put
    weights on the pan) and a shopkeeper who haggles over every percent (quieter is free);
  - torments: a captcha (louder levels get harder sums), the volume written out in words with a
    spelling check, and an installer that "installs" the new level with a progress bar that
    lies about the time left and sometimes rolls back (a few seconds in fact);
  - a volume exchange: the volume is a share on a made-up market (a candle chart, an order
    book, a tape of deals). Buy a lot and it gets louder, sell one and it gets quieter; every
    deal takes 2%, the news moves the price ("the neighbour downstairs is unhappy"), an expert
    is always wrong, and a debt with nothing to cover it ends in a margin call that sells all
    the volume. The money exists only in that window;
  - a volume farm: plant seeds in four beds (a quiet radish gives 10–30%, a carrot 40–60%, a
    loud pumpkin 70–100%), water them (dry soil stops the growth) and harvest the volume once
    ripe, about 40 seconds of watered growth later. The beds keep growing while that window is
    closed, and a ripe crop left for a minute rots;
  - plainly awkward controls: a + and a − in opposite corners that swap places after every
    press, a slider that swings by itself until Stop is pressed, a slider that hides behind one
    of three cards (a click slides a card aside to look; the one it hides behind giggles now
    and then, and once found it moves on), a helper
    who pops up over the slider at every touch to offer help (and still does after "don't show
    again"), and a hundred boxes to tick, the volume being how many are ticked (no "tick all").

  The ☆ beside the level marks the open way as the main one (★): it is drawn in the main window
  in place of the volume slider and works right there (in a drawn look with no room in the
  row, as a card of its own just under the track), and its tab moves first.
  **Usual slider back** under the way (or taking the star off, or unticking the experimental
  version) brings the slider back. It is saved as `EXPERIMENT_FAVORITE` in `.env`. The window
  closes with its ✕ or Esc. The odd ways work
  with no music too: while the bot is not running on this computer, the level they pick is kept
  (⏳ beside it) and sent, the same careful way, as soon as the bot starts.
- **Runaway Next**: the Next button jumps away from the mouse with a speech bubble. After six
  escapes it gets tired and lets itself be pressed for a few seconds; it walks home when left
  alone. With nothing playing it still runs, and only says there is nothing to skip.
- **Skip survey**: once caught, Next asks "Why didn't you like the song?" first: six questions,
  one at a time (a rating from 1 to 10, feelings in at least 20 characters, a box that takes
  full responsibility...), and the song is skipped only when they are sent. The ✕ or Esc
  closes the survey and the song plays on; if it ended meanwhile, the next one isn't skipped.
  Nothing answered is kept. The media keys and the tray menu skip as usual.
- **Chewing-gum track bar**: dragging the track bar stretches a strand of gum; the point moves
  only part of the way and the gum springs back when let go.

For your ears the volume never jumps up there: louder goes up smoothly, at most 30% a second, while
quieter is at once. The usual volume slider and all other buttons keep working.

### Client MusicBot.exe

The code lives in a public GitHub repository, and the others get a single file. On the first start
it downloads the code from the repository into `%LOCALAPPDATA%\MusicBot\app`, and on later starts it
updates the code if the repository has a newer commit. There is no need to send a new exe after
every change.

The update runs only when MusicBot.exe starts the program. If the window is still open (also
when it sits in the tray), a new start only shows that window. So the window asks GitHub itself,
on start and every 30 minutes, and shows the result in its **Program version** card: the
version, the commit and when it was installed. When GitHub has a newer commit, **Update and
restart** closes the window and starts MusicBot.exe, which installs the new code. The main window
shows the same version in its title, and `bot.log` has it on every start. An update keeps `.env`
(token, language, skin), the cookies and `logs`.

1. Create a **public** repository and upload the contents of the project folder to its root (so
   that `pyproject.toml` is at the root). Commit `uv.lock` too (it appears in the folder after the
   first start): with it everyone gets the same library versions.
2. Open the **Client exe** page. It explains how this file differs from yours, checks that a
   token is saved and that the launcher has been built, and shows what is missing. Enter the
   repository as `owner/name` (and a branch if it isn't `main`), then press **Build client exe**.
   The program checks that the repository is public and saves the file to `dist\MusicBot.exe`;
   **Show in folder** opens it.

   **Gift for the Ukrainian interface** on the same page takes a link or a song name. When the
   window is in Ukrainian, a gift box shows in the sidebar of this window and next to the language
   switch of the client's, and pressing it adds that track to the queue while the music is on. It
   is saved as `GIFT_TRACK` in `.env` and sewn into the client file when it is built; leave it
   empty for no gift. Untick **Include the gift** to build without it for now: the track stays
   saved, and this window hides the gift too (`GIFT_ENABLED=false` in `.env`). The launcher puts
   the gift into the client's `.env`, so build the launcher again (`launcher\build.ps1`) before
   the first client file with a gift; the window refuses to sew a gift into an older launcher.
3. Send `dist\MusicBot.exe` to the people directly (a direct message, a cloud folder).

The same from a terminal:

```powershell
powershell -ExecutionPolicy Bypass -File launcher\build.ps1 -Client -Repo owner/name
uv run music-bot build-exe --repo owner/name   # if MusicBot.exe is already built
```

About the token:

- The token is written into the exe when it is built; it is never in the repository. `.env`,
  `cookies*.txt`, `*.dpapi`, `logs\`, `MusicBot.exe` and `dist\` are listed in `.gitignore`.
- The token in the exe is scrambled only symbolically: a text editor doesn't show it and leaked
  token scanners don't find it. This is not protection: the key is in the same file, and after
  installation the token is in plain text in `.env` on that computer. Give the exe only to people
  you trust.
- Don't publish this exe, including in GitHub Releases: if the token is found, Discord resets it.
  If the token leaks, reset it (Bot → Reset Token), save the new one in the window and build the
  exe again.

### Who hosts the bot

All copies of the program use one token. If the bot ran on two computers at once, it would answer
every command twice. So the copies coordinate through one service message in Discord:

- The bot keeps it in a direct message with the owner of the bot application, that is you. It is a
  single pinned message that is edited without notifications; you can mute it, but don't delete or
  unpin it.
- Whoever runs the bot marks the message every 20 seconds. Before starting, the program reads it
  and does not start a second copy if the bot is already running somewhere else.
- If there has been no mark for longer than a minute and a half (the computer slept or turned
  off), the bot counts as free. After a crash, the same computer can start the bot again at once.
- **Take over the bot** writes a request into the message. The bot stops gracefully on the host's
  computer and then starts on the computer that asked.
- If your direct messages from server members are closed, add `HOSTING_CHANNEL_ID=` with the ID of
  a text channel the bot can write in to `.env`, and build the client exe again. A quiet channel is
  best. In a server channel the bot can pin the message only with the Manage Messages permission;
  without it, the message is looked up among the last 1000 messages of the channel.
- If the service message can't be reached (no connection), the program warns and starts the bot
  anyway.

The main window follows the same rules. The `music-bot bot` command in a terminal does not check
them.

### YouTube cookies

Needed only when YouTube asks the bot to sign in. Each person who hosts the bot does this on their
own computer; nothing goes into the client exe.

1. Sign in to YouTube in **Firefox**, better with a spare Google account.
2. On the **Settings** page press **Take cookies from Firefox** (in the client MusicBot.exe: the
   **YouTube cookies** link under "How to listen"). If the bot is running, restart it.

What happens to the cookies:

- Only YouTube's cookies are taken from the Firefox profile used last; the other cookies of the
  Google account and of other sites stay in the browser. Firefox's database is read into memory;
  no copy of it is written to disk.
- They are encrypted with Windows (DPAPI, the key of your Windows account) and saved to
  `youtube-cookies.dpapi` in the program folder. Nothing readable is written to disk: the bot
  decrypts the file in memory when it starts and sends the cookies only to YouTube.
- The file can't be decrypted on another computer or under another Windows account, so it is
  useless if copied or leaked. Programs running under your own Windows account can decrypt it
  (that is how the bot reads it), just as they can read Firefox's own cookies.
- The file is never packed by Transfer and is listed in `.gitignore`. **Delete cookies** removes
  it.

Chrome and Edge are not supported: since 2024 they encrypt cookies so that only the browser
itself can read them on Windows. Instead you can still export cookies to a `cookies.txt` file
following the
[yt-dlp guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies) and
choose it on the Settings page; such a file is not encrypted. Cookies taken from Firefox win if
both are set.

### Moving to another computer

On the **Transfer** page press **Create archive…**, move the archive, unpack it into any folder
and run `MusicBot.exe` there. "Put the token into the archive" saves entering it again, but then
don't show that archive to anyone. Without that option the archive also leaves out the cookies
file and any client `MusicBot.exe` with the token inside (the `dist\` folder is never packed).
Cookies taken from Firefox are never packed: they can't be decrypted on another computer, so take
them again there.

### Languages

- The window, the launcher's setup window and the bot's messages in Discord are in English,
  Ukrainian or Russian. English is the default, and anything without a translation is shown in
  English.
- Page names (Bot, Settings, Client exe, Transfer) and technical names stay in English in every
  language.
- The bot's messages in Discord use the language of the computer that hosts it (`LANGUAGE` in its
  `.env`).
- Slash command descriptions follow each person's Discord app language (Ukrainian and Russian have
  translations; others see English).
- The terminal commands (`music-bot --help` and so on) are in English.
- Translations live in `src/music_bot/core/locales.py`, keyed by the English text.
  `tests/test_i18n.py` checks that every text has every translation.

## Bot commands in Discord

| Command | What it does |
|---|---|
| `/play <query>` | Plays a track or adds it to the queue. Takes a name, a track link or a playlist link |
| `/pause`, `/resume` | Pause and resume |
| `/skip` | Next track |
| `/previous` | Plays the previous track again; the current one goes back to the front of the queue |
| `/stop` | Stops the music and clears the queue |
| `/queue [page]` | Shows the queue |
| `/nowplaying` | Shows what is playing |
| `/shuffle` | Shuffles the queue |
| `/remove <number>` | Removes a track from the queue |
| `/loop <mode>` | Repeat: off, the track or the queue |
| `/volume [percent]` | Shows the volume, or sets it from 0 to 100 (the window's slider follows) |
| `/leave` | Makes the bot leave the voice channel |

By default the bot posts nothing in text chats: no "Now playing" message, no "added to the
queue" or "leaving" lines, and only the person who typed a command sees its answer (Discord needs
some answer to every command). To turn the chat posts back on, put `CHAT_MESSAGES=true` in `.env`.
Then the bot posts the "Now playing" message with Previous, Pause, Next and Stop buttons.
Music can only be controlled from the voice channel the bot is in (the Playback card in the window
of the hosting computer is the exception). The bot leaves the channel by itself when the queue has
been empty for a while or nobody is left in the channel; each of these can be turned off with its
checkbox on the Settings page, and its time is set next to it. Spotify links work too (a track,
an album or a public playlist): Spotify gives out no sound, so the bot reads the track names from
Spotify's open page, with no account, and plays each track from YouTube.

**A link in a message.** Anyone can send the bot a link in a direct message, or post a link on the
server with the bot mentioned (`@Music Bot https://…`), and the track goes into the queue. On the
server it goes to where the bot plays there, or the bot joins the sender's voice channel. In a
direct message it goes to the server where the sender sits in a voice channel, or to the one place
the bot plays now; if neither, it is not added. At most 5 links per message; a link that doesn't
open is skipped and the others still go in. In a direct message the bot always answers in words:
the track's place in the queue ("Added at place 4: …", or "Playing now: …"), for a playlist or
several links how many were added and which places they took, and how many links were skipped;
or why nothing was added. On a server it answers with a reaction, 🎶 when it queued the track and
⚠️ when it couldn't (the reason is in the bot's log), and with a reply only when
`CHAT_MESSAGES=true`. Discord shows a bot the text of these two kinds of
messages without the Message Content intent, so nothing needs turning on in the Developer Portal;
mention the bot itself from the @ list, not its role. `MESSAGE_LINKS=false` in `.env` turns this
off. The queue, the track under the cover and Recently played in both windows say who added each
track: the Discord username, or the name typed in the window for tracks added there.

While the music plays through your computer, the keyboard's media keys (play/pause, next,
previous) control it, and the tray icon's menu shows the current track with Pause, Next and
Previous, so the window doesn't have to be open. Meanwhile other programs don't get these keys;
turn them off with the media keys checkbox on the Settings page if you need them elsewhere.

Under Playback (in both windows), **Recently played and saved** keeps the last 100 tracks that
played through this computer, whoever asked for them, and your saved playlists: **Save what
plays as a playlist** saves the current track and the whole queue under a name (a playlist holds
up to 200 tracks). **Play** and **Add** start a track or a whole playlist with one click, without
searching again, and the crossed arrows next to a playlist play it in a random order. Only titles and links
are kept, in `logs/library.json` on this computer; a code update keeps them, the Transfer archive
doesn't.

If the slash commands don't show up right away, restart Discord (Ctrl+R).

## If something doesn't work

Start with **Check that everything works** under the status on the Bot page: it checks the
token, FFmpeg and Deno, really finds and reads a track from YouTube, and shows what exactly is
broken. The **Logs** card below shows the window's events and the log files, with a level
(errors, warnings) and text filter: `bot.log` (the bot and FFmpeg), `launcher.log` (starts and
restarts), `setup.log` (the first installation and code updates). The files are in the `logs`
folder (for the client exe: `%LOCALAPPDATA%\MusicBot\app\logs`, the **Logs** button in the window).

- **The bot doesn't come online.** Most often it's the token: enter it again on the Settings page.
  For the client exe this means a new `MusicBot.exe` is needed.
- **"YouTube asks to confirm the request is not from a bot".** Restart the bot: yt-dlp is updated
  on start. If that doesn't help, give the bot YouTube cookies (see below).
- **The first track starts a few seconds late.** That's how YouTube works. The bot loads the next
  tracks in advance, so there are no pauses between them.
- **The bot answers commands twice.** It is running on two computers, bypassing the check (for
  example with `music-bot bot`). Stop one of them.
- **The program says it couldn't check whether someone else hosts the bot.** Make sure your direct
  messages from server members are open, or set `HOSTING_CHANNEL_ID` (see above).
- **The Playback card says "Waiting for the bot to come online…" for a long time.** The bot hasn't
  logged in yet; look at the status above it and at `bot.log`.
- **A download error on the first start of the client exe.** The repository must be public, with
  `pyproject.toml` at its root. Details are in `setup.log`.
- **The bot shows as speaking (green ring), but nobody hears it.** Look at `bot.log`. The line
  `voice: ... DAVE v1, encryption NOT ready` or `davey 0.2... does not work with discord.py`
  means the voice encryption library doesn't fit discord.py: the code needs `davey` 0.1.x
  (`uv.lock` has 0.1.7), and a code update installs it. If the line says `encryption ready`,
  check in Discord that the bot isn't muted for you (right click the bot, User Volume).
- **The bot doesn't join the voice channel, error 4017 in the log.** Discord changed its voice
  encryption requirements. Update the library: `uv sync -P discord-py`, commit `uv.lock`.

The other settings are described in `.env.example`.

Keep the bot private, only for your own servers: YouTube's terms forbid this kind of use.

## For developers

Stack: Python 3.14, [uv](https://docs.astral.sh/uv/), discord.py 2.7, yt-dlp (with Deno for
YouTube), FFmpeg from `imageio-ffmpeg`, PySide6 (window), pydantic-settings, ruff, basedpyright,
pytest. The `MusicBot.exe` launcher is written in C# 5 for .NET Framework so that the compiler that
comes with Windows can build it.

```powershell
uv run pytest           # tests
uv run ruff check       # linter
uv run ruff format      # formatting
uv run basedpyright     # type check
```

| `uv run music-bot …` | What it does |
|---|---|
| no command or `gui` | The control window (the simple client window if `.env` has `SIMPLE_MODE=true`) |
| `bot` | Only the bot in this terminal, without the host check |
| `doctor` | Self-check |
| `pack` | Archive for moving. `--with-token`: together with `.env`, `--output`: where to save |
| `build-exe` | The client `MusicBot.exe`. `--repo`, `--branch`, `--output` |

| Module | What it has |
|---|---|
| `launcher/Launcher.cs` | `MusicBot.exe`: uv, `uv sync`, starting the window; client mode that downloads the code from GitHub |
| `src/music_bot/cli.py` | The `music-bot` command |
| `core/` | The groundwork: settings from `.env` (`config.py`, `envfile.py`), `t()` and the translations (`i18n.py`, `locales.py`), versions and updates (`version.py`), paths |
| `music/` | The Discord side: the client (`bot.py`), slash commands (`cog.py`), a server's player and queue (`player.py`, `queue.py`), finding tracks with yt-dlp (`sources.py`, `tracks.py`), messages and buttons (`ui.py`), voice encryption checks (`voice.py`) |
| `host/` | Running it on this computer: the bot process (`app.py`, `runner.py`, `supervisor.py`), who hosts the bot (`hosting.py`), requests from the window (`remote.py`), locks (`control.py`, `winjob.py`), token and cookies (`token_setup.py`, `youtube_cookies.py`, `dpapi.py`), the client exe (`client_exe.py`), self-check, archive, shortcuts (`doctor.py`, `pack.py`, `desktop.py`) and the recent tracks (`library.py`) |
| `gui/` | The window: `window.py` (main), `client.py` (client), `playback.py`, `covers.py`, `hosting.py`, pages, theme, `skins.py`, the sidebar (`side.py`), drawn parts (`decor.py`), icons (`icons.py`) and the skins' player looks (`looks/`) |
| `gui/experimental/` | The experimental version: the box, the runaway button and the gum bar (`switch.py`), the skip survey (`survey.py`), the window of odd volume controls (`lab.py`) and the controls themselves (`toys.py`, `games.py`, `torments.py`, `exchange.py`, `farm.py`, `awkward.py`) |
| `assets/` | Fonts, skin pictures and icons |

Every folder holds well under 100 files, so the code can also be uploaded to GitHub through the
website, which takes at most 100 files at a time: upload `src/music_bot` folder by folder.
