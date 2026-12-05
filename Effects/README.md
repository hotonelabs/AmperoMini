# エフェクトの管理と選択 / Effect management and selection

内蔵エフェクトを 1 エフェクト 1 ファイルで Git 管理し、ビルド時にどのスロットに何を入れるか(自作エフェクトを含む)を `selection.json` で選びます。

```text
Effects/
├── selection.json          ビルドに使う選択(空 = 純正ファームウェアと同一)
├── selection.example.json  記述例
├── stock/                  純正エフェクト 248 個(機械語、1 ファイル 1 エフェクト)
│   ├── manifest.json       グループごとのスロット順と名前
│   └── <GROUP>/NN_<Name>.bin
├── custom/                 自作エフェクト(1 フォルダ 1 エフェクト)
│   └── example_trem/       サンプル: トレモロ
└── sdk/                    自作エフェクト用ヘッダーとランタイム
```

## 手順

1. `Effects/selection.json` を編集する(下記)。
2. `Tools/build_effects.cmd` をダブルクリック(または `python Tools/effects/build_effects.py`)。
   次のファイルが生成されます。いずれも手で編集しないでください。
   - `Components/Effects/ADSP_Algor.c`(DSP に入るエフェクト本体)
   - `MainDSP/Config/effect_slots.h`、`MainMCU/Config/effect_slots.h`(各グループの数)
   - `MainMCU/Audio/custom_effects_table.h`(自作エフェクトの名前とパラメータ)
3. Keil で MainDSP と MainMCU の `Firmware` ターゲットをビルドする。
4. `Tools/pack_usb.cmd` でパッケージ化する。生成物が `selection.json` と食い違っていると、ここでエラーになります。

現在のスロット一覧は `python Tools/effects/build_effects.py list` で表示できます。

## selection.json

グループ名は `FX1` `FX2_DRV` `AMP` `NR` `EQ` `FX3_MOD` `DLY` `REVB` です。

```json
{
  "FX1":     {"replace": {"49": "custom:example_trem"}},
  "FX3_MOD": {"append":  ["custom:example_trem"]}
}
```

- `replace`: 既存スロット(番号は 0 始まり)を自作エフェクトに置き換えます。番号は変わらないので、そのスロットを使っているプリセットは自作エフェクトを読み込みます(ノブの値は元のまま)。
- `append`: グループの末尾に追加します。`NR` `EQ` `FX3_MOD` `DLY` `REVB` のみ可能です。
- `FX1` `FX2_DRV` `AMP` の最後の 5 スロットは SoundClone 用で、ファームウェアが特別扱いしています。そのため、この 5 つは置き換えできず、これらのグループには追加もできません。`IR_CAB` は対象外です。

## 純正エフェクトの高速化(`optimize`)

純正エフェクトは倍精度 FPU のない Cortex-M4F 向けにコンパイルされています。そのため、`double` の演算はすべて整数命令によるソフトウェア計算(1 回あたり数十〜百数十命令)になっています。Ampero Mini の Cortex-M7 は倍精度 FPU を持っているので、それらのライブラリ関数をハードウェア命令の短いコードに置き換えることで、空き CPU を増やせます。

```json
{
  "optimize": true,
  "FX1": {}
}
```

`selection.json` の最上位に `"optimize": true` を書いてビルドすると、`stock/softfloat_patches.json` に載っている純正エフェクトだけに置き換えが適用されます。

- 置き換え対象の関数は、エミュレータでテストベクトルを実行し、ある 1 種類の演算(dadd、dmul、ddiv、dsqrt、変換、比較など)と全ケースでビット単位まで一致したものに限ります。
- 置き換える範囲に外部から分岐や参照があるものは対象外です。
- 置き換え後の音声出力がエミュレータ上で純正とビット単位で一致したエフェクトだけが表に載ります。
- 表は `python Tools/effects/softfloat_patch.py report --write` で作り直せます(`pip install unicorn` と LLVM が必要、数十分かかります)。ビルド自体はこれらを必要としません。
- `python Tools/effects/softfloat_patch.py verify FX3_MOD 4` で 1 つのエフェクトを詳しく確認できます。
- `python Tools/effects/emulate.py rank` で、全純正エフェクトの推定 CPU 負荷(600 MHz に対する 1 ブロックあたりの割合)を一覧できます。

数値はエミュレータの命令数から見積もったもので、実機の計測値ではありません。

## 自作エフェクトの作り方

`Effects/custom/<フォルダ名>/` に `effect.json` と C ソースを置き、`selection.json` から `custom:<フォルダ名>` で参照します。

```json
{
  "name": "ExampleTrem",
  "groups": ["FX1", "FX2_DRV", "FX3_MOD"],
  "sources": ["example_trem.c"],
  "params": [
    {"name": "Depth", "max": 100, "default": 60},
    {"name": "Shape", "labels": ["Sine", "Square"], "default": 0}
  ]
}
```

- `name`: 本体に表示される名前(ASCII、15 文字まで)。
- `groups`: 使ってよいグループ。グループごとにコードの配置先アドレスが違うため、使うグループごとにコンパイルされます。
- `params`: 11 個まで。`knob[i]` に 0〜`max` の値がそのまま届きます。`labels` を付けると、数値の代わりにその文字列が表示されます。

C 側は `ampero_effect.h` をインクルードし、`AMPERO_EFFECT(init, process)` を 1 回だけ書きます。サンプルは `custom/example_trem/` を参照してください。

- `data` は L, R, L, R... と交互に並んだ float、`frameSize` は float の個数です。
- `process` はモジュールが Off のときも呼ばれます。`*moduleSwitch == 0` のときは `data` に触れない(またはテールだけ鳴らす)ようにしてください。
- C ライブラリはありません。`effect_math.h` の `am_sinf` `am_expf` `am_powf` `am_tanhf` などを使ってください。`memset` `memcpy` は使えます。
- グローバル変数が初期化されるのは DSP がコードをコピーしたときだけです。状態はすべて `init` で設定してください。

グループごとの上限は次のとおりです(超えるとビルドが失敗します)。

| グループ | コード+定数 | 作業 RAM | SDRAM (`AMPERO_SDRAM`) |
|---|---|---|---|
| FX1 | 25 KB | 9 KB | 512 KB |
| FX2_DRV | 25 KB | 9 KB | 256 KB |
| AMP | 32 KB | 6 KB | 256 KB |
| NR | 13 KB | 2 KB | — |
| EQ | 19 KB | 2 KB | — |
| FX3_MOD | 20 KB | 10 KB | — |
| DLY | 15 KB | 4 KB | 3 MB |
| REVB | 25 KB | 10 KB | 384 KB |

SDRAM は長いディレイバッファなどに使えますが、自動ではクリアされず、同じグループの純正エフェクトも使う領域です。

## Marshell50Jump の Cortex-M7 向け差し替え

`custom/marshell50jump/` は AMP 19 の純正演算順序を保ち、2 つの FIR 履歴をリングバッファで更新します。
LLVM 19.1.7 での既定ノブの推定サイクルは純正比 **32.75% 減**です。
15 条件 × 40 ブロックと、ノブ変更・バイパス・再初期化で純正とビット一致を確認しました。

有効にするには `Effects/selection.json` の `AMP` に次の設定を追加し、通常のビルド手順を実行します。
設定を外すと純正の DSP コードに戻ります。

```json
{
  "AMP": {"replace": {"19": "custom:marshell50jump"}}
}
```

`effect.json` の `rewrite_of` は `Effects/stock/` からの相対パスで元のエフェクトを指定します。
ビルダーは対象のスロットと名前を照合します。この指定がある場合、MCU の表示名、ノブ定義、
プリセット ID は純正の値を使います。指定できるのは元のスロットへの `replace` です。

検証とベンチマークは、既定の選択設定のまま実行できます。

```sh
python -m unittest discover -s Tools/tests -v
python Tools/effects/benchmark_marshell50jump.py --blocks 20
```

Unicorn と LLVM（clang、ld.lld、llvm-objcopy、llvm-objdump）が必要です。
[解析・ノブ/状態マップ・測定条件・14〜18 への見通し](custom/marshell50jump/ANALYSIS.md)を参照してください。
負荷はエミュレータの命令コストによる推定です。実機の負荷と音声は未計測です。

## 必要なもの

- Python 3.8 以降
- LLVM 15 以降(`clang`、`ld.lld`、`llvm-objcopy` に PATH が通っていること)。動作確認は LLVM 18 で行っています。自作エフェクトを使わないなら不要です。

## 注意

- Hotone の PC エディタは自作エフェクトを知りません。追加したスロットには専用のコード(`0x0E00` + 番号)を割り当てていますが、エディタ上では正しく表示されないことがあります。
- 工場出荷プリセット(`Tools/Bin/SysBank.bin`)は変更しません。
- この仕組みは実機での動作確認をまだしていません。最初は 1 スロットだけ置き換えて試し、問題があれば `selection.json` を空に戻して作り直してください(空にすると純正と同一の `ADSP_Algor.c` になります)。

---

## English summary

Stock effects live in `Effects/stock/` as one binary per effect. `Effects/selection.json` replaces slots
with custom effects (`replace`) or appends them (`append`, NR/EQ/FX3_MOD/DLY/REVB only; the last five
FX1/FX2_DRV/AMP slots are SoundClone slots and stay as they are). Run `Tools/build_effects.cmd`, build both
Keil projects, then run `Tools/pack_usb.cmd`. Custom effects are C sources built with clang/ld.lld for the
group's fixed code address; see `sdk/ampero_effect.h` and `custom/example_trem/`. An empty selection
reproduces the stock `ADSP_Algor.c` byte for byte. `"optimize": true` in `selection.json` replaces the
software double-precision library routines inside stock effects with Cortex-M7 FPU instructions, using the
patch list in `stock/softfloat_patches.json` (made by `Tools/effects/softfloat_patch.py report --write`; only
effects whose emulated output stays bit-identical are listed).

他の C 移植済みエフェクトと、まとめて DSP ビルドに組み込む設定は [純正エフェクトの C 移植](REWRITES.md) を参照してください。
