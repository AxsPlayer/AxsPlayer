"""Generate header-dark.svg / header-light.svg for the GitHub profile README."""
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)

THEMES = {
    "dark": dict(bg="#0b0d10", ink="#ecebe6", muted="#8b949e", faint="#3a4049",
                 grid="#ffffff", grid_op="0.05", accent="#f0b35a"),
    "light": dict(bg="#faf9f6", ink="#16181c", muted="#5f6670", faint="#d3d6da",
                  grid="#000000", grid_op="0.05", accent="#c2570c"),
}

SANS = "'PingFang SC','Hiragino Sans GB','Noto Sans SC','Noto Sans CJK SC','Microsoft YaHei',-apple-system,'Segoe UI',sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

W, H = 1200, 360
X0, X1, Y = 64, 1136, 282
STEPS = ["prompt", "plan", "tool call", "eval", "trace", "ship"]


def svg(t):
    n = len(STEPS)
    xs = [X0 + (X1 - X0) * i / (n - 1) for i in range(n)]
    length = X1 - X0
    nodes, labels = [], []
    for i, (x, name) in enumerate(zip(xs, STEPS)):
        last = i == n - 1
        anchor = "start" if i == 0 else ("end" if last else "middle")
        if last:
            nodes.append(f'''
    <circle cx="{x:.0f}" cy="{Y}" r="6" fill="none" stroke="{t['accent']}" stroke-width="1.5" opacity="0">
      <animate attributeName="r" values="6;18" dur="2.4s" begin="2.4s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.7;0" dur="2.4s" begin="2.4s" repeatCount="indefinite"/>
    </circle>
    <circle cx="{x:.0f}" cy="{Y}" r="6" fill="{t['accent']}"/>''')
        else:
            nodes.append(f'''
    <circle cx="{x:.0f}" cy="{Y}" r="4" fill="{t['bg']}" stroke="{t['muted']}" stroke-width="1.5"/>''')
        color = t["accent"] if last else t["muted"]
        labels.append(f'<text x="{x:.0f}" y="{Y + 34}" text-anchor="{anchor}" fill="{color}">{name}</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Kexi / 柯西 — 把 Agent 从 Demo 做到上线">
  <defs>
    <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid']}"/>
    </pattern>
    <linearGradient id="fade" x1="0" x2="1">
      <stop offset="0.35" stop-color="#fff" stop-opacity="0"/>
      <stop offset="1" stop-color="#fff" stop-opacity="1"/>
    </linearGradient>
    <mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
  </defs>

  <rect width="{W}" height="{H}" rx="18" fill="{t['bg']}"/>
  <rect width="{W}" height="{H}" rx="18" fill="url(#dots)" opacity="{t['grid_op']}" mask="url(#m)"/>

  <g font-family="{MONO}" font-size="14" letter-spacing="3.5" fill="{t['muted']}">
    <text x="{X0}" y="86">KEXI / 柯西</text>
    <text x="{X1}" y="86" text-anchor="end">SHANGHAI</text>
  </g>

  <text x="{X0 - 3}" y="168" font-family="{SANS}" font-size="54" font-weight="600" letter-spacing="-0.5" fill="{t['ink']}">把 Agent 从 Demo 做到上线。</text>
  <text x="{X0}" y="212" font-family="{SANS}" font-size="20" fill="{t['muted']}">Agents, from demo to production.</text>

  <line x1="{X0}" y1="{Y}" x2="{X1}" y2="{Y}" stroke="{t['faint']}" stroke-width="1.5"/>
  <line x1="{X0}" y1="{Y}" x2="{X1}" y2="{Y}" stroke="{t['accent']}" stroke-width="1.5"
        stroke-dasharray="{length:.0f}" stroke-dashoffset="0">
    <animate attributeName="stroke-dashoffset" from="{length:.0f}" to="0" dur="2.4s" calcMode="spline"
             keySplines="0.4 0 0.2 1" keyTimes="0;1" fill="freeze"/>
  </line>
  <g>{''.join(nodes)}
  </g>
  <g font-family="{MONO}" font-size="12.5" letter-spacing="1">
    {chr(10).join('    ' + l for l in labels).strip()}
  </g>
</svg>
'''


for name, theme in THEMES.items():
    (out / f"header-{name}.svg").write_text(svg(theme), encoding="utf-8")
    print("wrote", out / f"header-{name}.svg")
