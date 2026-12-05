#include "server/EarlyKingdomRoute.hpp"
#include <algorithm>
#include <cassert>

int main() {
    using namespace EarlyKingdomRoute;
    Order order{Cascade, Sand, Lake};
    int tests = 0;
    do {
        assert(valid(order));
        assert(next(order, Cap, home(Cascade)) == order.front());
        for (std::size_t i = 0; i < order.size(); ++i) {
            const auto from = order[i];
            const auto successor = i + 1 == order.size() ? Wooded : order[i + 1];
            if (from == Cascade) assert(next(order, from, home(Sand)) == successor);
            if (from == Sand) {
                assert(next(order, from, home(Lake)) == successor);
                assert(next(order, from, home(Wooded)) == successor);
            }
            if (from == Lake) assert(next(order, from, home(Wooded)) == successor);
            assert(next(order, from, "ShopStage") == -1);
            assert(next(order, from, "CloudWorldHomeStage") == -1);
        }
        assert(next(order, Wooded, "CloudWorldHomeStage") == -1);
        ++tests;
    } while (std::next_permutation(order.begin(), order.end()));
    assert(tests == 6);
    assert(next(Order{}, Cap, home(Cascade)) == -1);
    assert(!valid(Order{Cascade, Cascade, Lake}));
    assert(!valid(Order{Cascade, Sand, Wooded}));
    const ShortOrder shortRoute{{Lake, Metro, Cascade, Snow}, 4};
    assert(validShort(shortRoute));
    assert(nextShort(shortRoute, Cap, home(Cascade)) == Lake);
    assert(nextShort(shortRoute, Lake, home(Wooded)) == Metro);
    assert(nextShort(shortRoute, Metro, shortHome(Seaside)) == Cascade);
    assert(nextShort(shortRoute, Cascade, home(Sand)) == Snow);
    assert(nextShort(shortRoute, Snow, shortHome(Luncheon)) == Bowser);
    assert(nextShort(shortRoute, Bowser, shortHome(Moon)) == -1);
    assert(nextShort(shortRoute, Sand, home(Lake)) == -1);
    assert(nextShort(shortRoute, Metro, "ShopStage") == -1);
    assert(isSkippedShortHome(shortRoute, Metro, shortHome(Seaside)));
    assert(!isSkippedShortHome(shortRoute, Metro, shortHome(Cascade)));
    assert(!isSkippedShortHome(shortRoute, Metro, "ShopStage"));
    assert(!validShort(ShortOrder{{Sand, Sand}, 2}));
    assert(!validShort(ShortOrder{{Cloud}, 1}));
    assert(!validShort(ShortOrder{{Sand}, 10}));
    // Isolated OdysseyQA: Cascade is selected but should be visited second.
    const ShortOrder odysseyQA{{Snow, Cascade, Seaside, Metro}, 4};
    const char* capHome = "CapWorldHomeStage";
    const char* waterfall = home(Cascade);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, 0, waterfall, false) == Snow);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, 1, waterfall, false) == Snow);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, 2, waterfall, false) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, -1, waterfall, false) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, 1, waterfall, true) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Cap, "CapWorldTowerStage", 1, waterfall, false) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Cap, nullptr, 1, waterfall, false) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, 1, "ShopStage", false) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Cap, capHome, 1, shortHome(Snow), false) == -1);
    assert(capOpeningShortDeparture(odysseyQA, Wooded, capHome, 1, waterfall, false) == -1);
    assert(capOpeningShortDeparture(ShortOrder{}, Cap, capHome, 1, waterfall, false) == -1);
    assert(capOpeningShortDeparture(ShortOrder{{Cascade, Snow}, 2}, Cap, capHome, 1, waterfall, false) == -1);
    // Snow is the first QA kingdom, even though Cascade/Sand may have
    // vanilla unlocked flags. Progression must follow seed order instead.
    const auto bit = [](int world) { return std::uint32_t{1} << world; };
    const auto snowVisited = bit(Cap) | bit(Snow);
    const auto vanillaUnlocked = snowVisited | bit(Cascade) | bit(Sand) | bit(Seaside);
    ShortGlobeProgress snow{Snow, snowVisited, vanillaUnlocked, false};
    assert(shortGlobeChoice(ShortOrder{}, snow, Sand) == GlobeChoice::Native);
    assert(shortGlobeChoice(odysseyQA, snow, Cap) == GlobeChoice::Revisit);
    assert(allowsShortCapReturn(odysseyQA, Snow, Cap, true, true));
    assert(!allowsShortCapReturn(ShortOrder{}, Snow, Cap, true, true));
    assert(!allowsShortCapReturn(odysseyQA, Sand, Cap, true, true));
    assert(!allowsShortCapReturn(odysseyQA, Cap, Cap, true, true));
    assert(!allowsShortCapReturn(odysseyQA, Snow, Cascade, true, true));
    assert(!allowsShortCapReturn(odysseyQA, Snow, Cap, false, true));
    assert(!allowsShortCapReturn(odysseyQA, Snow, Cap, true, false));
    assert(shortGlobeChoice(odysseyQA, snow, Snow) == GlobeChoice::Current);
    assert(shortGlobeChoice(odysseyQA, snow, Cascade) == GlobeChoice::Blocked);
    assert(shortGlobeChoice(odysseyQA, snow, Seaside) == GlobeChoice::Blocked);
    assert(shortGlobeChoice(odysseyQA, snow, Sand) == GlobeChoice::Blocked);
    auto menu = shortGlobeMenu(odysseyQA, snow);
    assert(menu.count == 2 && menu.unlocked[0] == Cap && menu.unlocked[1] == Snow);
    assert(menu.next == -1);
    snow.canDepartCurrent = true;
    menu = shortGlobeMenu(odysseyQA, snow);
    assert(menu.count == 2 && menu.unlocked[0] == Cap && menu.unlocked[1] == Snow);
    assert(menu.next == Cascade);
    assert(shortGlobeChoice(odysseyQA, snow, Cascade) == GlobeChoice::Next);
    assert(shortGlobeChoice(odysseyQA, snow, Seaside) == GlobeChoice::Blocked);
    assert(shortGlobeChoice(odysseyQA, snow, Bowser) == GlobeChoice::Blocked);
    snow.unlocked &= ~bit(Cascade);
    assert(shortGlobeChoice(odysseyQA, snow, Cascade) == GlobeChoice::Next);
    ShortGlobeProgress backtracking{Snow, snowVisited | bit(Cascade), vanillaUnlocked, true};
    assert(shortGlobeChoice(odysseyQA, backtracking, Cascade) == GlobeChoice::Revisit);
    assert(shortGlobeChoice(odysseyQA, backtracking, Seaside) == GlobeChoice::Blocked);
    backtracking.visited |= bit(Metro);  // a later stale flag is not a path
    backtracking.unlocked |= bit(Metro);
    assert(shortGlobeChoice(odysseyQA, backtracking, Metro) == GlobeChoice::Blocked);
    assert(shortGlobeChoice(odysseyQA, {Metro, vanillaUnlocked, vanillaUnlocked, true}, Bowser)
           == GlobeChoice::Next);
    assert(shortGlobeChoice(odysseyQA, {Bowser, bit(Bowser), bit(Bowser), true}, Moon)
           == GlobeChoice::Next);
    assert(shortGlobeChoice(odysseyQA, {Sand, bit(Sand), bit(Sand), true}, Cascade)
           == GlobeChoice::Blocked);

    const ShortOrder routedRevisit{{Seaside, Snow, Cascade}, 3};
    const int rocket = 0, anotherRocket = 0, file = 0, anotherFile = 0;
    const char* sea = shortHome(Seaside);
    // Same native stage target as the automatic transition: the marker,
    // not the destination or the stage's isReturn flag, distinguishes it.
    assert(nextShort(routedRevisit, Snow, sea) == Cascade);
    ExplicitGlobeSelection confirmed{&rocket, &file, Snow, Seaside};
    assert(confirmed.consume(routedRevisit, &rocket, &file, Snow, Seaside, sea));
    assert(!confirmed.consume(routedRevisit, &rocket, &file, Snow, Seaside, sea));
    confirmed = {&rocket, &file, Snow, Seaside};
    assert(!confirmed.consume(routedRevisit, &anotherRocket, &file, Snow, Seaside, sea));
    confirmed = {&rocket, &file, Snow, Seaside};
    assert(!confirmed.consume(routedRevisit, &rocket, &anotherFile, Snow, Seaside, sea));
    confirmed = {&rocket, &file, Snow, Seaside};
    assert(!confirmed.consume(routedRevisit, &rocket, &file, Snow, Cascade, sea));
    confirmed = {&rocket, &file, Snow, Seaside};
    assert(!confirmed.consume(routedRevisit, &rocket, &file, Snow, Seaside, home(Cascade)));
    confirmed = {&rocket, &file, Snow, Seaside};
    assert(!confirmed.consume(routedRevisit, &rocket, &file, Cascade, Seaside, sea));
    confirmed = {&rocket, &file, Snow, Cascade};
    assert(confirmed.consume(routedRevisit, &rocket, &file, Snow, Cascade, home(Cascade)));
    confirmed = {&rocket, &file, Snow, Luncheon};
    assert(!confirmed.consume(routedRevisit, &rocket, &file, Snow, Luncheon, shortHome(Luncheon)));
    confirmed = {&rocket, &file, Snow, Seaside};
    assert(!confirmed.consume(ShortOrder{}, &rocket, &file, Snow, Seaside, sea));
    ExplicitGlobeSelection capRevisit{&odysseyQA, &snow, Snow, Cap};
    assert(capRevisit.consume(odysseyQA, &odysseyQA, &snow, Snow, Cap, "CapWorldHomeStage"));

    const std::uint8_t permitSuffix[]{PermitMarker, Snow, Cascade, Seaside, Metro};
    const auto permitRoute = decodeShortRoute(permitSuffix, sizeof(permitSuffix));
    assert(permitRoute.permits && permitRoute.ids[0] == Snow);
    assert(capOpeningShortDeparture(permitRoute, Cap, capHome, 1, waterfall, false) == Snow);
    assert(allowsShortCapReturn(permitRoute, Snow, Cap, false, false));
    ShortGlobeProgress permitProgress{Snow, snowVisited, vanillaUnlocked, true, bit(Snow)};
    assert(shortGlobeChoice(permitRoute, permitProgress, Cascade) == GlobeChoice::Blocked);
    permitProgress.permits |= bit(Metro) | bit(Sand);
    assert(shortGlobeChoice(permitRoute, permitProgress, Metro) == GlobeChoice::Revisit);
    assert(shortGlobeChoice(permitRoute, permitProgress, Sand) == GlobeChoice::Blocked);
    assert(shortGlobeChoice(permitRoute, permitProgress, Cap) == GlobeChoice::Revisit);
    auto permitMenu = shortGlobeMenu(permitRoute, permitProgress);
    assert(permitMenu.count == 3 && permitMenu.next == -1);
    assert(shortGlobeChoice(permitRoute, permitProgress, Bowser) == GlobeChoice::Blocked);
    permitProgress.permits |= bit(Bowser);
    assert(shortGlobeChoice(permitRoute, permitProgress, Bowser) == GlobeChoice::Revisit);
    assert(shortGlobeChoice(permitRoute, permitProgress, Moon) == GlobeChoice::Blocked);
    permitProgress.currentWorld = Bowser;
    permitProgress.canDepartCurrent = false;
    assert(shortGlobeChoice(permitRoute, permitProgress, Moon) == GlobeChoice::Blocked);
    permitProgress.canDepartCurrent = true;
    assert(shortGlobeChoice(permitRoute, permitProgress, Moon) == GlobeChoice::Next);
    const std::uint8_t duplicatePermit[]{PermitMarker, Snow, Snow};
    assert(!validShort(decodeShortRoute(duplicatePermit, sizeof(duplicatePermit))));
}
