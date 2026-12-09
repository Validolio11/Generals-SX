# Моделі: Drawable і модулі малювання

- `GMD/GameEngine/Source/GameClient/Drawable.cpp`, `GMD/GameEngine/Include/GameClient/Drawable.h`.
  - Конструктор: registerDrawable (ID, список), рядок підпису (DisplayStringManager), модулі DRAW і CLIENT_UPDATE через
    TheModuleFactory, onObjectCreated, setShadowsEnabled, звук оточення.
  - `getDrawModules()` застосовує "брудний" стан (`m_isModelDirty` -> `replaceModelConditionStateInDrawable`, прапорець
    знімається на початку). `getDrawModulesNonDirty()` - без цього.
  - `clearAndSetModelConditionFlags`, `replaceModelConditionFlags` - стан моделі (DIRTY_CONDITION_FLAGS).
  - `reactToTransformChange` - матриця в модулі (з логіки відкладено, див. 20_2_ядра.md).
  - `getBarrelCount`, `getProjectileLaunchOffset`, `getPristineBonePositions` - для логіки, за станом логіки.
  - `handleWeaponFireFX` - спалах/трасер/віддача; `updateDrawableClipStatus` - набої на моделі.
  - Шкала ХП 4K: `getContraSXUIScale()`, computeHealthRegion, drawVeterancy (п. 16 AGENTS).
- `CORE/GameEngineDevice/Source/W3DDevice/GameClient/Drawable/Draw/W3DModelDraw.cpp` (+ .h у `CORE/GameEngineDevice/Include/W3DDevice/GameClient/Module/`):
  - `W3DModelDraw::replaceModelConditionState` -> `findBestInfo` -> `setModelState` (render-об'єкт, сцена, частинки, звук).
  - `ModelConditionInfo::validateStuff` (кістки/турелі/стволи, кеш m_validStuff; без render-об'єкта вантажить модель).
  - `W3DModelDrawModuleData::validateStuffForTimeAndWeather` (з onDrawableBoundToObject).
  - `getBarrelCount` (за findBestInfo стану логіки), `getProjectileLaunchOffset`, `handleWeaponFireFX` (m_curState).
  - Інші модулі в тій же папці: Tank/Truck/Overlord/Supply/Tracer/Tree/Prop/Laser/Rope/Debris/Default/ScienceModel (іконка над робочими).
- Колір гравця на моделі: конструктор W3DModelDraw (об'єкта ще немає -> m_hexColor 0 -> модель без кольору = червоні
  смуги текстури) -> `Drawable::friend_bindToObject`/`changedTeam` -> `setIndicatorColor` -> `W3DModelDraw::replaceIndicatorColor`
  (перестворює модель, якщо колір інший). З потоку логіки setIndicatorColor відкладено на головний.
  Вада оригіналу (виправлено 2026-12-07): replaceIndicatorColor запам'ятовував колір лише коли є render-об'єкт; будівля
  в стані "чекає будівництва" (без моделі) губила колір -> червоні смуги на всіх наступних моделях. Тепер m_hexColor
  пишеться завжди, модель перемальовується, якщо є.
- Менеджер моделей: `GMD/GameEngineDevice/Source/W3DDevice/GameClient/W3DAssetManager.cpp` `Create_Render_Obj` (3 варіанти),
  Recolor_Asset, Find_Texture(color). НЕ потокобезпечний (глобальний `Set_WW3D_Load_On_Demand`, кеш прототипів) - у паралельному
  режимі будівлі виходили без кольору гравця (6B16A256). Тепер усі 3 входи під `ClientLockScope`.
  Перероблено: замість вимкнути/увімкнути глобальний прапорець - прямий `Find_Prototype(munged)->Create()`; у паралельній фазі
  промах кешу (файл / перефарбування текстур = DirectX) = бар'єр ASSET до взяття замка (`contraSXAssetMissBarrier`).
- Список моделей і пошук за ID: `GMD/.../GameClient/GameClient.cpp` registerDrawable, findDrawableByID (`m_drawableHash`), destroyDrawable.
- Створення: `GMD/GameEngineDevice/Source/W3DDevice/GameClient/W3DGameClient.cpp` `friend_createDrawable`.
