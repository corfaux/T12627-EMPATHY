from speech_feedback.m4_calibration.thresholds import build_threshold_table
if __name__ == "__main__":
    build_threshold_table("data/logs/features.csv", "config/thresholds.json")
