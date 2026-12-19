#include "scheduler.h"
#include "tac_serializer.h"

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    TACInstruction *base = deserialize_tac_from_file(argv[1]);
    if (!base) return 1;
    TACInstruction *scheduled = schedule_tac(base);
    free_ir(base);
    int failed = !scheduled || serialize_tac_to_file(scheduled, argv[2]);
    free_ir(scheduled);
    return failed;
}
