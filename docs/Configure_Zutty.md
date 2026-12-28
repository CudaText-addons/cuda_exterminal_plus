# Configure Zutty

To configure Zutty, use its built-in configuration options and mode switches, including settings for general appearance, shell/command specification, and font selection.
If you want a persistent setup, the user guide also covers how to save and override persistent configuration.
[tomscii.sig7.se](https://tomscii.sig7.se/zutty/doc/USAGE.html)


## Configuring Zutty

Zutty offers various built-in configuration options that allow users to customize their terminal experience. Below are the key aspects of configuring Zutty.


### General Configuration Options

You can set various options when launching Zutty. Here are some commonly used options:

Option	Description	Default
-altScroll	Alternate scroll mode (arrow keys on alt screen)	false
-autoCopy	Sync primary selection to clipboard	false
-bg <color>	Background color	#000
-fg <color>	Foreground color	#fff
-font <name>	Font name	9x18
-fontsize <size>	Font size (scaled fonts)	16
-geometry	Terminal size (chars)	80x24
-title/-T	Window title	Zutty


### Key Bindings for Actions

Zutty also supports various key bindings for actions, enhancing usability:
Action	Trigger
Scroll half page	Shift+PageUp/Down
Start/Adjust selection	Left/Right mouse button press & hold
Copy selection to clipboard	Ctrl+Shift+C
Paste clipboard	Ctrl+Shift+V


### Persistent Configuration

For a more permanent setup, you can configure Zutty using X resources. Edit the `~/.Xresources` file to include your desired settings, such as:

```ini
Zutty.title: Zutty
Zutty.altSendsEscape: false
Zutty.modifyOtherKeys: 0
Zutty.geometry: 120x45
Zutty.altScroll: true
Zutty.boldColors: true
Zutty.font: LiberationMono
Zutty.fontsize: 14
Zutty.fg: #eeeeee
Zutty.bg: #222222
Zutty.cr: #00dd00
```

After editing, merge the changes with the command:

```sh
xrdb -merge ~/.Xresources
```


### Additional Configuration

Zutty can also be configured through environment variables, which can be set in your shell profile.
Key variables include:

- `DISPLAY`: X display
- `SHELL`: Shell path
- `TERM`: Terminal type (e.g., xterm-256color)

These options provide flexibility in how you use and customize Zutty to fit your workflow.
[ib.bsb.br](https://ib.bsb.br/zutty-cheatsheet/)


To customize Zutty's appearance settings, you can use command-line options, X resources, or environment variables.
For example, you can edit the `~/.Xresources` file to add entries like Zutty.title: My Terminal and then merge changes with `xrdb -merge ~/.Xresources` to apply them.
[ib.bsb.br](https://ib.bsb.br/zutty-cheatsheet/)
[tomscii.sig7.se](https://tomscii.sig7.se/zutty/doc/USAGE.html)


To save and manage persistent configurations in Zutty, users can utilize the Xrdb resource settings to define their preferences, which will be applied each time Zutty starts.
Additionally, users can create custom configurations by using the `-name` option to activate different settings for various instances of Zutty.
[tomscii.sig7.se](https://tomscii.sig7.se/zutty/doc/USAGE.html)
[tartarus.org](https://tartarus.org/~simon/putty-snapshots/htmldoc/Chapter4.html)


Zutty uses a GPU-accelerated OpenGL Compute Shader to render text entirely on graphics hardware, which improves performance and reduces CPU load compared to traditional terminals.
It also supports a wide range of VT terminal protocols (up to VT520) and includes unique features like rectangular text selection for working with vertically split terminals.
[GitHub](https://github.com/deepin-community/zutty)
[babbagefiles.xyz](https://babbagefiles.xyz/terminal-emulator-vtt-features-compatibility/)


---

To display Cyrillic symbols in the window title of Zutty, ensure that you are using a font that supports these characters.
You may need to configure the terminal settings or use a different font that includes Cyrillic support.
Check if the font you are using is compatible with Cyrillic characters.
[tomscii.sig7.se](https://tomscii.sig7.se/zutty/doc/USAGE.html)
[linustechtips.com](https://linustechtips.com/topic/592456-cant-see-russian-letters/)


## Troubleshooting Cyrillic Symbols in Zutty Window Title

If Zutty is not displaying Cyrillic symbols in the window title, follow these steps to resolve the issue.

### Check Font Compatibility

- Ensure that the font you are using supports Cyrillic characters. Not all fonts include these symbols, so selecting a compatible font is crucial.


### Configure Terminal Settings

1. Set the Correct Font:

- Use a font known for its support of Cyrillic characters. The author of Zutty recommends using the "misc-fixed" fonts, which are optimized for readability and generally support a wide range of characters.

2. Adjust Terminal Settings:

- Make sure your terminal settings are configured to use the selected font. This can often be done in the terminal's configuration files or settings menu.

3. Additional Considerations

- If the font is installed but still not displaying correctly, consider creating symbolic links to the font files with names that Zutty can recognize.
This can help the terminal identify and load the correct font files.

By ensuring you have the right font and settings, you should be able to display Cyrillic symbols in the window title of Zutty successfully.

[tomscii.sig7.se](https://tomscii.sig7.se/zutty/doc/USAGE.html)


---

## What fonts support Cyrillic characters for Zutty window titles?

Zutty supports any font that is compatible with the Freetype font library, including monospace fonts that can display Cyrillic characters.
Recommended fonts include misc-fixed fonts, which are known for their readability and support for international characters.
[tomscii.sig7.se](https://tomscii.sig7.se/zutty/doc/USAGE.html)
[Microsoft](https://learn.microsoft.com/en-us/answers/questions/2811495/character-map-program-which-font-covers-cyrillic-c)


To configure Zutty for displaying Cyrillic symbols, ensure you are using a suitable `double-width` font that supports Cyrillic characters and set your locale to `UTF-8`. You may also need to adjust your font settings in the configuration files to include the necessary character sets.

[discussions.unity.com](https://discussions.unity.com/t/the-russian-letters-arent-shown-instead-of-them-blocks-help-please/663036)
[forum.tinycorelinux.net](https://forum.tinycorelinux.net/index.php/topic,6734.10/wap2.html)

---

## Check existed configuration of Zutty

xrdb -query | grep -i zutty

Zutty.altScroll:        true
Zutty.altSendsEscape:   false
Zutty.bg:       #222222
Zutty.boldColors:       true
Zutty.cr:       #00dd00
Zutty.fg:       #eeeeee
Zutty.font:     LiberationMono
Zutty.fontsize: 16
Zutty.geometry: 120x45
Zutty.modifyOtherKeys:  0
Zutty.title:    Zutty