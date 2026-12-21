"""Staffing sensitivity: drivers per segment end vs. relay transit time and empty miles."""
import numpy as np, pandas as pd, relay_sim as rs
rows = []
for k in range(3, 9):
    rs.DRIVERS_PER_END = k
    rng = np.random.default_rng(rs.SEED); loads = rs.gen_loads(rng)
    o = rs.relay(loads, rng); st = rs.relay.stats
    rows.append({"drivers_per_end": k, "drivers_total": k * 8,
                 "avg_transit_h": round(o.transit_h.mean(), 2), "avg_dwell_h": round(o.dwell_h.mean(), 2),
                 "empty_mile_share": round(st["empty_mi"] / (st["empty_mi"] + st["loaded_mi"]), 3)})
df = pd.DataFrame(rows); print(df.to_string(index=False)); df.to_csv("staffing_sweep.csv", index=False)
