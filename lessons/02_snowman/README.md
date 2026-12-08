# レッスン02: 雪だるまを作る

**球・円すい・円柱・ドーナツ（トーラス）** といった基本図形（プリミティブ）を組み合わせて、
最初の 3D モデル「雪だるま」を作ります。

![完成イメージ](snowman.png)

- 完成ファイル: [`snowman.blend`](snowman.blend)（Blender で File → Open して中を見られます）
- ブラウザで回して見る: [`../../viewer/`](../../viewer/)（[`snowman.glb`](snowman.glb) を表示）
- スクリプト: [`snowman.py`](snowman.py)

## このレッスンで覚えること

| やること | 操作 |
|---------|------|
| 図形を **数字で正確に** 追加する | `Shift + A` → 追加直後の **Adjust Last Operation** パネル |
| 表面をなめらかに見せる | 右クリック → **Shade Smooth** / **Shade Auto Smooth** |
| 同じ色を使い回す | Material タブのプルダウンで既存のマテリアルを選ぶ |
| 複製する | `Shift + D` |
| まとめて動かせるようにする（親子関係） | `Ctrl + P` → Object |
| カメラを今の視点に合わせる | `Ctrl + Alt + テンキー0` |
| 保存・書き出し | `Ctrl + S`、File → Export → glTF 2.0 |

## 設計図

Blender では **Z が上、-Y が正面**（テンキー `1` で正面から見たときに手前が -Y）です。単位はメートル。
雪玉は下から順に積み、**少しずつめり込ませる** のがコツです（ぴったり接していると浮いて見える）。

```
            ┌───┐       Hat_Crown  円柱 半径0.34  高さ0.5   Z=4.12
          ──┴───┴──     Hat_Brim   円柱 半径0.55  高さ0.05  Z=3.86
            ( ° ° )>    Head       球   半径0.5             Z=3.45  （目・鼻つき）
         \ ≡≡≡≡≡≡≡ /    Scarf      トーラス 外0.40 太さ0.10  Z=3.02
          (    ●    )   Body_Middle 球  半径0.7             Z=2.40  （ボタン3つ・腕2本）
         (           )
        (             ) Body_Bottom 球  半径1.0             Z=0.90  （地面に 0.1 めり込む）
       ─────────────────  Ground   平面 Z=0
```

全パーツの数値（`snowman.py` と同じ）:

| 名前 | 追加するもの（`Shift+A` → Mesh →） | パネルで入れる値 | 位置 Location (X, Y, Z) | 回転 Rotation | 色 |
|------|-----------------|----------------|------------------|------|----|
| Body_Bottom | UV Sphere | Radius 1.0 | (0, 0, 0.9) | | Snow |
| Body_Middle | UV Sphere | Radius 0.7 | (0, 0, 2.4) | | Snow |
| Head | UV Sphere | Radius 0.5 | (0, 0, 3.45) | | Snow |
| Eye_L / Eye_R | UV Sphere | Radius 0.06 | (∓0.17, -0.45, 3.56) | | Coal |
| Nose | Cone | Radius 1: 0.08, Radius 2: 0, Depth 0.45 | (0, -0.68, 3.43) | X 90° | Carrot |
| Button_1〜3 | UV Sphere | Radius 0.07 | (0, -0.63, 2.7) / (0, -0.70, 2.4) / (0, -0.63, 2.1) | | Coal |
| Scarf | Torus | Major Radius 0.40, Minor Radius 0.10 | (0, 0, 3.02) | | Scarf |
| Scarf_Tail | Cylinder | Radius 0.10, Depth 0.55 | (0.22, -0.62, 2.75) | X -24°, Y -6° | Scarf（Scale Y を 0.35 にして平たく） |
| Arm_L / Arm_R | Cylinder | Radius 0.035, Depth 1.3 | (∓1.15, 0, 2.8) | Y ∓55° | Wood |
| Hat_Brim | Cylinder | Radius 0.55, Depth 0.05 | (0, 0, 3.86) | | Coal |
| Hat_Crown | Cylinder | Radius 0.34, Depth 0.5 | (0, 0, 4.12) | | Coal |
| Hat_Band | Cylinder | Radius 0.345, Depth 0.09 | (0, 0, 3.93) | | Scarf |

色（Base Color の RGB。カラーピッカーの **RGB** タブで入力できます）:

| マテリアル | R, G, B | Roughness | 備考 |
|-----------|---------|-----------|------|
| Snow | 0.92, 0.95, 1.00 | 0.6 | Subsurface Weight 0.15（光が少し中に入る、雪っぽい柔らかさ） |
| Coal | 0.02, 0.02, 0.02 | 0.4 | 目・ボタン・帽子 |
| Carrot | 0.95, 0.35, 0.05 | 0.5 | 鼻 |
| Scarf | 0.75, 0.05, 0.06 | 0.8 | マフラー・帽子のリボン |
| Wood | 0.25, 0.13, 0.06 | 0.8 | 腕・木の幹 |
| Leaf | 0.05, 0.25, 0.10 | 0.7 | 木の葉 |

## GUI で作ってみよう

### 0. 新しいシーンを用意する

1. **File → New → General**
2. 3D ビューポートで `A`（全選択）→ `X` → **Delete** で、立方体・カメラ・ライトを全部消す
3. ビューポート右上の丸ボタンで **Material Preview** にしておく（色が見える）

### 1. 雪玉を 3 つ積む

1. `Shift + A` → **Mesh → UV Sphere**
2. 左下の **Adjust Last Operation**（Add UV Sphere）パネルを開いて、**Radius** `1`、**Location Z** `0.9` を入力
3. `F2` で名前を `Body_Bottom` に
4. 同じように Body_Middle（Radius 0.7, Z 2.4）と Head（Radius 0.5, Z 3.45）を追加

> **Segments / Ring Count** を増やす（例: 64 / 32）と、球がよりなめらかになります。

### 2. なめらかにする

3 つの球をすべて選んで（クリック → Shift + クリック）、3D ビューポートで **右クリック → Shade Smooth**。
カクカクした面が、つるっとした見た目になります。

> 形そのものは変わっていません。「光の当たり方の計算」をなめらかにしているだけです。

このあと追加する **円すい・円柱** には、Shade Smooth ではなく **右クリック → Shade Auto Smooth** を使います。
側面はなめらかに、でも底や上面の「ふち」は角のまま残してくれます（Shade Smooth だと、ふちまで丸まって変な影が出る）。

### 3. 雪の色（マテリアル）を作って使い回す

1. Body_Bottom を選び、Material タブで **New** → 名前を `Snow` に、Base Color を少し青みがかった白に
2. Body_Middle を選び、Material タブの **New ボタンの左にある球のアイコン（Browse Material）** をクリック → `Snow` を選ぶ
3. Head も同様に

> 別の方法: 色を付けたいものを全部選び、**最後に色付き（Snow）のものを Shift + クリック** → `Ctrl + L` → **Link Materials**。

### 4. 顔を付ける

1. **目**: UV Sphere（Radius 0.06, Location -0.17, -0.45, 3.56）を追加して、`Coal` マテリアル（黒）を新しく作る
2. もう片方の目は **複製** で: `Shift + D` → `X` → `0.34` → `Enter`（X 方向に 0.34 動かした場所にコピー）
3. **鼻**: `Shift + A` → Mesh → **Cone**。パネルで Radius 1 `0.08`、Radius 2 `0`、Depth `0.45`、
   Location (0, -0.68, 3.43)、**Rotation X `90`**（上向きの円すいを倒して、正面を向かせる）。`Carrot` マテリアル（オレンジ）

> テンキー `1` で正面から見ると、位置を合わせやすいです。

### 5. ボタン・マフラー・腕・帽子

表の数値どおりに追加していきます。

- **ボタン**: 目と同じ要領。1 つ作って `Shift + D` → `Z` で上下に複製し、`G` → `Y` で表面に合わせる
- **マフラー**: Mesh → **Torus**（ドーナツ型）。パネルの Major Radius（輪の大きさ）と Minor Radius（太さ）を設定。球と同じく Shade Smooth
- **腕**: Mesh → **Cylinder**。細長くして、Rotation Y を 55°（反対の腕は -55°）
- **帽子**: 円柱を 3 つ（つば・本体・リボン）
- 円すい・円柱を追加したら、忘れずに **Shade Auto Smooth**

> 数値を間違えても大丈夫。`N` サイドバーの Item タブで、あとからいつでも Location / Rotation / Scale を直せます。
> ただし **Radius や Depth（形そのもの）は、追加直後のパネルでしか変えられない** ので、後から大きさを変えたいときは `S`（拡大縮小）を使います。

### 6. 全部まとめて動かせるようにする（親子関係）

1. `Shift + A` → **Empty → Plain Axes**（原点に置く）→ 名前を `Snowman` に
2. 雪だるまのパーツを全部選ぶ（アウトライナーで最初のパーツをクリック → 最後のパーツを Shift + クリックで範囲選択するとラク）
3. **最後に `Snowman`（Empty）を Ctrl + クリック**（アウトライナーでは Ctrl + クリックで追加選択）
4. 3D ビューポートにマウスを移して `Ctrl + P` → **Object**

これで `Snowman` を `G` で動かすと、雪だるま全体がいっしょに動きます。アウトライナーでも `Snowman` の下にパーツがぶら下がります。

### 7. 地面・木・ライト・空・カメラ

1. **地面**: Mesh → Plane（Size 300）に `Snow` マテリアル
2. **木**（おまけ）: Cone を 3 つ重ねて Leaf マテリアル、下に Cylinder の幹。作ったら親子にして `Shift + D` で何本か複製
3. **太陽**: `Shift + A` → **Light → Sun**。Light タブで Strength `3`、Color をほんのりオレンジに。`R` で向きを調整
4. **空**: World タブ → Surface → Color を水色に（Strength 0.8）
5. **カメラ**:
   1. `Shift + A` → **Camera**
   2. 視点操作で「いい感じの角度」に 3D ビューポートを動かす
   3. **View → Align View → Align Active Camera to View**（`Ctrl + Alt + テンキー0`）で、カメラが今の視点に移動
   4. テンキー `0` で確認しながら微調整

### 8. レンダリングして保存

1. Render タブ: Render Engine を **Cycles**、Sampling → Render の **Max Samples** を `128`、**Denoise** にチェック
2. Output タブ: Resolution を `1280 × 720`
3. `F12` → Image → Save As で `snowman.png`
4. `Ctrl + S` で `snowman.blend` として保存
5. （おまけ）**File → Export → glTF 2.0 (.glb/.gltf)** で `snowman.glb` に書き出すと、ブラウザやほかの 3D ソフトでも見られます
   （右側の設定で **Data → Mesh → Apply Modifiers** にチェックを入れておくと、Shade Auto Smooth の効果も書き出されます）

## スクリプトで同じことをする

```sh
blender -b --factory-startup -P lessons/02_snowman/snowman.py            # 本番品質（数分）
blender -b --factory-startup -P lessons/02_snowman/snowman.py -- --quick # お試し（数秒）
```

`snowman.png`・`snowman.blend`・`snowman.glb` の 3 つが書き出されます。

[`snowman.py`](snowman.py) の中身は上の手順と同じ順番になっています。

| 関数 | 中身 | GUI の手順 |
|------|------|-----------|
| `clear_scene()` | シーンを空にする | 0 |
| `make_material()` | 色を作る | 3 |
| `add_sphere()` / `add_cone()` / `add_cylinder()` / `add_torus()` | 図形を追加して、なめらか表示（球・トーラスは Shade Smooth、円すい・円柱は Shade Auto Smooth）・色・親を設定 | 1, 2, 4, 5, 6 |
| `build_snowman()` | 雪だるま本体（設計図の表の数値がそのまま入っている） | 1〜6 |
| `build_environment()` | 地面・木・足元の雪玉 | 7 |
| `build_lights_and_camera()` | 太陽・空・カメラ | 7 |
| `setup_render()` | レンダリング設定 | 8 |

スクリプトを Blender の画面（Scripting タブ）で実行すると、シーンが雪だるまに置き換わるので、
そのままマウスで回したり、パーツをいじったりして遊べます。

## 練習問題

1. マフラーの色を青や緑に変えてみよう（Scarf マテリアルの Base Color）
2. `Snowman`（Empty）を選んで `G` で動かしたり、`R` → `Z` で回したりしてみよう。パーツが全部ついてくる？
3. 右腕（Arm_R）を `R` で回して、手を振っているポーズにしてみよう
4. 雪玉をもう 1 段増やして、4 段の雪だるまにしてみよう
5. 木を選んで `Shift + D` で複製し、森を作ってみよう
6. `snowman.py` の数字を書き換えて実行し直してみよう（例: `Head` の半径を 0.6 に）

次のステップの案はトップの [README](../../README.md#次のステップ案) を見てください。
