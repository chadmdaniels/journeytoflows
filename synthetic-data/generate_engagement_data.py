#!/usr/bin/env python3
"""
Synthetic engagement data generator for Salesforce Data Cloud demos.

Purpose
-------
Produce a dataset where a BYOM (Bring Your Own Model) propensity model in
Data Cloud and the Salesforce Personalization app (next-gen Marketing Cloud /
Customer 360) arrive at DIFFERENT predictions and recommendations for the
same customers.

The divergence is engineered, not accidental:

  * BYOM propensity models are typically trained on longitudinal PURCHASE
    history (RFM-style features aggregated from the Sales Order DMO).
  * Salesforce Personalization computes real-time AFFINITY from recent
    behavioral signals (Web Engagement / catalog interactions).

Personas are constructed so those two signal sources disagree:

  persona            purchase history        recent engagement       result
  -----------------  ----------------------  ----------------------  --------
  loyal_drifter      heavy in anchor cat.    heavy in DRIFT cat.     diverge
  window_shopper     none                    heavy in one category   diverge
  lapsed_vip         high LTV, 6-12mo ago    none (dormant)          diverge
  discount_hunter    promo-only purchases    scattered browsing      diverge
  new_visitor        none                    1-2 recent sessions     diverge
  omni_consistent    recent, one category    same category           agree

Outputs (CSV, Data Cloud ingestion-ready shapes)
------------------------------------------------
  customers.csv               -> Individual DMO
  product_catalog.csv         -> Personalization catalog / Product DMO
  email_engagement.csv        -> Email Engagement DMO
  web_engagement.csv          -> Website Engagement DMO (Personalization events)
  orders.csv                  -> Sales Order + Order Line DMOs (flattened)
  byom_training_features.csv  -> BYOM feature/training table (per-customer)
  expected_outcomes.csv       -> per-customer expected BYOM prediction vs.
                                 Personalization recommendation, with rationale

Deterministic: fixed RNG seed and a fixed "as of" date, so re-running the
script reproduces the same files byte-for-byte.
"""

import csv
import os
import random
from datetime import datetime, timedelta

SEED = 20260703
AS_OF = datetime(2026, 7, 1, 0, 0, 0)  # fixed reference date, do not use "now"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
N_CUSTOMERS = 500

rng = random.Random(SEED)

# ---------------------------------------------------------------------------
# Reference data — outdoor retailer, Northern Trail Outfitters style
# ---------------------------------------------------------------------------

CATEGORIES = ["Hiking", "Camping", "Running", "Cycling", "Water Sports", "Winter Sports"]

PRODUCT_NAMES = {
    "Hiking": ["Summit Pro Trekking Poles", "Ridgeline 45L Backpack", "TrailGrip Hiking Boots",
               "Alpine Merino Base Layer", "Switchback Rain Shell", "Cairn Daypack 22L",
               "Granite GPS Handheld", "Scree Gaiters", "Vista Sun Hoodie", "Bluff Hydration Bladder 3L"],
    "Camping": ["Basecamp 4P Tent", "Ember Down Sleeping Bag 20F", "Firefly Camp Stove",
                "Drift Sleeping Pad", "Lumen Camp Lantern", "Timber Camp Chair",
                "Cascade Cook Set", "Haven Hammock", "Bear Vault Canister", "Nightfall Tarp 10x10"],
    "Running": ["Velocity Carbon Racer", "Tempo Trail Runner", "Stride Running Vest 8L",
                "Pace GPS Watch", "Featherweight Split Shorts", "Horizon Reflective Jacket",
                "Cadence Compression Socks", "Surge Energy Gel 24pk", "Milestone Running Cap", "Kinetic Armband"],
    "Cycling": ["Apex Road Helmet", "Gravel King 700c Wheelset", "Throttle Bib Shorts",
                "Draft Cycling Jersey", "Torque Multi-Tool", "Beacon Bike Light Set",
                "Circuit Clipless Pedals", "Windbreak Cycling Gilet", "Puncture-Stop Tire Kit", "Saddlebag Pro"],
    "Water Sports": ["Riptide Inflatable SUP", "Current Kayak Paddle", "Neptune 3mm Wetsuit",
                     "Drybag Duffel 40L", "Wake Tow Rope", "Coral Snorkel Set",
                     "Helm Sailing Gloves", "Buoy PFD Vest", "Tidal Rash Guard", "Anchor Deck Shoes"],
    "Winter Sports": ["Powder Freeride Skis", "Glacier Insulated Parka", "Summit Snowboard 158",
                      "Thermal Liner Gloves", "Avalanche Beacon Kit", "Cornice Ski Goggles",
                      "Icefall Crampons", "Alpenglow Ski Boots", "Blizzard Balaclava", "Snowdrift Bib Pants"],
}

FIRST_NAMES = ["Ava", "Liam", "Maya", "Noah", "Zoe", "Ethan", "Isla", "Mason", "Aria", "Lucas",
               "Nina", "Owen", "Priya", "Diego", "Sofia", "Kai", "Elena", "Jamal", "Harper", "Mateo",
               "Chloe", "Andre", "Freya", "Marcus", "Leilani", "Tomas", "Ingrid", "Ravi", "Camille", "Dmitri"]
LAST_NAMES = ["Nguyen", "Garcia", "Smith", "Patel", "Kim", "Johnson", "Okafor", "Rossi", "Chen", "Martinez",
              "Kowalski", "Haddad", "Andersson", "Silva", "Brown", "Tanaka", "Dubois", "Ivanov", "Mbeki", "Larsen",
              "Reyes", "O'Connor", "Weber", "Nakamura", "Ali", "Costa", "Berg", "Novak", "Diallo", "Fischer"]
CITIES = [("Denver", "CO"), ("Seattle", "WA"), ("Portland", "OR"), ("Austin", "TX"), ("Boulder", "CO"),
          ("Asheville", "NC"), ("Salt Lake City", "UT"), ("Minneapolis", "MN"), ("San Diego", "CA"),
          ("Burlington", "VT"), ("Bend", "OR"), ("Boise", "ID"), ("Chattanooga", "TN"), ("Missoula", "MT")]
DEVICES = ["Desktop", "Mobile", "Mobile", "Tablet"]  # mobile-weighted

PERSONAS = [
    ("loyal_drifter", 0.15),
    ("window_shopper", 0.15),
    ("lapsed_vip", 0.10),
    ("discount_hunter", 0.10),
    ("new_visitor", 0.20),
    ("omni_consistent", 0.30),
]

CAMPAIGNS = [
    # (campaign_id, name, send_day_offset_from_as_of, promo?)
    ("CMP-3001", "Summer Trailhead Kickoff", -84, False),
    ("CMP-3002", "Father's Day Gear Guide", -77, False),
    ("CMP-3003", "Solstice Flash Sale 30% Off", -70, True),
    ("CMP-3004", "New Arrivals: Water Sports", -63, False),
    ("CMP-3005", "Members Double Points Week", -56, True),
    ("CMP-3006", "Peak Season Hiking Edit", -49, False),
    ("CMP-3007", "Clearance Blowout 40% Off", -42, True),
    ("CMP-3008", "Ride Into July: Cycling", -35, False),
    ("CMP-3009", "Weekend Warrior Picks", -28, False),
    ("CMP-3010", "Early Bird Winter Preview", -21, False),
    ("CMP-3011", "Independence Day Sale 25% Off", -14, True),
    ("CMP-3012", "Your July Adventure List", -7, False),
]


def ts(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def day(offset_days, hour=None, minute=None):
    d = AS_OF + timedelta(days=offset_days)
    return d.replace(hour=hour if hour is not None else rng.randint(6, 22),
                     minute=minute if minute is not None else rng.randint(0, 59),
                     second=rng.randint(0, 59))


# ---------------------------------------------------------------------------
# Product catalog
# ---------------------------------------------------------------------------

def build_catalog():
    products = []
    pid = 1000
    for cat in CATEGORIES:
        for name in PRODUCT_NAMES[cat]:
            pid += 1
            price = round(rng.uniform(18, 60), 2) if pid % 3 == 0 else round(rng.uniform(60, 520), 2)
            products.append({
                "ProductId": f"PROD-{pid}",
                "ProductName": name,
                "Category": cat,
                "Price": price,
                "InventoryCount": rng.randint(5, 400),
                "ImageUrl": f"https://cdn.example.com/products/PROD-{pid}.jpg",
                "ProductUrl": f"https://www.ntoadventures.example.com/p/PROD-{pid}",
                "Tags": f"{cat.lower().replace(' ', '-')},outdoor,summer-2026",
            })
    return products


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

def build_customers():
    customers = []
    persona_pool = []
    for persona, frac in PERSONAS:
        persona_pool += [persona] * int(round(frac * N_CUSTOMERS))
    while len(persona_pool) < N_CUSTOMERS:
        persona_pool.append("omni_consistent")
    rng.shuffle(persona_pool)

    for i in range(N_CUSTOMERS):
        persona = persona_pool[i]
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        city, state = rng.choice(CITIES)
        anchor = rng.choice(CATEGORIES)
        drift = rng.choice([c for c in CATEGORIES if c != anchor])
        cid = f"IND-{100000 + i}"
        email_last = last.lower().replace("'", "")
        if persona == "new_visitor":
            created = AS_OF - timedelta(days=rng.randint(1, 14))
        elif persona == "lapsed_vip":
            created = AS_OF - timedelta(days=rng.randint(540, 1400))
        else:
            created = AS_OF - timedelta(days=rng.randint(120, 1100))
        customers.append({
            "IndividualId": cid,
            "FirstName": first,
            "LastName": last,
            "Email": f"{first.lower()}.{email_last}{i}@example.com",
            "City": city,
            "State": state,
            "Country": "US",
            "LoyaltyTier": "",
            "CreatedDate": ts(created.replace(hour=12, minute=0, second=0)),
            "Persona": persona,          # kept for demo transparency; drop column for blind demos
            "AnchorCategory": anchor,    # category the purchase history points to
            "DriftCategory": drift,      # category recent engagement points to
        })
    return customers


# ---------------------------------------------------------------------------
# Orders (24 months of history, persona-driven)
# ---------------------------------------------------------------------------

def build_orders(customers, products_by_cat):
    orders = []
    order_seq = 50000

    def add_order(cust, days_ago, category, n_lines, promo=False, big=False):
        nonlocal order_seq
        order_seq += 1
        oid = f"ORD-{order_seq}"
        odt = day(-days_ago)
        channel = rng.choice(["Web", "Web", "Store", "Mobile App"])
        for _ in range(n_lines):
            p = rng.choice(products_by_cat[category])
            qty = rng.randint(1, 2) if not big else rng.randint(1, 3)
            unit = p["Price"] * (0.7 if promo else 1.0)
            orders.append({
                "OrderId": oid,
                "IndividualId": cust["IndividualId"],
                "OrderDate": ts(odt),
                "ProductId": p["ProductId"],
                "ProductName": p["ProductName"],
                "Category": category,
                "Quantity": qty,
                "UnitPrice": round(unit, 2),
                "LineTotal": round(unit * qty, 2),
                "PromoApplied": "true" if promo else "false",
                "Channel": channel,
            })

    for cust in customers:
        persona = cust["Persona"]
        anchor = cust["AnchorCategory"]

        if persona == "loyal_drifter":
            # steady anchor-category purchases over 2 years, most recent 45-120d ago
            for _ in range(rng.randint(5, 9)):
                add_order(cust, rng.randint(45, 720), anchor, rng.randint(1, 3))
        elif persona == "omni_consistent":
            # recent + historical purchases in anchor category (signals align)
            for _ in range(rng.randint(3, 6)):
                add_order(cust, rng.randint(10, 400), anchor, rng.randint(1, 2))
        elif persona == "lapsed_vip":
            # large orders, all ~6-18 months ago, then silence
            for _ in range(rng.randint(6, 10)):
                add_order(cust, rng.randint(185, 540), anchor, rng.randint(2, 4), big=True)
        elif persona == "discount_hunter":
            # purchases only within 3 days of promo campaigns
            promos = [c for c in CAMPAIGNS if c[3]]
            for cmp_id, _, offset, _ in rng.sample(promos, k=rng.randint(2, len(promos))):
                add_order(cust, -offset - rng.randint(0, 3), rng.choice(CATEGORIES), 1, promo=True)
            for _ in range(rng.randint(1, 3)):  # older promo purchases
                add_order(cust, rng.randint(100, 700), rng.choice(CATEGORIES), 1, promo=True)
        # window_shopper and new_visitor: no orders at all

    # loyalty tier from spend
    spend = {}
    for o in orders:
        spend[o["IndividualId"]] = spend.get(o["IndividualId"], 0) + o["LineTotal"]
    for cust in customers:
        s = spend.get(cust["IndividualId"], 0)
        cust["LoyaltyTier"] = "Platinum" if s > 3000 else "Gold" if s > 1200 else "Silver" if s > 300 else "Bronze"

    orders.sort(key=lambda o: o["OrderDate"])
    return orders


# ---------------------------------------------------------------------------
# Web engagement (90 days; this is what Personalization sees in real time)
# ---------------------------------------------------------------------------

def build_web(customers, products_by_cat):
    events = []
    sess_seq = 900000

    def add_session(cust, days_ago, category, depth, with_cart=False):
        nonlocal sess_seq
        sess_seq += 1
        sid = f"SESS-{sess_seq}"
        t = day(-days_ago)
        device = rng.choice(DEVICES)
        referrer = rng.choice(["direct", "email", "organic-search", "paid-social", "direct"])

        def emit(etype, product=None, minutes=0):
            events.append({
                "EventId": f"EVT-{sess_seq}-{len(events)}",
                "SessionId": sid,
                "IndividualId": cust["IndividualId"],
                "EventDateTime": ts(t + timedelta(minutes=minutes)),
                "EventType": etype,
                "ProductId": product["ProductId"] if product else "",
                "Category": product["Category"] if product else (category or ""),
                "PageUrl": (product["ProductUrl"] if product
                            else f"https://www.ntoadventures.example.com/c/{(category or 'home').lower().replace(' ', '-')}"),
                "DeviceType": device,
                "Referrer": referrer,
            })

        emit("page_view")
        viewed = []
        for m in range(depth):
            p = rng.choice(products_by_cat[category])
            viewed.append(p)
            emit("product_view", p, minutes=m + 1)
        if with_cart and viewed:
            emit("add_to_cart", rng.choice(viewed), minutes=depth + 2)

    for cust in customers:
        persona = cust["Persona"]
        anchor, drift = cust["AnchorCategory"], cust["DriftCategory"]

        if persona == "loyal_drifter":
            # older sessions in anchor, but last 21 days ALL in drift category
            for _ in range(rng.randint(2, 4)):
                add_session(cust, rng.randint(30, 85), anchor, rng.randint(1, 3))
            for _ in range(rng.randint(5, 9)):
                add_session(cust, rng.randint(0, 21), drift, rng.randint(3, 6),
                            with_cart=rng.random() < 0.5)
        elif persona == "window_shopper":
            # intense recent browsing in one category, carts but never buys
            for _ in range(rng.randint(6, 12)):
                add_session(cust, rng.randint(0, 30), drift, rng.randint(3, 7),
                            with_cart=rng.random() < 0.6)
        elif persona == "lapsed_vip":
            # dormant: nothing in the whole 90-day window
            pass
        elif persona == "discount_hunter":
            # shallow sessions scattered across categories, spiking near promos
            for cmp_id, _, offset, promo in CAMPAIGNS:
                if promo and rng.random() < 0.8:
                    add_session(cust, -offset - rng.randint(0, 2),
                                rng.choice(CATEGORIES), rng.randint(1, 3))
            for _ in range(rng.randint(1, 3)):
                add_session(cust, rng.randint(0, 60), rng.choice(CATEGORIES), 1)
        elif persona == "new_visitor":
            # 1-2 sessions in the last 14 days, drift category only
            for _ in range(rng.randint(1, 2)):
                add_session(cust, rng.randint(0, 14), drift, rng.randint(2, 4),
                            with_cart=rng.random() < 0.25)
        elif persona == "omni_consistent":
            # regular sessions in anchor category (matches purchases)
            for _ in range(rng.randint(3, 6)):
                add_session(cust, rng.randint(0, 60), anchor, rng.randint(1, 4),
                            with_cart=rng.random() < 0.3)

    events.sort(key=lambda e: e["EventDateTime"])
    return events


# ---------------------------------------------------------------------------
# Email engagement (12 campaigns over 90 days)
# ---------------------------------------------------------------------------

def build_email(customers):
    rows = []
    msg_seq = 700000

    def emit(cust, cmp_id, cmp_name, etype, when):
        nonlocal msg_seq
        msg_seq += 1
        rows.append({
            "EngagementId": f"EML-{msg_seq}",
            "IndividualId": cust["IndividualId"],
            "EmailAddress": cust["Email"],
            "CampaignId": cmp_id,
            "CampaignName": cmp_name,
            "EngagementType": etype,   # Send / Open / Click / Unsubscribe
            "EventDateTime": ts(when),
            "Channel": "Email",
        })

    for cust in customers:
        persona = cust["Persona"]
        created = datetime.strptime(cust["CreatedDate"], "%Y-%m-%dT%H:%M:%SZ")
        for cmp_id, cmp_name, offset, promo in CAMPAIGNS:
            send_t = day(offset, hour=9, minute=rng.randint(0, 30))
            if send_t < created:
                continue  # not a subscriber yet
            emit(cust, cmp_id, cmp_name, "Send", send_t)
            if persona == "discount_hunter":
                open_p, click_p = (0.95, 0.85) if promo else (0.15, 0.02)
            elif persona == "lapsed_vip":
                open_p, click_p = 0.08, 0.01
            elif persona == "window_shopper":
                open_p, click_p = 0.55, 0.30
            elif persona == "loyal_drifter":
                open_p, click_p = 0.45, 0.20
            elif persona == "new_visitor":
                open_p, click_p = 0.60, 0.25
            else:  # omni_consistent
                open_p, click_p = 0.50, 0.22
            if rng.random() < open_p:
                open_t = send_t + timedelta(hours=rng.randint(1, 30))
                emit(cust, cmp_id, cmp_name, "Open", open_t)
                if rng.random() < click_p:
                    emit(cust, cmp_id, cmp_name, "Click", open_t + timedelta(minutes=rng.randint(1, 45)))

    rows.sort(key=lambda r: r["EventDateTime"])
    return rows


# ---------------------------------------------------------------------------
# BYOM feature table + expected outcomes
# ---------------------------------------------------------------------------

def build_features_and_outcomes(customers, orders, web, email):
    orders_by_cust, web_by_cust, email_by_cust = {}, {}, {}
    for o in orders:
        orders_by_cust.setdefault(o["IndividualId"], []).append(o)
    for e in web:
        web_by_cust.setdefault(e["IndividualId"], []).append(e)
    for m in email:
        email_by_cust.setdefault(m["IndividualId"], []).append(m)

    features, outcomes = [], []
    for cust in customers:
        cid = cust["IndividualId"]
        co = orders_by_cust.get(cid, [])
        cw = web_by_cust.get(cid, [])
        ce = email_by_cust.get(cid, [])

        total_spend = round(sum(o["LineTotal"] for o in co), 2)
        n_orders = len({o["OrderId"] for o in co})
        promo_lines = sum(1 for o in co if o["PromoApplied"] == "true")
        promo_share = round(promo_lines / len(co), 3) if co else 0.0

        cat_spend = {c: 0.0 for c in CATEGORIES}
        for o in co:
            cat_spend[o["Category"]] += o["LineTotal"]
        top_purchase_cat = max(cat_spend, key=cat_spend.get) if co else ""

        if co:
            last_order = max(datetime.strptime(o["OrderDate"], "%Y-%m-%dT%H:%M:%SZ") for o in co)
            recency = (AS_OF - last_order).days
        else:
            recency = 9999

        views_30 = [e for e in cw if e["EventType"] == "product_view"
                    and (AS_OF - datetime.strptime(e["EventDateTime"], "%Y-%m-%dT%H:%M:%SZ")).days <= 30]
        cat_views = {c: 0 for c in CATEGORIES}
        for e in views_30:
            if e["Category"] in cat_views:
                cat_views[e["Category"]] += 1
        top_browse_cat = max(cat_views, key=cat_views.get) if views_30 else ""
        carts_30 = sum(1 for e in cw if e["EventType"] == "add_to_cart"
                       and (AS_OF - datetime.strptime(e["EventDateTime"], "%Y-%m-%dT%H:%M:%SZ")).days <= 30)

        sends = sum(1 for m in ce if m["EngagementType"] == "Send")
        opens = sum(1 for m in ce if m["EngagementType"] == "Open")
        clicks = sum(1 for m in ce if m["EngagementType"] == "Click")

        # Training label: BYOM is a purchase-history model, so the label follows
        # purchase behavior. Recent frequent buyers -> 1, dormant/no-history -> 0.
        persona = cust["Persona"]
        label = 1 if persona == "omni_consistent" and recency <= 60 else \
                1 if persona == "loyal_drifter" and rng.random() < 0.55 else \
                1 if persona == "discount_hunter" and rng.random() < 0.4 else 0

        features.append({
            "IndividualId": cid,
            "TenureDays": (AS_OF - datetime.strptime(cust["CreatedDate"], "%Y-%m-%dT%H:%M:%SZ")).days,
            "LoyaltyTier": cust["LoyaltyTier"],
            "TotalSpend24m": total_spend,
            "OrderCount24m": n_orders,
            "DaysSinceLastOrder": recency,
            "PromoLineShare": promo_share,
            **{f"Spend_{c.replace(' ', '')}": round(cat_spend[c], 2) for c in CATEGORIES},
            "TopPurchaseCategory": top_purchase_cat,
            "ProductViews30d": len(views_30),
            "AddToCarts30d": carts_30,
            "TopBrowseCategory30d": top_browse_cat,
            "EmailSends90d": sends,
            "EmailOpenRate90d": round(opens / sends, 3) if sends else 0.0,
            "EmailClickRate90d": round(clicks / sends, 3) if sends else 0.0,
            "Label_PurchaseNext30d": label,
        })

        # Expected behavior of each system, for demo assertion/comparison
        expectations = {
            "loyal_drifter": (
                "High propensity; next-best-product in ANCHOR category "
                f"({cust['AnchorCategory']}) — model is trained on purchase history",
                f"Recommends DRIFT category ({cust['DriftCategory']}) — real-time "
                "affinity from last 21 days of browsing",
                "DIVERGE"),
            "window_shopper": (
                "Low purchase propensity (zero order history) — likely excluded "
                "from BYOM-scored campaign audience",
                f"Strong recommendations in browsed category ({cust['DriftCategory']}) "
                "with cart-abandon triggers",
                "DIVERGE"),
            "lapsed_vip": (
                f"High-value win-back: historical anchor category ({cust['AnchorCategory']}), "
                "high LTV features dominate",
                "No recent behavioral signal — falls back to popularity/trending items",
                "DIVERGE"),
            "discount_hunter": (
                "Moderate propensity driven by PromoLineShare~1.0 and promo email "
                "clicks; prediction keyed to discount depth, not category",
                "Weak scattered affinity — trending or last-viewed category",
                "DIVERGE"),
            "new_visitor": (
                "Near base-rate score: no purchase features, short tenure (cold start)",
                f"Session-based affinity available immediately ({cust['DriftCategory']})",
                "DIVERGE"),
            "omni_consistent": (
                f"High propensity in anchor category ({cust['AnchorCategory']})",
                f"Recommends same anchor category ({cust['AnchorCategory']})",
                "AGREE"),
        }
        byom_exp, pers_exp, verdict = expectations[persona]
        outcomes.append({
            "IndividualId": cid,
            "Persona": persona,
            "AnchorCategory": cust["AnchorCategory"],
            "DriftCategory": cust["DriftCategory"],
            "Expected_BYOM_Prediction": byom_exp,
            "Expected_Personalization_Recommendation": pers_exp,
            "Systems": verdict,
        })

    return features, outcomes


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def write_csv(name, rows):
    path = os.path.join(OUT_DIR, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  {name}: {len(rows)} rows")


def main():
    print(f"Generating synthetic dataset (seed={SEED}, as_of={AS_OF.date()}, customers={N_CUSTOMERS})")
    products = build_catalog()
    products_by_cat = {}
    for p in products:
        products_by_cat.setdefault(p["Category"], []).append(p)

    customers = build_customers()
    orders = build_orders(customers, products_by_cat)
    web = build_web(customers, products_by_cat)
    email = build_email(customers)
    features, outcomes = build_features_and_outcomes(customers, orders, web, email)

    write_csv("product_catalog.csv", products)
    write_csv("customers.csv", customers)
    write_csv("orders.csv", orders)
    write_csv("web_engagement.csv", web)
    write_csv("email_engagement.csv", email)
    write_csv("byom_training_features.csv", features)
    write_csv("expected_outcomes.csv", outcomes)
    print("Done.")


if __name__ == "__main__":
    main()
