"""Generate the public exhibits from the study's release tables and design tokens."""
import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator


ROOT = Path(__file__).resolve().parents[1]
DESIGN = json.loads((ROOT / "design/identity.json").read_text(encoding="utf-8"))
COLORS = DESIGN["colors"]
LABELS = {"logistic": "WoE logistic", "xgboost": "XGBoost", "observed": "Observed"}
FEATURES = {"payment_burden": "Payment burden", "equity_buffer": "Equity buffer",
            "arrears_count": "Earlier missed payments", "reserve_months": "Liquid reserves"}
COHORTS = ["development", "validation", "test"]
STYLES = {key: {"color": COLORS[d["color"]], "marker": {"circle":"o","square":"s","triangle":"^"}[d["marker"]],
                "linestyle": d["line"]} for key, d in DESIGN["series"].items()}


def style():
    for filename in ("SourceSans3-Regular.ttf", "SourceSans3-Semibold.ttf", "SourceSerif4-Regular.ttf"):
        font_manager.fontManager.addfont(str(ROOT / "design/fonts" / filename))
    plt.rcParams.update({"font.family": DESIGN["typography"]["body"], "font.size": 12,
                         "text.color": COLORS["ink"], "axes.labelcolor": COLORS["ink"],
                         "axes.edgecolor": COLORS["line"], "axes.titlecolor": COLORS["navy"],
                         "xtick.color": COLORS["muted"], "ytick.color": COLORS["muted"],
                         "figure.facecolor": COLORS["white"], "axes.facecolor": COLORS["white"],
                         "svg.hashsalt": "prudaris-research"})


def table(source, filename):
    with (source / filename).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def axes(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, pad=5)
    ax.yaxis.grid(True, color=COLORS["line"], linewidth=0.65)
    ax.set_axisbelow(True)


def line(ax, xs, ys, model):
    style_values = STYLES[model]
    ax.plot(xs, ys, **style_values, linewidth=1.65, label=LABELS[model],
            markersize={"observed":7, "logistic":8, "xgboost":4.5}[model],
            markerfacecolor=COLORS["white"] if model == "logistic" else style_values["color"],
            markeredgewidth=1.6)


def label(ax, title):
    ax.set_title(title, fontfamily=DESIGN["typography"]["heading"], fontsize=17, loc="left", pad=14)


def cohort_plot(ax, rows):
    values = {(r["model"], r["cohort"]): r for r in rows}
    for model in ("logistic", "xgboost"):
        line(ax, range(3), [float(values[model,c]["mean_pd"]) for c in COHORTS], model)
    observed = [float(values["logistic",c]["observed_rate"]) for c in COHORTS]
    line(ax, range(3), observed, "observed")
    ax.set_xticks(range(3), [f"{c.title()}\nn = {int(values['logistic',c]['count']):,}" for c in COHORTS])
    ax.set_xlim(-0.2,2.2)
    ax.set_ylim(0, math.ceil(max(observed)*20)/20)
    ax.yaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.set_ylabel("Twelve-month event rate")
    ax.legend(loc="upper left", frameon=False, fontsize=10, handlelength=2, labelspacing=0.25)
    label(ax, "Observed and forecast event rates")
    axes(ax)


def calibration_plot(ax, rows):
    test = [r for r in rows if r["cohort"] == "test"]
    limit = math.ceil(max(float(r[k]) for r in test for k in ("mean_pd","observed_rate"))*10)/10
    for model in ("logistic", "xgboost"):
        bands = sorted((r for r in test if r["model"]==model), key=lambda r:int(r["band"]))
        line(ax, [float(r["mean_pd"]) for r in bands], [float(r["observed_rate"]) for r in bands], model)
    ax.plot([0,limit], [0,limit], color=COLORS["muted"], linestyle=":", linewidth=1.2, label="Equality", zorder=0)
    ax.set(xlim=(0,limit), ylim=(0,limit), xlabel="Mean predicted probability", ylabel="Observed event rate")
    for axis in (ax.xaxis,ax.yaxis):
        axis.set_major_locator(MaxNLocator(nbins=5))
        axis.set_major_formatter(PercentFormatter(1,0))
    ax.legend(loc="upper left", frameon=False, fontsize=10, labelspacing=0.25)
    label(ax, "Calibration by risk band")
    axes(ax)


def shap_plot(ax, rows):
    ranked = sorted(rows, key=lambda r:float(r["mean_abs_contribution"]), reverse=True)
    names = [FEATURES[r["feature"]] for r in ranked]
    values = [float(r["mean_abs_contribution"]) for r in ranked]
    bars = ax.barh(names, values, height=.55, color=COLORS["teal"])
    ax.invert_yaxis()
    ax.set_xlim(0, max(values)*1.18)
    ax.bar_label(bars, fmt="%.3f", padding=4, fontsize=11, color=COLORS["ink"])
    ax.spines[["left","top","right"]].set_visible(False)
    ax.tick_params(length=0,pad=5)
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color=COLORS["line"], linewidth=.65)
    ax.set_xlabel("Mean absolute SHAP contribution (log-odds)")
    label(ax, "XGBoost attribution")


def save(fig, target):
    fig.savefig(target, dpi=175, facecolor=COLORS["white"], metadata={"Software":"Prudaris Research"})
    plt.close(fig)


def validation_figure(calibration, importance, output):
    """Keep the legacy two-panel asset for existing links to the Python output."""
    style()
    fig, panels = plt.subplots(1, 2, figsize=(10.5, 4.15), layout="constrained")
    calibration_plot(panels[0], calibration)
    shap_plot(panels[1], importance)
    save(fig, output / "validation.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "outputs")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/figures")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    style()
    for filename, function, source in (
            ("cohort-calibration",cohort_plot,"metrics.csv"),
            ("holdout-calibration",calibration_plot,"calibration.csv"),
            ("shap-contributions",shap_plot,"shap_summary.csv")):
        fig, ax = plt.subplots(figsize=(5.2,3.7), layout="constrained")
        function(ax, table(args.source, source))
        save(fig, args.output / (filename+".png"))


if __name__ == "__main__":
    main()
