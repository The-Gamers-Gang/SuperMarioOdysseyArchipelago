#include <cstddef>
#include <cstring>

namespace al {
class IUseSceneObjHolder;
}
namespace rs {
bool isTriggerUiDecide(const al::IUseSceneObjHolder*);
}

extern "C" {
void nativeFastStoryTravelTalk(void* scene);
void nativeFastStoryKingdomTalk(void* state);
bool nativeFastStoryTalkSkipUpdate(void* state);
bool fastDialogueAtStep(const void* nerveHost, int step);
bool fastDialogueChoiceIsActive(const void* choice);
}

namespace {
enum class TalkContext { None, Travel, Kingdom };
TalkContext talkContext = TalkContext::None;

class ScopedTalkContext {
public:
    explicit ScopedTalkContext(TalkContext context) : previous(talkContext) {
        talkContext = context;
    }
    ~ScopedTalkContext() { talkContext = previous; }

private:
    TalkContext previous;
};

template <typename T>
T readField(const void* object, std::size_t offset) {
    T value{};
    if (object)
        std::memcpy(&value, static_cast<const unsigned char*>(object) + offset, sizeof(value));
    return value;
}
}

void fastStoryTravelTalk(void* scene) {
    const ScopedTalkContext travel(TalkContext::Travel);
    nativeFastStoryTravelTalk(scene);
}

void fastStoryKingdomTalk(void* state) {
    const ScopedTalkContext kingdom(TalkContext::Kingdom);
    nativeFastStoryKingdomTalk(state);
}

bool fastStoryKingdomTalkSkipUpdate(void* state) {
    const ScopedTalkContext kingdom(TalkContext::Kingdom);
    return nativeFastStoryTalkSkipUpdate(state);
}

bool fastStoryIsInKingdomTalk() {
    return talkContext == TalkContext::Kingdom;
}

extern "C" bool fastStoryTalkInput(const al::IUseSceneObjHolder* nativeInput,
                                    const void* talk, int minimumStep) {
    if (rs::isTriggerUiDecide(nativeInput))
        return true;
    // Only startForNpc sets the speaker. reset/startForSystem clears it.
    if (talkContext != TalkContext::Travel || !readField<const void*>(talk, 0x130))
        return false;
    const void* choice = readField<const void*>(talk, 0x148);
    if (choice && fastDialogueChoiceIsActive(choice))
        return false;
    return fastDialogueAtStep(talk, minimumStep);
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

    .popsection
)");
#endif
