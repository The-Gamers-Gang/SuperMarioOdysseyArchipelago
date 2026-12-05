#pragma once
#include <array>
#include <cstdint>
#include <cstring>

// World IDs from the moon quota packet. This logic has no Switch dependencies.
namespace EarlyKingdomRoute {
using Order = std::array<std::uint8_t, 3>;
constexpr int Cap = 0, Cascade = 1, Sand = 2, Wooded = 3, Lake = 4;
inline bool valid(const Order& order) {
    unsigned mask = 0;
    for (const auto id : order) {
        if (id != Cascade && id != Sand && id != Lake) return false;
        mask |= 1u << id;
    }
    return mask == ((1u << Cascade) | (1u << Sand) | (1u << Lake));
}
inline const char* home(int id) {
    switch (id) {
        case Cascade: return "WaterfallWorldHomeStage";
        case Sand: return "SandWorldHomeStage";
        case Lake: return "LakeWorldHomeStage";
        case Wooded: return "ForestWorldHomeStage";
        default: return nullptr;
    }
}
inline bool is(const char* actual, const char* expected) {
    return actual && expected && std::strcmp(actual, expected) == 0;
}
inline int next(const Order& order, int from, const char* nativeTarget) {
    if (!valid(order)) return -1;
    if (from == Cap && is(nativeTarget, home(Cascade))) return order[0];
    if (!( (from == Cascade && is(nativeTarget, home(Sand))) ||
           (from == Sand && (is(nativeTarget, home(Lake)) || is(nativeTarget, home(Wooded)))) ||
           (from == Lake && is(nativeTarget, home(Wooded))) ))
        return -1;
    for (std::size_t i = 0; i < order.size(); ++i)
        if (order[i] == from)
            return i + 1 < order.size() ? order[i + 1] : Wooded;
    return -1;
}
// Distinct wire marker separates shortened routes from the legacy 3-byte suffix.
constexpr std::uint8_t ShortMarker = 255;
constexpr std::uint8_t PermitMarker = 254;
struct ShortOrder {
    std::array<std::uint8_t, 9> ids{};
    std::size_t count = 0;
    bool permits = false;
};
constexpr int Cloud = 5, Lost = 6, Metro = 7, Seaside = 8, Snow = 9,
              Luncheon = 10, Ruined = 11, Bowser = 12, Moon = 13;
inline bool shortCandidate(int id) {
    return id >= Cascade && id <= Luncheon && id != Cloud;
}
inline bool validShort(const ShortOrder& order) {
    if (!order.count || order.count > order.ids.size()) return false;
    unsigned mask = 0;
    for (std::size_t i = 0; i < order.count; ++i) {
        const auto id = order.ids[i];
        if (!shortCandidate(id) || (mask & (1u << id))) return false;
        mask |= 1u << id;
    }
    return true;
}

inline ShortOrder decodeShortRoute(const std::uint8_t* suffix, int size) {
    ShortOrder route{};
    if (size < 2 || size > static_cast<int>(route.ids.size() + 1)
            || (suffix[0] != ShortMarker && suffix[0] != PermitMarker))
        return {};
    route.count = size - 1;
    route.permits = suffix[0] == PermitMarker;
    for (std::size_t i = 0; i < route.count; ++i) route.ids[i] = suffix[i + 1];
    return validShort(route) ? route : ShortOrder{};
}
inline const char* shortHome(int id) {
    switch (id) {
        case Cap: return "CapWorldHomeStage";
        case Cloud: return "CloudWorldHomeStage";
        case Lost: return "ClashWorldHomeStage";
        case Metro: return "CityWorldHomeStage";
        case Seaside: return "SeaWorldHomeStage";
        case Snow: return "SnowWorldHomeStage";
        case Luncheon: return "LavaWorldHomeStage";
        case Ruined: return "BossRaidWorldHomeStage";
        case Bowser: return "SkyWorldHomeStage";
        case Moon: return "MoonWorldHomeStage";
        default: return home(id);
    }
}
inline bool isSkippedShortHome(const ShortOrder& order, int current, const char* stage) {
    if (!validShort(order)) return false;
    for (int id = Cascade; id <= Ruined; ++id) {
        if (id != current && is(stage, shortHome(id))) {
            for (std::size_t i = 0; i < order.count; ++i)
                if (order.ids[i] == id) return false;
            return true;
        }
    }
    return false;
}
inline bool isNativeShortDeparture(int from, const char* stage) {
    auto to = [stage](int id) { return is(stage, shortHome(id)); };
    switch (from) {
        case Cap: return to(Cascade);
        case Cascade: return to(Sand);
        case Sand: return to(Lake) || to(Wooded);
        case Lake: return to(Wooded) || to(Cloud);
        case Wooded: return to(Lake) || to(Cloud) || to(Lost);
        case Lost: return to(Metro);
        case Metro: return to(Seaside) || to(Snow);
        case Seaside: return to(Snow) || to(Luncheon);
        case Snow: return to(Seaside) || to(Luncheon);
        case Luncheon: return to(Ruined) || to(Bowser);
        default: return false;
    }
}
inline int nextShort(const ShortOrder& route, int from, const char* nativeTarget) {
    if (!validShort(route) || !isNativeShortDeparture(from, nativeTarget)) return -1;
    if (from == Cap) return route.ids[0];
    for (std::size_t i = 0; i < route.count; ++i)
        if (route.ids[i] == from) return i + 1 < route.count ? route.ids[i + 1] : Bowser;
    return -1;
}
// The generic stage-change hook is shared by doors and revisits. Only the
// opening Cap home -> Cascade home transition can be routed through it.
inline int capOpeningShortDeparture(const ShortOrder& route, int sourceWorld,
                                    const char* sourceStage, int sourceScenario,
                                    const char* targetStage, bool isReturn) {
    if (sourceWorld != Cap || !is(sourceStage, "CapWorldHomeStage")
            || (sourceScenario != 0 && sourceScenario != 1) || isReturn)
        return -1;
    const int destination = nextShort(route, sourceWorld, targetStage);
    // Cascade-first routes should retain the native wire arrival metadata.
    return destination == Cascade ? -1 : destination;
}
// AP route positions include the two fixed bookends and the Moon goal.
inline int shortRoutePosition(const ShortOrder& route, int world) {
    if (!validShort(route)) return -1;
    if (world == Cap) return 0;
    for (std::size_t i = 0; i < route.count; ++i)
        if (route.ids[i] == world) return static_cast<int>(i) + 1;
    if (world == Bowser) return static_cast<int>(route.count) + 1;
    if (world == Moon) return static_cast<int>(route.count) + 2;
    return -1;
}

inline int shortRouteWorldAt(const ShortOrder& route, int position) {
    if (position == 0) return Cap;
    if (position > 0 && position <= static_cast<int>(route.count))
        return route.ids[position - 1];
    if (position == static_cast<int>(route.count) + 1) return Bowser;
    if (position == static_cast<int>(route.count) + 2) return Moon;
    return -1;
}

enum class GlobeChoice { Native, Blocked, Current, Revisit, Next };

struct ShortGlobeProgress {
    int currentWorld;
    std::uint32_t visited;
    std::uint32_t unlocked;
    bool canDepartCurrent;  // Native story/ship and the AP quota have both passed.
    std::uint32_t permits = 0;
};

inline bool hasWorld(std::uint32_t mask, int world) {
    return world >= 0 && world < 32 && (mask & (std::uint32_t{1} << world));
}

// Native unlock flags alone are not sufficient: the game can unlock a
// vanilla world outside the AP path. Always use the slot's route order.
inline GlobeChoice shortGlobeChoice(const ShortOrder& route, const ShortGlobeProgress& progress,
                                   int destination) {
    if (!validShort(route)) return GlobeChoice::Native;
    const int current = shortRoutePosition(route, progress.currentWorld);
    const int target = shortRoutePosition(route, destination);
    if (target < 0 || current < 0) return GlobeChoice::Blocked;
    if (target == current) return GlobeChoice::Current;

    if (route.permits) {
        if (destination == Cap) return GlobeChoice::Revisit;
        if (destination == Moon) {
            if (hasWorld(progress.visited & progress.unlocked, Moon)) return GlobeChoice::Revisit;
            return progress.currentWorld == Bowser && progress.canDepartCurrent
                ? GlobeChoice::Next : GlobeChoice::Blocked;
        }
        return hasWorld(progress.permits, destination) ? GlobeChoice::Revisit : GlobeChoice::Blocked;
    }

    int frontier = current;
    const auto available = progress.visited & progress.unlocked;
    // Revisit saves can still visit any contiguous part of the path already
    // reached; moving backwards must not undo AP progress.
    while (hasWorld(available, shortRouteWorldAt(route, frontier + 1)))
        ++frontier;
    if (target <= frontier && hasWorld(available, destination))
        return GlobeChoice::Revisit;
    if (target == frontier + 1 && current == frontier && progress.canDepartCurrent)
        return GlobeChoice::Next;
    return GlobeChoice::Blocked;
}
// The vanilla confirm screen gates Cap behind a Sand visit. Short routes may
// omit Sand entirely, but must still prove Cap was reached and unlocked.
inline bool allowsShortCapReturn(const ShortOrder& route, int current, int selected,
                                  bool capVisited, bool capUnlocked) {
    return selected == Cap && shortRoutePosition(route, current) > 0 &&
           (route.permits || (capVisited && capUnlocked));
}

struct ShortGlobeMenu {
    std::array<int, 12> unlocked{};
    int count = 0;
    int next = -1;
};

inline ShortGlobeMenu shortGlobeMenu(const ShortOrder& route, const ShortGlobeProgress& progress) {
    ShortGlobeMenu menu{};
    if (!validShort(route)) return menu;
    for (int position = 0; position <= static_cast<int>(route.count) + 2; ++position) {
        const int world = shortRouteWorldAt(route, position);
        switch (shortGlobeChoice(route, progress, world)) {
            case GlobeChoice::Current:
            case GlobeChoice::Revisit:
                menu.unlocked[menu.count++] = world;
                break;
            case GlobeChoice::Next:
                menu.next = world;
                break;
            default:
                break;
        }
    }
    return menu;
}
// One-shot evidence from the actual globe decision, not the vanilla stage
// metadata. An automatic warp to the same native stage must still reroute.
struct ExplicitGlobeSelection {
    const void* rocket = nullptr;
    const void* file = nullptr;
    int source = -1;
    int destination = -1;

    bool consume(const ShortOrder& route, const void* activeRocket, const void* activeFile,
                 int current, int selected, const char* nativeTarget) {
        const bool match = rocket && file && rocket == activeRocket && file == activeFile
            && source == current && destination == selected && source != destination
            && shortRoutePosition(route, source) >= 0
            && shortRoutePosition(route, destination) >= 0
            && is(nativeTarget, shortHome(destination));
        *this = {};
        return match;
    }
};
} // namespace EarlyKingdomRoute
