"""Generates the seeded synthetic benchmark into traces/labeled/benchmark/."""

from pathlib import Path

from euler.benchmark import build, verify

OUT_DIR = Path(__file__).parents[1] / "traces" / "labeled" / "benchmark"


def main() -> None:
    cases = build()
    for case in cases:
        verify(case)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for case in cases:
        path = OUT_DIR / f"{case.trace.run_id}.json"
        path.write_text(case.model_dump_json(indent=2))
    print(f"Wrote {len(cases)} verified traces to {OUT_DIR}")


if __name__ == "__main__":
    main()
