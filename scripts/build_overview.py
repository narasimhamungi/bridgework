"""Build the one-page overview (docs/overview.pdf, docs/overview.png) from the committed example
outputs in examples/zoom and examples/dcf. Every number on the page is read from those CSVs.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from _page import BLUE, INK2, M, ORANGE, W, Page

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
REPO_URL = "github.com/narasimhamungi/variance-attribution"


def load(case: str) -> dict:
    sv = pd.read_csv(EX / case / "sequential_vs_shapley.csv")
    inter = pd.read_csv(EX / case / "interaction_terms.csv")
    total = sv["shapley"].sum()
    l1 = inter.loc[inter["order"] >= 2, "mobius_interaction"].abs().sum()
    top = inter.loc[inter["mobius_interaction"].abs().idxmax()]
    return {"sv": sv, "total": total, "l1": l1, "l1_share": l1 / abs(total), "top_pair": top["subset"],
            "widest": sv.loc[sv["seq_range"].idxmax()]}


def whisker(ax, sv: pd.DataFrame, unit: str) -> None:
    sv = sv.sort_values("shapley")
    for i, (_, r) in enumerate(sv.iterrows()):
        ax.barh(i, r["shapley"], color=BLUE if r["shapley"] >= 0 else ORANGE, height=0.5)
        ax.plot([r["sequential_min"], r["sequential_max"]], [i, i], color="#191919", lw=1.4)
        for v in (r["sequential_min"], r["sequential_max"]):
            ax.plot([v, v], [i - 0.15, i + 0.15], color="#191919", lw=1.4)
        x = max(r["sequential_max"], 0) if r["shapley"] >= 0 else min(r["sequential_min"], 0)
        ax.text(x + (1 if r["shapley"] >= 0 else -1) * abs(sv["shapley"]).max() * 0.04, i,
                f"{r['shapley']:+.2f}{unit}", va="center", ha="left" if r["shapley"] >= 0 else "right", fontsize=6.2)
    ax.axvline(0, color=INK2, lw=0.6)
    ax.set_yticks(range(len(sv)), sv["driver"], fontsize=6.4)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    lim = max(abs(sv["sequential_min"]).max(), abs(sv["sequential_max"]).max()) * 1.45
    ax.set_xlim(-lim if (sv["shapley"] < 0).any() else -lim * 0.1, lim if (sv["shapley"] > 0).any() else lim * 0.1)


def main() -> None:
    z, d = load("zoom"), load("dcf")
    zw, dw = z["widest"], d["widest"]
    sob = pd.read_csv(EX / "zoom" / "dia_sobol.csv").sort_values("ST")

    p = Page("Variance attribution with Shapley values",
             "Explains why a model's output changed between two versions without the walk-order problem: in a sequential "
             "variance bridge, the order the drivers are walked in changes how much each one is credited with. Exact "
             "Shapley attribution removes that choice, the interaction structure is reported rather than hidden, and "
             "global sensitivity and threshold analysis show which drivers matter. Output is a self-contained workpaper.")
    y = p.flow(["Two versions of\na model (FCF\nor DCF)", "Which drivers\nchanged", "Every walk order:\nthe sequential\nrange",
                "Exact Shapley\nattribution", "Interactions,\nSobol/Morris,\nthresholds", "HTML workpaper"], p.y0)
    y = p.tiles([(f"{zw['sequential_min']:+.2f} to {zw['sequential_max']:+.2f}", f"$M credited to {zw['driver']}\n"
                  "depending only on walk order"),
                 (f"{z['total']:+.2f}", "$M change in Zoom FCF,\nfully allocated by Shapley"),
                 (f"{d['l1_share']:.1%}", f"of the DCF move is interaction\n(largest: {d['top_pair']})"),
                 (f"${dw['seq_range']:.2f}", f"a share: widest walk-order\nrange in the DCF ({dw['driver']})")], y + 5)

    a1 = p.chart(M + 26, y + 13, 60, 36, "Zoom FCF: Shapley ($M) with walk-order range", grid="x")
    whisker(a1, z["sv"], "")
    a2 = p.chart(136, y + 13, W - M - 136, 36, "DCF value per share: Shapley ($)", grid="x")
    whisker(a2, d["sv"], "")

    y2 = y + 13 + 36 + 14
    a3 = p.chart(M + 26, y2, 60, 34, "Zoom: which inputs drive FCF (Sobol total index)", grid="x")
    a3.barh(range(len(sob)), sob["ST"], color=BLUE, height=0.55)
    for i, v in enumerate(sob["ST"]):
        a3.text(v + 0.01, i, f"{v:.3f}", va="center", fontsize=6.1)
    a3.set_yticks(range(len(sob)), sob["driver"], fontsize=6.2)
    a3.set_xlim(0, 1.05)
    a3.tick_params(axis="y", length=0)
    a3.spines["left"].set_visible(False)
    a3.set_xlabel("inputs varied +/-20% (an assumption)", fontsize=6.0)

    a4 = p.chart(136, y2, W - M - 136, 34, "Interaction as a share of the change")
    bars = a4.bar(["Zoom FCF", "DCF value"], [z["l1_share"] * 100, d["l1_share"] * 100], color=[BLUE, ORANGE], width=0.5)
    for b in bars:
        a4.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.6, f"{b.get_height():.1f}%", ha="center", fontsize=6.3)
    a4.set_ylim(0, d["l1_share"] * 100 * 1.3)
    a4.set_ylabel("L1 non-additivity, %", fontsize=6.2)
    y3 = y2 + 34 + 11

    p.heading("What it shows", M, y3, size=9.5)
    end = p.bullets([
        f"On the Zoom FCF fixture, {zw['driver']}'s credited impact runs from {zw['sequential_min']:+.2f}M to "
        f"{zw['sequential_max']:+.2f}M depending only on the order of the walk, with no change to the economics. Shapley "
        f"gives one answer ({zw['shapley']:+.2f}M) and reconciles to the total change of {z['total']:+.2f}M by construction.",
        f"Valuation is where the problem bites: terminal value divides by WACC minus growth, so the two interact through "
        f"a denominator. Interaction is {d['l1_share']:.1%} of the DCF move against {z['l1_share']:.1%} for the FCF model, "
        f"and {dw['driver']}'s credit moves by ${dw['seq_range']:.2f} a share with walk order.",
        "The engine refuses coalitions that make the model undefined (a WACC at or below terminal growth) instead of "
        "returning a number.",
    ], y3 + 6.5, width=130, size=7.2)
    p.footer("Zoom is a fixture locked by golden tests; the DCF and Northwind datasets are synthetic. A demonstration of "
             "method on a compact seven-driver model, not a tool that reads anyone's workbook. Built by "
             f"scripts/build_overview.py from examples/. {REPO_URL}", end)
    p.save(ROOT / "docs")


if __name__ == "__main__":
    main()
