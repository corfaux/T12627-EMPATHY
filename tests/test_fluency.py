from speech_feedback.m3_fluency.fluency import count_fillers, words_per_minute


def test_count_fillers():
    assert count_fillers("Um, I think, uh, we should, you know, go", ["um", "uh", "you know"]) == 3


def test_wpm():
    assert words_per_minute(150, 60) == 150
    assert words_per_minute(10, 0) == 0
