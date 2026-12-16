// MusicBot.exe: the launcher of Music Bot.
//
// On the first start it gets uv, lets uv install Python and the libraries into .venv,
// and then opens the control window (pythonw -m music_bot). On later starts it only
// makes sure the libraries match uv.lock and opens the window.
//
// It works in one of two ways:
// * Next to the project files (the folder with pyproject.toml): as described above.
// * As the client MusicBot.exe: the end of the file carries a payload (the bot token and a
//   public GitHub repository, see src/music_bot/host/client_exe.py). Then the code lives in
//   %LOCALAPPDATA%\MusicBot\app: the launcher downloads it from GitHub, updates it when the
//   repository has a newer commit, writes the token into .env there and opens the simple
//   window with one button.
//
// Build it with launcher\build.ps1. The compiler that ships with Windows (.NET Framework)
// understands C# 5 only, so no newer syntax here.

using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Music Bot")]
[assembly: AssemblyProduct("Music Bot")]
[assembly: AssemblyDescription("Music Bot launcher")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

internal static class Program
{
    public const string AppName = "Music Bot";

    [STAThread]
    private static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try
        {
            return Run(args);
        }
        catch (Exception error)
        {
            MessageBox.Show(
                Lang.T("Could not start Music Bot.", "Не вдалося запустити Music Bot.", "Не получилось запустить Music Bot.") +
                "\n\n" + error.Message,
                AppName, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static int Run(string[] args)
    {
        Payload payload = Payload.Read(Application.ExecutablePath);
        string root;
        if (payload != null)
        {
            string appData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            root = Path.Combine(Path.Combine(appData, "MusicBot"), "app");
            Directory.CreateDirectory(root);
        }
        else
        {
            root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
        }
        Lang.Load(Path.Combine(root, ".env"));
        if (payload == null && !File.Exists(Path.Combine(root, "pyproject.toml")))
        {
            MessageBox.Show(
                Lang.T("There are no bot files next to MusicBot.exe.\n\n" +
                       "Unpack the whole archive and run MusicBot.exe from the unpacked folder.",
                       "Поруч із MusicBot.exe немає файлів бота.\n\n" +
                       "Розпакуйте архів повністю й запустіть MusicBot.exe з розпакованої папки.",
                       "Рядом с MusicBot.exe нет файлов бота.\n\n" +
                       "Распакуйте архив целиком и запустите MusicBot.exe из распакованной папки."),
                AppName, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }

        bool setupOnly = args.Length > 0 && args[0] == "--setup-only";

        // Two launchers at once (a double click) would download, unpack and replace the same
        // files at the same time. The second one leaves it to the first, which shows progress.
        using (Mutex single = new Mutex(false, MutexName(root)))
        {
            bool owned;
            try
            {
                owned = single.WaitOne(0);
            }
            catch (AbandonedMutexException)
            {
                owned = true;  // the other launcher was killed: carry on
            }
            if (!owned)
            {
                return 0;
            }
            try
            {
                return RunLocked(root, payload, setupOnly);
            }
            finally
            {
                single.ReleaseMutex();
            }
        }
    }

    /// <summary>One name per install folder, so separate installs do not wait for each other.</summary>
    private static string MutexName(string root)
    {
        using (SHA256 sha = SHA256.Create())
        {
            byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(root.ToLowerInvariant()));
            return "Local\\MusicBot-launcher-" + BitConverter.ToString(hash, 0, 8).Replace("-", "");
        }
    }

    private static int RunLocked(string root, Payload payload, bool setupOnly)
    {
        string pythonw = Path.Combine(root, ".venv", "Scripts", "pythonw.exe");
        bool firstRun = !File.Exists(pythonw) || !File.Exists(Path.Combine(root, "pyproject.toml"));

        // The window is already open: never touch its files, just let it come to the front.
        if (!firstRun && !setupOnly && IsLocked(Path.Combine(Path.Combine(root, "logs"), "window.lock")))
        {
            StartWindow(pythonw, root, null);
            return 0;
        }

        Setup setup = new Setup(root, firstRun, payload);
        Thread worker = new Thread(setup.Run);
        worker.IsBackground = true;
        worker.Start();

        // A later start usually has nothing to do: wait a moment before showing a window.
        // An error is shown even when it came quickly.
        bool quick = !firstRun && worker.Join(2500);
        if (!quick || setup.Error != null)
        {
            using (SetupForm form = new SetupForm(setup))
            {
                Application.Run(form);
            }
            if (!setup.Finished || setup.Error != null)
            {
                return 1;  // closed by the user, or failed (the form has shown why)
            }
        }
        if (!File.Exists(pythonw))
        {
            throw new Exception(Lang.T("Not found: ", "Не знайдено: ", "Не найден: ") + pythonw);
        }
        if (setupOnly)
        {
            return 0;
        }

        if (!StartWindow(pythonw, root, setup.Uv))
        {
            string reason = StartupError(root);
            setup.NoteStartupFailure(reason);
            MessageBox.Show(
                Lang.T("The Music Bot window closed right after it started.",
                       "Вікно Music Bot закрилося одразу після запуску.",
                       "Окно Music Bot закрылось сразу после запуска.") +
                (reason.Length > 0 ? "\n\n" + reason : "") + "\n\n" +
                Lang.T("Run MusicBot.exe again. If it happens again, send this file to whoever gave you the program: ",
                       "Запустіть MusicBot.exe ще раз. Якщо повториться, надішліть цей файл тому, хто дав вам програму: ",
                       "Запустите MusicBot.exe ещё раз. Если повторится, отправьте этот файл тому, кто дал вам программу: ") +
                setup.LogPath,
                AppName, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
        return 0;
    }

    /// <summary>Starts the window; false if it quit with an error within a few seconds.</summary>
    private static bool StartWindow(string pythonw, string root, string uv)
    {
        ProcessStartInfo info = new ProcessStartInfo(pythonw, "-m music_bot");
        info.WorkingDirectory = root;
        info.UseShellExecute = false;
        info.EnvironmentVariables["PYTHONUTF8"] = "1";
        if (uv != null)
        {
            info.EnvironmentVariables["MUSIC_BOT_UV"] = uv;
        }
        using (Process process = Process.Start(info))
        {
            // pythonw has no console, so a crash on import would go unnoticed.
            if (process != null && process.WaitForExit(6000) && process.ExitCode != 0)
            {
                return false;
            }
        }
        return true;
    }

    /// <summary>Why the program fails to start: the last line of Python's error, or "".</summary>
    private static string StartupError(string root)
    {
        string python = Path.Combine(root, ".venv", "Scripts", "python.exe");
        if (!File.Exists(python))
        {
            return "";
        }
        try
        {
            ProcessStartInfo info = new ProcessStartInfo(python, "-c \"import music_bot.cli, music_bot.gui\"");
            info.WorkingDirectory = root;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            info.RedirectStandardError = true;
            info.StandardErrorEncoding = Encoding.UTF8;
            info.EnvironmentVariables["PYTHONUTF8"] = "1";
            using (Process process = Process.Start(info))
            {
                string errors = process.StandardError.ReadToEnd();
                process.WaitForExit(30000);
                string[] lines = errors.Trim().Split('\n');
                return lines[lines.Length - 1].Trim();
            }
        }
        catch (Exception)
        {
            return "";
        }
    }

    /// <summary>True while another process holds the lock file (the Python side locks byte 0).</summary>
    private static bool IsLocked(string path)
    {
        if (!File.Exists(path))
        {
            return false;
        }
        try
        {
            using (FileStream file = new FileStream(
                path, FileMode.Open, FileAccess.ReadWrite, FileShare.ReadWrite | FileShare.Delete))
            {
                file.Lock(0, 1);
                file.Unlock(0, 1);
            }
            return false;
        }
        catch (IOException)
        {
            return true;
        }
        catch (UnauthorizedAccessException)
        {
            return false;
        }
    }
}

/// <summary>
/// The launcher's language: LANGUAGE from .env (the window saves it there when the language is
/// switched), English otherwise. Texts are given in place as T(english, ukrainian, russian).
/// </summary>
internal static class Lang
{
    private static string code = "en";

    public static void Load(string envPath)
    {
        try
        {
            if (!File.Exists(envPath))
            {
                return;
            }
            foreach (string raw in File.ReadAllLines(envPath, Encoding.UTF8))
            {
                string line = raw.Trim().TrimStart('\uFEFF');
                if (!line.StartsWith("LANGUAGE", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }
                int equals = line.IndexOf('=');
                if (equals < 0 || line.Substring(0, equals).Trim().ToUpperInvariant() != "LANGUAGE")
                {
                    continue;
                }
                string value = line.Substring(equals + 1).Trim().Trim('"', '\'').ToLowerInvariant();
                if (value.StartsWith("ua") || value.StartsWith("uk"))
                {
                    code = "uk";
                }
                else if (value.StartsWith("ru"))
                {
                    code = "ru";
                }
                else
                {
                    code = "en";
                }
            }
        }
        catch (Exception)
        {
            // An unreadable .env only means English.
        }
    }

    public static string T(string english, string ukrainian, string russian)
    {
        if (code == "uk")
        {
            return ukrainian;
        }
        return code == "ru" ? russian : english;
    }
}

/// <summary>What the client MusicBot.exe carries at its end (written by client_exe.py).</summary>
internal sealed class Payload
{
    private static readonly byte[] Magic = Encoding.ASCII.GetBytes("MBPAYLD1");
    // Symbolic scrambling only, not protection: it hides the token from a text editor and from
    // secret scanners. Must match _XOR_KEY in src/music_bot/host/client_exe.py.
    private static readonly byte[] Key = Encoding.ASCII.GetBytes("MusicBot-launcher");
    private const int MaxLength = 64 * 1024;

    public string Token;
    public string Repo;
    public string Branch = "main";
    public string ChannelId;
    public string GiftTrack;

    public static Payload Read(string exePath)
    {
        byte[] blob;
        using (FileStream file = new FileStream(exePath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
        {
            int trailer = 4 + Magic.Length;
            if (file.Length < trailer)
            {
                return null;
            }
            byte[] tail = new byte[trailer];
            file.Seek(-trailer, SeekOrigin.End);
            ReadExactly(file, tail);
            for (int i = 0; i < Magic.Length; i++)
            {
                if (tail[4 + i] != Magic[i])
                {
                    return null;  // the ordinary launcher
                }
            }
            int length = BitConverter.ToInt32(tail, 0);
            if (length <= 0 || length > MaxLength || length > file.Length - trailer)
            {
                return null;
            }
            blob = new byte[length];
            file.Seek(-(trailer + length), SeekOrigin.End);
            ReadExactly(file, blob);
        }

        byte[] data = Convert.FromBase64String(Encoding.ASCII.GetString(blob));
        for (int i = 0; i < data.Length; i++)
        {
            data[i] = (byte)(data[i] ^ Key[i % Key.Length]);
        }
        Payload payload = new Payload();
        foreach (string raw in Encoding.UTF8.GetString(data).Split('\n'))
        {
            int sep = raw.IndexOf('=');
            if (sep <= 0)
            {
                continue;
            }
            string key = raw.Substring(0, sep).Trim();
            string value = raw.Substring(sep + 1).Trim();
            if (key == "DISCORD_TOKEN") payload.Token = value;
            else if (key == "GITHUB_REPO") payload.Repo = value;
            else if (key == "GITHUB_BRANCH" && value.Length > 0) payload.Branch = value;
            else if (key == "HOSTING_CHANNEL_ID") payload.ChannelId = value;
            else if (key == "GIFT_TRACK") payload.GiftTrack = value;
            // Other keys are skipped, so client_exe.py can add new ones later.
        }
        if (string.IsNullOrEmpty(payload.Token) || string.IsNullOrEmpty(payload.Repo))
        {
            throw new Exception(Lang.T(
                "This MusicBot.exe was built incorrectly: ask for a new one.",
                "Цей MusicBot.exe зібрано неправильно: попросіть надіслати його знову.",
                "Файл MusicBot.exe собран неправильно: попросите прислать его заново."));
        }
        return payload;
    }

    private static void ReadExactly(Stream stream, byte[] buffer)
    {
        int done = 0;
        while (done < buffer.Length)
        {
            int read = stream.Read(buffer, done, buffer.Length - done);
            if (read <= 0)
            {
                throw new EndOfStreamException();
            }
            done += read;
        }
    }
}

/// <summary>Gets uv and runs "uv sync" on a background thread.</summary>
internal sealed class Setup
{
    private const string UvUrl =
        "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip";

    private readonly string root;
    private readonly bool firstRun;
    private readonly Payload payload;
    private readonly StringBuilder log = new StringBuilder();

    // Read by the window on its own thread.
    public volatile string Status = "";
    public volatile string Detail = "";
    public volatile string Error;
    public volatile string Uv;
    public volatile bool Finished;
    // This start installed a new version of the code.
    private bool codeUpdated;

    public Setup(string root, bool firstRun, Payload payload)
    {
        this.root = root;
        this.firstRun = firstRun;
        this.payload = payload;
    }

    public string LogPath
    {
        get { return Path.Combine(root, "logs", "setup.log"); }
    }

    public void Run()
    {
        try
        {
            ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;  // TLS 1.2
            if (payload != null)
            {
                UpdateCode();
                WriteEnv();
            }
            Uv = FindUv();
            if (Uv == null)
            {
                if (!firstRun && !codeUpdated)
                {
                    return;  // the libraries are there; without uv they just cannot be checked
                }
                Uv = DownloadUv();
            }
            Sync();
        }
        catch (Exception error)
        {
            Note("ERROR: " + error);
            if (firstRun || codeUpdated)
            {
                // New code may need new libraries: starting it without them would fail unseen.
                Error = error.Message;
            }
            // Otherwise a failed check is not fatal: the installed libraries match the code.
        }
        finally
        {
            WriteLog();
            Finished = true;
        }
    }

    private void Note(string line)
    {
        lock (log)
        {
            log.AppendLine(line);
        }
    }

    /// <summary>The window crashed on start: add why to the setup log.</summary>
    public void NoteStartupFailure(string reason)
    {
        lock (log)
        {
            log.Length = 0;
        }
        Note("The window closed right after it started: " + (reason.Length > 0 ? reason : "no details"));
        WriteLog();
    }

    private void WriteLog()
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(LogPath));
            string header = "[" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "]" + Environment.NewLine;
            lock (log)
            {
                File.AppendAllText(LogPath, header + log + Environment.NewLine, Encoding.UTF8);
            }
        }
        catch (Exception)
        {
            // The log is only a convenience.
        }
    }

    // ----- the client exe: the code from GitHub and the .env -----

    private string AppFolder
    {
        get { return Path.GetDirectoryName(root); }
    }

    private static WebClient Client()
    {
        WebClient client = new WebClient();
        client.Headers.Add("User-Agent", "MusicBot-launcher");
        client.Encoding = Encoding.UTF8;
        return client;
    }

    private string LatestCommit()
    {
        string url = "https://api.github.com/repos/" + payload.Repo + "/commits/" + payload.Branch;
        Note("GET " + url);
        string sha;
        using (WebClient client = Client())
        {
            client.Headers.Add("Accept", "application/vnd.github.sha");
            sha = client.DownloadString(url).Trim();
        }
        if (sha.Length != 40)
        {
            throw new Exception(Lang.T("GitHub sent an unexpected answer.", "GitHub надіслав незрозумілу відповідь.", "GitHub прислал непонятный ответ."));
        }
        return sha.ToLowerInvariant();
    }

    private void UpdateCode()
    {
        RecoverInterruptedUpdate();
        bool installed = File.Exists(Path.Combine(root, "pyproject.toml"));
        string marker = Path.Combine(root, ".commit");
        string current = File.Exists(marker) ? File.ReadAllText(marker).Trim() : "";
        Status = installed
            ? Lang.T("Checking for updates…", "Перевіряю оновлення…", "Проверяю обновления…")
            : Lang.T("Downloading Music Bot…", "Завантажую Music Bot…", "Скачиваю Music Bot…");

        string latest;
        try
        {
            latest = LatestCommit();
        }
        catch (Exception error)
        {
            if (installed)
            {
                Note("Update check failed, starting the installed version: " + error.Message);
                return;
            }
            throw new Exception(
                Lang.T("Could not download Music Bot from GitHub (", "Не вдалося завантажити Music Bot з GitHub (",
                       "Не получилось скачать Music Bot с GitHub (") + error.Message + "). " +
                Lang.T("Check the internet connection.", "Перевірте інтернет.", "Проверьте интернет."), error);
        }
        if (installed && latest == current)
        {
            Note("Up to date: " + latest);
            return;
        }

        Status = installed
            ? Lang.T("Downloading the new version of Music Bot…", "Завантажую нову версію Music Bot…",
                     "Скачиваю новую версию Music Bot…")
            : Lang.T("Downloading Music Bot…", "Завантажую Music Bot…", "Скачиваю Music Bot…");
        string archive = Path.Combine(AppFolder, "download.zip");
        string staging = Path.Combine(AppFolder, "download");
        string source;
        try
        {
            if (Directory.Exists(staging))
            {
                Directory.Delete(staging, true);
            }
            string url = "https://github.com/" + payload.Repo + "/archive/" + latest + ".zip";
            Note("GET " + url);
            using (WebClient client = Client())
            {
                client.DownloadFile(url, archive);
            }
            ZipFile.ExtractToDirectory(archive, staging);
            string[] tops = Directory.GetDirectories(staging);
            source = tops.Length == 1 ? tops[0] : staging;
            if (!File.Exists(Path.Combine(source, "pyproject.toml")))
            {
                throw new Exception(Lang.T("the repository has no pyproject.toml", "у репозиторії немає файлу pyproject.toml", "в репозитории нет файла pyproject.toml"));
            }
        }
        catch (Exception error)
        {
            if (installed)
            {
                Note("Update download failed, starting the installed version: " + error);
                return;
            }
            throw new Exception(Lang.T("Could not download Music Bot: ", "Не вдалося завантажити Music Bot: ", "Не получилось скачать Music Bot: ") + error.Message, error);
        }
        finally
        {
            TryDelete(archive);
        }

        Detail = Lang.T("Installing…", "Встановлюю…", "Устанавливаю…");
        try
        {
            ReplaceCode(source);
        }
        catch (Exception error)
        {
            TryDeleteFolder(staging);
            if (installed)
            {
                Note("Update install failed, the installed version was put back: " + error);
                return;
            }
            throw;
        }
        // The backup goes before the commit is written down: a backup that is still there
        // means an unfinished update (see RecoverInterruptedUpdate).
        TryDeleteFolder(BackupFolder);
        if (Directory.Exists(BackupFolder))
        {
            Note("Could not delete the old code; the next start will check again");
            TryDelete(marker);
        }
        else
        {
            File.WriteAllText(marker, latest);
        }
        codeUpdated = true;
        TryDeleteFolder(staging);
        Note("Installed commit " + latest);
    }

    /// <summary>Where the replaced code waits until the new code is fully in place.</summary>
    private string BackupFolder
    {
        get { return Path.Combine(AppFolder, "previous"); }
    }

    /// <summary>
    /// An update stopped halfway (power cut, killed process): the code folder may be half old,
    /// half new. Put the old code back and forget the installed commit, so that the update
    /// check below downloads the new version again from scratch.
    /// </summary>
    private void RecoverInterruptedUpdate()
    {
        string backup = BackupFolder;
        if (!Directory.Exists(backup))
        {
            return;
        }
        if (File.Exists(Path.Combine(backup, "pyproject.toml")))
        {
            Note("Putting back the code from an interrupted update");
            string failed = Path.Combine(AppFolder, "failed-update");
            TryDeleteFolder(failed);
            MoveItems(root, failed, false);
            MoveItems(backup, root, true);
            TryDeleteFolder(failed);
            TryDelete(Path.Combine(root, ".commit"));
        }
        TryDeleteFolder(backup);
    }

    /// <summary>Names in the app folder that belong to this computer and survive an update.</summary>
    private static bool Keep(string name)
    {
        string lower = name.ToLowerInvariant();
        return lower == ".venv" || lower == ".env" || lower == ".tools" || lower == "logs" ||
            lower == ".commit" || lower.StartsWith("cookies");
    }

    private void ReplaceCode(string source)
    {
        // Move the old code aside first, then the new code in. If anything fails halfway,
        // the old code goes back, so the folder never stays half old, half new.
        string backup = BackupFolder;
        if (Directory.Exists(backup))
        {
            Directory.Delete(backup, true);
        }
        Directory.CreateDirectory(backup);
        try
        {
            MoveItems(root, backup, false);
            MoveItems(source, root, false);
        }
        catch (Exception)
        {
            string failed = Path.Combine(AppFolder, "failed-update");
            try
            {
                TryDeleteFolder(failed);
                MoveItems(root, failed, false);  // whatever of the new code got in
                MoveItems(backup, root, true);
            }
            catch (Exception rollback)
            {
                // The backup stays: the next start puts it back (RecoverInterruptedUpdate).
                Note("Could not put the old code back: " + rollback);
            }
            TryDeleteFolder(failed);
            throw;
        }
    }

    /// <summary>Moves everything except what belongs to this computer (see Keep).</summary>
    private static void MoveItems(string from, string to, bool overwrite)
    {
        Directory.CreateDirectory(to);
        foreach (string folder in Directory.GetDirectories(from))
        {
            string name = Path.GetFileName(folder);
            if (Keep(name))
            {
                continue;
            }
            string target = Path.Combine(to, name);
            if (overwrite && Directory.Exists(target))
            {
                Directory.Delete(target, true);
            }
            Directory.Move(folder, target);
        }
        foreach (string file in Directory.GetFiles(from))
        {
            string name = Path.GetFileName(file);
            if (Keep(name))
            {
                continue;
            }
            string target = Path.Combine(to, name);
            if (overwrite && File.Exists(target))
            {
                File.Delete(target);
            }
            File.Move(file, target);
        }
    }

    private static void TryDelete(string file)
    {
        try
        {
            File.Delete(file);
        }
        catch (Exception)
        {
            // Left for the next start.
        }
    }

    private static void TryDeleteFolder(string folder)
    {
        try
        {
            if (Directory.Exists(folder))
            {
                Directory.Delete(folder, true);
            }
        }
        catch (Exception)
        {
            // Left for the next start.
        }
    }

    /// <summary>Puts the sewn-in settings into .env, keeping what the window saved there.</summary>
    private void WriteEnv()
    {
        string path = Path.Combine(root, ".env");
        System.Collections.Generic.List<string> lines = new System.Collections.Generic.List<string>();
        if (File.Exists(path))
        {
            lines.AddRange(File.ReadAllLines(path, Encoding.UTF8));
        }
        else
        {
            lines.Add("# Music Bot settings, written by MusicBot.exe. Don't show the token to anyone.");
        }
        SetValue(lines, "DISCORD_TOKEN", payload.Token);
        SetValue(lines, "SIMPLE_MODE", "true");
        SetValue(lines, "GITHUB_REPO", payload.Repo);
        SetValue(lines, "GITHUB_BRANCH", payload.Branch);
        SetValue(lines, "HOSTING_CHANNEL_ID", string.IsNullOrEmpty(payload.ChannelId) ? null : payload.ChannelId);
        SetValue(lines, "GIFT_TRACK", string.IsNullOrEmpty(payload.GiftTrack) ? null : Quoted(payload.GiftTrack));
        File.WriteAllText(path, string.Join("\n", lines.ToArray()) + "\n", new UTF8Encoding(false));
    }

    /// <summary>A value in double quotes, so that spaces, # and quotes in a song name stay as they are.</summary>
    private static string Quoted(string value)
    {
        return "\"" + value.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
    }

    private static void SetValue(System.Collections.Generic.List<string> lines, string key, string value)
    {
        int found = -1;
        for (int i = 0; i < lines.Count; i++)
        {
            string text = lines[i].TrimStart().TrimStart('\uFEFF');
            if (text.StartsWith(key + "=", StringComparison.OrdinalIgnoreCase) ||
                text.StartsWith(key + " ", StringComparison.OrdinalIgnoreCase))
            {
                found = i;
                break;
            }
        }
        if (value == null)
        {
            if (found >= 0)
            {
                lines.RemoveAt(found);
            }
            return;
        }
        string line = key + "=" + value;
        if (found >= 0)
        {
            lines[found] = line;
        }
        else
        {
            lines.Add(line);
        }
    }

    // ----- uv -----

    private string FindUv()
    {
        string own = Path.Combine(root, ".tools", "uv.exe");
        if (File.Exists(own))
        {
            return own;
        }
        if (Environment.GetEnvironmentVariable("MUSIC_BOT_IGNORE_SYSTEM_UV") == "1")
        {
            return null;  // for testing the download below
        }
        string path = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (string folder in path.Split(Path.PathSeparator))
        {
            try
            {
                string candidate = Path.Combine(folder.Trim().Trim('"'), "uv.exe");
                if (File.Exists(candidate))
                {
                    return candidate;
                }
            }
            catch (ArgumentException)
            {
                // A malformed PATH entry.
            }
        }
        string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string local = Path.Combine(home, ".local", "bin", "uv.exe");
        return File.Exists(local) ? local : null;
    }

    private string DownloadUv()
    {
        Status = Lang.T("Downloading the library installer (uv)…", "Завантажую інсталятор бібліотек (uv)…", "Скачиваю установщик библиотек (uv)…");
        Note("Downloading " + UvUrl);
        string tools = Path.Combine(root, ".tools");
        Directory.CreateDirectory(tools);
        string archive = Path.Combine(tools, "uv.zip");
        string target = Path.Combine(tools, "uv.exe");

        // .NET Framework does not offer TLS 1.2 by default on older systems; GitHub requires it.
        ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;
        string expected;
        using (WebClient client = new WebClient())
        {
            client.Headers.Add("User-Agent", "MusicBot-launcher");
            client.DownloadFile(UvUrl, archive);
            client.Headers.Add("User-Agent", "MusicBot-launcher");
            expected = client.DownloadString(UvUrl + ".sha256").Trim().Split(' ', '\t')[0];
        }
        string actual = Sha256(archive);
        if (!string.Equals(expected, actual, StringComparison.OrdinalIgnoreCase))
        {
            File.Delete(archive);
            throw new Exception(Lang.T(
                "The downloaded uv file is damaged. Start the program again.",
                "Завантажений файл uv пошкоджено. Запустіть програму ще раз.",
                "Скачанный файл uv повреждён. Запустите программу ещё раз."));
        }

        bool found = false;
        using (ZipArchive zip = ZipFile.OpenRead(archive))
        {
            foreach (ZipArchiveEntry entry in zip.Entries)
            {
                if (string.Equals(entry.Name, "uv.exe", StringComparison.OrdinalIgnoreCase))
                {
                    entry.ExtractToFile(target, true);
                    found = true;
                }
            }
        }
        File.Delete(archive);
        if (!found)
        {
            throw new Exception(Lang.T("The uv archive has no uv.exe.", "В архіві uv немає uv.exe.", "В архиве uv не оказалось uv.exe."));
        }
        Note("uv saved to " + target);
        return target;
    }

    private static string Sha256(string file)
    {
        using (SHA256 sha = SHA256.Create())
        using (FileStream stream = File.OpenRead(file))
        {
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
        }
    }

    private void Sync()
    {
        Status = firstRun
            ? Lang.T("First start: downloading Python and the libraries.\nThis takes a few minutes.",
                     "Перший запуск: завантажую Python і бібліотеки.\nЦе займе кілька хвилин.",
                     "Первый запуск: скачиваю Python и библиотеки.\nЭто займёт несколько минут.")
            : Lang.T("Checking the libraries…", "Перевіряю бібліотеки…", "Проверяю библиотеки…");
        // Right after unpacking, an antivirus can briefly lock new files: try again.
        int attempts = firstRun ? 3 : 1;
        for (int attempt = 1; ; attempt++)
        {
            int code = RunUv("sync --no-dev --inexact");
            if (code == 0)
            {
                return;
            }
            if (attempt >= attempts)
            {
                throw new Exception(
                    Lang.T("Could not download Python and the libraries (uv exited with code ",
                           "Не вдалося завантажити Python і бібліотеки (uv завершився з кодом ",
                           "Не удалось скачать Python и библиотеки (uv завершился с кодом ") + code + ").");
            }
            Thread.Sleep(5000);
        }
    }

    private int RunUv(string arguments)
    {
        Note("> uv " + arguments);
        ProcessStartInfo info = new ProcessStartInfo(Uv, arguments);
        info.WorkingDirectory = root;
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.RedirectStandardOutput = true;
        info.RedirectStandardError = true;
        info.StandardOutputEncoding = Encoding.UTF8;
        info.StandardErrorEncoding = Encoding.UTF8;
        info.EnvironmentVariables["NO_COLOR"] = "1";
        using (Process process = new Process())
        {
            process.StartInfo = info;
            DataReceivedEventHandler onLine = delegate(object sender, DataReceivedEventArgs e)
            {
                if (!string.IsNullOrWhiteSpace(e.Data))
                {
                    Detail = e.Data.Trim();
                    Note(e.Data);
                }
            };
            process.OutputDataReceived += onLine;
            process.ErrorDataReceived += onLine;
            process.Start();
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            process.WaitForExit();
            Note("exit code " + process.ExitCode);
            return process.ExitCode;
        }
    }
}

/// <summary>The small window shown while the libraries are being prepared.</summary>
internal sealed class SetupForm : Form
{
    private readonly Setup setup;
    private readonly Label status = new Label();
    private readonly Label detail = new Label();
    private readonly ProgressBar progress = new ProgressBar();
    private readonly Button close = new Button();
    private readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();

    public SetupForm(Setup setup)
    {
        this.setup = setup;
        Text = Program.AppName;
        Font = new Font("Segoe UI", 10F);
        AutoScaleDimensions = new SizeF(96F, 96F);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(540, 190);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = true;
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(28, 29, 34);
        ForeColor = Color.FromArgb(233, 234, 238);
        try
        {
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        }
        catch (Exception)
        {
            // The default icon will do.
        }

        Label title = new Label();
        title.Text = Program.AppName;
        title.Font = new Font("Segoe UI Semibold", 14F);
        title.SetBounds(24, 18, 492, 30);

        status.SetBounds(24, 56, 492, 44);
        progress.SetBounds(24, 108, 492, 14);
        progress.Style = ProgressBarStyle.Marquee;
        progress.MarqueeAnimationSpeed = 25;
        detail.SetBounds(24, 132, 492, 44);
        detail.ForeColor = Color.FromArgb(157, 161, 172);
        detail.Font = new Font("Segoe UI", 9F);
        detail.AutoEllipsis = true;

        close.Text = Lang.T("Close", "Закрити", "Закрыть");
        close.SetBounds(416, 146, 100, 30);
        close.FlatStyle = FlatStyle.System;
        close.Visible = false;
        close.Click += delegate { Close(); };

        Controls.Add(title);
        Controls.Add(status);
        Controls.Add(progress);
        Controls.Add(close);
        Controls.Add(detail);

        timer.Interval = 150;
        timer.Tick += delegate { UpdateView(false); };
        timer.Start();
        UpdateView(true);
    }

    private void UpdateView(bool first)
    {
        if (setup.Finished)
        {
            timer.Stop();
            if (setup.Error == null)
            {
                Close();
                return;
            }
            progress.Visible = false;
            close.Visible = true;
            status.Text = Lang.T("Could not prepare the program.", "Не вдалося підготувати програму.", "Не получилось подготовить программу.");
            detail.SetBounds(24, 92, 492, 50);
            detail.Text = setup.Error + " " +
                Lang.T("Check the internet connection and run MusicBot.exe again. Details: ",
                       "Перевірте інтернет і запустіть MusicBot.exe ще раз. Подробиці: ",
                       "Проверьте интернет и запустите MusicBot.exe ещё раз. Подробности: ") + setup.LogPath;
            detail.AutoEllipsis = false;
            return;
        }
        status.Text = string.IsNullOrEmpty(setup.Status) && first ? Lang.T("Preparing…", "Підготовка…", "Подготовка…") : setup.Status;
        detail.Text = setup.Detail;
    }
}
