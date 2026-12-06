# 🛒 Grocery Scout (Toronto GTA)

**Smart weekly grocery flyer & unit-price tracker for Toronto (GTA) — compare No Frills, FreshCo, Food Basics, Walmart, Metro, Loblaws, Sobeys, Fortinos, T&T, Oceans, and Costco in one dashboard.**

## Features
- **100% Automated Weekly Flyer Refresh**: Runs every Thursday morning via GitHub Actions (`scout.py`) when GTA flyers drop.
- **Normalized Unit Prices**: Automatically converts `/lb`, `/kg`, `g`, `ml`, `L`, `2 for $X`, and `12 pk / dozen` into apples-to-apples `$/kg`, `$/L`, and `$/ea` prices.
- **Whole-Basket Store Ranking**: Add staples to **My Basket** to see which GTA store has the cheapest combined total this week.
- **Historical Deal Math**: Classifies flyer prices as `🔥 All-Time Low`, `✓ Real Deal`, `Typical Sale`, or `⚠️ Above Typical` ("fake sale").
- **Zero-Cost Custom Subdomain Ready**: Deploy `docs/` on Cloudflare Pages and attach `grocery.flyfarescout.com` (free SSL via Cloudflare DNS).

## Run Locally
```bash
# 1. Fetch this week's live Toronto GTA flyers -> docs/latest-deals.json
python scout.py M5V2T6

# 2. Run tests
python -m pytest -v
node tests/test_frontend.mjs
```

## Deploying to `grocery.flyfarescout.com`
1. Push this repo to GitHub and create a new **Cloudflare Pages** project pointing to `docs` as the build output directory.
2. In Cloudflare Pages → **Custom domains**, add `grocery.flyfarescout.com`.
3. *(Optional)* Run `supabase/schema.sql` in a Supabase project to enable multi-user watchlists and multi-week price history charts.
