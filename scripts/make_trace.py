"""Generate trace-dark.svg / trace-light.svg: an animated agent-trace waterfall card."""
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)

THEMES = {
    "dark": dict(bg="#0b0d10", ink="#ecebe6", muted="#8b949e", faint="#262b33",
                 bar="#5b6573", accent="#f0b35a", ok="#7ccf9a"),
    "light": dict(bg="#faf9f6", ink="#16181c", muted="#5f6670", faint="#e4e6e9",
                  bar="#a3aab3", accent="#c2570c", ok="#2f8a55"),
}
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

W, H = 1200, 430
LX, BX0, BX1 = 64, 400, 930        # label x, bar area
T = 4.8                              # total seconds of the trace
# (indent, name, start, dur, note, kind)
SPANS = [
    (0, "agent.run",      0.00, 4.80, "",          "root"),
    (1, "plan",           0.00, 0.42, "",          "span"),
    (1, "tool.search",    0.42, 0.95, "3 calls",   "span"),
    (1, "tool.code_exec", 1.37, 1.35, "",          "span"),
    (1, "eval.check",     2.72, 0.60, "pass",      "eval"),
    (1, "respond",        3.32, 1.48, "",          "ship"),
]


def sx(s):
    return BX0 + (BX1 - BX0) * s / T


def svg(t):
    rows = []
    y0, dy = 132, 40
    for i, (ind, name, st, du, note, kind) in enumerate(SPANS):
        y = y0 + i * dy
        x, w = sx(st), sx(st + du) - sx(st)
        begin = 0.3 + i * 0.35
        color = {"root": t["muted"], "span": t["bar"], "eval": t["ok"], "ship": t["accent"]}[kind]
        prefix = "" if ind == 0 else ("└─ " if i == len(SPANS) - 1 else "├─ ")
        label_col = t["ink"] if ind == 0 else t["muted"]
        h = 4 if kind == "root" else 12
        rows.append(f'''
  <g opacity="0">
    <animate attributeName="opacity" from="0" to="1" dur="0.3s" begin="{begin:.2f}s" fill="freeze"/>
    <text x="{LX}" y="{y + 4}" fill="{label_col}"><tspan fill="{t['faint'] if t is THEMES['light'] else '#3a4049'}">{prefix}</tspan>{name}</text>
    <rect x="{x:.1f}" y="{y - h / 2 - 1:.1f}" width="0" height="{h}" rx="{h / 2 if kind == 'root' else 3}" fill="{color}">
      <animate attributeName="width" from="0" to="{w:.1f}" dur="{max(0.35, du * 0.25):.2f}s" begin="{begin:.2f}s" fill="freeze"
               calcMode="spline" keySplines="0.4 0 0.2 1" keyTimes="0;1"/>
    </rect>
    <text x="{BX1 + 32}" y="{y + 4}" fill="{t['muted']}">{du:.2f}s</text>
    {f'<text x="{W - 64}" y="{y + 4}" text-anchor="end" fill="{color}">{note}</text>' if note else ''}
  </g>''')
    end = 0.3 + len(SPANS) * 0.35 + 0.4
    grid = "".join(
        f'<line x1="{sx(s):.1f}" y1="112" x2="{sx(s):.1f}" y2="{y0 + (len(SPANS) - 1) * dy + 16}" stroke="{t["faint"]}" stroke-dasharray="2 4"/>'
        f'<text x="{sx(s):.1f}" y="104" text-anchor="middle" fill="{t["muted"]}" font-size="11" opacity="0.7">{s:.0f}s</text>'
        for s in range(0, 5))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Sample agent trace">
  <rect width="{W}" height="{H}" rx="18" fill="{t['bg']}"/>
  <g font-family="{MONO}" font-size="14" letter-spacing="0.5">
  <text x="{LX}" y="64" fill="{t['muted']}" letter-spacing="3.5">TRACE</text>
  <text x="{LX + 78}" y="64" fill="{t['ink']}">run_7f3a</text>
  <text x="{W - 64}" y="64" text-anchor="end" fill="{t['muted']}" opacity="0.7">sample · 示意</text>
  {grid}
  {''.join(rows)}
  <g opacity="0">
    <animate attributeName="opacity" from="0" to="1" dur="0.4s" begin="{end:.2f}s" fill="freeze"/>
    <line x1="{LX}" y1="{H - 74}" x2="{W - 64}" y2="{H - 74}" stroke="{t['faint']}"/>
    <text x="{LX}" y="{H - 42}" fill="{t['muted']}">tokens <tspan fill="{t['ink']}">18.4k</tspan>   cost <tspan fill="{t['ink']}">$0.031</tspan>   latency <tspan fill="{t['ink']}">4.80s</tspan></text>
    <circle cx="{W - 140}" cy="{H - 47}" r="5" fill="{t['accent']}">
      <animate attributeName="opacity" values="1;0.35;1" dur="2s" repeatCount="indefinite"/>
    </circle>
    <text x="{W - 64}" y="{H - 42}" text-anchor="end" fill="{t['accent']}">shipped</text>
  </g>
  </g>
</svg>
'''


for name, theme in THEMES.items():
    (out / f"trace-{name}.svg").write_text(svg(theme), encoding="utf-8")
    print("wrote", out / f"trace-{name}.svg")
