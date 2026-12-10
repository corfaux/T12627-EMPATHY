import argparse, json
from .fluency import analyse_fluency

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("audio", help="Path to the audio recording")

    args = p.parse_args()

    result = analyse_fluency(args.audio)

    print(json.dumps(result, indent=2))
