// Contra SX installer for a friend: one exe with Contra_S_package.zip inside (resource "package.zip").
// Built by:  python Contra_S\Tools\build_installer.py   ->  Contra_SX_Setup.exe in the game folder.
// User 2026-12-03: "Зроби інсталятор для друга, який видалить старі файли і запише вже нову версію".
//
// What it does in the chosen Zero Hour + Contra X Beta 2 Patch 1 folder (game, launcher and UA_Chat closed):
//  1. copies everything it will replace or delete into _Contra_SX_Backup\before_<time>.zip (a zip: a *.big in a game
//     subfolder would be loaded by the game);
//  2. deletes the old Contra SX / Contra_S files: folders Contra_S (replaced as a whole), UA_Chat (no longer needed: the
//     exe takes Cyrillic chat itself, and its keyboard hook broke the hotkeys with a Cyrillic layout), HP_Bars, WASD_Camera,
//     MyMod, the old launcher hook (Contra_Launcher.exe.config with appDomainManager, Contra_S_Hook.dll ...), old archives
//     and .bat files, and GenTool (its d3d8.dll turns the screen black with a changed exe);
//  3. writes the package; Contra's hotkey/language archives keep the friend's extension (.big = chosen in the
//     launcher, .ctr = off), so the launcher's choice stays as it was;
//  4. makes !!!Contra_S_UIScale.big for the friend's resolution (as build_all.py ui_scale_big), the desktop shortcut
//     "Contra SX", and warns about *.big in subfolders.
// Log: _Contra_SX_Backup\install_<time>.log.  Command line (tests): /dir <folder> /auto [/noshortcut] [/norunningcheck]
// (/auto: no window, messages also in %TEMP%\Contra_SX_Setup.log; /norunningcheck: do not stop when the game runs)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        string dir = null;
        bool auto = false, shortcut = true;
        Installer.CheckRunning = true;
        for (int i = 0; i < args.Length; i++)
        {
            string a = args[i].ToLowerInvariant();
            if (a == "/dir" && i + 1 < args.Length) dir = args[++i];
            else if (a == "/auto") auto = true;
            else if (a == "/noshortcut") shortcut = false;
            else if (a == "/norunningcheck") Installer.CheckRunning = false;
        }
        if (auto)
        {
            string log = Path.Combine(Path.GetTempPath(), "Contra_SX_Setup.log");
            File.WriteAllText(log, "");
            return new Installer(dir ?? Installer.FindGame(), delegate (string s) { File.AppendAllText(log, s + Environment.NewLine, Encoding.UTF8); }, shortcut).Run() ? 0 : 1;
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new SetupForm(dir ?? Installer.FindGame()));
        return 0;
    }
}

class Installer
{
    public static readonly string[] OldFiles = {
        "Contra_S_Hook.dll", "MyModLauncherHook.dll",
        "!!!Contra_S_Hotkeys.big", "!!!Contra_S_Hotkeys.big.off", "!!!!Contra_S_Ukrainian.big", "!!!!Contra_S_Ukrainian.big.off",
        "!!!MyMod_Hotkeys.big", "!!!MyMod_Hotkeys.big.off", "!!!Contra_S.big.off", "!!!Contra_S.big.tmp",
        "!!!Contra_S_UIScale.big.off", "generals.ctr.tmp",
        "Contra_WASD.bat", "Contra_UA_Chat.bat", "Contra_SuperHackers.bat" };
    public static readonly string[] OldDirs = { "Contra_S", "UA_Chat", "HP_Bars", "WASD_Camera", "MyMod" };
    static readonly string[] GenToolFiles = { "d3d8.dll", "d3d8.cfg", "GenToolUpdater.exe", "GenTool_uninstall.exe" };
    static readonly string[] Programs = { "generals", "generalszh", "Contra_Launcher", "UA_Chat", "WorldBuilder", "WorldBuilder_Ctr" };
    public static bool CheckRunning = true;
    const string BackupDir = "_Contra_SX_Backup";
    const string ZhKey = @"SOFTWARE\Electronic Arts\EA Games\Command and Conquer Generals Zero Hour";

    readonly string game;
    readonly Action<string> say;
    readonly bool makeShortcut;
    StreamWriter logFile;

    public Installer(string game, Action<string> say, bool makeShortcut)
    {
        this.game = string.IsNullOrEmpty(game) ? null : Path.GetFullPath(game.Trim().Trim('"')).TrimEnd('\\');
        this.say = say;
        this.makeShortcut = makeShortcut;
    }

    void Log(string s)
    {
        say(s);
        if (logFile != null) { logFile.WriteLine(s); logFile.Flush(); }
    }

    // ------------------------------------------------------------------ the game folder
    static bool Has(string dir, string name)
    {
        return File.Exists(Path.Combine(dir, name + ".big")) || File.Exists(Path.Combine(dir, name + ".ctr"));
    }

    /// <summary>null if the folder is a Zero Hour + Contra X Beta 2 Patch 1 folder, else what is wrong.</summary>
    public static string Problem(string dir)
    {
        if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return "Такої папки немає.";
        if (!File.Exists(Path.Combine(dir, "INIZH.big"))) return "Тут немає INIZH.big - це не папка Zero Hour.";
        if (!File.Exists(Path.Combine(dir, "Contra_Launcher.exe")) || !Has(dir, "!ContraXBeta2_INI"))
            return "Тут немає Contra X Beta 2 - спершу встановіть Contra X Beta 2.";
        if (!Has(dir, "!!ContraXBeta2_Patch1")) return "Немає Contra X Beta 2 Patch 1 (!!ContraXBeta2_Patch1) - спершу встановіть патч.";
        if (File.Exists(Path.Combine(dir, "AGENTS.md")) || File.Exists(Path.Combine(dir, @"Contra_S\SuperHackers\generalszh.pdb")))
            return "Це папка, з якої зроблено цей інсталятор (у ній уже нова версія) - тут він нічого не змінює.";
        return null;
    }

    static string RegistryValue(RegistryView view, string name)
    {
        try
        {
            using (RegistryKey hklm = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, view))
            using (RegistryKey k = hklm.OpenSubKey(ZhKey))
                return k == null ? null : k.GetValue(name) as string;
        }
        catch (Exception) { return null; }
    }

    public static string FindGame()
    {
        var candidates = new List<string>();
        for (string d = Path.GetDirectoryName(Application.ExecutablePath); d != null; d = Path.GetDirectoryName(d)) candidates.Add(d);
        candidates.Add(RegistryValue(RegistryView.Registry32, "InstallPath"));
        candidates.Add(RegistryValue(RegistryView.Registry64, "InstallPath"));
        foreach (string c in candidates)
            if (!string.IsNullOrEmpty(c) && File.Exists(Path.Combine(c, "Contra_Launcher.exe"))) return c.TrimEnd('\\');
        foreach (string c in candidates)
            if (!string.IsNullOrEmpty(c) && File.Exists(Path.Combine(c, "INIZH.big"))) return c.TrimEnd('\\');
        return "";
    }

    public static string RunningProgram()
    {
        foreach (string p in Programs)
            if (Process.GetProcessesByName(p).Length > 0) return p + ".exe";
        return null;
    }

    public static bool CanWrite(string dir)
    {
        try
        {
            string p = Path.Combine(dir, "_contra_sx_write_test.tmp");
            File.WriteAllText(p, "x");
            File.Delete(p);
            return true;
        }
        catch (Exception) { return false; }
    }

    static string UserDataFolder()
    {
        string leaf = RegistryValue(RegistryView.Registry32, "UserDataLeafName") ?? RegistryValue(RegistryView.Registry64, "UserDataLeafName");
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),
                            string.IsNullOrEmpty(leaf) ? "Command and Conquer Generals Zero Hour Data" : leaf);
    }

    public static string Version()
    {
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("version.txt"))
        using (var r = new StreamReader(s, Encoding.UTF8))
            return r.ReadToEnd().Trim().Replace("\r", "");
    }

    // ------------------------------------------------------------------ install
    string Full(string rel) { return Path.Combine(game, rel); }

    static void ClearReadOnly(string path)
    {
        if (File.Exists(path)) File.SetAttributes(path, FileAttributes.Normal);
        else if (Directory.Exists(path))
            foreach (string f in Directory.GetFiles(path, "*", SearchOption.AllDirectories))
                File.SetAttributes(f, FileAttributes.Normal);
    }

    public bool Run()
    {
        string problem = Problem(game);
        if (problem != null) { Log("ПОМИЛКА: " + problem); return false; }
        string running = CheckRunning ? RunningProgram() : null;
        if (running != null) { Log("ПОМИЛКА: закрийте " + running + " (гра, лаунчер Contra, UA_Chat) і натисніть ще раз."); return false; }
        if (!CanWrite(game)) { Log("ПОМИЛКА: немає права писати в папку гри - запустіть інсталятор від імені адміністратора."); return false; }

        string stamp = DateTime.Now.ToString("yyyy-MM-dd_HH-mm-ss");
        Directory.CreateDirectory(Full(BackupDir));
        string backupRel = BackupDir + @"\before_" + stamp + ".zip";
        try
        {
            using (logFile = new StreamWriter(Full(BackupDir + @"\install_" + stamp + ".log"), false, new UTF8Encoding(true)))
            {
                Log("Contra SX: " + Version().Replace("\n", ", "));
                Log("Папка гри: " + game);
                Install(backupRel);
                Log("");
                Log("ГОТОВО. Запускайте гру ярликом «Contra SX» на робочому столі (лаунчер Contra -> ЗАПУСК).");
                Log("Перед грою онлайн запустіть Contra_S\\Check_Files.bat і порівняйте ЗАГАЛЬНЕ ЧИСЛО з другом.");
            }
            return true;
        }
        catch (Exception e)
        {
            say("ПОМИЛКА: " + e.Message);
            say("Старі файли збережено в " + backupRel + " - їх можна розпакувати в папку гри назад.");
            return false;
        }
        finally { logFile = null; }
    }

    void Install(string backupRel)
    {
        using (Stream res = Assembly.GetExecutingAssembly().GetManifestResourceStream("package.zip"))
        using (var pkg = new ZipArchive(res, ZipArchiveMode.Read))
        {
            // --- what goes away
            var removeFiles = new List<string>();
            var removeDirs = new List<string>();
            foreach (string f in OldFiles) if (File.Exists(Full(f))) removeFiles.Add(f);
            string config = "Contra_Launcher.exe.config";
            if (File.Exists(Full(config)) && File.ReadAllText(Full(config)).IndexOf("appDomainManager", StringComparison.OrdinalIgnoreCase) >= 0)
                removeFiles.Add(config);
            string d3d8 = Full("d3d8.dll");
            if (File.Exists(d3d8) && (FileVersionInfo.GetVersionInfo(d3d8).ProductName ?? "").IndexOf("GenTool", StringComparison.OrdinalIgnoreCase) >= 0)
                foreach (string f in GenToolFiles) if (File.Exists(Full(f))) removeFiles.Add(f);
            foreach (string d in OldDirs) if (Directory.Exists(Full(d))) removeDirs.Add(d);

            // --- what is written (the hotkey archives keep the friend's .big / .ctr)
            var targets = new List<KeyValuePair<ZipArchiveEntry, string>>();
            foreach (ZipArchiveEntry e in pkg.Entries)
            {
                if (e.FullName.EndsWith("/")) continue;
                string rel = e.FullName.Replace('/', '\\');
                if (rel.IndexOf('\\') < 0 && rel.StartsWith("!ContraXBeta2_Hotkeys", StringComparison.OrdinalIgnoreCase))
                {
                    string b = Path.GetFileNameWithoutExtension(rel);
                    bool big = File.Exists(Full(b + ".big")), ctr = File.Exists(Full(b + ".ctr"));
                    if (big) rel = b + ".big"; else if (ctr) rel = b + ".ctr";
                    if (big && ctr) removeFiles.Add(b + ".ctr");     // both: keep one copy, the .big the launcher chose
                }
                targets.Add(new KeyValuePair<ZipArchiveEntry, string>(e, rel));
            }

            // --- 1. backup
            int saved = 0;
            using (ZipArchive bz = ZipFile.Open(Full(backupRel), ZipArchiveMode.Create))
            {
                var done = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                Action<string> add = delegate (string rel)
                {
                    if (done.Add(rel) && File.Exists(Full(rel))) { bz.CreateEntryFromFile(Full(rel), rel.Replace(Path.DirectorySeparatorChar, '/')); saved++; }
                };
                foreach (string d in removeDirs)
                    foreach (string f in Directory.GetFiles(Full(d), "*", SearchOption.AllDirectories))
                        add(f.Substring(game.Length + 1));
                foreach (string f in removeFiles) add(f);
                foreach (var t in targets) add(t.Value);
                add("!!!Contra_S_UIScale.big");
            }
            Log("Копія старих файлів (" + saved + "): " + backupRel);

            // --- 2. delete
            foreach (string d in removeDirs)
            {
                ClearReadOnly(Full(d));
                Directory.Delete(Full(d), true);
                Log("видалено папку " + d + "\\");
            }
            foreach (string f in removeFiles)
            {
                if (!File.Exists(Full(f))) continue;
                ClearReadOnly(Full(f));
                File.Delete(Full(f));
                Log("видалено " + f + (Array.IndexOf(GenToolFiles, f) >= 0 ? "  (GenTool: з exe Contra SX дає чорний екран)" : ""));
            }

            // --- 3. write
            foreach (var t in targets)
            {
                string path = Full(t.Value);
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                t.Key.ExtractToFile(path + ".new", true);
                if (File.Exists(path)) { ClearReadOnly(path); File.Delete(path); }
                File.Move(path + ".new", path);
                if (t.Value.IndexOf('\\') < 0) Log("записано " + t.Value);
            }
            Log("записано файлів: " + targets.Count + " (разом з папкою Contra_S)");
        }
        UiScale();
        if (makeShortcut) Shortcut();
        StrayArchives();
    }

    // ------------------------------------------------------------------ rank chevrons and pips x screen height / 1080
    void UiScale()
    {
        string options = Path.Combine(UserDataFolder(), "Options.ini");
        double scale = 1.0;
        string res = "невідома (гру ще не запускали)";
        if (File.Exists(options))
            foreach (string line in File.ReadAllLines(options, Encoding.GetEncoding(28591)))
            {
                Match m = Regex.Match(line, @"^\s*Resolution\s*=\s*(\d+)\s+(\d+)", RegexOptions.IgnoreCase);
                if (!m.Success) continue;
                scale = Math.Max(1.0, Math.Min(4.0, int.Parse(m.Groups[2].Value) / 1080.0));
                res = m.Groups[1].Value + "x" + m.Groups[2].Value;
                break;
            }
        string big = Full("!!!Contra_S_UIScale.big"), baseTxt = Full(@"Contra_S\UI_Scale\base.txt");
        if (scale <= 1.05 || !File.Exists(baseTxt))
        {
            if (File.Exists(big)) File.Delete(big);
            Log("роздільна здатність " + res + ": значки звань звичайного розміру");
            return;
        }
        Func<string, string> s = v => ((int)Math.Round(int.Parse(v) * scale)).ToString();
        string text = File.ReadAllText(baseTxt, Encoding.GetEncoding(28591));
        text = Regex.Replace(text, @"(Texture(?:Width|Height)\s*=\s*)(\d+)", m => m.Groups[1].Value + s(m.Groups[2].Value));
        text = Regex.Replace(text, @"(Left|Top|Right|Bottom):(\d+)", m => m.Groups[1].Value + ":" + s(m.Groups[2].Value));
        byte[] data = Encoding.ASCII.GetBytes(text.Replace("\r\n", "\n").Replace("\n", "\r\n"));
        File.WriteAllBytes(big, BuildBig(@"Data\INI\MappedImages\HandCreated\ContraS_UIScale.ini", data));
        Log("роздільна здатність " + res + ": значки звань x" + scale.ToString("0.00") + " (!!!Contra_S_UIScale.big)");
    }

    static void BE(BinaryWriter w, int v)
    {
        w.Write(new[] { (byte)(v >> 24), (byte)(v >> 16), (byte)(v >> 8), (byte)v });
    }

    // BIGF: "BIGF", total size (LE), count (BE), header size (BE), per file offset (BE), size (BE), name\0, "L225" + 4 zeros
    static byte[] BuildBig(string name, byte[] data)
    {
        byte[] nb = Encoding.GetEncoding(1252).GetBytes(name);
        int header = 16 + 8 + nb.Length + 1 + 8;
        using (var ms = new MemoryStream())
        using (var w = new BinaryWriter(ms))
        {
            w.Write(Encoding.ASCII.GetBytes("BIGF"));
            w.Write(header + data.Length);
            BE(w, 1); BE(w, header); BE(w, header); BE(w, data.Length);
            w.Write(nb); w.Write((byte)0);
            w.Write(Encoding.ASCII.GetBytes("L225")); w.Write(0);
            w.Write(data);
            w.Flush();
            return ms.ToArray();
        }
    }

    void Shortcut()
    {
        try
        {
            string lnk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Generals SX.lnk");
            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic sc = shell.CreateShortcut(lnk);
            sc.TargetPath = Full(@"Contra_S\Launcher\Generals SX.exe");
            sc.WorkingDirectory = Full(@"Contra_S\Launcher");
            sc.IconLocation = Full(@"Contra_S\Launcher\Generals SX.exe") + ",0";
            sc.Save();
            Log("ярлик на робочому столі: Contra SX");
        }
        catch (Exception e) { Log("ярлик не створено (" + e.Message + ") - є Contra_S\\Desktop_Shortcut.bat"); }
    }

    void StrayArchives()
    {
        // the game loads *.big from every subfolder except Data: a stray copy breaks the game
        foreach (string d in Directory.GetDirectories(game))
        {
            if (Path.GetFileName(d).Equals("Data", StringComparison.OrdinalIgnoreCase)) continue;
            foreach (string f in Directory.GetFiles(d, "*.big", SearchOption.AllDirectories))
                Log("УВАГА: архів у підпапці, гра його теж вантажить: " + f.Substring(game.Length + 1) + " - перенесіть його з папки гри");
        }
    }
}

class SetupForm : Form
{
    readonly TextBox path = new TextBox();
    readonly TextBox log = new TextBox();
    readonly Label status = new Label();
    readonly Button install = new Button();
    readonly Button close = new Button();
    readonly Button browse = new Button();
    static readonly Color Ok = Color.FromArgb(0, 110, 40), Bad = Color.FromArgb(180, 20, 20);

    public SetupForm(string dir)
    {
        Text = "Contra SX - встановлення";
        Font = SystemFonts.MessageBoxFont;
        AutoScaleMode = AutoScaleMode.Font;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(680, 470);
        MinimumSize = new Size(560, 380);
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }

        var grid = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(12), ColumnCount = 1, RowCount = 6 };
        grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        for (int i = 0; i < 6; i++) grid.RowStyles.Add(i == 4 ? new RowStyle(SizeType.Percent, 100) : new RowStyle(SizeType.AutoSize));

        var intro = new Label
        {
            AutoSize = true, Margin = new Padding(0, 0, 0, 10),
            Text = "Встановлює Contra SX (" + Installer.Version().Replace("\n", ", ") + ") у папку Zero Hour з Contra X Beta 2 Patch 1.\n" +
                   "Старі файли Contra_S, UA_Chat і GenTool буде видалено; їх копія - у папці гри, _Contra_SX_Backup.\n" +
                   "Перед встановленням закрийте гру, лаунчер Contra і UA_Chat."
        };
        var folderLabel = new Label { AutoSize = true, Text = "Папка гри:", Margin = new Padding(0, 0, 0, 2) };

        var row = new TableLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, ColumnCount = 2, RowCount = 1, Margin = new Padding(0) };
        row.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        row.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        path.Dock = DockStyle.Fill;
        path.Margin = new Padding(0, 1, 6, 0);
        path.Text = dir ?? "";
        path.TextChanged += delegate { UpdateStatus(); };
        browse.Text = "Вибрати...";
        browse.AutoSize = true;
        browse.Margin = new Padding(0);
        browse.Click += delegate { Browse(); };
        row.Controls.Add(path, 0, 0);
        row.Controls.Add(browse, 1, 0);

        status.AutoSize = true;
        status.Margin = new Padding(0, 6, 0, 8);

        log.Multiline = true;
        log.ReadOnly = true;
        log.ScrollBars = ScrollBars.Vertical;
        log.Dock = DockStyle.Fill;
        log.Font = new Font("Consolas", 9f);
        log.BackColor = SystemColors.Window;
        log.Margin = new Padding(0);

        var buttons = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, FlowDirection = FlowDirection.RightToLeft, Margin = new Padding(0, 10, 0, 0) };
        close.Text = "Закрити";
        close.AutoSize = true;
        close.Click += delegate { Close(); };
        install.Text = "Встановити";
        install.AutoSize = true;
        install.Font = new Font(Font, FontStyle.Bold);
        install.Click += delegate { Install(); };
        buttons.Controls.Add(close);
        buttons.Controls.Add(install);

        grid.Controls.Add(intro, 0, 0);
        grid.Controls.Add(folderLabel, 0, 1);
        grid.Controls.Add(row, 0, 2);
        grid.Controls.Add(status, 0, 3);
        grid.Controls.Add(log, 0, 4);
        grid.Controls.Add(buttons, 0, 5);
        Controls.Add(grid);
        AcceptButton = install;
        CancelButton = close;
        UpdateStatus();
    }

    void UpdateStatus()
    {
        string problem = Installer.Problem(path.Text.Trim().Trim('"'));
        status.Text = problem ?? "Папка підходить: Zero Hour з Contra X Beta 2 Patch 1.";
        status.ForeColor = problem == null ? Ok : Bad;
        install.Enabled = problem == null;
    }

    void Browse()
    {
        using (var dlg = new FolderBrowserDialog { Description = "Папка Command and Conquer Generals Zero Hour (там, де Contra_Launcher.exe)", ShowNewFolderButton = false })
        {
            if (Directory.Exists(path.Text)) dlg.SelectedPath = path.Text;
            if (dlg.ShowDialog(this) == DialogResult.OK) path.Text = dlg.SelectedPath;
        }
    }

    void Say(string s)
    {
        if (IsDisposed) return;
        BeginInvoke((MethodInvoker)delegate { log.AppendText(s + Environment.NewLine); });
    }

    void Install()
    {
        string dir = path.Text.Trim().Trim('"');
        string running = Installer.RunningProgram();
        if (running != null)
        {
            status.Text = "Закрийте " + running + " (гра, лаунчер Contra, UA_Chat) і натисніть «Встановити» ще раз.";
            status.ForeColor = Bad;
            return;
        }
        if (!Installer.CanWrite(dir))
        {
            // a folder such as Program Files: start again as administrator with the same folder
            try
            {
                Process.Start(new ProcessStartInfo(Application.ExecutablePath, "/dir \"" + dir.TrimEnd('\\') + "\"") { Verb = "runas", UseShellExecute = true });
                Close();
            }
            catch (Exception)
            {
                status.Text = "Немає права писати в цю папку. Запустіть інсталятор від імені адміністратора.";
                status.ForeColor = Bad;
            }
            return;
        }
        install.Enabled = browse.Enabled = path.Enabled = close.Enabled = false;
        log.Clear();
        status.Text = "Встановлення...";
        status.ForeColor = SystemColors.ControlText;
        var t = new Thread(delegate ()
        {
            bool ok = new Installer(dir, Say, true).Run();
            BeginInvoke((MethodInvoker)delegate
            {
                status.Text = ok ? "Готово. Запускайте гру ярликом «Contra SX» на робочому столі."
                                 : "Не встановлено - причина в журналі нижче.";
                status.ForeColor = ok ? Ok : Bad;
                browse.Enabled = path.Enabled = close.Enabled = true;
                install.Enabled = Installer.Problem(path.Text.Trim().Trim('"')) == null;
                install.Text = "Встановити ще раз";
                (ok ? close : install).Focus();
            });
        });
        t.IsBackground = true;
        t.Start();
    }
}
