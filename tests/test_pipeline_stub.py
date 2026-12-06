from speech_feedback.pipeline import run_analysis


def test_pipeline_runs_end_to_end_on_stubs():
    out = run_analysis("fake.wav")
    assert out["result"]["indicator"] == "insufficient_evidence"
    assert set(out) == {"m2", "m3", "result"}
