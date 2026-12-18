from model_core import PROP_P_CAP, line_probs, prop_pick_probs


def test_small_sample_is_skipped():
    assert prop_pick_probs(0.0, 0.5, 1) is None
    assert prop_pick_probs(0.5, 0.5, 4) is None


def test_zero_projection_is_capped():
    over, under, push = prop_pick_probs(0.0, 0.5, 20)
    assert under == PROP_P_CAP and over == 0.0 and push == 0.0


def test_normal_projection_unchanged():
    assert prop_pick_probs(0.34, 0.5, 32) == line_probs(0.34, 0.5)
