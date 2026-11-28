import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

Path('assets').mkdir(parents=True, exist_ok=True)
fig, ax = plt.subplots(figsize=(7, 9), facecolor='#0B0F19')
ax.set_facecolor('#0B0F19')

np.random.seed(42)
n_nodes = 40
x = np.random.uniform(0.08, 0.92, n_nodes)
y = np.random.uniform(0.08, 0.92, n_nodes)

# Connect nearby nodes to form neural / knowledge graph
for i in range(n_nodes):
    for j in range(i+1, n_nodes):
        dist = np.hypot(x[i]-x[j], y[i]-y[j])
        if dist < 0.26:
            alpha = max(0.12, 1.0 - dist / 0.26) * 0.45
            color = '#6366F1' if (i+j)%2 == 0 else '#38BDF8'
            ax.plot([x[i], x[j]], [y[i], y[j]], color=color, alpha=alpha, lw=1.4, zorder=1)

# Node scatter with glow
colors = np.where(np.random.rand(n_nodes) > 0.45, '#6366F1', '#38BDF8')
sizes = np.random.uniform(90, 240, n_nodes)
ax.scatter(x, y, s=sizes, c=colors, alpha=0.9, edgecolors='#FFFFFF', linewidths=1.8, zorder=3)

# Core glowing hubs
ax.scatter([0.5, 0.3, 0.7], [0.5, 0.3, 0.7], s=[1200, 800, 900], c=['#6366F1', '#38BDF8', '#818CF8'], alpha=0.25, zorder=0)

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis('off')

out_path = Path('assets/datamind_hero.png')
plt.savefig(out_path, dpi=180, bbox_inches='tight', pad_inches=0, facecolor='#0B0F19')
plt.close()
print(f"SUCCESS: Generated {out_path.resolve()}")
