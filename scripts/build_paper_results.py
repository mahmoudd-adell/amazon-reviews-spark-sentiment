"""Rebuild the paper's tables, figures and quoted numbers from measured results.

Usage (from the project folder):
    python scripts/build_paper_results.py
    python scripts/build_paper_results.py --source notebooks/member2_results/full

The second form imports a new notebook run into results/ and figures/ first.
Nothing is typed by hand: every value comes from scaling_metrics.csv and
experiment_metadata.json.
"""
import argparse
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RESULTS, FIGURES, PAPER = ROOT / "results", ROOT / "figures", ROOT / "paper" / "results"
SHORT = {"Logistic Regression": "LR", "Naive Bayes": "NB"}
SIZE = {0.1: "Ten", 0.5: "Fifty", 1.0: "Full"}
TARGET = 0.85


def import_run(source):
    meta = json.loads((source / "experiment_metadata.json").read_text())
    if meta["run_mode"] != "full" or not meta.get("scaling_completed"):
        raise SystemExit("Only a completed full run can be used in the paper.")
    for f in [*source.glob("*.csv"), *source.glob("*.json")]:
        shutil.copy(f, RESULTS / f.name)
    for f in source.glob("*.png"):
        shutil.copy(f, FIGURES / f.name)


def scalability_figure(df):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    low = min(0.80, df[["accuracy", "weighted_f1"]].min().min() - 0.01)
    high = max(0.92, df[["accuracy", "weighted_f1"]].max().max() + 0.01)
    panels = [("accuracy", "Accuracy", "Score"),
              ("weighted_f1", "Weighted F1", "Score"),
              ("fit_seconds", "Training time", "Seconds")]
    for ax, (col, title, ylabel) in zip(axes, panels):
        for (name, g), color in zip(df.groupby("model"), ["#285F8B", "#C8702A"]):
            g = g.sort_values("train_rows")
            x = g["train_rows"] / 1e6
            ax.plot(x, g[col], marker="o", color=color, label=name + (" (fit)" if col == "fit_seconds" else ""))
            for k, (xi, yi) in enumerate(zip(x, g[col])):
                beside = col == "fit_seconds" and k == 0
                ax.annotate(f"{yi:.1f}" if col == "fit_seconds" else f"{yi:.3f}", (xi, yi),
                            textcoords="offset points", xytext=(-7, -3) if beside else (0, 7),
                            ha="right" if beside else "center", fontsize=9)
        ax.set(title=title, xlabel="Training reviews (millions)", ylabel=ylabel)
        ax.set_xlim(0, df["train_rows"].max() / 1e6 * 1.08)
        ax.grid(alpha=0.25)
    for ax in axes[:2]:
        ax.set_ylim(low, high)
    axes[1].axhline(TARGET, ls="--", color="gray", lw=1)
    axes[1].text(0.05, TARGET + 0.001, "Target (0.85)", fontsize=9, color="#555555")
    feat = df.drop_duplicates("train_rows").sort_values("train_rows")
    axes[2].plot(feat["train_rows"] / 1e6, feat["feature_seconds"], marker="s", ls="--",
                 color="#555555", label="TF-IDF preparation (shared)")
    for xi, yi in zip(feat["train_rows"] / 1e6, feat["feature_seconds"]):
        axes[2].annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points",
                         xytext=(0, 7), ha="center", fontsize=9)
    axes[2].set_ylim(0, feat["feature_seconds"].max() * 1.15)
    axes[0].legend(fontsize=9, loc="center right")
    axes[1].legend(fontsize=9, loc="center right", bbox_to_anchor=(1, 0.58))
    axes[2].legend(fontsize=9, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIGURES / "scalability.png", dpi=180)
    plt.close(fig)


def tables(df):
    def table(spec, header, rows):
        return (r"\begin{tabular}{" + spec + "}\n" + r"\toprule " + header + r" \\" + "\n" + r"\midrule" + "\n" +
                "\n".join(rows) + "\n" + r"\bottomrule" + "\n" + r"\end{tabular}")
    full = df[df["train_fraction"] == 1.0]
    (PAPER / "model_table.tex").write_text(table("lrrrrr", "Model & Acc. & W-F1 & P+ & R+ & Fit (s)", [
        f"{SHORT[r.model]} & {r.accuracy:.4f} & {r.weighted_f1:.4f} & {r.positive_precision:.4f} & "
        f"{r.positive_recall:.4f} & {r.fit_seconds:.1f}" + r" \\" for r in full.itertuples()]))
    (PAPER / "scaling_table.tex").write_text(table("rrlrrr", r"\% & Rows & Model & Acc. & W-F1 & Fit (s)", [
        f"{100 * r.train_fraction:.0f} & {r.train_rows:,} & {SHORT[r.model]} & {r.accuracy:.4f} & "
        f"{r.weighted_f1:.4f} & {r.fit_seconds:.1f}" + r" \\" for r in df.itertuples()]))


def summaries(df, meta):
    get = {(r.model, r.train_fraction): r for r in df.itertuples()}
    full = [get[m, 1.0] for m in SHORT]
    best, fastest = max(full, key=lambda r: r.weighted_f1), min(full, key=lambda r: r.fit_seconds)
    met = "met" if best.weighted_f1 >= TARGET else "did not meet"
    base = (f"{best.model} gave the highest weighted F1 ({best.weighted_f1:.4f}) and {met} the 0.85 objective. "
            f"{fastest.model} was faster to fit on the complete training set ({fastest.fit_seconds:.2f} s).")
    (PAPER / "abstract_summary.tex").write_text(base)
    (PAPER / "conclusion_summary.tex").write_text(
        base + " These measurements quantify the accuracy--cost trade-off for this particular dataset and execution environment.")
    text = base
    for m in SHORT:
        a, b = get[m, 0.1], get[m, 1.0]
        text += (f" For {m}, weighted F1 increased by {100 * (b.weighted_f1 - a.weighted_f1):.2f} percentage points from "
                 f"{a.weighted_f1:.4f} to {b.weighted_f1:.4f}, while measured classifier fitting time changed from "
                 f"{a.fit_seconds:.2f} to {b.fit_seconds:.2f} seconds.")
    text += (f" On the full split, the best model's false positive and false negative counts were {best.fp:,} and "
             f"{best.fn:,}, respectively. Timings are single observations, not repeated benchmarks.")
    a, b, c = (get[best.model, f] for f in (0.1, 0.5, 1.0))
    text += (f" Most of the gain came early: for {best.model}, moving from 10\\% to 50\\% of the data added "
             f"{100 * (b.weighted_f1 - a.weighted_f1):.2f} points, while moving from 50\\% to 100\\% added only "
             f"{100 * (c.weighted_f1 - b.weighted_f1):.2f} points and raised feature preparation plus fitting time from "
             f"{b.feature_seconds + b.fit_seconds:.1f} to {c.feature_seconds + c.fit_seconds:.1f} seconds.")
    (PAPER / "discussion_summary.tex").write_text(text)
    (PAPER / "full_run_marker.tex").write_text(
        rf"\newcommand{{\TrainRows}}{{{meta['train_rows']:,}}}" + "\n" +
        rf"\newcommand{{\TestRows}}{{{meta['test_rows']:,}}}" + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", type=Path, help="folder with a completed full notebook run")
    args = p.parse_args()
    for d in (RESULTS, FIGURES, PAPER):
        d.mkdir(parents=True, exist_ok=True)
    if args.source:
        import_run(args.source)
    data = pd.read_csv(RESULTS / "scaling_metrics.csv")
    metadata = json.loads((RESULTS / "experiment_metadata.json").read_text())
    if len(data) != 6 or set(data["train_fraction"]) != set(SIZE):
        raise SystemExit("Expected both models at 10%, 50% and 100%.")
    scalability_figure(data)
    tables(data)
    summaries(data, metadata)
    for name in ("class_distribution", "model_comparison", "confusion_matrices", "scalability", "training_time"):
        shutil.copy(FIGURES / f"{name}.png", PAPER / f"{name}.png")
    print("Paper results rebuilt. Storage used by this run:", metadata["storage"])
