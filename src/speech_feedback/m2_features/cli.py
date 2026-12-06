import argparse, json
from .acoustic import analyse_audio

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("audio")
    p.add_argument("--hr")
    a = p.parse_args()
    print(json.dumps(analyse_audio(a.audio, hr_path=a.hr), indent=2))
