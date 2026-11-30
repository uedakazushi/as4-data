# as4-data

**大川新之介・植田一石の共同研究 AS4 の計算資産を管理する非公開リポジトリです。** 研究方針、数学の本文、現在の課題、検証コードの正本は [uedakazushi/as4](https://github.com/uedakazushi/as4) の main にあります。主原稿は `as4/papers/as4.tex` です。

2026-12-01 / 運用版3。D4 と四分割495 Pfaffian 入力を既存 Release `as4-fixed-20261201-pilot`（ID `463880196`）に保存した。両添付を下書き時と確定後に GitHub から読み戻し、添付・全パーツの SHA-256 を照合して固定目録へ登録した。API で非公開リポジトリの Release が `immutable=true` であることを確認した。依存をまとめた Release も確定し、固定目録は16添付、942メンバー（他研究の旧版114 blobを含む）。残る移管状況は as4 の STATE を参照。

## 公表前軽量化の実行入口（2026-12-01）

2026-12-01、利用者から大川さんを as4-data に招待済みとの明示報告と、招待承認を待たずに資産移管を進める指示があった。招待承認・本人による取得確認は移管・検証済み資産の本体からの除去・許可済みの履歴切替の停止条件にしない。承認されるまでは本人が取得できない可能性を明記し、承認済みと推定しない。実行者自身の認証、非公開の維持、immutable Release、全bytesの再取得・SHA-256照合、固定参照・再現性と別途必要な履歴切替の許可は従来どおり必須。権限設定は変更しない。

as4 の第471版の原稿・内部公表準備を保持し、ユーザーが明示した軽量化タスクでは as4 の [実行指示](https://github.com/uedakazushi/as4/blob/main/prompts/ASSET_MIGRATION.md) と [分離計画](https://github.com/uedakazushi/as4/blob/main/research/notes/ASSET_SEPARATION_PLAN.md) に従う。次段階は as4 の STATE.maintenance.asset_migration。as4-data に別の数学キューを作らない。

現在の目的は単なる小試験ではなく、必要資産の実転送・全対象の読み戻し・元bytesの検証・固定台帳と選択取得・本体軽量化の完遂。16 KiB超を初期候補とするが、必要な小資産、全分割ファイル、実依存、重複パスも扱う。データ本体は private Release 添付、通常Gitは管理用のみ。元の約6.88 GB全体をそのまま履歴archiveにしない。保存・再取得未確認の元データを消さない。

初回は実タスク内の upload/readback と immutable 設定を確認。権限・ネットワーク・設定が足りない場合は可能な準備を進め、阻害事項を記録する。公開範囲や権限を変更しない。as4-data 自身の履歴は変更しない。as4 の一回限りの履歴切替は同repoの実行指示と明示許可・共同研究上の合意に従う。

## Cloud から始める

Cloud の環境には **as4 と as4-data の両リポジトリ**を指定します。環境構築の正本は as4 の `scripts/cloud_codex_setup.sh`、研究再開の入口は `scripts/cloud_research_start.py` です。as4-data 側に別の研究課題や別の依存環境を作りません。

as4-data のルートから始める場合は、次を実行します。

```bash
python3 scripts/as4_entry.py --setup
python3 scripts/as4_entry.py
```

前者は as4 を見つけて正本の環境構築へ委譲し、後者は現在の研究課題と資産の状態を読む入口へ委譲します。導入内容だけを見る場合は `python3 scripts/as4_entry.py --setup --plan`。配置を自動判定できなければ `AS4_REPO_ROOT` に as4 の絶対パスを指定します。委譲時にはこの checkout を `AS4_DATA_ROOT` として渡します。

準備後に「as4 の目標を完遂してください」と依頼されたエージェントは、as4 の現行方針と AGENTS、現在の STATE / HANDOFF に従って研究を継続します。ここにある資産台帳の整備だけを研究の完遂としません。現在の空 profile は外部資産を要求せず、既存資産を使った研究を妨げません。

共同研究者が as4-data を利用するには、この非公開リポジトリへのアクセス権が別途必要です。共同研究者表示はアクセス設定済みという意味ではありません。

## 保存するもの

| 場所 | 役割 |
|---|---|
| `catalog.json` | 登録済み Release 添付の ID、サイズ、SHA-256、元の相対パスを記した小さな台帳 |
| `schema/catalog.schema.json` | 台帳形式 version 1 の機械可読定義 |
| `scripts/catalog.py` | 台帳検証、draft 添付の読み戻し、改変不可の公開済み添付の新 ID 登録 |
| `scripts/as4_entry.py` | as4 の環境構築・研究再開への入口 |
| `AGENTS.md` | 保存、検証、正本への接続、hub 更新の指示 |
| GitHub Releases の添付 | 大きな入力、固定証明書、必要な再開資産の実体 |

main には大量の計算データをコミットしません。添付ファイルは Git の通常 clone に含まれず、as4 が必要な profile だけを取得します。論文・証明・現在の課題は as4 に保持します。小さい split manifest も as4 に残し、全パーツを一つの依存単位として扱います。

台帳は論理 ID ごとに `release_id`、`asset_id`、添付名、byte 数、SHA-256、`format`、`members` を固定します。`format=file` は元パス一つ、`format=tar` は通常ファイルだけを含む tar / tar.gz です。member のパスは `certificates/`、`research_inputs/`、`research/experiments/`、`work/` に限ります。絶対パス、親ディレクトリ参照、重複 member、symlink / hardlink は認めません。

同じ論理パスの新バージョンは新しい ID と添付で保存します。登録済み ID と bytes を上書きせず、利用側 profile が選ぶ版を明示します。旧 `SOURCE_COMMIT` と既存の `pinned_sha256` は出典・検証条件として保持します。

## 新しい計算資産を保存する順序

研究中に必要な大容量成果が生じたときだけ実施します。環境構築時に空の Release や実験用資産を作る必要はありません。

1. as4 の主張・検証コード・再現手順を整理し、必要な添付を作成します。一つの証明の依存を途中で切らず、split は全パーツを揃えます。再生成できるログだけを証明書にしません。
2. **初回 draft の作成前に immutable releases 設定を確認**し、新しい draft Release へ必要な全添付をアップロードします。Release はこの非公開リポジトリの公開範囲を維持します。既存添付の削除、同名上書き、`--clobber` は使いません。添付には source commit と再現手順を Release 本文で対応付けます。設定を確認できない状態を「有効」と扱いません。
3. 各添付について **GitHub から実際に読み戻した bytes** を元ファイルと照合します。ID は作成した Release / asset の実 ID を使います。このコマンドは catalog と remote を変更しません。

   ```bash
   python3 scripts/catalog.py verify-upload ASSET_ID \
     --release-id RELEASE_NUMBER --asset-id ASSET_NUMBER \
     --source-file /absolute/path/to/prepared-file.gz \
     --path research_inputs/original-filename.json.gz
   ```

   全添付を確認後に Release を publish し、次の登録コマンドを実行します。`register` は **Release API の `draft=false` と `immutable=true` を実確認**し、添付を再度読み戻して一致した場合だけ local catalog へ登録します。読込ができることと、改変不可であることを区別します。

   ```bash
   python3 scripts/catalog.py register ASSET_ID \
     --release-id RELEASE_NUMBER --asset-id ASSET_NUMBER \
     --source-file /absolute/path/to/prepared-file.gz \
     --path research_inputs/original-filename.json.gz
   ```

   tar / tar.gz を一つの添付にする場合は `--format tar` を付け、`--path` を省きます。tar の member 名自体を as4 の相対パスにします。全 member の hash も読み戻し後に計算します。

4. `python3 scripts/catalog.py validate` が通ったら、catalog と必要な説明を as4-data の main に通常 commit / push し、反映を確認します。
5. as4 のルートで、登録済み ID を lock に固定します。

   ```bash
   python3 scripts/assets.py pin --asset ASSET_ID --data-root ../as4-data
   ```

   対象 profile の `assets` 配列へ ID を明示して、`plan` → `fetch` → `check` を実行します。例えば `python3 scripts/assets.py check --profile PROFILE_NAME --data-root ../as4-data`。同じ元パスを二つの asset から要求する profile は作りません。
6. 元パスに得られた bytes と既存 hash を確認し、対象の数学検証を実行します。その後に as4 の lock / profile、本文・方針・ノートを通常 commit / push します。最後に共同研究 hub の該当項目を更新します。

**immutable 設定確認 → draft へ全資産保存 → 読み戻し確認 → publish / 改変不可確認 → as4-data の台帳保存 → as4 の lock / profile と研究内容保存 → hub** の順序を保ちます。取得確認前に元資産を削除しません。既存資産の移管は、この順序を実データで検証してから小さな単位で進めます。

## 認証と再現性

台帳検証と研究入口には Python 3.10 以降の標準ライブラリを使います。`register` の読み戻しには GitHub CLI の `gh api` を使い、既存の gh 認証または正規の `GH_TOKEN` / `GITHUB_TOKEN` を利用します。トークンをファイルや台帳へ記録しません。Cloud の Git clone 権限が Release API の権限まで自動的に供給されるとは仮定しません。

読込には as4-data の Contents read、Release 保存には必要な write 権限が必要です。取得に失敗したら未保存・未検証として扱い、元ファイルを保持します。取得失敗を空の入力や成功へ置き換えません。秘密情報・認証設定・共有範囲の変更で問題を迂回しません。

本体からファイルを外すだけでは過去の Git blob は消えません。先端の軽量化、ローカル cache、履歴・clone 容量は別々に測ります。履歴改変や巨大ファイルの全面移管は、この台帳の整備だけでは実行しません。

## 形式検証

```bash
python3 scripts/catalog.py validate
python3 -m unittest discover -s tests -p 'test_*.py'
```

これらは形式・取得境界の検証です。数学の証明、実 Release への upload / readback、Cloud 環境全体の再現とは区別します。実施した確認だけを報告してください。

運用の根拠: [GitHub Release assets API](https://docs.github.com/en/rest/releases/assets)、[GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)、[gh api](https://cli.github.com/manual/gh_api)。2026-11-29 確認時、添付は一ファイル 2 GiB 未満、一 Release は最大 1,000 添付です。初期の移管候補 1,118 ファイルを一つの Release に機械的に詰めません。
