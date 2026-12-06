#include <cstddef>
#include <cstring>

namespace al {
class IUseSceneObjHolder;
class WindowConfirm {
public:
    bool tryUp();
};
}
namespace rs {
bool isTriggerAppearSkipGuide(const al::IUseSceneObjHolder*);
bool isTriggerDemoCancel(const al::IUseSceneObjHolder*);
bool isTriggerUiDecide(const al::IUseSceneObjHolder*);
}

bool fastStoryIsInKingdomTalk();

namespace {
template <typename T>
T loadField(const void* object, std::size_t offset) {
    T result{};
    if (object)
        std::memcpy(&result, static_cast<const unsigned char*>(object) + offset, sizeof(T));
    return result;
}

// Called exclusively from DemoSceneStateSkipDemo and StageSceneStateSkipDemo.
// The callers decide whether the current event is eligible. Never inject a
// controller event, a shop/story choice, or a general-purpose confirmation.
bool hasNativeSkipWindow(const void* state) {
    return loadField<const void*>(state, 0x18) &&
           loadField<al::WindowConfirm*>(state, 0x20);
}

bool decideNativeSkip(const al::IUseSceneObjHolder* originalArg, const void* state) {
    if (rs::isTriggerUiDecide(originalArg))
        return true;
    if (!hasNativeSkipWindow(state))
        return false;
    auto* window = loadField<al::WindowConfirm*>(state, 0x20);
    const int choice = loadField<int>(window, 0x134);
    if (choice == 1)
        window->tryUp(); // Stock readiness/move; cannot decide until a later frame.
    return choice == 0; // The original caller still checks native input readiness.
}
}

extern "C" bool fastStoryCinematicGuide(const al::IUseSceneObjHolder* arg, const void* state) {
    return rs::isTriggerAppearSkipGuide(arg) || hasNativeSkipWindow(state);
}
extern "C" bool fastStoryCinematicTrigger(const al::IUseSceneObjHolder* arg, const void* state) {
    return rs::isTriggerDemoCancel(arg) || hasNativeSkipWindow(state);
}
extern "C" bool fastStoryCinematicDecide(const al::IUseSceneObjHolder* arg, const void* state) {
    return decideNativeSkip(arg, state);
}
extern "C" bool fastStoryStageGuide(const al::IUseSceneObjHolder* arg, const void* state) {
    return rs::isTriggerAppearSkipGuide(arg) || (!fastStoryIsInKingdomTalk() && hasNativeSkipWindow(state));
}
extern "C" bool fastStoryStageTrigger(const al::IUseSceneObjHolder* arg, const void* state) {
    return rs::isTriggerDemoCancel(arg) || (!fastStoryIsInKingdomTalk() && hasNativeSkipWindow(state));
}
extern "C" bool fastStoryStageDecide(const al::IUseSceneObjHolder* arg, const void* state) {
    if (fastStoryIsInKingdomTalk())
        return rs::isTriggerUiDecide(arg);
    return decideNativeSkip(arg, state);
}

// At each reviewed call sites x19 holds the skip-state this pointer.
// Only x1 (an unused caller-saved register at the original boolean query) is
// added; tail-branch so x30 remains the original caller's return address.
#if defined(__aarch64__)
asm(R"(
    .pushsection .text.FastStoryOpening, "ax"
    .balign 4
    .global _Z27fastStoryCinematicGuideShimv
    .type _Z27fastStoryCinematicGuideShimv, %function
_Z27fastStoryCinematicGuideShimv:
    mov x1, x19
    b fastStoryCinematicGuide
    .size _Z27fastStoryCinematicGuideShimv, .-_Z27fastStoryCinematicGuideShimv

    .global _Z29fastStoryCinematicTriggerShimv
    .type _Z29fastStoryCinematicTriggerShimv, %function
_Z29fastStoryCinematicTriggerShimv:
    mov x1, x19
    b fastStoryCinematicTrigger
    .size _Z29fastStoryCinematicTriggerShimv, .-_Z29fastStoryCinematicTriggerShimv

    .global _Z28fastStoryCinematicDecideShimv
    .type _Z28fastStoryCinematicDecideShimv, %function
_Z28fastStoryCinematicDecideShimv:
    mov x1, x19
    b fastStoryCinematicDecide
    .size _Z28fastStoryCinematicDecideShimv, .-_Z28fastStoryCinematicDecideShimv
    .global _Z23fastStoryStageGuideShimv
    .type _Z23fastStoryStageGuideShimv, %function
_Z23fastStoryStageGuideShimv:
    mov x1, x19
    b fastStoryStageGuide
    .size _Z23fastStoryStageGuideShimv, .-_Z23fastStoryStageGuideShimv

    .global _Z25fastStoryStageTriggerShimv
    .type _Z25fastStoryStageTriggerShimv, %function
_Z25fastStoryStageTriggerShimv:
    mov x1, x19
    b fastStoryStageTrigger
    .size _Z25fastStoryStageTriggerShimv, .-_Z25fastStoryStageTriggerShimv

    .global _Z24fastStoryStageDecideShimv
    .type _Z24fastStoryStageDecideShimv, %function
_Z24fastStoryStageDecideShimv:
    mov x1, x19
    b fastStoryStageDecide
    .size _Z24fastStoryStageDecideShimv, .-_Z24fastStoryStageDecideShimv
    .popsection
)");

#endif
