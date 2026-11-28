from benchmarks.bell import bell
from benchmarks.families import make_instance
from benchmarks.oracle import cvc5_sat
from smtsolver.polite import vsets


def main():
    """Print analytical Bell-number comparisons for UNSAT and SAT instances."""
    print("Familia UNSAT: arranjos que cada back-end precisa enumerar (analitico = Bell) e veredito do cvc5")
    print(f"{'k':>2} {'n':>2} {'|Vg|':>5} {'|Vr|':>5} {'Bell(Vg)':>12} {'Bell(Vr)':>10} {'razao':>9}  cvc5(unsat) cvc5(sat)")
    for k in (1, 2, 3, 4):
        for n in (0, 2, 4, 6):
            unsat_instance = make_instance(n, True, k)
            sat_instance = make_instance(n, False, k)
            vg, vr = vsets(unsat_instance)
            unsat_result = cvc5_sat(unsat_instance)
            sat_result = cvc5_sat(sat_instance)
            assert unsat_result is False and sat_result is True, (
                k, n, unsat_result, sat_result,
            )
            print(
                f"{k:>2} {n:>2} {len(vg):>5} {len(vr):>5} "
                f"{bell(len(vg)):>12} {bell(len(vr)):>10} "
                f"{bell(len(vg))/bell(len(vr)):>9.1f}  "
                f"{'unsat':>11} {'sat':>9}"
            )


if __name__ == "__main__":
    main()
