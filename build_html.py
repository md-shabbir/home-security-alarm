#!/usr/bin/env python3
import json, base64, html

d = json.load(open('product.json'))
c = d['content']
css = open('colors_and_type.css').read()

def esc(s):
    return html.escape(str(s) if s is not None else '')

from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
# affiliate/tracking params to drop from buy links (also anything mentioning blueprint)
_DROP = {'tag','campid','customid','mkcid','mkrid','mkevt','siteid','toolid',
         'linkcode','ascsubtag','_from','psc','th','pdp_npi','_trkparms','ref_'}
def clean_url(u):
    if not u:
        return u
    s = urlsplit(u)
    q = [(k, v) for k, v in parse_qsl(s.query, keep_blank_values=True)
         if k.lower() not in _DROP
         and 'blueprint' not in k.lower() and 'blueprint' not in v.lower()]
    return urlunsplit((s.scheme, s.netloc, s.path, urlencode(q), ''))

# --- base64 embed assets ---
video_b64 = base64.b64encode(open('create_a_ad_video_for_home_sec.mp4','rb').read()).decode()
hero_b64  = base64.b64encode(open('hero.png','rb').read()).decode()

nodes = c['nodes']
elec  = [n for n in nodes if n.get('category') == 'electrical']
mech  = [n for n in nodes if n.get('category') != 'electrical']

def cost_of(n):
    try: return float(n.get('estimatedCost') or 0)
    except: return 0.0
total = sum(cost_of(n) * (float(n.get('quantity') or 1)) for n in nodes)
elec_total = sum(cost_of(n) * (float(n.get('quantity') or 1)) for n in elec)

preamble = c.get('instructionPreamble') or {}
tools = preamble.get('tools', [])
assumptions = preamble.get('assumptions', [])

# id -> name for connections
name_by_id = {n['id']: n['name'] for n in nodes}
def nm(i): return name_by_id.get(i, i)

# ---------- component cards ----------
def comp_card(n):
    src = (n.get('research') or {}).get('sourcing') or []
    # gather buy links
    links = []
    for key,label in [('amazonUrl','Amazon'),('aliexpressUrl','AliExpress'),('ebayUrl','eBay'),('purchaseUrl','Buy')]:
        if n.get(key):
            links.append(f'<a class="buy" href="{esc(clean_url(n[key]))}" target="_blank" rel="noopener">{label} ↗</a>')
    prices = ' · '.join(f'{esc(s.get("vendor"))} {esc(s.get("price"))}' for s in src[:3] if s.get('price'))
    img = n.get('imageUrl')
    img_html = f'<img loading="lazy" src="{esc(img)}" alt="{esc(n.get("name"))}">' if img else '<div class="noimg">no image</div>'
    return f'''
      <article class="comp">
        <div class="comp-img">{img_html}</div>
        <div class="comp-body">
          <h4 class="dk-h5">{esc(n.get("name"))}</h4>
          <p class="part">{esc(n.get("productName") or "")}</p>
          <p class="dk-body desc">{esc(n.get("description") or "")}</p>
          <div class="comp-meta">
            <span class="chip">Qty {esc(n.get("quantity"))}</span>
            <span class="chip">~${cost_of(n):.2f}</span>
            {f'<span class="chip dim">{esc(n.get("dimensions"))}</span>' if n.get("dimensions") else ''}
          </div>
          {f'<p class="prices">{prices}</p>' if prices else ''}
          <div class="buys">{''.join(links)}</div>
        </div>
      </article>'''

elec_cards = ''.join(comp_card(n) for n in elec)

# ---------- BOM rows ----------
def bom_row(n):
    return f'''<tr>
      <td>{esc(n.get("name"))}</td>
      <td class="muted">{esc(n.get("productName") or "—")}</td>
      <td class="ctr">{esc(n.get("quantity"))}</td>
      <td class="ctr">${cost_of(n):.2f}</td>
      <td class="ctr">${cost_of(n)*float(n.get("quantity") or 1):.2f}</td>
    </tr>'''
bom_elec = ''.join(bom_row(n) for n in elec)
bom_mech = ''.join(bom_row(n) for n in mech)

# ---------- electrical connections ----------
def conn_row(e):
    badge = e.get('type','')
    pins = ''
    if e.get('sourcePin') or e.get('targetPin'):
        pins = f'{esc(e.get("sourcePin",""))} → {esc(e.get("targetPin",""))}'
    elif e.get('voltage') is not None:
        pins = esc(e.get('voltage',''))
    return f'''<tr>
      <td><span class="badge badge-{esc(badge)}">{esc(badge)}</span></td>
      <td>{esc(e.get("label"))}</td>
      <td class="muted">{esc(nm(e.get("source")))} → {esc(nm(e.get("target")))}</td>
      <td class="ctr mono">{pins or "—"}</td>
      <td class="ctr mono">{esc(e.get("current") or "—")}</td>
    </tr>'''
conn_rows = ''.join(conn_row(e) for e in c['electricalConnections'])

# ---------- build steps ----------
STEP_LABELS = {'fabricate':'Fabricate','wire':'Wire','bringup':'Bring-up','assemble':'Assemble'}
STEP_DESC = {
    'fabricate':'3D-print the enclosure and every internal mount.',
    'wire':'Connect power, sensor, alarm and indicator. Check continuity.',
    'bringup':'Flash firmware and validate each subsystem on the bench.',
    'assemble':'Mount everything, close the case, and run a full system test.',
}
steps_html = ''
for i, step in enumerate(c['instructionSteps'], 1):
    sid = step['id']
    subs = ''.join(f'<li>{esc(ss["title"])}</li>' for ss in step['subSteps'])
    steps_html += f'''
      <div class="step">
        <div class="step-no">{i:02d}</div>
        <div class="step-content">
          <h4 class="dk-h4">{esc(STEP_LABELS.get(sid, sid.title()))}</h4>
          <p class="dk-meta">{esc(STEP_DESC.get(sid,""))}</p>
          <ol class="dk-body">{subs}</ol>
        </div>
      </div>'''

tools_html = ''.join(f'<li>{esc(t)}</li>' for t in tools)
assume_html = ''.join(f'<li>{esc(a)}</li>' for a in assumptions)
notes_html = ''.join(f'<span class="tag">{esc(n)}</span>' for n in c.get('notes', []))

published = (d.get('publishedAt') or '')[:10]

# ---------- page-specific CSS ----------
page_css = '''
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:var(--dk-font-sans);background:var(--dk-bg);color:var(--dk-fg-1);-webkit-font-smoothing:antialiased}
img{max-width:100%;display:block}
a{color:var(--dk-brand);text-decoration:none}
.wrap{max-width:var(--dk-container-max);margin:0 auto;padding:0 var(--dk-container-pad)}
section{padding:var(--dk-space-20) 0}

/* top bar */
.nav{position:sticky;top:0;z-index:50;background:rgba(255,255,255,.82);backdrop-filter:saturate(180%) blur(12px);border-bottom:1px solid var(--dk-border)}
.nav .wrap{display:flex;align-items:center;justify-content:space-between;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-weight:var(--dk-weight-bold);color:var(--dk-fg);font-size:var(--dk-text-lg)}
.brand .dot{width:14px;height:14px;border-radius:4px;background:var(--dk-brand);box-shadow:var(--dk-shadow-brand)}
.nav-links{display:flex;gap:var(--dk-space-6)}
.nav-links a{color:var(--dk-fg-2);font-size:var(--dk-text-sm);font-weight:var(--dk-weight-medium)}
.nav-links a:hover{color:var(--dk-brand)}
@media(max-width:720px){.nav-links{display:none}}

/* hero */
.hero{background:linear-gradient(180deg,var(--dk-bg-tint),var(--dk-bg) 70%);padding-top:var(--dk-space-16)}
.hero-grid{display:grid;grid-template-columns:1.05fr .95fr;gap:var(--dk-space-12);align-items:center}
@media(max-width:900px){.hero-grid{grid-template-columns:1fr}}
.hero h1{margin:var(--dk-space-4) 0 var(--dk-space-5)}
.hero .dk-lead{max-width:36ch}
.cta-row{display:flex;gap:var(--dk-space-3);margin-top:var(--dk-space-8);flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;gap:8px;padding:14px 26px;border-radius:var(--dk-radius-pill);font-weight:var(--dk-weight-semibold);font-size:var(--dk-text-md);transition:all var(--dk-dur-base) var(--dk-ease-out);cursor:pointer;border:1px solid transparent}
.btn-primary{background:var(--dk-brand);color:var(--dk-fg-on-brand);box-shadow:var(--dk-shadow-brand)}
.btn-primary:hover{background:var(--dk-brand-hover);transform:translateY(-2px)}
.btn-ghost{background:var(--dk-white);color:var(--dk-fg);border-color:var(--dk-border-strong)}
.btn-ghost:hover{border-color:var(--dk-brand);color:var(--dk-brand)}
.hero-img{border-radius:var(--dk-radius-xl);overflow:hidden;box-shadow:var(--dk-shadow-lg);border:1px solid var(--dk-border)}
.stat-row{display:flex;gap:var(--dk-space-8);margin-top:var(--dk-space-10);flex-wrap:wrap}
.stat .n{font-family:var(--dk-font-display);font-size:var(--dk-text-4xl);font-weight:var(--dk-weight-bold);color:var(--dk-fg);line-height:1}
.stat .l{font-size:var(--dk-text-sm);color:var(--dk-fg-2);margin-top:6px}

/* prompt callout */
.prompt{background:var(--dk-bg-inverse);color:var(--dk-fg-inverse);border-radius:var(--dk-radius-xl);padding:var(--dk-space-10)}
.prompt .dk-eyebrow{color:var(--dk-purple-400)}
.prompt q{font-family:var(--dk-font-display);font-size:var(--dk-text-3xl);font-weight:var(--dk-weight-semibold);line-height:var(--dk-lh-snug);display:block;margin-top:var(--dk-space-3)}

/* video */
.video-wrap{position:relative;border-radius:var(--dk-radius-xl);overflow:hidden;box-shadow:var(--dk-shadow-lg);border:1px solid var(--dk-border);background:#000}
.video-wrap video{width:100%;display:block}
.section-head{max-width:62ch;margin-bottom:var(--dk-space-10)}
.section-head .dk-h2{margin:var(--dk-space-3) 0}

/* component grid */
.comp-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:var(--dk-space-6)}
.comp{background:var(--dk-white);border:1px solid var(--dk-border);border-radius:var(--dk-radius-lg);overflow:hidden;display:flex;flex-direction:column;transition:all var(--dk-dur-base) var(--dk-ease-out)}
.comp:hover{box-shadow:var(--dk-shadow-md);transform:translateY(-3px);border-color:var(--dk-border-brand)}
.comp-img{aspect-ratio:4/3;background:var(--dk-gray-50);display:flex;align-items:center;justify-content:center;border-bottom:1px solid var(--dk-border)}
.comp-img img{width:100%;height:100%;object-fit:contain;padding:16px}
.noimg{color:var(--dk-fg-muted);font-size:var(--dk-text-sm)}
.comp-body{padding:var(--dk-space-5);display:flex;flex-direction:column;gap:8px;flex:1}
.comp-body .part{font-family:var(--dk-font-mono);font-size:var(--dk-text-xs);color:var(--dk-fg-2)}
.comp-body .desc{font-size:var(--dk-text-sm);flex:1}
.comp-meta{display:flex;gap:6px;flex-wrap:wrap}
.chip{font-size:var(--dk-text-xs);font-weight:var(--dk-weight-medium);background:var(--dk-brand-soft);color:var(--dk-brand-press);padding:3px 10px;border-radius:var(--dk-radius-pill)}
.chip.dim{background:var(--dk-gray-100);color:var(--dk-fg-2)}
.prices{font-size:var(--dk-text-xs);color:var(--dk-fg-2)}
.buys{display:flex;gap:8px;flex-wrap:wrap;margin-top:auto}
.buy{font-size:var(--dk-text-xs);font-weight:var(--dk-weight-semibold);border:1px solid var(--dk-border-strong);padding:6px 12px;border-radius:var(--dk-radius-sm);color:var(--dk-fg-1)}
.buy:hover{border-color:var(--dk-brand);color:var(--dk-brand)}

/* tables */
.tbl-wrap{border:1px solid var(--dk-border);border-radius:var(--dk-radius-lg);overflow:hidden;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:var(--dk-text-sm)}
thead th{background:var(--dk-bg-muted);text-align:left;padding:14px 18px;font-weight:var(--dk-weight-semibold);color:var(--dk-fg);font-size:var(--dk-text-xs);text-transform:uppercase;letter-spacing:var(--dk-tracking-wide);white-space:nowrap}
tbody td{padding:13px 18px;border-top:1px solid var(--dk-border);color:var(--dk-fg-1)}
tbody tr:hover{background:var(--dk-bg-tint)}
.subhead td{background:var(--dk-purple-50);font-weight:var(--dk-weight-semibold);color:var(--dk-brand-press);text-transform:uppercase;font-size:var(--dk-text-xs);letter-spacing:var(--dk-tracking-wide)}
.ctr{text-align:center}.muted{color:var(--dk-fg-2)}.mono{font-family:var(--dk-font-mono);font-size:var(--dk-text-xs)}
tfoot td{padding:14px 18px;border-top:2px solid var(--dk-border-strong);font-weight:var(--dk-weight-bold);color:var(--dk-fg);background:var(--dk-bg-muted)}
.badge{font-size:11px;font-weight:var(--dk-weight-semibold);padding:3px 9px;border-radius:var(--dk-radius-pill);text-transform:uppercase;letter-spacing:.03em}
.badge-power{background:var(--dk-danger-bg);color:var(--dk-danger)}
.badge-data{background:var(--dk-info-bg);color:var(--dk-info)}

/* steps */
.steps{display:flex;flex-direction:column;gap:var(--dk-space-6)}
.step{display:grid;grid-template-columns:auto 1fr;gap:var(--dk-space-6);background:var(--dk-white);border:1px solid var(--dk-border);border-radius:var(--dk-radius-lg);padding:var(--dk-space-8)}
.step-no{font-family:var(--dk-font-display);font-size:var(--dk-text-4xl);font-weight:var(--dk-weight-bold);color:var(--dk-purple-300);line-height:1}
.step-content ol{margin:var(--dk-space-4) 0 0 var(--dk-space-5);display:flex;flex-direction:column;gap:6px}
.step-content h4{margin-bottom:4px}

/* two-col cards */
.two{display:grid;grid-template-columns:1fr 1fr;gap:var(--dk-space-6)}
@media(max-width:760px){.two{grid-template-columns:1fr}}
.card{background:var(--dk-white);border:1px solid var(--dk-border);border-radius:var(--dk-radius-lg);padding:var(--dk-space-8)}
.card h4{margin-bottom:var(--dk-space-4)}
.card ul{list-style:none;display:flex;flex-direction:column;gap:10px}
.card li{padding-left:24px;position:relative;font-size:var(--dk-text-md);color:var(--dk-fg-1)}
.card li:before{content:'';position:absolute;left:0;top:9px;width:8px;height:8px;border-radius:2px;background:var(--dk-brand)}
.tags{display:flex;gap:8px;flex-wrap:wrap;margin-top:var(--dk-space-6)}
.tag{font-size:var(--dk-text-xs);background:var(--dk-gray-100);color:var(--dk-fg-1);padding:5px 12px;border-radius:var(--dk-radius-pill);font-weight:var(--dk-weight-medium)}

.muted-section{background:var(--dk-bg-muted)}

/* footer */
footer{background:var(--dk-bg-inverse);color:var(--dk-gray-400);padding:var(--dk-space-16) 0}
footer .wrap{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:var(--dk-space-6)}
footer .brand{color:var(--dk-white)}
footer .by{font-size:var(--dk-text-sm)}
footer a{color:var(--dk-purple-400)}
.owner{display:inline-flex;align-items:center;gap:8px}
.owner .av{width:24px;height:24px;border-radius:var(--dk-radius-pill)}
'''

# ---------- assemble HTML ----------
out = f'''<!DOCTYPE html>
<html lang="en" class="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(c.get("projectName"))} — Hardware Build Kit</title>
<meta name="description" content="{esc(c.get("projectDescription"))}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<style>
/* ===== Embedded theme: colors_and_type.css ===== */
{css}
/* ===== Page styles ===== */
{page_css}
</style>
</head>
<body class="dk-reset">

<nav class="nav">
  <div class="wrap">
    <div class="brand"><span class="dot"></span> {esc(c.get("projectName"))}</div>
    <div class="nav-links">
      <a href="#video">Ad</a>
      <a href="#overview">Overview</a>
      <a href="#parts">Components</a>
      <a href="#bom">Bill of Materials</a>
      <a href="#wiring">Wiring</a>
      <a href="#build">Build</a>
    </div>
    <a class="btn btn-primary" href="#video" style="padding:10px 20px;font-size:14px">Watch the ad ▶</a>
  </div>
</nav>

<header class="hero">
  <div class="wrap hero-grid">
    <div>
      <span class="dk-eyebrow">AI-Designed Hardware Project</span>
      <h1 class="dk-h1">{esc(c.get("projectName"))}</h1>
      <p class="dk-lead">{esc(c.get("projectDescription"))}</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="#video">▶ Watch the ad</a>
        <a class="btn btn-ghost" href="#bom">See the parts list</a>
      </div>
      <div class="stat-row">
        <div class="stat"><div class="n">${total:.0f}</div><div class="l">Total parts cost</div></div>
        <div class="stat"><div class="n">{len(elec)}</div><div class="l">Electronic parts</div></div>
        <div class="stat"><div class="n">{len(nodes)}</div><div class="l">Total components</div></div>
        <div class="stat"><div class="n">{len(c['instructionSteps'])}</div><div class="l">Build phases</div></div>
      </div>
    </div>
    <div class="hero-img">
      <img src="data:image/png;base64,{hero_b64}" alt="{esc(c.get('projectName'))} render">
    </div>
  </div>
</header>

<section id="video">
  <div class="wrap">
    <div class="section-head">
      <span class="dk-eyebrow">See it in action</span>
      <h2 class="dk-h2">Product ad</h2>
      <p class="dk-lead">A 30-second look at the {esc(c.get("projectName"))} — from doorway breach to siren in one beat.</p>
    </div>
    <div class="video-wrap">
      <video controls preload="metadata" playsinline poster="data:image/png;base64,{hero_b64}">
        <source src="data:video/mp4;base64,{video_b64}" type="video/mp4">
        Your browser does not support the video tag.
      </video>
    </div>
  </div>
</section>

<section id="overview" class="muted-section">
  <div class="wrap">
    <div class="two">
      <div class="prompt">
        <span class="dk-eyebrow">Generated from one prompt</span>
        <q>{esc(c.get("originalPrompt"))}</q>
        <div class="tags">{notes_html}</div>
      </div>
      <div class="card">
        <h4 class="dk-h4">Design plan</h4>
        <p class="dk-body">{esc(c.get("plan"))}</p>
      </div>
    </div>
  </div>
</section>

<section id="parts">
  <div class="wrap">
    <div class="section-head">
      <span class="dk-eyebrow">Electronics · ~${elec_total:.2f}</span>
      <h2 class="dk-h2">Core components</h2>
      <p class="dk-lead">Every electronic part, with sourcing across Amazon, AliExpress, eBay and Adafruit.</p>
    </div>
    <div class="comp-grid">{elec_cards}</div>
  </div>
</section>

<section id="bom" class="muted-section">
  <div class="wrap">
    <div class="section-head">
      <span class="dk-eyebrow">Complete parts list</span>
      <h2 class="dk-h2">Bill of materials</h2>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr><th>Component</th><th>Part</th><th class="ctr">Qty</th><th class="ctr">Unit</th><th class="ctr">Line</th></tr></thead>
        <tbody>
          <tr class="subhead"><td colspan="5">Electrical — {len(elec)} parts</td></tr>
          {bom_elec}
          <tr class="subhead"><td colspan="5">Mechanical / 3D-printed — {len(mech)} parts</td></tr>
          {bom_mech}
        </tbody>
        <tfoot><tr><td colspan="4">Estimated total</td><td class="ctr">${total:.2f}</td></tr></tfoot>
      </table>
    </div>
  </div>
</section>

<section id="wiring">
  <div class="wrap">
    <div class="section-head">
      <span class="dk-eyebrow">Schematic</span>
      <h2 class="dk-h2">Electrical connections</h2>
      <p class="dk-lead">{len(c['electricalConnections'])} connections route 3.7&nbsp;V battery power through an MP1584EN buck to a 3.3&nbsp;V ESP32-C3, which reads the door switch and drives the buzzer and status LED.</p>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr><th>Type</th><th>Connection</th><th>Path</th><th class="ctr">Pins / Voltage</th><th class="ctr">Current</th></tr></thead>
        <tbody>{conn_rows}</tbody>
      </table>
    </div>
  </div>
</section>

<section id="build" class="muted-section">
  <div class="wrap">
    <div class="section-head">
      <span class="dk-eyebrow">Step by step</span>
      <h2 class="dk-h2">How it's built</h2>
      <p class="dk-lead">{esc(c.get("projectName"))} comes together in four phases — fabricate, wire, bring-up, assemble.</p>
    </div>
    <div class="steps">{steps_html}</div>
  </div>
</section>

<section id="tools">
  <div class="wrap">
    <div class="two">
      <div class="card">
        <h4 class="dk-h4">Tools you'll need</h4>
        <ul>{tools_html}</ul>
      </div>
      <div class="card">
        <h4 class="dk-h4">Assumes you can</h4>
        <ul>{assume_html}</ul>
      </div>
    </div>
  </div>
</section>

<footer>
  <div class="wrap">
    <div>
      <div class="brand"><span class="dot"></span> {esc(c.get("projectName"))}</div>
      <p class="by" style="margin-top:10px">An AI-designed hardware project — wiring diagrams, BOM and assembly guide from a single prompt.</p>
    </div>
    <div class="by" style="text-align:right">
      <p>Published {esc(published)} ·
        <span class="owner"><span class="av" style="background:{esc(d.get('ownerProfileColor') or '#7660A8')}"></span>{esc(d.get('ownerUsername'))}</span>
      </p>
      <p style="margin-top:8px;color:var(--dk-gray-600)">theme: DKube design system</p>
    </div>
  </div>
</footer>

</body>
</html>'''

open('home_security_alarm.html','w').write(out)
print("Wrote home_security_alarm.html  (%.2f MB)" % (len(out)/1048576))
