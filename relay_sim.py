"""Relay vs. point-to-point simulation, Dallas-Chicago lane.
Nodes follow FR8relay's public pilot lane: Dallas - Chouteau OK - Rolla MO - Pontiac IL - Chicago.
Synthetic loads, US hours-of-service style rules (11h driving, 10h rest). Outputs CSVs + SQLite for BI."""
import heapq, sqlite3, numpy as np, pandas as pd

NODES = ["Dallas", "Chouteau", "Rolla", "Pontiac", "Chicago"]
SEG_MI = [285, 265, 295, 100]            # approx highway miles between consecutive nodes
SPEED, DRIVE_LIMIT, REST = 55.0, 11.0, 10.0
DAYS, LOADS_PER_DAY_EACH_WAY, SEED = 14, 12, 7

def gen_loads(rng):
    rows = []
    for d in range(DAYS):
        for direction in ("NB", "SB"):
            for t in rng.uniform(0, 24, LOADS_PER_DAY_EACH_WAY):
                rows.append({"load_id": len(rows), "dir": direction, "ready_h": d * 24 + t})
    return pd.DataFrame(rows)

def p2p(loads):
    total_mi = sum(SEG_MI); drive_h = total_mi / SPEED
    rests = int(np.ceil(drive_h / DRIVE_LIMIT)) - 1
    transit = drive_h + rests * REST
    out = loads.copy()
    out["transit_h"] = transit
    out["driver_nights_away"] = int(np.ceil(2 * transit / 24))      # out and back
    out["trailer_moving_share"] = drive_h / transit
    out["model"] = "point_to_point"
    return out

DRIVERS_PER_END, MAX_WAIT, HANDOFF = 6, 3.0, (0.25, 0.5)

def relay(loads, rng, drivers_per_end=None):
    """Each segment has home-based drivers at both ends. A driver hauls a trailer across the
    segment, waits up to MAX_WAIT hours for an opposing trailer to haul home (loaded backhaul),
    otherwise drives home empty (bobtail). Drivers sleep at home every night.
    drivers_per_end defaults to the module-level DRIVERS_PER_END."""
    k = DRIVERS_PER_END if drivers_per_end is None else drivers_per_end
    seg_h = [m / SPEED for m in SEG_MI]
    home_free = {(s, e): k for s in range(4) for e in (0, 1)}
    away = {(s, e): [] for s in range(4) for e in (0, 1)}      # driver ids waiting away from home
    trailer_q = {(s, e): [] for s in range(4) for e in (0, 1)}  # (ready_t, lid)
    ev, seq = [], [0]
    def push(t, kind, data):
        seq[0] += 1; heapq.heappush(ev, (t, seq[0], kind, data))
    for r in loads.itertuples():
        push(r.ready_h, "trailer", (r.load_id, r.dir, 0 if r.dir == "NB" else 4))
    dirmap = dict(zip(loads.load_id, loads.dir))
    dwell = {i: 0.0 for i in loads.load_id}; done = {}
    stats = {"loaded_mi": 0.0, "empty_mi": 0.0, "backhauls": 0, "bobtails": 0, "shifts": []}
    waiting_since, did = {}, [0]

    def dispatch(t, s, e):
        q = trailer_q[(s, e)]
        while q:
            if away[(s, e)]:
                drv = away[(s, e)].pop(0); home_end = 1 - e
                stats["backhauls"] += 1; stats["shifts"].append(t - waiting_since.pop(drv)[1] + 2 * seg_h[s])
            elif home_free[(s, e)] > 0:
                home_free[(s, e)] -= 1; did[0] += 1; drv = did[0]; home_end = e
            else:
                break
            rt, lid = q.pop(0); dwell[lid] += t - rt
            stats["loaded_mi"] += SEG_MI[s]
            push(t + seg_h[s], "arrive", (drv, s, 1 - e, home_end, lid))

    while ev:
        t, _, kind, data = heapq.heappop(ev)
        if kind == "trailer":
            lid, d, node = data
            if (d == "NB" and node == 4) or (d == "SB" and node == 0):
                done[lid] = t; continue
            s, e = (node, 0) if d == "NB" else (node - 1, 1)
            trailer_q[(s, e)].append((t, lid)); dispatch(t, s, e)
        elif kind == "arrive":
            drv, s, e, home_end, lid = data
            if lid is not None:
                nxt = s + 1 if e == 1 else s
                push(t + rng.uniform(*HANDOFF), "trailer", (lid, dirmap[lid], nxt))
            if e == home_end:
                push(t + REST, "free", (s, e))
            else:
                away[(s, e)].append(drv); waiting_since[drv] = (s, t)
                push(t + MAX_WAIT, "timeout", (drv, s, e)); dispatch(t, s, e)
        elif kind == "timeout":
            drv, s, e = data
            if drv in away[(s, e)]:
                away[(s, e)].remove(drv); waiting_since.pop(drv)
                stats["empty_mi"] += SEG_MI[s]; stats["bobtails"] += 1
                push(t + seg_h[s], "arrive", (drv, s, 1 - e, 1 - e, None))
        elif kind == "free":
            s, e = data; home_free[(s, e)] += 1; dispatch(t, s, e)

    out = loads.copy()
    out["transit_h"] = [done.get(l, np.nan) - r for l, r in zip(out.load_id, out.ready_h)]
    out["dwell_h"] = out.load_id.map(dwell)
    out["driver_nights_away"] = 0
    out["trailer_moving_share"] = sum(seg_h) / out["transit_h"]
    out["model"] = "relay"
    relay.stats = stats
    return out

def main():
    rng = np.random.default_rng(SEED)
    loads = gen_loads(rng)
    res = pd.concat([p2p(loads), relay(loads, rng)], ignore_index=True)
    res = res.dropna(subset=["transit_h"])
    summary = res.groupby("model").agg(
        loads=("load_id", "count"),
        avg_transit_h=("transit_h", "mean"),
        p90_transit_h=("transit_h", lambda s: s.quantile(.9)),
        avg_trailer_moving_share=("trailer_moving_share", "mean"),
        avg_driver_nights_away=("driver_nights_away", "mean")).round(2)
    print(summary.to_string())
    st = relay.stats
    print(f"relay empty-mile share: {st['empty_mi']/(st['empty_mi']+st['loaded_mi']):.1%} | "
          f"loaded backhauls: {st['backhauls']} | bobtails: {st['bobtails']} | "
          f"max return-trip shift h: {max(st['shifts']):.1f}")
    res.to_csv("load_results.csv", index=False); summary.to_csv("summary.csv")
    with sqlite3.connect("relay_sim.db") as con:
        res.to_sql("load_results", con, if_exists="replace", index=False)
        print(pd.read_sql("""SELECT model, dir, ROUND(AVG(transit_h),1) avg_transit_h,
                              COUNT(*) loads FROM load_results GROUP BY model, dir""", con).to_string(index=False))

if __name__ == "__main__":
    main()
