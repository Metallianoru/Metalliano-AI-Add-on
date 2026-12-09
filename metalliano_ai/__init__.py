# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Metalliano
# This file is part of Metalliano AI Add-on.
# It is distributed under the GNU GPL v3.0 or later.

bl_info = {
    "name": "Metalliano AI",
    "author": "Metalliano",
    "version": (0, 7, 0),
    "blender": (3, 6, 0),
    "location": "Separate Blender window > View3D Sidebar > Studio",
    "description": "Browse and run reviewed procedural furniture scripts",
    "category": "3D View",
}

import ast
import bpy
import json
import os
import traceback
import gpu
import blf
from gpu_extras.batch import batch_for_shader

from bpy.props import StringProperty, EnumProperty, FloatProperty, BoolProperty
from .localization import tr, LANGUAGE_ITEMS

_ENUM_ITEMS_CACHE = {}

def _language_changed(self, context):
    if context and context.screen:
        for area in context.screen.areas:
            area.tag_redraw()

class METALLIANO_AddonPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__
    language: EnumProperty(
        name="Interface language",
        description="Choose the language used by the Metalliano interface",
        items=LANGUAGE_ITEMS,
        default="AUTO",
        update=_language_changed,
    )
    def draw(self, context):
        self.layout.prop(self, "language", text=tr("Interface language"))

def _localized_enum_items(key, source_items):
    def callback(self, context):
        # Blender 3.6 requires dynamic enum strings to remain referenced.
        # Keep the complete translated item list alive for this property.
        _ENUM_ITEMS_CACHE[key] = [
            (identifier, tr(label), tr(description))
            for identifier, label, description in source_items
        ]
        return _ENUM_ITEMS_CACHE[key]
    return callback


def _remove_scene_property(prop_name):
    """Remove a previously registered Metalliano Scene property safely."""
    if hasattr(bpy.types.Scene, prop_name):
        delattr(bpy.types.Scene, prop_name)



BLOCKED_NAMES = {
    "eval", "exec", "compile", "__import__", "open",
    "input", "breakpoint", "globals", "locals", "vars",
}

BLOCKED_MODULES = {
    "os", "sys", "subprocess", "socket", "requests", "urllib",
    "pathlib", "shutil", "ctypes", "pickle", "importlib",
}

# Keep dynamic enum strings alive for Blender 3.6.
_SCRIPT_ITEMS = []

# Typed controls for the dedicated dining-table engineering panel.
SCENE_FLOATS = {
    "metalliano_length_mm": ("Длина стола, мм", 1800.0, 500.0, 5000.0),
    "metalliano_width_mm": ("Ширина стола, мм", 900.0, 400.0, 2500.0),
    "metalliano_height_mm": ("Высота стола, мм", 750.0, 400.0, 1500.0),
    "metalliano_top_thickness_mm": ("Толщина столешницы, мм", 40.0, 10.0, 150.0),
    "metalliano_frame_profile_width_mm": ("Ширина профиля рамы, мм", 80.0, 10.0, 200.0),
    "metalliano_frame_profile_height_mm": ("Высота профиля рамы, мм", 60.0, 10.0, 200.0),
    "metalliano_frame_side_inset_mm": ("Отступ рамы от длинной стороны, мм", 0.0, 0.0, 500.0),
    "metalliano_rail_profile_width_mm": ("Ширина профиля связей, мм", 30.0, 10.0, 150.0),
    "metalliano_rail_profile_height_mm": ("Высота профиля связей, мм", 30.0, 10.0, 150.0),
    "metalliano_frame_inset_mm": ("Отступ рамы от края, мм", 100.0, 0.0, 500.0),
    "metalliano_rail_y_offset_mm": ("Смещение связи по ширине, мм", 0.0, -500.0, 500.0),
    "metalliano_rail_pair_closing_mm": ("Сближение продольных связей, мм", 0.0, 0.0, 1500.0),
    "metalliano_rail_z_offset_mm": ("Положение связи по высоте, мм", 115.0, 0.0, 1000.0),
    "metalliano_lower_cross_member_offset_mm": ("Отступ нижней поперечины от низа, мм", 0.0, 0.0, 1000.0),
    "metalliano_joint_plate_thickness_mm": ("Толщина торцевой пластины, мм", 6.0, 1.0, 30.0),
    "metalliano_joint_plate_width_mm": ("Ширина торцевой пластины, мм", 70.0, 10.0, 200.0),
    "metalliano_joint_plate_height_mm": ("Высота торцевой пластины, мм", 40.0, 5.0, 150.0),
    "metalliano_joint_bolt_diameter_mm": ("Диаметр болта, мм", 10.0, 3.0, 30.0),
    "metalliano_joint_bolt_head_diameter_mm": ("Диаметр головки болта, мм", 17.0, 5.0, 50.0),
    "metalliano_mount_plate_thickness_mm": ("Толщина монтажной пластины, мм", 5.0, 1.0, 30.0),
    "metalliano_mount_plate_length_mm": ("Длина монтажной пластины, мм", 75.0, 10.0, 250.0),
    "metalliano_mount_plate_width_mm": ("Ширина монтажной пластины, мм", 45.0, 10.0, 200.0),
    "metalliano_table_screw_head_diameter_mm": ("Диаметр головки самореза, мм", 10.0, 3.0, 30.0),
    "metalliano_foot_pad_diameter_mm": ("Диаметр опоры, мм", 32.0, 10.0, 100.0),
    "metalliano_foot_pad_height_mm": ("Высота опоры, мм", 8.0, 2.0, 40.0),
    "metalliano_top_edge_radius_mm": ("Радиус кромки, мм", 3.0, 0.0, 20.0),
}

PARAMETER_BINDINGS = {
    "length_mm": "metalliano_length_mm",
    "width_mm": "metalliano_width_mm",
    "height_mm": "metalliano_height_mm",
    "top_thickness_mm": "metalliano_top_thickness_mm",
    "frame_profile_width_mm": "metalliano_frame_profile_width_mm",
    "frame_profile_height_mm": "metalliano_frame_profile_height_mm",
    "frame_side_inset_mm": "metalliano_frame_side_inset_mm",
    "rail_profile_width_mm": "metalliano_rail_profile_width_mm",
    "rail_profile_height_mm": "metalliano_rail_profile_height_mm",
    "frame_inset_mm": "metalliano_frame_inset_mm",
    "rail_y_offset_mm": "metalliano_rail_y_offset_mm",
    "rail_configuration": "metalliano_rail_configuration",
    "rail_pair_closing_mm": "metalliano_rail_pair_closing_mm",
    "rail_z_offset_mm": "metalliano_rail_z_offset_mm",
    "show_lower_cross_member": "metalliano_show_lower_cross_member",
    "lower_cross_member_offset_mm": "metalliano_lower_cross_member_offset_mm",
    "joint_plate_thickness_mm": "metalliano_joint_plate_thickness_mm",
    "joint_plate_width_mm": "metalliano_joint_plate_width_mm",
    "joint_plate_height_mm": "metalliano_joint_plate_height_mm",
    "joint_bolt_diameter_mm": "metalliano_joint_bolt_diameter_mm",
    "joint_bolt_head_diameter_mm": "metalliano_joint_bolt_head_diameter_mm",
    "mount_plate_thickness_mm": "metalliano_mount_plate_thickness_mm",
    "mount_plate_length_mm": "metalliano_mount_plate_length_mm",
    "mount_plate_width_mm": "metalliano_mount_plate_width_mm",
    "table_screw_head_diameter_mm": "metalliano_table_screw_head_diameter_mm",
    "foot_pad_diameter_mm": "metalliano_foot_pad_diameter_mm",
    "foot_pad_height_mm": "metalliano_foot_pad_height_mm",
    "top_edge_radius_mm": "metalliano_top_edge_radius_mm",
    "rail_layout": "metalliano_rail_layout",
    "show_longitudinal_rails": "metalliano_show_longitudinal_rails",
    "metal_finish": "metalliano_metal_finish",
    "wood_finish": "metalliano_wood_finish",
    "show_mounting_plates": "metalliano_show_mounting_plates",
    "show_joint_fasteners": "metalliano_show_joint_fasteners",
    "show_table_screws": "metalliano_show_table_screws",
    "show_foot_pads": "metalliano_show_foot_pads",
}

ENUM_DEFAULTS = {
    "metalliano_rail_layout": ("Положение продольных связей", "under_top",
        [("under_top", "Под столешницей", "Связи непосредственно под столешницей"),
         ("centreline", "По центру", "Связь или пара связей по центру высоты")]),
    "metalliano_rail_configuration": ("Количество продольных связей", "single",
        [("single", "Одна", "Одна связь с настраиваемым смещением по ширине"),
         ("paired", "Две симметричные", "Две связи на максимально возможном расстоянии с регулировкой сближения")]),
    "metalliano_metal_finish": ("Отделка металла", "blackened",
        [("blackened", "Чернёная сталь", ""),
         ("raw_steel", "Натуральная сталь", ""),
         ("aged_bronze", "Состаренная бронза", "")]),
    "metalliano_wood_finish": ("Отделка древесины", "smoked_oak",
        [("smoked_oak", "Морёный дуб", ""),
         ("natural_oak", "Натуральный дуб", ""),
         ("dark_walnut", "Тёмный орех", "")]),
}

BOOL_DEFAULTS = {
    "metalliano_show_longitudinal_rails": ("Продольные связи", True),
    "metalliano_show_lower_cross_member": ("Нижняя поперечина", False),
    "metalliano_show_mounting_plates": ("Монтажные пластины", True),
    "metalliano_show_joint_fasteners": ("Крепёж соединений", True),
    "metalliano_show_table_screws": ("Крепёж столешницы", True),
    "metalliano_show_foot_pads": ("Регулируемые опоры", True),
}



class MetallianoScriptCheckError(Exception):
    pass


def get_script_items(self, context):
    """Discover Python generators in the configured local library."""
    _SCRIPT_ITEMS.clear()
    if context is None:
        return [("NONE", "No context", "")]
    scene = context.scene
    directory = bpy.path.abspath(scene.metalliano_scripts_dir)
    try:
        names = sorted(
            name for name in os.listdir(directory)
            if name.lower().endswith(".py")
            and name != "__init__.py"
            and os.path.isfile(os.path.join(directory, name))
        )
    except OSError:
        names = []

    if not names:
        if not os.path.isdir(directory):
            _SCRIPT_ITEMS.append(("NONE", "Folder not found", directory))
        else:
            _SCRIPT_ITEMS.append(("NONE", "No Python scripts found", directory))
    else:
        for name in names:
            label = os.path.splitext(name)[0]
            _SCRIPT_ITEMS.append((name, label, os.path.join(directory, name)))
    return _SCRIPT_ITEMS


def on_script_selected(self, context):
    """Set the selected script path and load its matching JSON sidecar."""
    scene = context.scene
    selected = scene.metalliano_script_choice
    if not selected or selected == "NONE":
        return

    directory = bpy.path.abspath(scene.metalliano_scripts_dir)
    script_path = os.path.join(directory, selected)
    if not os.path.isfile(script_path):
        scene.metalliano_last_status = "Script not found: %s" % script_path
        return

    scene.metalliano_script_path = script_path
    scene.metalliano_spec_json = ""
    scene.metalliano_show_spec_parts = False
    json_path = os.path.splitext(script_path)[0] + ".json"

    if os.path.isfile(json_path):
        try:
            with open(json_path, "r", encoding="utf-8-sig") as handle:
                params = json.load(handle)
            if not isinstance(params, dict):
                raise ValueError("JSON root must be an object.")
            scene.metalliano_params_json = json.dumps(
                params, ensure_ascii=False, indent=2
            )
            sync_props_from_params(scene, params)
            scene.metalliano_last_status = (
                "Loaded script and parameters: %s" % os.path.basename(script_path)
            )
        except Exception as exc:
            scene.metalliano_last_status = "JSON load error: %s" % str(exc)
    else:
        scene.metalliano_params_json = "{}"
        scene.metalliano_last_status = (
            "Script loaded; matching JSON file was not found."
        )



def sync_props_from_params(scene, params):
    for key, prop_name in PARAMETER_BINDINGS.items():
        if key in params:
            try:
                setattr(scene, prop_name, params[key])
            except Exception:
                pass


def params_from_scene(scene):
    params = {}
    for key, prop_name in PARAMETER_BINDINGS.items():
        params[key] = getattr(scene, prop_name)
    return params


def draw_engineering_controls(layout, scene):
    box = layout.box()
    box.label(text=tr("1. Габариты"), icon="MOD_BUILD")
    col = box.column(align=True)
    for prop in ("metalliano_length_mm", "metalliano_width_mm",
                 "metalliano_height_mm", "metalliano_top_thickness_mm"):
        col.prop(scene, prop, text=tr(SCENE_FLOATS[prop][0]))

    box = layout.box()
    box.label(text=tr("2. Металлический каркас"), icon="MOD_SOLIDIFY")
    col = box.column(align=True)
    for prop in ("metalliano_frame_profile_width_mm",
                 "metalliano_frame_profile_height_mm",
                 "metalliano_frame_side_inset_mm",
                 "metalliano_rail_profile_width_mm",
                 "metalliano_rail_profile_height_mm",
                 "metalliano_frame_inset_mm"):
        col.prop(scene, prop, text=tr(SCENE_FLOATS[prop][0]))

    box = layout.box()
    box.label(text=tr("3. Продольные связи"), icon="MOD_ARRAY")
    col = box.column(align=True)
    col.prop(scene, "metalliano_rail_layout", text=tr("Расположение"))
    col.prop(scene, "metalliano_show_longitudinal_rails", text=tr("Продольные связи"))
    col.prop(scene, "metalliano_rail_configuration", text=tr("Количество продольных связей"))
    if scene.metalliano_rail_configuration == "paired":
        col.prop(scene, "metalliano_rail_pair_closing_mm", text=tr("Сближение продольных связей, мм"))
    else:
        col.prop(scene, "metalliano_rail_y_offset_mm", text=tr("Смещение связи по ширине, мм"))
    col.prop(scene, "metalliano_rail_z_offset_mm", text=tr("Положение связи по высоте, мм"))
    if scene.metalliano_rail_layout == "centreline":
        col.prop(scene, "metalliano_show_lower_cross_member", text=tr("Нижняя поперечина"))
        if scene.metalliano_show_lower_cross_member:
            col.prop(scene, "metalliano_lower_cross_member_offset_mm", text=tr("Отступ нижней поперечины от низа, мм"))

    box = layout.box()
    box.label(text=tr("4. Соединения и крепёж"), icon="CONSTRAINT")
    col = box.column(align=True)
    for prop in ("metalliano_joint_plate_thickness_mm",
                 "metalliano_joint_plate_width_mm",
                 "metalliano_joint_plate_height_mm",
                 "metalliano_joint_bolt_diameter_mm",
                 "metalliano_joint_bolt_head_diameter_mm",
                 "metalliano_mount_plate_thickness_mm",
                 "metalliano_mount_plate_length_mm",
                 "metalliano_mount_plate_width_mm",
                 "metalliano_table_screw_head_diameter_mm"):
        col.prop(scene, prop, text=tr(SCENE_FLOATS[prop][0]))
    col.prop(scene, "metalliano_show_mounting_plates", text=tr("Монтажные пластины"))
    col.prop(scene, "metalliano_show_joint_fasteners", text=tr("Крепёж соединений"))
    col.prop(scene, "metalliano_show_table_screws", text=tr("Крепёж столешницы"))

    box = layout.box()
    box.label(text=tr("5. Столешница и опоры"), icon="MESH_CUBE")
    col = box.column(align=True)
    for prop in ("metalliano_top_edge_radius_mm",
                 "metalliano_foot_pad_diameter_mm",
                 "metalliano_foot_pad_height_mm"):
        col.prop(scene, prop, text=tr(SCENE_FLOATS[prop][0]))
    col.prop(scene, "metalliano_show_foot_pads", text=tr("Регулируемые опоры"))

    box = layout.box()
    box.label(text=tr("6. Материалы и отделка"), icon="MATERIAL")
    col = box.column(align=True)
    col.prop(scene, "metalliano_metal_finish", text=tr("Отделка металла"))
    col.prop(scene, "metalliano_wood_finish", text=tr("Отделка древесины"))

    layout.operator("metalliano.apply_table_parameters",
                    text=tr("Применить / Перестроить"), icon="FILE_REFRESH")


def draw_specification(layout, scene):
    if not scene.metalliano_spec_json:
        return
    try:
        spec = json.loads(scene.metalliano_spec_json)
    except ValueError:
        return
    box = layout.box()
    box.label(text=tr("Техническая спецификация"), icon="TEXT")
    box.label(text=tr("Создано объектов: %s") % spec.get("object_count", 0))
    box.label(text=tr("Профиль рамы: %.3f м") % spec.get("frame_profile_total_m", 0.0))
    box.label(text=tr("Продольные связи: %.3f м") % spec.get("rail_profile_total_m", 0.0))
    box.label(text=tr("Всего профильного проката: %.3f м") % spec.get("profile_total_m", 0.0))
    box.label(text=tr("Профильных деталей в ведомости: %s шт.") % spec.get("profile_part_count", 0))
    box.label(text=tr("Объём сплошного профиля: %.5f м³") % spec.get("solid_profile_volume_m3", 0.0))
    box.label(text=tr("Площадь пластин: %.4f м²") % spec.get("plate_area_m2", 0.0))
    box.label(text=tr("Объём пластин по габаритам: %.5f м³") % spec.get("plate_volume_m3", 0.0))
    box.label(text=tr("Визуальные элементы крепежа: %s") % spec.get("fastener_visual_count", 0))
    box.label(text=tr("Регулируемые опоры: %s") % spec.get("foot_count", 0))
    box.label(text=tr("Объём столешницы: %.5f м³") % spec.get("timber_volume_m3", 0.0))
    category_labels = {
        "FRAME PART": tr("Профили рамы"),
        "RAIL": tr("Продольные связи"),
        "JOINT": tr("Соединительные пластины"),
        "JOINT HARDWARE": tr("Крепёж соединений"),
        "TOP FIXING": tr("Крепления столешницы"),
        "FOOT": tr("Опоры"),
        "TOP": tr("Столешница"),
        "HARDWARE": tr("Фурнитура"),
        "OTHER": tr("Прочие детали"),
    }
    for category, count in spec.get("object_counts", {}).items():
        box.label(text=tr("%s: %s шт.") % (category_labels.get(category, tr("Прочие детали")), count))
    box.label(text=tr("Всего позиций: %s | единиц: %s") % (
        spec.get("unique_part_count", len(spec.get("parts", []))),
        spec.get("part_count", len(spec.get("parts", [])))
    ))
    box.prop(scene, "metalliano_show_spec_parts", text=tr("Показать ведомость деталей"), toggle=True)
    if scene.metalliano_show_spec_parts:
        parts_box = box.box()
        header = parts_box.row(align=True)
        header.label(text=tr("№ / Наименование"))
        header.label(text=tr("Кол."))
        header.label(text=tr("Материал"))
        header.label(text=tr("Размеры, мм"))
        for item in spec.get("parts", []):
            row = parts_box.row(align=True)
            display_name = item.get("name", tr("Деталь"))
            if " | " in display_name and display_name.split(" | ", 1)[0].strip().upper() in (
                "FRAME PART", "RAIL", "JOINT", "JOINT HARDWARE",
                "TOP FIXING", "FOOT", "TOP", "HARDWARE"
            ):
                display_name = display_name.split(" | ", 1)[1].strip()
            row.label(text="%s  %s" % (
                item.get("part_number", ""),
                display_name
            ))
            row.label(text=str(item.get("quantity", 1)))
            row.label(text=item.get("material", "—"))
            dims = item.get("dimensions_mm", [])
            row.label(text=" × ".join(str(value) for value in dims))
            if item.get("profile_kind"):
                section = item.get("profile_section_mm", [])
                section_text = " × ".join(str(value) for value in section)
                detail = parts_box.row()
                detail.label(text=tr("    %s | профиль %s мм | длина реза: %.1f мм | торцы: %.0f° / %.0f°") % (
                    item.get("profile_kind"), section_text,
                    item.get("cut_length_mm", 0.0),
                    item.get("start_cut_deg", 0.0),
                    item.get("end_cut_deg", 0.0)
                ))
    box.label(text=tr("Габариты — по геометрии объекта; длины профиля — по проектной оси. Без припусков и карты раскроя."), icon="INFO")
    box.operator("metalliano.export_production_drawings", text=tr("Экспортировать комплект чертежей SVG"), icon="EXPORT")


class METALLIANO_OT_export_production_drawings(bpy.types.Operator):
    bl_idname = "metalliano.export_production_drawings"
    bl_label = tr("Экспортировать чертежи Metalliano")
    bl_description = tr("Создать SVG-листы деталей и общий сборочный чертёж по текущей геометрии и BOM")
    directory: StringProperty(subtype="DIR_PATH")

    def invoke(self, context, event):
        if not self.directory:
            self.directory = bpy.path.abspath("//Metalliano_Drawings/")
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        scene = context.scene
        if not scene.metalliano_spec_json:
            self.report({"ERROR"}, tr(tr("Сначала постройте модель и сформируйте техническую спецификацию.")))
            return {"CANCELLED"}
        try:
            from . import drawing_export
            specification = json.loads(scene.metalliano_spec_json)
            created = drawing_export.export_drawings(
                context, specification, bpy.path.abspath(self.directory)
            )
            scene.metalliano_last_status = tr("Чертежи созданы: %d файлов. Папка: %s") % (
                len(created), bpy.path.abspath(self.directory)
            )
            self.report({"INFO"}, tr("Создано файлов: %d") % len(created))
        except Exception as exc:
            details = traceback.format_exc()
            scene.metalliano_last_status = tr("Ошибка экспорта чертежей: %s") % str(exc)
            print("[Metalliano Drawings] Export error:\\n%s" % details)
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class METALLIANO_OT_apply_table_parameters(bpy.types.Operator):
    bl_idname = "metalliano.apply_table_parameters"
    bl_label = tr("Применить параметры стола")
    bl_description = tr("Перестроить стол с текущими значениями инженерной панели")

    def execute(self, context):
        scene = context.scene
        if not scene.metalliano_script_path.lower().endswith(("industrial_dining_table_v03.py", "industrial_dining_table_v04.py")):
            self.report({"ERROR"}, tr("Выберите industrial_dining_table_v03.py или industrial_dining_table_v04.py."))
            return {"CANCELLED"}
        scene.metalliano_params_json = json.dumps(
            params_from_scene(scene), ensure_ascii=False, indent=2
        )
        result = bpy.ops.metalliano.run_script("EXEC_DEFAULT")
        if "CANCELLED" in result:
            return {"CANCELLED"}
        return {"FINISHED"}



def validate_script(source):
    """Lightweight static checks. This is NOT a Python sandbox."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise MetallianoScriptCheckError(
            tr("Синтаксическая ошибка: строка %s: %s") % (exc.lineno, exc.msg)
        )

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = []
            if isinstance(node, ast.Import):
                names = [item.name.split(".")[0] for item in node.names]
            elif node.module:
                names = [node.module.split(".")[0]]
            if any(name in BLOCKED_MODULES for name in names):
                raise MetallianoScriptCheckError(
                    tr("Запрещён импорт модуля: %s") % ", ".join(names)
                )
            raise MetallianoScriptCheckError(
                tr(tr("Импорты в сценариях отключены. Используйте доступные объекты bpy и math."))
            )

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in BLOCKED_NAMES:
                raise MetallianoScriptCheckError(
                    tr("Запрещённый вызов: %s") % node.func.id
                )

        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise MetallianoScriptCheckError(
                tr(tr("Доступ к dunder-атрибутам запрещён."))
            )

    if not any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "build"
        for node in tree.body
    ):
        raise MetallianoScriptCheckError(
            tr(tr("Сценарий должен содержать функцию build(context, params)."))
        )

    return True


def read_script(filepath):
    if not filepath or not os.path.isfile(bpy.path.abspath(filepath)):
        raise FileNotFoundError(tr("Выберите существующий Python-файл."))
    path = bpy.path.abspath(filepath)
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read(), path


class METALLIANO_OT_refresh_scripts(bpy.types.Operator):
    bl_idname = "metalliano.refresh_scripts"
    bl_label = tr("Обновить список")
    bl_description = tr("Повторно просканировать локальную библиотеку сценариев")

    def execute(self, context):
        items = get_script_items(self, context)
        count = sum(1 for item in items if item[0] != "NONE")
        context.scene.metalliano_last_status = (
            "Found %d Python generator(s)." % count
        )
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


class METALLIANO_OT_check_script(bpy.types.Operator):
    bl_idname = "metalliano.check_script"
    bl_label = tr("Проверить сценарий")
    bl_description = tr("Проверить синтаксис и базовые ограничения сценария")

    def execute(self, context):
        try:
            source, path = read_script(context.scene.metalliano_script_path)
            validate_script(source)
            self.report({"INFO"}, tr("Проверка пройдена: %s") % os.path.basename(path))
            context.scene.metalliano_last_status = tr("Проверка пройдена. Перед запуском просмотрите код.")
        except Exception as exc:
            context.scene.metalliano_last_status = tr("Ошибка проверки: %s") % str(exc)
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class METALLIANO_OT_run_script(bpy.types.Operator):
    bl_idname = "metalliano.run_script"
    bl_label = tr("Выполнить сценарий")
    bl_description = tr("Запустить проверенный Python-сценарий после подтверждения")
    bl_options = {"REGISTER", "UNDO"}

    filepath: StringProperty(subtype="FILE_PATH")

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        try:
            source, path = read_script(context.scene.metalliano_script_path)
            validate_script(source)

            namespace = {
                "__builtins__": {
                    "abs": abs,
                    "all": all,
                    "any": any,
                    "bool": bool,
                    "dict": dict,
                    "enumerate": enumerate,
                    "float": float,
                    "int": int,
                    "len": len,
                    "list": list,
                    "max": max,
                    "min": min,
                    "print": print,
                    "range": range,
                    "round": round,
                    "set": set,
                    "str": str,
                    "sum": sum,
                    "tuple": tuple,
                    "ValueError": ValueError,
                    "RuntimeError": RuntimeError,
                    "Exception": Exception,
                    "zip": zip,
                },
                "bpy": bpy,
            }

            code = compile(source, path, "exec")
            exec(code, namespace, namespace)

            builder = namespace.get("build")
            if not callable(builder):
                raise RuntimeError(tr("Функция build(context, params) не найдена."))

            try:
                params = json.loads(context.scene.metalliano_params_json or "{}")
            except ValueError as exc:
                raise ValueError(tr("Параметры должны быть корректным JSON: %s") % str(exc))
            if not isinstance(params, dict):
                raise ValueError(tr(tr("Корневое значение параметров должно быть JSON-объектом.")))
            result = builder(context, params)
            if isinstance(result, dict):
                context.scene.metalliano_spec_json = json.dumps(result.get("specification", {}), ensure_ascii=False)
            context.scene.metalliano_last_status = (
                tr("Выполнено: %s") % str(result if result is not None else "готово")
            )
            self.report({"INFO"}, tr(tr("Сценарий выполнен.")))
        except Exception as exc:
            details = traceback.format_exc()
            context.scene.metalliano_last_status = tr("Ошибка выполнения: %s") % str(exc)
            print("[Metalliano AI] Script error:\n%s" % details)
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        return {"FINISHED"}


class METALLIANO_OT_open_studio_window(bpy.types.Operator):
    bl_idname = "metalliano.open_studio_window"
    bl_label = "Open Metalliano Studio"
    bl_description = "Open a separate Blender window for Metalliano Studio"

    def execute(self, context):
        current_window = context.window
        result = bpy.ops.wm.window_new()
        if "CANCELLED" in result:
            self.report({"ERROR"}, tr("Не удалось открыть отдельное окно Blender."))
            return {"CANCELLED"}
        for window in context.window_manager.windows:
            if window == current_window:
                continue
            for area in window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.show_region_ui = True
                    area.tag_redraw()
                    break
        return {"FINISHED"}


def _studio_draw_rect(shader, x1, y1, x2, y2, color):
    vertices = ((x1, y1), (x2, y1), (x2, y2), (x1, y2))
    batch = batch_for_shader(shader, "TRI_FAN", {"pos": vertices})
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


class METALLIANO_OT_studio_color_slider(bpy.types.Operator):
    bl_idname = "metalliano.studio_color_slider"
    bl_label = "Adjust parameter"
    bl_description = "Open a Metalliano colour slider"

    property_name: StringProperty()
    minimum: FloatProperty()
    maximum: FloatProperty()
    title: StringProperty()

    def _value_from_mouse(self, mouse_x):
        left = self._panel_x + 34
        right = self._panel_x + self._panel_width - 34
        factor = max(0.0, min(1.0, (mouse_x - left) / float(right - left)))
        self._value = self.minimum + factor * (self.maximum - self.minimum)
        self._value = round(self._value)
        setattr(self._scene, self.property_name, self._value)

    def _draw(self, context):
        region = self._region
        width = self._panel_width
        height = self._panel_height
        x = self._panel_x
        y = self._panel_y
        left = x + 34
        right = x + width - 34
        track_y = y + 61
        ratio = 0.0
        if self.maximum > self.minimum:
            ratio = (self._value - self.minimum) / (self.maximum - self.minimum)
        ratio = max(0.0, min(1.0, ratio))
        split = left + (right - left) * ratio

        gpu.state.blend_set("ALPHA")
        shader = gpu.shader.from_builtin("2D_UNIFORM_COLOR")
        _studio_draw_rect(shader, x, y, x + width, y + height, (0.055, 0.058, 0.064, 0.98))
        _studio_draw_rect(shader, x + 1, y + height - 4, x + width - 1, y + height - 1,
                          (0.757, 0.604, 0.416, 1.0))
        _studio_draw_rect(shader, left, track_y - 5, right, track_y + 5,
                          (0.471, 0.525, 0.420, 1.0))
        if split > left:
            _studio_draw_rect(shader, left, track_y - 5, split, track_y + 5,
                              (0.757, 0.604, 0.416, 1.0))

        segments = 32
        circle = [(split + 9.0 * __import__("math").cos(i * 6.28318530718 / segments),
                   track_y + 9.0 * __import__("math").sin(i * 6.28318530718 / segments))
                  for i in range(segments)]
        batch = batch_for_shader(shader, "TRI_FAN", {"pos": [(split, track_y)] + circle})
        shader.bind()
        shader.uniform_float("color", (0.90, 0.76, 0.59, 1.0))
        batch.draw(shader)
        gpu.state.blend_set("NONE")

        font_id = 0
        blf.size(font_id, 16, 72)
        blf.color(font_id, 0.96, 0.96, 0.94, 1.0)
        blf.position(font_id, x + 24, y + height - 34, 0)
        blf.draw(font_id, self.title)
        blf.size(font_id, 13, 72)
        blf.color(font_id, 0.72, 0.73, 0.72, 1.0)
        blf.position(font_id, x + 24, y + 23, 0)
        blf.draw(font_id, "%.0f mm    |    %.0f — %.0f mm" %
                 (self._value, self.minimum, self.maximum))

    def invoke(self, context, event):
        if not context.area or context.area.type != "VIEW_3D":
            return {"CANCELLED"}
        self._scene = context.scene
        self._initial_value = float(getattr(self._scene, self.property_name))
        self._value = self._initial_value
        self._panel_width = min(480, max(320, context.region.width - 40))
        self._panel_height = 132
        self._region = next((region for region in context.area.regions
                             if region.type == "WINDOW"), None)
        if self._region is None:
            return {"CANCELLED"}
        self._panel_x = max(12, (self._region.width - self._panel_width) / 2)
        self._panel_y = max(12, (self._region.height - self._panel_height) / 2)
        self._dragging = False
        self._draw_handle = bpy.types.SpaceView3D.draw_handler_add(
            self._draw, (context,), "WINDOW", "POST_PIXEL"
        )
        context.window_manager.modal_handler_add(self)
        self._region.tag_redraw()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type in {"ESC", "RIGHTMOUSE"}:
            setattr(self._scene, self.property_name, self._initial_value)
            self._finish(context)
            return {"CANCELLED"}

        if event.type in {"RET", "NUMPAD_ENTER"}:
            self._finish(context)
            return {"FINISHED"}

        mouse_x = event.mouse_x - self._region.x
        mouse_y = event.mouse_y - self._region.y
        left = self._region.x + self._panel_x + 24
        right = self._region.x + self._panel_x + self._panel_width - 24
        bottom = self._region.y + self._panel_y
        top = bottom + self._panel_height
        track_bottom = self._region.y + self._panel_y + 45
        track_top = self._region.y + self._panel_y + 78

        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if left <= event.mouse_x <= right and track_bottom <= event.mouse_y <= track_top:
                self._dragging = True
                self._value_from_mouse(mouse_x)
                self._region.tag_redraw()
                return {"RUNNING_MODAL"}
            if not (self._region.x + self._panel_x <= event.mouse_x <= self._region.x + self._panel_x + self._panel_width
                    and bottom <= event.mouse_y <= top):
                self._finish(context)
                return {"FINISHED"}

        if event.type == "MOUSEMOVE" and self._dragging:
            self._value_from_mouse(mouse_x)
            self._region.tag_redraw()
            return {"RUNNING_MODAL"}

        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self._dragging = False
            return {"RUNNING_MODAL"}

        return {"RUNNING_MODAL"}

    def _finish(self, context):
        if getattr(self, "_draw_handle", None) is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self._draw_handle, "WINDOW")
            self._draw_handle = None
        if getattr(self, "_region", None):
            self._region.tag_redraw()


def draw_studio_slider(layout, scene, prop):
    row = layout.row(align=True)
    row.label(text=tr(SCENE_FLOATS[prop][0]))
    operator = row.operator(
        "metalliano.studio_color_slider",
        text="%.0f mm" % getattr(scene, prop),
        icon="DRIVER",
    )
    operator.property_name = prop
    operator.minimum = SCENE_FLOATS[prop][2]
    operator.maximum = SCENE_FLOATS[prop][3]
    operator.title = tr(SCENE_FLOATS[prop][0])


class METALLIANO_PT_studio_panel(bpy.types.Panel):
    bl_label = "Metalliano Studio"
    bl_idname = "METALLIANO_PT_studio_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Studio"

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.metalliano_script_path.lower().endswith(
            ("industrial_dining_table_v03.py", "industrial_dining_table_v04.py")
        ))

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        header = layout.box()
        header.label(text="METALLIANO", icon="MOD_BUILD")
        header.label(text="STUDIO  /  TABLE CONFIGURATOR")
        header.label(text=tr("Изменения параметров применяются после перестроения модели."))

        groups = (
            (tr("Габариты"), "DRIVER", (
                "metalliano_length_mm", "metalliano_width_mm",
                "metalliano_height_mm", "metalliano_top_thickness_mm"
            )),
            (tr("Металлический каркас"), "MOD_SOLIDIFY", (
                "metalliano_frame_profile_width_mm", "metalliano_frame_profile_height_mm",
                "metalliano_frame_side_inset_mm", "metalliano_frame_inset_mm"
            )),
        )
        for title, icon, props in groups:
            box = layout.box()
            box.label(text=title, icon=icon)
            for prop in props:
                draw_studio_slider(box, scene, prop)

        box = layout.box()
        box.label(text=tr("Продольные связи"), icon="MOD_ARRAY")
        box.prop(scene, "metalliano_show_longitudinal_rails", text=tr("Продольные связи"), toggle=True)
        if scene.metalliano_show_longitudinal_rails:
            box.prop(scene, "metalliano_rail_layout", text=tr("Расположение"))
            box.prop(scene, "metalliano_rail_configuration", text=tr("Количество"))
            for prop in ("metalliano_rail_profile_width_mm", "metalliano_rail_profile_height_mm"):
                draw_studio_slider(box, scene, prop)
            if scene.metalliano_rail_configuration == "paired":
                draw_studio_slider(box, scene, "metalliano_rail_pair_closing_mm")
            else:
                draw_studio_slider(box, scene, "metalliano_rail_y_offset_mm")
            draw_studio_slider(box, scene, "metalliano_rail_z_offset_mm")
            if scene.metalliano_rail_layout == "centreline":
                box.prop(scene, "metalliano_show_lower_cross_member", text=tr("Нижняя поперечина"), toggle=True)
                if scene.metalliano_show_lower_cross_member:
                    draw_studio_slider(box, scene, "metalliano_lower_cross_member_offset_mm")

        box = layout.box()
        box.label(text=tr("Соединения и крепёж"), icon="CONSTRAINT")
        for prop in (
            "metalliano_joint_plate_thickness_mm", "metalliano_joint_plate_width_mm",
            "metalliano_joint_plate_height_mm", "metalliano_joint_bolt_diameter_mm",
            "metalliano_joint_bolt_head_diameter_mm", "metalliano_mount_plate_thickness_mm",
            "metalliano_mount_plate_length_mm", "metalliano_mount_plate_width_mm",
            "metalliano_table_screw_head_diameter_mm"
        ):
            draw_studio_slider(box, scene, prop)
        for prop, label in (
            ("metalliano_show_mounting_plates", "Монтажные пластины"),
            ("metalliano_show_joint_fasteners", "Крепёж соединений"),
            ("metalliano_show_table_screws", "Крепёж столешницы")
        ):
            box.prop(scene, prop, text=tr(label), toggle=True)

        box = layout.box()
        box.label(text=tr("Столешница и опоры"), icon="MESH_CUBE")
        for prop in ("metalliano_top_edge_radius_mm", "metalliano_foot_pad_diameter_mm", "metalliano_foot_pad_height_mm"):
            draw_studio_slider(box, scene, prop)
        box.prop(scene, "metalliano_show_foot_pads", text=tr("Регулируемые опоры"), toggle=True)

        box = layout.box()
        box.label(text=tr("Материалы и отделка"), icon="MATERIAL")
        box.prop(scene, "metalliano_metal_finish", text=tr("Отделка металла"))
        box.prop(scene, "metalliano_wood_finish", text=tr("Отделка древесины"))

        layout.separator()
        layout.operator("metalliano.apply_table_parameters", text=tr("Применить / Перестроить"), icon="FILE_REFRESH")
        draw_specification(layout, scene)


class METALLIANO_PT_main_panel(bpy.types.Panel):
    bl_label = "Metalliano AI"
    bl_idname = "METALLIANO_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Metalliano"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        layout.operator("metalliano.open_studio_window", text=tr("Открыть Metalliano Studio"), icon="WINDOW")
        layout.label(text=tr("Procedural Scene Builder"), icon="MOD_BUILD")
        layout.prop(scene, "metalliano_scripts_dir", text=tr("Библиотека"))

        row = layout.row(align=True)
        row.prop(scene, "metalliano_script_choice", text=tr("Генератор"))
        row.operator("metalliano.refresh_scripts", text="", icon="FILE_REFRESH")

        is_table_generator = scene.metalliano_script_path.lower().endswith(("industrial_dining_table_v03.py", "industrial_dining_table_v04.py"))
        if is_table_generator:
            draw_engineering_controls(layout, scene)
            draw_specification(layout, scene)
            dev_box = layout.box()
            dev_box.label(text=tr("Разработчику"), icon="PREFERENCES")
            dev_box.prop(scene, "metalliano_script_path", text="Python")
            dev_box.prop(scene, "metalliano_params_json", text="JSON")
            dev_box.operator("metalliano.check_script", text=tr("Проверить сценарий"), icon="CHECKMARK")
        else:
            layout.prop(scene, "metalliano_script_path", text=tr("Путь к сценарию"))
            layout.prop(scene, "metalliano_params_json", text=tr("Параметры JSON"))
            col = layout.column(align=True)
            col.operator("metalliano.check_script", text=tr("Проверить сценарий"), icon="CHECKMARK")
            col.operator("metalliano.run_script", text=tr("Выполнить сценарий"), icon="PLAY")

        prefs = context.preferences.addons.get(__package__)
        if prefs:
            layout.prop(prefs.preferences, "language", text=tr("Interface language"))

        layout.separator()
        layout.label(text=tr("Статус:"))
        box = layout.box()
        box.label(text=scene.metalliano_last_status or tr("Ожидание сценария"))

        layout.separator()
        layout.label(text=tr("Безопасность"), icon="ERROR")
        layout.label(text=tr("Запускайте только проверенный код."))
        layout.label(text=tr("AST-фильтр не является песочницей."))


CLASSES = (
    METALLIANO_AddonPreferences,
    METALLIANO_OT_export_production_drawings,
    METALLIANO_OT_apply_table_parameters,
    METALLIANO_OT_refresh_scripts,
    METALLIANO_OT_check_script,
    METALLIANO_OT_run_script,
    METALLIANO_OT_open_studio_window,
    METALLIANO_OT_studio_color_slider,
    METALLIANO_PT_studio_panel,
    METALLIANO_PT_main_panel,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)

    _remove_scene_property("metalliano_scripts_dir")
    bpy.types.Scene.metalliano_scripts_dir = StringProperty(
        name="Scripts library",
        description="Local folder containing Metalliano Python generators",
        subtype="DIR_PATH",
        default="C:/Users/djbot/Documents/SEOprojects/Metalliano/Blender/scripts/furniture",
    )
    _remove_scene_property("metalliano_script_choice")
    bpy.types.Scene.metalliano_script_choice = EnumProperty(
        name="Generator",
        description="Choose a generator from the local library",
        items=get_script_items,
        update=on_script_selected,
    )
    _remove_scene_property("metalliano_script_path")
    bpy.types.Scene.metalliano_script_path = StringProperty(
        name="Python script",
        description="Path to the selected or manually chosen generator",
        subtype="FILE_PATH",
    )
    _remove_scene_property("metalliano_params_json")
    bpy.types.Scene.metalliano_params_json = StringProperty(
        name="Parameters JSON",
        description="Parameters loaded from the matching JSON file",
        default='{"length_mm": 1800, "width_mm": 900, "height_mm": 750, "top_thickness_mm": 40, "tube_mm": 40}',
    )
    _remove_scene_property("metalliano_last_status")
    bpy.types.Scene.metalliano_last_status = StringProperty(
        name="Last status",
        default="",
    )

    for prop_name, definition in SCENE_FLOATS.items():
        name, default, min_value, max_value = definition
        # Blender can retain an older RNA property definition across add-on
        # reloads. Remove the existing Metalliano property before recreating
        # it so updated min/max limits (notably 0 mm for rail height) take effect.
        if hasattr(bpy.types.Scene, prop_name):
            delattr(bpy.types.Scene, prop_name)
        setattr(bpy.types.Scene, prop_name, FloatProperty(
            name=name, default=default, min=min_value, max=max_value, precision=0
        ))
    for prop_name, definition in ENUM_DEFAULTS.items():
        name, _default, items = definition
        # Blender does not support string defaults for callback-based enums.
        # The first item is the intended default in each enum definition.
        _remove_scene_property(prop_name)
        setattr(bpy.types.Scene, prop_name, EnumProperty(
            name=name, items=_localized_enum_items(prop_name, items)
        ))
    for prop_name, definition in BOOL_DEFAULTS.items():
        name, default = definition
        _remove_scene_property(prop_name)
        setattr(bpy.types.Scene, prop_name, BoolProperty(name=name, default=default))
    _remove_scene_property("metalliano_spec_json")
    bpy.types.Scene.metalliano_spec_json = StringProperty(default="")
    _remove_scene_property("metalliano_show_spec_parts")
    bpy.types.Scene.metalliano_show_spec_parts = BoolProperty(
        name=tr("Показать список деталей"), default=False
    )


def unregister():
    fixed_properties = (
        "metalliano_scripts_dir",
        "metalliano_script_choice",
        "metalliano_script_path",
        "metalliano_last_status",
        "metalliano_params_json",
        "metalliano_spec_json",
        "metalliano_show_spec_parts",
    )
    for prop_name in fixed_properties:
        _remove_scene_property(prop_name)
    for prop_name in SCENE_FLOATS:
        _remove_scene_property(prop_name)
    for prop_name in ENUM_DEFAULTS:
        _remove_scene_property(prop_name)
    for prop_name in BOOL_DEFAULTS:
        _remove_scene_property(prop_name)

    _ENUM_ITEMS_CACHE.clear()
    _SCRIPT_ITEMS.clear()

    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
