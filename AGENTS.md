# AS4 計算資産の研究・保存指示

2026-12-01 / 運用版3。as4-data は大川新之介・植田一石の共同研究 AS4 に付随する非公開の計算資産リポジトリであり、独立した数学研究の正本ではない。

## 公表前軽量化の実行入口（2026-12-01）

2026-12-01、利用者から大川さんを as4-data に招待済みとの明示報告と、招待承認を待たずに資産移管を進める指示があった。招待承認・本人による取得確認は移管・検証済み資産の本体からの除去・許可済みの履歴切替の停止条件にしない。承認されるまでは本人が取得できない可能性を明記し、承認済みと推定しない。実行者自身の認証、非公開の維持、immutable Release、全bytesの再取得・SHA-256照合、固定参照・再現性と別途必要な履歴切替の許可は従来どおり必須。権限設定は変更しない。

as4 の第471版の原稿・内部公表準備を保持し、ユーザーが明示した軽量化タスクでは as4 の [実行指示](https://github.com/uedakazushi/as4/blob/main/prompts/ASSET_MIGRATION.md) と [分離計画](https://github.com/uedakazushi/as4/blob/main/research/notes/ASSET_SEPARATION_PLAN.md) に従う。次段階は as4 の STATE.maintenance.asset_migration。as4-data に別の数学キューを作らない。

現在の目的は単なる小試験ではなく、必要資産の実転送・全対象の読み戻し・元bytesの検証・固定台帳と選択取得・本体軽量化の完遂。16 KiB超を初期候補とするが、必要な小資産、全分割ファイル、実依存、重複パスも扱う。データ本体は private Release 添付、通常Gitは管理用のみ。元の約6.88 GB全体をそのまま履歴archiveにしない。保存・再取得未確認の元データを消さない。

初回は実タスク内の upload/readback と immutable 設定を確認。権限・ネットワーク・設定が足りない場合は可能な準備を進め、阻害事項を記録する。公開範囲や権限を変更しない。as4-data 自身の履歴は変更しない。as4 の一回限りの履歴切替は同repoの実行指示と明示許可・共同研究上の合意に従う。

## 入口と正本

研究方針・論文・証明・ノート・課題・検証コードの正本は `uedakazushi/as4` の main。主たる公表用原稿は **as4 の `papers/as4.tex`**。このリポジトリに論文のコピーや別の課題キューを作らない。

「as4 の目標を完遂」等の依頼では、`python3 scripts/as4_entry.py` で as4 の研究入口へ進み、as4 の `research/plan_ja.tex`、AGENTS、HANDOFF を読み、STATE にある現在の対象課題を選ぶ。資産台帳の整備・PASS 数・環境構築を数学の完了としない。設定の正本は as4 の `scripts/cloud_codex_setup.sh` であり、`python3 scripts/as4_entry.py --setup` はそこへ委譲する。

明示された `AS4_REPO_ROOT`、`AS4_DATA_ROOT` を尊重する。複数の候補がある場合は曖昧な checkout を書き換えない。最新 main、適用される指示、未保存変更を確認し、他の作業者の変更を保持する。

## 保持する内容と確実性

研究の価値、正確性、理解、再現性を優先する。容量・ファイル数・計算回数を研究の達成基準にしない。有効な証明、反例、失敗した方法の本質的障害、再取得困難な入力は失わない。数学的着想・有用な式・障害は as4 の現行ノートや論文へ統合し、旧作業フォルダを保管するだけで代用しない。

証明済み、追加仮定付き、未完成、予想、計算的観察を区別する。原稿に証明があること、証明を今回点検したこと、計算を再実行したこと、形式検証を区別する。主張の仮定・依存・証明先・未解決点は as4 に記す。誤りが分かったら依存する主張を見直し、本文・要約・方針・hub を訂正する。資産移管や同じ検証の再実行で数学の進捗版を増やさない。

外部結果を使う場合は一次資料の具体的定理・仮定・出典を確認し、as4 に書誌・参照先を保存する。未確認の引用内容や新規性を推測しない。公表原稿は日本語 LuaLaTeX を基本とし、研究経緯でなく現在の有効な成果を説明する。公表・投稿・共同研究者への送信・共有権限変更は通常の資産保存から推定しない。

## 小さな main と固定資産

main には catalog、schema、必要な小スクリプト、運用文書だけを置く。巨大な gzip、tar、行列、証明書本体を Git の通常 blob として追加しない。必要な大きい資産は、この非公開リポジトリの Release 添付へ保存する。旧 ZIP、履歴 archive、バックアップ、全試行ログ、組版生成物や cache を現行の入口に蓄積しない。

catalog.json は現行の改変不可 Release 添付を固定する。新たな分離では as4 の現行資産を確認なしに消さない。ファイルの役割を名前だけで判断せず、metadata、参照、利用する検証器の順に必要部分を調べる。559 枝全ての通読を着手条件にしない。

小 JSON の入力定義・archive_sources・pinned_sha256 と split manifest は基本的に as4 に残す。H 曲線で直接使う小 source / pivot / selection を単に experiments 配下だからという理由で移動しない。split は manifest と全パーツを一単位として扱う。

新資産は新しい ID、Release 添付、hash で登録する。登録済み ID / 添付 / golden certificate の bytes を上書きしない。既存 Release 添付の削除、`--clobber`、tag の付け替えをしない。別の世代は新 ID で共存させ、as4 の profile が選ぶ版を明示する。

元パス、既存 pinned SHA-256、旧 SOURCE_COMMIT を維持する。旧 commit は出典ラベルであり、新 main の SHA に一律置換しない。direct read / gzip.open / import があるため、取得した asset は as4 が指定する元の相対パスへ同じ bytes で準備する。取得済み cache を Git に再追加しない。

## 保存と検証の順序

1. as4 で必要な新結果・検証コード・再現手順を現在形に整理し、保存する資産を確定する。
2. 初回 draft 前に immutable releases 設定を確認し、private as4-data の新 draft Release へ必要な全 asset を保存する。Release 本文には source commit、数学上の範囲、再現・検証方法を簡潔に記す。設定未確認を設定済みと扱わない。
3. `scripts/catalog.py verify-upload` で全添付を API から読み戻し、元ファイルと bytes / SHA-256 を照合する。tar は全 member のパス・hash を確認する。全添付確認後に publish し、`register` が API の draft=false / immutable=true を実確認して再読み戻ししたものだけ台帳へ登録する。失敗時に元データを削除しない。
4. `python3 scripts/catalog.py validate` を実行し、catalog と必要な文書を as4-data の main に通常 commit / push。反映を確認する。
5. as4 の `scripts/assets.py pin` で登録済み metadata を lock に固定し、profile を明示更新する。取得・check と、必要な数学検証を行う。
6. as4 の本文・ノート・方針・README と lock / profile を現在形に揃え、main に通常 commit / push。
7. その内容に基づき共同研究の `uedakazushi/research-hub-okawa` の該当項目を更新する。他の研究・並行変更を保持する。

`catalog.py validate` は形式検証であり、Release の実在・読込可能性や数学の正しさを保証しない。登録時の読み戻し、as4 からの取得、数学検証、remote 反映、hub 反映は別々に報告する。実施していない確認は未実施と記す。

通常の main commit / push は承諾を求めず、保存担当が節目と15〜30分を目安に行う。既存指示と user の依頼を尊重し、force push、通常運用での履歴改変、GitHub Actions の追加・起動は行わない。認証、権限、sandbox、共有範囲を勝手に変更しない。認証情報をログやファイルへ出さない。

GitHub 管理中は Library への定常的な二重保存や bundle を作らない。push 不能時の緊急保存や別途指定は許可された非公開の保存先を用いる。旧 Library ファイルをこの整理のために削除しない。

hub には主要到達点、確実性、未解決の核心、次の一手、依存、正本・再開先、実際の確認日を記す。詳細証明・todo・移管履歴を複製しない。実質的変更がなければ日付だけを書き換えない。as4-data、as4、hub の保存成否を別々に確認し、未反映なら理由と残項目を報告する。
