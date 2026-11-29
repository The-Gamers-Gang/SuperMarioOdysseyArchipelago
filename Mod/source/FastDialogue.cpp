#include <cstddef>
#include <cstring>

namespace al {
class IUseSceneObjHolder;
}
namespace rs {
bool isTriggerUiDecide(const al::IUseSceneObjHolder*);
}

extern "C" {
bool fastDialogueAtStep(const void* nerveHost, int step);
bool fastDialogueChoiceIsActive(const void* choice);
bool fastDialogueTextIsFinished(const void* layout, bool includePageReadiness);
bool fastDialogueIconIsWaiting(const void* icon);
bool fastDialogueIconIsDecided(const void* icon);
void fastDialogueSetNerve(void* nerveHost, const void* nerve);
extern const unsigned char fastDialogueIconDecideNerve;
}

namespace {
template <typename T>
T readField(const void* object, std::size_t offset) {
    T value{};
    if (object)
        std::memcpy(&value, static_cast<const unsigned char*>(object) + offset, sizeof(value));
    return value;
}
}

extern "C" bool fastStoryTalkInput(const al::IUseSceneObjHolder* nativeInput,
                                    const void* talk, int minimumStep) {
    if (rs::isTriggerUiDecide(nativeInput))
        return true;
    // Only startForNpc sets the speaker. reset/startForSystem clears it.
    if (!readField<const void*>(talk, 0x130))
        return false;
    const void* choice = readField<const void*>(talk, 0x148);
    if (choice && fastDialogueChoiceIsActive(choice))
        return false;
    return fastDialogueAtStep(talk, minimumStep);
}

extern "C" bool fastStoryShopInput(const al::IUseSceneObjHolder* nativeInput,
                                    const void* shopState, const void* messageLayout) {
    if (rs::isTriggerUiDecide(nativeInput))
        return true;
    return shopState && messageLayout && fastDialogueAtStep(shopState, 2) &&
           !fastDialogueTextIsFinished(messageLayout, false);
}

extern "C" bool fastStoryShopGreetingDone(void* icon) {
    if (!icon)
        return false;
    if (fastDialogueIconIsDecided(icon))
        return true;
    // Only the greeting callers use this adapter. Once the icon reaches its
    // normal Wait state, take the same transition as the stock A/B handler.
    // Let the original greeting state see the result on the next update.
    if (fastDialogueIconIsWaiting(icon) && fastDialogueAtStep(icon, 8))
        fastDialogueSetNerve(icon, &fastDialogueIconDecideNerve);
    return false;
}

#if defined(__aarch64__)
asm(R"(
    .pushsection .text.FastDialogue, "ax"
    .balign 4
    .global _Z22fastStoryTalkRevealAbiv
    .type _Z22fastStoryTalkRevealAbiv, %function
_Z22fastStoryTalkRevealAbiv:
    mov x1, x19
    mov w2, #2
    b fastStoryTalkInput
    .size _Z22fastStoryTalkRevealAbiv, .-_Z22fastStoryTalkRevealAbiv

    .global _Z23fastStoryTalkAdvanceAbiv
    .type _Z23fastStoryTalkAdvanceAbiv, %function
_Z23fastStoryTalkAdvanceAbiv:
    mov x1, x19
    mov w2, #8
    b fastStoryTalkInput
    .size _Z23fastStoryTalkAdvanceAbiv, .-_Z23fastStoryTalkAdvanceAbiv

    .global _Z22fastStoryShopRevealAbiv
    .type _Z22fastStoryShopRevealAbiv, %function
_Z22fastStoryShopRevealAbiv:
    mov x1, x19
    mov x2, x21
    b fastStoryShopInput
    .size _Z22fastStoryShopRevealAbiv, .-_Z22fastStoryShopRevealAbiv
    .popsection
)");
#endif

bool fastStoryShopGreetingDoneAbi(void* icon) {
    return fastStoryShopGreetingDone(icon);
}
