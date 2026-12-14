"""Generate the route charts used in the README.

Uses the same formulas as the web app (templates/index.html):
  * Haversine distance, R = 6371 km
  * flight time = distance / 850 km/h + 0.5 h
  * animation position = linear interpolation of lat/lon in degrees
and the airport coordinates in data/clean_airports.json.
Nothing here is measured flight data: times are the app's own estimate.

Run from the repository root:  python3 scripts/make_figures.py
"""
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
R = 6371.0
CRUISE, BUFFER = 850.0, 0.5

plt.rcParams.update({
    "font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False,
    "axes.spines.right": False,
})

airports = {a["iata"]: a for a in json.load(open(ROOT / "data" / "clean_airports.json", encoding="utf-8"))}


def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def gc_point(lat1, lon1, lat2, lon2, t):
    """Point at fraction t along the great-circle arc (spherical slerp)."""
    p1, l1, p2, l2 = map(math.radians, (lat1, lon1, lat2, lon2))
    v1 = (math.cos(p1) * math.cos(l1), math.cos(p1) * math.sin(l1), math.sin(p1))
    v2 = (math.cos(p2) * math.cos(l2), math.cos(p2) * math.sin(l2), math.sin(p2))
    d = math.acos(max(-1, min(1, sum(a * b for a, b in zip(v1, v2)))))
    if d == 0:
        return lat1, lon1
    k1, k2 = math.sin((1 - t) * d) / math.sin(d), math.sin(t * d) / math.sin(d)
    x, y, z = (k1 * a + k2 * b for a, b in zip(v1, v2))
    return math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))


def lin_point(lat1, lon1, lat2, lon2, t):
    return lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t


ROUTES = [("KUL", "SIN"), ("KUL", "HKG"), ("SIN", "SYD"), ("SIN", "DXB"),
          ("LAX", "JFK"), ("JFK", "LHR"), ("SIN", "LHR")]
rows = []
for o, d in ROUTES:
    a, b = airports[o], airports[d]
    dist = haversine(a["lat"], a["lon"], b["lat"], b["lon"])
    mid_gc = gc_point(a["lat"], a["lon"], b["lat"], b["lon"], 0.5)
    mid_lin = lin_point(a["lat"], a["lon"], b["lat"], b["lon"], 0.5)
    dev = haversine(*mid_gc, *mid_lin)
    rows.append((f"{o} - {d}", dist, dist / CRUISE + BUFFER, dev))
    print(f"{o}-{d}: {dist:,.0f} km, {dist / CRUISE + BUFFER:.1f} h, midpoint offset {dev:,.0f} km")


def header(fig, title, sub):
    fig.text(0.01, 0.975, title, fontsize=12, fontweight="bold", color=INK, va="top")
    fig.text(0.01, 0.93, sub, fontsize=8.5, color=MUTED, va="top")


def hbar(labels, vals, texts, title, sub, xlabel, fname):
    n = len(labels)
    fig, ax = plt.subplots(figsize=(8.2, 0.5 * n + 1.9), dpi=160)
    y = list(range(n))[::-1]
    ax.barh(y, vals, height=0.55, color=BLUE, zorder=3)
    for yy, v, t in zip(y, vals, texts):
        ax.text(v + max(vals) * 0.012, yy, t, va="center", fontsize=9, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.5)
    ax.set_xlim(0, max(vals) * 1.28)
    ax.set_xlabel(xlabel)
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.tick_params(length=0)
    ax.spines["left"].set_visible(False)
    header(fig, title, sub)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    fig.savefig(OUT / fname, facecolor="white")
    plt.close(fig)


hbar([r[0] for r in rows], [r[1] for r in rows],
     [f"{r[1]:,.0f} km  |  est. {r[2]:.1f} h" for r in rows],
     "Sample routes: Haversine distance and the app's time estimate",
     "Estimate = distance / 850 km/h + 0.5 h (the app's own model, not scheduled flight times).",
     "Great-circle distance (km)", "fig_route_distance.png")

hbar([r[0] for r in rows], [r[3] for r in rows],
     [("<1 km" if r[3] < 1 else f"{r[3]:,.0f} km") for r in rows],
     "How far the animated midpoint is from the great-circle midpoint",
     "App animation interpolates lat/lon linearly; distance between that point and the true arc at 50% progress.",
     "Offset at the route midpoint (km)", "fig_linear_vs_greatcircle_offset.png")

# Paths on a lon/lat plane for the long routes (no antimeridian crossing)
fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.9), dpi=160)
for ax, (o, d) in zip(axes, [("JFK", "LHR"), ("SIN", "LHR"), ("LAX", "JFK")]):
    a, b = airports[o], airports[d]
    ts = [i / 100 for i in range(101)]
    gc = [gc_point(a["lat"], a["lon"], b["lat"], b["lon"], t) for t in ts]
    ln = [lin_point(a["lat"], a["lon"], b["lat"], b["lon"], t) for t in ts]
    ax.plot([p[1] for p in gc], [p[0] for p in gc], color=BLUE, lw=2, label="Great circle")
    ax.plot([p[1] for p in ln], [p[0] for p in ln], color=ORANGE, lw=2, ls="--", label="App linear interpolation")
    for ap, code in ((a, o), (b, d)):
        ax.scatter([ap["lon"]], [ap["lat"]], s=40, color=INK, zorder=5, edgecolor="white", linewidth=1.5)
        ax.annotate(code, (ap["lon"], ap["lat"]), textcoords="offset points", xytext=(5, 5), fontsize=9, color=INK)
    ax.set_title(f"{o} - {d}", fontsize=10, color=INK, loc="left")
    ax.set_xlabel("Longitude (deg)")
    ax.grid(True, color=GRID)
    ax.tick_params(length=0)
axes[0].set_ylabel("Latitude (deg)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper right", ncol=2, frameon=False, fontsize=9, bbox_to_anchor=(0.99, 0.97))
header(fig, "Straight segment vs great-circle arc", "Same two endpoints, lon/lat plane. Coordinates from data/clean_airports.json.")
fig.tight_layout(rect=(0, 0, 1, 0.86))
fig.savefig(OUT / "fig_path_comparison.png", facecolor="white")
plt.close(fig)
print("ok")
