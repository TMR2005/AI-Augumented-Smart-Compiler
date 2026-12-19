#ifndef SCHEDULER_H
#define SCHEDULER_H
#include "ir_gen.h"

// Returns an independent list. Caller owns both lists.
TACInstruction *schedule_tac(TACInstruction *head);
#endif
