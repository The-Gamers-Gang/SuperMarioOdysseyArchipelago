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

static bool isPreCapOpening(const void* skipState) {
    // DemoSceneStateSkipDemo -> al::Scene -> StageResourceKeeper -> stage name.
    const auto* scene = loadField<const void*>(skipState, 0x18);
    const auto* resources = loadField<const void*>(scene, 0x88);
    const auto* stage = loadField<const char*>(resources, 0x8);
    return stage && std::strcmp(stage, "DemoOpeningStage") == 0;
}

extern "C" bool fastStoryOpeningGuide(const al::IUseSceneObjHolder* originalArg,
                                      const void* skipState) {
    return rs::isTriggerAppearSkipGuide(originalArg) || isPreCapOpening(skipState);
}

extern "C" bool fastStoryOpeningTrigger(const al::IUseSceneObjHolder* originalArg,
                                        const void* skipState) {
    return rs::isTriggerDemoCancel(originalArg) || isPreCapOpening(skipState);
}

extern "C" bool fastStoryOpeningDecide(const al::IUseSceneObjHolder* originalArg,
                                       const void* skipState) {
    if (rs::isTriggerUiDecide(originalArg))
        return true;
    if (!isPreCapOpening(skipState))
        return false;
    auto* window = loadField<al::WindowConfirm*>(skipState, 0x20);
    if (!window)
        return false;
    const int choice = loadField<int>(window, 0x134);
    if (choice == 1)
        window->tryUp(); // Native input-readiness guard; decide only on a later frame.
    return choice == 0;
}

// At all three reviewed call sites x19 holds the skip-state this pointer.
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
    .popsection
)");

#endif
