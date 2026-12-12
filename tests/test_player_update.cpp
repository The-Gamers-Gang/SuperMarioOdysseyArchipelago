#include <cassert>
#include "server/PlayerUpdate.hpp"

struct Player { int* mPlayerAnimator; int* mHackKeeper; };
struct Queue {
    bool accept;
    bool queuePacket(int* value) { delete value; return accept; }
};
struct Table {
    int values[2]{1,2};
    int size() const { return 2; }
    const int& operator[](int i) const { return values[i]; }
};

int main() {
    using namespace PlayerUpdate;
    int keeper;
    Player race{nullptr, nullptr}, pending{&keeper, nullptr}, mario{&keeper, &keeper};
    assert(!marioReady<Player>(nullptr, false));
    assert(!marioReady(&race, true));
    assert(!marioReady(&pending, false));
    assert(marioReady(&mario, false));
    assert(death(false, false, true, false) == Death::Wait);
    assert(death(true, false, true, false) == Death::Apply);
    assert(death(true, true, false, true) == Death::Wait);
    assert(death(true, false, false, true) == Death::Reset);
    assert(death(true, true, false, false) == Death::Send);
    Table t;
    assert(!lookup(t, -1) && !lookup(t, 254) && !lookup(t, 255));
    assert(*lookup(t, 1) == 2);
    for (int i = 0; i < 2; ++i) {
        Queue q{bool(i)};
        int copy = -1;
        assert(enqueueSnapshot(new int(i), copy, &q) == q.accept);
        assert(copy == i);
    }
}
