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
