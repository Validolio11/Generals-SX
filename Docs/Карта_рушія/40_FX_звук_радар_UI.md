# FX, частинки, звук, радар, примари, інтерфейс

- FX: `CORE/GameEngine/Source/GameClient/FXList.cpp` (`FXList::doFXPos/doFXObj`, нагети: ParticleSystem, Sound, Tracer,
  LightPulse, ViewShake, TerrainScorch, FXListAtBonePos). Header `CORE/GameEngine/Include/GameClient/FXList.h`
  (статичні `FXList::doFXPos(fx, ...)`). Лише клієнт (GameClientRandom; GameLogicRandom не вживається).
- Частинки: `CORE/GameEngine/Source/GameClient/System/ParticleSys.cpp` (`createParticleSystem`, `destroyParticleSystemByID`, UPDATE).
  - `ParticleSystemManager::update` викликає GameClient::update (після Display UPDATE, лише якщо `TheGameLogic->hasUpdated()`,
    розділ профайлера C_PARTUPD): completeLogicFrameDrawUpdate -> `ParticleSystem::update` кожної системи -> smudge.
  - Система, прив'язана до об'єкта, щокадру читає логіку: `updateTransform` і `updateVisibility` -> `TheGameLogic->findObjectByID`,
    getTransformMatrix/getPosition/getShroudedStatus (у паралельному режимі - поки логіка рахує крок).
  - Межа частинок `TheGlobalData->m_maxParticleCount` (у повторі ботів весь час 4501 = межа); при новій частинці
    `ParticleSystem::createParticle` -> `removeOldestParticles` (списки за пріоритетом m_allParticlesHead/Tail, m_particleCount).
  - `GameLogic::hasUpdated()` = TRUE лише в кінці кроку (GameLogic::update), скидає preUpdate (canUpdateGameLogic).
    Паралельний режим: кадр іде під час кроку -> hasUpdated FALSE -> частинки не оновлювались і застигали (ефекти
    "висять", весь час межа 4501; 6B16A256). Виправлено: GameClient.cpp умова `|| ContraSXLogicThread::g_tickInFlight`
    (прапорець у GameEngine.cpp startTick/finishTick). Інших читачів hasUpdated немає.
  - Там же в 6B16A256 C_PARTUPD іноді 0.4-4.2 с - імовірно наслідок застиглих частинок на межі; перевірити після виправлення
    (`Contra_SX_Source\headless\hang_sampler.py par` - стеки потоків під час зависання).
- Звук: `CORE/GameEngine/Source/Common/Audio/GameAudio.cpp` `AudioManager::addAudioEvent` (handle, запит у список,
  обробка в update перед кроком), `removeAudioEvent` x2. Випадковість "logical audio" - GameLogicRandomValueUnchanged
  (`AudioEventRTS.cpp`, не зсуває зерно).
- Радар: `CORE/GameEngine/Source/Common/System/Radar.cpp` addObject/removeObject (однозв'язні списки за пріоритетом),
  createEvent (масив подій; tryUnderAttackEvent перевіряє наявні).
- Примари: `GMD/GameEngineDevice/Source/W3DDevice/GameLogic/W3DGhostObject.cpp` (add/remove; updateOrphanedObjects у GameClient::update).
- Підписи/шрифти: `CORE/GameEngineDevice/Source/W3DDevice/GameClient/W3DDisplayStringManager.cpp`,
  `CORE/GameEngine/Source/GameClient/DisplayStringManager.cpp`, `CORE/GameEngine/Source/GameClient/GUI/GameFont.cpp` (FontLibrary::getFont).
- Камера: W3DView (shake, setMaxHeightAboveGround; висота камери - п. 16 AGENTS, OptionsMenu.cpp).
- Лобі/меню: `GMD/GameEngine/Source/GameClient/GUI/GUICallbacks/Menus/` (LanGameOptionsMenu, SkirmishGameOptionsMenu,
  ScoreScreen, QuitMenu, OptionsMenu) - див. 60_наші_зміни_exe.md.
