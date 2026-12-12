#include <cassert>
#include <cstring>
#include "server/Delivery.hpp"

int main() {
    Delivery::Journal save;
    assert(save.cursor == -1);
    for (int i = 1; i <= 1167; ++i) assert(save.record(i, -1, true));
    assert(!save.record(0, -1, true));
    assert(!save.record(1168, -1, true));
    assert(!save.record(1167, -1, true));
    for (int i : {2499, 2500}) assert(save.record(i, -1, true));
    for (int type : {0, 1, 2, 3, 5})
        for (int i = 0; i < 64; ++i) assert(save.record(i, type, true));
    save.cursor = 714;
    auto loaded = save;
    assert(loaded.cursor == 714);
    for (int key = 0; key < int(loaded.words.size() * 64); ++key) {
        if (!loaded.has(key)) continue;
        int id = -1, type = -1;
        assert(Delivery::Journal::decode(key, id, type));
        assert(loaded.record(id, type, false));
        assert(!loaded.has(key) && save.has(key));
    }
    for (auto word : loaded.words) assert(!word);
    const char source[] = "one header and a payload";
    char received[sizeof(source)]{};
    assert(Delivery::transferAll(sizeof(source), [&](int offset, int left) {
        int chunk = left > 3 ? 3 : left;
        memcpy(received + offset, source + offset, chunk);
        return chunk;
    }));
    assert(!memcmp(source, received, sizeof(source)));
    assert(!Delivery::transferAll(20, [](int n, int) { return n ? 0 : 4; }));
    assert(!Delivery::transferAll(20, [](int, int) { return -1; }));
}
