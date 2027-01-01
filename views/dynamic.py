"""Dynamic interactive HTML5 Canvas & SVG components for ITI Examination System.

Self-contained (zero external CDN dependencies, zero brittle parent-DOM hacks).
Every component automatically matches Streamlit's active Light / Dark mode and
respects prefers-reduced-motion.
"""

from __future__ import annotations

import html
import json

import streamlit.components.v1 as components


def _palette(is_dark: bool) -> dict[str, str]:
    if is_dark:
        return {
            "bg": "#141419",
            "card": "#191920",
            "text": "#F2F0F3",
            "muted": "rgba(242,240,243,0.72)",
            "border": "rgba(255,255,255,0.11)",
            "accent": "#D63B3B",
            "accent2": "#FF6B6B",
            "glow": "rgba(201,42,42,0.28)",
            "particle": "224,72,72",
            "line": "214,59,59",
            "track": "rgba(255,255,255,0.10)",
        }
    return {
        "bg": "#FAF7F7",
        "card": "#FFFFFF",
        "text": "#1B1B1E",
        "muted": "rgba(27,27,30,0.68)",
        "border": "rgba(158,27,27,0.15)",
        "accent": "#9E1B1B",
        "accent2": "#C92A2A",
        "glow": "rgba(158,27,27,0.16)",
        "particle": "158,27,27",
        "line": "158,27,27",
        "track": "rgba(158,27,27,0.12)",
    }


def render_login_hero(is_dark: bool, logo_uri: str | None) -> None:
    """Interactive Canvas constellation + drifting aurora waves hero for the login page."""
    p = _palette(is_dark)
    logo_block = (
        f'<div class="logo-plate"><img src="{logo_uri}" alt="ITI logo"/></div>'
        if logo_uri
        else ""
    )
    doc = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 100%; height: 100%; background: transparent; overflow: hidden;
               font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: {p['text']}; }}
  .hero {{
    position: relative; width: 100%; height: 500px; border-radius: 22px; overflow: hidden;
    background: {p['bg']}; border: 1px solid {p['border']};
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 34px 36px;
    box-shadow: 0 20px 50px rgba(0,0,0,{0.35 if is_dark else 0.08});
  }}
  canvas#fx {{ position: absolute; inset: 0; width: 100%; height: 100%; z-index: 0; }}
  .orb {{
    position: absolute; border-radius: 50%; filter: blur(55px); pointer-events: none; z-index: 0;
    animation: drift 12s ease-in-out infinite alternate;
  }}
  .orb1 {{ width: 320px; height: 320px; top: -110px; left: -80px; background: {p['glow']}; }}
  .orb2 {{ width: 260px; height: 260px; bottom: -100px; right: -50px; background: rgba(201,42,42,{0.22 if is_dark else 0.12}); animation-delay: -5s; }}
  @keyframes drift {{
    0% {{ transform: translate(0, 0) scale(1); }}
    50% {{ transform: translate(35px, 25px) scale(1.14); }}
    100% {{ transform: translate(-18px, 40px) scale(0.95); }}
  }}
  .content {{ position: relative; z-index: 2; }}
  .top-row {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 18px; }}
  .logo-plate {{
    display: inline-flex; padding: 8px 14px; border-radius: 12px;
    background: rgba(247,245,245,0.97); border: 1px solid rgba(158,27,27,0.22);
    box-shadow: 0 6px 18px rgba(0,0,0,0.12);
    animation: pop 0.55s cubic-bezier(.22,1,.36,1) both;
  }}
  .logo-plate img {{ height: 38px; display: block; }}
  .pill {{
    display: inline-flex; align-items: center; gap: 8px; padding: 6px 14px;
    border-radius: 999px; font-size: 11px; font-weight: 800; letter-spacing: 0.12em;
    text-transform: uppercase; color: {p['accent']};
    background: rgba(158,27,27,{0.22 if is_dark else 0.09});
    border: 1px solid rgba(201,42,42,0.35);
    animation: pop 0.55s 0.08s cubic-bezier(.22,1,.36,1) both;
  }}
  .dot {{ width: 7px; height: 7px; border-radius: 50%; background: #2EA05F; position: relative; }}
  .dot::after {{
    content: ""; position: absolute; inset: 0; border-radius: 50%; background: #2EA05F;
    animation: ping 1.6s ease-out infinite;
  }}
  @keyframes ping {{ 0% {{ transform: scale(1); opacity: 0.9; }} 100% {{ transform: scale(2.6); opacity: 0; }} }}
  h1 {{
    font-size: clamp(32px, 5vw, 50px); font-weight: 900; line-height: 0.98;
    letter-spacing: -0.03em; text-transform: uppercase; margin-bottom: 14px;
  }}
  .word {{
    display: inline-block; opacity: 0; transform: translateY(20px);
    animation: wordIn 0.6s cubic-bezier(.22,1,.36,1) forwards;
  }}
  .word.accent {{
    background: linear-gradient(90deg, {p['accent']}, {p['accent2']}, {p['accent']});
    background-size: 220% auto;
    -webkit-background-clip: text; background-clip: text; color: transparent;
    animation: wordIn 0.6s cubic-bezier(.22,1,.36,1) forwards, shine 4.5s linear infinite;
  }}
  @keyframes wordIn {{ to {{ opacity: 1; transform: translateY(0); }} }}
  @keyframes shine {{ to {{ background-position: 220% center; }} }}
  @keyframes pop {{ from {{ opacity: 0; transform: translateY(10px) scale(0.96); }} to {{ opacity: 1; transform: none; }} }}
  p.lead {{
    font-size: 14.5px; line-height: 1.55; color: {p['muted']}; max-width: 48ch; margin-bottom: 22px;
    opacity: 0; animation: wordIn 0.65s 0.34s cubic-bezier(.22,1,.36,1) forwards;
  }}
  .features {{ border-top: 1px solid {p['border']}; position: relative; z-index: 2; }}
  .feat {{
    display: grid; grid-template-columns: 155px 1fr; gap: 14px; align-items: center;
    padding: 13px 10px; border-bottom: 1px solid {p['border']}; border-radius: 8px;
    cursor: default; transition: transform 0.22s ease, background 0.22s ease;
    opacity: 0; animation: wordIn 0.55s cubic-bezier(.22,1,.36,1) forwards;
  }}
  .feat:hover {{ transform: translateX(8px); background: rgba(158,27,27,{0.16 if is_dark else 0.07}); }}
  .ft {{ font-size: 12px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: {p['accent']}; }}
  .fd {{ font-size: 13px; color: {p['muted']}; line-height: 1.4; }}
  @media (max-width: 560px) {{
    .hero {{ height: 540px; padding: 24px 20px; }}
    .feat {{ grid-template-columns: 1fr; gap: 4px; padding: 10px 6px; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ animation: none !important; opacity: 1 !important; transform: none !important; }}
  }}
</style></head>
<body>
<div class="hero" id="hero">
  <div class="orb orb1"></div>
  <div class="orb orb2"></div>
  <canvas id="fx"></canvas>
  <div class="content">
    <div class="top-row">
      {logo_block}
      <div class="pill"><span class="dot"></span><span id="statusText">LIVE ASSESSMENT ENGINE</span></div>
    </div>
    <h1>
      <span class="word" style="animation-delay:0.06s">ITI</span>
      <span class="word accent" style="animation-delay:0.14s">EXAMINATION</span><br/>
      <span class="word" style="animation-delay:0.22s">SYSTEM</span>
    </h1>
    <p class="lead">
      A high-precision assessment platform for instructors to author exams and track
      analytics, and for students to take timed exams with automatic submission.
    </p>
  </div>
  <div class="features">
    <div class="feat" style="animation-delay:0.42s">
      <div class="ft">Live Countdown</div>
      <div class="fd">Sticky 1-second timer synced to SQL Server time with auto-submit safety.</div>
    </div>
    <div class="feat" style="animation-delay:0.50s">
      <div class="ft">Smart Security</div>
      <div class="fd">Grades, scores, and answers stay locked server-side until after EndDate.</div>
    </div>
    <div class="feat" style="animation-delay:0.58s">
      <div class="ft">Full Analytics</div>
      <div class="fd">Interactive grade charts, question banks, and post-exam answer reviews.</div>
    </div>
  </div>
</div>
<script>
  const statusList = ["LIVE ASSESSMENT ENGINE", "SQL SERVER PROTECTED", "TIMED AUTO-SUBMISSION", "INSTANT POST-EXAM REVIEW"];
  let sIdx = 0;
  setInterval(() => {{
    sIdx = (sIdx + 1) % statusList.length;
    const el = document.getElementById("statusText");
    if (el) {{ el.style.opacity = 0; setTimeout(() => {{ el.textContent = statusList[sIdx]; el.style.opacity = 1; }}, 180); }}
  }}, 3200);
  document.getElementById("statusText").style.transition = "opacity 0.25s ease";

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canvas = document.getElementById("fx");
  const ctx = canvas.getContext("2d");
  const hero = document.getElementById("hero");
  let w = 0, h = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
  let mouse = {{ x: -999, y: -999 }};
  const nodes = [];
  const COUNT = 38;

  function resize() {{
    const r = hero.getBoundingClientRect();
    w = r.width; h = r.height;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resize();
  window.addEventListener("resize", resize);
  hero.addEventListener("mousemove", e => {{
    const r = hero.getBoundingClientRect();
    mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top;
  }});
  hero.addEventListener("mouseleave", () => {{ mouse.x = -999; mouse.y = -999; }});

  for (let i = 0; i < COUNT; i++) {{
    nodes.push({{
      x: Math.random() * (w || 600),
      y: Math.random() * (h || 480),
      vx: (Math.random() - 0.5) * 0.48,
      vy: (Math.random() - 0.5) * 0.48,
      r: 1.5 + Math.random() * 2.1,
    }});
  }}

  function frame() {{
    ctx.clearRect(0, 0, w, h);
    for (let i = 0; i < nodes.length; i++) {{
      const n = nodes[i];
      n.x += n.vx; n.y += n.vy;
      if (n.x < 0 || n.x > w) n.vx *= -1;
      if (n.y < 0 || n.y > h) n.vy *= -1;

      const md = Math.hypot(n.x - mouse.x, n.y - mouse.y);
      if (md < 120) {{
        const force = (120 - md) / 120 * 0.04;
        n.x -= (mouse.x - n.x) * force;
        n.y -= (mouse.y - n.y) * force;
      }}

      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
      ctx.fillStyle = "rgba({p['particle']}, 0.55)";
      ctx.fill();

      for (let j = i + 1; j < nodes.length; j++) {{
        const m = nodes[j];
        const dist = Math.hypot(n.x - m.x, n.y - m.y);
        if (dist < 115) {{
          ctx.beginPath();
          ctx.moveTo(n.x, n.y); ctx.lineTo(m.x, m.y);
          ctx.strokeStyle = `rgba({p['line']}, ${{(1 - dist / 115) * 0.24}})`;
          ctx.lineWidth = 1;
          ctx.stroke();
        }}
      }}
      if (md < 145) {{
        ctx.beginPath();
        ctx.moveTo(n.x, n.y); ctx.lineTo(mouse.x, mouse.y);
        ctx.strokeStyle = `rgba({p['line']}, ${{(1 - md / 145) * 0.48}})`;
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }}
    }}
    if (!reduced) requestAnimationFrame(frame);
  }}
  frame();
</script>
</body></html>"""
    components.html(doc, height=516, scrolling=False)


def render_animated_banner(
    eyebrow: str,
    title: str,
    subtitle: str,
    is_dark: bool,
    badge_text: str | None = None,
) -> None:
    """Compact animated editorial page header with flowing dark-red wave canvas."""
    p = _palette(is_dark)
    badge_html = (
        f'<div class="badge"><span class="dot"></span>{html.escape(badge_text)}</div>'
        if badge_text
        else ""
    )
    doc = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 100%; background: transparent; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: {p['text']}; }}
  .wrap {{
    position: relative; width: 100%; height: 112px; border-radius: 16px; overflow: hidden;
    background: {p['bg']}; border: 1px solid {p['border']};
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
    padding: 0 26px;
    animation: enter 0.45s cubic-bezier(.22,1,.36,1) both;
  }}
  @keyframes enter {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
  canvas {{ position: absolute; inset: 0; width: 100%; height: 100%; z-index: 0; }}
  .left {{ position: relative; z-index: 2; }}
  .eyebrow {{
    font-size: 11px; font-weight: 800; letter-spacing: 0.16em; text-transform: uppercase;
    color: {p['accent']}; margin-bottom: 4px;
  }}
  h1 {{ font-size: clamp(22px, 3vw, 31px); font-weight: 900; letter-spacing: -0.025em; text-transform: uppercase; line-height: 1.05; }}
  .sub {{ font-size: 13px; color: {p['muted']}; margin-top: 5px; }}
  .badge {{
    position: relative; z-index: 2; display: inline-flex; align-items: center; gap: 8px;
    padding: 7px 14px; border-radius: 999px; font-size: 11px; font-weight: 800;
    letter-spacing: 0.08em; text-transform: uppercase; color: {p['accent']};
    background: rgba(158,27,27,{0.20 if is_dark else 0.08});
    border: 1px solid rgba(201,42,42,0.35); white-space: nowrap;
  }}
  .dot {{ width: 7px; height: 7px; border-radius: 50%; background: {p['accent']}; animation: blink 1.6s ease-in-out infinite; }}
  @keyframes blink {{ 0%,100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.35; transform: scale(1.4); }} }}
  @media (max-width: 600px) {{
    .wrap {{ height: 120px; padding: 14px 16px; flex-direction: column; align-items: flex-start; justify-content: center; gap: 8px; }}
    .badge {{ display: none; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ animation: none !important; }}
  }}
</style></head>
<body>
<div class="wrap" id="wrap">
  <canvas id="c"></canvas>
  <div class="left">
    <div class="eyebrow">{html.escape(eyebrow)}</div>
    <h1>{html.escape(title)}</h1>
    <div class="sub">{html.escape(subtitle)}</div>
  </div>
  {badge_html}
</div>
<script>
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const c = document.getElementById("c"), ctx = c.getContext("2d"), wrap = document.getElementById("wrap");
  let w = 0, h = 0, t = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {{
    const r = wrap.getBoundingClientRect(); w = r.width; h = r.height;
    c.width = w * dpr; c.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resize(); window.addEventListener("resize", resize);
  function draw() {{
    ctx.clearRect(0, 0, w, h);
    for (let k = 0; k < 2; k++) {{
      ctx.beginPath();
      for (let x = 0; x <= w; x += 8) {{
        const y = h * (0.62 + k * 0.16) + Math.sin(x * 0.008 + t + k * 2.1) * (16 - k * 4);
        if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }}
      ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath();
      ctx.fillStyle = `rgba({p['particle']}, ${{0.07 - k * 0.02}})`;
      ctx.fill();
    }}
    t += 0.022;
    if (!reduced) requestAnimationFrame(draw);
  }}
  draw();
</script>
</body></html>"""
    components.html(doc, height=120, scrolling=False)


def render_kpi_cards(items: list[dict], is_dark: bool) -> None:
    """Animated KPI cards with smooth count-up numbers & mouse-tracking radial spotlight.

    Each item: {"label": str, "value": int|float, "suffix": "", "sub": "", "decimals": 0, "pct": None}
    """
    p = _palette(is_dark)
    data_json = json.dumps(items)
    doc = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 100%; background: transparent; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: {p['text']}; }}
  .grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 14px; padding: 4px 2px 10px 2px;
  }}
  .card {{
    position: relative; overflow: hidden; border-radius: 14px;
    background: {p['card']}; border: 1px solid {p['border']};
    border-left: 4px solid {p['accent']};
    padding: 16px 18px;
    opacity: 0; transform: translateY(14px) scale(0.97);
    animation: cardIn 0.52s cubic-bezier(.22,1,.36,1) forwards;
    transition: transform 0.22s cubic-bezier(.22,1,.36,1), box-shadow 0.22s ease, border-color 0.22s ease;
  }}
  .card:hover {{
    transform: translateY(-4px);
    border-color: rgba(201,42,42,0.55);
    box-shadow: 0 12px 26px rgba(158,27,27,{0.22 if is_dark else 0.13});
  }}
  .spot {{
    position: absolute; inset: 0; pointer-events: none; opacity: 0;
    transition: opacity 0.25s ease;
  }}
  .card:hover .spot {{ opacity: 1; }}
  @keyframes cardIn {{ to {{ opacity: 1; transform: none; }} }}
  .label {{
    font-size: 11px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase;
    color: {p['muted']}; margin-bottom: 6px;
  }}
  .val {{
    font-size: 30px; font-weight: 900; letter-spacing: -0.025em;
    font-variant-numeric: tabular-nums; line-height: 1.05;
  }}
  .sub {{ font-size: 12px; color: {p['accent']}; font-weight: 700; margin-top: 5px; min-height: 16px; }}
  .bar {{ height: 4px; border-radius: 99px; background: {p['track']}; margin-top: 8px; overflow: hidden; }}
  .bar > i {{ display: block; height: 100%; width: 0%; border-radius: 99px; background: linear-gradient(90deg, {p['accent']}, {p['accent2']}); transition: width 0.9s cubic-bezier(.22,1,.36,1); }}
  @media (prefers-reduced-motion: reduce) {{
    .card {{ animation: none; opacity: 1; transform: none; }}
    .bar > i {{ transition: none; }}
  }}
</style></head>
<body>
<div class="grid" id="grid"></div>
<script>
  const items = {data_json};
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const grid = document.getElementById("grid");

  items.forEach((it, idx) => {{
    const card = document.createElement("div");
    card.className = "card";
    card.style.animationDelay = (idx * 0.07) + "s";

    const spot = document.createElement("div");
    spot.className = "spot";
    card.appendChild(spot);

    const lbl = document.createElement("div"); lbl.className = "label"; lbl.textContent = it.label; card.appendChild(lbl);
    const val = document.createElement("div"); val.className = "val"; val.textContent = "0"; card.appendChild(val);
    const sub = document.createElement("div"); sub.className = "sub"; sub.textContent = it.sub || ""; card.appendChild(sub);

    let barFill = null;
    if (it.pct !== null && it.pct !== undefined) {{
      const bar = document.createElement("div"); bar.className = "bar";
      barFill = document.createElement("i"); bar.appendChild(barFill); card.appendChild(bar);
    }}

    card.addEventListener("mousemove", e => {{
      const r = card.getBoundingClientRect();
      const x = e.clientX - r.left, y = e.clientY - r.top;
      spot.style.background = `radial-gradient(150px circle at ${{x}}px ${{y}}px, {p['glow']}, transparent 70%)`;
    }});

    grid.appendChild(card);

    const target = Number(it.value || 0);
    const dec = Number(it.decimals || 0);
    const suffix = it.suffix || "";

    if (reduced) {{
      val.textContent = target.toFixed(dec) + suffix;
      if (barFill) barFill.style.width = Math.max(0, Math.min(100, Number(it.pct))) + "%";
    }} else {{
      const start = performance.now() + idx * 70;
      const dur = 750;
      function tick(now) {{
        const p = Math.max(0, Math.min(1, (now - start) / dur));
        const eased = 1 - Math.pow(1 - p, 3);
        val.textContent = (target * eased).toFixed(dec) + suffix;
        if (p < 1) requestAnimationFrame(tick);
      }}
      requestAnimationFrame(tick);
      if (barFill) setTimeout(() => {{ barFill.style.width = Math.max(0, Math.min(100, Number(it.pct))) + "%"; }}, 180 + idx * 70);
    }}
  }});
</script>
</body></html>"""
    components.html(doc, height=138, scrolling=False)


def render_score_showcase(
    exam_name: str,
    grade: float,
    total_points: int,
    subtitle: str,
    is_dark: bool,
    celebrate: bool = False,
) -> None:
    """Animated SVG radial score ring + optional HTML5 Canvas confetti burst (pass only)."""
    p = _palette(is_dark)
    pct = max(0.0, min(100.0, (grade / total_points * 100.0) if total_points > 0 else 0.0))
    ring_color = "#2EA05F" if pct >= 50.0 else p["accent"]
    badge_text = "PASSED" if pct >= 50.0 else "COMPLETED"
    badge_bg = "rgba(46,160,95,0.16)" if pct >= 50.0 else "rgba(185,43,43,0.18)"

    doc = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 100%; background: transparent; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: {p['text']}; }}
  .box {{
    position: relative; overflow: hidden; border-radius: 18px;
    background: {p['card']}; border: 1px solid {p['border']};
    padding: 24px 28px; display: flex; align-items: center; justify-content: center; gap: 36px; flex-wrap: wrap;
    animation: rise 0.55s cubic-bezier(.22,1,.36,1) both;
  }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px) scale(0.98); }} to {{ opacity: 1; transform: none; }} }}
  canvas#conf {{ position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 2; }}
  .ring-wrap {{ position: relative; width: 154px; height: 154px; z-index: 1; }}
  svg {{ transform: rotate(-90deg); }}
  .ring-center {{
    position: absolute; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center;
  }}
  .pct {{ font-size: 30px; font-weight: 900; font-variant-numeric: tabular-nums; color: {ring_color}; }}
  .pct-lbl {{ font-size: 11px; font-weight: 700; letter-spacing: 0.12em; color: {p['muted']}; text-transform: uppercase; }}
  .info {{ position: relative; z-index: 1; max-width: 420px; }}
  .badge {{
    display: inline-block; padding: 5px 12px; border-radius: 999px;
    font-size: 11px; font-weight: 800; letter-spacing: 0.1em; color: {ring_color}; background: {badge_bg};
    margin-bottom: 10px;
  }}
  h2 {{ font-size: 26px; font-weight: 900; letter-spacing: -0.02em; margin-bottom: 6px; }}
  .pts {{ font-size: 20px; font-weight: 800; color: {p['accent']}; font-variant-numeric: tabular-nums; margin-bottom: 6px; }}
  .sub {{ font-size: 13.5px; color: {p['muted']}; line-height: 1.45; }}
</style></head>
<body>
<div class="box" id="box">
  <canvas id="conf"></canvas>
  <div class="ring-wrap">
    <svg width="154" height="154" viewBox="0 0 154 154">
      <circle cx="77" cy="77" r="64" fill="none" stroke="{p['track']}" stroke-width="13"/>
      <circle id="prog" cx="77" cy="77" r="64" fill="none" stroke="{ring_color}" stroke-width="13"
              stroke-linecap="round" stroke-dasharray="402.12" stroke-dashoffset="402.12"/>
    </svg>
    <div class="ring-center">
      <div class="pct" id="pctTxt">0%</div>
      <div class="pct-lbl">Score</div>
    </div>
  </div>
  <div class="info">
    <div class="badge">{badge_text}</div>
    <h2>{html.escape(exam_name)}</h2>
    <div class="pts" id="ptsTxt">0.00 / {total_points} pts</div>
    <div class="sub">{html.escape(subtitle)}</div>
  </div>
</div>
<script>
  const targetPct = {pct:.2f};
  const targetGrade = {grade:.2f};
  const totalPts = {total_points};
  const circ = 2 * Math.PI * 64;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const prog = document.getElementById("prog");
  const pctTxt = document.getElementById("pctTxt");
  const ptsTxt = document.getElementById("ptsTxt");

  if (reduced) {{
    prog.style.strokeDashoffset = circ * (1 - targetPct / 100);
    pctTxt.textContent = targetPct.toFixed(1) + "%";
    ptsTxt.textContent = targetGrade.toFixed(2) + " / " + totalPts + " pts";
  }} else {{
    const t0 = performance.now();
    const dur = 1100;
    function step(now) {{
      const k = Math.min(1, (now - t0) / dur);
      const e = 1 - Math.pow(1 - k, 3);
      prog.style.strokeDashoffset = circ * (1 - (targetPct * e) / 100);
      pctTxt.textContent = (targetPct * e).toFixed(1) + "%";
      ptsTxt.textContent = (targetGrade * e).toFixed(2) + " / " + totalPts + " pts";
      if (k < 1) requestAnimationFrame(step);
    }}
    requestAnimationFrame(step);
  }}

  if ({'true' if celebrate else 'false'} && !reduced) {{
    const c = document.getElementById("conf"), ctx = c.getContext("2d"), box = document.getElementById("box");
    const r = box.getBoundingClientRect();
    c.width = r.width; c.height = r.height;
    const colors = ["#9E1B1B", "#D63B3B", "#F5B700", "#2EA05F", "#FFFFFF"];
    const parts = Array.from({{length: 70}}, () => ({{
      x: r.width * 0.5 + (Math.random() - 0.5) * 140,
      y: r.height * 0.5,
      vx: (Math.random() - 0.5) * 7.5,
      vy: -Math.random() * 6.5 - 2.5,
      s: 4 + Math.random() * 5,
      col: colors[Math.floor(Math.random() * colors.length)],
      rot: Math.random() * 6.28,
      vr: (Math.random() - 0.5) * 0.25,
      life: 1
    }}));
    function burst() {{
      ctx.clearRect(0, 0, c.width, c.height);
      let alive = false;
      parts.forEach(pt => {{
        if (pt.life <= 0) return;
        alive = true;
        pt.vy += 0.16; pt.x += pt.vx; pt.y += pt.vy; pt.rot += pt.vr; pt.life -= 0.011;
        ctx.save(); ctx.globalAlpha = Math.max(0, pt.life);
        ctx.translate(pt.x, pt.y); ctx.rotate(pt.rot);
        ctx.fillStyle = pt.col; ctx.fillRect(-pt.s/2, -pt.s/2, pt.s, pt.s * 0.6);
        ctx.restore();
      }});
      if (alive) requestAnimationFrame(burst);
    }}
    setTimeout(burst, 250);
  }}
</script>
</body></html>"""
    components.html(doc, height=224, scrolling=False)
