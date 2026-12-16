#include "al/scene/Scene.h"
#include "game/GameData/GameDataFunction.h"
#include "game/GameData/GameDataHolderAccessor.h"
#include "logger.hpp"
#include "server/Client.hpp"
#include "server/ShortGlobeTravel.hpp"

namespace {
enum class GlobeQuery { UnlockedCount, UnlockedId, NextCount, NextId };

EarlyKingdomRoute::ShortGlobeProgress globeProgress(
        GameDataHolderAccessor accessor, const EarlyKingdomRoute::ShortOrder& route) {
    using namespace EarlyKingdomRoute;
    const auto* file = accessor.mData->mGameDataFile;
    ShortGlobeProgress progress{file->mCurWorldID, 0, 0,
        GameDataFunction::isUnlockedNextWorld(accessor), Client::getKingdomPermitMask()};
    for (int pos = 0; pos <= static_cast<int>(route.count) + 2; ++pos) {
        const int world = shortRouteWorldAt(route, pos);
        const std::uint32_t bit = std::uint32_t{1} << world;
        if (file->isAlreadyGoWorld(world)) progress.visited |= bit;
        if (GameDataFunction::isUnlockedWorld(accessor, world)) progress.unlocked |= bit;
    }
    return progress;
}

template <GlobeQuery query>
int globeFrom(const al::Scene* scene, int index = 0) {
    using namespace EarlyKingdomRoute;
    const auto route = Client::getShortKingdomRoute();
    if (validShort(route)) {
        const GameDataHolderAccessor accessor(scene);
        if (accessor.mData && accessor.mData->mGameDataFile) {
            const auto* file = accessor.mData->mGameDataFile;
            const int current = file->mCurWorldID;
            if (shortRoutePosition(route, current) >= 0) {
                const auto progress = globeProgress(accessor, route);
                const auto menu = shortGlobeMenu(route, progress);
                if constexpr (query == GlobeQuery::UnlockedCount) {
                    Logger::log("Short globe: world=%d visited=%x unlocked=%x paid=%d count=%d next=%d\n",
                                current, progress.visited, progress.unlocked,
                                progress.canDepartCurrent, menu.count, menu.next);
                    return menu.count;
                }
                if constexpr (query == GlobeQuery::UnlockedId)
                    return index >= 0 && index < menu.count ? menu.unlocked[index] : current;
                if constexpr (query == GlobeQuery::NextCount) return menu.next >= 0 ? 1 : 0;
                if constexpr (query == GlobeQuery::NextId)
                    return index == 0 && menu.next >= 0 ? menu.next : current;
            }
        }
    }
    // The original functions are untouched. Calls outside the globe and
    // non-short routes retain the original enumeration and conditions.
    if constexpr (query == GlobeQuery::UnlockedCount) return GameDataFunction::getUnlockWorldNumForWorldMap(scene);
    if constexpr (query == GlobeQuery::UnlockedId) return GameDataFunction::getUnlockWorldIdForWorldMap(scene, index);
    if constexpr (query == GlobeQuery::NextCount) return GameDataFunction::calcNextLockedWorldNumForWorldMap(scene);
    if constexpr (query == GlobeQuery::NextId) return GameDataFunction::calcNextLockedWorldIdForWorldMap(scene, index);
}
} // namespace

int shortGlobeUnlockedScene(const al::Scene* scene, int index) {
    return globeFrom<GlobeQuery::UnlockedId>(scene, index);
}
int shortGlobeUnlockedCountScene(const al::Scene* scene) {
    return globeFrom<GlobeQuery::UnlockedCount>(scene);
}
int shortGlobeNextScene(const al::Scene* scene, int index) {
    return globeFrom<GlobeQuery::NextId>(scene, index);
}
int shortGlobeNextCountScene(const al::Scene* scene) {
    return globeFrom<GlobeQuery::NextCount>(scene);
}

extern "C" bool shortGlobeCapGate(GameDataHolderAccessor accessor, int sand, int selected) {
    if (GameDataFunction::isAlreadyGoWorld(accessor, sand))
        return true;
    using namespace EarlyKingdomRoute;
    if (selected != Cap || !accessor.mData || !accessor.mData->mGameDataFile)
        return false;
    const auto* file = accessor.mData->mGameDataFile;
    return allowsShortCapReturn(Client::getShortKingdomRoute(), file->mCurWorldID,
                                selected, file->isAlreadyGoWorld(Cap),
                                GameDataFunction::isUnlockedWorld(accessor, Cap));
}

// This single travel-confirm callsite has already stored the selected world
// at [x19+0xfc]. Return to the original code with all other checks intact.
#if defined(__aarch64__)
asm(R"(
    .pushsection .text.ShortGlobeCapGate, "ax"
    .balign 4
    .global _Z20shortGlobeCapGateAbiv
    .type _Z20shortGlobeCapGateAbiv, %function
_Z20shortGlobeCapGateAbiv:
    ldr w2, [x19, #0xfc]
    b shortGlobeCapGate
    .size _Z20shortGlobeCapGateAbiv, .-_Z20shortGlobeCapGateAbiv
    .popsection
)");
#endif

using namespace EarlyKingdomRoute;
namespace {
ExplicitGlobeSelection pendingSelection;
ExplicitGlobeSelection activeSelection;
}

void clearPendingShortGlobeSelection() {
    pendingSelection = {};
}

int explicitShortGlobeDestination(const GameDataFile* file, const char* nativeTarget) {
    if (file && activeSelection.file == file && activeSelection.rocket
        && file->mCurWorldID == activeSelection.source
        && is(nativeTarget, shortHome(activeSelection.destination)))
        return activeSelection.destination;
    return -1;
}

// Game 1.0.0 original native methods, linked by independently verified offsets.
extern "C" void nativeGlobeDecide(al::LiveActor* rocket, int selected);
extern "C" bool nativeGlobeDemoWarp(GameDataHolderWriter writer, const char* stage);

void shortGlobeRecordDecision(al::LiveActor* rocket, int selected) {
    clearPendingShortGlobeSelection();
    const auto route = Client::getShortKingdomRoute();
    if (rocket && validShort(route)) {
        const GameDataHolderAccessor accessor(rocket);
        if (accessor.mData && accessor.mData->mGameDataFile) {
            const auto* file = accessor.mData->mGameDataFile;
            const int current = file->mCurWorldID;
            const int from = shortRoutePosition(route, current);
            const int to = shortRoutePosition(route, selected);
            bool allowed = false;
            if (route.permits) {
                const auto choice = shortGlobeChoice(route, globeProgress(accessor, route), selected);
                allowed = choice == GlobeChoice::Next || choice == GlobeChoice::Revisit;
            } else {
                // The linear globe has already applied the AP quota for first visits.
                allowed = from >= 0 && to >= 0 && from != to
                    && (to == from + 1 || (file->isAlreadyGoWorld(selected)
                        && GameDataFunction::isUnlockedWorld(accessor, selected)));
            }
            if (allowed) {
                pendingSelection = {rocket, file, current, selected};
                Logger::log("Short globe decision: %d -> %d\n", current, selected);
            }
        }
    }
    nativeGlobeDecide(rocket, selected);
}

extern "C" bool shortGlobeWarp(GameDataHolderWriter writer, const char* stage,
                               const al::LiveActor* rocket, int selected) {
    const auto* file = writer.mData ? writer.mData->mGameDataFile : nullptr;
    const int current = file ? file->mCurWorldID : -1;
    const bool explicitWarp = pendingSelection.consume(Client::getShortKingdomRoute(),
        rocket, file, current, selected, stage);
    GameDataHolderAccessor accessor;
    accessor.mData = writer.mData;
    prepareShortGlobeWarp<GameDataFunction>(explicitWarp, accessor);
    const auto previous = activeSelection;
    activeSelection = explicitWarp ? ExplicitGlobeSelection{rocket, file, current, selected}
                                   : ExplicitGlobeSelection{};
    // The native function reaches onDepartureStageChange synchronously.
    const bool result = nativeGlobeDemoWarp(writer, stage);
    activeSelection = previous;
    return result;
}

#if defined(__aarch64__)
asm(R"(
    .pushsection .text.ShortGlobeWarp, "ax"
    .balign 4
    .global _Z17shortGlobeWarpAbiv
    .type _Z17shortGlobeWarpAbiv, %function
_Z17shortGlobeWarpAbiv:
    mov x2, x19
    ldr w3, [x19, #0x138]
    b shortGlobeWarp
    .size _Z17shortGlobeWarpAbiv, .-_Z17shortGlobeWarpAbiv
    .popsection
)");
#endif
