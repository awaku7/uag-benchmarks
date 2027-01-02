# Windows 11 Home（WSL 2）で試し実行する手順

英語版は [windows-wsl2.md](windows-wsl2.md) です。

Windows 11 Home には Hyper-V がありません。でも Docker Desktop の
WSL 2 用の仕組みで足ります。DeepSWE の課題は全部 Linux のコンテナ
なので Home で問題ありません。

Pier 自体は PowerShell ではなく WSL 2 の中（Ubuntu）で実行します。
実行側が POSIX 前提の作りで、置き場所も WSL 側のほうが速くて
Windows の権限まわりの癖も出ません。

## 必要なもの

- Windows 11 64 ビット、バージョン 23H2（ビルド 22631）以降
- BIOS/UEFI でハードウェア仮想化が有効なこと
- WSL のバージョン 2.1.5 以降
- メモリ 16 GB 以上（課題のコンテナ1つで 8 GB を使います）

ライセンスの注意です。Docker Desktop は個人利用なら無料です。
従業員 250 人超または年間売上 1,000 万ドル超の組織での業務利用は
有料の契約が要ります。

## 1. WSL 2 を入れる

管理者の PowerShell で実行します。

```powershell
wsl --install
```

Windows を再起動します。Ubuntu の初回セットアップが始まるので
UNIX のユーザー名とパスワードを決めます。そのあと WSL 自体を
更新します。

```powershell
wsl --update
wsl --version
```

## 2. Docker Desktop を入れる

Docker Desktop for Windows を入れて起動し、規約に同意します。
次に Settings → Resources → WSL Integration を開き、作業に使う
Ubuntu を有効にします。その Ubuntu の中で確認します。

```sh
docker run hello-world
docker ps
```

Ubuntu の中で `docker` が見つからない、またはデーモンにつながら
ないときは、WSL Integration が切れているか Docker Desktop が
起動していません。

## 3. WSL にメモリを渡す

DeepSWE の課題コンテナは 8 GB を要求します。Windows 側で
`C:\Users\<あなた>\.wslconfig` を作るか編集します。

```ini
[wsl2]
memory=12GB
processors=4
```

機械に合わせて調整します。Windows 側には最低 4 GB 残します。
PowerShell で `wsl --shutdown` を実行してから Ubuntu を開き直すと
反映されます。

## 4. Ubuntu の中で準備する

ここからは全部 Ubuntu のターミナルでの作業です。リポジトリは
`/mnt/c/...` ではなく WSL 側のホームの下に置きます。

```sh
sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip git

git clone https://github.com/datacurve-ai/deep-swe
git clone https://github.com/awaku7/uag-benchmarks
cd uag-benchmarks
python3 -m venv .venv && .venv/bin/pip install -e .
. .venv/bin/activate

export UAGENT_OPENAI_API_KEY=...   # 自分のキー。コミットしないこと
```

このリポジトリを入れると依存として Pier も入ります。Pier は
アダプタを自分のプロセスの中に読み込むので、`pier` は有効化した
`.venv` のものを使う必要があります。別に入れた `pier`（たとえば
`uv tool install` のもの）では `uag_bench` を読み込めず、モジュール
が見つからないエラーになります。

## 5. 試し実行する

まず課題1件から始めます。実行手順は
[benchmarks/deepswe-v1.1/README.ja.md](../benchmarks/deepswe-v1.1/README.ja.md)
を見てください。

実行結果は Pier の作業フォルダの `jobs/` の下に残ります。パスは
実行の最後に表示されます。失敗を報告するときは jobs フォルダごと
残してください。アダプタ自身のログは、試行のエージェントログの
フォルダにある `uag.stdout.log` と `uag.stderr.log` です。

## うまくいかないとき

- **`wsl --install` で仮想化が無効と言われる**: BIOS/UEFI の設定で
  Intel VT-x / AMD-V（SVM）を有効にします。
- **実行が極端に遅い**: リポジトリが `/mnt/c` の下にあるはずです。
  Ubuntu のホームの下へ移します。
- **`pier` が Docker につながらない**: Windows で Docker Desktop を
  起動して、手順2を確認し直します。
