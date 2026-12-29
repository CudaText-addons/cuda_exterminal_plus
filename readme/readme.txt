ExTerminal Plus Plugin for CudaText
============================

Current Version: 2026.12.29
Last Updated: December 2026

Project Status: ACTIVE - All core features implemented and tested

------------

DESCRIPTION
------------

ExTerminal Plus is a terminal widget/plugin for CudaText that provides
an embedded terminal emulator with full interactivity.
It mimics real terminal behavior, allowing you to run interactive apps
like nano, vim, htop, python, etc.

The plugin resides in the bottom panel of CudaText and supports multiple
terminals, tabbed interface, and various configuration options.

------------

KEY FEATURES
------------

▌ Terminal Management
  • Create new terminals (new_terminal_tab)
  • Close all terminals (close_all)
  • Close individual terminals
  • Toggle focus between terminal and editor (toggle_focus)
  • Terminal numbering 1..4 (reuses free numbers, never exceeds TERMINALS_LIMIT=4)

▌ Shell Support
  • Linux: bash, fish, zsh, kitty, zutty
  • Windows: cmd.exe, powershell
  • Shell selection per OS via sidebar menu
  • Code page configuration for Windows (auto, 850, 866, 65001)
  • Zutty external terminal support with X resources

▌ Appearance & Styling
  • Terminal header bar (show_caption)
  • Themed colors (themed)
  • Custom color support (colors/color options)
  • ESC key focuses editor (esc_focuses_editor)
  • Started icon: red-outlined chevron badge (ex_terminal_0.png)
  • Terminal badges: numbered 1..4, never enumerated on start button

▌ Icon System
  • Started icon: icons/ex_terminal_0.png (red outline + chevron >, no numeric 0)
  • Inactive: ex_terminal_N.png (pre-generated) or ex_terminal_nN.png (generated)
  • Active: ex_terminal_active_N.png (pre-generated) or ex_terminal_active_nN.png (generated)
  • Optional: ex_terminal_hilite_N.png
  • All generated icons live in cuda_exterminal_plus/icons/
  • Legacy names accepted for backward compatibility

▌ Bottom Panel Icon
  • Right-click context menu: New terminal, Close all terminals, Shell selection,
    Code page, Configuration
  • Main button shows started icon when no terminals, numbered active icon when terminals exist
  • Hints: "ExTerminal", "ExTerminal (active N of M)", "ExTerminal (1 terminal)"

▌ Debug Mode
  • DEBUG = 0/1 in terminal.py and __init__.py
  • _log() function writes to CudaText status bar
  • DEBUG_FEED, DEBUG_READ, DEBUG_PLAYBACK flags
  • Debug output logs icon selection conditions

------------

CONFIGURATION
------------

Configuration is via JSON file: settings/exterminal.json (legacy plugins.ini supported)

```json
{
  "colors": true,
  "esc_focuses_editor": false,
  "show_caption": true,
  "themed": true,
  "ctrl_c": false,
  "ctrl_x": false,
  "ctrl_v": false,
  "color": true,
  "shell_unix": "bash",
  "shell_macos": "bash",
  "shell_windows": "cmd.exe",
  "codepage_windows": "auto"
}
```

[Boolean options - must be false or true]
  • colors          - enable terminal full color theme (disabled by default)
    * Controls the complete color palette and theming system
  • color           - enable basic ANSI color support (disabled by default)
    * Controls minimal color features like ls --color=auto behavior
  • esc_focuses_editor - focus editor by pressing ESC key
  • show_caption    - show terminal header bar
  • themed          - use theme colors
  • ctrl_c          - enable Ctrl+C copy hotkey
  • ctrl_x          - enable Ctrl+X cut hotkey
  • ctrl_v          - enable Ctrl+V paste hotkey

[String options]
  • shell_unix     - shell on Linux: bash, fish, zsh, kitty, zutty
  • shell_macos    - shell on macOS
  • shell_windows  - shell on Windows: cmd.exe, powershell
  • codepage_windows - Windows console code page: auto, 850, 866, 65001

[JSON config location]
  • ~/.config/cudatext/py/cuda_exterminal_plus/cuda_exterminal_plus.json
  • ~/.config/cudatext/py/cuda_exterminal_plus/lang/ru_RU/cuda_exterminal_plus.po (Russian translation)

------------

COMMANDS
------------

From CudaText menu (Plugins / ExTerminalPlus):
  • New terminal          - Create new terminal tab
  • Close all terminals   - Close all terminals, switch to Console
  • Run selection from editor - Run selected text in terminal
  • Run current file      - Run current file in terminal
  • Toggle focus terminal/editor - Focus terminal or editor
  • CD to current file's directory - Change to current file's directory

Sidebar icon right-click menu:
  • New terminal
  ---
  • Close all terminals  (separator before and after)
  ---
  • Shell selection (per OS)
  • Code page (Windows)
  • Configuration
  • (Zutty menu entries hidden per user request)

------------

ICON SYSTEM
------------

Started icon (terminal 0 - permanent, never enumerated):
  • icons/ex_terminal_0.png
  • Red outlined frame + chevron badge ">"
  • Never shows numeric "0" label

Terminal badges (1..4):
  • ex_terminal_N.png / ex_terminal_active_N.png (pre-generated in icons/)
  • ex_terminal_nN.png / ex_terminal_active_nN.png (generated via Pillow)
  • Numbers stay in 1..4 range, reusing free numbers after close

Icon naming priority:
  1. Pre-generated files in icons/ folder
  2. Generated files in icons/ folder  
  3. Legacy files in plugin root (ex_terminal.png, ex_terminal_active.png)
  4. Default fallbacks

------------

RECENT IMPROVEMENTS (2026)
--------------------------

• Started icon (terminal 0): red-outlined chevron badge, never enumerated
• Terminal badges start at 1 and stay 1..4 via _next_terminal_number()
• _next_terminal_number() reuses free numbers, limits to 1..4
• Close button: 22×22 square, X symbol (×), top-right anchored
• Header bar: 24 px tall with proper margins
• Close button does not overlap right scroll bar
• Zutty external terminal: one window per activation, debounce guard
• After zutty exit: bottom panel hides, no empty area left
• _toggle_color() toggles both opt_color AND opt_colors
• Sidebar: "Close all terminals" with separators
• Debug mode: log icon selection conditions
• 31 unit tests passing
• Pylint fixes: C0321, C0325, E1101, W0612, W0106, W0125, R1732, etc.

------------

KNOWN ISSUES / CAVEATS
--------------------

• Restart/reload CudaText required after code changes
• Plugin not reloadable hot-swapping (full CudaText restart needed)
• Cached imagelist indices may need fresh process
• Zutty configuration entries commented out (per user request)
• Russian language pack: cuda_exterminal_plus/lang/ru_RU/cuda_exterminal_plus.po

------------

DEBUG MODE
------------

Enable debug logging:
  • Terminal: Terminal.DEBUG = 1
  • Module: __init__.py DEBUG = 1
  • _log() function writes to CudaText status bar

Debug output shows:
  • Icon selection: active tries ex_terminal_active_N.png first
  • Inactive tries ex_terminal_N.png first
  • Generated vs pre-generated file paths
  • _bottompanel_icon_index() cache operations

To enable: Set DEBUG = 1 in either terminal.py or __init__.py, then restart CudaText.

------------

LICENSE
--------

MIT License - see project repository for details

------------

AUTHOR
--------

veksha (https://github.com/veksha/cuda_exterminal)
ashed (https://github.com/ashed/cuda_exterminal_plus)

------------

REPORT ISSUES
------------

GitHub: https://github.com/ashed/cuda_exterminal_plus

------------

For full configuration options, see the JSON config file or run
"Options / Settings-plugins / ExTerminalPlus / Config" from CudaText menu.
