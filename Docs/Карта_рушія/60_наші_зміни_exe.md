# Наші зміни в exe (позначка "Contra SX" у коді; деталі - пункти AGENTS.md)

| що | де (GMD = GeneralsMD\Code) | AGENTS |
|---|---|---|
| Висота камери (повзунок, CameraHeight/CameraHeightIni) | GlobalData, OptionPreferences::getCameraHeight, GUI/GUICallbacks/Menus/OptionsMenu.cpp | 16 |
| Швидкість гри онлайн (GS=), m_logicFpsLimit | GameInfo, ConnectionManager.cpp, NetworkInterface, FramePacer, LanGameOptionsMenu.cpp | 16 |
| Шкала ХП 4K | GameClient/Drawable.cpp getContraSXUIScale | 16 |
| Важкий ранг (HR=1, m_rankScale) | GameInfo, GameLogic startNewGame, Player.cpp contraSXSkillPointsNeeded, Lan/SkirmishGameOptionsMenu.cpp | 19 |
| Кирилиця (Unicode-вікно) | Main/WinMain.cpp, Win32GameEngine serviceWindowsOS | 21 |
| Переграти (сутичка, LAN) | SkirmishGameOptionsMenu.cpp ContraSXRematchSkirmish, LanGameOptionsMenu.cpp ContraSXRematchLAN, QuitMenu, ScoreScreen, LANAPIhandlers | 23 |
| Мінометники в русі (MovingScatter/ReloadMultiplier) | GameLogic/Object/Weapon.cpp/.h | 25 |
| Профайлер кадру | ContraSXProfiler.h, SubsystemInterface.cpp, CSX_PROF у GameEngine/GameLogic/GameClient/W3DDisplay/W3DScene | 26 |
| Вимкнення power throttling | Main/WinMain.cpp | 26 |
| Кроки шляху (A6 steer, A3 bucket queue) | CORE/.../AI/Pathfinder/Path.cpp, PathfindCell.cpp, PathfindConstants.cpp | 27 |
| Direct3D 11 (проксі D3D8) | CORE/Libraries/Source/ContraSXDX11 (contrasx_dx11device.cpp, ContraSX_Choose_Adapter), W3DShaderManager, W3DWater | 28 |
| 2 ядра | див. 20_2_ядра.md | 29 |
