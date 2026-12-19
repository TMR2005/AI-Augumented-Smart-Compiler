#include "codegen.h"
#include "pressure_analyzer.h"
#include "tac_serializer.h"

int main(int argc, char **argv) {
    if (argc != 3 && argc != 4) return 1;
    TACInstruction *head = deserialize_tac_from_file(argv[1]);
    FILE *out = fopen(argv[2], "w");
    if (!head || !out) return 1;
    SpillStats s = generate_mips(head, out, DEFAULT_REGISTERS);
    printf("%d %d %d %d\n", s.peak, s.slots, s.stores, s.reloads);
    if (argc == 4) {
        TACInstruction *base = deserialize_tac_from_file(argv[3]);
        const char *reason = performance_rejection(base, head, DEFAULT_REGISTERS);
        puts(reason ? reason : "accept");
        free_ir(base);
    }
    free_ir(head);
    return fclose(out);
}
