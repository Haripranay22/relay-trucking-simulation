import pathlib
import numpy as np, pandas as pd, pytest
import relay_sim as rs, sweep

def run(seed=rs.SEED, k=6):
    rng = np.random.default_rng(seed); loads = rs.gen_loads(rng)
    return loads, rs.p2p(loads), rs.relay(loads, rng, drivers_per_end=k)

@pytest.fixture(scope="module")
def base():
    return run()

@pytest.fixture(scope="module")
def sweep_df():
    return sweep.run_sweep()

def test_all_loads_complete_at_48_drivers(base):
    loads, _, rel = base
    assert len(loads) == 336
    assert rel.transit_h.notna().all()

def test_relay_beats_point_to_point(base):
    _, p2p, rel = base
    assert rel.transit_h.mean() < p2p.transit_h.mean()

def test_empty_mile_share_rises_with_staffing(sweep_df):
    assert sweep_df.empty_mile_share.is_monotonic_increasing
    assert sweep_df.empty_mile_share.nunique() == len(sweep_df)

def test_deterministic_for_seed_7(base):
    _, _, again = run()
    pd.testing.assert_frame_equal(base[2], again)
    assert base[2].transit_h.mean() == pytest.approx(22.98, abs=0.005)

def test_committed_sweep_csv_matches_code(sweep_df):
    committed = pd.read_csv(pathlib.Path(__file__).resolve().parents[1] / "staffing_sweep.csv")
    fresh = sweep_df.drop(columns=["seed", "loads_completed"])
    pd.testing.assert_frame_equal(fresh.reset_index(drop=True), committed, check_dtype=False)
