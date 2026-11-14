"""Made to demonstrate that
1 - solver is in agreement with cvc5. 
2 - what changes when EUF is stably infinite
3 - is reproducible
"""

import subprocess, sys
 
STEPS = [
    ("unit tests",                      [sys.executable, "-m", "pytest", "-q"]),
    ("purification checks",             [sys.executable, "-m", "pytest", "-q", "test_purification.py"]),
    ("EUF examples vs cvc5",            [sys.executable, "validate_against_cvc5.py"]),
    ("datatypes vs cvc5 (random)",      [sys.executable, "validate_datatypes_cvc5.py"]),
    ("DPLL(T) random CNFs vs cvc5",     [sys.executable, "validate_dpllt_random.py"]),
    ("one instance, both back-ends",    [sys.executable, "try_one.py"]),
]
 
for name, cmd in STEPS:
    print(f"\n=== {name} ===", flush=True)
    if subprocess.run(cmd).returncode != 0:
        sys.exit(f"FAILED: {name}")
print("\nALL CHECKS PASSED")