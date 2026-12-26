#!/usr/bin/env python3
"""
Zippto Night Owl — reproducible solution for all 12 questions.

Definitions (questions.md, followed exactly):
- Night  = placed 00:00-04:00 IST (hour 0,1,2,3). Day = everything else.
- Since launch = placed on/after 2026-09-28 00:00 IST.
- Cleaned data = delivered orders only, duplicates removed, test orders
  removed, city spellings fixed, timestamps converted to IST.
- Refunds are separate negative rows, order_id = <original order_id>-R,
  linked back to the original delivered order (attributed to the original
  order's city / date / night-day bucket).
- Net revenue = 22% of (GMV - discount) + delivery fee.
- Packaging = Rs 7/order. Rider cost by IST hour of placement.
- Night store cost = Rs 2,300 per night-enabled store per night since
  launch, INCLUDING store-nights with no orders. A "night" is the
  00:00-04:00 window of each calendar date 28 Sep 2026 .. 22 Nov 2026
  (last delivered order in data: 22 Nov 2026 23:59 IST) = 56 nights.

Judgment calls (flagged for defence):
- Duplicate = same order_id appearing more than once. Inspection shows the
  copies are the same order stamped once in UTC (legacy_pos, 'Z') and once
  in IST (app), sometimes with a city-spelling variant; every other field
  is identical. We keep one row per order_id. (Exact full-row duplicates
  are only 1,133 of the 3,702 duplicate rows.)
- Cleaning order: dedupe by order_id -> remove test orders -> keep
  DELIVERED for order questions; REFUNDED rows kept separately for
  net-GMV / refund-rate, linked via the -R suffix.
- Q11 raw UTC rows = all rows in orders.csv with source_system='legacy_pos'
  (equivalently created_at ending in 'Z'), counted BEFORE any cleaning,
  so duplicate/test/refund/cancelled rows are all included.
- Q6/Q7 margin does NOT deduct refunds (questions.md defines margin as
  net revenue - rider - packaging - night store cost). Flagged in report.
"""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent   # ~/workspace/zippto-night-owl
LAUNCH = pd.Timestamp("2026-09-28 00:00:00")

CITY_MAP = {
    "bombay": "Mumbai", "mumbai": "Mumbai",
    "bangalore": "Bengaluru", "bengaluru": "Bengaluru", "blr": "Bengaluru",
    "gurgaon": "Gurugram", "gurugram": "Gurugram",
    "hyd": "Hyderabad", "hyderabad": "Hyderabad",
}


def load_and_clean():
    raw = pd.read_csv(BASE / "orders.csv", low_memory=False)
    log = [("Raw rows in orders.csv", len(raw))]

    # Q11: raw UTC rows, before any cleaning
    q11_utc_raw = int((raw["source_system"] == "legacy_pos").sum())
    assert q11_utc_raw == int(raw["created_at"].str.endswith("Z").sum())

    # Timestamps -> IST. legacy_pos rows are UTC ('Z'); app rows are IST.
    ts = pd.to_datetime(raw["created_at"].str.replace("Z", "", regex=False),
                        format="mixed")
    raw["placed_ist"] = ts + pd.to_timedelta(
        (raw["source_system"] == "legacy_pos") * 5.5, unit="h")
    assert raw["placed_ist"].notna().all()

    # City spellings (note trailing spaces, e.g. 'bengaluru ')
    raw["city_clean"] = raw["city"].str.strip().str.lower().map(CITY_MAP)
    assert raw["city_clean"].notna().all()

    # Duplicates: one row per order_id
    exact_dup = int(raw.duplicated().sum())
    deduped = raw.drop_duplicates("order_id", keep="first").copy()
    q10_dup_removed = len(raw) - len(deduped)
    log.append((f"Duplicate order_id rows removed "
                f"(of which exact full-row duplicates: {exact_dup})",
                -q10_dup_removed))
    log.append(("Rows after dedupe", len(deduped)))

    # Test orders
    n_test = int(deduped["is_test"].sum())
    clean = deduped[~deduped["is_test"]].copy()
    log.append(("Test orders removed (is_test=True, after dedupe)", -n_test))
    log.append(("Rows after test removal", len(clean)))
    for status, n in clean["status"].value_counts().items():
        log.append((f"  of which status={status}", int(n)))

    delivered = clean[clean["status"] == "DELIVERED"].copy()
    refunds = clean[clean["status"] == "REFUNDED"].copy()
    log.append(("Cleaned delivered orders (Q1 population)", len(delivered)))
    log.append(("Cleaned refund rows (kept for Q2/Q9)", len(refunds)))
    log.append(("Cancelled rows excluded from order questions",
                int((clean["status"] == "CANCELLED").sum())))

    for df in (delivered, refunds):
        df["hour_ist"] = df["placed_ist"].dt.hour
        df["is_night"] = df["hour_ist"] < 4
        df["since_launch"] = df["placed_ist"] >= LAUNCH

    # Link refunds to original order: order_id '<orig>-R'
    refunds["orig_order_id"] = refunds["order_id"].str.replace(r"-R$", "",
                                                               regex=True)
    orig = delivered.set_index("order_id")
    assert refunds["orig_order_id"].isin(orig.index).all()
    refunds["orig_city"] = refunds["orig_order_id"].map(orig["city_clean"])
    refunds["orig_placed_ist"] = refunds["orig_order_id"].map(
        orig["placed_ist"])
    refunds["orig_is_night"] = refunds["orig_placed_ist"].dt.hour < 4
    refunds["orig_since_launch"] = refunds["orig_placed_ist"] >= LAUNCH
    refunds["refund_amount"] = -refunds["gmv"]   # gmv is negative on refunds

    return raw, delivered, refunds, log, q11_utc_raw, q10_dup_removed


def main():
    raw, d, refunds, log, q11, q10 = load_and_clean()
    stores = pd.read_csv(BASE / "stores.csv")
    rider_cost = pd.read_csv(BASE / "cost_rider_by_hour.csv") \
        .set_index("hour")["rider_cost_per_order"]
    cost = json.loads((BASE / "cost_sheet.json").read_text())
    exp = pd.read_csv(BASE / "experiment_assignment.csv")

    sl = d[d["since_launch"]].copy()                 # since-launch delivered
    night, day = sl[sl["is_night"]], sl[~sl["is_night"]]
    r_sl = refunds[refunds["orig_since_launch"]]     # refunds of SL orders

    # Nights since launch: 28 Sep 2026 .. last delivered date (22 Nov 2026)
    last_date = d["placed_ist"].max().normalize()
    n_nights = int((last_date - LAUNCH).days) + 1
    night_stores = stores[stores["night_enabled"] == True]  # noqa: E712
    n_night_stores = len(night_stores)
    store_cost_total = (cost["night_store_cost_per_store_per_night_inr"]
                        * n_night_stores * n_nights)

    A = {}   # answers

    # Q1
    A["Q1_delivered_clean"] = len(d)

    # Q2 net GMV by city since launch (refunds attributed to original city)
    gmv_city = sl.groupby("city_clean")["gmv"].sum()
    ref_city = r_sl.groupby("orig_city")["refund_amount"].sum()
    net_city = (gmv_city - ref_city).sort_values(ascending=False)
    A["Q2_net_gmv_by_city"] = {
        c: {"gmv": float(gmv_city[c]),
            "refunds": float(ref_city.get(c, 0.0)),
            "net_gmv": float(net_city[c]),
            "orders": int((sl["city_clean"] == c).sum())}
        for c in net_city.index}

    # Q3
    A["Q3_night_share_pct"] = 100 * len(night) / len(sl)
    A["counts_since_launch"] = {"total": len(sl), "night": len(night),
                                "day": len(day)}

    # Q4
    A["Q4_aov"] = {"night": float(night["gmv"].mean()),
                   "day": float(day["gmv"].mean())}

    # Q5
    A["Q5_ontime_pct"] = {
        k: 100 * float((g["delivered_minutes"]
                        <= g["promised_minutes"]).mean())
        for k, g in [("night", night), ("day", day)]}

    # Q6 contribution margin per order
    def margin_components(g, store_cost):
        net_rev = (cost["gross_margin_on_goods"] * (g["gmv"] - g["discount"])
                   + g["delivery_fee"]).sum()
        rider = g["hour_ist"].map(rider_cost).sum()
        pack = cost["packaging_cost_per_order"] * len(g)
        total = net_rev - rider - pack - store_cost
        return {"orders": len(g), "net_revenue": float(net_rev),
                "rider_cost": float(rider), "packaging": float(pack),
                "night_store_cost": float(store_cost),
                "contribution_total": float(total),
                "per_order": float(total / len(g)),
                "net_rev_per_order": float(net_rev / len(g)),
                "rider_per_order": float(rider / len(g)),
                "store_cost_per_order": float(store_cost / len(g))}

    A["nights_since_launch"] = n_nights
    A["night_enabled_stores"] = n_night_stores
    A["night_store_cost_total"] = float(store_cost_total)
    A["Q6_margin"] = {"night": margin_components(night, store_cost_total),
                      "day": margin_components(day, 0.0)}

    # Q7 margin per night order by city
    A["Q7_night_margin_by_city"] = {}
    for city, g in night.groupby("city_clean"):
        n_stores_city = int((night_stores["city"] == city).sum())
        sc = (cost["night_store_cost_per_store_per_night_inr"]
              * n_stores_city * n_nights)
        A["Q7_night_margin_by_city"][city] = {
            **margin_components(g, sc), "night_stores": n_stores_city}
    A["Q7_worst_city"] = min(A["Q7_night_margin_by_city"],
                             key=lambda c: A["Q7_night_margin_by_city"][c]
                             ["per_order"])

    # Q8 night repeat rate
    per_cust = night.groupby("customer_id").size()
    A["Q8_repeat"] = {"customers_with_night_order": int(len(per_cust)),
                      "customers_2plus": int((per_cust >= 2).sum()),
                      "repeat_rate_pct": 100 * float((per_cust >= 2).mean())}

    # Q9 refund rate by original order night/day
    A["Q9_refund_rate_pct"] = {}
    for label, g, rg in [("night", night, r_sl[r_sl["orig_is_night"]]),
                         ("day", day, r_sl[~r_sl["orig_is_night"]])]:
        A["Q9_refund_rate_pct"][label] = {
            "gmv": float(g["gmv"].sum()),
            "refunded_gmv": float(rg["refund_amount"].sum()),
            "refund_rows": int(len(rg)),
            "rate_pct": 100 * float(rg["refund_amount"].sum()
                                    / g["gmv"].sum())}

    # Q10, Q11
    A["Q10_duplicates_removed"] = q10
    A["Q11_raw_utc_rows"] = q11

    # Q12 experiment: night orders per ASSIGNED user
    night_by_cust = night.groupby("customer_id").size()
    exp = exp.copy()
    exp["night_orders"] = exp["customer_id"].map(night_by_cust).fillna(0)
    grp = exp.groupby("experiment_group").agg(
        assigned_users=("customer_id", "count"),
        night_orders=("night_orders", "sum"))
    grp["per_assigned_user"] = grp["night_orders"] / grp["assigned_users"]
    lift = (grp.loc["free_delivery", "per_assigned_user"]
            / grp.loc["control", "per_assigned_user"] - 1) * 100
    A["Q12_experiment"] = {
        g: {"assigned_users": int(grp.loc[g, "assigned_users"]),
            "night_orders": int(grp.loc[g, "night_orders"]),
            "per_assigned_user": float(grp.loc[g, "per_assigned_user"])}
        for g in grp.index}
    A["Q12_lift_pct"] = float(lift)

    # ---- verification ----
    assert len(night) + len(day) == len(sl)
    assert abs(net_city.sum()
               - (sl["gmv"].sum() - r_sl["refund_amount"].sum())) < 0.01
    city_store_cost = sum(v["night_store_cost"]
                          for v in A["Q7_night_margin_by_city"].values())
    assert abs(city_store_cost - store_cost_total) < 0.01
    assert sum(v["orders"] for v in A["Q7_night_margin_by_city"].values()) \
        == len(night)

    print("CLEANING LOG")
    for step, n in log:
        print(f"  {step}: {n:,}")
    print(f"\nNights since launch: {n_nights} "
          f"(28 Sep 2026 .. {last_date.date()}), night-enabled stores: "
          f"{n_night_stores}, night store cost total: "
          f"Rs {store_cost_total:,.0f}")
    print("\nANSWERS")
    print(json.dumps(A, indent=2, default=str))
    return A, log


if __name__ == "__main__":
    main()
