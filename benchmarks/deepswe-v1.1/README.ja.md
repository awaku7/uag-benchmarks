# DeepSWE v1.1

英語版は [README.md](README.md) です。

Datacurve のベンチマークです。汚染のないオリジナル課題が 113 件、
対象は 91 リポジトリと 5 言語（TypeScript、Go、Python、JavaScript、
Rust）です。長めのソフトウェア開発の課題が集まっています。

- サイト: https://deepswe.datacurve.ai/
- データセット: https://github.com/datacurve-ai/deep-swe
  コミット `0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea` で固定
- 実行側: Pier（`datacurve-pier>=0.3.1,<0.4`。v1.1 は検証環境が
  分かれているため 0.3.0 より新しい版が要ります）

## v1.1 の採点の仕組み

エージェントは自分のコンテナの中で作業し、成果をコミットする
必要があります。検証側のフックが `git diff <base_commit> HEAD` を
`model.patch` として取り出し、そのパッチだけが新しい検証用
コンテナで採点されます。コミットしていない変更は0点です。

## 実行手順

Windows 11（Home 含む）では全部 WSL 2 の中で実行します。準備は
[docs/windows-wsl2.ja.md](../../docs/windows-wsl2.ja.md) を見て
ください。

```sh
git clone https://github.com/datacurve-ai/deep-swe
python3 -m venv .venv && .venv/bin/pip install -e /path/to/uag-benchmarks
. .venv/bin/activate   # Pier はこの venv から実行します。アダプタを
                       # 自分のプロセスに読み込むためで、この
                       # リポジトリを入れると Pier も依存で入ります

# 試し実行: 課題1件
pier run -p deep-swe/tasks/<task-id> \
  --agent-import-path uag_bench.pier_agent:UagAgent \
  --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54 \
  --ae UAGENT_OPENAI_API_KEY=...

# 一部だけ: 決まった選び方で抜き出す
pier run -p deep-swe/tasks \
  --agent-import-path uag_bench.pier_agent:UagAgent \
  --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54 \
  --ae UAGENT_OPENAI_API_KEY=... \
  --n-tasks 10 --sample-seed 0

# 全件: 113 件全部（先に費用と時間を確認すること）
pier run -p deep-swe/tasks \
  --agent-import-path uag_bench.pier_agent:UagAgent \
  --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54 \
  --ae UAGENT_OPENAI_API_KEY=...
```

オプションの書き方は datacurve-pier 0.3.1 の `pier run --help` で
確認済みです。

## モデル

2027-01-02 に決定。OpenAI の直通で `gpt-6-luna` です。この構成の
ネットワーク許可先は、推論の `api.openai.com` と、導入のときの
PyPI だけです。

## 状態

Pier 用のアダプタは実装済みで（`src/uag_bench/`）、単体テストも
あります。試し実行そのものはまだです。あなたの機械の Docker が
要ります（開発用の VM には Docker がありません）。
