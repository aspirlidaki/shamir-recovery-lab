"""Plot the benchmark outcomes for 11 shares, threshold 5, and no erasures."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("results/recovery.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/recovery.png"))
    args = parser.parse_args()

    with args.input.open(newline="") as handle:
        data = [
            row for row in csv.DictReader(handle)
            if (row["n"], row["k"], row["missing"]) == ("11", "5", "0")
        ]

    methods = (
        ("lagrange", "Lagrange interpolation"),
        ("berlekamp_welch", "Berlekamp–Welch"),
        ("ed25519", "Ed25519 + interpolation"),
    )
    outcomes = (("correct", "Correct", "#14726e"),
                ("rejected", "Rejected", "#c2cbd5"),
                ("incorrect", "Wrong secret", "#ad4928"))
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.1), sharey=True, layout="constrained")
    for ax, (method, title) in zip(axes, methods):
        rows = sorted(
            (row for row in data if row["method"] == method),
            key=lambda row: int(row["corrupted"]),
        )
        if [int(row["corrupted"]) for row in rows] != list(range(12)):
            parser.error(f"missing or duplicate result rows for {method}")
        x = list(range(12))
        bottom = [0.0] * len(rows)
        for outcome, label, color in outcomes:
            heights = [100 * int(row[outcome]) / int(row["trials"]) for row in rows]
            ax.bar(x, heights, bottom=bottom, width=0.79, color=color, label=label)
            bottom = [a + b for a, b in zip(bottom, heights)]
        ax.set(title=title, xlabel="Corrupted shares", xticks=range(12),
               ylim=(0, 100))
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.18)
    axes[0].set_ylabel("Trials (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False)
    fig.suptitle("Recovery outcomes with 11 shares, threshold 5, and no missing shares",
                 fontweight="bold")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=160)
    plt.close(fig)
    print(args.output)


if __name__ == "__main__":
    main()
