#pragma once

namespace ShineLookup {
// Odyssey 1.0.0 GameDataFile::isGotShine(int) checks the index as unsigned
// against 0x3ff. A missing link can be -1, including on the musician path.
// This bound applies to hint slots, never to AP location IDs or moon UIDs.
constexpr int SlotCount = 0x400;

template <typename Holder>
auto byIndex(const Holder* holder, int index) -> decltype(holder->mGameDataFile->mShineHintList) {
    if (!holder || index < 0 || index >= SlotCount)
        return nullptr;
    const auto* file = holder->mGameDataFile;
    return file && file->mShineHintList ? &file->mShineHintList[index] : nullptr;
}
}
