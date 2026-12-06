# -*- coding: utf-8 -*-
"""
自動投稿用の計算ヘルパー（サイトのビルドには使われない）
  python3 ops/jcalc.py            … public/data/latest.json と ops/state.json から、記事に必要な数字をまとめて表示
  python3 ops/jcalc.py --commit   … 上の計算に加えて、ops/state.json を最新の営業日まで更新する（記事を書いたあとに実行）

計算するもの
  ・各日の素値（その日の点数×ウェイト）、為替の寄与と割合、J式・株価実力値、円の下駄
  ・次の営業日に表示値が境目（20/23/25 など）を超えるための素値の目安
  ・J式4シグナル（①恐怖の長期化 ②変動性ブレーキ ③為替の下支え ④日米温度差）の状態
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = dict(momentum=.25, vol=.25, strength=.15, rsi=.15, fx=.10, safe=.10)
PNAME = dict(momentum="市場モメンタム", vol="変動性", strength="株価の強さ", rsi="短期の過熱感", fx="為替（円）", safe="安全資産への選好")


def zone(v):
    return "極度の恐怖" if v <= 24 else "恐怖" if v <= 44 else "中立" if v <= 54 else "強欲" if v <= 74 else "極度の強欲"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def calc(latest):
    hist = latest["history"]
    dates = [h["date"] for h in hist]
    parts = {h["date"]: h["parts"] for h in hist}
    raw = {d: sum(W[k] * parts[d][k] for k in W) for d in dates}
    fxc = {d: W["fx"] * parts[d]["fx"] for d in dates}
    fxs = {d: (fxc[d] / raw[d] * 100 if raw[d] else 0) for d in dates}
    jr = {d: (raw[d] - fxc[d]) / 0.9 for d in dates}

    def avg3(s, d):
        i = dates.index(d)
        xs = [s[x] for x in dates[max(0, i - 2): i + 1]]
        return sum(xs) / len(xs)

    jr3 = {d: avg3(jr, d) for d in dates}
    raw3 = {d: avg3(raw, d) for d in dates}
    geta = {d: raw3[d] - jr3[d] for d in dates}
    base = raw[dates[-2]] + raw[dates[-1]]
    th = {}
    for target in (15, 18, 20, 22, 23, 25, 30, 45):
        x = next((x for x in range(0, 101) if (base + x) / 3 >= target - 0.5), None)
        th[target] = x
    return dict(dates=dates, parts=parts, raw=raw, fxc=fxc, fxs=fxs, jr=jr, jr3=jr3, geta=geta, base=base, th=th,
                disp={h["date"]: h["jp"] for h in hist})


def update_state(state, latest, c):
    """state を latest の最新の営業日まで進める（同じ日を2回数えない）"""
    jp_d = latest["jp"]["as_of"]
    us_d = latest["us"]["as_of"]
    pub = state["published"]
    # 米国株：CNNの previous_close は「前の米国営業日」の確定値として上書き
    if latest["us"].get("previous_close") is not None and pub["us"]:
        prev_dates = sorted(d for d in pub["us"] if d < us_d)
        if prev_dates:
            pub["us"][prev_dates[-1]] = latest["us"]["previous_close"]
    pub["us"][us_d] = latest["us"]["score"]
    # 日本株の表示値（再計算後の値で上書き）
    for d in c["dates"][-6:]:
        pub["jp"][d] = c["disp"][d]
    if jp_d <= state["as_of"]:
        return state, False
    new_days = [d for d in c["dates"] if d > state["as_of"]]
    s = state["signals"]
    for d in new_days:
        jp_v = c["disp"][d]
        # 日米差は、その日に公表されている米国の値（同じ日付が無ければ直近の値）で計算
        us_dates = sorted(x for x in pub["us"] if x <= d)
        us_v = pub["us"][us_dates[-1]] if us_dates else latest["us"]["score"]
        # ① 恐怖の長期化
        if jp_v <= 24:
            if s["ef"]["days"] == 0:
                s["ef"]["start"] = d
            s["ef"]["days"] += 1
        else:
            if s["ef"]["days"]:
                s["ef"]["history"].append([s["ef"]["start"], d, s["ef"]["days"]])
            s["ef"]["days"] = 0
        # ② 変動性ブレーキ
        if c["parts"][d]["vol"] <= 10:
            if s["vol"]["days"] == 0:
                s["vol"]["start"] = d
            s["vol"]["days"] += 1
        else:
            s["vol"]["days"] = 0
        # ③ 為替の下支え
        on = c["fxs"][d] >= 40
        if on and not s["fx"]["on"]:
            s["fx"]["since"] = d
        if not on and s["fx"]["on"]:
            s["fx"]["off_since"] = d
        s["fx"]["on"] = on
        # ④ 日米温度差
        gap = jp_v - us_v
        if abs(gap) >= 15:
            if not s["gap"]["active"]:
                s["gap"]["episode"] += 1
                s["gap"].update(active=True, start=d, days=0, max=0, side="米国が上" if gap < 0 else "日本が上")
            s["gap"]["days"] += 1
            s["gap"]["max"] = max(s["gap"]["max"], abs(gap))
        elif s["gap"]["active"]:
            s["gap"]["history"].append([s["gap"]["episode"], s["gap"]["start"], s["gap"]["days"], s["gap"]["max"], s["gap"]["side"]])
            s["gap"]["active"] = False
        s["last_gap"] = gap
    state["as_of"] = jp_d
    return state, True


def main():
    latest = load(os.path.join(ROOT, "public/data/latest.json"))
    state_path = os.path.join(ROOT, "ops/state.json")
    state = load(state_path)
    c = calc(latest)
    preview, changed = update_state(json.loads(json.dumps(state)), latest, c)
    d = c["dates"][-1]
    s = preview["signals"]
    print(f"== latest.json  更新 {latest.get('updated_at_jst')}  日本 as_of {latest['jp']['as_of']} / 米国 as_of {latest['us']['as_of']}")
    print(f"日本 {latest['jp']['score']}（前日 {latest['jp']['previous_close']}・1週前 {latest['jp']['previous_1_week']}・1か月前 {latest['jp']['previous_1_month']}）{zone(latest['jp']['score'])}")
    print(f"米国 {latest['us']['score']}（前日 {latest['us']['previous_close']}・1週前 {latest['us']['previous_1_week']}・1か月前 {latest['us']['previous_1_month']}）{zone(latest['us']['score'])}")
    print("米国の7つの内訳:", ", ".join(f"{i['name']} {i['value']}" for i in latest["us"]["indicators"]))
    print("\n日付        表示 素値   為替寄与 為替割合 実力値(当日) 実力値(3日) 円の下駄  vol fx")
    for x in c["dates"][-8:]:
        print(f"{x}  {c['disp'][x]:>3} {c['raw'][x]:6.2f} {c['fxc'][x]:7.2f} {c['fxs'][x]:6.1f}%  {c['jr'][x]:9.1f} {c['jr3'][x]:10.1f} {c['geta'][x]:+8.1f}  {c['parts'][x]['vol']:>3} {c['parts'][x]['fx']:>3}")
    a, b = c["dates"][-2], c["dates"][-1]
    print(f"\n素値の変化 {a}→{b}：" + "、".join(f"{PNAME[k]} {c['parts'][a][k]}→{c['parts'][b][k]}（{W[k] * (c['parts'][b][k] - c['parts'][a][k]):+.2f}）" for k in W))
    print(f"\n次の営業日の表示値＝（{c['dates'][-2]}＋{c['dates'][-1]}＋次の日の素値）÷3。直近2日の素値の合計 {c['base']:.2f}")
    print("境目に届く素値の目安（概算・±1）:", "、".join(f"{t}→{x}" for t, x in c["th"].items()))
    print("\n== J式4シグナル（" + d + " 終値時点）")
    print(f"① 恐怖の長期化: {'点灯' if s['ef']['days'] >= 10 else '消灯'}  連続 {s['ef']['days']} 営業日（開始 {s['ef'].get('start')}）。平均 9.3 日の {s['ef']['days'] / 9.3:.1f} 倍")
    print(f"② 変動性ブレーキ: {'点灯' if s['vol']['days'] >= 1 else '消灯'}  変動性の点数 {c['parts'][d]['vol']}、連続 {s['vol']['days']} 営業日（開始 {s['vol'].get('start')}）")
    print(f"③ 為替の下支え: {'点灯' if s['fx']['on'] else '消灯'}  為替の割合 {c['fxs'][d]:.1f}%（点灯開始 {s['fx'].get('since')} / 消灯開始 {s['fx'].get('off_since')}）")
    g = s["gap"]
    print(f"④ 日米温度差: {'点灯' if g['active'] else '消灯'}  日米差 {s.get('last_gap')}  第{g['episode']}回 {g.get('start')}〜 {g['days']}営業日 最大{g['max']} {g.get('side')}")
    print("\n直近の公表値 日本:", dict(sorted(preview["published"]["jp"].items())[-6:]))
    print("直近の公表値 米国:", dict(sorted(preview["published"]["us"].items())[-6:]))
    if "--commit" in sys.argv:
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(preview, f, ensure_ascii=False, indent=1)
        print("\nops/state.json を更新しました" + ("" if changed else "（新しい営業日はありません。公表値だけ更新）"))


if __name__ == "__main__":
    main()
