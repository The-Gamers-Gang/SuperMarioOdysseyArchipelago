_ZN14PlayerFunction20initMarioModelCommonEPN2al9LiveActorERKNS0_13ActorInitInfoEPKcS7_ibPNS0_11AudioKeeperEbb = 0x444028 - 0x2C63000;
_ZN14PlayerFunction14initMarioAudioEPN2al9LiveActorERKNS0_13ActorInitInfoEPNS0_8ResourceEbPNS0_11AudioKeeperE = 0x445A24 - 0x2C63000;
_ZN14PlayerFunction17initMarioSubModelEPN2al9LiveActorERKNS0_13ActorInitInfoEbbbb = 0x448B8C - 0x2C63000;
_ZN14PlayerFunction24initMarioHeadCostumeInfoEPN2al9LiveActorERKNS0_13ActorInitInfoEPKcS7_S7_S7_bbbbb = 0x445128 - 0x2C63000;
_ZN14PlayerFunction19initMarioDepthModelEPN2al9LiveActorEbb = 0x445DF4 - 0x2C63000;

gameDrawTable = 0x1DDFB38 - 0x2C63000;
gameUpdateTable = 0x1DDFAD8 - 0x2C63000;
/* Fast Story: stock demo input/layout methods; the optional IPS only changes
   the three reviewed call sites in the cinematic DemoScene skip state. */
_ZN2rs24isTriggerAppearSkipGuideEPKN2al18IUseSceneObjHolderE = 0x576F5C - 0x2C63000;
_ZN2rs19isTriggerDemoCancelEPKN2al18IUseSceneObjHolderE = 0x551A9C - 0x2C63000;
_ZN2rs17isTriggerUiDecideEPKN2al18IUseSceneObjHolderE = 0x575BA8 - 0x2C63000;
_ZN2al13WindowConfirm5tryUpEv = 0x99B870 - 0x2C63000;

PROVIDE(_ZN16GameDataFunction16isAlreadyGoWorldE22GameDataHolderAccessori = 0x527F14 - 0x2C63000);
_ZN2rs20getDemoSkipRequesterEPKN2al5SceneE = 0x551680 - 0x2C63000;
HIDDEN(fastStoryMeetCappySkipThunk = 0x3A9150 - 0x2C63000);
/* Fast Story dialogue-only native helpers, game 1.0.0. */
HIDDEN(fastDialogueAtStep = 0x959C24 - 0x2C63000);
HIDDEN(fastDialogueChoiceIsActive = 0x1E0F10 - 0x2C63000);
HIDDEN(fastDialogueTextIsFinished = 0x8B12B8 - 0x2C63000);
HIDDEN(fastDialogueIconIsWaiting = 0x1EA7F0 - 0x2C63000);
HIDDEN(fastDialogueIconIsDecided = 0x1EA7E4 - 0x2C63000);
HIDDEN(fastDialogueSetNerve = 0x959AF4 - 0x2C63000);
HIDDEN(fastDialogueIconDecideNerve = 0x1CC60A8 - 0x2C63000);

/* Stock 1.0.0 world-map decision and synchronous rocket warp. */
HIDDEN(nativeGlobeDecide = 0x312234 - 0x2C63000);
HIDDEN(nativeGlobeDemoWarp = 0x527B10 - 0x2C63000);

/* Stock 1.0.0 stage transition and moon quota helpers. */
HIDDEN(nativeResetLocationName = 0x52F738 - 0x2C63000);
HIDDEN(nativeFindUnlockShineNum = 0x5304BC - 0x2C63000);
HIDDEN(nativeFindCurrentUnlockShineNum = 0x5262D4 - 0x2C63000);
HIDDEN(nativeIsWorldUnlocked = 0x51C768 - 0x2C63000);
