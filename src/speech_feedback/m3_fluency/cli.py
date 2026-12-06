import argparse, json
from .fluency import analyse_fluency

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("audio")
    print(json.dumps(analyse_fluency(p.parse_args().audio), indent=2))
