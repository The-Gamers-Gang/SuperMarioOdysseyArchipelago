// Host test for the exact scope and native dialog delegation.
#include <array>
#include <cassert>
#include <cstring>

#include "../Mod/source/FastStory.cpp"

extern "C" const unsigned char fastStoryOdysseyDemoBeginNerve = 0;

namespace {
bool nativeGuide;
bool nativeCancel;
bool nativeDecide;
int guideQueries;
int cancelQueries;
int decideQueries;
int moveUpCalls;
const void* activeRequester;
int skipCalls;
void otherSkip(void*) { ++skipCalls; }

template <typename T, std::size_t Size>
void put(std::array<unsigned char, Size>& storage, std::size_t offset, T value) {
    assert(offset + sizeof(value) <= storage.size());
    std::memcpy(storage.data() + offset, &value, sizeof(value));
}
}

bool rs::isTriggerAppearSkipGuide(const al::IUseSceneObjHolder*) { ++guideQueries; return nativeGuide; }
bool rs::isTriggerDemoCancel(const al::IUseSceneObjHolder*) { ++cancelQueries; return nativeCancel; }
bool rs::isTriggerUiDecide(const al::IUseSceneObjHolder*) { ++decideQueries; return nativeDecide; }
bool al::WindowConfirm::tryUp() { ++moveUpCalls; return false; }

const void* rs::getDemoSkipRequester(const al::Scene*) { return activeRequester; }
extern "C" void fastStoryMeetCappySkipThunk(void*) { ++skipCalls; }

int main() {
    std::array<unsigned char, 0x48> state{};
    std::array<unsigned char, 0xa0> scene{};
    std::array<unsigned char, 0x18> resourceKeeper{};
    std::array<unsigned char, 0x168> window{};
    assert(!fastStoryOpeningGuide(nullptr, nullptr));
    assert(!fastStoryOpeningTrigger(nullptr, nullptr));
    assert(!fastStoryOpeningDecide(nullptr, nullptr));
    put(state, 0x18, scene.data());
    put(scene, 0x88, resourceKeeper.data());
    for (const char* stage : {"CapWorldHomeStage", "DemoMeetCapNpcSubStage",
                              "DemoOpeningStageOther", "DemoStartWorldWaterfallStage",
                              "SnowWorldHomeStage"}) {
        put(resourceKeeper, 0x08, stage);
        put(state, 0x20, window.data());
        put(window, 0x134, 1);
        assert(!fastStoryOpeningGuide(nullptr, state.data()));
        assert(!fastStoryOpeningTrigger(nullptr, state.data()));
        assert(!fastStoryOpeningDecide(nullptr, state.data()));
    }
    assert(moveUpCalls == 0);
    nativeGuide = nativeCancel = nativeDecide = true;
    assert(fastStoryOpeningGuide(nullptr, state.data()));
    assert(fastStoryOpeningTrigger(nullptr, state.data()));
    assert(fastStoryOpeningDecide(nullptr, state.data()));
    assert(moveUpCalls == 0);
    nativeGuide = nativeCancel = nativeDecide = false;
    put(resourceKeeper, 0x08, static_cast<const char*>("DemoOpeningStage"));
    assert(fastStoryOpeningGuide(nullptr, state.data()));
    assert(fastStoryOpeningTrigger(nullptr, state.data()));
    assert(!fastStoryOpeningDecide(nullptr, state.data())); // Cursor move, not confirmation.
    assert(moveUpCalls == 1);
    put(window, 0x134, 23);
    assert(!fastStoryOpeningDecide(nullptr, state.data()));
    put(window, 0x134, 0); // Native Yes position after animation.
    assert(fastStoryOpeningDecide(nullptr, state.data()));
    put(state, 0x20, static_cast<void*>(nullptr));
    assert(!fastStoryOpeningDecide(nullptr, state.data()));
    assert(moveUpCalls == 1);
    assert(guideQueries == 8 && cancelQueries == 8 && decideQueries == 11);

    std::array<unsigned char, 0x28> methods{};
    std::array<unsigned char, 0x08> requester{};
    assert(!fastStoryCapGuide(nullptr, nullptr));
    assert(!fastStoryCapTrigger(nullptr, state.data()));
    put(requester, 0, methods.data());
    activeRequester = requester.data();
    put(methods, 0x10, &otherSkip);
    put(state, 0x20, window.data());
    assert(!fastStoryCapGuide(nullptr, state.data()));
    assert(!fastStoryCapDecide(nullptr, state.data()));
    nativeGuide = nativeCancel = nativeDecide = true;
    assert(fastStoryCapGuide(nullptr, state.data()));
    assert(fastStoryCapTrigger(nullptr, state.data()));
    assert(fastStoryCapDecide(nullptr, state.data()));
    nativeGuide = nativeCancel = nativeDecide = false;
    put(methods, 0x10, &fastStoryMeetCappySkipThunk);
    assert(fastStoryCapGuide(nullptr, state.data()));
    assert(fastStoryCapTrigger(nullptr, state.data()));
    put(window, 0x134, 1);
    assert(!fastStoryCapDecide(nullptr, state.data()));
    assert(moveUpCalls == 2);
    put(window, 0x134, 0);
    assert(fastStoryCapDecide(nullptr, state.data()));
    activeRequester = nullptr;
    assert(!fastStoryCapDecide(nullptr, state.data()));
    assert(skipCalls == 0);

    // The same native input wrappers allow only an exact outgoing flight
    // nerve owned by the active scene, never the shared arrival/other paths.
    std::array<unsigned char, 0x1c0> flightScene{};
    const unsigned char arrivalNerve = 0;
    put(state, 0x18, flightScene.data());
    put(state, 0x20, window.data());
    put(flightScene, 0x1b8, state.data());
    put(state, 0x40, &arrivalNerve);
    assert(!fastStoryOpeningGuide(nullptr, state.data()));
    assert(!fastStoryOpeningTrigger(nullptr, state.data()));
    assert(!fastStoryOpeningDecide(nullptr, state.data()));
    put(state, 0x40, &fastStoryOdysseyDemoBeginNerve);
    put(flightScene, 0x1b8, static_cast<void*>(nullptr));
    assert(!fastStoryOpeningGuide(nullptr, state.data()));
    assert(!fastStoryOpeningTrigger(nullptr, state.data()));
    assert(!fastStoryOpeningDecide(nullptr, state.data()));
    put(flightScene, 0x1b8, state.data());
    assert(fastStoryOpeningGuide(nullptr, state.data()));
    assert(fastStoryOpeningTrigger(nullptr, state.data()));
    put(window, 0x134, 1);
    assert(!fastStoryOpeningDecide(nullptr, state.data()));
    assert(moveUpCalls == 3);
    put(window, 0x134, 0);
    assert(fastStoryOpeningDecide(nullptr, state.data()));
}
