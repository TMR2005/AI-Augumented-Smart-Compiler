"""Specialize the fixed-size PolyBench/C loop nests for MiniC and native C."""
import itertools
import re
import tempfile
from pathlib import Path
from pycparser import c_ast, c_parser

from benchmarks.run import run

HERE = Path(__file__).resolve().parent
SIZE = 2
OUTPUTS = {"gemm": "C", "gemver": "w", "gesummv": "y", "symm": "C",
           "syr2k": "C", "syrk": "C", "trmm": "B", "2mm": "D", "3mm": "G",
           "atax": "y", "bicg": "s q", "doitgen": "A", "mvt": "x1 x2"}


def index(node, env):
    if isinstance(node, c_ast.ID):
        return env[node.name]
    if isinstance(node, c_ast.Constant):
        return int(node.value)
    if isinstance(node, c_ast.BinaryOp) and node.op == "+":
        return index(node.left, env) + index(node.right, env)
    raise ValueError(node)


def scalar(name, indices):
    return "v" + name + "".join(f"_{i}" for i in indices)


def expression(node, env):
    if isinstance(node, c_ast.Constant):
        return str(int(node.value))
    if isinstance(node, c_ast.BinaryOp) and node.op in ("+", "*", "-"):
        return f"({expression(node.left, env)} {node.op} {expression(node.right, env)})"
    subs = []
    while isinstance(node, c_ast.ArrayRef):
        subs.append(index(node.subscript, env))
        node = node.name
    if not isinstance(node, c_ast.ID):
        raise ValueError(node)
    return scalar(node.name, reversed(subs))


def lower(node, env):
    if isinstance(node, c_ast.Compound):
        for child in node.block_items:
            yield from lower(child, env)
    elif isinstance(node, c_ast.For):
        var = node.init.lvalue.name
        if (node.init.op != "=" or node.cond.left.name != var or node.cond.op not in ("<", "<=")
                or node.next.op not in ("++", "p++") or node.next.expr.name != var):
            raise ValueError("Unsupported loop")
        stop = index(node.cond.right, env) + (node.cond.op == "<=")
        for i in range(index(node.init.rvalue, env), stop):
            yield from lower(node.stmt, {**env, var: i})
    elif isinstance(node, c_ast.Assignment) and node.op in ("=", "+=", "*="):
        dst, rhs = expression(node.lvalue, env), expression(node.rvalue, env)
        if node.op != "=":
            rhs = f"{dst} {node.op[0]} {rhs}"
        yield f"    {dst} = {rhs};"
    else:
        raise ValueError(node)


def adapt(name):
    source = (HERE / "upstream" / f"{name}.c").read_text()
    kernel = source.split(f"void kernel_{name}(", 1)[1].split("\n}", 1)[0]
    signature, body = kernel.split("{", 1)
    dims = re.findall(r"\bint (\w+)", signature)
    arrays = re.findall(r"POLYBENCH_([123])D\((\w+),", signature)
    parameters = re.findall(r"DATA_TYPE (alpha|beta)", signature)
    native = ["#include <stdio.h>", "#define DATA_TYPE int", "#define SCALAR_VAL(x) ((int)(x))"]
    native += [f"#define _PB_{d.upper()} {SIZE}" for d in dims]
    native += ["int main(void) {"]
    mini = ["// Adapted PolyBench/C kernel. See ../upstream/LICENSE.txt"]
    for param, value in zip(parameters, (2, 3)):
        native.append(f"int {param} = {value};")
        mini.append(f"int v{param} = {value};")
    prints = {}
    for rank, array in arrays:
        native.append(f"int {array}" + f"[{SIZE}]" * int(rank) + ";")
        prints[array] = []
        for j, idx in enumerate(itertools.product(range(SIZE), repeat=int(rank))):
            value = 1 + (sum(map(ord, array)) + 3*j + j*j) % 7
            ref = array + "".join(f"[{i}]" for i in idx)
            var = scalar(array, idx)
            native.append(f"{ref} = {value};")
            mini.append(f"int {var} = {value};")
            prints[array].append((ref, var))
    # Two invocations retain data dependencies across iterations and avoid folding the kernel.
    native.extend(["for (int pass=0; pass<2; ++pass) {", body, "}"])
    if "DATA_TYPE temp2;" in body:
        mini.append("int vtemp2 = 0;")
    scop = body.split("#pragma scop")[1].split("#pragma endscop")[0]
    scop = re.sub(r"/\*.*?\*/", "", scop, flags=re.S).replace("SCALAR_VAL(0.0)", "0")
    ast = c_parser.CParser().parse("void f(void) {" + scop + "}").ext[0].body
    mini += ["int pass = 0;", "while (pass < 2) {"]
    mini.extend(lower(ast, {"_PB_" + d.upper(): SIZE for d in dims}))
    mini += ["    pass = pass + 1;", "}"]
    for output in OUTPUTS[name].split():
        for ref, var in prints[output]:
            native.append(f'printf("%d\\n", {ref});')
            mini.append(f"print({var});")
    native.append("return 0; }")
    return "\n".join(mini) + "\n", "\n".join(native) + "\n"


def reference(work, name, generate=False):
    mini, native = adapt(name)
    path = HERE / "programs" / f"{name}.mc"
    if generate:
        path.write_text(mini)
    if mini != path.read_text():
        raise ValueError(f"{name} differs from the adapter")
    (work / "ref.c").write_text(native)
    run("cc", "-O0", "-std=c11", "-fsanitize=undefined", "-fno-sanitize-recover=all",
        "-Wno-unknown-pragmas", "ref.c", "-o", "ref", cwd=work)
    return list(map(int, run(work / "ref", cwd=work).split()))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for name in OUTPUTS:
            print(name, reference(Path(tmp), name, generate=True))
