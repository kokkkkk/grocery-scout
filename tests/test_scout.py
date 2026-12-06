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


def test_parse_postal_codes():
    assert scout.parse_postal_codes(None) == scout.DEFAULT_GTA_POSTAL_CODES
    assert scout.parse_postal_codes("m5v 2t6, M2N5S2, m5v2t6") == ["M5V2T6", "M2N5S2"]
    assert scout.parse_postal_codes(["M1P4P5", "L5B3C2"]) == ["M1P4P5", "L5B3C2"]
    assert scout.parse_postal_codes("invalid") == scout.DEFAULT_GTA_POSTAL_CODES


def test_fetch_flipp_offers_multi_merges_and_dedupes(monkeypatch):
    def fake_fetch(query, postal_code):
        if postal_code == "M5V2T6":
            return [
                {"merchant": "No Frills", "item_name": "Large Eggs 12 pk", "price": 3.49, "unit_price": 0.29, "unit_label": "$/ea"},
                {"merchant": "Metro", "item_name": "Large Eggs 12 pk", "price": 4.99, "unit_price": 0.42, "unit_label": "$/ea"},
            ]
        if postal_code == "L3R0B8":
            return [
                {"merchant": "No Frills", "item_name": "Large Eggs 12 pk", "price": 3.49, "unit_price": 0.29, "unit_label": "$/ea"},
                {"merchant": "T&T Supermarket", "item_name": "Large Eggs 12 pk", "price": 3.29, "unit_price": 0.27, "unit_label": "$/ea"},
            ]
        raise RuntimeError("transient network error")

    monkeypatch.setattr(scout, "fetch_flipp_offers", fake_fetch)
    merged = scout.fetch_flipp_offers_multi("large eggs", ["M5V2T6", "L3R0B8", "L5B3C2"], delay_seconds=0)
    assert len(merged) == 3
    assert merged[0]["merchant"] == "T&T Supermarket"
    assert [o["merchant"] for o in merged] == ["T&T Supermarket", "No Frills", "Metro"]
    no_frills = [o for o in merged if o["merchant"] == "No Frills"][0]
    assert set(no_frills["areas"]) == {"downtown", "markham"}


def test_compute_verdict_with_d1():
    recorded = []

    class FakeD1:
        def get_past_weekly_best_prices(self, staple_name, before_week_date):
            return [0.42, 0.37]

        def record_weekly_offers(self, week_date, staple_name, query, offers, recorded_at):
            recorded.append((week_date, staple_name, len(offers)))
            return len(offers)

    offers = [{"merchant": "Fortinos", "item_name": "Large Eggs 12 pk", "price": 3.49, "unit_price": 0.29, "unit_label": "$/ea", "areas": ["downtown"]}]
    verdict = scout.compute_verdict_with_d1(FakeD1(), "Large Eggs (12 pk)", "large eggs", offers, "2026-12-05", "2026-12-05T20:00:00Z")
    assert verdict["code"] == "all_time_low"
    assert verdict["weeks_tracked"] == 3
    assert recorded == [("2026-12-05", "Large Eggs (12 pk)", 1)]


def test_is_offer_relevant_filters_pet_food_seeds_and_snacks():
    by_name = {s["name"]: s for s in scout.DEFAULT_TORONTO_STAPLES}
    assert not scout.is_offer_relevant({"item_name": "Caledon Farms Plaque Buster Bacon Dental Treats 55 Count"}, by_name["Bacon"])
    assert scout.is_offer_relevant({"item_name": "Great Value Thick Sliced Naturally Smoked Bacon"}, by_name["Bacon"])
    assert not scout.is_offer_relevant({"item_name": "Tourne-Sol Striped German Orange Tomato 50 Pack"}, by_name["Tomatoes"])
    assert scout.is_offer_relevant({"item_name": "Roma Tomatoes"}, by_name["Tomatoes"])
    assert not scout.is_offer_relevant({"item_name": "Cinnamon Toast Crunch Strawberry Toast Crunch"}, by_name["Strawberries"])
    assert not scout.is_offer_relevant({"item_name": "Fruitopia Blueberry Watermelon 1.75L"}, by_name["Blueberries"])
