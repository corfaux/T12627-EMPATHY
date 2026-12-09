import argparse, json
from .indicator import decide
from .sample import SCENARIOS, DEMO_THRESHOLDS, DEMO_RUN

def _load(path):
    with open(path) as f:
        return json.load(f)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run M5 on M2/M3 JSON outputs, or on built-in demo scenarios.")
    p.add_argument("m2", nargs="?", help="path to M2 json")
    p.add_argument("m3", nargs="?", help="path to M3 json")
    p.add_argument("--thresholds")
    p.add_argument("--baseline")
    p.add_argument("--demo", action="store_true",
                   help="run the built-in 'high' and 'too_short' scenarios (no input files needed)")
    a = p.parse_args()

    baseline = _load(a.baseline) if a.baseline else None

    if a.demo:
        thresholds = _load(a.thresholds) if a.thresholds else DEMO_THRESHOLDS
        out = {name: decide(*SCENARIOS[name], thresholds=thresholds, baseline=baseline)
               for name in DEMO_RUN}
    elif a.m2 and a.m3:
        thresholds = _load(a.thresholds) if a.thresholds else None
        out = decide(_load(a.m2), _load(a.m3), thresholds=thresholds, baseline=baseline)
    else:
        p.error("provide both m2 and m3 json files, or use --demo")

    print(json.dumps(out, indent=2))