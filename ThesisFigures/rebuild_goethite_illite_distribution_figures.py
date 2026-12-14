#!/usr/bin/env python3
"""
Rebuild adapted versions of Figs. 3, 5, 7 and 8 from Zech et al. (2020)
for the mixture: fine illite + coarse goethite, with negatively charged
illite edges.

Input:
    simulation_data_3D.xlsx

The script automatically discovers sheets named:
    goethite_illite_<goethite solid-area percentage>

Examples:
    goethite_illite_5
    goethite_illite_45
    goethite_illite_55
    goethite_illite_95

Any additional percentage can be added as another sheet with the same
column layout. No list of mixing ratios is hard-coded.

IMPORTANT:
- The Excel workbook contains time-series summary statistics, not particle
  coordinates or mineral-resolved particle labels. Therefore this script
  rebuilds quantitative plots, not the particle morphology snapshots.
- The paper's Fig. 8 distinguishes discrete illite and goethite. The current
  workbook only provides their combined discrete solid area, so this script
  plots the total discrete fraction and labels it accordingly.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


SHEET_PATTERN = re.compile(r"^goethite_illite_(?P<ratio>\d+(?:\.\d+)?)$", re.I)

REQUIRED_COLUMNS = {
    "time_step",
    "n_solids",
    "n_particles",
    "n_composites",
    "n_solids_in_composites",
    "n_solids_in_discrete_BUs",
    "mean_particle_size",
    "specific_surface_area",
    "contact_area_per_volume",
    "mean_diameter",
}


def load_mixtures(workbook: Path) -> dict[float, pd.DataFrame]:
    """Load every matching mixture sheet; the percentage is read from its name."""
    book = pd.ExcelFile(workbook)
    mixtures: dict[float, pd.DataFrame] = {}

    for sheet in book.sheet_names:
        match = SHEET_PATTERN.match(sheet.strip())
        if not match:
            continue

        ratio = float(match.group("ratio"))
        df = pd.read_excel(workbook, sheet_name=sheet)

        # Ignore empty placeholder sheets.
        if df.empty:
            continue

        missing = REQUIRED_COLUMNS.difference(df.columns)
        if missing:
            raise ValueError(
                f"Sheet '{sheet}' is missing required columns: "
                + ", ".join(sorted(missing))
            )

        df = df.copy()
        for col in REQUIRED_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df.dropna(subset=["time_step", "mean_diameter",
                               "contact_area_per_volume"])
        df = df.sort_values("time_step").drop_duplicates("time_step")

        # Keep the actual input ratio as metadata, rather than relying on
        # a fixed list such as [5, 45, 55, 95].
        df["goethite_pct"] = ratio
        df["illite_pct"] = 100.0 - ratio
        mixtures[ratio] = df

    if not mixtures:
        raise ValueError(
            "No data sheets found. Expected sheet names like "
            "'goethite_illite_5' or 'goethite_illite_42.5'."
        )

    return dict(sorted(mixtures.items()))


def final_rows(mixtures: dict[float, pd.DataFrame]) -> pd.DataFrame:
    """Return the last available time step for each mixing ratio."""
    rows = []
    for ratio, df in mixtures.items():
        row = df.iloc[-1].copy()
        row["goethite_pct"] = ratio
        row["illite_pct"] = 100.0 - ratio
        rows.append(row)
    return pd.DataFrame(rows).sort_values("goethite_pct")


def plot_mean_diameter_contact_area_over_time_2D(mixtures: dict[float, pd.DataFrame], outdir: Path) -> None:
    """
    Fig. 3-style time evolution, adapted to the goethite–illite mixtures:
    mean diameter and contact area per volume for each mixing ratio.
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), constrained_layout=True)

    for ratio, df in mixtures.items():
        label = f"{ratio:g}% goethite / {100-ratio:g}% illite"
        axes[0].plot(df["time_step"].to_numpy(), df["mean_diameter"].to_numpy(),
                     linewidth=1.7, label=label)
        axes[1].plot(df["time_step"].to_numpy(), df["contact_area_per_volume"].to_numpy(),
                     linewidth=1.7, label=label)

    axes[0].set_title("Mean aggregate diameter")
    axes[0].set_xlabel("Time step")
    axes[0].set_ylabel("Mean diameter (nm)")
    axes[1].set_title("Contact area per volume")
    axes[1].set_xlabel("Time step")
    axes[1].set_ylabel(r"Contact area / volume ($L^{-1}$)")

    for ax in axes:
        ax.grid(True, alpha=0.25)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))

    axes[1].legend(title="Mixture", frameon=False, fontsize=8)
    fig.suptitle("Fine illite + coarse goethite: temporal evolution")
    fig.savefig(outdir / "mean_diameter_contact_area_over_time_2D.png", dpi=300)
    fig.savefig(outdir / "mean_diameter_contact_area_over_time_2D.pdf")
    plt.close(fig)


def plot_mean_diameter_contact_area_over_distribution(mixtures: dict[float, pd.DataFrame], outdir: Path) -> None:
    """
    Fig. 5-style composition dependence, adapted to this mineral pair.
    Values are taken at the last available time step in each sheet.
    """
    end = final_rows(mixtures)
    x = end["goethite_pct"].to_numpy()

    fig, ax1 = plt.subplots(figsize=(7.5, 5), constrained_layout=True)
    ax2 = ax1.twinx()

    l1 = ax1.plot(x, end["mean_diameter"].to_numpy(), marker="o",
                  linewidth=1.8, label="Mean diameter")
    l2 = ax2.plot(x, end["contact_area_per_volume"].to_numpy(), marker="s",
                  linewidth=1.8, linestyle="--",
                  label="Contact area per volume")

    ax1.set_xlabel("Coarse goethite addition (solid area %)")
    ax1.set_ylabel("Mean diameter (nm)")
    ax2.set_ylabel(r"Contact area / volume ($L^{-1}$)")
    ax1.set_title("Final aggregate properties versus mixing ratio")
    ax1.grid(True, alpha=0.25)
    ax1.xaxis.set_major_locator(MaxNLocator(integer=True))

    lines = l1 + l2
    ax1.legend(lines, [line.get_label() for line in lines],
               frameon=False, loc="best")

    fig.savefig(outdir / "mean_diameter_contact_area_over_distribution.png", dpi=300)
    fig.savefig(outdir / "mean_diameter_contact_area_over_distribution.pdf")
    plt.close(fig)


def plot_mean_diameter_over_distribution_and_time_3D(mixtures: dict[float, pd.DataFrame], outdir: Path) -> None:
    """
    Fig. 7-style 3D presentation: mean diameter as a function of time and
    goethite addition. Each mixture is a separate trajectory.
    """
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

    fig = plt.figure(figsize=(9, 6.5), constrained_layout=True)
    ax = fig.add_subplot(111, projection="3d")

    for ratio, df in mixtures.items():
        ax.plot(
            df["time_step"].to_numpy(),
            np.full(len(df), ratio),
            df["mean_diameter"].to_numpy(),
            linewidth=1.5,
            label=f"{ratio:g}%"
        )

    ax.set_xlabel("Time step")
    ax.set_ylabel("Coarse goethite (solid area %)")
    ax.set_zlabel("Mean diameter (nm)")
    ax.set_title("Heteroaggregation: mean diameter over time and composition")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(title="Goethite", frameon=False, loc="upper left",
              bbox_to_anchor=(1.02, 1.0))

    fig.savefig(outdir / "mean_diameter_over_distribution_and_time_3D.png",
                dpi=300, bbox_inches="tight")
    fig.savefig(outdir / "mean_diameter_over_distribution_and_time_3D.pdf",
                bbox_inches="tight")
    plt.close(fig)



def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plot fine-illite/coarse-goethite simulation summaries."
    )
    parser.add_argument(
        "workbook", nargs="?", default="simulation_data_2D_500.xlsx",
        help="Excel workbook (default: simulation_data_3D.xlsx)"
    )
    parser.add_argument(
        "--outdir", default="reconstructed_figures",
        help="Output directory (default: reconstructed_figures)"
    )
    args = parser.parse_args()

    workbook = Path(args.workbook)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    mixtures = load_mixtures(workbook)
    print("Loaded goethite additions (%):", ", ".join(
        f"{x:g}" for x in mixtures
    ))

    plot_mean_diameter_contact_area_over_time_2D(mixtures, outdir)
    plot_mean_diameter_contact_area_over_distribution(mixtures, outdir)
    plot_mean_diameter_over_distribution_and_time_3D(mixtures, outdir)

    print(f"Figures saved in: {outdir.resolve()}")


if __name__ == "__main__":
    main()
