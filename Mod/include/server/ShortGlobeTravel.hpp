#pragma once

class GameDataFile;

// Scoped to the synchronous native warp for a consumed globe decision.
int explicitShortGlobeDestination(const GameDataFile*, const char* nativeTarget);
void clearPendingShortGlobeSelection();
