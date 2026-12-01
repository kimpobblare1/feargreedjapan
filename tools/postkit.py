# -*- coding: utf-8 -*-
"""記事ファイルで使う部品（表・段落・囲み・チップ・折れ線グラフ）。記事側は `from postkit import *` で使えます。"""
import datetime as _dt
import html as _h

from scoreboard import scoreboard, zone   # noqa: F401  （記事側から使えるように再公開）

ZN = [(24, "極度の恐怖", "ef"), (44, "恐怖", "f"), (54, "中立", "n"), (74, "強欲", "g"), (100, "極度の強欲", "eg")]
WD = ["月", "火", "水", "木", "金", "土", "日"]


def zkey(v):
    return next((k for m, n, k in ZN if round(v) <= m), "n")


def chip(v):
    n, k = zone(v)
    return f'<span class="chip {k}">{n}</span>'


def e(t):
    return _h.escape(t)


def md(d):
    """'2026-09-18' → '9/18（金）'"""
    y, m, dd = map(int, d.split("-"))
    return f"{m}/{dd}（{WD[_dt.date(y, m, dd).weekday()]}）"


def tbl(headers, rows, right=(), caption=None, narrow=False):
    th = "".join(f'<th class="r">{h}</th>' if i in right else f"<th>{h}</th>" for i, h in enumerate(headers))
    body = []
    for r in rows:
        tds = "".join(f'<td class="r">{c}</td>' if i in right else f"<td>{c}</td>" for i, c in enumerate(r))
        body.append(f"<tr>{tds}</tr>")
    cap = f'<h3 class="tblcap">{caption}</h3>' if caption else ""
    return (f'{cap}<div class="table-scroll"><table class="doc{" narrow" if narrow else ""}">'
            f'<thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def p(t):
    return f"<p>{t}</p>"


def callout(t, warn=False):
    return f'<div class="callout{" warn" if warn else ""}"><p>{t}</p></div>'


def line_chart(dates, jp, us, label=""):
    """日本株・米国株の指数の折れ線グラフ（SVG）。dates は 'YYYY-MM-DD' のリスト"""
    W, H, L, R, T, B = 820, 320, 44, 18, 16, 40
    cw, ch = W - L - R, H - T - B
    X = lambda i: L + i * cw / (len(dates) - 1)
    Y = lambda v: T + ch - v / 100 * ch
    col = {"ef": "#b3261e", "f": "#d9822b", "n": "#8a94a6", "g": "#3b8f6b", "eg": "#1f6fb2"}
    bounds = [0, 25, 45, 55, 75, 100]
    aria = label or f"日本株と米国株の恐怖と強欲指数の推移（{md(dates[0])}〜{md(dates[-1])}）。日本株は{min(jp)}〜{max(jp)}、米国株は{min(us)}〜{max(us)}の範囲で推移"
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{aria}" style="max-width:820px;display:block">']
    for i, (m_, n, k) in enumerate(ZN):
        y1, y0 = Y(bounds[i + 1]), Y(bounds[i])
        out.append(f'<rect x="{L}" y="{y1:.1f}" width="{cw}" height="{y0 - y1:.1f}" fill="{col[k]}" opacity="0.08"/>')
    for v in (0, 25, 50, 75, 100):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#dfe5ee" stroke-dasharray="4 4"/>')
        out.append(f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="#6b7a94">{v}</text>')
    for i, d in enumerate(dates):
        if i % 5 == 0 or i == len(dates) - 1:
            _, m_, dd = d.split("-")
            out.append(f'<text x="{X(i):.1f}" y="{H - 14}" text-anchor="middle" font-size="11" fill="#6b7a94">{int(m_)}/{int(dd)}</text>')
    pts = lambda vs: " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vs))
    out.append(f'<polyline points="{pts(us)}" fill="none" stroke="#1f6fb2" stroke-width="2.2" stroke-linejoin="round"/>')
    out.append(f'<polyline points="{pts(jp)}" fill="none" stroke="#14284b" stroke-width="2.8" stroke-linejoin="round"/>')
    jp_high = jp[-1] >= us[-1]
    for vs, c, dy in ((jp, "#14284b", -9 if jp_high else 19), (us, "#1f6fb2", 19 if jp_high else -9)):
        i = len(vs) - 1
        out.append(f'<circle cx="{X(i):.1f}" cy="{Y(vs[i]):.1f}" r="4.5" fill="#fff" stroke="{c}" stroke-width="2.4"/>')
        out.append(f'<text x="{X(i) - 8:.1f}" y="{Y(vs[i]) + dy:.1f}" text-anchor="end" font-size="13" font-weight="700" fill="{c}">{vs[i]}</text>')
    out.append(f'<text x="{L + 8}" y="{T + 14}" font-size="12" font-weight="700" fill="#14284b">━ 日本株（3日平均）</text>')
    out.append(f'<text x="{L + 170}" y="{T + 14}" font-size="12" font-weight="700" fill="#1f6fb2">━ 米国株（CNN）</text>')
    out.append("</svg>")
    return "".join(out)


def bar_chart(items, label="", unit="", nd=2, note="", signed=True):
    """横向きの棒グラフ（SVG）。プラスとマイナスを左右に分けて表示する。
    items は (名前, 値) のリスト。指標ごとの寄与度や変化幅の比較に使う"""
    W_, row, L, R, T = 820, 34, 150, 70, 10
    H = T + row * len(items) + 30
    mx = max(abs(v) for _, v in items) or 1
    if min(v for _, v in items) >= 0:      # すべて0以上なら、左端を基準にして幅を広く使う
        cx, half = L + 4, (W_ - L - R) - 10
    else:
        cx, half = L + (W_ - L - R) / 2, (W_ - L - R) / 2 - 6
    aria = label or "棒グラフ"
    out = [f'<svg viewBox="0 0 {W_} {H}" width="100%" role="img" aria-label="{e(aria)}" style="max-width:820px;display:block;margin:6px 0 4px">']
    out.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{T}" y2="{T + row * len(items)}" stroke="#9aa6b8" stroke-width="1.2"/>')
    for i, (name, v) in enumerate(items):
        y = T + i * row
        w = abs(v) / mx * half
        x = cx if v >= 0 else cx - w
        col = "#1f6fb2" if v > 0 else ("#b3261e" if v < 0 else "#8a94a6")
        out.append(f'<text x="{L - 10}" y="{y + row / 2 + 4:.1f}" text-anchor="end" font-size="13" fill="#14284b">{e(name)}</text>')
        out.append(f'<rect x="{x:.1f}" y="{y + 7}" width="{max(w, 1.5):.1f}" height="{row - 14}" rx="3" fill="{col}" opacity="0.85"/>')
        sv = (("+" if v > 0 else "−" if v < 0 else "±") if signed else ("−" if v < 0 else "")) + f"{abs(v):.{nd}f}{unit}"
        inside = w > half * 0.75          # 棒が長いときは、数値を棒の内側に白文字で書く（名前や枠と重ならないように）
        if v >= 0:
            tx, anc = ((x + w - 6), "end") if inside else ((x + w + 6), "start")
        else:
            tx, anc = ((x + 6), "start") if inside else ((x - 6), "end")
        fc = "#ffffff" if inside else col
        out.append(f'<text x="{tx:.1f}" y="{y + row / 2 + 4:.1f}" text-anchor="{anc}" font-size="12.5" font-weight="700" fill="{fc}">{sv}</text>')
    lg = note or "青＝「強欲」の方向に押し上げ／赤＝「恐怖」の方向に押し下げ"
    out.append(f'<text x="{L}" y="{H - 8}" font-size="11.5" fill="#6b7a94">{e(lg)}</text>')
    out.append("</svg>")
    return "".join(out)


def score_bars(items, label=""):
    """0〜100の点数を区分の色で塗った横棒グラフ（SVG）。items は (名前, 点数) のリスト"""
    W_, row, L, R, T = 820, 32, 150, 50, 22
    H = T + row * len(items) + 12
    col = {"ef": "#b3261e", "f": "#d9822b", "n": "#8a94a6", "g": "#3b8f6b", "eg": "#1f6fb2"}
    cw = W_ - L - R
    X = lambda v: L + v / 100 * cw
    aria = label or "指標ごとの点数"
    out = [f'<svg viewBox="0 0 {W_} {H}" width="100%" role="img" aria-label="{e(aria)}" style="max-width:820px;display:block;margin:6px 0 4px">']
    for v in (0, 25, 45, 55, 75, 100):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T - 4}" y2="{T + row * len(items)}" stroke="#dfe5ee" stroke-dasharray="3 3"/>')
        out.append(f'<text x="{X(v):.1f}" y="{T - 8}" text-anchor="middle" font-size="10.5" fill="#6b7a94">{v}</text>')
    for i, (name, v) in enumerate(items):
        y = T + i * row
        z = next((kk for kk, mxv in (("ef", 24), ("f", 44), ("n", 54), ("g", 74), ("eg", 100)) if round(v) <= mxv), "eg")
        out.append(f'<text x="{L - 10}" y="{y + row / 2 + 4:.1f}" text-anchor="end" font-size="13" fill="#14284b">{e(name)}</text>')
        out.append(f'<rect x="{L}" y="{y + 7}" width="{cw}" height="{row - 14}" rx="3" fill="#eef2f7"/>')
        out.append(f'<rect x="{L}" y="{y + 7}" width="{max(X(v) - L, 2):.1f}" height="{row - 14}" rx="3" fill="{col[z]}" opacity="0.9"/>')
        out.append(f'<text x="{X(v) + 6:.1f}" y="{y + row / 2 + 4:.1f}" font-size="12.5" font-weight="700" fill="{col[z]}">{round(v)}</text>')
    out.append("</svg>")
    return "".join(out)


def sig(on):
    """J式シグナルの状態チップ。on=True：点灯、False：消灯、None：判定なし"""
    if on is None:
        return '<span class="chip n">—</span>'
    return '<span class="chip ef">点灯</span>' if on else '<span class="chip g">消灯</span>'


def signal_board(rows, caption="J式4シグナル（当サイト独自の分析の枠組み。定義は/blog/20261201-signals）"):
    """J式4シグナルの一覧表。rows は (シグナル名, 点灯かどうか, いまの値, ひとこと) のリスト"""
    body = [[f"<strong>{n}</strong>", sig(on), v, note] for n, on, v, note in rows]
    return tbl(["J式シグナル", "状態", "いまの値", "ひとこと"], body, caption=caption)


def operator_note(paragraphs):
    """運営者のひとこと（記事の最後、まとめの前に置く）。paragraphs は段落の文字列のリスト"""
    body = "".join(f'<p style="margin:10px 0 0;line-height:1.95">{t}</p>' for t in paragraphs)
    return ('<section id="operator" style="margin-top:36px">'
            '<div style="background:var(--surface);border:1px solid var(--line);border-left:5px solid var(--ink);'
            'border-radius:var(--radius);padding:20px 24px">'
            '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">'
            '<span style="font-weight:900;font-size:16px">運営者のひとこと</span>'
            '<span style="font-size:12.5px;color:var(--muted)">運営者 J</span></div>'
            f'{body}'
            '<p style="margin:12px 0 0;font-size:12.5px;color:var(--muted)">※運営者の個人的な見方であり、特定の金融商品の売買を勧めるものではありません。</p>'
            '</div></section>')
