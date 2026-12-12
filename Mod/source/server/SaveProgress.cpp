#include "server/SaveProgress.hpp"

#include <array>
#include <atomic>
#include <cstdio>

#include "al/byaml/ByamlIter.h"
#include "al/byaml/writer/ByamlWriter.h"
#include "game/GameData/GameDataHolder.h"
#include "nn.h"

namespace SaveProgress {
namespace {
struct FileProgress {
    const GameDataFile* owner = nullptr;
    std::array<int, 17> scenarios{};
    std::uint64_t room = 0;
    std::uint64_t pendingVictory = 0;
    Delivery::Journal delivery;
    unsigned revision = 0;
};

std::array<FileProgress, 5> saves;
std::atomic_flag savesLock = ATOMIC_FLAG_INIT;

struct SaveLock {
    SaveLock() {
        while (savesLock.test_and_set(std::memory_order_acquire))
            nn::os::YieldThread();
    }
    ~SaveLock() { savesLock.clear(std::memory_order_release); }
};

// The native holder owns five distinct GameDataFile objects.
FileProgress* progressFor(const GameDataFile* file) {
    const auto* holder = file ? file->mGameDataHolder : nullptr;
    if (!holder || !holder->mDataFileArr)
        return nullptr;
    for (std::size_t i = 0; i < saves.size(); ++i) {
        if (holder->mDataFileArr[i] != file)
            continue;
        auto& save = saves[i];
        if (save.owner != file) {
            save = {};
            save.owner = file;
        }
        return &save;
    }
    return nullptr;
}

void scenarioKey(char (&key)[18], int world) {
    std::snprintf(key, sizeof(key), "World%dScenario", world);
}
}

void reset(const GameDataFile* file) {
    const SaveLock lock;
    if (auto* save = progressFor(file)) {
        const auto revision = save->revision + 1;
        *save = {};
        save->owner = file;
        save->revision = revision;
    }
}

int scenario(const GameDataFile* file, int world) {
    if (!file || world < 0 || world >= 17)
        return 1;
    {
        const SaveLock lock;
        const auto* save = progressFor(file);
        if (save && save->scenarios[world] > 0)
            return save->scenarios[world];
    }
    const int native = file->getScenarioNo(world);
    return native > 0 ? native : 1;
}

void setScenario(const GameDataFile* file, int world, int value) {
    if (world < 0 || world >= 17 || value <= 0)
        return;
    const SaveLock lock;
    if (auto* save = progressFor(file))
        save->scenarios[world] = value;
}

void load(const GameDataFile* file, const al::ByamlIter& data) {
    FileProgress loaded;
    loaded.owner = file;
    for (std::size_t world = 0; world < loaded.scenarios.size(); ++world) {
        char key[18];
        scenarioKey(key, static_cast<int>(world));
        data.tryGetIntByKey(&loaded.scenarios[world], key);
    }
    data.tryGetUInt64ByKey(&loaded.room, "SMOAPRoom");
    data.tryGetUInt64ByKey(&loaded.pendingVictory, "SMOAPPendingVictory");
    data.tryGetIntByKey(&loaded.delivery.cursor, "SMOAPItemCursor");
    for (unsigned i = 0; i < loaded.delivery.words.size(); ++i) {
        char key[24];
        std::snprintf(key, sizeof(key), "SMOAPPending%u", i);
        data.tryGetUInt64ByKey(&loaded.delivery.words[i], key);
    }
    const SaveLock lock;
    if (auto* save = progressFor(file)) {
        loaded.revision = save->revision + 1;
        *save = loaded;
    }
}

void write(const GameDataFile* file, al::ByamlWriter& data) {
    FileProgress saved;
    {
        const SaveLock lock;
        if (const auto* save = progressFor(file))
            saved = *save;
    }
    for (std::size_t world = 0; world < saved.scenarios.size(); ++world) {
        const int value = saved.scenarios[world];
        if (value > 0) {
            char key[18];
            scenarioKey(key, static_cast<int>(world));
            data.addInt(key, value);
        }
    }
    data.addInt("SMOAPItemCursor", saved.delivery.cursor);
    for (unsigned i = 0; i < saved.delivery.words.size(); ++i) {
        if (!saved.delivery.words[i]) continue;
        char key[24];
        std::snprintf(key, sizeof(key), "SMOAPPending%u", i);
        data.addUInt64(key, saved.delivery.words[i]);
    }
    data.addUInt64("SMOAPRoom", saved.room);
    data.addUInt64("SMOAPPendingVictory", saved.pendingVictory);
}

bool setRoom(const GameDataFile* file, std::uint64_t room) {
    const SaveLock lock;
    auto* save = progressFor(file);
    if (!room || !save || save->room)
        return false;
    save->room = room;
    return true;
}

unsigned revision(const GameDataFile* file) {
    const SaveLock lock;
    const auto* save = progressFor(file);
    return save ? save->revision : 0;
}

std::uint64_t roomFor(const GameDataFile* file) {
    const SaveLock lock;
    const auto* save = progressFor(file);
    return save ? save->room : 0;
}

Delivery::Journal journal(const GameDataFile* file) {
    const SaveLock lock;
    const auto* save = progressFor(file);
    return save ? save->delivery : Delivery::Journal{};
}

bool setPending(const GameDataFile* file, int id, int type, bool pending) {
    const SaveLock lock;
    auto* save = progressFor(file);
    return save && save->delivery.record(id, type, pending);
}

void setCursor(const GameDataFile* file, int index) {
    const SaveLock lock;
    auto* save = progressFor(file);
    if (save && index > save->delivery.cursor) save->delivery.cursor = index;
}

bool recordVictory(const GameDataFile* file, std::uint64_t activeRoom) {
    const SaveLock lock;
    auto* save = progressFor(file);
    if (!save || (!activeRoom && !save->room) || (activeRoom && save->room && activeRoom != save->room))
        return false;
    save->pendingVictory = activeRoom ? activeRoom : save->room;
    return true;
}

bool needsVictory(const GameDataFile* file, std::uint64_t room) {
    const SaveLock lock;
    const auto* save = progressFor(file);
    return room && save && save->pendingVictory == room;
}

bool confirmVictory(const GameDataFile* file, std::uint64_t room) {
    const SaveLock lock;
    auto* save = progressFor(file);
    if (!room || !save || save->pendingVictory != room)
        return false;
    save->pendingVictory = 0;
    return true;
}
}
