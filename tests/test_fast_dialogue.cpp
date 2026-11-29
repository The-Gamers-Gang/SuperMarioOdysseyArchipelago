#include <array>
#include <cassert>
#include "../Mod/source/FastDialogue.cpp"

namespace {
bool nativeInput, choiceActive, finished, waiting, decided;
int step, transitions, stepsChecked;
}
bool rs::isTriggerUiDecide(const al::IUseSceneObjHolder*) { return nativeInput; }
extern "C" bool fastDialogueAtStep(const void*, int minimum) { ++stepsChecked; return step >= minimum; }
extern "C" bool fastDialogueChoiceIsActive(const void*) { return choiceActive; }
extern "C" bool fastDialogueTextIsFinished(const void*, bool) { return finished; }
extern "C" bool fastDialogueIconIsWaiting(const void*) { return waiting; }
extern "C" bool fastDialogueIconIsDecided(const void*) { return decided; }
extern "C" const unsigned char fastDialogueIconDecideNerve = 0;
extern "C" void fastDialogueSetNerve(void* icon, const void* nerve) {
    assert(icon && nerve == &fastDialogueIconDecideNerve);
    ++transitions;
}

int main() {
    std::array<unsigned char, 0x170> talk{};
    int actor;
    int choice;
    const void* speaker = &actor;
    const void* widget = &choice;
    step = 100;
    assert(!fastStoryTalkInput(nullptr, nullptr, 8));
    assert(!fastStoryTalkInput(nullptr, talk.data(), 8)); // System/reward messages.
    assert(stepsChecked == 0);
    std::memcpy(talk.data()+0x130, &speaker, sizeof(speaker));
    std::memcpy(talk.data()+0x148, &widget, sizeof(widget));
    choiceActive = true;
    assert(!fastStoryTalkInput(nullptr, talk.data(), 8));
    assert(stepsChecked == 0);
    nativeInput = true;
    assert(fastStoryTalkInput(nullptr, talk.data(), 8)); // Actual A still works.
    nativeInput = choiceActive = false;
    step = 1;
    assert(!fastStoryTalkInput(nullptr, talk.data(), 2));
    step = 2;
    assert(fastStoryTalkInput(nullptr, talk.data(), 2));
    assert(!fastStoryTalkInput(nullptr, talk.data(), 8));
    step = 8;
    assert(fastStoryTalkInput(nullptr, talk.data(), 8));
    assert(!fastStoryShopInput(nullptr, nullptr, &actor));
    assert(!fastStoryShopInput(nullptr, &actor, nullptr));
    step = 1;
    assert(!fastStoryShopInput(nullptr, &actor, &choice));
    step = 2;
    assert(fastStoryShopInput(nullptr, &actor, &choice));
    finished = true;
    assert(!fastStoryShopInput(nullptr, &actor, &choice));

    step = 100;
    assert(!fastStoryShopGreetingDone(nullptr));
    assert(!fastStoryShopGreetingDone(&choice)); // Never advance before wait.
    waiting = true;
    step = 7;
    assert(!fastStoryShopGreetingDone(&choice));
    assert(transitions == 0);
    step = 8;
    assert(!fastStoryShopGreetingDone(&choice));
    assert(transitions == 1);
    decided = true;
    assert(fastStoryShopGreetingDone(&choice));
    assert(transitions == 1);
}
