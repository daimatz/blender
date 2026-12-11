# Blender で遊ぼう 〜ゼロからはじめる 3D 入門〜

Blender（ブレンダー）を **まったく触ったことがない人** が、手を動かしながら 3D を作れるようになるための
ステップバイステップのチュートリアルです。

![レッスン2で作る雪だるま](lessons/02_snowman/snowman.png)

↑ レッスン2で作る「最初の 3D モデル」。
ブラウザでぐるぐる回して見られる 3D プレビューは [`viewer/`](viewer/) にあります。

## このリポジトリの特徴

各レッスンは **「GUI での操作手順」** と **「同じことをする Python スクリプト」** がセットになっています。

- まずは README を見ながら **マウスとキーボードで** 作ってみる（これが本番）
- 迷ったら、同じフォルダのスクリプトを実行すれば **完成形がすぐ手に入る**
- スクリプトを読むと「GUI の操作が裏で何をしているか」が分かる

## レッスン一覧

| # | レッスン | 学ぶこと | できあがり |
|---|----------|----------|-----------|
| 00 | [準備と画面の見方](lessons/00_setup/README.md) | インストール、画面の名前、視点の動かし方、ショートカット、スクリプトの動かし方 | – |
| 01 | [はじめての立体（Hello Cube）](lessons/01_hello_cube/README.md) | 選択・移動・回転・拡大縮小、マテリアル（色）、ライト、レンダリング | ![](lessons/01_hello_cube/hello_cube.png) |
| 02 | [雪だるまを作る](lessons/02_snowman/README.md) | 図形の追加と組み合わせ、なめらか表示、親子関係、カメラの置き方、保存・書き出し | ![](lessons/02_snowman/snowman.png) |
| 03 | [赤ちゃん用ミルクの計量スプーンを作る（3D プリント）](lessons/03_milk_spoon/README.md) | mm 単位、容積から大きさを計算、編集モードの押し出し、Boolean（くっつける・くり抜く）、文字を彫る、体積チェック、STL 書き出し | ![](lessons/03_milk_spoon/milk_spoon.png) |

この先やってみたいこと（案）は [次のステップ](#次のステップ案) を参照。

## スクリプトの動かし方（ざっくり）

### Blender の画面で

1. 上部のタブから **Scripting** を開く
2. 中央のテキストエディタで **Open** → レッスンの `.py` ファイルを選ぶ
3. ▶ ボタン（**Run Script**）を押す

### コマンドラインで（画面なし）

```sh
# macOS の場合、blender コマンドは次の場所にあります
alias blender=/Applications/Blender.app/Contents/MacOS/Blender

# レッスン2を実行すると、画像(.png)・Blender ファイル(.blend)・3D ファイル(.glb)が書き出される
blender -b --factory-startup -P lessons/02_snowman/snowman.py

# レッスン3を実行すると、3D プリント用の .stl も書き出される
blender -b --factory-startup -P lessons/03_milk_spoon/milk_spoon.py

# 画質を落として速く試したいとき
blender -b --factory-startup -P lessons/02_snowman/snowman.py -- --quick
```

| オプション | 意味 |
|-----------|------|
| `-b` | 画面を出さずに（バックグラウンドで）動かす |
| `--factory-startup` | 自分の設定を読まず、インストール直後の状態で起動する |
| `-P ファイル` | Python スクリプトを実行する |
| `--` より後ろ | Blender ではなくスクリプトに渡す引数 |

## 3D プレビューをブラウザで見る

```sh
python3 -m http.server 8000
# → ブラウザで http://localhost:8000/viewer/ を開く
```

詳しくは [`viewer/README.md`](viewer/README.md)。

## 動作確認した環境

- Blender **5.3.1**（Linux, バックグラウンド実行。レンダリングは Cycles / CPU）
- 画面の説明は Blender 5.x の **英語 UI** を前提にしています（日本語 UI にする方法はレッスン00で説明）

## 次のステップ（案）

- **モディファイア**: Subdivision Surface で角を丸める、Array で並べる（Boolean はレッスン03で使いました）
- **編集モード**: 頂点・辺・面をいじって、図形を自由に変形する（押し出し `E` と一部の点の移動はレッスン03で使いました）
- **アニメーション**: キーフレームで雪だるまを動かす、ターンテーブル動画を作る
- **ジオメトリノード**: 木を森にばらまく
- **スカルプト**: 粘土のように形を盛る・削る

## 参考リンク

- [Blender 公式ダウンロード](https://www.blender.org/download/)
- [Blender 公式マニュアル（日本語）](https://docs.blender.org/manual/ja/latest/)
- [Blender Python API リファレンス](https://docs.blender.org/api/current/)
