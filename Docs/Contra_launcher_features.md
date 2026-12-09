# Contra_Launcher.exe (Contra X Beta 2, v2.0.0.8) - feature inventory for a replacement launcher

Source: ildasm of `_Backup_Hotkeys_2026-12-02\Contra_Launcher.exe` (original, unpatched). .NET Framework WinForms,
namespace `Contra`, classes `MainForm`, `OptionsForm`, `Program`, `Globals`, `Messages`, `Properties.Settings`.
Nothing was run; only disassembly and read-only file inspection.

Conventions: `P` = `betaPrefix`. It is `"ContraXBeta2"` when `!ContraXBeta2_*.ctr|big` files exist (else legacy `"ContraXBeta"`).
All archive names are `<prefix>ContraXBeta2_<Name>` + `.big` (active) or `.ctr` (inactive). `!` and `!!` prefixes matter:
the engine takes a file from the first archive alphabetically, so `!!!` < `!!` < `!`.
All relative paths are relative to the process current directory = game folder (launcher is started from there; the
shortcut sets the working dir).

## 1. Core mechanism: parts are switched by renaming `.ctr` <-> `.big`

- Inactive = `.ctr`, active = `.big` (engine loads `*.big` from the game dir and subfolders, ignores `.ctr`).
- `DeleteDuplicateFiles()`: for every part in the list below, if both `<name>.ctr` and `<name>.big` exist, delete the `.big`.
  Also if both `langdata1.dat` and `langdata.dat` exist, delete `langdata1.dat`.
- `RenameBigToCtr()` (run on launcher exit, WB launch and before each game launch): renames every listed `.big` -> `.ctr`
  (File.Move, errors swallowed). Then:
  - if `langdata1.dat` exists -> move to `langdata.dat`;
  - every file in `Data\Scripts` ending `.backup` -> copy to name without `.backup`, delete the `.backup` (restores scripts);
  - if `Install_Final_ZH.bmp` exists: clear attributes, copy `Install_Final_ZH.bmp` -> `Install_Final.bmp`;
  - if `generals_zh.exe` exists: clear attributes of `generals.exe`/`generals_zh.exe`/`generals.ctr`, copy
    `generals_zh.exe` -> `generals.exe` (this is the "restore vanilla exe" step).

Full part list (exactly the list in RenameBigToCtr / DeleteDuplicateFiles):

| File (prefix + name) | Category |
|---|---|
| `!!ContraXBeta2_DisableExtraBuildingProps` | option |
| `!!ContraXBeta2_CameosHD` | option |
| `!!ContraXBeta2_ControlBarPro` | option |
| `!!ContraXBeta2_ControlBarStandard` | option |
| `!ContraXBeta2_GameData` | always on |
| `!!ContraXBeta2_DisableFogEffects` | option |
| `!!ContraXBeta2_DisableWaterEffects` | option |
| `!!ContraXBeta2_FunnyGeneralPortraits` | option |
| `!!ContraXBeta2_Patch1` | always on |
| `!ContraXBeta2_INI` | always on |
| `!ContraXBeta2_Maps` | always on |
| `!ContraXBeta2_AI` | always on |
| `!ContraXBeta2_Terrain` | always on |
| `!ContraXBeta2_Textures` | always on |
| `!ContraXBeta2_W3D` | always on |
| `!ContraXBeta2_Window` | always on |
| `!ContraXBeta2_Audio` | always on |
| `!ContraXBeta2_UnitVoicesNative` | voices |
| `!ContraXBeta2_UnitVoicesEnglish` | voices |
| `!ContraXBeta2_NewMusic` | music |
| `!!ContraXBeta2_MusicEnhanced` | music |
| `!!ContraXBeta2_MusicTheScore` | music |
| `!ContraXBeta2_HotkeysLeikeze_English` | hotkeys+lang |
| `!ContraXBeta2_HotkeysLeikeze_Russian` | hotkeys+lang |
| `!ContraXBeta2_HotkeysOriginal_English` | hotkeys+lang |
| `!ContraXBeta2_HotkeysOriginal_Russian` | hotkeys+lang |

(`!!!Contra_S*.big` and anything else are not touched by the old launcher; `Data\INI\INIZH.big` is deleted on first run, see 6.)

## 2. What `LaunchBtn_Click` does (ЗАПУСК), in order

1. `Process.GetProcessesByName("generals")`: if running and responding -> info box and return; if not responding -> Yes/No
   box, Yes kills it, No returns.
2. `DeleteDuplicateFiles()`, then `RenameBigToCtr()` (reset everything to `.ctr`, restore `generals.exe` from `generals_zh.exe`).
3. Always-on parts `.ctr` -> `.big`: `!P_INI`, `!P_Maps`, `!P_AI`, `!P_Terrain`, `!P_Textures`, `!P_W3D`, `!P_Window`, `!P_Audio`,
   `!P_GameData` (all with `!` prefix; each Move wrapped in try/catch). Also deletes `dbghelp.dll`, `dbghelp.ctr`, `dbghelp.backup`.
   `!!P_Patch1` is enabled further down (unconditional, after the options).
4. Conditional parts (each: `if condition && X.ctr exists -> Move X.ctr -> X.big`). Settings = `Properties.Settings.Default`:

| Condition | Enables |
|---|---|
| RadioOrigQuotes (Settings.VoNew) | `!P_UnitVoicesNative` |
| RadioLocQuotes (Settings.VoStandard) | `!P_UnitVoicesEnglish` |
| RadioEN && Settings.LeikezeHotkeys | `!P_HotkeysLeikeze_English` |
| RadioEN && Settings.LegacyHotkeys | `!P_HotkeysOriginal_English` |
| RadioRU && Settings.LeikezeHotkeys | `!P_HotkeysLeikeze_Russian` |
| RadioRU && Settings.LegacyHotkeys | `!P_HotkeysOriginal_Russian` |
| MNew | `!ContraXBeta_NewMusic` (note: literal legacy name without "2" - effectively never exists, a bug) AND `!!P_MusicEnhanced` |
| MTheScore | `!!P_MusicTheScore` |
| MStandard | nothing (stock music) |
| !Settings.Fog | `!!P_DisableFogEffects` |
| !Settings.WaterEffects | `!!P_DisableWaterEffects` |
| GoofyPics (Settings.GenPicGoo) | `!!P_FunnyGeneralPortraits` |
| Settings.ControlBarPro | `!!P_ControlBarPro` |
| else if Settings.ControlBarStandard | `!!P_ControlBarStandard` |
| (neither = "ControlBarContra") | nothing: Contra's own bar in INI/Window |
| Settings.CameosDouble | `!!P_CameosHD` |
| !Settings.ExtraBuildingProps | `!!P_DisableExtraBuildingProps` |
| always | `!!P_Patch1` |

   Mutually exclusive groups: language (EN/RU) x hotkeys (Leikeze/Original) = exactly one of the 4 Hotkeys archives;
   voices Native|English; music Standard|New|TheScore; control bar Pro|Contra|Standard; cameos HD|Standard; funny portraits Default|Goofy.
   Note: language radio EN/RU also decides only the Hotkeys_* archive suffix (that archive carries `Data\English\generals.csf` or
   Russian strings + hotkeys). There is no separate language archive otherwise.
5. Language filter: if `!Settings.LangF` and `langdata.dat` exists -> rename `langdata.dat` -> `langdata1.dat` (disables profanity filter
   data; renamed back by RenameBigToCtr). SEPARATELY and ALWAYS (not tied to LangF): if `Data\Scripts` exists, every file in it whose
   extension is not `.backup` is copied to `<file>.backup` (overwrite) and the original deleted (loose scripts hidden so the archive
   scripts win; restored by RenameBigToCtr on exit / next launch).
6. Loading-screen swap: if `Install_Final.bmp` and `Install_Final_Contra.bmp` exist: clear attributes; copy `Install_Final.bmp` ->
   `Install_Final_ZH.bmp` (backup of vanilla) and `Install_Final_Contra.bmp` -> `Install_Final.bmp`. (The check `Exists("Install_Final_ZH")`
   has no extension, so only the attribute reset of the _ZH file is skipped; the copies still run.) Restored on exit by RenameBigToCtr.
7. Anisotropic: `Settings.Anisotropic` ? `EnableAnisotropicFiltering()` : `DisableAnisotropicFiltering()` (section 5).
8. If `GermanZH.big` and `GenArial.ttf` exist: delete `GenArial_.ttf` if present, rename `GenArial.ttf` -> `GenArial_.ttf`
   (German install font fix).
9. MD5 check of `generals.ctr` vs `ee7d5e6c2d7fb66f5c27131f33da5fd3`; mismatch -> warning "Do you want to start anyway?" (Yes -> StartGenerals).
   (Our patched copy always passes: call `op_Inequality` replaced with constant false.)
10. `StartGenerals()`:
   - requires `binkw32.dll` and `mss32.dll` else error box (offers link to Online Instructions on GitHub);
   - if `generals.exe` and `generals.ctr` exist: clear attributes (generals.exe, generals_zh.exe if it exists, generals.ctr);
     `File.Copy("generals.exe","generals_zh.exe",overwrite)` (backup of the currently installed vanilla exe - so `generals_zh.exe` is
     overwritten on every launch with whatever `generals.exe` is) then `File.Copy("generals.ctr","generals.exe",overwrite)`;
   - if `generals.exe` missing -> `CheckInstallDir()` error box;
   - `wbRunningDialogResultYes()`: if process `worldbuilder_ctr` is running -> Yes/No warning "preferences may not load"; No aborts;
   - `Process.Start`: FileName `generals.exe`, Arguments = `BuildGeneralsArguments()`, EnableRaisingEvents = true,
     WorkingDirectory = `Path.GetDirectoryName("generals.exe")` (empty = current dir = game folder), no verb, no UseShellExecute override;
     (admin comes from the shipped compat/manifest settings, not from the launcher);
   - hooks `Exited` -> `WindowState = Minimized(1)`... exactly: sets `WindowState` to 1 before start (minimize launcher on start) and the
     Exited handler `<StartGenerals>b__123_0` sets `WindowState = 0` (restore launcher window when game exits). It does NOT restore
     `generals.exe` on exit.
   - Arguments: QS = QSCheckBox, Win = WinCheckBox. none -> `""`; QS only -> `-quickstart -nologo`; both -> `-win -quickstart -nologo`;
     Win only -> `-win`.
   - No exe flags for resolution/camera. No compatibility-mode API: it is set externally (registry `AppCompatFlags` / shipped
     `generals.lcf`, `Generals.dat`). No LAA handling in the original launcher (that was our patch).
11. After the game exits: nothing is restored (`generals.exe` stays = Contra exe until launcher exit or the next RenameBigToCtr).
    Parts stay `.big` until launcher exit.

## 3. Launcher exit (`OnApplicationExit`, ExitBtn, Form closed)

- cancel HTTP token; `DeleteDuplicateFiles()`; `RenameBigToCtr()` (all parts -> `.ctr`, `generals_zh.exe` -> `generals.exe`,
  `Install_Final_ZH.bmp` -> `Install_Final.bmp`, scripts restored, `langdata1.dat` -> `langdata.dat`).
- Options.ini swap (only if `Options_ZH.ini` exists in the user data folder): clear attributes; `Options.ini` -> `Options_CTR.ini`
  (overwrite); `Options_ZH.ini` -> `Options.ini` (overwrite). i.e. save Contra options, restore vanilla options.
- `DisableAnisotropicFiltering()` (section 5).
- Save all radio/checkbox state back to Settings (LangEN, LangRU, MusicNew/TheScore/Standard, VoNew/VoStandard, Quickstart,
  Windowed, GenPicDef/GenPicGoo, Flag_GB/RU/UA/BG/DE); `Settings.Save()`; delete `<UserData>\_tmpChunk.dat`; `Close()`.
- `Form1_FormClosed`: self-update housekeeping (`Contra_Launcher_<ver>.exe` rename dance, see 8).

## 4. Settings storage (`user.config`)

- Path (this PC): `%LOCALAPPDATA%\Contra\Contra_Launcher.exe_Url_dr5nphu103hd2bjw4lv2hcaqr2yoksh3\2.0.0.8\user.config`
  (standard .NET user settings; hash part depends on exe path/identity, version dir = assembly version; `Upgrade()` is called when
  `UpgradeRequired` is true to carry over from the previous version, then set to false).
- Section `userSettings` / `Contra.Properties.Settings`; each `<setting name=".." serializeAs="String"><value>True|False|text</value>`.
- Keys and original defaults (the current file lacks Shadows3D, DisableDynamicLOD, ParticleCap, IP_Label = defaults):

| Key | Default | Meaning |
|---|---|---|
| LangEN / LangRU | True / False | game language radio (English / Russian; "Рос."=our "Укр.") |
| MusicStandard / MusicNew / MusicTheScore | True / False / False | music radio |
| VoStandard / VoNew | True / False | unit voices: English-localized (UnitVoicesEnglish) / original native (UnitVoicesNative; RadioOrigQuotes) |
| Quickstart / Windowed | False / False | launch checkboxes (`-quickstart -nologo` / `-win`) |
| GenPicDef / GenPicGoo | True / False | funny general portraits off/on |
| Flag_GB / Flag_RU / Flag_UA / Flag_BG / Flag_DE | True,F,F,F,F | launcher UI language |
| Fog | False | checkbox "Fog effect" (False -> DisableFogEffects on) |
| WaterEffects | True | (False -> DisableWaterEffects on) |
| HeatEffects | False | mirrors Options.ini HeatEffects |
| LangF | True | language (profanity) filter |
| ExtraBuildingProps | True | (False -> DisableExtraBuildingProps on) |
| ControlBarPro / ControlBarContra / ControlBarStandard | True / False / False | control bar radio |
| CameosDouble / CameosStandard | True / False | cameos HD radio |
| LeikezeHotkeys / LegacyHotkeys | False / True | hotkey style radio ("Legacy" = Original) |
| Anisotropic | True | ENB anisotropic d3d8 |
| Shadows3D, DisableDynamicLOD | False | stored, mostly unused (real values live in Options.ini) |
| Res, ParticleCap, IP_Label | "" | strings (unused/legacy) |
| FirstRun | True | first-run setup done flag |
| UpgradeRequired | True | settings migration flag |

A new launcher can use its own JSON/ini; to stay compatible with the old one reuse the keys above.

## 5. Graphics/anisotropic (ENB d3d8) and GenTool

- ENB files in the game folder: `d3d8.enb`, `d3d8x.enb`, `config.enb` (all present now). Wrapper MD5 `b7036b32233008279074003c4c408a1f`.
- `EnableAnisotropicFiltering()`: if `d3d8.dll` exists and its MD5 == ENB md5: copy `config.enb` -> `config.ini`, `d3d8.enb` -> `d3d8.dll`
  (overwrite). Else if `d3d8.dll` is anything else (e.g. GenTool) or missing and md5 != ENB: copy `config.enb` -> `config.ini`,
  `d3d8x.enb` -> `d3d8x.dll`. (Actually coded as two branches on "d3d8.dll exists" - see AGENTS item 22: ENB goes to `d3d8.dll`
  only if `d3d8.dll` is absent or already ENB; otherwise to `d3d8x.dll`, which DXVK/GenTool never loads.)
- `DisableAnisotropicFiltering()`: if `config.ini` contains "MaxAnisotropy": copy `config.ini` -> `config.enb`, delete `config.ini`;
  if `d3d8x.dll` md5 == ENB: copy `d3d8x.dll` -> `d3d8x.enb`, delete `d3d8x.dll`.
  (A copy of `d3d8.dll` that is ENB is left in place by this call.)
- GenTool (`Form1_Shown`): if `d3d8.dll` is GenTool (`isGentoolInstalled`: version.dll ProductName == "GenTool") and outdated
  (`isGentoolOutdated(path, 85)` = ProductVersion minor < 85) or md5 is `70c28745f6e9a9a59cfa1be00df6836a` /
  `13a13584d97922de92443631931d46c3` -> HTTP GET `http://www.gentool.net/download/patch`, picks newest, offers (message box) to
  `DownloadGentool(http://www.gentool.net/download/<file>)` into the game folder (`gtwc_DownloadCompleted` unzips d3d8.dll/etc.).
  Selecting the "Control bar Pro" radio shows warning `W_GenToolNotInstalledOrNotUpToDate` unless GenTool >= 85 is installed
  (opens `https://www.gentool.net/`). Irrelevant for our SH engine.
- First-run ControlBar defaults (`FirstRun`): if screen aspect (`AspectRatio`: w/h > 1.7 -> "16:9" else "4:3") is 16:9 and GenTool
  installed & not outdated -> ControlBarPro=true, Contra=false, Standard=false, CameosDouble=true; else ControlBarContra=true (Pro=false),
  CameosDouble per branch (true in one path, Standard in the other). Then `FirstRun=false`, `Save()`.

## 6. Files outside the game folder

User data dir `myDocPath` (`Globals`): `Documents\Command and Conquer Generals Zero Hour Data\` if it exists; else
`Documents\<UserDataLeafName>\` where `UserDataLeafName` is read from HKLM `SOFTWARE\[Wow6432Node\]Electronic Arts\EA Games\Command and Conquer Generals Zero Hour`
(x86 vs x64 by `IntPtr.Size`). `Globals.userOS` = "64"/"32".

### 6.1 `Options.ini` (in myDocPath) - written by the launcher Options window (OptionsForm.AcceptBtn_Click)
All edits are regex replacements on the file text (CRLF), writing `\r\nKey = value\r`:

| Control | Key written | Values |
|---|---|---|
| Shadows3DCheckBox | `UseShadowVolumes` | checked=Yes, unchecked=No |
| Shadows2DCheckBox | `UseShadowDecals` | Yes/No |
| CloudShadowsCheckBox | `UseCloudMap` | Yes/No |
| ExtraGroundLightingCheckBox | `UseLightMap` | Yes/No |
| SmoothWaterBordersCheckBox | `ShowSoftWaterEdge` | Yes/No |
| BehindBuildingsCheckBox | `BuildingOcclusion` | Yes/No |
| ShowPropsCheckBox | `ShowTrees` | Yes/No |
| ExtraAnimationsCheckBox | `ExtraAnimations` | Yes/No |
| DisableDynamicLODCheckBox | `DynamicLOD` | checked => `No`, unchecked => `Yes` (inverted: "disable") |
| HeatEffectsCheckBox | `HeatEffects` | Yes/No (+ Settings.HeatEffects; clicking it warns "black screen" `W_BlackScreen`) |
| resolutionComboBox | `Resolution` | only if text matches `^[0-9]{3,4}x[0-9]{3,4}$`; writes `Resolution = W H` (space-separated); else error `E_InvalidRes` and abort |
| ParticleCapTrackBar | `MaxParticleCount` | integer trackbar value |
| TextureResTrackBar | `TextureReduction` | trackbar 1 -> 2 (Low), 2 -> 1 (Medium), else 0 (High) |

Reading (OptionsForm ctor): loads the same keys case-insensitively from `Options.ini` (`useshadowvolumes = yes` etc.); if
`StaticGameLOD` is Low/Medium/High it is rewritten to `StaticGameLOD = Custom`; resolution combo lists all modes from
`EnumDisplaySettings` (distinct `WxH`), `MaxParticleCount`/`TextureReduction` fill the sliders. Missing file -> `E_NotFound_OptionsIni`.
`Form1_Shown`: if `Options.ini` is missing -> `CreateOptionsINI()`; if any of StaticGameLOD, UseShadowVolumes, UseShadowDecals,
UseCloudMap, UseLightMap, ShowSoftWaterEdge, BuildingOcclusion, ShowTrees, ExtraAnimations, DynamicLOD, HeatEffects is missing -> delete and recreate.

Default content of `CreateOptionsINI()` (Options.ini): `IdealStaticGameLOD = High`, `Resolution = <screenW> <screenH>` (primary screen),
`BuildingOcclusion = Yes`, `DynamicLOD = Yes`, `ExtraAnimations = Yes`, `HeatEffects = No`, `ShowSoftWaterEdge = Yes`, `ShowTrees = Yes`,
`StaticGameLOD = Custom`, `MaxParticleCount = 2500`, `TextureReduction = 0`, `UseCloudMap = Yes`, `UseLightMap = Yes`,
`UseShadowDecals = Yes`, `UseShadowVolumes = Yes` (one per line, written as bytes of the joined array).

Options.ini / Options_CTR.ini / Options_ZH.ini juggling (startup `Form1_Shown`, after the checks above):
- fresh Options.ini created -> clear attributes, copy `Options.ini` -> `Options_CTR.ini`.
- if `Options.ini` exists and neither `Options_ZH.ini` nor `Options_CTR.ini` exist: copy `Options.ini` -> `Options_ZH.ini` and -> `Options_CTR.ini`.
- if `Options_CTR.ini` exists: copy `Options.ini` -> `Options_ZH.ini`, then `Options_CTR.ini` -> `Options.ini`.
  (So while the launcher runs, `Options.ini` = Contra's options; vanilla options are parked in `Options_ZH.ini`; restored on exit, section 3.)
- First run only: in `Options.ini` regex `\r?\nHeatEffects = Yes` -> `\r\nHeatEffects = No`; in `Skirmish.ini` `SuperweaponRestrict = No` -> `Yes`.
- Not written by the old launcher: `CameraHeight`, `CameraHeightIni` (our SH exe writes/reads those), `Resolution` apart from above.

### 6.2 Camera height = `MaxCameraHeight` in `!ContraXBeta2_GameData.big` (the ARCHIVE itself)
- Options button (`optionsBtn_Click`): if both `!P_GameData.ctr` and `!P_GameData.big` exist, delete the `.big`; if `.ctr` exists move it to
  `.big` (so the file is editable); requires Options.ini to exist (else `E_NotFound_OptionsIni`); opens a single OptionsForm instance.
- `CamHeightRegexReplace("!ContraXBeta2_GameData.big")` runs on Accept: reads the BIG as windows-1252 text, regex
  `  MaxCameraHeight = .*\r?\n` -> `  MaxCameraHeight = <N>.0 ;350.0\r\n` (two leading spaces; keeps total length because N is always 3 digits),
  writes the file back with the same encoding. If trackbar value > 392 (0x188) it also replaces `  DrawEntireTerrain = No` -> `Yes`,
  otherwise `Yes` -> `No` (same-length replacement).
- Value: `CameraHeightTrackBar.Value`; on 16:9 screens (w/h > 1.7) the slider is shown +110 vs the file value
  (write `Value-110`, read `parsed+110`). Label text `CameraHeightString` + value + ".0". File not found -> `E_NotFound_GameDataP3`; IOException
  (game running locks file) -> `E_CloseGameDataP3`.
- Reading: `ReadCameraHeight(!P_GameData.big)` scans for the line containing ` MaxCameraHeight =`, takes text after the first `.`... (digits only).
- `IsGeneralsRunning()`: if options window active and process `generals` exists -> warning `W_ChangesAfterGameRestart`.
- Other Accept-time Settings writes: Fog, WaterEffects, LangF, ExtraBuildingProps, ControlBar radio trio, Cameos pair,
  Leikeze/Legacy hotkeys, Anisotropic, HeatEffects -> `Settings.Save()`; window closes.

Options window controls (OptionsForm): Shadows3D, Shadows2D, CloudShadows, ExtraGroundLighting, SmoothWaterBorders, BehindBuildings,
ShowProps (trees), ExtraAnimations, DisableDynamicLOD, HeatEffects, Fog, WaterEffects, LangFilter, ExtraBuildingProps, AnisoCheckBox;
radio groups ControlBar {Pro, Contra, Standard}, Cameos {Double(HD), Standard}, Hotkeys {Leikeze, Legacy(Original)};
resolutionComboBox (editable), trackbars CameraHeight, TextureRes (1-3), ParticleCap; hover info panel (picture + header/performance/
description labels per option; images from Resources); buttons Accept/Close. Texts: GB/RU/UA/BG/DE via `Messages.GenerateMessage(key, lang)`.

## 7. Main form controls (MainForm) and what they do

- Buttons: ЗАПУСК (`LaunchBtn`), Options (`optionsBtn`; flashes on first run via OptionsFlashTimer1/2), WorldBuilder (`WBBtn`), ModDB, Discord,
  Donate (flashing), Exit, small Exit/Minimize, Game folder (`GameFolder` / label -> `Process.Start(CurrentDirectory)`),
  Data folder (`DataFolder` -> opens myDocPath), links: online instructions, replays, custom addons, support, YouTube (predator, dce),
  Cancel mod download.
- Checkboxes: `QSCheckBox` (quickstart), `WinCheckBox` (windowed).
- Radios: game language `RadioEN` / `RadioRU` (not mutually exclusive with the flag set; saved in LangEN/LangRU);
  music `MStandard` / `MNew` / `MTheScore`; voices `RadioOrigQuotes` (native) / `RadioLocQuotes` (english); portraits `DefaultPics` / `GoofyPics`;
  launcher UI flags `RadioFlag_GB/RU/UA/BG/DE` (culture en-US/ru-RU/uk-UA/bg-BG/de-DE; switch `Thread.CurrentUICulture`, reapply
  resources, re-fetch MOTD; `Globals.currentLanguage` "EN/RU/UA/BG/DE" selects message texts).
- `Form1_Shown` startup sequence: `UpdateLogic()` (self + mod update checks and MOTD), GenTool check (5), delete `Contra_Launcher_ToDelete.exe`,
  Options.ini checks (6.1), `MTheScore`/music file bookkeeping: moves `!P_MusicEnhanced` and `!P_MusicTheScore` between the `!` and `!!`
  prefixes (if the `!!` variant exists and the `!` one is absent... renames `!`->`!!`) and disables the TheScore radio if
  `!!ContraXBeta2_MusicTheScore.(ctr|big)` missing; first-run block (below); install sanity checks.
- First-run block (`Settings.FirstRun`): delete `dbghelp.dll/.ctr/.backup`; delete old VPN files in `%APPDATA%\Contra\vpnconfig\contravpn`,
  `contra\vpn\32`, `64`, `tinc-*.cmd/ps1/url/txt`; delete `Data\INI\INIZH.big` (if exists; on failure error `E_Cannot_Delete_INIZH` and opens
  `Data\INI`); pick language radios/flags from `CultureInfo` (en-US, ru-RU, uk-UA, bg-BG, de-DE); welcome message `I_WelcomeMessage`; edit Options.ini
  HeatEffects/Skirmish.ini as above; prune dirs in `%APPDATA%\Contra` except `vpnconfig`, `Contra007Classic_Launcher_Url*`;
  `CheckFirewallExceptions()`; default control bar/cameos (5); `FirstRun=false`.
- Sanity messages after startup: if neither `!P_INI.ctr` nor `.big` exist and the launcher sits inside a Desktop path -> `W_NotFound_ContraOnDesktop`;
  if P is Beta2 and `!!ContraXBeta2_Patch1.ctr|big` missing -> `I_Patch1NotFound` + opens `https://www.moddb.com/mods/contra/downloads`;
  `ShowWarningIfFilesExist` (warns, Yes opens the folder) for loose mod files: `Data\INI\*.ini`, `Art\W3D\*.w3d`, `Window\*.wnd`, `Data\*.str`,
  `Data\English\*.csf`, `Data\English\*.ini` (our rule: never put these loose).

## 8. Network / online / updates / firewall

- Online play itself: the launcher has no netcode; Contra exe differs from ZH 1.04 only by LAN port 8086 -> 8087 (AGENTS 10). Launcher only
  (a) writes firewall rules, (b) shows online-instruction links.
- `CheckFirewallExceptions()`: if both `game.dat` and `generals.exe` exist -> `SetFirewallExcemption` each: via `netsh.exe`
  `advfirewall firewall show rule name="Contra - <file>"`; if missing add two inbound rules (tcp and udp)
  `name="Contra - <file>" dir=in action=allow program="<full path>" protocol=tcp|udp profile=private,public edge=yes enable=yes`.
  Needs admin (launcher itself is not elevated; netsh call is best effort).
- `UpdateLogic` / `GetLauncherUpdate` / `GetModUpdate` / `RetrieveMOTD`: HTTP GET `versions.txt` from GitHub raw (ContraMod/Launcher
  repo; URL in field at IL 4231), launcher zip `.../Contra_Launcher.zip` from GitHub releases (4235), mod downloads from
  `http://contra.cncguild.net/Downloads/` (4239) and ModDB. Parses `Launcher: <ver>`, `Contra: ...`, `MOTD-EN|RU|UA|BG|DE: ...` lines.
  Offers "Update Available" dialogs; downloads zips with progress (`DownloadFile`, `DownloadFileSimple`, `CancelModDLBtn`), extracts with
  `ZipArchive`, swaps files; launcher self-update = new `Contra_Launcher_<ver>.exe` -> rename running exe to `Contra_Launcher_ToDelete.exe`,
  move new to `Contra_Launcher.exe`, restarts (`Program.IsLikelyUpdateRestart`, mutex wait). A replacement launcher should NOT self-update
  from Contra's GitHub (it would overwrite our patched exe) - drop all of this.
- Single instance: named mutex `Contra_Launcher`; second instance shows "Contra Launcher is already running!" (localized per Flag_*),
  exits (Program.Main also kills older instance with same process name if >N seconds old / after an update restart).

## 9. WorldBuilder button (`WBBtn_Click`)

- `DeleteDuplicateFiles(); RenameBigToCtr();` then enables ONLY: `!!P_Patch1`, `!P_INI`, `!P_Maps`, `!P_AI`, `!P_Terrain`, `!P_Textures`,
  `!P_W3D`, `!P_Window`, `!P_Audio`, `!P_GameData`, `!P_HotkeysOriginal_English`, `!P_UnitVoicesEnglish` (.ctr -> .big);
  water: `!WaterEffects` handling (enable/disable DisableWaterEffects per Settings.WaterEffects); anisotropic enable/disable per setting.
- Starts `WorldBuilder_Ctr.exe` if present, else `WorldBuilder.exe` (WorkingDirectory = its folder, Verb = `runas` => elevated); else `E_NotFound_WB`.
  Process name `worldbuilder_ctr` is what `wbRunningDialogResultYes` watches before a game start.

## 10. Patches already made by us to this launcher (AGENTS items 11, 13, 14)
- MD5 check bypass (`call op_Inequality` at file 0x1609 -> pop,pop,ldc.i4.0,nop,nop).
- Window title resource -> "Contra SX"; UA radio texts "Рос."->"Укр." (0x1E591), "Мову"->"Мова" (0x1E6DD).
- Anisotropic/ENB: when `d3d8.dll` is DXVK/dgVoodoo/other, `d3d8x.enb -> d3d8x.dll` copy is harmless (not loaded).

## 11. Checklist for the new launcher (behaviour to reproduce)

1. Locate game dir + user data dir (section 6 rules); single-instance mutex.
2. Settings store (keys in section 4; at minimum LangEN/RU(UA), Leikeze/Legacy hotkeys, music, voices, portraits, fog, water,
   ExtraBuildingProps, ControlBar trio, CameosDouble, LangF, Quickstart, Windowed, UI language).
3. On launch: kill/refuse if `generals` running; reset all parts to `.ctr`; enable always-on list + conditional list (tables above);
   langdata toggle for LangF; (our engine: generals.ctr -> generals.exe copy with backup `generals.exe` -> `generals_zh.exe`;
   args per BuildGeneralsArguments; WorkingDirectory = game folder); minimize launcher, restore when the game exits.
4. On exit (and WB): reset all parts to `.ctr`, restore `generals.exe` from `generals_zh.exe`, restore Options.ini swap, save settings.
5. Options UI: Options.ini keys (6.1), camera height (6.2 - for SH use `Options.ini` `CameraHeight`/`CameraHeightIni` per AGENTS 16,
   not the BIG patch), resolution list, texture reduction/particles/shadows etc.
6. Extras worth keeping: firewall rules (netsh), open game folder/data folder, WorldBuilder start with part set (section 9),
   warnings for loose mod files, DXVK/DX11/ENB d3d8 handling (ours: `dxvk()` in build_all.py).
7. Drop: update/MOTD/ModDB/GenTool download, first-run VPN cleanup, German font fix (optional), Install_Final.bmp swap (cosmetic).

Known quirks of the original that are bugs, not features: the legacy `!ContraXBeta_NewMusic` name (no "2"); `Install_Final_ZH` existence
test without extension; `generals_zh.exe` is overwritten at every launch with the current `generals.exe` (so if the launcher crashes
mid-game and `generals.exe` already holds the Contra/SH exe, the "vanilla backup" becomes the mod exe).
