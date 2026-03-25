# img2fits

ヘッダなしの生バイナリ画像を FITS に変換するための最小構成です。

このツールでは、次の 3 つを CLI オプションで指定します。

- ビット深度: 省略時は自動推定
- 寸法: 必須
- バイトオーダー: 省略時は little

寸法は `--dimension HEIGHT WIDTH` または `-d HEIGHT WIDTH` で指定します。ただし、どちらか一方に `-1` を与えると、もう片方とファイルサイズから自動計算します。両方を `-1` にすることはできません。

ビット深度は `--bit-depth` または `-b` で指定でき、`8`、`16`、`32` を受け付けます。raw データは unsigned integer として解釈します。`--bit-depth` を省略した場合は、ファイルサイズと寸法から自動推定します。候補が複数あって一意に決まらない場合は、明示指定が必要です。

## 1. uv のインストール

macOS / Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Homebrew を使う場合:

```bash
brew install uv
```

インストール確認:

```bash
uv --version
```

## 2. セットアップ

依存関係を同期します。

```bash
uv sync
```

テストも実行する場合は開発依存も含めて同期します。

```bash
uv sync --group dev
```

## 3. 変換の実行

基本形:

```bash
uv run python img2fits.py input.raw output.fits -d 6144 6144
```

この例では bit depth を自動推定し、little-endian の raw として読み込みます。

### オプション例

幅を自動計算する場合:

```bash
uv run python img2fits.py input.raw output.fits -b 16 -d 6144 -1
```

高さを自動計算する場合:

```bash
uv run python img2fits.py input.raw output.fits -b 16 -d -1 6144
```

big-endian の場合:

```bash
uv run python img2fits.py input.raw output.fits -b 16 -d 6144 6144 --byte-order big
```

32-bit raw の場合:

```bash
uv run python img2fits.py input.raw output.fits -b 32 -d 4096 4096
```

出力先に既存ファイルがあっても常に上書きします。

```bash
uv run python img2fits.py input.raw output.fits -d 6144 6144
```

bit depth を自動推定できない場合は、明示指定します。

```bash
uv run python img2fits.py input.raw output.fits -b 16 -d 6144 -1
```

## 4. テスト

テストでは raw テストデータを一時ディレクトリにその場で生成します。

```bash
uv run pytest
```

## 5. このスクリプトが行うこと

- ビット深度から 1 画素あたりのバイト数を決定
- `--bit-depth` が省略された場合は、ファイルサイズと寸法から自動推定
- 寸法の片側が `-1` ならファイルサイズから自動計算
- 入力ファイルサイズが `width x height x bytes_per_pixel` と一致するか検証
- `numpy` で生バイナリを 2 次元画像へ整形
- `astropy.io.fits` で Primary HDU を作成
- 既存ファイルがあれば上書きして FITS ファイルとして書き出し

## 6. 注意点

- 元データの行順は、ファイル内の並びをそのまま上から下へ 2 次元配列に並べています
- 画像が極端に暗い、または値が不自然な場合は `--bit-depth` や `--byte-order` を見直してください
- 75497472 バイトの入力に対して `--bit-depth 16 --dimension 6144 6144` を指定すると、6144 x 6144 x 2 バイトとして一致します
- `--dimension 6144 6144` のように寸法が既知なら bit depth は自動推定できます
- `--dimension 6144 -1` のように片側を自動計算し、かつ bit depth も省略すると候補が複数になる場合があります。その場合は `--bit-depth` を指定してください