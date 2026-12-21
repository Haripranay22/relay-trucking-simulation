"""Render staffing_sweep.csv as docs/staffing_sweep.png (embedded in the README)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd

BLUE, INK, INK2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
BALANCE = 48

def main(src="staffing_sweep.csv", out="docs/staffing_sweep.png"):
    df = pd.read_csv(src)
    x = df.drivers_total
    panels = [("avg_transit_h", "Avg relay transit (h)", "{:.1f} h", 1),
              ("empty_mile_share", "Empty-mile share", "{:.1%}", 1)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharex=True)
    for ax, (col, title, fmt, _) in zip(axes, panels):
        y = df[col]
        ax.axvline(BALANCE, color=INK2, lw=1, ls=(0, (3, 3)), zorder=1)
        ax.plot(x, y, color=BLUE, lw=2, zorder=2)
        ax.scatter(x, y, s=64, color=BLUE, edgecolor="white", linewidth=2, zorder=3)
        i = df.index[x == BALANCE][0]
        ax.annotate(fmt.format(y[i]), (x[i], y[i]), xytext=(8, 8), textcoords="offset points",
                    color=INK, fontsize=10, fontweight="bold")
        ax.set_title(title, loc="left", color=INK, fontsize=11)
        ax.set_xticks(x); ax.set_xlabel("Total relay drivers", color=INK2)
        ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True)
        for side in ("top", "right", "left"): ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=INK2, length=0)
        ax.set_ylim(bottom=0)
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    axes[0].text(BALANCE + 0.6, axes[0].get_ylim()[1] * 0.92, "48-driver balance point",
                 color=INK2, fontsize=9)
    fig.suptitle("Staffing sweep, seed 7: transit falls fast until 48 drivers, empty miles climb after",
                 x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor="white")
    print(f"wrote {out}")

if __name__ == "__main__":
    main()
