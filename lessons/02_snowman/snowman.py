"""
レッスン2: 雪だるまを作る
==========================

球・円すい・円柱・トーラスといった「プリミティブ（基本図形）」を
組み合わせて、雪だるまを1体作るスクリプトです。

このスクリプトでやっていることは、GUI でマウスとキーボードを使ってやる操作と
1対1で対応しています（対応表は同じフォルダの README.md を参照）。

実行方法
--------
(A) コマンドライン（画面なし）で実行して、画像と .blend ファイルを書き出す:

    blender -b --factory-startup -P lessons/02_snowman/snowman.py

    お試しで速く（画質を落として）描きたいときは、最後に -- --quick を付ける:

    blender -b --factory-startup -P lessons/02_snowman/snowman.py -- --quick

    -b                 … 画面を出さずに（バックグラウンドで）動かす
    --factory-startup  … 自分の設定を読み込まず、まっさらな初期状態で起動する
    -P ファイル名      … Python スクリプトを実行する

    出力: lessons/02_snowman/snowman.png   （レンダリング画像）
          lessons/02_snowman/snowman.blend （Blender のファイル）
          lessons/02_snowman/snowman.glb   （ブラウザ等で見られる 3D ファイル）

(B) Blender の画面で実行する:
    上部タブ「Scripting」→ テキストエディタで「Open」→ このファイルを開く →
    ▶（Run Script）ボタン。シーンが雪だるまに置き換わります。
    （画面で実行したときは、画像やファイルの書き出しはしません）
"""

import math
import os
import sys

import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# 0. シーンを空っぽにする
#    GUI: 3D ビューポートで A（全選択）→ X → Delete
# ---------------------------------------------------------------------------
def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    # 前回実行したときのマテリアルやメッシュの残りも掃除しておく
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


# ---------------------------------------------------------------------------
# 1. 色（マテリアル）を作る関数
#    GUI: プロパティエディタの「マテリアル」タブ → New → Base Color を変更
# ---------------------------------------------------------------------------
def make_material(name, color, roughness=0.5, subsurface=0.0):
    """color は (R, G, B) を 0.0〜1.0 で指定"""
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if subsurface > 0:
        # 光が少しだけ内部に入り込む効果。雪やロウソクのような柔らかい質感になる
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Radius"].default_value = (0.6, 0.7, 1.0)
        bsdf.inputs["Subsurface Scale"].default_value = 0.1
    mat.diffuse_color = (*color, 1.0)  # ソリッド表示のときの色もそろえる
    return mat


# ---------------------------------------------------------------------------
# 2. 形を追加する関数たち
#    GUI: 3D ビューポートで Shift+A → Mesh → UV Sphere / Cone / Cylinder / Torus
#         追加直後に左下に出る「Adjust Last Operation」パネルで半径などを調整
# ---------------------------------------------------------------------------
def finish(obj, name, material, parent, smooth="smooth"):
    obj.name = name
    obj.data.name = name  # 形のデータ（メッシュ）にも同じ名前を付けておく
    if smooth == "smooth":
        # GUI: 右クリック → Shade Smooth（表面をなめらかに見せる）
        bpy.ops.object.shade_smooth()
    elif smooth == "auto":
        # GUI: 右クリック → Shade Auto Smooth
        # なめらかにしつつ、30度より鋭い角（円柱のふちなど）はカクッと残す
        bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    obj.data.materials.append(material)
    # GUI: 子にしたいものを選ぶ → 最後に親を Shift+クリック → Ctrl+P → Object
    obj.parent = parent
    return obj


def add_sphere(name, radius, location, material, parent, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, location=location, segments=64, ring_count=32
    )
    obj = bpy.context.active_object
    obj.scale = scale
    return finish(obj, name, material, parent)


def add_cone(name, radius, depth, location, rotation, material, parent):
    bpy.ops.mesh.primitive_cone_add(
        radius1=radius, radius2=0, depth=depth, vertices=48,
        location=location, rotation=rotation,
    )
    return finish(bpy.context.active_object, name, material, parent, smooth="auto")


def add_cylinder(name, radius, depth, location, material, parent, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth, vertices=64, location=location, rotation=rotation
    )
    return finish(bpy.context.active_object, name, material, parent, smooth="auto")


def add_torus(name, major_radius, minor_radius, location, material, parent):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius, minor_radius=minor_radius,
        major_segments=64, minor_segments=24, location=location,
    )
    return finish(bpy.context.active_object, name, material, parent)


def deg(d):
    """度 → ラジアン。Blender の Python では角度はラジアンで指定する"""
    return math.radians(d)


# ---------------------------------------------------------------------------
# 3. 雪だるま本体
#    Blender の座標: X=左右, Y=奥行き（-Y が手前＝正面）, Z=上下
#    単位はメートル。この雪だるまは高さ約 4.4m の大きな雪だるまです。
# ---------------------------------------------------------------------------
def build_snowman(mats):
    # 全パーツをまとめる「親」。これを動かすと雪だるま全体が動く
    # GUI: Shift+A → Empty → Plain Axes
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    root = bpy.context.active_object
    root.name = "Snowman"

    # --- 雪玉 3 段（下が大きく、上ほど小さい。少しずつめり込ませる）---
    add_sphere("Body_Bottom", 1.00, (0, 0, 0.90), mats["snow"], root)
    add_sphere("Body_Middle", 0.70, (0, 0, 2.40), mats["snow"], root)
    add_sphere("Head",        0.50, (0, 0, 3.45), mats["snow"], root)

    # --- 目（小さな黒い球を 2 つ）---
    for side in (-1, 1):  # -1 が左、+1 が右
        add_sphere(f"Eye_{'L' if side < 0 else 'R'}", 0.06,
                   (0.17 * side, -0.45, 3.56), mats["coal"], root)

    # --- 鼻（にんじん）: 円すいを 90 度倒して正面（-Y 方向）に向ける ---
    add_cone("Nose", radius=0.08, depth=0.45,
             location=(0, -0.68, 3.43), rotation=(deg(90), 0, 0),
             material=mats["carrot"], parent=root)

    # --- ボタン（真ん中の雪玉の正面に 3 つ）---
    for i, (z, y) in enumerate([(2.70, -0.63), (2.40, -0.70), (2.10, -0.63)]):
        add_sphere(f"Button_{i + 1}", 0.07, (0, y, z), mats["coal"], root)

    # --- マフラー（ドーナツ型 = トーラス）---
    add_torus("Scarf", major_radius=0.40, minor_radius=0.10,
              location=(0, 0, 3.02), material=mats["scarf"], parent=root)
    # 垂れている部分（平たくした円柱）
    add_cylinder("Scarf_Tail", radius=0.10, depth=0.55,
                 location=(0.22, -0.62, 2.75), rotation=(deg(-24), deg(-6), 0),
                 material=mats["scarf"], parent=root).scale = (1.0, 0.35, 1.0)

    # --- 腕（細い円柱を斜めに傾ける）---
    for side in (-1, 1):
        add_cylinder(f"Arm_{'L' if side < 0 else 'R'}", radius=0.035, depth=1.3,
                     location=(1.15 * side, 0, 2.80), rotation=(0, deg(55 * side), 0),
                     material=mats["wood"], parent=root)

    # --- 帽子（つば＋本体＋赤いリボン）---
    hat = add_cylinder("Hat_Brim", radius=0.55, depth=0.05,
                       location=(0, 0, 3.86), material=mats["coal"], parent=root)
    add_cylinder("Hat_Crown", radius=0.34, depth=0.50,
                 location=(0, 0, 4.12), material=mats["coal"], parent=root)
    add_cylinder("Hat_Band", radius=0.345, depth=0.09,
                 location=(0, 0, 3.93), material=mats["scarf"], parent=root)
    return root


# ---------------------------------------------------------------------------
# 4. まわりの景色（雪の地面と、円すいを重ねた木）
# ---------------------------------------------------------------------------
def build_environment(mats):
    # 地面: Shift+A → Mesh → Plane
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Ground"
    ground.data.name = "Ground"
    ground.data.materials.append(mats["snow"])

    # もみの木: 円すいを 3 つ重ねて、下に幹（円柱）
    def add_tree(name, x, y, s):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x, y, 0))
        tree = bpy.context.active_object
        tree.name = name
        tree.scale = (s, s, s)
        add_cylinder(f"{name}_Trunk", 0.25, 1.0, (0, 0, 0.5), mats["wood"], tree)
        for i, (r, z) in enumerate([(1.6, 1.8), (1.25, 2.9), (0.85, 3.9)]):
            add_cone(f"{name}_Leaves_{i + 1}", radius=r, depth=1.8,
                     location=(0, 0, z), rotation=(0, 0, 0),
                     material=mats["leaf"], parent=tree)

    add_tree("Tree_1", -4.5, 6.0, 1.3)
    add_tree("Tree_2", 4.0, 9.0, 1.6)
    add_tree("Tree_3", 9.0, 3.0, 1.1)
    add_tree("Tree_4", -7.7, 2.6, 1.4)
    add_tree("Tree_5", -1.0, 22.0, 2.0)

    # 足元のころころ雪玉
    for i, (x, y, r) in enumerate([(1.8, -1.2, 0.30), (2.3, -0.6, 0.20), (-1.9, -0.8, 0.25)]):
        add_sphere(f"Snowball_{i + 1}", r, (x, y, r * 0.8), mats["snow"], None)


# ---------------------------------------------------------------------------
# 5. ライト・空・カメラ
# ---------------------------------------------------------------------------
def build_lights_and_camera(target):
    scene = bpy.context.scene

    # 太陽光: Shift+A → Light → Sun
    bpy.ops.object.light_add(type="SUN", rotation=(deg(50), deg(10), deg(-35)))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = 3.0
    sun.data.angle = deg(8)                      # 影のふち のぼやけ具合
    sun.data.color = (1.0, 0.95, 0.85)           # ほんのり暖かい色

    # 空の色: プロパティエディタの「World」タブ → Surface → Color
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.30, 0.52, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 0.8

    # カメラ: Shift+A → Camera。視点を決めたら Ctrl+Alt+テンキー0 で
    #         「今見ている視点にカメラを合わせる」こともできる
    bpy.ops.object.camera_add(location=(7.2, -10.8, 3.3))
    cam = bpy.context.active_object
    cam.name = "Camera"
    cam.data.lens = 42  # 焦点距離(mm)。大きいほど望遠
    # target の方向を向かせる（GUI ではカメラを回転させて調整する部分）
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


# ---------------------------------------------------------------------------
# 6. レンダリング設定
#    GUI: プロパティエディタの「Render」タブ / 「Output」タブ
# ---------------------------------------------------------------------------
def setup_render(scene, samples=128):
    scene.render.engine = "CYCLES"      # 光を物理的に計算するきれいなレンダラー
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples      # 多いほどきれい・遅い
    scene.cycles.use_denoising = True   # ザラザラ（ノイズ）を自動で消す
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


def main():
    clear_scene()

    mats = {
        "snow":   make_material("Snow",   (0.92, 0.95, 1.00), roughness=0.6, subsurface=0.15),
        "coal":   make_material("Coal",   (0.02, 0.02, 0.02), roughness=0.4),
        "carrot": make_material("Carrot", (0.95, 0.35, 0.05), roughness=0.5),
        "scarf":  make_material("Scarf",  (0.75, 0.05, 0.06), roughness=0.8),
        "wood":   make_material("Wood",   (0.25, 0.13, 0.06), roughness=0.8),
        "leaf":   make_material("Leaf",   (0.05, 0.25, 0.10), roughness=0.7),
    }

    build_snowman(mats)
    build_environment(mats)
    build_lights_and_camera(target=(0, 0, 2.0))

    # "--" より後ろの引数はスクリプト用（Blender 本体は読まない）
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "--quick" in args

    scene = bpy.context.scene
    setup_render(scene, samples=16 if quick else 128)
    if quick:
        scene.render.resolution_percentage = 50

    # 画面なし（-b）で実行したときだけ、画像とファイルを書き出す
    if bpy.app.background:
        here = os.path.dirname(os.path.abspath(__file__))

        # レンダリング（GUI: F12 → 出てきたウィンドウで Image → Save As）
        scene.render.filepath = os.path.join(here, "snowman.png")
        bpy.ops.render.render(write_still=True)

        # ブラウザで見られる glTF (.glb) 形式で書き出す（GUI: File → Export → glTF 2.0）
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(here, "snowman.glb"),
            export_format="GLB",
            export_apply=True,  # Shade Auto Smooth（モディファイア）を反映した形で書き出す
            use_selection=False,
            export_cameras=False,
            export_lights=False,
        )

        # .blend ファイルとして保存（GUI: File → Save As / Ctrl+Shift+S）
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, "snowman.blend"), compress=True)
        print("できあがり:", here)


main()
