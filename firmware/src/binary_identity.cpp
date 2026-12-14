// Read-only build data; retained by the linker without a runtime reference.
#include "identity_generated.h"
extern "C" {
extern const char elena_build_identity[] __attribute__((used, section(".rodata.elena_identity"))) = ELENA_BUILD_IDENTITY;
}
