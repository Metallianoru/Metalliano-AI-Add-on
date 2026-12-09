# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Metalliano
# This file is part of Metalliano AI Add-on.
# It is distributed under the GNU GPL v3.0 or later.

bl_info = {
    "name": "Metalliano AI",
    "author": "Metalliano",
    "version": (0, 6, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > Metalliano",
    "description": "Browse and run reviewed procedural furniture scripts",
    "category": "3D View",
}

import ast
import bpy
import json
import os
import traceback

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


WIZARD_STEP_IDS = (
    "DIMENSIONS",
    "FRAME",
    "CONNECTIONS",
    "TABLETOP",
    "MATERIALS",
    "REVIEW",
)

WIZARD_STEP_ITEMS = (
    ("DIMENSIONS", "1. Габариты", "Размеры стола и толщина столешницы"),
    ("FRAME", "2. Металлический каркас", "Профили и геометрия подстолья"),
    ("CONNECTIONS", "3. Соединения и крепёж", "Связи, пластины и крепёж"),
    ("TABLETOP", "4. Столешница и опоры", "Кромки, крепление столешницы и опоры"),
    ("MATERIALS", "5. Материалы и отделка", "Материалы и варианты отделки"),
    ("REVIEW", "6. Проверка и построение", "Проверка параметров, спецификация и построение"),
)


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


def _draw_scene_props(layout, scene, prop_names):
    col = layout.column(align=True)
    for prop in prop_names:
        col.prop(scene, prop, text=tr(SCENE_FLOATS[prop][0]))


def draw_wizard_review(layout, scene):
    summary = layout.box()
    summary.label(text=tr("Сводка параметров"), icon="TEXT")
    summary.label(text=tr("Габариты: %s × %s × %s мм") % (
        "%.0f" % scene.metalliano_length_mm,
        "%.0f" % scene.metalliano_width_mm,
        "%.0f" % scene.metalliano_height_mm,
    ))
    summary.label(text=tr("Толщина столешницы: %s мм") % ("%.0f" % scene.metalliano_top_thickness_mm))
    summary.label(text=tr("Профиль рамы: %s × %s мм") % (
        "%.0f" % scene.metalliano_frame_profile_width_mm,
        "%.0f" % scene.metalliano_frame_profile_height_mm,
    ))
    summary.label(text=tr("Профиль связей: %s × %s мм") % (
        "%.0f" % scene.metalliano_rail_profile_width_mm,
        "%.0f" % scene.metalliano_rail_profile_height_mm,
    ))

    rail_layouts = {
        "under_top": tr("Под столешницей"),
        "centreline": tr("По центру"),
    }
    rail_counts = {
        "single": tr("Одна"),
        "paired": tr("Две симметричные"),
    }
    summary.label(text=tr("Положение связей: %s") % rail_layouts.get(scene.metalliano_rail_layout, scene.metalliano_rail_layout))
    summary.label(text=tr("Количество связей: %s") % rail_counts.get(scene.metalliano_rail_configuration, scene.metalliano_rail_configuration))
    summary.label(text=tr("Отделка металла: %s") % tr({
        "blackened": "Чернёная сталь",
        "raw_steel": "Натуральная сталь",
        "aged_bronze": "Состаренная бронза",
    }.get(scene.metalliano_metal_finish, scene.metalliano_metal_finish)))
    summary.label(text=tr("Отделка древесины: %s") % tr({
        "smoked_oak": "Морёный дуб",
        "natural_oak": "Натуральный дуб",
        "dark_walnut": "Тёмный орех",
    }.get(scene.metalliano_wood_finish, scene.metalliano_wood_finish)))

    validation = layout.box()
    validation.label(text=tr("Проверка параметров"), icon="CHECKMARK")
    errors = []
    for prop_name, definition in SCENE_FLOATS.items():
        value = getattr(scene, prop_name)
        _name, _default, minimum, maximum = definition
        if value < minimum or value > maximum:
            errors.append(SCENE_FLOATS[prop_name][0])
    if errors:
        row = validation.row()
        row.alert = True
        row.label(text=tr("Параметр вне допустимого диапазона: %s") % ", ".join(errors), icon="ERROR")
    else:
        validation.label(text=tr("Проверка диапазонов параметров пройдена."), icon="CHECKMARK")


def draw_wizard_controls(layout, scene):
    step_ids = WIZARD_STEP_IDS
    step = scene.metalliano_wizard_step
    index = step_ids.index(step) if step in step_ids else 0

    header = layout.row(align=True)
    header.label(text=tr("Шаг %d из %d") % (index + 1, len(step_ids)), icon="MOD_BUILD")
    header.prop(scene, "metalliano_wizard_step", text="")

    nav = layout.row(align=True)
    previous = nav.row(align=True)
    previous.enabled = index > 0
    previous.operator("metalliano.wizard_previous", text=tr("Назад"), icon="BACK")
    following = nav.row(align=True)
    following.enabled = index < len(step_ids) - 1
    following.operator("metalliano.wizard_next", text=tr("Далее"), icon="FORWARD")

    stage_box = layout.box()
    stage_box.label(text=tr(WIZARD_STEP_ITEMS[index][1]), icon="PREFERENCES")
    content = stage_box.column(align=True)

    if step == "DIMENSIONS":
        _draw_scene_props(content, scene, (
            "metalliano_length_mm", "metalliano_width_mm",
            "metalliano_height_mm", "metalliano_top_thickness_mm",
        ))

    elif step == "FRAME":
        _draw_scene_props(content, scene, (
            "metalliano_frame_profile_width_mm",
            "metalliano_frame_profile_height_mm",
            "metalliano_frame_side_inset_mm",
            "metalliano_frame_inset_mm",
        ))

    elif step == "CONNECTIONS":
        _draw_scene_props(content, scene, (
            "metalliano_rail_profile_width_mm",
            "metalliano_rail_profile_height_mm",
        ))
        content.prop(scene, "metalliano_rail_layout", text=tr("Расположение"))
        content.prop(scene, "metalliano_show_longitudinal_rails", text=tr("Продольные связи"))
        content.prop(scene, "metalliano_rail_configuration", text=tr("Количество продольных связей"))
        if scene.metalliano_rail_configuration == "paired":
            content.prop(scene, "metalliano_rail_pair_closing_mm", text=tr("Сближение продольных связей, мм"))
        else:
            content.prop(scene, "metalliano_rail_y_offset_mm", text=tr("Смещение связи по ширине, мм"))
        content.prop(scene, "metalliano_rail_z_offset_mm", text=tr("Положение связи по высоте, мм"))
        if scene.metalliano_rail_layout == "centreline":
            content.prop(scene, "metalliano_show_lower_cross_member", text=tr("Нижняя поперечина"))
            if scene.metalliano_show_lower_cross_member:
                content.prop(scene, "metalliano_lower_cross_member_offset_mm", text=tr("Отступ нижней поперечины от низа, мм"))
        content.separator()
        _draw_scene_props(content, scene, (
            "metalliano_joint_plate_thickness_mm",
            "metalliano_joint_plate_width_mm",
            "metalliano_joint_plate_height_mm",
            "metalliano_joint_bolt_diameter_mm",
            "metalliano_joint_bolt_head_diameter_mm",
            "metalliano_mount_plate_thickness_mm",
            "metalliano_mount_plate_length_mm",
            "metalliano_mount_plate_width_mm",
        ))
        content.prop(scene, "metalliano_show_mounting_plates", text=tr("Монтажные пластины"))
        content.prop(scene, "metalliano_show_joint_fasteners", text=tr("Крепёж соединений"))

    elif step == "TABLETOP":
        _draw_scene_props(content, scene, (
            "metalliano_top_edge_radius_mm",
            "metalliano_table_screw_head_diameter_mm",
            "metalliano_foot_pad_diameter_mm",
            "metalliano_foot_pad_height_mm",
        ))
        content.prop(scene, "metalliano_show_table_screws", text=tr("Крепёж столешницы"))
        content.prop(scene, "metalliano_show_foot_pads", text=tr("Регулируемые опоры"))

    elif step == "MATERIALS":
        content.prop(scene, "metalliano_metal_finish", text=tr("Отделка металла"))
        content.prop(scene, "metalliano_wood_finish", text=tr("Отделка древесины"))

    elif step == "REVIEW":
        draw_wizard_review(content, scene)
        if scene.metalliano_spec_json:
            draw_specification(content, scene)
        else:
            content.label(text=tr("После построения здесь появится техническая спецификация."), icon="INFO")
        content.separator()
        content.operator(
            "metalliano.apply_table_parameters",
            text=tr("Применить / Перестроить"),
            icon="FILE_REFRESH",
        )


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


class METALLIANO_OT_wizard_previous(bpy.types.Operator):
    bl_idname = "metalliano.wizard_previous"
    bl_label = "Previous wizard step"

    def execute(self, context):
        scene = context.scene
        index = WIZARD_STEP_IDS.index(scene.metalliano_wizard_step)
        scene.metalliano_wizard_step = WIZARD_STEP_IDS[max(0, index - 1)]
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


class METALLIANO_OT_wizard_next(bpy.types.Operator):
    bl_idname = "metalliano.wizard_next"
    bl_label = "Next wizard step"

    def execute(self, context):
        scene = context.scene
        index = WIZARD_STEP_IDS.index(scene.metalliano_wizard_step)
        scene.metalliano_wizard_step = WIZARD_STEP_IDS[min(len(WIZARD_STEP_IDS) - 1, index + 1)]
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


class METALLIANO_PT_main_panel(bpy.types.Panel):
    bl_label = "Metalliano AI"
    bl_idname = "METALLIANO_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Metalliano"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        layout.label(text=tr("Procedural Scene Builder"), icon="MOD_BUILD")
        layout.prop(scene, "metalliano_scripts_dir", text=tr("Библиотека"))

        row = layout.row(align=True)
        row.prop(scene, "metalliano_script_choice", text=tr("Генератор"))
        row.operator("metalliano.refresh_scripts", text="", icon="FILE_REFRESH")

        is_table_generator = scene.metalliano_script_path.lower().endswith(("industrial_dining_table_v03.py", "industrial_dining_table_v04.py"))
        if is_table_generator:
            draw_wizard_controls(layout, scene)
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
    METALLIANO_OT_wizard_previous,
    METALLIANO_OT_wizard_next,
    METALLIANO_OT_refresh_scripts,
    METALLIANO_OT_check_script,
    METALLIANO_OT_run_script,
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
    _remove_scene_property("metalliano_wizard_step")
    bpy.types.Scene.metalliano_wizard_step = EnumProperty(
        name="Wizard step",
        items=_localized_enum_items("wizard_steps", WIZARD_STEP_ITEMS),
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
        "metalliano_wizard_step",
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
