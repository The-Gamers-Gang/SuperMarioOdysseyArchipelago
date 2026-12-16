#include <cassert>
#include "server/EarlyKingdomRoute.hpp"
#include "server/ShortGlobeTravel.hpp"

using namespace EarlyKingdomRoute;

// Match the stock 1.0.0 ship predicates and forward-only repair transitions.
struct Ship {
    enum Status { Launched = 2, FoundKoopa, Crashed, Repaired, Attacked, RepairedAfterAttack };
    Status status;
    static bool isBossAttackedHome(Ship* ship) { return ship->status == Attacked; }
    static bool isFindKoopa(Ship* ship) { return ship->status == FoundKoopa; }
    static void repairHome(Ship* ship) {
        if (ship->status < Repaired) ship->status = Repaired;
    }
    static void repairHomeByCrashedBoss(Ship* ship) {
        if (ship->status < RepairedAfterAttack) ship->status = RepairedAfterAttack;
    }
    int demoTarget(int chosen) const {
        if (status == Attacked) return Ruined;
        if (status == FoundKoopa) return Cloud;
        return chosen;
    }
};

int main() {
    int rocket, file;
    for (auto marker : {PermitMarker, ShortMarker}) {
        const std::uint8_t suffix[]{marker, Lost, Metro};
        const auto route = decodeShortRoute(suffix, sizeof(suffix));
        for (int destination : {Bowser, Metro}) {
            const int source = route.permits || destination == Metro ? Lost : Metro;
            const int detour = destination == Bowser ? Ruined : Cloud;
            const auto pending = destination == Bowser ? Ship::Attacked : Ship::FoundKoopa;
            Ship ship{pending};
            assert(ship.demoTarget(destination) == detour);
            assert(isSkippedShortHome(route, source, shortHome(detour)));

            ExplicitGlobeSelection pick{&rocket, &file, source, destination};
            const bool confirmed = pick.consume(route, &rocket, &file, source, destination,
                                                shortHome(destination));
            assert(confirmed);
            prepareShortGlobeWarp<Ship>(confirmed, &ship);
            assert(ship.demoTarget(destination) == destination);
            assert(ship.status == (destination == Bowser ? Ship::RepairedAfterAttack : Ship::Repaired));

            // No decision, a replay, or a different stage must leave the story intact.
            ship.status = pending;
            prepareShortGlobeWarp<Ship>(pick.consume(route, &rocket, &file, source, destination,
                                                    shortHome(destination)), &ship);
            assert(ship.status == pending);
            pick = {&rocket, &file, source, destination};
            prepareShortGlobeWarp<Ship>(pick.consume(route, &rocket, &file, source, destination,
                                                    shortHome(detour)), &ship);
            assert(ship.status == pending);
        }
    }
    // A real crash in Lost and normal ship states must retain their own rules.
    for (auto status : {Ship::Launched, Ship::Crashed, Ship::Repaired, Ship::RepairedAfterAttack}) {
        Ship ship{status};
        prepareShortGlobeWarp<Ship>(true, &ship);
        assert(ship.status == status);
    }
    prepareShortGlobeWarp<Ship>(false, static_cast<Ship*>(nullptr));
}
