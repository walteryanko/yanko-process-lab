"""Check local algebraic claims with Z3 through its system C API.

Usage: python verify_smt.py > verification_smt.json
Each SMT-LIB instance asserts the negation of its claim.
No theorem about measures, dynamics or physical parameters is encoded here.
"""

import ctypes
import ctypes.util
import json
from pathlib import Path


def check_instances():
    library_path = ctypes.util.find_library("z3")
    if not library_path:
        raise RuntimeError("Install the Z3 shared library (libz3).")
    api = ctypes.CDLL(library_path)
    ptr = ctypes.c_void_p
    api.Z3_mk_config.restype = ptr
    api.Z3_mk_context.argtypes = [ptr]
    api.Z3_mk_context.restype = ptr
    api.Z3_del_config.argtypes = [ptr]
    api.Z3_del_context.argtypes = [ptr]
    api.Z3_get_full_version.restype = ctypes.c_char_p
    api.Z3_eval_smtlib2_string.argtypes = [ptr, ctypes.c_char_p]
    api.Z3_eval_smtlib2_string.restype = ctypes.c_char_p
    records = []
    for path in sorted(Path(__file__).with_name("smt").glob("*.smt2")):
        config = api.Z3_mk_config()
        ctx = api.Z3_mk_context(config)
        api.Z3_del_config(config)
        try:
            answer = api.Z3_eval_smtlib2_string(ctx, path.read_bytes()).decode().strip()
        finally:
            api.Z3_del_context(ctx)
        if answer != "unsat":
            raise AssertionError(f"{path.name}: {answer}")
        records.append({"file": path.name, "negated_statement": answer})
    if not records:
        raise RuntimeError("No SMT-LIB files were found.")
    return {"solver": api.Z3_get_full_version().decode(), "checks": records}


if __name__ == "__main__":
    print(json.dumps(check_instances(), indent=2))
