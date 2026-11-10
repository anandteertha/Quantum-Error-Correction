"""Figures for the report (PNG for slides, PDF for LaTeX).

ler_vs_p      logical error rate vs p, one panel per basis and number of rounds
per_round     per-round logical error rate (correction on) for all round counts
              together, which shows whether 1, 3 and 5 rounds agree

Color is the code (gray = physical qubit, blue = Steane, orange = surface),
line style is correction on (solid) or off (dashed), marker shape repeats the
code. A hollow down triangle means no failures, drawn at the 95% upper bound.
Subtitles give the denominator (shots per point) and the interval method.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from . import KNOWN_CODES  # noqa: E402
from .noise import flip_probability  # noqa: E402
from .reference import physical_failure, steane_round_failure  # noqa: E402

SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
COLORS = {"physical": INK2, "steane": "#2a78d6", "surface_d3": "#eb6834"}
EXTRA_COLORS = ["#1baf7a", "#6250d6", "#e87ba4"]  # for codes added later, in fixed order
MARKERS = {"physical": "D", "steane": "o", "surface_d3": "s"}
LABELS = {"physical": "Physical qubit", "steane": "Steane [[7,1,3]]", "surface_d3": "Surface d=3 [[9,1,3]]"}
BASIS_TEXT = {"Z": r"$|0\rangle_L$, read $Z_L$", "X": r"$|+\rangle_L$, read $X_L$"}
# Small left/right shifts on the log p axis so points of different codes do not hide each other.
DODGE = {"physical": 1.0, "steane": 0.955, "surface_d3": 1.045}


def _codes(rows):
    present = {r["code"] for r in rows}
    ordered = [c for c in KNOWN_CODES if c in present] + sorted(present - set(KNOWN_CODES))
    extra = iter(EXTRA_COLORS)
    for c in ordered:
        if c not in COLORS:
            COLORS[c] = next(extra, MUTED)
            MARKERS.setdefault(c, "^")
    return ordered


def _style(ax):
    ax.set_facecolor(SURFACE)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", color=GRID, linewidth=0.6, linestyle="-")
    ax.grid(False, which="minor")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=MUTED, labelcolor=INK2, labelsize=8, which="both")
    ax.set_axisbelow(True)


def _errorbars(ax, xs, rows, lo_key, hi_key, val_key, color, marker, filled, ls):
    xs = np.asarray(xs, dtype=float)
    vals = np.array([r[val_key] for r in rows])
    lo = np.array([r[lo_key] for r in rows])
    hi = np.array([r[hi_key] for r in rows])
    ax.errorbar(xs, vals, yerr=[vals - lo, hi - vals], fmt="none", ecolor=color, elinewidth=1.0,
                capsize=0, zorder=3)
    ax.plot(xs, vals, linestyle=ls, color=color, linewidth=1.6 if ls else 0, zorder=4,
            marker=marker, markersize=5.5, markerfacecolor=color if filled else SURFACE,
            markeredgecolor=color, markeredgewidth=1.2, solid_capstyle="round")


def _upper_bounds(ax, xs, values, color):
    if len(xs):
        ax.plot(xs, values, linestyle="none", marker="v", markersize=6, markerfacecolor=SURFACE,
                markeredgecolor=color, markeredgewidth=1.2, zorder=5)


def _ylim(ax, values):
    values = [v for v in values if v and v > 0]
    if values:
        ax.set_ylim(10 ** np.floor(np.log10(min(values) * 0.7)), min(1.0, 10 ** np.ceil(np.log10(max(values) * 1.3))))


def _title(fig, title, subtitle, synthetic) -> float:
    """Title and subtitle at fixed distances from the top. Returns the top of the plot area."""
    import textwrap

    if synthetic:
        subtitle = "SYNTHETIC PLACEHOLDER DATA, NOT RESULTS.  " + subtitle
    h, w = fig.get_figheight(), fig.get_figwidth()
    lines = textwrap.wrap(subtitle, width=int(w * 72 / (8.5 * 0.56)))
    fig.text(0.01, 1 - 0.10 / h, title, ha="left", va="top", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.01, 1 - 0.40 / h, "\n".join(lines), ha="left", va="top", fontsize=8.5, linespacing=1.35,
             color="#d03b3b" if synthetic else INK2)
    return 1 - (0.62 + 0.16 * (len(lines) - 1)) / h


def _save(fig, out_dir, stem):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for ext in ("png", "pdf"):
        p = out_dir / f"{stem}.{ext}"
        fig.savefig(p, dpi=200, facecolor=SURFACE)
        paths.append(p)
    plt.close(fig)
    return paths


def _shots_text(rows) -> str:
    shots = sorted({r["shots"] for r in rows})
    if len(shots) == 1:
        return f"{shots[0]:,} shots per point"
    return f"{shots[0]:,} to {shots[-1]:,} shots per point"


def _off_label(code, rows) -> str:
    w = next((r["readout_weight"] for r in rows if r["code"] == code and r["correction"] == "off"
              and r.get("readout_weight")), None)
    return f"{LABELS.get(code, code)}, correction off" + (f" (reads weight {w})" if w else "")


def plot_ler_vs_p(rows, out_dir, synthetic=False, method="Wilson"):
    rows = [r for r in rows if r["p"] > 0]
    if not rows:
        return []
    codes = _codes(rows)
    bases = [b for b in ("Z", "X") if any(r["basis"] == b for r in rows)]
    rounds = sorted({r["rounds"] for r in rows})
    ps = sorted({r["p"] for r in rows})
    fig, axes = plt.subplots(len(bases), len(rounds), figsize=(2.9 * len(rounds) + 0.8, 2.6 * len(bases) + 1.3),
                             sharex=True, sharey=True, squeeze=False, facecolor=SURFACE)
    pgrid = np.geomspace(min(ps) / 1.3, max(ps) * 1.3, 120)
    all_vals = []
    for i, basis in enumerate(bases):
        for j, r in enumerate(rounds):
            ax = axes[i][j]
            _style(ax)
            theory = [physical_failure(p, r) for p in pgrid]
            ax.plot(pgrid, theory, color=INK2, linewidth=1.2, zorder=2)
            all_vals += theory
            for code in codes:
                for corr in ("on", "off"):
                    sel = sorted((x for x in rows if x["code"] == code and x["basis"] == basis
                                  and x["rounds"] == r and x["correction"] == corr), key=lambda x: x["p"])
                    if not sel:
                        continue
                    pos = [x for x in sel if x["failures"] > 0]
                    zero = [x for x in sel if x["failures"] == 0]
                    ls = "" if code == "physical" else ("-" if corr == "on" else "--")
                    d = DODGE.get(code, 1.0)
                    if pos:
                        _errorbars(ax, [x["p"] * d for x in pos], pos, "ci_low", "ci_high", "rate",
                                   COLORS[code], MARKERS[code], filled=(corr == "on" or code == "physical"), ls=ls)
                    _upper_bounds(ax, [x["p"] * d for x in zero], [x["ci_high"] for x in zero], COLORS[code])
                    all_vals += [x["ci_low"] for x in pos] + [x["ci_high"] for x in sel]
            if i == 0:
                ax.set_title(f"{r} round{'s' if r > 1 else ''}", fontsize=9.5, color=INK, loc="left")
            if j == 0:
                ax.set_ylabel(f"{BASIS_TEXT[basis]}\nlogical error rate", fontsize=8.5, color=INK2)
            if i == len(bases) - 1:
                ax.set_xlabel("storage error p", fontsize=8.5, color=INK2)
    _ylim(axes[0][0], all_vals)
    handles = [Line2D([], [], color=INK2, lw=1.2, label="Physical qubit, theory"),
               Line2D([], [], color=INK2, lw=0, marker="D", markersize=5, label="Physical qubit, simulated"),
               Line2D([], [], lw=0, marker="v", markersize=6, markerfacecolor=SURFACE,
                      markeredgecolor=INK2, label="no failures: 95% upper bound")]
    for code in codes:
        if code == "physical":
            continue
        handles.append(Line2D([], [], color=COLORS[code], lw=1.6, marker=MARKERS[code], markersize=5,
                              label=f"{LABELS.get(code, code)}, correction on"))
        if any(x["code"] == code and x["correction"] == "off" for x in rows):
            handles.append(Line2D([], [], color=COLORS[code], lw=1.6, ls="--", marker=MARKERS[code], markersize=5,
                                  markerfacecolor=SURFACE, label=_off_label(code, rows)))
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=7.8,
               labelcolor=INK2, bbox_to_anchor=(0.5, 0.0))
    top = _title(fig, "Logical error rate vs storage error",
                 f"Ideal checks, storage noise on data qubits only. Rate = failures / shots, {_shots_text(rows)}. "
                 f"Bars are pointwise 95% {method} intervals. Correction off controls read operators of different "
                 "weight, so compare each with its own code only. Steane points sit slightly left of p, surface "
                 "points slightly right.", synthetic)
    fig.tight_layout(rect=(0, 0.75 / fig.get_figheight(), 1, top))
    return _save(fig, out_dir, "ler_vs_p")


def plot_per_round(rows, out_dir, synthetic=False, method="Wilson"):
    rows = [r for r in rows if r["p"] > 0 and r["correction"] == "on" and r["code"] != "physical"]
    if not rows:
        return []
    codes = _codes(rows)
    bases = [b for b in ("Z", "X") if any(r["basis"] == b for r in rows)]
    rounds = sorted({r["rounds"] for r in rows})
    ps = sorted({r["p"] for r in rows})
    fig, axes = plt.subplots(1, len(bases), figsize=(4.1 * len(bases) + 0.4, 3.9), sharey=True,
                             squeeze=False, facecolor=SURFACE)
    pgrid = np.geomspace(min(ps) / 1.3, max(ps) * 1.3, 120)
    all_vals = []
    offsets = {r: 1.03 ** (k - (len(rounds) - 1) / 2) for k, r in enumerate(rounds)}
    group = {"steane": 0.93, "surface_d3": 1.07}
    for j, basis in enumerate(bases):
        ax = axes[0][j]
        _style(ax)
        phys = [flip_probability(p) for p in pgrid]
        ax.plot(pgrid, phys, color=INK2, linewidth=1.2, zorder=2)
        if "steane" in codes:
            ax.plot(pgrid, [steane_round_failure(p) for p in pgrid], color=COLORS["steane"], linewidth=0.9,
                    alpha=0.55, zorder=2)
        all_vals += phys
        for code in codes:
            sel = [x for x in rows if x["code"] == code and x["basis"] == basis]
            pos = [x for x in sel if x["failures"] > 0]
            zero = [x for x in sel if x["failures"] == 0]
            g = group.get(code, 1.0)
            if pos:
                _errorbars(ax, [x["p"] * g * offsets[x["rounds"]] for x in pos], pos, "per_round_low",
                           "per_round_high", "per_round", COLORS[code], MARKERS[code], filled=True, ls="")
            _upper_bounds(ax, [x["p"] * g * offsets[x["rounds"]] for x in zero], [x["per_round_high"] for x in zero],
                          COLORS[code])
            all_vals += [x["per_round_low"] for x in pos] + [x["per_round_high"] for x in sel]
        ax.set_title(BASIS_TEXT[basis], fontsize=9.5, color=INK, loc="left")
        ax.set_xlabel("storage error p", fontsize=8.5, color=INK2)
        if j == 0:
            ax.set_ylabel("logical error rate per round", fontsize=8.5, color=INK2)
    _ylim(axes[0][0], all_vals)
    handles = [Line2D([], [], color=INK2, lw=1.2, label="Physical qubit, 2p/3 per round")]
    if "steane" in codes:
        handles.append(Line2D([], [], color=COLORS["steane"], lw=0.9, alpha=0.55, label="Steane, exact value"))
    for code in codes:
        handles.append(Line2D([], [], color=COLORS[code], lw=0, marker=MARKERS[code], markersize=5,
                              label=f"{LABELS.get(code, code)}, simulated"))
    handles.append(Line2D([], [], lw=0, marker="v", markersize=6, markerfacecolor=SURFACE,
                          markeredgecolor=INK2, label="no failures: 95% upper bound"))
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=7.8, labelcolor=INK2)
    top = _title(fig, "Per-round logical error rate, correction on",
                 f"Per round rate eps from P = (1 - (1 - 2 eps)^r) / 2, with pointwise 95% {method} intervals, "
                 f"{_shots_text(rows)}. At each p, Steane is the left group and surface the right group. Inside a "
                 f"group: {', '.join(map(str, rounds))} rounds, left to right. They should agree.", synthetic)
    fig.tight_layout(rect=(0, 0.62 / fig.get_figheight(), 1, top))
    return _save(fig, out_dir, "per_round")


def make_all(rows, out_dir, synthetic=False, method="Wilson") -> list:
    paths = plot_ler_vs_p(rows, out_dir, synthetic, method)
    paths += plot_per_round(rows, out_dir, synthetic, method)
    return paths
