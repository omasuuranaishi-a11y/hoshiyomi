# 朝4時の「月と暦」イラスト版

日本時間2026年12月15日から、朝枠だけで縦長のJPEGを1日1枚配信する。GitHubの時計、投稿予約、投稿済み印と配信検査は従来どおり。過去の枠は配信しない。初回は2027年1月14日までの31組。12月15・16・17・24・25・31日は承認されたJPEGと同一。12月14日以前の画像生成は従来の分岐に残してある。

## 残り日数と追加

本番の `/api/automation/story-version` にある `almanac_illustrated.through_jst` は、開始日からJPEGとJSONがそろって連続する最後の日。リポジトリの `backend/assets/almanac-illustrated/` と照合する。本日の日本の日付との差が7日以下になったら、翌号から31日分を追加する。欠番や破損があれば原因を調べ、別日を流用しない。既存分を保持する。

1. 絵と本文は日付ごとに作る。初回の12月15〜17日の女性と構図を基準に、和の版画風の横長風景を主役にする。女性は黒髪の低いまとめ髪で一人だけ。服装は変えてよい。表情を読めない小さな後ろ姿にし、拡大しない。絵に文字を入れない。冬場も雪のない景色を半数程度交ぜる。川辺、海、商店街、室内など場所も変える。祝日や行事に合う絵を選び、毎日新しい絵にする。
2. 日本時間の暦と行事を確認する。旧暦・六曜・季節の暦は別途資料と照合する。対象日の天体情報は `python -B -m scripts.almanac_sky YYYY-MM-DD` で確認できる。星読みの2行を月の動きと具体的な行動に結びつけ、季節の暦を2行、今日の星ことばを1行で書く。本文の繰り返しを避ける。冒頭の月相、残り日数、月星座の移動時刻、輝面率は組版時に計算する。月相の当日は朝4時より前に節目を迎えても当日扱いとする。
3. 下の例のように配列をUTF-8のJSONに保存する。画像パスはそのファイルを基準とする。絵は幅860px以上、推奨1080×360px。複数の風景を縦に並べた素材を使う場合は、各場面の上端と下端を全高で割った値で `strip` を指定し、隣の場面が入らないことを確認する。
4. リポジトリのルートで `node scripts/build_almanac.cjs EDITION.json EMPTY_OUTPUT` を実行する。制作用にNode.js、`@napi-rs/canvas@0.1.100`、Pythonと `requirements-instagram.txt` が必要。Python実行ファイルは環境変数 `ALMANAC_PYTHON` で指定できる。出力先は空のディレクトリにする。組版ツールは公開処理を行わない。見出し・本文の重なり、最小文字サイズ、旧暦の日付、絵の切れ、人物の大きさを全日分確認する。
5. 完成した日付別のJPEGとJSONだけを在庫ディレクトリに追加する。まず `python -m pytest -q tests/test_illustrated_almanac.py tests/test_story_program.py` を実行する。全日分の非公開プレビューで画像と天体情報の一致、日付の連続、絵の重複、公開処理を呼ばないことを検査する。既存テスト一式も通したうえでmainへ反映する。
6. 本番の在庫末日と朝4時の単独枠を再確認する。新しい初日について既存の投稿ワークフローで `slot=morning`、`target_date=対象日`、`dry_run=true`、`force_repost=false`、`wait_until_slot=false` のみで確認する。プレビューの画像ハッシュを該当日JSONと照合する。実際の公開後にInstagramの配信画像を確認する。結果不明の場合に再送しない。

## 入力例

```json
[
  {
    "day": "2026-12-18",
    "art": "river.png",
    "strip": [
      0,
      1
    ],
    "calendar": "旧暦 11月10日　友引",
    "headline": "冬晴れの朝、知らない道へ。",
    "reading": [
      "変化を好む天王星が、牡羊座の月を後押し。",
      "出かける前に、地図で別の道を探してみて。"
    ],
    "season": "冬の川辺の楽しみ",
    "seasonLines": [
      "枯れた草の穂も、低い冬の日を浴びると金色に。",
      "風の向きが、川岸を伝って見えてきます。"
    ],
    "action": "いつもの町に、初めての角がある。",
    "ink": "#143F45",
    "deep": "#10363E",
    "shade": "#246264",
    "gilt": "#ffcf84",
    "paper": "#fff9eb",
    "accent": "#a44028"
  }
]
```

## 初回の暦の確認資料

- 月の節目は国立天文台の[2026年の暦要項](https://eco.mtk.nao.ac.jp/koyomi/yoko/2026/rekiyou263.html)と[2027年の暦要項](https://eco.mtk.nao.ac.jp/koyomi/yoko/2027/rekiyou273.html)を参照した。
- 旧暦と六曜は[2026年12月](https://www.benri.jp/calendar/?month=12&year=2026)と[2027年1月](https://www.benri.jp/calendar/?month=1&year=2027)の暦で確認する。
- 二十四節気は国立天文台の[二十四節気・雑節](https://eco.mtk.nao.ac.jp/koyomi/yoko/2027/rekiyou272.html)、行事の背景は[農林水産省の年末年始の食文化](https://www.maff.go.jp/j/pr/aff/1712/characterinformation.html)なども参照する。
