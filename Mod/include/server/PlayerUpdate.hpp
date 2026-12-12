#pragma once

namespace PlayerUpdate {
// The race actor has no Mario animator, capture keeper or normal death animation.
template <typename Player>
bool marioReady(const Player* player, bool race) {
    return !race && player && player->mPlayerAnimator && player->mHackKeeper;
}

enum class Death { Wait, Apply, Send, Reset };
inline Death death(bool playingMario, bool dead, bool pending, bool dying) {
    if (!playingMario) return Death::Wait;
    if (pending) return dead ? Death::Wait : Death::Apply;
    if (dead && !dying) return Death::Send;
    return !dead && dying ? Death::Reset : Death::Wait;
}

template <typename Packet, typename Queue>
bool enqueueSnapshot(Packet* packet, Packet& snapshot, Queue* queue) {
    // Both success and rejection transfer ownership, even on synchronous queues.
    snapshot = *packet;
    return queue->queuePacket(packet);
}

template <typename Table>
auto lookup(const Table& table, int index) -> decltype(&table[0]) {
    return index >= 0 && index < table.size() ? &table[index] : nullptr;
}
}
