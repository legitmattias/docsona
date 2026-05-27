from audience import compose_audience


def test_empty_returns_none():
    assert compose_audience([]) is None


def test_unknown_only_returns_none():
    assert compose_audience(["nonsense"]) is None


def test_single_criterion():
    out = compose_audience(["beginner"])
    assert out is not None
    assert "beginner programmer" in out


def test_multiple_criteria_joined():
    out = compose_audience(["beginner", "visual_learner"])
    assert "beginner programmer" in out
    assert "visual learner" in out
    assert ";" in out


def test_unknown_values_ignored():
    assert compose_audience(["beginner", "nonsense"]) == compose_audience(["beginner"])
