#include <cassert>
#include <climits>
#include "game/GameData/ShineLookup.hpp"

struct Hint { int uid; };
struct File { Hint* mShineHintList; };
struct Holder { File* mGameDataFile; };

int main() {
    using ShineLookup::byIndex;
    Holder holder{};
    File file{};
    assert(!byIndex<Holder>(nullptr, 0));
    assert(!byIndex(&holder, 0));
    holder.mGameDataFile = &file;
    assert(!byIndex(&holder, 0));

    Hint slots[1024]{};
    file.mShineHintList = slots;
    slots[1023].uid = 1096;
    assert(!byIndex(&holder, INT_MIN));
    assert(!byIndex(&holder, -1));
    assert(!byIndex(&holder, 1024));
    assert(!byIndex(&holder, INT_MAX));
    for (int i = 0; i < 1024; ++i)
        assert(byIndex(&holder, i) == &slots[i]);
    // Hint art can have UID zero. Some valid UIDs exceed the slot count.
    assert(byIndex(&holder, 0)->uid == 0);
    assert(byIndex(&holder, 1023)->uid == 1096);
}
