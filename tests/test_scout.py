import scout


def test_normalize_merchant():
    assert scout.normalize_merchant("No Frills") == "No Frills"
    assert scout.normalize_merchant("T&T Supermarket") == "T&T Supermarket"
    assert scout.normalize_merchant("Real Canadian Superstore") == "Superstore"
    assert scout.normalize_merchant("Unknown Hardware Store") is None


def test_parse_effective_price():
    assert scout.parse_effective_price(5.00, "2 for") == 2.50
    assert scout.parse_effective_price(9.00, "3/") == 3.00
    assert scout.parse_effective_price(4.49, None) == 4.49
    assert scout.parse_effective_price(0, None) is None


def test_normalize_unit_price():
    assert scout.normalize_unit_price(4.99, "Chicken Breast", "/lb") == (11.0, "$/kg")
    assert scout.normalize_unit_price(6.99, "Salted Butter 454g") == (15.4, "$/kg")
    assert scout.normalize_unit_price(6.19, "2% Milk 4L") == (1.55, "$/L")
    assert scout.normalize_unit_price(3.60, "Large Eggs 12 pk") == (0.3, "$/ea")
    assert scout.normalize_unit_price(4.80, "Grade A Eggs Dozen") == (0.4, "$/ea")


def test_evaluate_deal_verdict():
    assert scout.evaluate_deal_verdict(3.99, [])["code"] == "baseline"
    assert scout.evaluate_deal_verdict(3.49, [4.49, 4.99, 3.99])["code"] == "all_time_low"
    assert scout.evaluate_deal_verdict(3.90, [5.00, 5.00, 3.50])["code"] == "real_deal"
    assert scout.evaluate_deal_verdict(5.50, [4.50, 4.50, 4.50])["code"] == "fake_sale"


def test_compute_basket_summary():
    sample = [
        {"name": "Eggs", "offers": [{"merchant": "No Frills", "price": 3.49}, {"merchant": "Metro", "price": 4.99}]},
        {"name": "Milk", "offers": [{"merchant": "No Frills", "price": 5.89}, {"merchant": "Metro", "price": 6.29}]},
    ]
    ranking = scout.compute_basket_summary(sample)
    assert ranking[0]["merchant"] == "No Frills"
    assert ranking[0]["matched_items"] == 2
    assert ranking[0]["total_price"] == 9.38
