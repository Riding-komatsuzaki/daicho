# AI副業で稼げなかった台帳

「AI で作ったものをお金に変える」で赤字か撤退になった実数を、1 人 1 行で並べる公開の台帳です。売り物はありません。
行は X の投稿への返信で受け付け、運営が `data/daicho.csv` に写します。ページは `docs/index.html`(GitHub Pages)です。

## 行の足し方
1. 返信の 5 項目(手法 / 期間 / 費用 / 得た金額 / 止まった原因)を `data/daicho.csv` に 1 行足す。名前は返信のハンドル。「匿名で」なら name を `匿名で` にして source_url は空にする。
2. `python3 scripts/build_site.py` でページを作る(載せられない行があれば止まる)。
3. `git add data/daicho.csv docs/index.html && git commit && git push`。

## 候補の承認
毎日、`data/weekly/kouho_pending.csv`(非公開)に候補の下書きが溜まる(収集は `scripts/daily_collect.sh`、件数は `data/count_daily.json`)。手法名を一般名に書き直して `data/kouho.csv` に移す。土曜の投稿はここから作られる。

## 週報の入れ方
水曜の朝までに `data/shuho.csv` に 1 行(week, videos, cost_yen, views, clicks, earned_yen, changed, hours)。

## 毎朝の仕事(launchd)
`auto/run.sh` が 8 時 5 分に動き、`drafts/<日付>.md` に下書きを作って通知する。投稿は手で。止めるときは `auto/休む` を置く。

## 費用
`python3 scripts/api_budget.py show`。twitterapi.io と X 公式 API の合計で月 $10 が上限。

## テスト
`python3 -m unittest discover -s tests -t .`

## 非公開のもの
依頼先の一覧、持ち主の手順書、禁止語の一覧(`data/weekly/banned.txt`)は、このリポジトリの外(非公開)に置く。他人の投稿の本文や要約は公開側に入れない。
