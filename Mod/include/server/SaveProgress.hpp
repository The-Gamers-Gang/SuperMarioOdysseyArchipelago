#pragma once

#include <cstdint>
#include "server/Delivery.hpp"

class GameDataFile;
namespace al { class ByamlIter; class ByamlWriter; }

namespace SaveProgress {
constexpr auto VictoryConfirmed = std::uint64_t{1} << 63;

void reset(const GameDataFile* file);
int scenario(const GameDataFile* file, int world);
void setScenario(const GameDataFile* file, int world, int scenario);
void load(const GameDataFile* file, const al::ByamlIter& data);
void write(const GameDataFile* file, al::ByamlWriter& data);

// Retain the room association when the connector is unavailable.
bool setRoom(const GameDataFile* file, std::uint64_t room);
unsigned revision(const GameDataFile* file);
std::uint64_t roomFor(const GameDataFile* file);
Delivery::Journal journal(const GameDataFile* file);
bool setPending(const GameDataFile* file, int id, int type, bool pending);
void setCursor(const GameDataFile* file, int index);
bool recordVictory(const GameDataFile* file, std::uint64_t activeRoom);
bool needsVictory(const GameDataFile* file, std::uint64_t room);
bool confirmVictory(const GameDataFile* file, std::uint64_t room);
}
