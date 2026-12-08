# 3D プレビュー（ブラウザで見る）

レッスン02で作った雪だるま（[`snowman.glb`](../lessons/02_snowman/snowman.glb)）を、ブラウザでぐるぐる回して見るためのページです。
[three.js](https://threejs.org/) で表示しています。

## 開き方

`index.html` をダブルクリックで開くと、ブラウザの制限でモデルを読み込めません。
リポジトリのトップで簡単な Web サーバーを起動してから開いてください。

```sh
python3 -m http.server 8000
# → ブラウザで http://localhost:8000/viewer/ を開く
```

## できること

| 操作 | 内容 |
|------|------|
| ドラッグ / 右ドラッグ / ホイール | 回転 / 平行移動 / ズーム（Blender の視点操作と同じ感覚） |
| パーツをクリック | そのパーツの名前と、Blender でどう作ったか（`Shift + A` で何を追加して、半径や位置をいくつにしたか）を表示 |
| 視点ボタン | カメラ（レンダリングと同じ構図）/ 正面 / 横 / 上 |
| ワイヤーフレーム | ポリゴンの骨組みを表示（Blender の Wireframe 表示と同じ） |
| 分解して見る | パーツをばらばらに離して、どの図形を組み合わせているかを見る |

## モデルを更新したら

`snowman.py` を実行すると `snowman.glb` も書き出されるので、ページを再読み込みするだけで反映されます。

```sh
blender -b --factory-startup -P lessons/02_snowman/snowman.py -- --quick
```

GUI で作り直した場合は、**File → Export → glTF 2.0 (.glb/.gltf)** で `lessons/02_snowman/snowman.glb` に上書きしてください
（右側の設定で **Data → Mesh → Apply Modifiers** にチェックを入れると、Shade Auto Smooth の効果も書き出されます）。
