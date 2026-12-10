from speech_feedback import contracts, pipeline
from speech_feedback.pipeline import run_analysis


def test_pipeline_runs_end_to_end_on_stubs(monkeypatch):
    # M2 is implemented and needs a real file; stub it so this test stays data-free.
    monkeypatch.setattr(pipeline, "analyse_audio", lambda path, hr_path=None: contracts.stub_m2(path))
    monkeypatch.setattr(pipeline, "analyse_fluency", lambda path: contracts.stub_m3(path))
    out = run_analysis("fake.wav")
    assert out["result"]["indicator"] == "insufficient_evidence"
    assert set(out) == {"m2", "m3", "result"}
    out = run_analysis("fake.wav", thresholds={})
