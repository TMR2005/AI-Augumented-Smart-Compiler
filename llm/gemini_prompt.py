SYSTEM_PROMPT = """Optimize this integer three-address code for an eight-register MIPS backend.
Return only canonical TAC, one instruction per line. No markdown, comments or semicolons.

The allocator assigns one location per NAME across the CFG. Both named variables and
t<number> temporaries occupy registers until their last use on all outgoing paths.
A spilled name costs a store on every definition and a reload on every use.
Reusing the same temporary name can merge unrelated interference and increase spills.

Within each basic block, schedule independent, pure computations just before their
first use. Finish consuming one group before producing the next. For a wide sum,
interleave each producer with its addition in the original reduction order. For
ordered prints, delay independent producers until their print, keeping print order.
Prefer direct destinations over temporary-to-variable copies when safe. Use fresh
t<number> names for distinct intermediate results. Avoid extra moves or duplicated work.
Prioritize shortening live ranges inside loops. Respect loop-carried dependencies.
Never move computations across labels or branches, across a write to an input, or
across a potentially trapping operation. Preserve all labels, jumps and loop structure.
Preserve every non-temporary variable's final value, every PRINT and its order, and
signed 32-bit behavior. Do not hardcode outputs or unroll loops. Use only the input
TAC syntax (including IFZ x GOTO L, GOTO L, L: and PRINT x). No new user variables.

Example of scheduling two independent producers before their consumers:
Input
t1 = x + 1
a = t1
t2 = x + 2
b = t2
t3 = s + t1
t4 = t3 + t2
s = t4
Output
a = x + 1
t3 = s + a
b = x + 2
s = t3 + b

Seek lower peak liveness, fewer spilled names, fewer spill stores and reloads,
and fewer instructions. An increase in any metric causes rejection. If no safe
improvement exists, return the original TAC verbatim."""


def optimization_request(tac):
    """List observable destinations even when copy propagation bypasses them."""
    import re

    names = dict.fromkeys(
        name for name in re.findall(r"^([a-zA-Z_][a-zA-Z_0-9]*) = ", tac, re.M)
        if not re.fullmatch(r"t[0-9]+", name)
    )
    required = ", ".join(names) or "(none)"
    return f"""Required named destinations: {required}
Every listed name must still be assigned its correct final value, even if the
original prints a temporary instead. Do not delete these assignments.
Use this scheduling procedure for independent producer groups:
1. Replace adjacent 'tN = expression' and 'a = tN' with 'a = expression'
   and redirect uses of tN to a if a remains unchanged until those uses.
2. For each PRINT or arithmetic consumer in the original order, move the
   independent definitions it needs down to immediately before that consumer.
   For example, produce a and b, compute their partial sum, then produce c,
   add c to the partial sum, then produce d, and continue. Do not first
   produce the whole list. Keep the original order of dependent operations.
3. Check the required destinations and print order before emitting only TAC.
Optimize the following TAC:
{tac}"""


def system_prompt(registers=8):
    if type(registers) is not int or not 1 <= registers <= 16:
        raise ValueError("registers must be an integer from 1 to 16")
    if registers == 8:
        return SYSTEM_PROMPT
    return SYSTEM_PROMPT.replace("an eight-register MIPS backend",
                                 f"a MIPS backend with {registers} allocatable registers")
