bl_info = {
    "name": "Skyrim Annotation",
    "author": "Smooth",
    "version": (1, 2),
    "blender": (5, 1, 0),
    "location": "View3D > UI > Marker",
    "description": "Add and manage animmotion markers with preset and import/export support",
    "category": "Animation",
}

import bpy
import os

marker_presets = []

# --------------------------------------------------------------
# 📦 Data Storage for Long Strings
# --------------------------------------------------------------
class ActionMarkerLongString(bpy.types.PropertyGroup):
    frame: bpy.props.IntProperty()
    full_text: bpy.props.StringProperty(name="Full Text", default="", update=lambda s, c: update_marker_name(s, c))

def update_marker_name(self, context):
    obj = context.object
    if obj and obj.animation_data and obj.animation_data.action:
        action = obj.animation_data.action
        for m in action.pose_markers:
            # Match by frame (best effort)
            if m.frame == self.frame:
                new_name = self.full_text[:63] if len(self.full_text) > 63 else self.full_text
                if m.name != new_name:
                    m.name = new_name
                return

def get_storage_item(action, marker, create=False):
    found = None
    for item in action.marker_long_strings:
        if item.frame == marker.frame:
            # If we have multiple, try to match name prefix?
            if item.full_text.startswith(marker.name.strip()[:60]):
                 return item
            found = item
    
    if found:
        return found
        
    if create:
        item = action.marker_long_strings.add()
        item.frame = marker.frame
        item.full_text = marker.name
        return item
    return None

def set_marker_text(action, marker, text):
    # Update marker name (truncated)
    trunc_name = text[:63] if len(text) > 63 else text
    if marker.name != trunc_name:
        marker.name = trunc_name
    
    # Update storage
    item = get_storage_item(action, marker, create=True)
    if item.full_text != text:
        item.full_text = text
    item.frame = marker.frame 

def get_marker_text(action, marker):
    item = get_storage_item(action, marker)
    if item:
        return item.full_text
    return marker.name


# --------------------------------------------------------------
# 🔧 FPS helper (avoid _RestrictContext at registration time)
# --------------------------------------------------------------
def get_fps(context):
    try:
        return context.scene.render.fps
    except Exception:
        if bpy.data.scenes:
            return bpy.data.scenes[0].render.fps
        return 30


# --------------------------------------------------------------
# 🔄 Force Update Editors
# --------------------------------------------------------------
def force_update_context(context):
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type in ['DOPESHEET_EDITOR', 'VIEW_3D', 'TIMELINE']:
                area.tag_redraw()


# --------------------------------------------------------------
# 📄 Load marker presets
# --------------------------------------------------------------
def load_marker_presets():
    global marker_presets
    marker_presets.clear()

    try:
        filepath = bpy.data.filepath
    except AttributeError:
        # Happens during addon registration if restricted
        filepath = ""

    if not filepath:
        marker_presets.append(('None', 'Save the blend file first', ''))
        return

    preset_path = bpy.path.abspath("//marker_presets.txt")
    if os.path.exists(preset_path):
        with open(preset_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            marker_presets.extend([(line.strip(), line.strip(), "") for line in lines if line.strip()])
    else:
        marker_presets.append(('None', 'No marker_presets.txt found', ''))



# --------------------------------------------------------------
# 📄 Custom Preset
# --------------------------------------------------------------
class ACTIONMARKER_OT_ImportPresetFile(bpy.types.Operator):
    bl_idname = "actionmarker.import_custom_preset"
    bl_label = "Import Custom Preset"
    bl_description = "Import markers from a text file and apply them to the current action"

    filename: bpy.props.StringProperty()

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        filepath = bpy.path.abspath(f"//{self.filename}")
        if not os.path.exists(filepath):
            self.report({'ERROR'}, f"File not found: {self.filename}")
            return {'CANCELLED'}

        fps = get_fps(context)
        added = 0
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    try:
                        parts = line.strip().split(maxsplit=1)
                        if len(parts) != 2:
                            continue
                        frame_or_time, name = parts

                        # Determine if it's time-based or frame-based
                        if "." in frame_or_time:
                            # Time based: relative to start frame
                            frame = context.scene.frame_start + round(float(frame_or_time) * fps)
                        else:
                            frame = int(frame_or_time)

                        marker = action.pose_markers.new(name=name.strip())
                        marker.frame = int(frame)
                        set_marker_text(action, marker, name.strip())
                        added += 1
                    except Exception as e:
                        print(f"[Preset Import Error] {line.strip()} → {e}")

        self.report({'INFO'}, f"{added} markers imported: {self.filename}")
        return {'FINISHED'}


# --------------------------------------------------------------
# 📄 Save Custom Preset
# --------------------------------------------------------------
class ACTIONMARKER_OT_ExportToCustomPreset(bpy.types.Operator):
    bl_idname = "actionmarker.export_custom_preset"
    bl_label = "Save Preset"
    bl_description = "Save current markers to a preset text file"

    filename: bpy.props.StringProperty()

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        fps = get_fps(context)
        filepath = bpy.path.abspath(f"//{self.filename}")
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                start_frame = context.scene.frame_start
                for marker in action.pose_markers:
                    time = (marker.frame - start_frame) / fps
                    raw_name = get_marker_text(action, marker)
                    clean_name = ' '.join(raw_name.strip().split())
                    f.write(f"{time:.6f} {clean_name}\n")
            self.report({'INFO'}, f"{len(action.pose_markers)} markers saved: {self.filename}")
        except Exception as e:
            self.report({'ERROR'}, f"Failed to save file: {e}")
            return {'CANCELLED'}
        return {'FINISHED'}

# --------------------------------------------------------------
# 📌 Add Marker
# --------------------------------------------------------------
class ACTIONMARKER_OT_Add(bpy.types.Operator):
    bl_idname = "actionmarker.add"
    bl_label = "Add Marker"
    bl_description = "Add a new marker at the current frame"

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if action:
            marker = action.pose_markers.new(name="NewMarker")
            marker.frame = context.scene.frame_current
            set_marker_text(action, marker, "NewMarker")
            force_update_context(context)
        return {'FINISHED'}


# --------------------------------------------------------------
# ✅ Apply preset directly from dropdown
# --------------------------------------------------------------
class ACTIONMARKER_OT_ApplyPresetDirect(bpy.types.Operator):
    bl_idname = "actionmarker.apply_preset_direct"
    bl_label = "Apply Preset to Frame"
    bl_description = "Apply the selected preset from dropdown directly to the current frame"

    def execute(self, context):
        preset_name = context.scene.marker_preset_enum
        action = context.object.animation_data.action if context.object.animation_data else None
        if action and preset_name and preset_name != 'None':
            marker = action.pose_markers.new(name=preset_name)
            marker.frame = context.scene.frame_current
            set_marker_text(action, marker, preset_name)
            self.report({'INFO'}, f"Marker '{preset_name}' applied")
            force_update_context(context)
        return {'FINISHED'}



# --------------------------------------------------------------
# 🧹 Remove Marker
# --------------------------------------------------------------
class ACTIONMARKER_OT_Remove(bpy.types.Operator):
    bl_idname = "actionmarker.remove"
    bl_label = "Remove Marker"
    bl_description = "Remove selected marker"

    name: bpy.props.StringProperty()
    frame: bpy.props.IntProperty()

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if action:
            # 이름과 프레임이 모두 일치하는 마커만 삭제
            for marker in action.pose_markers:
                if marker.name == self.name and marker.frame == self.frame:
                    action.pose_markers.remove(marker)
                    break
        
        force_update_context(context)
        return {'FINISHED'}


# --------------------------------------------------------------
# 📤 Export Markers (time-based)
# --------------------------------------------------------------
class ACTIONMARKER_OT_ExportMarkers(bpy.types.Operator):
    bl_idname = "actionmarker.export_markers"
    bl_label = "Export Markers"
    bl_description = "Export current action markers in time-based format"

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        fps = get_fps(context)
        filename = f"{action.name}.txt"
        filepath = bpy.path.abspath(f"//{filename}")

        # 씬의 시작 프레임을 기준으로 보정
        start_frame = context.scene.frame_start

        with open(filepath, 'w', encoding='utf-8') as f:
            for marker in action.pose_markers:
                frame_offset = marker.frame - start_frame
                time = frame_offset / fps
                raw_name = get_marker_text(action, marker)
                clean_name = ' '.join(raw_name.strip().split())
                f.write(f"{time:.6f} {clean_name}\n")

        self.report({'INFO'}, f"{len(action.pose_markers)} markers exported: {filename}")
        return {'FINISHED'}


# --------------------------------------------------------------
# 📥 Import Markers (Time → Frame)
# --------------------------------------------------------------
class ACTIONMARKER_OT_ImportMarkers(bpy.types.Operator):
    bl_idname = "actionmarker.import_markers"
    bl_label = "Import Markers"
    bl_description = "Import markers from file matching current action name"

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        fps = get_fps(context)
        filename = f"{action.name}.txt"
        filepath = bpy.path.abspath(f"//{filename}")

        if not os.path.exists(filepath):
            self.report({'ERROR'}, f"File not found: {filename}")
            return {'CANCELLED'}

        for marker in list(action.pose_markers):
            action.pose_markers.remove(marker)

        # 씬의 시작 프레임을 기준으로 보정
        start_frame = context.scene.frame_start

        added = 0
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    try:
                        parts = line.strip().split(maxsplit=1)
                        if len(parts) != 2:
                            continue
                        time_str, name = parts
                        frame_offset = round(float(time_str) * fps)
                        frame = int(start_frame) + frame_offset
                        marker = action.pose_markers.new(name=name.strip())
                        marker.frame = frame
                        set_marker_text(action, marker, name.strip())
                        added += 1
                    except Exception as e:
                        print(f"[Marker Import Error] {line.strip()} → {e}")

        self.report({'INFO'}, f"{added} markers imported (existing markers removed): {filename}")
        return {'FINISHED'}


# --------------------------------------------------------------
# 📍 Location → Marker Conversion
# --------------------------------------------------------------
class ACTIONMARKER_OT_GenerateAnimmotion(bpy.types.Operator):
    bl_idname = "actionmarker.generate_animmotion"
    bl_label = "Location to Marker"
    bl_description = "Generate animmotion markers at frames where the object has location keyframes"

    def execute(self, context):
        obj = context.object
        action = obj.animation_data.action if obj and obj.animation_data else None
        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        # 1) 오브젝트 location FCurve에서 키프레임 프레임 수집
        def get_all_fcurves(act):
            # Blender 5.1+ Layered Action Support
            if hasattr(act, "layers"):
                for layer in act.layers:
                    if hasattr(layer, "fcurves"):
                        yield from layer.fcurves
                    if hasattr(layer, "strips"):
                        for strip in layer.strips:
                            if hasattr(strip, "fcurves"):
                                yield from strip.fcurves
                            elif hasattr(strip, "channelbags"):
                                for bag in strip.channelbags:
                                    if hasattr(bag, "fcurves"):
                                        yield from bag.fcurves
                            elif hasattr(strip, "action") and strip.action:
                                if hasattr(strip.action, "fcurves"):
                                    yield from strip.action.fcurves
            # Legacy or Flat Action
            elif hasattr(act, "fcurves"):
                yield from act.fcurves

        fcurves = [fc for fc in get_all_fcurves(action)
                   if fc.data_path == "location" and fc.array_index in (0, 1, 2)]

        key_frames = set()
        for fc in fcurves:
            for kp in fc.keyframe_points:
                # kp.co[0]가 프레임(실수 가능) → 반올림 정수 프레임으로
                key_frames.add(int(round(kp.co[0])))

        if not key_frames:
            self.report({'INFO'}, "No location keyframes found on the object. No markers generated.")
            return {'CANCELLED'}

        key_frames = sorted(key_frames)

        # 2) 기존 animmotion 마커 제거
        removed = 0
        for m in list(action.pose_markers):
            if m.name.lower().startswith("animmotion"):
                action.pose_markers.remove(m)
                removed += 1

        # 3) 각 키프레임 프레임에서 위치를 평가해 마커 생성
        scene = context.scene
        added = 0
        for f in key_frames:
            try:
                scene.frame_set(f)
            except:
                # 프레임 범위 밖이면 스킵
                continue
            loc = obj.location
            text = f"animmotion {loc.x:.3f} {loc.y:.3f} {loc.z:.3f}"
            m = action.pose_markers.new(name=text)
            m.frame = f
            set_marker_text(action, m, text)
            added += 1

        self.report({'INFO'}, f"Generated {added} animmotion markers from location keyframes (removed {removed})")
        return {'FINISHED'}


# --------------------------------------------------------------
# 📍 Marker → Location Keyframes
# --------------------------------------------------------------
class ACTIONMARKER_OT_ApplyAnimmotion(bpy.types.Operator):
    bl_idname = "actionmarker.apply_animmotion"
    bl_label = "Marker to Location"
    bl_description = "Apply location keyframes from animmotion markers"

    def execute(self, context):
        obj = context.object
        action = obj.animation_data.action if obj and obj.animation_data else None

        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        applied_count = 0
        for marker in action.pose_markers:
            name = get_marker_text(action, marker).strip()
            if name.lower().startswith("animmotion"):
                try:
                    parts = name.split()
                    if len(parts) != 4:
                        raise ValueError("Format error: animmotion X Y Z")
                    _, x, y, z = parts
                    obj.location = (float(x), float(y), float(z))
                    obj.keyframe_insert(data_path="location", frame=marker.frame)
                    applied_count += 1
                except Exception as e:
                    print(f"Error: {name} → {e}")

        self.report({'INFO'}, f"Applied {applied_count} location keyframes")
        return {'FINISHED'}


# --------------------------------------------------------------
# 🧽 Remove Animmotion Markers
# --------------------------------------------------------------
class ACTIONMARKER_OT_RemoveAnimmotion(bpy.types.Operator):
    bl_idname = "actionmarker.remove_animmotion"
    bl_label = "Remove Animmotion"
    bl_description = "Remove all markers starting with 'animmotion'"

    def execute(self, context):
        obj = context.object
        action = obj.animation_data.action if obj and obj.animation_data else None

        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        removed = []
        for m in action.pose_markers:
            name = get_marker_text(action, m)
            if name.lower().startswith("animmotion"):
                removed.append(m)
        
        for m in removed:
            action.pose_markers.remove(m)

        self.report({'INFO'}, f"Removed {len(removed)} animmotion markers")
        force_update_context(context)
        return {'FINISHED'}


# --------------------------------------------------------------
# 🧽 Remove All Markers
# --------------------------------------------------------------
class ACTIONMARKER_OT_RemoveAllMarkers(bpy.types.Operator):
    bl_idname = "actionmarker.remove_all"
    bl_label = ""
    bl_description = "Remove all markers"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        action = context.object.animation_data.action if context.object.animation_data else None
        if not action:
            self.report({'WARNING'}, "No Action Found")
            return {'CANCELLED'}

        count = len(action.pose_markers)
        for marker in list(action.pose_markers):
            action.pose_markers.remove(marker)

        self.report({'INFO'}, f"Removed {count} markers")
        force_update_context(context)
        return {'FINISHED'}


# --------------------------------------------------------------
# 🔄 Reload Presets
# --------------------------------------------------------------
class ACTIONMARKER_OT_ReloadPresets(bpy.types.Operator):
    bl_idname = "actionmarker.reload_presets"
    bl_label = "Reload Presets"
    bl_description = "Reload marker presets from file"

    def execute(self, context):
        load_marker_presets()
        self.report({'INFO'}, "Marker presets reloaded")
        return {'FINISHED'}


# --------------------------------------------------------------
# 🧭 UI Panel
# --------------------------------------------------------------
# --------------------------------------------------------------
# 📋 UI List
# --------------------------------------------------------------
class ACTIONMARKER_UL_MarkerList(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        # item is the pose_marker
        row = layout.row(align=True)
        split = row.split(factor=0.6)
        
        split.prop(item, "name", text="", emboss=False)
        
        sub = split.split(factor=0.7)
        sub.prop(item, "frame", text="", emboss=False)
        
        op = sub.operator("actionmarker.remove", text="", icon="X", emboss=False)
        op.name = item.name
        op.frame = item.frame


# --------------------------------------------------------------
# 🔃 Move Marker (Reorder)
# --------------------------------------------------------------
class ACTIONMARKER_OT_MoveMarker(bpy.types.Operator):
    bl_idname = "actionmarker.move_marker"
    bl_label = "Move Marker"
    bl_description = "Move selected marker up or down"
    
    direction: bpy.props.EnumProperty(items=[('UP', 'Up', ''), ('DOWN', 'Down', '')])

    def execute(self, context):
        scene = context.scene
        obj = context.object
        if not obj or not obj.animation_data or not obj.animation_data.action:
            return {'CANCELLED'}
        
        action = obj.animation_data.action
        index = scene.marker_index
        total = len(action.pose_markers)

        if index < 0 or index >= total:
            return {'CANCELLED'}
        
        target_index = index - 1 if self.direction == 'UP' else index + 1
        
        if target_index < 0 or target_index >= total:
            return {'CANCELLED'}
            
        # 1. Copy all data
        markers_data = []
        for m in action.pose_markers:
            markers_data.append({
                'name': m.name,
                'frame': m.frame,
                'select': m.select,
                'camera': m.camera,
                'full_message': get_marker_text(action, m)
            })
            
        # 2. Swap
        markers_data[index], markers_data[target_index] = markers_data[target_index], markers_data[index]
        
        # 3. Clear and Recreate
        # Fix: pose_markers does not have .clear(), remove individually
        for marker in list(action.pose_markers):
            action.pose_markers.remove(marker)
        
        for data in markers_data:
            new_m = action.pose_markers.new(name=data['name'])
            new_m.frame = data['frame']
            new_m.select = data['select']
            if data['camera']:
                new_m.camera = data['camera']
            if 'full_message' in data:
                set_marker_text(action, new_m, data['full_message'])
            
        # 4. Update Index
        scene.marker_index = target_index
        
        # 5. Force UI Update
        force_update_context(context)
        
        return {'FINISHED'}


# --------------------------------------------------------------
# 🆕 Initialize Storage Item (for existing markers)
# --------------------------------------------------------------
class ACTIONMARKER_OT_InitStorageItem(bpy.types.Operator):
    bl_idname = "actionmarker.init_storage_item"
    bl_label = "Enable Full Text"
    bl_description = "Initialize full text storage for this marker"

    def execute(self, context):
        obj = context.object
        if obj and obj.animation_data and obj.animation_data.action:
            action = obj.animation_data.action
            idx = context.scene.marker_index
            if 0 <= idx < len(action.pose_markers):
                marker = action.pose_markers[idx]
                # This will create and initialize it
                get_storage_item(action, marker, create=True)
                force_update_context(context)
        return {'FINISHED'}


# --------------------------------------------------------------
# 🧭 UI Panel
# --------------------------------------------------------------
class ACTIONMARKER_PT_Panel(bpy.types.Panel):
    bl_label = "Action Markers"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Marker'

    def draw(self, context):
        layout = self.layout
        obj = context.object

        if not obj or not obj.animation_data or not obj.animation_data.action:
            layout.label(text="No Action Found")
            return

        # -----------------------------
        # 📦 Custom Preset Box
        # -----------------------------
        box = layout.box()
        box.label(text="Custom Preset:")

        row = box.row(align=True)
        sub1 = row.row(align=True)
        sub1.operator("actionmarker.import_custom_preset", text="Preset 1").filename = "Marker_Custom_Preset1.txt"
        sub1.operator("actionmarker.export_custom_preset", text="", icon="FILE_TICK").filename = "Marker_Custom_Preset1.txt"
        row.separator(factor=1.0)

        sub2 = row.row(align=True)
        sub2.operator("actionmarker.import_custom_preset", text="Preset 2").filename = "Marker_Custom_Preset2.txt"
        sub2.operator("actionmarker.export_custom_preset", text="", icon="FILE_TICK").filename = "Marker_Custom_Preset2.txt"

        row = box.row(align=True)
        sub3 = row.row(align=True)
        sub3.operator("actionmarker.import_custom_preset", text="Preset 3").filename = "Marker_Custom_Preset3.txt"
        sub3.operator("actionmarker.export_custom_preset", text="", icon="FILE_TICK").filename = "Marker_Custom_Preset3.txt"

        row.separator(factor=1.3)
        sub4 = row.row(align=True)
        sub4.operator("actionmarker.import_custom_preset", text="Retarget").filename = "Marker_Custom_Preset4.txt"
        sub4.operator("actionmarker.export_custom_preset", text="", icon="FILE_TICK").filename = "Marker_Custom_Preset4.txt"

        box.separator(factor=0.3)
        layout.separator(factor=1.2)

        # -----------------------------
        # 📦 Animmotion Box
        # -----------------------------
        box = layout.box()
        box.label(text="Animmotion:")

        row = box.row(align=True)
        row.operator("actionmarker.generate_animmotion", text="Location to Marker", icon="ARMATURE_DATA")
        row.operator("actionmarker.apply_animmotion", text="Marker to Location", icon="GREASEPENCIL")

        row = box.row()
        row.operator("actionmarker.remove_animmotion", text="Remove")
        box.separator(factor=0.3)

        layout.separator(factor=1.2)

        # -----------------------------
        # 📦 Favorites Marker Box
        # -----------------------------
        box = layout.box()
        box.label(text="Favorites Marker:", icon="FUND")

        row = box.row(align=True)
        if marker_presets:
            row.prop(context.scene, "marker_preset_enum", text="", expand=False)
        else:
            row.label(text="No marker_presets.txt found")
        
        row.operator("actionmarker.reload_presets", text="", icon="FILE_REFRESH")

        row = box.row(align=True)
        split = row.split(factor=0.9)
        split.operator("actionmarker.add", text="Add", icon="ADD")
        split.operator("actionmarker.remove_all", text="", icon="TRASH")

        row = box.row()
        row.operator("actionmarker.import_markers", text="Import", icon="IMPORT")
        row.operator("actionmarker.export_markers", text="Export", icon="EXPORT")
        box.separator(factor=0.3)

        # -----------------------------
        # 📋 Existing Markers List
        # -----------------------------
        box = layout.box()
        box.label(text="Existing Markers:")

        action = obj.animation_data.action
        
        # UIList
        row = box.row()
        row.template_list("ACTIONMARKER_UL_MarkerList", "", action, "pose_markers", context.scene, "marker_index", rows=5)
        
        # [NEW] Full Text Editor
        if len(action.pose_markers) > 0 and context.scene.marker_index < len(action.pose_markers):
            idx = context.scene.marker_index
            marker = action.pose_markers[idx]
            
            # Sync / Get item
            item = get_storage_item(action, marker, create=False)
            
            box = layout.box()
            row = box.row()
            
            if item:
                # Sync frame just in case
                if item.frame != marker.frame:
                     item.frame = marker.frame
                
                # Split for better layout: 20% label, 80% input
                split = row.split(factor=0.2)
                split.label(text="Full Text:")
                split.prop(item, "full_text", text="")
            else:
                row.label(text="Full Text:")
                row.operator("actionmarker.init_storage_item", text="Enable Full Text Editing", icon="TEXT")


# --------------------------------------------------------------
# Registration
# --------------------------------------------------------------
classes = [
    ACTIONMARKER_OT_Add,
    ACTIONMARKER_OT_ApplyPresetDirect,
    ACTIONMARKER_OT_Remove,
    ACTIONMARKER_OT_ExportMarkers,
    ACTIONMARKER_OT_ImportMarkers,
    ACTIONMARKER_OT_GenerateAnimmotion,
    ACTIONMARKER_OT_ApplyAnimmotion,
    ACTIONMARKER_OT_RemoveAnimmotion,
    ACTIONMARKER_UL_MarkerList,
    ACTIONMARKER_PT_Panel,
    ACTIONMARKER_OT_MoveMarker,
    ACTIONMARKER_OT_InitStorageItem, # [NEW]
    ACTIONMARKER_OT_ImportPresetFile,
    ACTIONMARKER_OT_ExportToCustomPreset,
    ACTIONMARKER_OT_RemoveAllMarkers,
    ACTIONMARKER_OT_ReloadPresets,
    ActionMarkerLongString, # [NEW]
]

addon_keymaps = []

@bpy.app.handlers.persistent
def load_handler(dummy):
    load_marker_presets()

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    
    # Load presets safely (try/except handles restriction)
    load_marker_presets()
    
    # Add handler to reload when opening files
    bpy.app.handlers.load_post.append(load_handler)

    bpy.types.Scene.marker_preset_enum = bpy.props.EnumProperty(
        name="Marker Presets",
        items=lambda self, ctx: marker_presets,
        update=lambda self, ctx: bpy.ops.actionmarker.apply_preset_direct()
    )
    
    bpy.types.Scene.marker_index = bpy.props.IntProperty(name="Marker Index", default=0)
    
    # [NEW] Register Collection
    bpy.types.Action.marker_long_strings = bpy.props.CollectionProperty(type=ActionMarkerLongString)

    # Keymaps
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc:
        km = kc.keymaps.new(name='Screen', space_type='EMPTY') # Global in Screen context
        
        # Ctrl + Up
        kmi = km.keymap_items.new("actionmarker.move_marker", 'UP_ARROW', 'PRESS', ctrl=True)
        kmi.properties.direction = 'UP'
        addon_keymaps.append((km, kmi))
        
        # Ctrl + Down
        kmi = km.keymap_items.new("actionmarker.move_marker", 'DOWN_ARROW', 'PRESS', ctrl=True)
        kmi.properties.direction = 'DOWN'
        addon_keymaps.append((km, kmi))

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    
    if load_handler in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(load_handler)

    del bpy.types.Scene.marker_preset_enum
    del bpy.types.Scene.marker_index
    del bpy.types.Action.marker_long_strings
    
    # Remove Keymaps
    for km, kmi in addon_keymaps:
        km.keymap_items.remove(kmi)
    addon_keymaps.clear()


if __name__ == "__main__":
    register()
