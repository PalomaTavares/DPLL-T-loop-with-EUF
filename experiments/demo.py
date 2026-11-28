"""Made to demonstrate that
1 - solver is in agreement with cvc5. 
2 - what changes when EUF is stably infinite
3 - is reproducible
"""

import subprocess, sys
 
STEPS = [
    ("unit tests",                      [sys.executable, "-m", "pytest", "-q"]),
    ("purification checks",             [sys.executable, "-m", "pytest", "-q", "tests/test_purification.py"]),
    ("EUF examples vs cvc5",            [sys.executable, "-m", "validation.against_cvc5"]),
    ("datatypes vs cvc5 (random)",      [sys.executable, "-m", "validation.datatypes_cvc5"]),
    ("DPLL(T) random CNFs vs cvc5",     [sys.executable, "-m", "validation.dpllt_random"]),
    ("one instance, both back-ends",    [sys.executable, "-m", "experiments.try_one"]),
]
 
for name, cmd in STEPS:
    print(f"\n=== {name} ===", flush=True)
    if subprocess.run(cmd).returncode != 0:
        sys.exit(f"FAILED: {name}")
print("\nALL CHECKS PASSED")