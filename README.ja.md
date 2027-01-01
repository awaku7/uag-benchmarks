# UAG Benchmarks

[UAG (Universal AI Gateway)](https://github.com/awaku7/agentcli) を公開ベンチマークで測るためのアダプタと実行記録のリポジトリです。

UAG 本体はベンチマークに依存しません。このリポジトリには、UAG をベンチマークのサンドボックスへ入れて非対話で動かす薄いアダプタと、ベンチマークごとの固定した版数と実行手順と結果の要約を置きます。

## ベンチマーク

| ベンチマーク | 実行側 | 状態 |
| --- | --- | --- |
| [DeepSWE v1.1](benchmarks/deepswe-v1.1/) | Pier（Harbor の派生） | 最初の一件、対応中 |
| Terminal-Bench 2系 | Harbor | 候補、未着手 |
| SWE-bench（Verified / Pro） | Harbor | 候補、未着手 |

ベンチマークは1件ずつ足します。前の一件の試し実行が通ってから次を足します。手順は [docs/adding-a-benchmark.md](docs/adding-a-benchmark.md) を見てください。

## 設計

今の主なベンチマークは Harbor の課題形式でそろっています。DeepSWE v1.1 は Pier で回り、Terminal-Bench と SWE-bench は Harbor 本体で回ります。なので UAG のアダプタは1つに共用し、Pier 用と Harbor 用の薄い入り口だけを分けます。

UAG はサンドボックスの中で非対話の形で動かします。

```sh
uag -C /app --non-interactive -M "<課題文>"
```

プロバイダとモデルは UAG 自身の設定（`UAGENT_PROVIDER` / `UAGENT_DEPNAME` と、そのプロバイダの API キー）で、環境変数としてサンドボックスへ渡します。キーをコードへ埋め込むことはしません。

## 結果

結果の要約は [results/](results/) に実行ごとに1ファイル置きます。数字だけは記録しません。モデルと UAG の版数と実行側とデータセットの固定値と実行場所（Docker か Modal）と課題数と日付を必ず添えます。

## ライセンス

Apache License 2.0。[LICENSE](LICENSE) を見てください。
