# %%
"""k* lookup plot for the polygon vs point MBTiles comparison.

Writes fig3_kstar_P_V.png next to this file.

  python pipeline/polygon-vs-point-mbtiles-comparison-study/plot_tileset_size.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm
from matplotlib.ticker import FuncFormatter

# CA tracts, tippecanoe --drop-rate=2, simplified polygon recipe.
alpha = 7.75
beta = 2.08
sci6 = FuncFormatter(lambda v, _pos: "0" if v == 0 else f"{v / 1e6:g}e6")

P_grid = np.linspace(0, 40e6, 400)
V_grid = np.linspace(0.15e6, 13e6, 400)
PP, VV = np.meshgrid(P_grid, V_grid)
k_star = alpha * PP / (beta * VV)
k_levels = np.arange(10, 211, 20)

P_ca = 39_287_377
ca_layers = [
    (P_ca, 2_494_382, "CA tracts", "o", "white"),
    (P_ca, 4_445_775, "CA BGs", "s", "white"),
    (P_ca, 7_820_382, "CA tracts, no simplify", "o", "#ffe082"),
    (P_ca, 12_452_132, "CA BGs, no simplify", "s", "#ffe082"),
]

# %%
here = Path(__file__).resolve().parent
fig, ax = plt.subplots(figsize=(7.2, 5.0))
norm = BoundaryNorm(k_levels, ncolors=256, extend="both")
mesh = ax.contourf(PP, VV, k_star, levels=k_levels, cmap="plasma", norm=norm, extend="both")
ax.contour(PP, VV, k_star, levels=k_levels, colors="white", linewidths=0.4, alpha=0.7)
for p, v, label, marker, facecolor in ca_layers:
    ax.scatter(
        p, v, color=facecolor, edgecolors="black", marker=marker, s=48, zorder=3, label=label
    )
cbar = fig.colorbar(mesh, ax=ax, ticks=k_levels)
cbar.set_label(r"$k^\ast = \alpha P/(\beta V)$")
ax.set_xlabel("Total population $P$")
ax.set_ylabel(r"Stored vertices $V_{\mathrm{pyr}}$")
ax.set_xlim(P_grid[0], P_grid[-1])
ax.set_ylim(V_grid[0], V_grid[-1])
ax.xaxis.set_major_formatter(sci6)
ax.yaxis.set_major_formatter(sci6)
ax.legend(loc="upper left")
fig.tight_layout()
out3 = here / "fig3_kstar_P_V.png"
fig.savefig(out3, dpi=150)
plt.show()
print(out3)
