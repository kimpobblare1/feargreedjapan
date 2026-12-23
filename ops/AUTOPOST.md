# feargreedjapan.com 自動投稿の手順書（スケジュール実行用）

このファイルは、スケジュールで起動した Claude のセッションが毎回最初に読む手順書です。
サイトのビルドには使われません（`content/**` と `tools/**` 以外は公開されない）。

運営者：J（日本語サイト。サイト上の文章はすべて日本語。**ハングルは1文字も入れない**）
報告の相手：運営者本人（韓国語で、親しみのある口調で報告する）

---

## 0. 共通の準備（毎回）

1. 必要なツールを読み込む：`ToolSearch` で `select:SendUserMessage`（報告用）。
2. リポジトリの接続：`mcp__claude-code-remote__add_repo`（owner=`kimpobblare1`, repo=`feargreedjapan`, access=`push`）。
   返ってきた指示どおりに `/home/claude/feargreedjapan` へ clone する（`--depth 1`、タイムアウトは長め）。
3. `cd /home/claude/feargreedjapan && git config user.name Claude && git config user.email noreply@anthropic.com`
4. **日本の休場日チェック**：今日（JST）が土日・祝日・年末年始（12/31〜1/3）なら、デイリー記事と13:30の記事は書かずに終了し、
   `SendUserMessage` で「오늘은 일본 휴장일이라 쉬어요」と1行だけ報告する。
   祝日は `pip install jpholiday --break-system-packages` → `jpholiday.is_holiday(date)` で確認する。
5. **最新データの取得**（デイリー・週間まとめでは必須）：
   ```bash
   gh api -X POST repos/kimpobblare1/feargreedjapan/actions/workflows/update.yml/dispatches -f ref=main
   # 20秒ごとに状態を確認し、completed になるまで待つ（最大5分）
   gh api "repos/kimpobblare1/feargreedjapan/actions/runs?per_page=3" --jq '.workflow_runs[]|[.name,.status,.conclusion,.created_at]|@tsv'
   git pull --rebase origin main
   python3 ops/jcalc.py
   ```
   - `日本 as_of` が「直前の東京の営業日」になっているか確認する。古いままなら3分待ってもう一度だけ実行する。
     それでも古い場合は、その旨を記事の「データの更新について」に書き、報告でも伝える。
   - `jcalc.py` の出力（素値・為替の割合・株価実力値・円の下駄・境目・J式4シグナル）を記事の数字の元にする。
6. 既存の記事の書き方は `content/posts/` の最新の記事（デイリー：`blog_post_YYYYMMDD.py`、ガイド：`blog_post_YYYYMMDD-slug.py`、
   週間まとめ）を読んで、同じ形式・同じ部品（`tools/postkit.py`）で書く。

## 1. 指数のしくみ（記事を書くための前提）

- 日本株の指数：6指標の点数（0〜100、約250営業日の中での順位）× ウェイト
  （市場モメンタム .25 ／ 変動性 .25 ／ 株価の強さ .15 ／ 短期の過熱感 .15 ／ 為替（円）.10 ／ 安全資産への選好 .10）の合計＝**素値**。
  表示値＝直近3営業日の素値の平均を四捨五入。latest.json の `history[].parts` がその日の点数。
- 区分：0〜24 極度の恐怖／25〜44 恐怖／45〜54 中立／55〜74 強欲／75〜100 極度の強欲。
- 米国株：CNN の Fear & Greed Index。7つの内訳の単純平均なので、内訳の寄与＝点数の変化÷7。前日の値は CNN の `previous_close`。
- 過去の点数（特に為替）は後から再計算されることがある。前の記事と値が変わっていたら「データの更新について」の callout で必ず知らせる。
- **J式4シグナル**（定義は /blog/20261201-signals）：
  ① 恐怖の長期化＝極度の恐怖が10営業日以上連続（2018年以降の平均9.3日）
  ② 変動性ブレーキ＝変動性のその日の点数が10以下
  ③ 為替の下支え＝素値に占める為替の割合が40%以上
  ④ 日米温度差＝|日本−米国|が15以上（第N回と数える）
- **J式・株価実力値**（定義は /blog/20261206-jitsuryoku）：為替以外5指標の合計÷0.9（3日平均）。円の下駄＝素値の3日平均−実力値。
- 状態は `ops/state.json` に記録している。**記事を書き終えたら `python3 ops/jcalc.py --commit`** で更新し、記事と一緒にコミットする。

## 2. 一次資料（「日本版DART」）— 毎回最低1つは記事に使う

| 資料 | 場所 | 使い方 |
|---|---|---|
| 適時開示（TDnet） | https://www.release.tdnet.info/inbs/I_main_00.html （日別一覧 `I_list_001_YYYYMMDD.html`） | 決算・業績修正・自社株買いなど。主力株の開示を指数と結びつける |
| EDINET（金融庁） | https://disclosure2.edinet-fsa.go.jp/ | 有価証券報告書・大量保有報告書 |
| 投資部門別売買状況（JPX） | https://www.jpx.co.jp/markets/statistics-equities/investor-type/index.html | 毎週第4営業日公表。海外投資家・個人の売買。「恐怖」と誰が売ったかを結びつける |
| 信用取引残高（JPX） | https://www.jpx.co.jp/markets/statistics-equities/margin/index.html | 毎週公表。買い残の増減＝個人の心理 |
| 対外及び対内証券売買契約等の状況（財務省） | https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/ | 毎週木曜 8:50。海外勢の日本株売買 |
| 国債金利情報（財務省） | https://www.mof.go.jp/jgbs/reference/interest_rate/ | 「安全資産への選好」の元データ |
| 日本銀行 | https://www.boj.or.jp/ （金融政策決定会合・短観・統計） | 金融政策と為替 |
| 内閣府・総務省・e-Stat | GDP・景気ウォッチャー・CPI など | 景気の裏付け |

- **WebFetch で開くのは、WebSearch の結果に出たURLだけにする**（運営者の承認待ちで作業が止まるのを防ぐため）。
  - 検索結果に出ていないURL（ページの中で見つけたリンク、PDF・CSV、自分で組み立てたURL、手順書に書いてあるURL）は、運営者への承認依頼になり、無人の実行では数分で取り消される。
  - 開きたい資料があるときは、まずその資料名・ファイル名・日付で WebSearch し、結果に出たリンクを開く（例：「信用取引現在高 20261204 mtcurrent pdf」「対外及び対内証券売買契約等の状況 week.pdf」）。
  - 検索で見つからなければ、その資料はあきらめて別の一次資料（報道で数字を確認できるもの）を使い、報告で「開けなかった資料」として伝える。
  - シェル（curl）からは外部サイトに出られない。
- 一次資料の数字は必ず表にし、出典（資料名・公表日）を書き、「恐怖と強欲指数とどう結びつくか」を本文で説明する。
- ニュースの数字（日経平均の終値、米国株、先物、為替）も `WebSearch` で確認し、確認できない数字は書かない。報道は2〜5本に絞る。

## 3. 記事の品質基準（AdSense の「価値の低いコンテンツ」対策）

- 当サイト独自のデータ分析が7割以上（指数の分解、J式4シグナル、株価実力値、一次資料×指数）。ニュースの要約は短く。
- 表を6つ以上。表の数字は計算で出す（手で書き写さない）。
- **グラフは2〜3つ**（`bar_chart` / `score_bars` / `line_chart`）。運営者の方針：グラフで読みやすさを上げる。4つ以上は入れない（多すぎると要点がぼやける）。
  - 1つのグラフで答える問いは1つだけ（例：「どの指標が下げたか」「誰が売ったか」「その後どうなったか」）。
  - 種類を使い分ける：推移は `line_chart`、比較・寄与・内訳は `bar_chart`、6指標の点数は `score_bars`。同じ種類を3つ並べない。
  - 置き場所は、記事の結論を支える数字のある節（冒頭の結論の根拠、指数の分解、一次資料、その後の統計など）。表と同じ数字を並べ直すだけのグラフにしない。
  - `label` はグラフのタイトル（何の数字か・単位・時点）、`note` は読み方の要点を1文で。
  - グラフの直後の段落の最初の1〜2文で「グラフから分かること」を書く。
- 地の文は1,500字以上（ビルドで検査される）。ガイド記事は3,000字以上を目安。
- 冒頭に結論、最後に「今日のまとめ」、`operator_note`（運営者 J、2段落）、出典、免責（`callout warn`）、タグ。
- 文は短く、平易な日本語で。専門用語には一言の説明をつける。
- `postkit` の注意：ループ変数に `p` / `e` / `raw` を使わない（関数を上書きしてしまう）。`md(d)` は曜日つき（「12/4（金）」）なので曜日を重ねない。

## 4. ビルドと公開

```bash
rm -rf /tmp/bt && cp -r /home/claude/feargreedjapan /tmp/bt && cd /tmp/bt && python3 tools/build_site.py   # 「検査すべて合格」を確認
cd /home/claude/feargreedjapan && python3 ops/jcalc.py --commit   # デイリー・週間まとめのとき
git add content/posts/<新しいファイル> ops/state.json
git commit -m "post: <種類> <日付>" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git pull --rebase origin main && git -c push.negotiate=true push origin main
```
- push 後、`gh api "repos/kimpobblare1/feargreedjapan/actions/runs?per_page=3"` で「Build site」が success になるのを確認する（失敗したら直して再 push）。
- 公開の確認は「Build site」の success で十分（サイトのURLは WebFetch で開けないことがある）。

## 5. 報告（SendUserMessage、韓国語）

1. 何を公開したか（URL）と、要約表（指数・J式シグナル・一次資料のポイント）。
2. **X用の文章**：日本語。「本文」（リンクなし、ハッシュタグ3〜4個）と「댓글」（一言＋URL）に分ける。
   X は日本語を1文字2として数えるので、本文は全体で280以内（日本語ならおよそ130字以内）。
3. 出典リスト（Sources）。
4. 問題があれば（データが古い・ビルド失敗など）はっきり書く。

## 6. 記事の種類ごとの決まり

### A. デイリー（東京の営業日 9:00 ごろ）
- ファイル：`content/posts/blog_post_YYYYMMDD.py`（今日の日付）。MARKET_DATE＝前の営業日。
- 内容：前日の東京の終値と指数の分解 → J式4シグナル表（前日からの変化）→ 株価実力値と円の下駄 → 一次資料×指数 → 米国（7つの内訳の寄与）→ 今日の見どころと境目の素値。
- 月曜（または連休明け）は「今週の見通し」（主な予定の表）も入れる。

### B. 運営者 J の独自記事（東京の営業日 13:30 ごろ）
- ファイル：`content/posts/blog_post_YYYYMMDD-<英語スラッグ>.py`、`ARCHIVE_LINK = False`、`CRUMB_LABEL = "<題>（投資ガイド）"`。
- テーマは**事前に決めず、その日の話題から選ぶ**：当日（または前日の夜）の大きなニュース・一次資料（決算、適時開示、投資部門別売買、日銀、米国の指標など）・世界の出来事を、
  当サイトのデータ（指数・6指標・J式4シグナル・株価実力値・stats.json の2018年以降の統計）で読み解く。
- **テーマの重複は「直近4週間（28日以内）の独自記事」だけ避ける**。それより前の記事と同じテーマは、その日の話題と新しいデータで書き直すなら書いてよい（題とスラッグは変え、前の記事へのリンクを入れる）。
- **例外（大きなイベントの続報）**：直近4週間以内に同じテーマの記事があっても、大きなイベントの**結果や新しい事実**が出たときは続報を書く。
  - 対象の例：日銀会合・FOMC の結果、主要な経済指標（日米のCPI・雇用統計・GDP、日銀短観）の大きなサプライズ、相場全体を動かす大型決算、株価や為替の歴史的な急変、政策・制度の大きな変更。
  - 条件：前の記事のあとに出た結果・数字が中心であること。前の記事の見通しと実際の結果を比べる表を入れ、前の記事へのリンクを張る。題とスラッグは変える（例：`boj-result`）。
  - 結果がまだ出ていない、または新しい事実がないときは例外にせず、別のテーマを選ぶ。同じイベントの続報は原則1本まで。
- 直近4週間の独自記事の一覧は次のコマンドで確認する：
  ```bash
  python3 -c "
  import glob,re,datetime as d
  lim=(d.datetime.now(d.timezone(d.timedelta(hours=9)))-d.timedelta(days=28)).strftime('%Y%m%d')
  for f in sorted(glob.glob('content/posts/blog_post_*-*.py')):
      m=re.search(r'blog_post_(\d{8})-',f)
      if m and m[1]>=lim: print(m[1],re.search(r'^TITLE = .*',open(f,encoding='utf-8').read(),re.M)[0][8:120])
  "
  ```
- NISA で積み立てる個人投資家に役立つ視点を必ず入れる。

### C. 週間まとめ（土曜 11:00）
- ファイル：`content/posts/blog_post_YYYYMMDD.py`（土曜の日付）。月〜金の5営業日を振り返る。
- 内容：日経平均の週間の動きの表、指数の推移（line_chart）、J式4シグナルの1週間の表、素値の分解（為替以外）、株価実力値の推移、
  一次資料（投資部門別売買など）、米国、来週の予定と予想レンジ、境目の素値、用語ミニ解説。
