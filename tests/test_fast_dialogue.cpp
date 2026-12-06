#include <array>
#include <cassert>
#include "../Mod/source/FastDialogue.cpp"
#include "../Mod/source/FastStory.cpp"

namespace {
bool nativeInput;
bool choiceActive;
int step;
int stepsChecked;
int cursorMoves;

void verifyKingdomTalk(void* talk) {
    assert(fastStoryIsInKingdomTalk());
    std::array<unsigned char, 0x48> skipState{};
    std::array<unsigned char, 0x138> skipWindow{};
    const void* scene = talk;
    void* window = skipWindow.data();
    std::memcpy(skipState.data() + 0x18, &scene, sizeof(scene));
    std::memcpy(skipState.data() + 0x20, &window, sizeof(window));

    assert(!fastStoryTalkInput(nullptr, talk, 2));
    assert(!fastStoryTalkInput(nullptr, talk, 8));
    assert(!fastStoryStageGuide(nullptr, skipState.data()));
    assert(!fastStoryStageTrigger(nullptr, skipState.data()));
    assert(!fastStoryStageDecide(nullptr, skipState.data()));
    const int no = 1;
    std::memcpy(skipWindow.data() + 0x134, &no, sizeof(no));
    assert(!fastStoryStageDecide(nullptr, skipState.data()));
    assert(cursorMoves == 0);

    nativeInput = true;
    assert(fastStoryTalkInput(nullptr, talk, 8));
    assert(fastStoryStageGuide(nullptr, skipState.data()));
    assert(fastStoryStageTrigger(nullptr, skipState.data()));
    assert(fastStoryStageDecide(nullptr, skipState.data()));
    assert(cursorMoves == 0);
    nativeInput = false;
}
}

bool rs::isTriggerUiDecide(const al::IUseSceneObjHolder*) { return nativeInput; }
bool rs::isTriggerAppearSkipGuide(const al::IUseSceneObjHolder*) { return nativeInput; }
bool rs::isTriggerDemoCancel(const al::IUseSceneObjHolder*) { return nativeInput; }
bool al::WindowConfirm::tryUp() { ++cursorMoves; return true; }
extern "C" bool fastDialogueAtStep(const void*, int minimum) { ++stepsChecked; return step >= minimum; }
extern "C" bool fastDialogueChoiceIsActive(const void*) { return choiceActive; }

extern "C" void nativeFastStoryTravelTalk(void* talk) {
    assert(!fastStoryIsInKingdomTalk());
    assert(!fastStoryTalkInput(nullptr, nullptr, 2));
    std::array<unsigned char, 0x170> system{};
    assert(!fastStoryTalkInput(nullptr, system.data(), 2));
    choiceActive = true;
    assert(!fastStoryTalkInput(nullptr, talk, 2));
    assert(stepsChecked == 0);
    choiceActive = false;

    step = 1;
    assert(!fastStoryTalkInput(nullptr, talk, 2));
    step = 2;
    assert(fastStoryTalkInput(nullptr, talk, 2));
    assert(!fastStoryTalkInput(nullptr, talk, 8));
    step = 8;
    assert(fastStoryTalkInput(nullptr, talk, 8));

    fastStoryKingdomTalk(talk);
    assert(fastStoryTalkInput(nullptr, talk, 8));
}

extern "C" void nativeFastStoryKingdomTalk(void* talk) { verifyKingdomTalk(talk); }
extern "C" bool nativeFastStoryTalkSkipUpdate(void* talk) {
    verifyKingdomTalk(talk);
    return true;
}

int main() {
    std::array<unsigned char, 0x170> talk{};
    int actor;
    int widget;
    const void* speaker = &actor;
    const void* choice = &widget;
    std::memcpy(talk.data() + 0x130, &speaker, sizeof(speaker));
    std::memcpy(talk.data() + 0x148, &choice, sizeof(choice));

    step = 100;
    assert(!fastStoryTalkInput(nullptr, talk.data(), 2));
    assert(stepsChecked == 0);
    fastStoryKingdomTalk(talk.data());
    assert(fastStoryKingdomTalkSkipUpdate(talk.data()));
    assert(!fastStoryIsInKingdomTalk());
    assert(stepsChecked == 0);
    fastStoryTravelTalk(talk.data());
    assert(!fastStoryTalkInput(nullptr, talk.data(), 8));
}
