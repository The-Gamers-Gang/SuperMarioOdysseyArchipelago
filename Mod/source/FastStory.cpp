#include <cstddef>
#include <cstring>

namespace {
template <typename T>
T loadField(const void* object, std::size_t offset) {
    T result{};
    if (object)
        std::memcpy(&result, static_cast<const unsigned char*>(object) + offset, sizeof(T));
    return result;
}
}

// Bind the actual vanilla callees using their existing 1.0.0 ABI.
namespace al {
class IUseSceneObjHolder;
class Scene;
class WindowConfirm {
public:
    bool tryUp();
};
}
namespace rs {
bool isTriggerAppearSkipGuide(const al::IUseSceneObjHolder*);
bool isTriggerDemoCancel(const al::IUseSceneObjHolder*);
bool isTriggerUiDecide(const al::IUseSceneObjHolder*);
const void* getDemoSkipRequester(const al::Scene*);
}

// Linker symbol for the native outgoing DemoBegin nerve; used as identity
// only. The game writes it as the skip state's return nerve before calling
// either input query, and retains it through the stock confirmation.
extern "C" const unsigned char fastStoryOdysseyDemoBeginNerve __attribute__((visibility("hidden")));

static bool isOutgoingOdysseyCinematic(const void* skipState) {
    if (loadField<const void*>(skipState, 0x40) != &fastStoryOdysseyDemoBeginNerve)
        return false;
    const auto* scene = loadField<const void*>(skipState, 0x18);
    return scene && loadField<const void*>(scene, 0x1b8) == skipState;
}

static bool isPreCapOpening(const void* skipState) {
    // DemoSceneStateSkipDemo -> al::Scene -> StageResourceKeeper -> stage name.
    const auto* scene = loadField<const void*>(skipState, 0x18);
    const auto* resources = loadField<const void*>(scene, 0x88);
    const auto* stage = loadField<const char*>(resources, 0x8);
    return stage && std::strcmp(stage, "DemoOpeningStage") == 0;
}

static bool isFastStoryCinematic(const void* skipState) {
    return isOutgoingOdysseyCinematic(skipState) || isPreCapOpening(skipState);
}

extern "C" bool fastStoryOpeningGuide(const al::IUseSceneObjHolder* originalArg,
                                      const void* skipState) {
    return rs::isTriggerAppearSkipGuide(originalArg) || isFastStoryCinematic(skipState);
}

extern "C" bool fastStoryOpeningTrigger(const al::IUseSceneObjHolder* originalArg,
                                        const void* skipState) {
    return rs::isTriggerDemoCancel(originalArg) || isFastStoryCinematic(skipState);
}

extern "C" bool fastStoryOpeningDecide(const al::IUseSceneObjHolder* originalArg,
                                       const void* skipState) {
    if (rs::isTriggerUiDecide(originalArg))
        return true;
    if (!isFastStoryCinematic(skipState))
        return false;
    auto* window = loadField<al::WindowConfirm*>(skipState, 0x20);
    if (!window)
        return false;
    const int choice = loadField<int>(window, 0x134);
    if (choice == 1)
        window->tryUp(); // Native input-readiness guard; decide only on a later frame.
    return choice == 0;
}


extern "C" void fastStoryMeetCappySkipThunk(void*);

static bool isFirstCappyConversation(const void* skipState) {
    const auto* scene = loadField<const al::Scene*>(skipState, 0x18);
    if (!scene)
        return false;
    // Use only the still-active requester's exact native skip callback.
    // OpeningStageStartCapManHero registers it from the MeetFirst event.
    using SkipMethod = void (*)(void*);
    const void* requester = rs::getDemoSkipRequester(scene);
    const void* methods = loadField<const void*>(requester, 0);
    return loadField<SkipMethod>(methods, 0x10) == &fastStoryMeetCappySkipThunk;
}

extern "C" bool fastStoryCapGuide(const al::IUseSceneObjHolder* originalArg,
                                  const void* skipState) {
    return rs::isTriggerAppearSkipGuide(originalArg) || isFirstCappyConversation(skipState);
}

extern "C" bool fastStoryCapTrigger(const al::IUseSceneObjHolder* originalArg,
                                    const void* skipState) {
    return rs::isTriggerDemoCancel(originalArg) || isFirstCappyConversation(skipState);
}

extern "C" bool fastStoryCapDecide(const al::IUseSceneObjHolder* originalArg,
                                   const void* skipState) {
    if (rs::isTriggerUiDecide(originalArg))
        return true;
    if (!isFirstCappyConversation(skipState))
        return false;
    auto* window = loadField<al::WindowConfirm*>(skipState, 0x20);
    if (!window)
        return false;
    const int choice = loadField<int>(window, 0x134);
    if (choice == 1)
        window->tryUp(); // Stock input readiness; decide on a later frame.
    return choice == 0;
}

// At the six reviewed call sites x19 holds the skip-state this pointer.
// Only x1 (an unused caller-saved register at the original boolean query) is
// added; tail-branch so x30 remains the original caller's return address.
#if defined(__aarch64__)
asm(R"(
    .pushsection .text.FastStoryOpening, "ax"
    .balign 4
    .global _Z25fastStoryOpeningGuideShimv
    .type _Z25fastStoryOpeningGuideShimv, %function
_Z25fastStoryOpeningGuideShimv:
    mov x1, x19
    b fastStoryOpeningGuide
    .size _Z25fastStoryOpeningGuideShimv, .-_Z25fastStoryOpeningGuideShimv

    .global _Z27fastStoryOpeningTriggerShimv
    .type _Z27fastStoryOpeningTriggerShimv, %function
_Z27fastStoryOpeningTriggerShimv:
    mov x1, x19
    b fastStoryOpeningTrigger
    .size _Z27fastStoryOpeningTriggerShimv, .-_Z27fastStoryOpeningTriggerShimv

    .global _Z26fastStoryOpeningDecideShimv
    .type _Z26fastStoryOpeningDecideShimv, %function
_Z26fastStoryOpeningDecideShimv:
    mov x1, x19
    b fastStoryOpeningDecide
    .size _Z26fastStoryOpeningDecideShimv, .-_Z26fastStoryOpeningDecideShimv
    .global _Z21fastStoryCapGuideShimv
    .type _Z21fastStoryCapGuideShimv, %function
_Z21fastStoryCapGuideShimv:
    mov x1, x19
    b fastStoryCapGuide
    .size _Z21fastStoryCapGuideShimv, .-_Z21fastStoryCapGuideShimv

    .global _Z23fastStoryCapTriggerShimv
    .type _Z23fastStoryCapTriggerShimv, %function
_Z23fastStoryCapTriggerShimv:
    mov x1, x19
    b fastStoryCapTrigger
    .size _Z23fastStoryCapTriggerShimv, .-_Z23fastStoryCapTriggerShimv

    .global _Z22fastStoryCapDecideShimv
    .type _Z22fastStoryCapDecideShimv, %function
_Z22fastStoryCapDecideShimv:
    mov x1, x19
    b fastStoryCapDecide
    .size _Z22fastStoryCapDecideShimv, .-_Z22fastStoryCapDecideShimv
    .popsection
)");

#endif
