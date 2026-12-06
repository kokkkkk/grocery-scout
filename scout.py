"""Grocery Scout (Toronto GTA) — Weekly Flyer & Unit-Price Tracker."""

import json
import os
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from typing import Optional

import requests

FLIPP_SEARCH_URL = "https://backflipp.wishabi.com/flipp/items/search"
DEFAULT_POSTAL_CODE = "M5V2T6"
GTA_AREAS: list[dict] = [
    {"id": "downtown", "label": "Downtown Toronto", "postal": "M5V2T6"},
    {"id": "north_york", "label": "North York", "postal": "M2N5S2"},
    {"id": "scarborough", "label": "Scarborough", "postal": "M1P4P5"},
    {"id": "mississauga", "label": "Mississauga / Etobicoke", "postal": "L5B3C2"},
    {"id": "markham", "label": "Markham / York Region", "postal": "L3R0B8"},
]
POSTAL_TO_AREA: dict[str, str] = {a["postal"]: a["id"] for a in GTA_AREAS}
DEFAULT_GTA_POSTAL_CODES: list[str] = [a["postal"] for a in GTA_AREAS]

# Major Toronto / GTA grocery chains we prioritize
GTA_GROCERS: dict[str, str] = {
    "no frills": "No Frills",
    "freshco": "FreshCo",
    "food basics": "Food Basics",
    "walmart": "Walmart",
    "metro": "Metro",
    "loblaws": "Loblaws",
    "sobeys": "Sobeys",
    "real canadian superstore": "Superstore",
    "superstore": "Superstore",
    "farm boy": "Farm Boy",
    "t&t": "T&T Supermarket",
    "costco": "Costco",
    "fortinos": "Fortinos",
    "longo": "Longo's",
    "nations": "Nations",
    "oceans": "Oceans",
    "shoppers drug mart": "Shoppers Drug Mart",
    "rexall": "Rexall",
    "giant tiger": "Giant Tiger",
}

GLOBAL_EXCLUDE_KEYWORDS: tuple[str, ...] = (
    "dog", "cat", "pet", "puppy", "kitten", "dental treat", "plaque", "kibble",
    "litter", "bird seed", "seed", "seeds", "tourne-sol", "planter", "garden",
    "baby food", "baby gourmet", "wafer", "wafers", "purée", "puree", "pouch", "toddler", "infant", "formula",
    "gummy", "gummies", "gum", "mentos", "vitamin", "supplement", "capsule", "tablet", "yummi bears",
    "lunchmate", "lunchables",
)

BEVERAGE_SNACK_EXCLUDES: tuple[str, ...] = (
    "juice", "drink", "beverage", "water", "sparkling", "fruitopia", "ocean spray", "sunrype", "nectar", "punch",
    "cereal", "granola", "crunch", "toast crunch", "bar", "bars", "cookie", "cookies", "cake",
    "pie", "muffin", "muffins", "donut", "donuts", "bagel", "bagels", "scone", "scones",
    "candy", "chocolate", "hershey", "kisses", "jam", "jelly", "preserve", "syrup", "dip",
    "sauce", "dressing", "ice cream", "sorbet", "smoothie", "yogurt", "tea", "chips",
    "crackers", "popcorn", "pretzel", "pudding", "pancake", "waffle", "shake",
)

DEFAULT_TORONTO_STAPLES: list[dict] = [
    # Dairy & Eggs
    {"name": "Large Eggs (12 pk)", "query": "large eggs", "category": "Dairy & Eggs",
     "exclude": ("chocolate", "kinder", "cadbury", "easter", "noodle", "roll", "salad", "sandwich", "mcgriddle", "bagel", "bites", "liquid", "wrap")},
    {"name": "Milk (2L / 4L)", "query": "milk 4L", "category": "Dairy & Eggs",
     "exclude": ("almond", "oat", "soy", "coconut", "condensed", "evaporated", "powder", "chocolate bar", "cookie", "bath", "body", "lotion")},
    {"name": "Butter (454g)", "query": "butter 454g", "category": "Dairy & Eggs",
     "exclude": ("peanut", "almond", "cashew", "plant", "dairy free", "vegan", "margarine", "cookie", "popcorn", "chicken", "squash", "lettuce", "croissant", "tart", "candy", "toffee", "oil")},
    {"name": "Greek Yogurt", "query": "greek yogurt", "category": "Dairy & Eggs",
     "exclude": ("frozen", "sorbet", "bar", "bars", "ice cream", "dip", "dressing", "pretzel", "raisin", "almond", "drinkable", "smoothie", "crunch")},
    {"name": "Cheddar Cheese", "query": "cheddar cheese", "category": "Dairy & Eggs",
     "exclude": ("nachos", "pepperoni", "combo", "cracker", "chips", "puffs", "popcorn", "soup", "mac", "pasta", "sauce", "dip", "pretzel", "goldfish", "cheez", "bread", "bun", "bagel", "sausage", "burger", "pizza", "broccoli", "nothing but cheese", "perogies", "perogy", "pierogi")},
    # Meat & Seafood
    {"name": "Chicken Breast", "query": "fresh chicken breast", "category": "Meat & Seafood",
     "exclude": ("nugget", "strip", "finger", "burger", "patty", "soup", "broth", "noodle", "pot pie", "pizza", "salad", "wrap", "sandwich", "wings", "canned", "flaked", "deli", "smoked", "oven roasted", "sliced", "shaved", "bites", "taquito")},
    {"name": "Chicken Thighs", "query": "chicken thighs", "category": "Meat & Seafood",
     "exclude": ("soup", "broth", "noodle", "sauce", "seasoning")},
    {"name": "Lean Ground Beef", "query": "lean ground beef", "category": "Meat & Seafood",
     "exclude": ("seasoning", "mix", "helper", "soup", "noodle", "sauce", "burrito", "lasagna", "pizza", "jerky", "plant", "beyond", "impossible")},
    {"name": "Pork Chops", "query": "pork chops", "category": "Meat & Seafood",
     "exclude": ("seasoning", "mix", "sauce", "gravy", "soup", "beans")},
    {"name": "Atlantic Salmon", "query": "salmon fillet", "category": "Meat & Seafood",
     "exclude": ("canned", "flaked", "pouch", "paté", "pate", "cream cheese", "dip", "soup", "chowder", "jerky", "smoked")},
    {"name": "Bacon", "query": "sliced bacon", "category": "Meat & Seafood",
     "exclude": ("treat", "treats", "bits", "dip", "dressing", "chips", "soup", "beans", "mac", "burger", "sausage", "pizza", "burrito", "wrap", "sandwich", "seasoning", "jerky", "cracker", "cheddar", "quiche", "perogies", "potato")},
    {"name": "Tofu", "query": "firm tofu", "category": "Meat & Seafood",
     "exclude": ("fish", "soup", "miso", "noodle", "sauce")},
    # Produce
    {"name": "Strawberries", "query": "strawberries", "category": "Produce",
     "exclude": BEVERAGE_SNACK_EXCLUDES + ("milk", "cream", "cheesecake", "shortcake", "frozen")},
    {"name": "Blueberries", "query": "blueberries", "category": "Produce",
     "exclude": BEVERAGE_SNACK_EXCLUDES + ("oatmeal", "frozen")},
    {"name": "Bananas", "query": "bananas", "category": "Produce",
     "exclude": BEVERAGE_SNACK_EXCLUDES + ("bread", "pepper", "peppers", "nut", "foster", "cream", "leaves", "leaf", "frozen")},
    {"name": "Avocados", "query": "avocados", "category": "Produce",
     "exclude": ("oil", "mayo", "mayonnaise", "dressing", "dip", "guacamole", "chips", "toast", "shampoo", "conditioner", "lotion", "mask", "soap")},
    {"name": "Broccoli", "query": "broccoli crowns", "category": "Produce",
     "exclude": ("soup", "cheddar", "cheese", "pasta", "noodle", "rice", "pizza", "quiche", "sauce", "dip")},
    {"name": "Apples", "query": "apples", "category": "Produce",
     "exclude": BEVERAGE_SNACK_EXCLUDES + ("cider", "vinegar", "crisp", "strudel", "turnover", "butter", "cinnamon", "caramel")},
    {"name": "Tomatoes", "query": "tomatoes", "category": "Produce",
     "exclude": ("soup", "sauce", "paste", "ketchup", "salsa", "juice", "clamato", "canned", "diced", "crushed", "stewed", "chips", "crackers", "seasoning", "dressing", "bisque", "pasta", "ravioli", "sun-dried", "sundried", "pickled", "beans")},
    {"name": "Baby Spinach", "query": "spinach", "category": "Produce",
     "exclude": ("dip", "pasta", "ravioli", "tortellini", "pizza", "quiche", "wrap", "feta", "artichoke", "soup", "lasagna", "cannelloni", "canned")},
    # Pantry & Bakery
    {"name": "Jasmine Rice", "query": "jasmine rice", "category": "Pantry & Bakery",
     "exclude": ("cracker", "chips", "cake", "milk", "pudding", "vinegar", "noodle", "bowl", "cup")},
    {"name": "Olive Oil", "query": "extra virgin olive oil", "category": "Pantry & Bakery",
     "exclude": ("mayo", "mayonnaise", "chips", "crackers", "tuna", "sardines", "soap", "shampoo", "lotion", "dressing", "margarine", "spread", "hummus", "bread")},
    {"name": "Pasta", "query": "pasta", "category": "Pantry & Bakery",
     "exclude": ("sauce", "salad", "soup", "frozen", "entree", "bowl", "ravioli", "lasagna")},
    {"name": "Bread", "query": "sliced bread", "category": "Pantry & Bakery",
     "exclude": ("crumb", "crumbs", "stick", "sticks", "pudding", "mix", "maker", "knife", "box", "toaster", "garlic bread")},
    {"name": "Oatmeal / Oats", "query": "rolled oats", "category": "Pantry & Bakery",
     "exclude": ("cookie", "cookies", "bar", "bars", "granola bar", "bread", "milk", "beverage", "cream", "lotion", "shampoo", "soap", "muffin")},
    {"name": "Coffee", "query": "ground coffee", "category": "Pantry & Bakery",
     "exclude": ("creamer", "whitener", "cake", "candy", "ice cream", "yogurt", "mug", "filter", "maker", "table", "syrup")},
    # Household
    {"name": "Paper Towels", "query": "paper towel", "category": "Household",
     "exclude": ("holder", "dispenser", "wipe", "wipes", "facial", "napkin", "bathroom tissue", "toilet")},
    {"name": "Laundry Detergent", "query": "laundry detergent", "category": "Household",
     "exclude": ("sheet", "sheets", "softener", "booster", "bleach", "stain", "dryer", "toilet", "dish")},
]


def normalize_merchant(raw_name: str) -> Optional[str]:
    lower = str(raw_name or "").strip().lower()
    if not lower:
        return None
    for key, canonical in GTA_GROCERS.items():
        if key in lower:
            return canonical
    return None


def parse_effective_price(
    current_price,
    pre_price_text: Optional[str] = None,
) -> Optional[float]:
    """Handle multi-buy pricing like pre_price_text='2 for' with current_price=5.00 -> 2.50."""
    try:
        price = float(current_price)
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None

    pre = str(pre_price_text or "").strip().lower()
    m = re.search(r"(\d+)\s*(?:for\b|/|x\b)", pre)
    if m:
        qty = int(m.group(1))
        if 2 <= qty <= 12:
            return round(price / qty, 2)
    return round(price, 2)


def normalize_unit_price(
    price: float,
    item_name: str,
    post_price_text: Optional[str] = None,
) -> tuple[Optional[float], Optional[str]]:
    """
    Normalize flyer price into standard comparable units:
      - Weight -> $/kg (and $/100g equivalent)
      - Volume -> $/L
      - Count (e.g. 12 pk / dozen) -> $/ea
    """
    text = f"{item_name or ''} {post_price_text or ''}".lower()

    # Direct per-lb or per-kg pricing (e.g. "$4.99 /lb" or "$10.99 /kg")
    if re.search(r"(?:/|\bper\s+)lb\b|\blb\.\b", text):
        return round(price * 2.20462, 2), "$/kg"
    if re.search(r"(?:/|\bper\s+)kg\b", text):
        return round(price, 2), "$/kg"
    if re.search(r"(?:/|\bper\s+)100\s*g\b", text):
        return round(price * 10.0, 2), "$/kg"

    # Explicit weight in kg (e.g. "1.5 kg", "8kg")
    m_kg = re.search(r"(\d+(?:\.\d+)?)\s*kg\b", text)
    if m_kg:
        kg = float(m_kg.group(1))
        if 0.05 <= kg <= 50:
            return round(price / kg, 2), "$/kg"

    # Explicit weight in lb (e.g. "2 lb", "1.5 lbs")
    m_lb = re.search(r"(\d+(?:\.\d+)?)\s*(?:lb|lbs)\b", text)
    if m_lb:
        kg = float(m_lb.group(1)) * 0.453592
        if 0.05 <= kg <= 50:
            return round(price / kg, 2), "$/kg"

    # Explicit weight in grams (e.g. "454g", "500 g")
    m_g = re.search(r"(\d+(?:\.\d+)?)\s*g\b", text)
    if m_g:
        grams = float(m_g.group(1))
        if 20 <= grams <= 25000:
            return round(price / (grams / 1000.0), 2), "$/kg"

    # Explicit volume in L (e.g. "4 L", "2L", "1.5L")
    m_l = re.search(r"(\d+(?:\.\d+)?)\s*l\b", text)
    if m_l:
        liters = float(m_l.group(1))
        if 0.1 <= liters <= 30:
            return round(price / liters, 2), "$/L"

    # Explicit volume in ml (e.g. "750 ml", "500ml")
    m_ml = re.search(r"(\d+(?:\.\d+)?)\s*ml\b", text)
    if m_ml:
        liters = float(m_ml.group(1)) / 1000.0
        if 0.05 <= liters <= 30:
            return round(price / liters, 2), "$/L"

    # Pack counts (e.g. "12 pk", "18 pack", "dozen")
    if "dozen" in text:
        return round(price / 12.0, 2), "$/ea"
    m_pk = re.search(r"(\d+)\s*(?:pk|pack|ct|count|'s)\b", text)
    if m_pk:
        cnt = int(m_pk.group(1))
        if 2 <= cnt <= 100:
            return round(price / cnt, 2), "$/ea"

    return round(price, 2), "$/ea"


def fetch_flipp_offers(query: str, postal_code: str = DEFAULT_POSTAL_CODE) -> list[dict]:
    """Fetch live GTA flyer offers from Flipp for a search query."""
    clean_postal = re.sub(r"[^A-Z0-9]", "", str(postal_code or DEFAULT_POSTAL_CODE).upper())
    if len(clean_postal) < 6:
        clean_postal = DEFAULT_POSTAL_CODE

    resp = requests.get(
        FLIPP_SEARCH_URL,
        params={"locale": "en-ca", "postal_code": clean_postal, "q": query},
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GroceryScout/1.0"},
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()

    offers = []
    seen = set()

    def _collect(raw_items, is_ecom: bool = False):
        for item in raw_items or []:
            if not isinstance(item, dict):
                continue
            merchant = normalize_merchant(item.get("merchant_name") or item.get("merchant"))
            if not merchant:
                continue
            name = str(item.get("name") or "").strip()
            if not name:
                continue
            eff_price = parse_effective_price(item.get("current_price"), item.get("pre_price_text"))
            if eff_price is None:
                continue

            unit_price, unit_label = normalize_unit_price(eff_price, name, item.get("post_price_text"))
            dedupe_key = (merchant, name.lower(), eff_price)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            offers.append({
                "merchant": merchant,
                "item_name": name,
                "price": eff_price,
                "raw_price": float(item["current_price"]),
                "original_price": float(item["original_price"]) if item.get("original_price") else None,
                "pre_price_text": item.get("pre_price_text"),
                "post_price_text": item.get("post_price_text"),
                "unit_price": unit_price,
                "unit_label": unit_label,
                "is_flyer": (not is_ecom) and (item.get("item_type") != "ecom"),
                "sale_story": item.get("sale_story") or None,
                "valid_from": item.get("valid_from"),
                "valid_to": item.get("valid_to"),
                "image_url": item.get("clean_image_url") or item.get("clipping_image_url") or item.get("image_url"),
            })

    _collect(data.get("items"), is_ecom=False)
    _collect(data.get("ecom_items"), is_ecom=True)

    # Sort by normalized unit_price first, then raw price
    offers.sort(key=lambda o: (o["unit_price"] if o["unit_price"] is not None else 999999, o["price"]))
    return offers


def parse_postal_codes(raw) -> list[str]:
    """Parse a string or iterable of Canadian postal codes (with or without internal spaces)."""
    if raw is None:
        return list(DEFAULT_GTA_POSTAL_CODES)
    if isinstance(raw, str):
        text = raw
    else:
        text = ",".join(str(item or "") for item in raw)

    codes: list[str] = []
    seen: set[str] = set()
    for match in re.findall(r"[A-Z]\d[A-Z]\s*\d[A-Z]\d", text.upper()):
        code = re.sub(r"\s+", "", match)
        if code not in seen:
            seen.add(code)
            codes.append(code)
    return codes or list(DEFAULT_GTA_POSTAL_CODES)


def is_offer_relevant(offer: dict, staple: Optional[dict] = None) -> bool:
    """Filter out pet food, seeds, supplements, baby food, and unrelated flavoured snacks."""
    name = str(offer.get("item_name") or "").lower()
    if not name:
        return False
    for bad in GLOBAL_EXCLUDE_KEYWORDS:
        if re.search(rf"\b{re.escape(bad)}\b", name):
            return False
    if staple:
        if staple.get("category") == "Produce" and offer.get("unit_label") == "$/L":
            return False
        for bad in staple.get("exclude") or ():
            if re.search(rf"\b{re.escape(bad)}\b", name):
                return False
    return True


def fetch_flipp_offers_multi(
    query: str,
    postal_codes: list[str],
    delay_seconds: float = 0.2,
    staple: Optional[dict] = None,
) -> list[dict]:
    """Fetch and merge deduplicated GTA flyer offers across multiple postal codes, tagging areas."""
    codes = parse_postal_codes(postal_codes)
    merged: list[dict] = []
    by_key: dict[tuple, dict] = {}
    last_err: Optional[Exception] = None

    for idx, code in enumerate(codes):
        area_id = POSTAL_TO_AREA.get(code, code[:3].lower())
        try:
            offers = fetch_flipp_offers(query, postal_code=code)
        except Exception as e:
            last_err = e
            print(f"[Warn] Postal {code} failed for '{query}': {type(e).__name__}: {e}")
            continue
        for offer in offers:
            if not is_offer_relevant(offer, staple=staple):
                continue
            dedupe_key = (offer["merchant"], str(offer["item_name"]).lower(), offer["price"])
            if dedupe_key in by_key:
                if area_id not in by_key[dedupe_key]["areas"]:
                    by_key[dedupe_key]["areas"].append(area_id)
                continue
            tagged = dict(offer)
            tagged["areas"] = [area_id]
            by_key[dedupe_key] = tagged
            merged.append(tagged)
        if delay_seconds > 0 and idx < len(codes) - 1:
            time.sleep(delay_seconds)

    if not merged and last_err is not None:
        raise last_err

    merged.sort(key=lambda o: (o["unit_price"] if o["unit_price"] is not None else 999999, o["price"]))
    return merged


def evaluate_deal_verdict(current_price: float, past_prices: list[float]) -> dict:
    """Classify a weekly flyer price as All-Time Low, Real Deal, Typical, or Above Typical."""
    if not past_prices:
        return {"code": "baseline", "label": "First check", "avg": None, "low": None}

    avg = statistics.mean(past_prices)
    low = min(past_prices)
    if current_price <= low:
        return {"code": "all_time_low", "label": "🔥 All-Time Low", "avg": round(avg, 2), "low": round(low, 2)}
    if current_price <= avg * 0.88:
        return {"code": "real_deal", "label": "✓ Real Deal", "avg": round(avg, 2), "low": round(low, 2)}
    if current_price >= avg * 1.08:
        return {"code": "fake_sale", "label": "⚠️ Above Typical", "avg": round(avg, 2), "low": round(low, 2)}
    return {"code": "typical", "label": "Typical Sale", "avg": round(avg, 2), "low": round(low, 2)}


def compute_basket_summary(staple_results: list[dict]) -> list[dict]:
    """Rank GTA grocers by how many tracked staples they have on flyer and estimated basket total."""
    by_store: dict[str, list[dict]] = {}
    for s in staple_results:
        best_per_store: dict[str, dict] = {}
        for o in s.get("offers") or []:
            m = o["merchant"]
            if m not in best_per_store or o["price"] < best_per_store[m]["price"]:
                best_per_store[m] = o
        for m, offer in best_per_store.items():
            by_store.setdefault(m, []).append({"staple": s["name"], "price": offer["price"]})

    ranking = []
    for merchant, items in by_store.items():
        ranking.append({
            "merchant": merchant,
            "matched_items": len(items),
            "total_price": round(sum(i["price"] for i in items), 2),
            "items": items,
        })
    ranking.sort(key=lambda r: (-r["matched_items"], r["total_price"]))
    return ranking


def build_item_key(postal_code: str, query: str) -> str:
    fsa = re.sub(r"[^A-Z0-9]", "", str(postal_code or DEFAULT_POSTAL_CODE).upper())[:3] or "M5V"
    norm_q = re.sub(r"[^a-z0-9]+", "-", str(query or "").strip().lower()).strip("-")
    return f"GTA|{fsa}|{norm_q}"


D1_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS price_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  week_date TEXT NOT NULL,
  staple_name TEXT NOT NULL,
  query TEXT NOT NULL,
  merchant TEXT NOT NULL,
  item_name TEXT NOT NULL,
  price REAL NOT NULL,
  unit_price REAL,
  unit_label TEXT,
  areas TEXT,
  recorded_at TEXT NOT NULL,
  UNIQUE(week_date, staple_name, merchant, item_name)
);
CREATE INDEX IF NOT EXISTS idx_price_history_staple_week
  ON price_history (staple_name, week_date);
"""


class CloudflareD1Client:
    """Minimal REST client for storing private weekly grocery price history in Cloudflare D1."""

    def __init__(self, account_id: str, database_id: str, api_token: str):
        self.account_id = account_id.strip()
        self.database_id = database_id.strip()
        self.api_token = api_token.strip()
        self.endpoint = (
            f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}"
            f"/d1/database/{self.database_id}/query"
        )

    @classmethod
    def from_env(cls) -> Optional["CloudflareD1Client"]:
        account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        database_id = os.environ.get("CLOUDFLARE_D1_DATABASE_ID", "").strip()
        api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
        if account_id and database_id and api_token:
            return cls(account_id, database_id, api_token)
        return None

    def query(self, sql: str, params: Optional[list] = None) -> list[dict]:
        body: dict = {"sql": sql}
        if params is not None:
            body["params"] = params
        resp = requests.post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json",
            },
            json=body,
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("success"):
            raise RuntimeError(f"Cloudflare D1 query failed: {data.get('errors')}")
        results = data.get("result") or []
        if results and isinstance(results[0], dict):
            return results[0].get("results") or []
        return []

    def ensure_schema(self) -> None:
        self.query(D1_SCHEMA_SQL)

    def record_weekly_offers(
        self,
        week_date: str,
        staple_name: str,
        query: str,
        offers: list[dict],
        recorded_at: str,
    ) -> int:
        saved = 0
        for offer in offers:
            self.query(
                """
                INSERT OR REPLACE INTO price_history
                  (week_date, staple_name, query, merchant, item_name, price, unit_price, unit_label, areas, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    week_date,
                    staple_name,
                    query,
                    offer["merchant"],
                    offer["item_name"],
                    float(offer["price"]),
                    float(offer["unit_price"]) if offer.get("unit_price") is not None else None,
                    offer.get("unit_label"),
                    ",".join(offer.get("areas") or []),
                    recorded_at,
                ],
            )
            saved += 1
        return saved

    def get_past_weekly_best_prices(self, staple_name: str, before_week_date: str) -> list[float]:
        rows = self.query(
            """
            SELECT week_date, MIN(COALESCE(unit_price, price)) AS best_metric
            FROM price_history
            WHERE staple_name = ? AND week_date < ?
            GROUP BY week_date
            ORDER BY week_date ASC
            """,
            [staple_name, before_week_date],
        )
        return [float(r["best_metric"]) for r in rows if r.get("best_metric") is not None]


def compute_verdict_with_d1(
    d1: Optional[CloudflareD1Client],
    staple_name: str,
    query: str,
    offers: list[dict],
    week_date: str,
    recorded_at: str,
) -> dict:
    """Save offers privately to D1 (when configured) and return a summary deal verdict."""
    best = offers[0] if offers else None
    if not best:
        return {"code": "none", "label": "No flyer deal", "avg": None, "low": None, "weeks_tracked": 0}

    metric = float(best["unit_price"] if best.get("unit_price") is not None else best["price"])
    past_prices: list[float] = []
    if d1 is not None:
        try:
            past_prices = d1.get_past_weekly_best_prices(staple_name, before_week_date=week_date)
            d1.record_weekly_offers(week_date, staple_name, query, offers[:15], recorded_at)
        except Exception as e:
            print(f"[Warn] D1 sync failed for '{staple_name}': {type(e).__name__}: {e}")

    verdict = evaluate_deal_verdict(metric, past_prices)
    verdict["weeks_tracked"] = len(past_prices) + 1
    return verdict


def run_weekly_scout(
    postal_code: Optional[str] = None,
    output_json: str = "docs/latest-deals.json",
    postal_codes: Optional[list[str]] = None,
    d1_client: Optional[CloudflareD1Client] = None,
):
    """Fetch weekly Toronto GTA flyer deals across one or more postal codes, store private history in D1, and write snapshot JSON."""
    codes = parse_postal_codes(postal_codes if postal_codes is not None else postal_code)
    now = datetime.now(timezone.utc)
    checked_at = now.isoformat()
    week_date = now.strftime("%Y-%m-%d")

    d1 = d1_client if d1_client is not None else CloudflareD1Client.from_env()
    if d1 is not None:
        try:
            d1.ensure_schema()
            print(f"[D1] Connected to Cloudflare D1 database {d1.database_id}")
        except Exception as e:
            print(f"[Warn] Could not initialize D1 schema: {type(e).__name__}: {e}")
            d1 = None
    else:
        print("[Info] Cloudflare D1 env vars not set; skipping private history DB write.")

    results = []
    for staple in DEFAULT_TORONTO_STAPLES:
        try:
            offers = fetch_flipp_offers_multi(staple["query"], postal_codes=codes, staple=staple)
            best = offers[0] if offers else None
            verdict = compute_verdict_with_d1(
                d1, staple["name"], staple["query"], offers, week_date, checked_at
            )
            results.append({
                "name": staple["name"],
                "query": staple["query"],
                "category": staple["category"],
                "item_key": build_item_key(codes[0] if len(codes) == 1 else "ALL", staple["query"]),
                "cheapest": best,
                "verdict": verdict,
                "offers": offers[:15],
            })
            if best:
                print(
                    f"[OK] {staple['name']}: {best['merchant']} ${best['price']:.2f} "
                    f"({best['unit_price']:.2f} {best['unit_label']}) [{verdict['label']}] — {len(offers)} GTA offers"
                )
            else:
                print(f"[Info] {staple['name']}: 0 matching GTA flyer offers this week")
            time.sleep(0.3)  # polite pacing
        except Exception as e:
            print(f"[Warn] Failed fetching '{staple['name']}': {type(e).__name__}: {e}")

    payload = {
        "region": "Toronto (GTA)",
        "postal_code": ", ".join(codes),
        "postal_codes": codes,
        "areas": GTA_AREAS,
        "updated_at": checked_at,
        "staples": results,
        "basket_ranking": compute_basket_summary(results),
    }

    os.makedirs(os.path.dirname(output_json) or ".", exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"[Done] Wrote {len(results)} staples ({len(codes)} postal codes) to {output_json}")
    return payload


if __name__ == "__main__":
    raw_codes = os.environ.get("POSTAL_CODES") or os.environ.get("POSTAL_CODE")
    if len(sys.argv) >= 2 and any(a.strip() for a in sys.argv[1:]):
        raw_codes = sys.argv[1:]
    run_weekly_scout(postal_codes=parse_postal_codes(raw_codes))
