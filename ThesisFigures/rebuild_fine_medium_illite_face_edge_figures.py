"""
Rebuild Fig. 3 (illite homoaggregation) from simulation_data_3D.xlsx.

Plots:
  (a) Mean diameter vs. time
  (b) Contact area per volume vs. time

The early-time curves (0–100 steps) and the final 5,000-step values are
shown with a broken x-axis, following the layout of Fig. 3 in the paper.

Requirements:
    pip install pandas openpyxl matplotlib

Run:
    python rebuild_fig3.py
Or:
    python rebuild_fig3.py path/to/simulation_data_3D.xlsx
"""

from pathlib import Path
import sys

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D


# Use the workbook path supplied on the command line, or the default filename
# in the same folder as this script.
name = "simulation_data_3D_plate_100"
WORKBOOK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(name + ".xlsx")

# Excel worksheet : legend label : color : marker
SERIES = [
    ("illite_fine_face_to_face", "Fine illite — face-to-face", "tab:red", "o"),
    ("illite_medium_face_to_face", "Medium illite — face-to-face", "tab:blue", "o"),
    ("illite_fine_edge_to_face", "Fine illite — edge-to-face", "lightcoral", "^"),
    ("illite_medium_edge_to_face", "Medium illite — edge-to-face", "darkorange", "^"),
]

TIME_COLUMN = "time_step"
DIAMETER_COLUMN = "mean_diameter"
CONTACT_COLUMN = "contact_area_per_volume"
EARLY_TIME_MAX = 100
FINAL_TIME = 5000


def load_series(workbook):
    """Load available worksheets and validate the columns needed for Fig. 3."""
    available = []
    missing_or_empty = []

    for sheet, label, color, marker in SERIES:
        try:
            df = pd.read_excel(workbook, sheet_name=sheet)
        except ValueError:
            missing_or_empty.append(f"{sheet} (worksheet not found)")
            continue

        if df.empty:
            missing_or_empty.append(f"{sheet} (worksheet is empty)")
            continue

        required = {TIME_COLUMN, DIAMETER_COLUMN, CONTACT_COLUMN}
        absent = required.difference(df.columns)
        if absent:
            raise ValueError(
                f"Worksheet '{sheet}' is missing required columns: "
                f"{', '.join(sorted(absent))}"
            )

        df = df[[TIME_COLUMN, DIAMETER_COLUMN, CONTACT_COLUMN]].copy()
        df = df.apply(pd.to_numeric, errors="coerce").dropna()
        df = df.sort_values(TIME_COLUMN)
        available.append((sheet, label, color, marker, df))

    if not available:
        raise RuntimeError("None of the four requested worksheets contains usable data.")

    if missing_or_empty:
        print("The following requested series will be skipped:")
        for item in missing_or_empty:
            print(f"  - {item}")

    return available


def plot_fig3(workbook):
    series = load_series(workbook)

    # Layout: two panels, each with a broken x-axis to show 0–100 and step 5000.
    fig = plt.figure(figsize=(12, 5.8))
    grid = GridSpec(
        1, 4, figure=fig,
        width_ratios=[5.0, 0.65, 5.0, 0.65],
        wspace=0.12
    )

    ax_diam_early = fig.add_subplot(grid[0, 0])
    ax_diam_final = fig.add_subplot(grid[0, 1], sharey=ax_diam_early)
    ax_contact_early = fig.add_subplot(grid[0, 2])
    ax_contact_final = fig.add_subplot(grid[0, 3], sharey=ax_contact_early)

    legend_handles = []

    for sheet, label, color, marker, df in series:
        style = dict(color=color, marker=marker, linewidth=1.6,
                     markersize=3.0)

        early = df[df[TIME_COLUMN] <= EARLY_TIME_MAX]
        final = df[df[TIME_COLUMN] == FINAL_TIME]

        # Continuous curves over the first 100 simulation steps.
        ax_diam_early.plot(
            early[TIME_COLUMN].to_numpy(), early[DIAMETER_COLUMN].to_numpy(),
            markevery=5, **style
        )
        ax_contact_early.plot(
            early[TIME_COLUMN].to_numpy(), early[CONTACT_COLUMN].to_numpy(),
            markevery=5, **style
        )

        # Isolated point at step 5000, as in the published broken-axis figure.
        if not final.empty:
            ax_diam_final.plot(
                final[TIME_COLUMN].to_numpy(), final[DIAMETER_COLUMN].to_numpy(),
                linestyle="none", color=color, marker=marker, markersize=5
            )
            ax_contact_final.plot(
                final[TIME_COLUMN].to_numpy(), final[CONTACT_COLUMN].to_numpy(),
                linestyle="none", color=color, marker=marker, markersize=5
            )
        else:
            print(f"Warning: '{sheet}' has no row for time_step={FINAL_TIME}.")

        legend_handles.append(
            Line2D([0], [0], color=color, marker=marker,
                   linewidth=1.6, markersize=5, label=label)
        )

    # Axis limits and broken-axis formatting.
    for ax in (ax_diam_early, ax_contact_early):
        ax.set_xlim(0, EARLY_TIME_MAX)

    for ax in (ax_diam_final, ax_contact_final):
        ax.set_xlim(FINAL_TIME - 10, FINAL_TIME + 10)

    ax_diam_early.set_ylim(bottom=0)
    ax_contact_early.set_ylim(bottom=0)

    for ax in (ax_diam_early, ax_diam_final,
               ax_contact_early, ax_contact_final):
        ax.spines["top"].set_visible(False)
        ax.tick_params(direction="out")

    for left, right in ((ax_diam_early, ax_diam_final),
                        (ax_contact_early, ax_contact_final)):
        left.spines["right"].set_visible(False)
        right.spines["left"].set_visible(False)
        right.tick_params(left=False, labelleft=False, bottom=False,
                          labelbottom=False)

        # Diagonal marks indicate the x-axis break.
        d = 0.012
        kwargs = dict(color="black", clip_on=False, linewidth=1)
        left.plot((1-d, 1+d), (-d, +d),
                  transform=left.transAxes, **kwargs)
        left.plot((1-d, 1+d), (1-d, 1+d),
                  transform=left.transAxes, **kwargs)
        right.plot((-d, +d), (-d, +d),
                   transform=right.transAxes, **kwargs)
        right.plot((-d, +d), (1-d, 1+d),
                   transform=right.transAxes, **kwargs)

    ax_diam_early.set_ylabel("Mean diameter (nm)")
    ax_contact_early.set_ylabel("Contact area / volume (µm⁻¹)")

    ax_diam_early.set_xlabel("Time (steps)")
    ax_diam_final.set_xlabel("5,000")
    ax_contact_early.set_xlabel("Time (steps)")
    ax_contact_final.set_xlabel("5,000")

    ax_diam_early.set_title("a) Mean diameter", loc="left", fontweight="bold")
    ax_contact_early.set_title("b) Contact area", loc="left", fontweight="bold")

    fig.legend(handles=legend_handles, loc="upper center",
               bbox_to_anchor=(0.5, 0.98), ncol=2, frameon=False)
    if "3D" in name:
        fig.suptitle("Illite homoaggregation - 3D", y=1.04, fontsize=13)
    elif "2D" in name:
        fig.suptitle("Illite homoaggregation - 2D", y=1.04, fontsize=13)

    fig.subplots_adjust(top=0.82, bottom=0.16, left=0.09, right=0.98)

    output_png = workbook.with_name("rebuilt_fig3_illite"+ name+ ".png")
    output_pdf = workbook.with_name("rebuilt_fig3_illite"+ name+ ".pdf")

    fig.savefig(output_png, dpi=300, bbox_inches="tight")
    fig.savefig(output_pdf, bbox_inches="tight")
    print(f"Saved: {output_png}")
    print(f"Saved: {output_pdf}")

    plt.show()


if __name__ == "__main__":
    if not WORKBOOK.exists():
        raise FileNotFoundError(
            f"Cannot find workbook: {WORKBOOK.resolve()}\n"
            "Place simulation_data_3D.xlsx next to this script, "
            "or pass its path as an argument."
        )
    plot_fig3(WORKBOOK)