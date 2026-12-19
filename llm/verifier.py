"""CFG checks, concrete execution and straight-line bit-vector equivalence."""
import operator
import random
import re

NAME = r"[A-Za-z_][A-Za-z_0-9]{0,62}"
VALUE = rf"(?:{NAME}|-?[0-9]{{1,10}})"
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul,
          "<": operator.lt, ">": operator.gt, "=": operator.eq}


def parse_tac(text):
    code, labels, targets, inputs, defined = [], {}, set(), set(), set()
    if not isinstance(text, str) or not text.isascii() or any(c in text for c in "\r\v\f"):
        raise ValueError("noncanonical characters")
    for line in text.split("\n"):
        if not line:
            continue
        dst = a = b = None
        if match := re.fullmatch(rf"({NAME}) = ({VALUE})(?: ([-+*/%<>=]) ({VALUE}))?", line):
            dst, a, op, b = match.groups()
            op = op or "copy"
        elif match := re.fullmatch(rf"PRINT ({VALUE})", line):
            op, a = "print", match[1]
        elif match := re.fullmatch(rf"(?:IFZ ({VALUE}) )?GOTO ({NAME})", line):
            op, a, dst = "jump", match[1], match[2]
            targets.add(dst)
        elif match := re.fullmatch(rf"({NAME}):", line):
            if match[1] in labels:
                raise ValueError("duplicate label")
            labels[match[1]] = len(code)
            op = "label"
        else:
            raise ValueError("unsupported TAC")
        for value in (a, b):
            if value is None:
                continue
            if re.fullmatch(NAME, value):
                if value not in defined:
                    if re.fullmatch(r"t[0-9]+", value):
                        raise ValueError("undefined temporary")
                    inputs.add(value)
            elif not -(2**31) <= int(value) < 2**31:
                raise ValueError("invalid literal")
        if dst and op != "jump":
            defined.add(dst)
        code.append((op, dst, a, b))
    if not code or targets - labels.keys():
        raise ValueError("empty program or unresolved jump")
    return code, labels, inputs


def interpret_tac(program, inputs, max_steps=10000):
    code, labels, _ = program
    memory, output, pc = inputs.copy(), [], 0

    def read(value):
        return memory[value] if re.fullmatch(NAME, value) else int(value)

    for _ in range(max_steps):
        if pc == len(code):
            return output, {k: v for k, v in memory.items() if not re.fullmatch(r"t[0-9]+", k)}
        op, dst, a, b = code[pc]
        pc += 1
        if op == "label":
            continue
        if op == "jump":
            if a is None or read(a) == 0:
                pc = labels[dst]
            continue
        x = read(a)
        if op == "print":
            output.append(x)
            continue
        if op == "copy":
            result = x
        elif op in ("/", "%"):
            y = read(b)
            if x == -(2**31) and y == -1:
                raise OverflowError("signed division overflow")
            quotient = abs(x) // abs(y)
            if (x < 0) != (y < 0):
                quotient = -quotient
            result = quotient if op == "/" else x - quotient * y
        else:
            result = BINARY[op](x, read(b))
        memory[dst] = (result + 2**31) % 2**32 - 2**31
    raise TimeoutError("execution limit exceeded")


def check_definitions(program, inputs):
    """Intersect available names on all reachable paths, including back edges."""
    code, labels, _ = program
    incoming = {0: set(inputs)}
    work = [0]
    while work:
        pc = work.pop()
        op, dst, a, b = code[pc]
        available = incoming[pc].copy()
        for arg in (a, b):
            if arg and re.fullmatch(NAME, arg) and arg not in available:
                raise ValueError(f"{arg} may be undefined at instruction {pc + 1}")
        successors = [pc + 1]
        if op == "jump":
            successors = [labels[dst]]
            if a is not None:
                successors.append(pc + 1)
        elif dst:
            available.add(dst)
        for nxt in successors:
            if nxt == len(code):
                continue
            merged = incoming[nxt] & available if nxt in incoming else available
            if incoming.get(nxt) != merged:
                incoming[nxt] = merged
                work.append(nxt)


def prove_straight_line(left, right):
    import sys
    from pathlib import Path
    local = str(Path(__file__).resolve().parents[1] / ".minic-deps")
    if local not in sys.path:
        sys.path.append(local)
    try:
        import z3
    except ImportError:
        if left[2]:
            return False, "install z3-solver to verify symbolic inputs"
        return True, "concrete execution (closed program)"

    symbols = {k: z3.BitVec(k, 32) for k in left[2]}
    bad = []

    def evaluate(program):
        values, prints = symbols.copy(), []
        def read(arg):
            return values[arg] if arg in values else z3.BitVecVal(int(arg), 32)
        for op, dst, a, b in program[0]:
            x = read(a)
            if op == "print":
                prints.append(x)
                continue
            if op == "copy":
                values[dst] = x
                continue
            y = read(b)
            if op in ("/", "%"):
                bad.extend([y == 0, z3.And(x == -(2**31), y == -1)])
                values[dst] = x / y if op == "/" else z3.SRem(x, y)
            elif op in ("<", ">", "="):
                values[dst] = z3.If(BINARY[op](x, y), z3.BitVecVal(1, 32), z3.BitVecVal(0, 32))
            else:
                values[dst] = BINARY[op](x, y)
        return prints + [values[k] for k in sorted(values) if not re.fullmatch(r"t[0-9]+", k)]

    # The concrete check already established identical output shapes and keys.
    a, b = evaluate(left), evaluate(right)
    solver = z3.Solver()
    solver.set(timeout=2000)
    solver.add(z3.Or(bad + [x != y for x, y in zip(a, b)]))
    status = solver.check()
    if status == z3.unsat:
        return True, "Z3 proved straight-line equivalence (32-bit)"
    if status == z3.unknown:
        return False, "Z3 inconclusive"
    return False, f"Z3 counterexample or unsafe division: {solver.model()}"


def verify(original, candidate):
    try:
        left, right = parse_tac(original), parse_tac(candidate)
        extra = right[2] - left[2]
        if extra:
            return False, f"new input: {sorted(extra)[0]}"
        for program in (left, right):
            check_definitions(program, left[2])
        names = sorted(left[2])
        cases = [dict.fromkeys(names, 0)]
        if names:
            cases.extend(dict.fromkeys(names, n) for n in (-1, 1, -(2**31), 2**31-1))
            rng = random.Random(42)
            cases.extend({k: rng.randint(-100, 100) for k in names} for _ in range(32))
        for case in cases:
            a, b = interpret_tac(left, case), interpret_tac(right, case)
            if a[0] != b[0]:
                return False, f"PRINT sequence differs for {case}"
            if a[1] != b[1]:
                return False, f"final named values differ for {case}"
        if not left[1]:
            if right[1]:
                return False, "candidate introduced control flow into straight-line TAC"
            return prove_straight_line(left, right)
        return True, f"CFG and bounded execution ({len(cases)} input cases)"
    except (ValueError, ArithmeticError, TimeoutError, KeyError) as error:
        return False, str(error)


def check_equivalence(original, candidate):
    return verify(original, candidate)[0]
