# Skyrim Annotation Add-on User Manual

The **Skyrim Annotation** add-on is a tool designed to easily manage 'Animation Markers (Annotations)' required for Skyrim animation work in Blender.

## Key Features
*   **Long Marker Name Support**: Overcoming Blender's default limit (63 characters), it allows writing and exporting marker text of up to 200 characters or more.
*   **Preset Management**: Save and load frequently used marker sets.
*   **Animmotion Automation**: Automatically generate motion markers based on object location keyframes, or conversely convert markers into location keyframes.
*   **Convenient UI**: Manage the entire list at a glance and reorder markers easily.

---

## UI Interface & Features

The add-on panel is located in the **3D Viewport Sidebar (`N` key) > Marker** tab.

### 1. Custom Preset
This feature allows you to save frequently used marker configurations as text files and apply them to the current action when needed.

*   **Preset 1 / 2 / 3**:
    *   **Import (Button with name)**: Loads markers saved in the corresponding preset file (`Marker_Custom_PresetX.txt`) to the current frame/time.
    *   **Export (Check icon)**: Saves all markers in the current action to the corresponding preset file.
*   **Retarget**:
    *   A slot for managing marker sets specifically for retargeting tasks. Usage is the same as above.

### 2. Animmotion
Tools for handling `animmotion` markers, often used for translation/movement processing in Skyrim.

*   **Location to Marker**:
    *   **Function**: Analyzes the object's **Location Keyframes** and automatically generates markers in the format `animmotion [X] [Y] [Z]` at each keyframe.
    *   **Usage**: Used to convert movement paths animated in Blender into marker data recognized by the Skyrim engine.
*   **Marker to Location**:
    *   **Function**: Reads `animmotion` marker data and converts it into actual **Location Keyframes** for the object.
    *   **Usage**: Useful for converting imported marker data into visual location movement for editing.
*   **Remove**:
    *   **Function**: Batch deletes all markers whose names start with `animmotion`.

### 3. Favorites Marker
A section to quickly add individual markers defined in the `marker_presets.txt` file.

*   **Marker Presets (Dropdown)**: Select one of the markers registered in `marker_presets.txt`. The selected marker is immediately added to the current frame.
*   **Reload (Refresh icon)**: Refreshes the list without restarting Blender if you have modified the `marker_presets.txt` file.
*   **Add**: Adds a new marker with the default name ("NewMarker").
*   **Trash Icon (Remove All)**: Deletes **all markers** in the current action. (Caution: Undo is possible)
*   **Import / Export**:
    *   **Import**: Loads marker data backed up as a text file. (Existing markers will be replaced).
    *   **Export**: Exports all markers in the current action to a text file recorded in time (seconds) units. Used for backup purposes.

### 4. Existing Markers
Displays and manages all markers existing in the current action as a list.

*   **List View**:
    *   Check and select marker names and frame positions.
    *   Press the `X` button on the right to delete individual markers.
    *   **Note**: Modifying the name directly in the list is subject to a 63-character limit. To edit longer names, use the "Full Text" box below.

*   **Full Text**:
    *   An input box that appears at the bottom when you select a marker in the list.
    *   **Function**: Freely edit long marker names without the 63-character limit. Edits here are automatically reflected in the list.
    *   **Enable Full Text Editing Button**: Appears when you select a marker created with an older version of the add-on or another tool. Clicking this once initializes the data for that marker, enabling long text editing.

### 5. Shortcuts
*   **Ctrl + ↑ (Up Arrow)**: Move the selected marker up in the list (Reorder).
*   **Ctrl + ↓ (Down Arrow)**: Move the selected marker down in the list (Reorder).
