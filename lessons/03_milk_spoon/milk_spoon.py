"""
レッスン3: 赤ちゃん用ミルクの計量スプーンを作る（3D プリント用）
================================================================

粉ミルクを量るスプーンを 4 本（20ml 用・40ml 用・60ml 用・80ml 用）作り、
3D プリンターで印刷できる STL / 3MF ファイルとして書き出すスクリプトです。

「20ml 用」は、粉ミルクの缶に付いてくるスプーンと同じ考え方で、
**すりきり 1 杯で、できあがり 20ml のミルクが作れる粉の量** を量るスプーンです。
（中に水が 20ml 入るスプーン、ではありません。詳しくは README.md）

このスクリプトでやっていることは、GUI での操作と 1 対 1 で対応しています
（対応表は同じフォルダの README.md を参照）。

実行方法
--------
(A) コマンドライン（画面なし）で実行して、画像・.blend・STL を書き出す:

    blender -b --factory-startup -P lessons/03_milk_spoon/milk_spoon.py

    お試しで速く（画質を落として）描きたいとき:

    blender -b --factory-startup -P lessons/03_milk_spoon/milk_spoon.py -- --quick

    手持ちの粉ミルクに合わせて大きさを補正したいとき（README の「補正のしかた」参照）:

    blender -b --factory-startup -P lessons/03_milk_spoon/milk_spoon.py -- --base-ml 6.3

    出力: lessons/03_milk_spoon/milk_spoon.png        （レンダリング画像）
          lessons/03_milk_spoon/milk_spoon.blend      （Blender のファイル）
          lessons/03_milk_spoon/milk_spoon_20ml.stl   （3D プリント用。40ml・60ml・80ml も同様）
          lessons/03_milk_spoon/milk_spoon_a1mini.3mf （4 本を A1 mini のプレートに並べたもの）

(B) Blender の画面で実行する:
    上部タブ「Scripting」→ テキストエディタで「Open」→ このファイルを開く →
    ▶（Run Script）ボタン。シーンがスプーン 4 本に置き換わります。
    （画面で実行したときは、画像やファイルの書き出しはしません）
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix


# ---------------------------------------------------------------------------
# 設定（ここの数字を変えると、スプーンの大きさや形が変わる）
# ---------------------------------------------------------------------------

# 作るスプーン: できあがりのミルクの量（ml）
MILK_ML = (20, 40, 60, 80)

# 「20ml 用」スプーンの中身の容積（ml）= 缶に付いてくるスプーンの容積の目安。
#   日本の粉ミルクの多くは「すりきり 1 杯 約 2.6g で、できあがり 20ml」。
#   粉ミルクは、ふんわり入れたとき 1ml あたり約 0.43g なので
#   2.6g ÷ 0.43g/ml ≒ 6.0ml。
#   手持ちの粉ミルクに合わせて補正するときは、ここ（または --base-ml）を変える。
BASE_ML = 6.0

# 中身（くぼみ）の形の比率。半径 r に対して:
#   上の円柱部分の高さ = CYLINDER_RATIO × r
#   底の平らな部分の半径 = FLOOR_RATIO × r
#   その間は 45 度の円すい台（ふちを下にして印刷するとき、サポートなしで印刷できる角度）
CYLINDER_RATIO = 1.0
FLOOR_RATIO = 0.4

WALL = 2.0          # かべの厚さ（mm）
FLOOR = 2.0         # 底の厚さ（mm）
HANDLE_LENGTH = 70  # 持ち手の長さ（カップの外側から、先の丸の中心まで。mm）
HANDLE_WIDTH = 12   # 持ち手の幅（mm）
HANDLE_THICK = 5    # 持ち手の厚さ（mm）。上の面はカップのふちと同じ高さ
HOLE_RADIUS = 2.5   # 持ち手の先の、ひっかけ用の穴の半径（mm）
LABEL_SIZE = 9      # 持ち手に彫る文字の大きさ（mm）。小さすぎると線が細くて印刷できない
LABEL_DEPTH = 0.6   # 文字を彫る深さ（mm）
SEGMENTS = 128      # 円をいくつの辺で近似するか（多いほどなめらか）

# 3D プリンターの造形できる広さ（mm）。Bambu Lab A1 mini は 180 × 180 × 180
PLATE_SIZE = 180
PLATE_GAP = 6       # プレートに並べるときの、スプーンどうしのすき間（mm）


def deg(d):
    """度 → ラジアン。Blender の Python では角度はラジアンで指定する"""
    return math.radians(d)


# ---------------------------------------------------------------------------
# 0. シーンを空っぽにして、長さの単位を mm にする
#    GUI: A → X → Delete
#         プロパティエディタの「Scene」タブ → Units
#           Unit Scale 0.001 / Length: Millimeters
#    これで「1」と入力すると 1mm になる。3D プリンターのソフトも mm で読む
# ---------------------------------------------------------------------------
def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                  bpy.data.lights, bpy.data.curves):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def setup_units(scene):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"


# ---------------------------------------------------------------------------
# 1. 容積から大きさを決める
#    くぼみ = 円柱（半径 r, 高さ h）＋ 円すい台（下の半径 rf, 上の半径 r, 高さ hc）
#      円柱の体積     = π r² h
#      円すい台の体積 = π hc (r² + r·rf + rf²) / 3
#    形の比率を決めておけば、体積は r³ に比例するので、r を逆算できる。
#    さらに Blender の円は「正 128 角形」なので、ほんの少し（0.04%）だけ
#    面積が小さい。その分も補正しておく。
# ---------------------------------------------------------------------------
def spoon_dimensions(cavity_ml):
    a, b = CYLINDER_RATIO, FLOOR_RATIO
    shape = math.pi * (a + (1 - b) * (1 + b + b * b) / 3)  # 体積 = shape × r³
    polygon = SEGMENTS / (2 * math.pi) * math.sin(2 * math.pi / SEGMENTS)
    volume_mm3 = cavity_ml * 1000  # 1ml = 1000mm³
    r = (volume_mm3 / (shape * polygon)) ** (1 / 3)

    d = {"cavity_ml": cavity_ml}
    d["r"] = r                             # くぼみの半径
    d["r_floor"] = b * r                   # くぼみの底（平らな部分）の半径
    d["cone_h"] = r - d["r_floor"]         # 45 度なので、高さ = 半径の差
    d["cyl_h"] = a * r                     # くぼみの円柱部分の高さ
    d["depth"] = d["cone_h"] + d["cyl_h"]  # くぼみの深さ
    d["z_floor"] = FLOOR                   # くぼみの底の高さ
    d["rim"] = FLOOR + d["depth"]          # ふち（いちばん上）の高さ
    d["R"] = r + WALL                      # 外側の半径
    # 外側の底の角も 45 度で面取りする。かべの厚さがどこでも WALL になるように
    d["R_foot"] = d["r_floor"] - FLOOR + WALL * math.sqrt(2)
    d["chamfer_h"] = d["R"] - d["R_foot"]
    d["handle_end"] = d["R"] + HANDLE_LENGTH  # 持ち手の先の丸の中心（X 座標）
    return d


# ---------------------------------------------------------------------------
# 2. 色（マテリアル）
# ---------------------------------------------------------------------------
def make_material(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = (*color, 1.0)
    return mat


# ---------------------------------------------------------------------------
# 3. 部品を追加する関数
#    GUI: Shift+A → Mesh → Cylinder / Cone、Shift+A → Text
#         追加直後の「Adjust Last Operation」パネルで半径・高さ・位置を入力
#    形の一部をのばすところだけ、編集モード（Tab）を使う
# ---------------------------------------------------------------------------
def new_collection(name, parent):
    coll = bpy.data.collections.new(name)
    parent.children.link(coll)
    return coll


def move_to(obj, coll, name):
    """GUI: M → コレクションを選ぶ。F2 で名前を付ける"""
    obj.name = name
    if obj.data is not None:
        obj.data.name = name
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def add_cylinder(coll, name, radius, z_bottom, z_top, x=0.0):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=SEGMENTS, radius=radius, depth=z_top - z_bottom,
        location=(x, 0, (z_bottom + z_top) / 2),
    )
    return move_to(bpy.context.active_object, coll, name)


def add_cup(coll, name, radius_bottom, radius_top, z_bottom, z_cone_top, z_top):
    """下が円すい台、上が円柱のカップ型（中身の詰まった形）を 1 つのメッシュで作る。

    GUI: Shift+A → Mesh → Cone（Radius 2 を 0 より大きくすると、先の切れた「円すい台」になる）
         → Tab（編集モード）→ 3（面選択）→ 上の面をクリック → E → 高さを入力 → Enter → Tab
    円柱と円すい台を別々に作って重ねるより、1 つのメッシュにした方が Boolean がきれいに効く
    """
    bpy.ops.mesh.primitive_cone_add(
        vertices=SEGMENTS, radius1=radius_bottom, radius2=radius_top,
        depth=z_cone_top - z_bottom, location=(0, 0, (z_bottom + z_cone_top) / 2),
    )
    obj = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    top = max(bm.faces, key=lambda f: f.calc_center_median().z)       # いちばん上の面
    new = bmesh.ops.extrude_face_region(bm, geom=[top])               # E（押し出し）
    verts = [v for v in new["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts, vec=(0, 0, z_top - z_cone_top))
    bmesh.ops.delete(bm, geom=[top], context="FACES")                 # 押し出し元の面は不要
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return move_to(obj, coll, name)


def add_handle(coll, name, x_start, x_end, width, z_bottom, z_top):
    """両端が丸い棒（持ち手）。

    GUI: 円柱を追加 → Tab → テンキー7（真上から見る）→ Alt+Z（透かして見る）→
         右半分の点をドラッグで囲んで選ぶ → G → X → のばす長さを入力 → Enter → Tab
    """
    obj = add_cylinder(coll, name, width / 2, z_bottom, z_top, x=x_start)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    right_half = [v for v in bm.verts if v.co.x > 1e-4]
    bmesh.ops.translate(bm, verts=right_half, vec=(x_end - x_start, 0, 0))
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def add_label(coll, name, text, x, z_top):
    # GUI: Shift+A → Text → Tab で編集モード → 文字を消して入力 → Tab
    bpy.ops.object.text_add(location=(x, 0, z_top))
    obj = bpy.context.active_object
    curve = obj.data
    curve.body = text
    curve.size = LABEL_SIZE
    curve.align_x = "CENTER"         # 文字の中心を位置に合わせる
    curve.align_y = "CENTER"
    curve.extrude = LABEL_DEPTH      # 厚み。上下に LABEL_DEPTH ずつ → 上半分は空中、下半分が彫られる
    curve.resolution_u = 6
    # GUI: Object → Convert → Mesh（Boolean は「メッシュ」しか相手にできない）
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    # 変換した直後は、表・裏・側面がバラバラの面になっている（同じ場所に点が 2 つずつある）。
    # 重なった点をくっつけて、すき間のない「閉じた形」にする
    # GUI: Tab（編集モード）→ A（全選択）→ M → By Distance → Tab
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bm.to_mesh(obj.data)
    bm.free()
    return move_to(obj, coll, name)


# ---------------------------------------------------------------------------
# 4. Boolean モディファイア（くっつける・くり抜く）
#    GUI: 本体を選ぶ → プロパティエディタの「Modifiers」タブ（スパナ）→
#         Add Modifier → Generate → Boolean
#         Union（くっつける）/ Difference（くり抜く）を選び、相手を指定する
#         相手が 1 つなら Operand Type: Object、いくつもあるなら Collection
# ---------------------------------------------------------------------------
def add_boolean(obj, name, operation, operand):
    mod = obj.modifiers.new(name, "BOOLEAN")
    mod.operation = operation
    if isinstance(operand, bpy.types.Collection):
        mod.operand_type = "COLLECTION"
        mod.collection = operand
    else:
        mod.operand_type = "OBJECT"
        mod.object = operand
    mod.solver = "EXACT"
    return mod


# ---------------------------------------------------------------------------
# 5. スプーン 1 本を組み立てる
#    Blender の座標: X=左右, Y=奥行き, Z=上下。単位は mm。
#    カップの底の中心が原点 (0, 0, 0)、持ち手は +X 方向にのびる。
# ---------------------------------------------------------------------------
def build_spoon(milk_ml, base_ml, material, root_coll):
    cavity_ml = base_ml * milk_ml / 20
    d = spoon_dimensions(cavity_ml)
    tag = f"{milk_ml}ml"

    coll = new_collection(f"Spoon_{tag}", root_coll)
    helpers = new_collection(f"Helpers_{tag}", coll)    # 型として使うだけの部品
    engrave = new_collection(f"Engrave_{tag}", helpers)  # 穴と文字（まとめてくり抜く）

    rim = d["rim"]
    end = d["handle_end"]

    # --- 本体: カップの外側。底の角は 45 度で面取り。これにモディファイアを付けていく ---
    body = add_cup(coll, f"Spoon_{tag}", d["R_foot"], d["R"], 0, d["chamfer_h"], rim)
    # 本体の原点（オレンジの点）を、カップの底の中心 (0, 0, 0) に移す。
    # あとで何本か並べるとき、この点を中心に回したり動かしたりできる
    # GUI: 3D カーソルが原点にある状態で Object → Set Origin → Origin to 3D Cursor
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # --- 持ち手: 上の面をカップのふちとそろえる（ふちを下にして印刷するとき、どちらも台に付く）---
    # カップの中心から始めて、くぼみの中にはみ出した部分は、あとでくぼみといっしょにくり抜かれる
    handle = add_handle(helpers, f"Handle_{tag}", 0, end, HANDLE_WIDTH, rim - HANDLE_THICK, rim)

    # --- 粉が入るくぼみ（Cavity）---
    # ふちより 1mm 上まではみ出させる（ぴったりだと、ふちに薄い膜が残ることがある）
    z_cone_top = d["z_floor"] + d["cone_h"]
    cavity = add_cup(helpers, f"Cavity_{tag}", d["r_floor"], d["r"], d["z_floor"], z_cone_top, rim + 1)

    # --- ひっかけ穴と文字（Engrave）---
    add_cylinder(engrave, f"Hole_{tag}", HOLE_RADIUS, rim - HANDLE_THICK - 1, rim + 1, x=end)
    label_x = (d["R"] + end - HANDLE_WIDTH / 2) / 2
    add_label(engrave, f"Label_{tag}", tag, label_x, rim)

    # --- Boolean: くっつける → くぼみをくり抜く → 穴と文字をくり抜く（上から順に効く）---
    add_boolean(body, "Union_Handle", "UNION", handle)
    add_boolean(body, "Cut_Cavity", "DIFFERENCE", cavity)
    add_boolean(body, "Cut_Engrave", "DIFFERENCE", engrave)

    # 部品は「型」として使うだけなので、画面にもレンダリングにも出さない
    # GUI: アウトライナーで Helpers コレクションの目のアイコンとカメラのアイコンをオフ
    helpers.hide_viewport = True
    helpers.hide_render = True
    # 部品を本体の「子」にしておくと、本体を動かしても穴の位置がずれない
    for obj in helpers.all_objects:
        obj.parent = body
        obj.matrix_parent_inverse = body.matrix_world.inverted()

    # なめらか表示（GUI: 右クリック → Shade Auto Smooth）
    bpy.context.view_layer.objects.active = body
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    body.select_set(True)
    bpy.ops.object.shade_auto_smooth(angle=deg(30))
    body.data.materials.append(material)

    d["milk_ml"] = milk_ml
    d["obj"] = body
    return d


# ---------------------------------------------------------------------------
# 6. 体積を測って、ねらいどおりか確かめる
#    GUI: 拡張機能「3D Print Toolbox」→ サイドバー（N）の 3D-Print タブ →
#         Statistics → Volume。Cut_Cavity モディファイアのオン・オフで体積の差を見る
# ---------------------------------------------------------------------------
def evaluated_volume_mm3(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_object(obj, depsgraph)  # モディファイアをかけた後の形
    volume = bm.calc_volume(signed=False)
    bad_edges = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return volume, bad_edges


def measure_cavity(spoon):
    """くぼみの容積 = 「くり抜く前の体積」-「くり抜いた後の体積」"""
    obj = spoon["obj"]
    cut_cavity = obj.modifiers["Cut_Cavity"]
    cut_engrave = obj.modifiers["Cut_Engrave"]

    cut_engrave.show_viewport = False
    cut_cavity.show_viewport = False
    before, _ = evaluated_volume_mm3(obj)
    cut_cavity.show_viewport = True
    after, _ = evaluated_volume_mm3(obj)
    cut_engrave.show_viewport = True
    final, bad_edges = evaluated_volume_mm3(obj)

    spoon["measured_ml"] = (before - after) / 1000
    spoon["plastic_ml"] = final / 1000
    spoon["bad_edges"] = bad_edges  # 0 なら「穴のあいていない、閉じた形」= 印刷できる


def report(spoons, base_ml):
    print()
    print(f"20ml 用スプーンの容積 BASE_ML = {base_ml:.2f} ml")
    print("| スプーン | ねらいの容積 | 測った容積 | 内径 | 深さ | 全長 | 樹脂の体積 | 閉じた形? |")
    print("|---|---|---|---|---|---|---|---|")
    for s in spoons:
        print(f"| {s['milk_ml']}ml 用 | {s['cavity_ml']:.2f} ml | {s['measured_ml']:.2f} ml "
              f"| {2 * s['r']:.1f} mm | {s['depth']:.1f} mm "
              f"| {s['R'] + s['handle_end'] + HANDLE_WIDTH / 2:.0f} mm "
              f"| {s['plastic_ml']:.1f} cm³ | {'OK' if s['bad_edges'] == 0 else 'NG'} |")
    print()
    # GUI で同じものを作るときに、パネルに入力する数値（単位は mm）
    print("| スプーン | 本体 Cone (Radius 1 / Radius 2 / Depth) → 上の面を E | "
          "くぼみ Cone (Radius 1 / Radius 2 / Depth / Z) → 上の面を E | 持ち手 Z / G X | ふち Z |")
    print("|---|---|---|---|---|")
    for s in spoons:
        z_cone_top = s["z_floor"] + s["cone_h"]
        print(f"| {s['milk_ml']}ml 用 "
              f"| {s['R_foot']:.2f} / {s['R']:.2f} / {s['chamfer_h']:.2f} → {s['rim'] - s['chamfer_h']:.2f} "
              f"| {s['r_floor']:.2f} / {s['r']:.2f} / {s['cone_h']:.2f} / {(s['z_floor'] + z_cone_top) / 2:.2f}"
              f" → {s['rim'] + 1 - z_cone_top:.2f} "
              f"| {s['rim'] - HANDLE_THICK / 2:.2f} / {s['handle_end']:.2f} | {s['rim']:.2f} |")
    print()


# ---------------------------------------------------------------------------
# 7. 3D プリント用に書き出す（STL と 3MF）
#    GUI: スプーンを選ぶ → File → Export → STL (.stl)
#         右側で「Selection Only」と「Apply Modifiers」にチェック
#    ここでは「ふちを下にした向き」（印刷する向き）にひっくり返してから書き出す
# ---------------------------------------------------------------------------
def print_mesh(spoon):
    """モディファイアをかけた後の形を、印刷する向き（ふちが下、Z=0）にしたメッシュ"""
    obj = spoon["obj"]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
    mesh.transform(obj.matrix_world)
    # X 軸まわりに 180 度まわして上下を逆に → ふちが Z=0 にくるように下ろす
    mesh.transform(Matrix.Translation((0, 0, spoon["rim"])) @ Matrix.Rotation(deg(180), 4, "X"))
    return mesh


def export_stl(spoon, path):
    mesh = print_mesh(spoon)
    tmp = bpy.data.objects.new("Print", mesh)
    bpy.context.scene.collection.objects.link(tmp)

    for o in bpy.context.selected_objects:
        o.select_set(False)
    tmp.select_set(True)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, apply_modifiers=False)

    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def plate_layout(spoons):
    """全部のスプーンを 1 枚のプレートに並べる位置を決める。

    カップ（太い）と持ち手（細い）が隣り合うように、1 本おきに 180 度まわして、
    互い違いに並べる。返り値は (Z 回転の角度, X, Y) のリスト。プレートの左手前が (0, 0)。
    """
    def half_width(s, x):
        """真上から見たときの、X の位置でのスプーンの幅の半分（なければ 0）"""
        w = 0.0
        if abs(x) <= s["R"]:
            w = max(w, math.sqrt(s["R"] ** 2 - x ** 2))           # カップ
        if 0 <= x <= s["handle_end"]:
            w = max(w, HANDLE_WIDTH / 2)                           # 持ち手
        dx = x - s["handle_end"]
        if abs(dx) <= HANDLE_WIDTH / 2:
            w = max(w, math.sqrt((HANDLE_WIDTH / 2) ** 2 - dx ** 2))  # 持ち手の先の丸
        return w

    placed = []
    for i, s in enumerate(spoons):
        flip = i % 2 == 1                                      # 1 本おきに 180 度まわす
        center = (s["handle_end"] + HANDLE_WIDTH / 2 - s["R"]) / 2  # 左右のまん中
        placed.append((flip, center, s))

    def profile(p, x):
        flip, center, s = p
        local_x = center - x if flip else center + x           # 並べた後の X → スプーンの X
        return half_width(s, local_x)

    xs = [k * 0.25 for k in range(-PLATE_SIZE * 2, PLATE_SIZE * 2 + 1)]
    ys = [0.0]
    for a, b in zip(placed, placed[1:]):
        need = max(profile(a, x) + profile(b, x) for x in xs) + PLATE_GAP
        ys.append(ys[-1] + need)

    widest = [max(profile(p, x) for x in xs) for p in placed]
    y_min = ys[0] - widest[0]
    y_max = ys[-1] + widest[-1]
    shift = PLATE_SIZE / 2 - (y_min + y_max) / 2              # 全体をプレートのまん中へ
    length = max(s["R"] + s["handle_end"] + HANDLE_WIDTH / 2 for s in spoons)
    if y_max - y_min > PLATE_SIZE - 10 or length > PLATE_SIZE - 10:
        print(f"注意: {PLATE_SIZE}mm のプレートに入りきりません（幅 {y_max - y_min:.0f}mm、長さ {length:.0f}mm）")

    return [(180 if flip else 0, PLATE_SIZE / 2, y + shift)
            for (flip, _, _), y in zip(placed, ys)]


def export_3mf(spoons, path):
    """1 枚のプレートに並べた状態で 3MF に書き出す。

    3MF は 3D プリント用の新しいファイル形式で、中身は「XML を ZIP でまとめたもの」。
    Blender には 3MF の書き出しが入っていないので、ここで直接書く。
    Bambu Studio などのスライサーで開くと、並べた状態のまま読み込まれる。
    """
    import zipfile
    from xml.sax.saxutils import escape

    objects, items = [], []
    for k, (s, (angle, x, y)) in enumerate(zip(spoons, plate_layout(spoons)), start=1):
        mesh = print_mesh(s)
        # 左右のまん中を原点にして、必要なら Z 軸まわりに 180 度まわす
        center = (s["handle_end"] + HANDLE_WIDTH / 2 - s["R"]) / 2
        mesh.transform(Matrix.Rotation(deg(angle), 4, "Z") @ Matrix.Translation((-center, 0, 0)))
        mesh.calc_loop_triangles()
        verts = "".join(f'<vertex x="{v.co.x:.4f}" y="{v.co.y:.4f}" z="{v.co.z:.4f}"/>'
                        for v in mesh.vertices)
        tris = "".join(f'<triangle v1="{t.vertices[0]}" v2="{t.vertices[1]}" v3="{t.vertices[2]}"/>'
                       for t in mesh.loop_triangles)
        name = escape(f"milk_spoon_{s['milk_ml']}ml")
        objects.append(f'<object id="{k}" name="{name}" type="model"><mesh>'
                       f'<vertices>{verts}</vertices><triangles>{tris}</triangles></mesh></object>')
        items.append(f'<item objectid="{k}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0"/>')
        bpy.data.meshes.remove(mesh)

    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             '<metadata name="Title">Milk spoons</metadata>\n'
             '<metadata name="Application">Blender milk_spoon.py</metadata>\n'
             f'<resources>\n{chr(10).join(objects)}\n</resources>\n'
             f'<build>\n{chr(10).join(items)}\n</build>\n</model>\n')
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>\n')
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>\n')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


# ---------------------------------------------------------------------------
# 8. 写真を撮るための舞台（床・ライト・カメラ）
# ---------------------------------------------------------------------------
def arrange_for_photo(spoons):
    # 少しずらして並べる（部品は本体の子なので、いっしょに動く）
    for i, s in enumerate(spoons):
        s["obj"].location = (-30 - 8 * i, -66 + 46 * i, 0)   # 奥にいくほど少し左へ
        s["obj"].rotation_euler = (0, 0, deg(8))             # Z 軸まわりに 8 度


def build_stage(scene):
    floor_mat = make_material("Table", (0.80, 0.74, 0.66), roughness=0.6)
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = floor.data.name = "Table"
    floor.data.materials.append(floor_mat)

    # 太陽光は距離に関係なく同じ明るさなので、mm 単位の小さなシーンでも扱いやすい
    bpy.ops.object.light_add(type="SUN", rotation=(deg(35), deg(-20), deg(-25)))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = 3.0
    sun.data.angle = deg(15)  # 影をやわらかく

    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.85, 0.88, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.6

    bpy.ops.object.camera_add(location=(2, -262, 330))
    cam = bpy.context.active_object
    cam.name = "Camera"
    cam.data.lens = 50
    cam.data.clip_start = 1
    cam.data.clip_end = 10000  # mm 単位なので、見える距離の上限を広げておく
    target = bpy.data.objects.new("Camera_Target", None)
    scene.collection.objects.link(target)
    target.location = (2, -2, 5)
    track = cam.constraints.new("TRACK_TO")  # GUI: Object Constraints → Track To
    track.target = target
    scene.camera = cam


def setup_render(scene, samples=128):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    # 色の仕上げ（GUI: Render タブ → Color Management → Look）。少しコントラストを上げる
    scene.view_settings.look = "AgX - Medium High Contrast"


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "--quick" in args
    base_ml = float(args[args.index("--base-ml") + 1]) if "--base-ml" in args else BASE_ML

    clear_scene()
    scene = bpy.context.scene
    setup_units(scene)

    colors = {
        20: make_material("Pink", (0.95, 0.55, 0.60), roughness=0.35),
        40: make_material("Mint", (0.45, 0.82, 0.66), roughness=0.35),
        60: make_material("Lemon", (0.97, 0.80, 0.38), roughness=0.35),
        80: make_material("Sky",  (0.45, 0.66, 0.95), roughness=0.35),
    }
    root = new_collection("Spoons", scene.collection)
    spoons = [build_spoon(ml, base_ml, colors.get(ml, colors[20]), root) for ml in MILK_ML]

    for s in spoons:
        measure_cavity(s)
    report(spoons, base_ml)

    here = os.path.dirname(os.path.abspath(__file__))
    if bpy.app.background:
        for s in spoons:
            export_stl(s, os.path.join(here, f"milk_spoon_{s['milk_ml']}ml.stl"))
        # 全部を A1 mini（180 × 180mm）のプレート 1 枚に並べたもの
        export_3mf(spoons, os.path.join(here, "milk_spoon_a1mini.3mf"))

    arrange_for_photo(spoons)
    build_stage(scene)
    setup_render(scene, samples=16 if quick else 128)
    if quick:
        scene.render.resolution_percentage = 50

    if bpy.app.background:
        scene.render.filepath = os.path.join(here, "milk_spoon.png")
        bpy.ops.render.render(write_still=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, "milk_spoon.blend"), compress=True)
        print("できあがり:", here)


main()
