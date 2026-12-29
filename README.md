# ExTerminalPlus

Advantages over Terminal+ plugin:

- `ExTerminal` tries to mimic real interactive terminal behaviour.
That means that you can use apps like nano/vim/htop/python inside it.

# Commands in "Plugins / ExTerminalPlus" menu:

- New terminal
- Close all terminals
- Run selection from editor
- Run current file
- Toggle focus terminal/editor
- CD to current file's directory

# Configuration file

Menu item "Options / Settings-plugins / ExTerminalPlus / Config" opens JSON config `settings/cuda_exterminal_plus.json`.
Legacy `plugins.ini` `[exterminal_plus]` section is also read for backward compatibility.

Setting               | Possible values               | Description
----------------------|-------------------------------|----------------------------
shell_unix            | bash, fish, zsh, kitty, zutty | shell to execute on Linux
shell_macos           | bash                          | shell to execute on macOS (default: bash)
shell_windows         | cmd.exe, powershell           | shell to execute on Windows
codepage_windows      | auto, 850, 866, 65001         | Windows console code page. `auto`: Win10/11 uses UTF-8 (65001); Win7/8 uses 65001 for PowerShell and detected OEM code page for cmd.exe (e.g. 866 in Russian locale, 850 otherwise). The value is reflected in `exterminal.json` and can be switched from the sidebar ExTerminal menu.
colors                | false,true                    | enable terminal colors. (slows down terminal. will be optimized in the future.)
esc_focuses_editor    | false,true                    | focus editor by pressing ESC key instead of sending it to terminal. Disabled by default. <br> Hint: Ctrl+[ key sends ESC code to the terminal, you can use it instead of ESC key
show_caption          | false,true                    | show terminal header (title)
themed                | false,true                    | use theme colors
ctrl_c                | false,true                    | enable Ctrl+C (copy) in terminal
ctrl_x                | false,true                    | enable Ctrl+X (cut) in terminal
ctrl_v                | false,true                    | enable Ctrl+V (paste) in terminal

Notes for Windows:
- Active console code page is detected via WinAPI `GetConsoleOutputCP()` (OEM code page).
- `cmd.exe` can use OEM code pages like 850 or 866 (DOS Cyrillic, Russian locale) or UTF-8 65001.
- Code page can be switched from the ExTerminal sidebar icon menu; the selection is saved to `exterminal_plus.json` and applied to new terminals (and best-effort to the active terminal).
