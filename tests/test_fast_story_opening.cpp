// Host test for both native cutscene-skip states; the patch map, not the
// synthetic input helper, limits scope to stock dedicated skip call sites.
#include <array>
#include <cassert>
#include <cstring>

#include "../Mod/source/FastStory.cpp"

namespace {
bool nativeInput;
bool moveReady;
int moves;

template <typename T, std::size_t Size>
void put(std::array<unsigned char, Size>& storage, std::size_t offset, T value) {
    assert(offset + sizeof(value) <= storage.size());
    std::memcpy(storage.data() + offset, &value, sizeof(value));
}
}

bool rs::isTriggerAppearSkipGuide(const al::IUseSceneObjHolder*) { return nativeInput; }
bool rs::isTriggerDemoCancel(const al::IUseSceneObjHolder*) { return nativeInput; }
bool rs::isTriggerUiDecide(const al::IUseSceneObjHolder*) { return nativeInput; }
bool fastStoryIsInKingdomTalk() { return false; }
bool al::WindowConfirm::tryUp() {
    ++moves;
    if (moveReady) {
        const int yes = 0;
        std::memcpy(reinterpret_cast<unsigned char*>(this) + 0x134, &yes, sizeof(yes));
    }
    return moveReady;
}

int main() {
    using Hook = bool (*)(const al::IUseSceneObjHolder*, const void*);
    constexpr Hook hooks[][3] = {
        {fastStoryCinematicGuide, fastStoryCinematicTrigger, fastStoryCinematicDecide},
        {fastStoryStageGuide, fastStoryStageTrigger, fastStoryStageDecide},
    };
    for (auto [guide, trigger, decide] : hooks) {
        std::array<unsigned char, 0x48> state{};
        std::array<unsigned char, 0x138> window{};
        const int scene = 0;
        moves = 0;
        nativeInput = true;
        assert(guide(nullptr, nullptr) && trigger(nullptr, nullptr) && decide(nullptr, nullptr));
        nativeInput = false;
        assert(!guide(nullptr, nullptr) && !trigger(nullptr, nullptr) && !decide(nullptr, nullptr));
        put(state, 0x18, &scene);
        assert(!guide(nullptr, state.data()) && !trigger(nullptr, state.data()) && !decide(nullptr, state.data()));
        put(state, 0x20, window.data());
        assert(guide(nullptr, state.data()) && trigger(nullptr, state.data()));
        put(window, 0x134, 2);
        assert(!decide(nullptr, state.data()) && moves == 0);
        put(window, 0x134, 1);
        moveReady = false;
        assert(!decide(nullptr, state.data()) && moves == 1);
        moveReady = true;
        assert(!decide(nullptr, state.data()) && moves == 2);
        assert(decide(nullptr, state.data()) && moves == 2);
        nativeInput = true;
        put(window, 0x134, 1);
        assert(decide(nullptr, state.data()) && moves == 2); // Preserve manual No.
        nativeInput = false;
    }
}
