"""
レッスン1: はじめての立体（Hello Cube）
========================================

Blender を起動すると最初からある「立方体・カメラ・ライト」の 3 つを使って、
  1. 立方体を動かす・回す・大きさを変える
  2. 床を置く
  3. 色（マテリアル）を付ける
  4. レンダリング（写真を撮る）する
までをやるスクリプトです。GUI での同じ操作は README.md に書いてあります。

実行方法
--------
    blender -b --factory-startup -P lessons/01_hello_cube/hello_cube.py

    出力: lessons/01_hello_cube/hello_cube.png
"""

import math
import os

import bpy

# ---------------------------------------------------------------------------
# 1. 起動時からある立方体を取り出す
#    GUI: 3D ビューポートで立方体を左クリック（オレンジの枠が付けば選択中）
# ---------------------------------------------------------------------------
cube = bpy.data.objects.get("Cube")
if cube is None:
    # 立方体を消してしまっていたら作り直す（GUI: Shift+A → Mesh → Cube）
    bpy.ops.mesh.primitive_cube_add(size=2)
    cube = bpy.context.active_object

# ---------------------------------------------------------------------------
# 2. 動かす (G)・回す (R)・大きさを変える (S)
#    GUI: N キーで出るサイドバーの「Item」タブに数字を直接入れてもよい
# ---------------------------------------------------------------------------
cube.location = (0, 0, 1)                         # 1m 持ち上げて床の上に乗せる (G → Z → 1)
cube.rotation_euler = (0, 0, math.radians(30))    # Z 軸まわりに 30 度回す   (R → Z → 30)
cube.scale = (1, 1, 1)                            # 大きさはそのまま         (S → 1)

# ---------------------------------------------------------------------------
# 3. 床を置く
#    GUI: Shift+A → Mesh → Plane → 左下のパネルで Size を 20 に
# ---------------------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
floor = bpy.context.active_object
floor.name = "Floor"


# ---------------------------------------------------------------------------
# 4. 色（マテリアル）を付ける
#    GUI: オブジェクトを選ぶ → プロパティエディタの「Material」タブ（赤い球のアイコン）
#         → New → Base Color をクリックして色を選ぶ
# ---------------------------------------------------------------------------
def make_material(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)   # (R, G, B, A) を 0〜1 で
    bsdf.inputs["Roughness"].default_value = roughness         # 0=ツルツル, 1=ザラザラ
    return mat


cube.data.materials.clear()
cube.data.materials.append(make_material("Red", (0.80, 0.05, 0.05), roughness=0.3))
floor.data.materials.append(make_material("Floor", (0.50, 0.50, 0.50), roughness=0.8))

# ---------------------------------------------------------------------------
# 5. ライトを「太陽光」に変えて、背景を少し明るくする
#    GUI: ライトを選ぶ → プロパティエディタの「Light」タブ（電球アイコン）→ Sun
# ---------------------------------------------------------------------------
light = bpy.data.objects["Light"]
light.data.type = "SUN"
light.data.energy = 3.0
# 太陽光は「位置」は関係なく「向き」だけが効く。左手前の上から照らす向きにする
light.rotation_euler = (math.radians(45), 0, math.radians(-30))

world = bpy.context.scene.world
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.45, 0.6, 1.0)

# ---------------------------------------------------------------------------
# 6. カメラも 1m 持ち上げる（立方体を持ち上げたぶん、カメラも上げて構図を合わせる）
#    GUI: カメラをクリック → G → Z → 1 → Enter。テンキー 0 でカメラから見た構図を確認
# ---------------------------------------------------------------------------
camera = bpy.data.objects["Camera"]
camera.location.z += 1

# ---------------------------------------------------------------------------
# 7. レンダリング（カメラで写真を撮る）
#    GUI: F12 キー。出てきたウィンドウの Image → Save As で PNG 保存
# ---------------------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 960
scene.render.resolution_y = 540

if bpy.app.background:
    here = os.path.dirname(os.path.abspath(__file__))
    scene.render.filepath = os.path.join(here, "hello_cube.png")
    bpy.ops.render.render(write_still=True)
    print("できあがり:", scene.render.filepath)
