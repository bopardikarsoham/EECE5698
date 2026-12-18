"""Figures for the final report and the presentation.

    python3 python/plot_final.py            (from the repository root)

Writes final/figures/:
  fig_versions.png   v1 -> v9c, measured µs per shot (d = 11, p = 0.001)
  fig_latency_d.png  latency per round against d: v9c on the card, parallel design
  fig_resources.png  routed LUTs and BRAM of the final designs
  fig_pareto.png     chip area against time per round, every design on the card

Data: results/hw/hw_sweep*.csv, results/hw/hw_long_v5.csv, results/hw/bit_v6_v9c/*.csv,
results/resources_all.csv, and the parallel design's cycle counts (PAR below), which
are replaced by card measurements when they exist.
"""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = "final/figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Cambria", "Georgia", "DejaVu Serif"],
    "font.size": 11, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False,
})

# Parallel design, p = 0.003: (d, state-machine cycles per shot, clock MHz, kind).
# kind: "routed" = clock from a routed bitstream, "sim" = cycles from simulation at an
# assumed clock (no bitstream). Card measurements replace these when available.
# d = 7 (card, 7 December 2026): the routed design runs at 133.4 MHz and each state-machine
# step takes 2-3 clocks (HLS schedule), so its point is the measured wall time per shot
# (1.9408 us, launch and I/O included) x clock: an upper bound on the decode time.
# The d = 9 and 11 simulations (one step per clock at 250 MHz) are left out: d = 7 showed
# that neither assumption holds for the larger designs.
PAR = [(3, 10.94, 300, "card"), (5, 46.72, 250, "card"), (7, 1.9408 * 133.4, 133.4, "card")]
# d = 11 sliding window (card, 8 December 2026, results/hw/par_d11r2/): each decode covers 2 of the
# rounds, 250 MHz; measured wall time 0.7348 us per decode incl. launch and I/O, so 0.367 us per round.
# Different method (window, not the whole d rounds at once), so it is drawn as its own marker.
PAR_WIN = [(11, 0.7348 / 2)]


def read(path):
    return list(csv.DictReader(open(path)))


def fig_versions():
    rows = [("v1", "results/hw/hw_sweep.csv"), ("v2", "results/hw/hw_sweep_v2.csv"),
            ("v3", "results/hw/hw_sweep_v3.csv"), ("v4", "results/hw/hw_sweep_v4.csv"),
            ("v5", "results/hw/hw_sweep_v5.csv"), ("v9c", "results/hw/bit_v6_v9c/hw_v9c.csv")]
    names, us = [], []
    for name, path in rows:
        best = None
        for r in read(path):
            if r["code"] == "surf_z" and r["d"] == "11" and r["p"] == "0.001":
                if best is None or int(r["shots"]) > int(best["shots"]):
                    best = r
        names.append(name)
        us.append(float(best["us_per_shot"]))
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    bars = ax.bar(names, us, color=BLUE, width=0.6)
    ax.set_yscale("log")
    ax.set_ylabel("µs per shot (measured on the U280)")
    ax.set_title("d = 11, p = 0.001, 300 MHz: 334× from v1 to v9c", fontsize=11, color=INK, loc="left")
    for b, v in zip(bars, us):
        ax.annotate(f"{v:,.1f}" if v < 100 else f"{v:,.0f}", (b.get_x() + b.get_width() / 2, v),
                    xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9, color=INK)
    ax.grid(axis="x", visible=False)
    fig.savefig(f"{OUT}/fig_versions.png")
    plt.close(fig)


def fig_latency_d():
    v9c = {}
    for path in ("results/hw/bit_v6_v9c/hw_v9c.csv", "results/hw/bit_v6_v9c/hw_v9c_big.csv"):
        for r in read(path):
            if r["code"] != "surf_z" or r["p"] not in ("0.001", "0.003"):
                continue
            k = (r["p"], int(r["d"]))
            if k not in v9c or int(r["shots"]) > v9c[k][1]:
                v9c[k] = (float(r["us_per_shot"]) / int(r["d"]), int(r["shots"]))
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    for p, color, label in (("0.001", BLUE, "v9c, p = 0.001 (card)"),
                            ("0.003", ORANGE, "v9c, p = 0.003 (card)")):
        ds = sorted(d for (pp, d) in v9c if pp == p)
        ax.plot(ds, [v9c[(p, d)][0] for d in ds], color=color, lw=2, marker="o", ms=6, label=label)
    ds = [d for d, *_ in PAR]
    ys = [c / mhz / d for d, c, mhz, _ in PAR]
    ax.plot(ds, ys, color=AQUA, lw=2, ls="--", label="parallel, p = 0.003")
    for d, y, (_, _, _, kind) in zip(ds, ys, PAR):
        filled = kind in ("routed", "card")
        ax.plot([d], [y], marker="o", ms=7, color=AQUA,
                markerfacecolor=AQUA if filled else "white", markeredgewidth=2, ls="none")
    for d, y in PAR_WIN:
        ax.plot([d], [y], marker="D", ms=7, color=AQUA, ls="none", label="parallel, d = 11, 2 rounds at a time")
    ax.axhline(1.0, color=INK2, lw=1, ls=":")
    ax.annotate("1 µs per round budget", (3, 1.0), xytext=(0, 4), textcoords="offset points",
                fontsize=9, color=INK2)
    ax.set_yscale("log")
    ax.set_yticks([0.01, 0.1, 1])
    ax.set_yticklabels(["0.01", "0.1", "1"])
    ax.set_xticks([3, 5, 7, 9, 11, 13, 15, 17])
    ax.set_xlabel("code distance d")
    ax.set_ylabel("mean µs per round")
    ax.legend(loc="lower right", fontsize=9)
    ax.text(0.01, 0.98, "parallel: all points measured on the card (d = 7 and 11: wall time incl. I/O)",
            transform=ax.transAxes, fontsize=8, color=INK2, va="top")
    fig.savefig(f"{OUT}/fig_latency_d.png")
    plt.close(fig)


def fig_resources():
    want = [("v9c", "v9c (d ≤ 11)"), ("v9c_big", "v9c (d ≤ 17)"),
            ("par_d3p003", "parallel d = 3"), ("par_d5c250", "parallel d = 5"),
            ("par_d7", "parallel d = 7"), ("par_d11r2", "parallel d = 11, 2 rounds")]
    res = {r["design"]: r for r in read("results/resources_all.csv")}
    labels = [lab for _, lab in want]
    lut = [int(res[k]["lut"]) / 1000 for k, _ in want]
    bram = [int(res[k]["bram36"]) for k, _ in want]
    colors = [BLUE, BLUE, AQUA, AQUA, AQUA, AQUA]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    for ax, vals, title, fmt in ((a1, lut, "LUTs (thousands)", "{:.1f}k"),
                                 (a2, bram, "BRAM (36 Kb blocks)", "{:d}")):
        y = range(len(labels))
        ax.barh(list(y), vals, color=colors, height=0.6)
        ax.set_title(title, fontsize=11, color=INK, loc="left")
        ax.grid(axis="y", visible=False)
        for i, v in enumerate(vals):
            ax.annotate(fmt.format(v), (v, i), xytext=(3, 0), textcoords="offset points",
                        va="center", fontsize=9, color=INK)
        ax.set_xlim(0, max(vals) * 1.25)
    a1.set_yticks(range(len(labels)))
    a1.set_yticklabels(labels)
    a1.invert_yaxis()
    fig.suptitle("Routed, kernel only: the sequential design is BRAM-bound, the parallel one LUT-bound",
                 fontsize=10, color=INK2, x=0.01, ha="left", y=1.04)
    fig.savefig(f"{OUT}/fig_resources.png")
    plt.close(fig)


def fig_talk():
    """Plain version of Figure 2 for the presentation: p = 0.003 only, no jargon."""
    v9c = {}
    for path in ("results/hw/bit_v6_v9c/hw_v9c.csv", "results/hw/bit_v6_v9c/hw_v9c_big.csv"):
        for r in read(path):
            if r["code"] == "surf_z" and r["p"] == "0.003":
                d = int(r["d"])
                if d not in v9c or int(r["shots"]) > v9c[d][1]:
                    v9c[d] = (float(r["us_per_shot"]) / d, int(r["shots"]))
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ds = sorted(v9c)
    ax.plot(ds, [v9c[d][0] for d in ds], color=BLUE, lw=2.5, marker="o", ms=7,
            label="one worker (sequential), measured")
    pd = [d for d, *_ in PAR]
    py = [c / mhz / d for d, c, mhz, _ in PAR]
    ax.plot(pd, py, color=AQUA, lw=2.5, ls="--", label="a worker per node (parallel)")
    for d, y, (_, _, _, kind) in zip(pd, py, PAR):
        filled = kind in ("routed", "card")
        ax.plot([d], [y], marker="o", ms=8, color=AQUA, markerfacecolor=AQUA if filled else "white",
                markeredgewidth=2, ls="none")
    for d, y in PAR_WIN:
        ax.plot([d], [y], marker="D", ms=9, color=AQUA, ls="none", label="a worker per node, d = 11, 2 rounds at a time")
    ax.axhline(1.0, color=ORANGE, lw=1.5, ls=":")
    ax.annotate("time budget: 1 µs per round", (3, 1.0), xytext=(0, 5), textcoords="offset points",
                fontsize=11, color=ORANGE)
    ax.set_yscale("log")
    ax.set_yticks([0.01, 0.1, 1, 5])
    ax.set_yticklabels(["0.01", "0.1", "1", "5"])
    ax.set_xticks(ds)
    ax.set_xlabel("code size d (bigger = better protection, more work)")
    ax.set_ylabel("decoding time per round (µs)")
    ax.legend(loc="lower right", fontsize=10)
    ax.text(0.01, 0.98, "parallel: measured on the card (d = 7 and 11: total time incl. data transfer)",
            transform=ax.transAxes, fontsize=9, color=INK2, va="top")
    fig.savefig(f"{OUT}/fig_talk_latency.png")
    plt.close(fig)


def fig_pareto():
    """Chip area against time per round, every design measured on the card (p = 0.003).

    Area is the design's largest routed resource as a % of what the U280 leaves to user
    kernels: BRAM for v9c (11.4%), LUTs for the parallel design (results/resources_all.csv).
    Time: mean µs per round from Table 2 of the report (v9c: kernel time incl. I/O;
    parallel d = 3, 5: state-machine cycles; d = 7, 11: wall time incl. I/O, an upper bound).
    """
    seq = [(3, 0.140), (5, 0.372), (7, 0.758), (11, 1.90)]          # v9c, 11.4% (BRAM)
    par = {3: (0.9, 0.012), 5: (4.4, 0.037), 7: (9.0, 0.28), 11: (5.2, 0.367)}
    colors = {3: "#7c5cd6", 5: BLUE, 7: ORANGE, 11: AQUA}
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    for d, y in seq:
        x2, y2 = par[d]
        c = colors[d]
        ax.annotate("", xy=(x2, y2), xytext=(11.4, y),
                    arrowprops=dict(arrowstyle="->", color=c, lw=1.2, alpha=0.6))
        ax.plot([11.4], [y], marker="o", ms=8, color=c, ls="none")
        ax.plot([x2], [y2], marker="D", ms=8, color=c, ls="none")
        ax.annotate(f"d = {d}", (11.4, y), xytext=(8, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK)
        lab = "d = 11, 2 rounds" if d == 11 else f"d = {d}"
        ax.annotate(lab, (x2, y2), xytext=(0, 9), textcoords="offset points",
                    ha="center", fontsize=9, color=INK)
    ax.axhline(1.0, color=INK2, lw=1, ls=":")
    ax.annotate("1 µs per round budget", (0.3, 1.0), xytext=(0, 4), textcoords="offset points",
                fontsize=9, color=INK2)
    ax.plot([], [], marker="o", ls="none", color=INK2, label="sequential v9c (one bitstream, any d ≤ 11)")
    ax.plot([], [], marker="D", ls="none", color=INK2, label="parallel (one bitstream per code)")
    ax.set_yscale("log")
    ax.set_xlim(0, 14)
    ax.set_ylim(0.007, 3)
    ax.set_yticks([0.01, 0.1, 1])
    ax.set_yticklabels(["0.01", "0.1", "1"])
    ax.set_xlabel("chip area: largest resource used (% of the U280's user region)")
    ax.set_ylabel("mean decoding time per round (µs)")
    ax.legend(loc="lower right", fontsize=9)
    fig.savefig(f"{OUT}/fig_pareto.png")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_versions()
    fig_latency_d()
    fig_resources()
    fig_talk()
    fig_pareto()
    print("wrote", ", ".join(sorted(os.listdir(OUT))))
