"""Staffing sensitivity: drivers per segment end vs. relay transit time and empty miles."""
import numpy as np, pandas as pd, relay_sim as rs

def run_one(drivers_per_end, seed=rs.SEED):
    """Run the relay model once and return one summary row."""
    rng = np.random.default_rng(seed); loads = rs.gen_loads(rng)
    o = rs.relay(loads, rng, drivers_per_end=drivers_per_end); st = rs.relay.stats
    return {"seed": seed, "drivers_per_end": drivers_per_end, "drivers_total": drivers_per_end * 8,
            "loads_completed": int(o.transit_h.notna().sum()),
            "avg_transit_h": round(o.transit_h.mean(), 2), "avg_dwell_h": round(o.dwell_h.mean(), 2),
            "empty_mile_share": round(st["empty_mi"] / (st["empty_mi"] + st["loaded_mi"]), 3)}

def run_sweep(drivers_per_end=range(3, 9), seeds=(rs.SEED,)):
    """One row per (seed, staffing level). Pass several seeds for a multi-seed check."""
    return pd.DataFrame([run_one(k, s) for s in seeds for k in drivers_per_end])

def main():
    df = run_sweep().drop(columns=["seed", "loads_completed"])
    print(df.to_string(index=False)); df.to_csv("staffing_sweep.csv", index=False)

if __name__ == "__main__":
    main()
