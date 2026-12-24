import clv


def _row(p, imp, odds, pick="x"):
    return {"pick": pick, "p": p, "imp": imp, "odds": odds}


def test_ordinary_edge_is_no_bet():
    assert clv.bet_of([_row(0.65, 0.50, -110), _row(0.8183, 0.5835, -165)]) is None


def test_bet_when_blend_beats_the_price():
    q, need, ev = clv.bet_check(0.90, 0.49, 100)
    assert abs(q - 0.531) < 1e-9 and need == 0.5 and ev > 0
    # the best expected profit wins, not the biggest model edge
    assert clv.bet_of([_row(0.90, 0.49, 100, "a"), _row(0.93, 0.50, -110, "b")])["pick"] == "a"


def test_one_sided_price_is_never_a_bet():
    assert clv.bet_check(0.60, 0.40, 150) is None  # imp is just the price, DK's cut still inside


def test_saved_csv_strings_work():
    assert clv.bet_of([_row("0.90", "0.49", "100")]) and clv.bet_of([_row("0.9", "", "100")]) is None
    assert clv.bet_of([]) is None
