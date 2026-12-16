#pragma once

class GameDataFile;

// Scoped to the synchronous native warp for a consumed globe decision.
int explicitShortGlobeDestination(const GameDataFile*, const char* nativeTarget);
void clearPendingShortGlobeSelection();

// WorldMap::kill can arm an encounter after the player confirms the globe.
// The native demo then substitutes Ruined or Cloud before our departure hook
// sees the target. Neither stop exists on a short route. Use the stock repair
// for that encounter only, including when a previous attempt left it pending.
template <class GameData, class Accessor>
void prepareShortGlobeWarp(bool confirmed, Accessor accessor) {
    if (!confirmed) return;
    if (GameData::isBossAttackedHome(accessor))
        GameData::repairHomeByCrashedBoss(accessor);
    else if (GameData::isFindKoopa(accessor))
        GameData::repairHome(accessor);
}
