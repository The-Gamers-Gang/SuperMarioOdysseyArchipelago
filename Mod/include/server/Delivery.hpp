#pragma once

#include <array>
#include <cstdint>

namespace Delivery {
// Native check IDs, not AP location addresses. Keep this save layout stable.
// 0..1167 moon, 1168..1169 special, then six 64-entry native item groups.
struct Journal {
    std::array<std::uint64_t, 25> words{};
    int cursor = -1;

    static int key(int id, int type) {
        if (type == -1) {
            if (id == 2499 || id == 2500) return 1168 + id - 2499;
            return id > 0 && id < 1168 ? id : -1;
        }
        if (type < 0 || type > 5 || type == 4 || id < 0 || id >= 64) return -1;
        return 1170 + 64 * type + id;
    }
    static bool decode(int bit, int& id, int& type) {
        if (bit < 1170) {
            type = -1;
            id = bit < 1168 ? bit : 2499 + bit - 1168;
        } else {
            type = (bit - 1170) / 64;
            id = (bit - 1170) % 64;
        }
        return bit >= 0 && key(id, type) == bit;
    }
    bool record(int id, int type, bool value) {
        const auto bit = key(id, type);
        if (bit < 0) return false;
        auto& word = words[bit / 64];
        const auto mask = std::uint64_t{1} << (bit % 64);
        if (bool(word & mask) == value) return false;
        word ^= mask;
        return true;
    }
    bool has(int bit) const {
        return bit >= 0 && bit < int(words.size() * 64)
            && (words[bit / 64] & (std::uint64_t{1} << (bit % 64)));
    }
};

template <typename Transfer>
bool transferAll(int bytes, Transfer transfer) {
    int offset = 0;
    while (offset < bytes) {
        int count = transfer(offset, bytes - offset);
        if (count <= 0 || count > bytes - offset) return false;
        offset += count;
    }
    return true;
}
}
