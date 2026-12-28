"""ExTerminal terminal widget/session implementation."""
# pylint: disable=wildcard-import,unused-wildcard-import,relative-beyond-top-level,invalid-name,global-statement,too-many-instance-attributes,too-many-public-methods,too-many-locals,too-many-branches,too-many-statements,too-many-return-statements,broad-exception-caught,consider-using-f-string,import-outside-toplevel,missing-function-docstring,missing-class-docstring,line-too-long,unused-argument,too-many-arguments,wrong-import-position,wrong-import-order,multiple-imports,too-many-lines,unnecessary-pass,attribute-defined-outside-init

TERM = "xterm-256color"

TIMER_INTERVAL = 70

# Close button: small square, pinned to the top-right corner of the header bar.
# Header is 24px tall; 22px button leaves 1px margin above/below.
CLOSE_BUTTON_SIZE = 22
CLOSE_BUTTON_MARGIN_X = 2
CLOSE_BUTTON_MARGIN_Y = 1
CLOSE_BUTTON_CAPTION = '\u00d7'  # X symbol
TERMINAL_HEADER_HEIGHT = 24

# Debug flags:
# DEBUG        - verbose logging to CudaText status bar
# DEBUG_FEED   - also mirror fed bytes to DebugScreen
# DEBUG_READ   - print raw bytes read from PTY
# DEBUG_PLAYBACK - manual key-step playback of dbg_data (disables normal terminal I/O)
DEBUG = 0
DEBUG_FEED = 0
DEBUG_READ = 0
DEBUG_PLAYBACK = 0

import os
import json
import sys
from time import sleep
from subprocess import Popen
from threading import Thread, Lock

from cudatext import *
import cudatext_keys as keys
import cudatext_cmd as cmds
import webbrowser
import shutil
import urllib.parse
import time
import getpass

from cudax_lib import get_translation
_ = get_translation(__file__)  # I18N


IS_WIN = os.name=='nt'
ENC = 'utf8'

api_ver = app_api_version()

from .memoscreen import MemoScreen, DebugScreen, ctrl, colmap, Stream
if IS_WIN:
    from .conpty.conpty import ConPty
else:
    import pty, array, termios, fcntl

key_map = {
    keys.VK_ENTER: '\r',
    keys.VK_TAB: '\t',
    keys.VK_DELETE: ctrl.ESC+'[3~',
    keys.VK_BACKSPACE: ctrl.DEL,
    keys.VK_UP: ctrl.ESC+'[A',
    keys.VK_DOWN: ctrl.ESC+'[B',
    keys.VK_RIGHT: ctrl.ESC+'[C',
    keys.VK_LEFT: ctrl.ESC+'[D',
    keys.VK_PAGEUP: ctrl.ESC+'[5~',
    keys.VK_PAGEDOWN: ctrl.ESC+'[6~',
    keys.VK_HOME: ctrl.ESC+'[H',
    keys.VK_END: ctrl.ESC+'[F',
    keys.VK_F1: ctrl.ESC+'OP',
    keys.VK_F2: ctrl.ESC+'OQ',
    keys.VK_F3: ctrl.ESC+'OR',
    keys.VK_F4: ctrl.ESC+'OS',
    keys.VK_F5: ctrl.ESC+'[15~',
    keys.VK_F6: ctrl.ESC+'[17~',
    keys.VK_F7: ctrl.ESC+'[18~',
    keys.VK_F8: ctrl.ESC+'[19~',
    keys.VK_F9: ctrl.ESC+'[20~',
    keys.VK_F10: ctrl.ESC+'[21~',
    keys.VK_F11: ctrl.ESC+'[23~',
    keys.VK_F12: ctrl.ESC+'[24~'
}


def _is_powershell_cmd(shell_str):
    b = os.path.basename((shell_str or '').strip().strip('"').strip("'")).lower()
    return b in ('powershell', 'powershell.exe')

def _is_cmdexe_cmd(shell_str):
    b = os.path.basename((shell_str or '').strip().strip('"').strip("'")).lower()
    return b in ('cmd', 'cmd.exe')

def _is_zutty_cmd(shell_str):
    b = os.path.basename((shell_str or '').strip().strip('"').strip("'")).lower()
    return b == 'zutty'

def _shell_rcfile(shell_str, enable_color):
    if not enable_color:
        return None
    b = os.path.basename((shell_str or '').strip().strip('"').strip("'")).lower()
    home = os.path.expanduser('~')
    if b == 'bash':
        # Keep user's normal bash config, then force ls color for this session.
        rc = os.path.join(home, '.bashrc')
        tmp = os.path.join('/tmp/opencode', 'exterminal-bashrc')
        try:
            os.makedirs(os.path.dirname(tmp), exist_ok=True)
            with open(tmp, 'w', encoding='utf-8') as f:
                if os.path.isfile(rc):
                    f.write('[ -f "%s" ] && . "%s"\n' % (rc, rc))
                f.write("alias ls='ls --color=auto'\n")
            return ('bash', ['bash', '--rcfile', tmp], None)
        except Exception:
            return None
    if b == 'zsh':
        rc = os.path.join(home, '.zshrc')
        zdot = os.path.join('/tmp/opencode', 'exterminal-zsh')
        try:
            os.makedirs(zdot, exist_ok=True)
            zshrc = os.path.join(zdot, '.zshrc')
            with open(zshrc, 'w', encoding='utf-8') as f:
                if os.path.isfile(rc):
                    f.write("source %s\n" % rc)
                f.write("alias ls='ls --color=auto'\n")
            return ('zsh', ['zsh'], None, zdot)
        except Exception:
            return None
    if b == 'fish':
        # fish has no --rcfile; pass startup command.
        return ('fish', ['fish', '-C', "alias ls 'ls --color=auto'"], None)
    return None

def _prepare_zutty_env():
    # Zutty reads X resources; apply user config before starting a zutty session.
    xres = os.path.expanduser('~/.Xresources')
    try:
        if os.path.isfile(xres):
            Popen(['xrdb', '-merge', xres])  # pylint: disable=consider-using-with
    except Exception:
        pass

def _shell_launch_command(shell_str, codepage):
    """
    Return command string/list for launching shell.
    For Windows, apply selected codepage at startup for cmd.exe/powershell.
    """
    if not IS_WIN:
        return shell_str
    try:
        cp = int(codepage) if codepage else 0
    except Exception:
        cp = 0
    if not cp:
        return shell_str
    if _is_cmdexe_cmd(shell_str):
        # /K keeps session alive. chcp changes active console code page.
        return 'cmd.exe /K chcp %d>nul' % cp
    if _is_powershell_cmd(shell_str):
        # Per-session; do not touch user profile/registry.
        if cp == 65001:
            ps = "chcp 65001 | Out-Null; [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); [Console]::InputEncoding=[System.Text.UTF8Encoding]::new()"
        else:
            ps = "chcp %d | Out-Null" % cp
        return 'powershell.exe -NoLogo -NoExit -Command "%s"' % ps
    return shell_str


class Terminal:
    themed = False
    font_size = 11
    DEBUG = 0  # Set to 1 to enable debug logging
    
    def _log(self, s):
        # Log message if DEBUG is enabled
        if Terminal.DEBUG:
            try:
                msg_status(str(s))
            except Exception:
                pass

    def __init__(self, name, shell_str, esc_focuses_editor, fn_icon, colors, show_caption, ctrl_c, ctrl_v, ctrl_x, encoding='utf-8', codepage=None, color=False,
                 tab_title_format='%d : %n', tab_color='default', log_mode='none', log_last_lines=1000):
        self.name = name
        self.opt_esc_focuses_editor = esc_focuses_editor
        self.fn_icon = fn_icon
        self.opt_colors = colors
        self.opt_show_caption = show_caption
        self.opt_ctrl_c = ctrl_c
        self.opt_ctrl_v = ctrl_v
        self.opt_ctrl_x = ctrl_x

        self.visible_columns = 0
        self.visible_lines = 0
        self.shell = None
        self.screen = None
        self.shell_str = shell_str
        self.codepage = codepage
        self.encoding = encoding or 'utf-8'
        self.opt_color = bool(color)
        self.launch_cmd = _shell_launch_command(self.shell_str, self.codepage)
        self.close_callback = None
        self.form_show_callback = None
        self.cwd = None
        self.dbg_data = ''  # debug data buffer for term output
        self.dbg_pos = 0
        self.tab_title_format = tab_title_format or '%d : %n'
        self.tab_color = tab_color or 'default'
        self.log_mode = log_mode or 'none'   # none|last|all
        try:
            self.log_last_lines = max(1, int(log_last_lines))
        except Exception:
            self.log_last_lines = 1000
        self.session_log = []  # list[str] lines/chunks
        self.default_font_size = 11
        self._closed = False
        self.stop_t = False
        self.btext = b''
        self.btextchanged = False
        self.block = Lock()
        self.CtlTh = None
        theme_colors = app_proc(PROC_THEME_UI_DICT_GET, '')

        self.dbg_pos = 0

        h = dlg_proc(0, DLG_CREATE)
        dlg_proc(h, DLG_PROP_SET, prop={
            'name':'form','border': DBORDER_SIZE,
            'cap':_('Console'),
            'keypreview': True,
            'on_key_press': self.form_key_press,
            'on_key_down': self.form_key_down,
            'on_resize': self.form_resize,
            'on_close': self.form_close,
            'on_show': self.form_show,
            'color': theme_colors['TabBg']['color'],
        })
        n = dlg_proc(h, DLG_CTL_ADD, 'label')
        dlg_proc(h, DLG_CTL_PROP_SET, index=n, prop={
            'name': 'header',
            'font_size': 10,
            'cap': _('ExTerminal'),
            'align': ALIGN_TOP,
            'h': TERMINAL_HEADER_HEIGHT,
            #'sp_a': 1,
            'sp_l': 6,
            'sp_t': 4,
            'font_color': theme_colors['TabFont']['color'],
            'vis': self.opt_show_caption,
        })
        # Memo is added first so the close button is drawn above it.
        n = dlg_proc(h, DLG_CTL_ADD, 'editor')
        dlg_proc(h, DLG_CTL_PROP_SET, index=n, prop={
            'name': 'memo',
            'font_size': Terminal.font_size,
            'on_click': self.memo_on_click,
            'on_click_link': self.memo_on_click_link,
            'on_menu': self.memo_on_menu,
            'align': ALIGN_CLIENT,
        })
        memo_index = n

        # Small square close button pinned to the top-right corner of the header.
        # ALIGN_TOP stretches the button horizontally, so use ALIGN_NONE with
        # explicit size and right/top anchors to the parent form.
        # a_l/a_b must be cleared: default anchors would stretch the 22x22 button.
        n = dlg_proc(h, DLG_CTL_ADD, 'button')
        dlg_proc(h, DLG_CTL_PROP_SET, index=n, prop={
            'name': 'btn_close',
            'cap': _(CLOSE_BUTTON_CAPTION),
            'hint': _('Close'),
            'align': ALIGN_NONE,
            'x': 0,
            'y': 0,
            'w': CLOSE_BUTTON_SIZE,
            'h': CLOSE_BUTTON_SIZE,
            'a_l': None,
            'a_b': None,
            'a_r': ('', ']'),
            'a_t': ('', '['),
            # Keep the 22x22 button inside the 24px header bar, with a small gap
            # from the form edge so it does not overlap the memo scrollbar.
            'sp_r': CLOSE_BUTTON_MARGIN_X,
            'sp_t': CLOSE_BUTTON_MARGIN_Y,
            'tab_stop': False,
            'on_change': self.on_btn_close,
        })

        self.h_dlg = h
        self.memo = Editor(dlg_proc(h, DLG_CTL_HANDLE, index=memo_index))

        self.memo.set_prop(PROP_UNDO_LIMIT, 0) # disable UNDO info
        #self.memo.set_prop(PROP_WRAP, WRAP_ON_WINDOW)
        self.memo.set_prop(PROP_RO, True)
        self.memo.set_prop(PROP_CARET_VIRTUAL, True)
        #self.memo.set_prop(PROP_GUTTER_ALL, False)
        self.memo.set_prop(PROP_GUTTER_STATES, False)
        self.memo.set_prop(PROP_GUTTER_BM, False)
        self.memo.set_prop(PROP_GUTTER_FOLD, False)
        self.memo.set_prop(PROP_GUTTER_NUM, False)
        self.memo.set_prop(PROP_MINIMAP, False)
        self.memo.set_prop(PROP_MICROMAP, False)
        #self.memo.set_prop(PROP_HILITE_CUR_LINE, True)
        self.memo.set_prop(PROP_CARET_STOP_UNFOCUSED, True)
        self.memo.set_prop(PROP_SCROLLSTYLE_HORZ, SCROLLSTYLE_HIDE)
        self.memo.set_prop(PROP_UNPRINTED_SHOW, False)
        self.memo.set_prop(PROP_MARGIN, 2000)
        self.memo.set_prop(PROP_HILITE_CUR_LINE, False)
        self.memo.set_prop(PROP_HILITE_CUR_COL, False)

        # new api!
        if api_ver >= '1.0.425':
            self.memo.attr(MARKERS_SET_DUPS, tag=0) # 0 means disallow marker dups
        if api_ver >= '1.0.426':
            self.memo.set_prop(PROP_WHEEL_ZOOMS, False)

        #self.memo.set_prop(PROP_CARET_VIEW, (-100, 3, False))
        self.memo.set_prop(PROP_CARET_VIEW_RO, self.memo.get_prop(PROP_CARET_VIEW))

        self.set_theme_colors()

    def del_sel(self):
        x, _y, x1, y1 = self.memo.get_carets()[0]
        if y1 < 0:
            return
        code = key_map[keys.VK_DELETE if x > x1 else keys.VK_BACKSPACE]
        for _i in range(abs(x - x1)):
            self.write(code)

    def set_theme_colors(self):
        self.memo.set_prop(PROP_THEMED, Terminal.themed)
        if Terminal.themed:
            theme_colors = app_proc(PROC_THEME_UI_DICT_GET, '')
            # header color
            dlg_proc(self.h_dlg, DLG_PROP_SET, name='form', prop={ 'color': theme_colors['TabBg']['color'] } )
            dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='header', prop={ 'font_color': theme_colors['TabFont']['color'] } )
            # memo color
            theme_textfont = theme_colors[COLOR_ID_TextFont]['color']
            theme_textbg   = theme_colors[COLOR_ID_TextBg]['color']
            colmap['foreground'] = theme_textfont
            colmap['background'] = theme_textbg
            #self.memo.action(EDACTION_APPLY_THEME)
        self.memo.set_prop(PROP_COLOR, (COLOR_ID_TextFont, colmap['foreground']))
        self.memo.set_prop(PROP_COLOR, (COLOR_ID_TextBg,   colmap['background']))
        if self.screen:
            self.screen.dirty = set(range(self.screen.lines))
            self.screen.memo_update()

    def open(self):
        timer_proc(TIMER_START, self.timer_update, TIMER_INTERVAL, tag='')

        app_proc(PROC_BOTTOMPANEL_ADD_DIALOG, (self.name, self.h_dlg, self.fn_icon))
        self._apply_start_env_overrides()
        self._apply_tab_title()
        self._apply_tab_color()
        app_proc(PROC_BOTTOMPANEL_ACTIVATE, self.name)

    def memo_on_click(self, id_dlg, id_ctl, data='', info=''):
        text = self.memo.get_text_sel()
        if text:
            text = '\n'.join([line.rstrip() for line in text.splitlines()])
            app_proc(PROC_SET_CLIP, text)
            msg_status(_("Text was copied to clipboard!"))

        self.screen.refresh_caret()
        self.memo.action(EDACTION_UPDATE)

    def memo_on_click_link(self, id_dlg, id_ctl, data='', info=''):
        if IS_WIN:
            Popen(['start', '', data], shell=True)  # pylint: disable=consider-using-with
        else:
            webbrowser.open(data)

    def debug(self, *args, **kwargs):
        print(_('Unrecognized sequence:'),*args)

    def create_screen(self):
        d = DebugScreen(sys.stdout)
        self.dstream = Stream()
        self.dstream.attach(d)

        self.screen_height = self.visible_lines
        self.screen_width = self.visible_columns-3

        self.screen = MemoScreen(self.memo, self.screen_width, self.screen_height, self.h_dlg, colored=self.opt_colors)
        self.screen.write_process_input = self.write
        if DEBUG:
            self.screen.debug = self.debug

        #self.screen.set_mode(pyte.modes.LNM)

        self.stream = Stream()
        self.stream.attach(self.screen)

    def execute_shell(self):
        cwd = os.path.dirname(ed.get_prop(PROP_FN, ''))
        if not os.path.isdir(cwd):
            cwd = None
        self.cwd = cwd or os.path.expanduser('~')
        all_env = dict(os.environ)

        env = {"TERM":TERM}
        all_env.update(env)

        self.memo.set_prop(PROP_RO, False)
        self.memo.set_text_all('')
        self.memo.set_prop(PROP_RO, True)

        try:
            if IS_WIN:
                self.shell = ConPty(self.launch_cmd, self.screen_width, self.screen_height, env=all_env, cwd=cwd, encoding=self.encoding)
            else:
                shell_base = os.path.basename((self.shell_str or '').strip().strip('"').strip("'")).lower()
                # Enable color-friendly environment for common interactive shells.
                if shell_base in ('bash', 'fish', 'zsh'):
                    all_env.setdefault('TERM', TERM)
                    if self.opt_color:
                        all_env.setdefault('COLORTERM', 'truecolor')
                        all_env.setdefault('CLICOLOR', '1')
                        all_env.setdefault('CLICOLOR_FORCE', '1')
                else:
                    all_env.update({
                        #"COLORTERM":"truecolor",
                    })
                if _is_zutty_cmd(self.shell_str):
                    _prepare_zutty_env()
                self.master, self.slave = pty.openpty()
                import shlex
                try:
                    shell_cmd = shlex.split(self.shell_str)
                except Exception:
                    shell_cmd = [self.shell_str]
                if not shell_cmd:
                    shell_cmd = [self.shell_str]

                rc = _shell_rcfile(self.shell_str, self.opt_color and shell_base in ('bash', 'fish', 'zsh'))
                popen_env = dict(all_env)
                if rc:
                    # rc shapes:
                    # ('bash', cmd_list, None)
                    # ('zsh', cmd_list, None, zdotdir)
                    # ('fish', cmd_list, None)
                    shell_cmd = rc[1]
                    if rc[0] == 'zsh' and len(rc) > 3 and rc[3]:
                        popen_env['ZDOTDIR'] = rc[3]

                self.shell = Popen(  # pylint: disable=consider-using-with,subprocess-popen-preexec-fn
                    shell_cmd,
                    preexec_fn=os.setsid,
                    stdin=self.slave,
                    stdout=self.slave,
                    stderr=self.slave,
                    universal_newlines=True,
                    env=popen_env,
                    cwd=cwd,
                )

                self.send_winsize(self.screen_height, self.screen_width)

        except Exception as e:
            print('NOTE:',e,self.shell_str)
            self.memo.set_prop(PROP_RO, False)
            self.memo.set_text_all('{}\n{}\n{}'.format(e, self.shell_str, getattr(self, 'launch_cmd', '')))
            self.memo.set_prop(PROP_RO, True)
            self.shell = False # flag "False" means: error while executing shell
            return False

        self.stop_t = False
        self.btext = b''
        self.btextchanged = False
        self.block = Lock()
        self.block.acquire()  # pylint: disable=consider-using-with

        self.CtlTh = ControlTh(self)
        self.CtlTh.start()
        return True

    def timer_update(self, tag='', info=''):
        if self.shell is None:
            self.visible_columns = self.memo.get_prop(PROP_VISIBLE_COLUMNS)
            self.visible_lines   = self.memo.get_prop(PROP_VISIBLE_LINES)
            if self.visible_columns > 0 and self.visible_lines > 0:
                self.create_screen()
                if DEBUG_PLAYBACK:
                    timer_proc(TIMER_STOP, self.timer_update, TIMER_INTERVAL, tag='')
                    return
                if not self.execute_shell():
                    timer_proc(TIMER_STOP, self.timer_update, TIMER_INTERVAL, tag='')
                    return
            # return until memo will initialize its PROP_VISIBLE_LINES/PROP_VISIBLE_COLUMNS props
            else: return

        self.btextchanged = False
        if self.block.locked():
            self.block.release()
        sleep(0.01)
        self.block.acquire()  # pylint: disable=consider-using-with

        if self.btextchanged:
            chunk = self.btext.decode(self.encoding, errors='replace')
            self._append_session_log(chunk)
            self.stream.feed(chunk)

            self.screen.memo_update()
            self.screen.refresh_caret()

            self.memo.set_prop(PROP_SCROLL_VERT_INFO, {'pos': self.screen.top-1})

            if not IS_WIN: # on Linux memo is not immediately repainted for some reason
                #self.memo.action(EDACTION_UPDATE) # doesn't repaint
                #app_proc(PROC_IDLE, '') # does repaint but is heavy
                pass

            if DEBUG_FEED:
                self.dstream.feed(self.btext.decode(self.encoding, errors='replace'))
            self.btext = b''

    def write(self, text):
        if self.shell:
            # Optional: could log input too; keep log as output-focused for now.
            if IS_WIN:
                self.shell.write(text)
                #print('writing:',bytes(text,'utf8'))
            else:
                os.write(self.master, text.encode(self.encoding, errors='replace'))

    def form_key_press(self, id_dlg, id_ctl, data='', info=''):
        key = id_ctl

        # Playback debug mode is separate from DEBUG logging.
        # When DEBUG_PLAYBACK=1, keys 1..4 feed dbg_data into stream for inspection.
        if DEBUG_PLAYBACK:
            step = 0
            if key == ord('1'):
                step = 1
            elif key == ord('2'):
                step = 25
            elif key == ord('3'):
                step = 75
            elif key == ord('4'):
                step = 999999

            p = self.dbg_pos
            if p < len(self.dbg_data):
                print('feeding:', self.dbg_data[p:p + step])
                self.stream.feed(self.dbg_data[p:p + step])
                if DEBUG_FEED:
                    self.dstream.feed(self.dbg_data[p:p + step])
                self.screen.memo_update()
                self.screen.refresh_caret()
                p += step
                self.dbg_pos = min(p, len(self.dbg_data))
                dlg_proc(self.h_dlg, DLG_PROP_SET, name='form', prop={'cap': str(self.dbg_pos)})
            return False

        # Normal mode: send typed char to shell.
        self.write(chr(key))
        return True

    def form_key_down(self, id_dlg, id_ctl, data='', info=''):
        key = id_ctl

        if is_toggle_focus_hotkey(key, data):
            #return True # doesn't work?
            ed.focus()
            return False

        # DEBUG logging must not disable keyboard input.
        if data == 'c':
            if key == ord('C') and self.opt_ctrl_c:
                self.memo.cmd(cmds.cCommand_ClipboardCopy)
                return False
            elif key == ord('X') and self.opt_ctrl_x:
                self.memo.cmd(cmds.cCommand_ClipboardCopy)
                self.del_sel()
                return False
            elif key == ord('V') and self.opt_ctrl_v:
                self.write(app_proc(PROC_GET_CLIP, ''))
                return False
            elif ord('A') <= key <= ord('Z'):
                self.write(chr(key-64))
                return False
            elif key == keys.VK_LEFT:
                self.write(ctrl.ESC+'[1;5D')
                return False
            elif key == keys.VK_RIGHT:
                self.write(ctrl.ESC+'[1;5C')
                return False
            elif key == keys.VK_BACKSPACE:
                self.write(ctrl.BS)
                return False
            elif key == keys.VK_DELETE:
                self.write(ctrl.ESC+'[3;5~')
                return False
            elif key == keys.VK_HOME:
                self.write(ctrl.ESC+'[1;5H')
                return False
            elif key == keys.VK_END:
                self.write(ctrl.ESC+'[1;5F')
                return False
            elif key == 191: # '/' slash key
                self.write('\x1F') # Unit Separator
                return False
            elif key == 219: # '[' left square bracket
                self.write(ctrl.ESC)
                return False
        elif data == 'a':
            if 65 <= key <= 90:
                self.write(ctrl.ESC+chr(key))
                return False
            elif 92+128 <= key <= 92+128:
                self.write(ctrl.ESC+chr(key-128))
                return False
            elif 43+144 <= key <= 90+144:
                self.write(ctrl.ESC+chr(key-144))
                return False
            elif key == keys.VK_BACKSPACE:
                self.write(ctrl.ESC+ctrl.BS)
                return False
            elif key == keys.VK_DELETE:
                self.write(ctrl.ESC+'[3;3~')
                return False
        elif data == 's':
            if key == keys.VK_INSERT:
                self.write(app_proc(PROC_GET_CLIP, ''))
                return False
            elif key == keys.VK_TAB:
                self.write(ctrl.ESC+'[Z')
                return False
        elif len(data) == 2 and 'c' in data and 'a' in data:
            if key == keys.VK_PAGEUP:
                self.write(ctrl.ESC+'[5;7~')
                return False

        elif data == '': # key without combination, this must be the last
            if key == keys.VK_ESCAPE:
                if self.opt_esc_focuses_editor:
                    ed.cmd(cmds.cmd_FocusEditor)
                else:
                    self.write(ctrl.ESC)
                return False
            elif key in key_map:
                self.write(key_map.get(key, ''))
                return False
        return True

    def send_winsize(self, h, w):
        if IS_WIN:
            self.write("\x1b[8;{};{}t".format(h, w))
        else:
            winsize = array.array("h", [h,w,0,0,])
            # Send winsize to target terminal.
            fcntl.ioctl(self.master, termios.TIOCSWINSZ, winsize)

    def terminal_resize(self, tag='', info=''):
        self.visible_columns = self.memo.get_prop(PROP_VISIBLE_COLUMNS)
        self.visible_lines   = self.memo.get_prop(PROP_VISIBLE_LINES)
        if self.visible_columns > 0 and self.visible_lines > 0:
            self.screen.resize(self.visible_lines,self.visible_columns-3)
            self.screen.ensure_vbounds()
            self.send_winsize(self.visible_lines, self.visible_columns-3)

    def form_resize(self, ag, aid='', data=''):
        # delay terminal_resize because memo is not resized yet
        timer_proc(TIMER_START_ONE, self.terminal_resize, 200)

    def form_close(self, id_dlg, id_ctl, data='', info=''):
        pass
        #timer_proc(TIMER_STOP, self.timer_update, 20, tag='')
        #self.stop_t = True

    def form_show(self, id_dlg, id_ctl, data='', info=''):
        # Notify plugin so it can switch active icon state.
        cb = self.form_show_callback
        if callable(cb):
            try:
                cb(self)
            except Exception:
                pass

    def on_btn_close(self, id_dlg, id_ctl, data='', info=''):
        # close this terminal panel
        try:
            cb = getattr(self, 'close_callback', None)
            if callable(cb):
                cb(self)
            else:
                self.close()
        except Exception:
            pass

    def _profiles_path(self):
        return os.path.join(app_path(APP_DIR_SETTINGS), 'exterminal_profiles.json')

    def _load_profiles(self):
        fn = self._profiles_path()
        if not os.path.isfile(fn):
            return {}
        try:
            with open(fn, 'r', encoding='utf-8') as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    def _save_profiles(self, data):
        fn = self._profiles_path()
        try:
            with open(fn, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            msg_box(_('Cannot save profiles:\n{}').format(e), MB_OK+MB_ICONERROR)

    def _current_profile(self):
        theme = app_proc(PROC_THEME_UI_DICT_GET, '')
        def col(name, fallback):
            try:
                return theme.get(name, {}).get('color', fallback)
            except Exception:
                return fallback
        # font_name may not be exposed by Editor API; store if available
        font_name = ''
        try:
            p = dlg_proc(self.h_dlg, DLG_CTL_PROP_GET, name='memo')
            if isinstance(p, dict):
                font_name = p.get('font_name', '') or ''
        except Exception:
            pass
        return {
            'font_size': self._get_font_size(),
            'font_name': font_name,
            'themed': bool(self.memo.get_prop(PROP_THEMED)),
            'colors_enabled': bool(self.opt_colors),
            'show_caption': bool(self.opt_show_caption),
            'esc_focuses_editor': bool(self.opt_esc_focuses_editor),
            'ctrl_c': bool(self.opt_ctrl_c),
            'ctrl_x': bool(self.opt_ctrl_x),
            'ctrl_v': bool(self.opt_ctrl_v),
            'color_text': self.memo.get_prop(PROP_COLOR, COLOR_ID_TextFont),
            'color_bg': self.memo.get_prop(PROP_COLOR, COLOR_ID_TextBg),
            'tab_color': getattr(self, 'tab_color', 'default'),
            'tab_title_format': getattr(self, 'tab_title_format', '%d : %n'),
            # also store current theme colors for reference
            'theme_text': col(COLOR_ID_TextFont, None),
            'theme_bg': col(COLOR_ID_TextBg, None),
        }

    def _apply_profile(self, p):
        # Apply profile settings to the embedded terminal.
        # Profile dict may contain: font_size, font_name, themed, colors, tab_color, etc.
        if not isinstance(p, dict):
            return
        # font size
        fs = p.get('font_size')
        if isinstance(fs, int) and fs > 4:
            self._set_font_size(fs)
        # font name
        fn = p.get('font_name')
        if isinstance(fn, str) and fn:
            try:
                dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='memo', prop={'font_name': fn})
            except Exception:
                pass
        # themed flag
        if 'themed' in p:
            try:
                self.memo.set_prop(PROP_THEMED, bool(p.get('themed')))
            except Exception:
                pass
        # tab color
        tc = p.get('tab_color')
        if tc is not None:
            self.tab_color = tc
            self._apply_tab_color()
        if 'colors_enabled' in p:
            self.opt_colors = bool(p.get('colors_enabled'))
            if self.screen:
                self.screen.colored = self.opt_colors
        for name in ('show_caption', 'esc_focuses_editor', 'ctrl_c', 'ctrl_x', 'ctrl_v'):
            if name in p:
                setattr(self, 'opt_' + name, bool(p.get(name)))
        # apply caption visibility
        try:
            dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='header', prop={'vis': self.opt_show_caption})
        except Exception:
            pass

        # Apply explicit colors. For built-in themes we pass concrete colors and themed=False.
        # If a profile explicitly sets themed True and no explicit colors, let theme control colors.
        has_text = 'color_text' in p
        has_bg = 'color_bg' in p
        if has_text:
            val = p.get('color_text')
            if val is None:
                # reset to theme default by enabling themed and then reapplying theme
                try:
                    self.memo.set_prop(PROP_THEMED, True)
                except Exception:
                    pass
            else:
                try:
                    self.memo.set_prop(PROP_THEMED, False)
                    self.memo.set_prop(PROP_COLOR, (COLOR_ID_TextFont, val))
                except Exception:
                    pass
        if has_bg:
            val = p.get('color_bg')
            if val is None:
                try:
                    self.memo.set_prop(PROP_THEMED, True)
                except Exception:
                    pass
            else:
                try:
                    self.memo.set_prop(PROP_THEMED, False)
                    self.memo.set_prop(PROP_COLOR, (COLOR_ID_TextBg, val))
                except Exception:
                    pass

        # If no explicit colors were provided but themed was requested, ensure themed is applied.
        if (not has_text and not has_bg) and p.get('themed', False):
            try:
                self.memo.set_prop(PROP_THEMED, True)
            except Exception:
                pass

        if 'tab_color' in p:
            self.tab_color = p.get('tab_color') or 'default'
        if 'tab_title_format' in p:
            self.tab_title_format = p.get('tab_title_format') or '%d : %n'

        self._apply_tab_color()
        self._apply_tab_title()

        # refresh screen rendering
        if self.screen:
            try:
                self.screen.reset()
            except Exception:
                try:
                    self.screen.dirty = set(range(self.screen.lines))
                except Exception:
                    pass
            try:
                self.screen.memo_update()
                self.screen.refresh_caret()
            except Exception:
                pass
        try:
            self.memo.action(EDACTION_UPDATE)
        except Exception:
            pass

    def _get_selected_text(self):
        try:
            s = self.memo.get_text_sel()
            if s:
                return s
        except Exception:
            pass
        # fallback: primary selection / caret line not useful; return empty
        return ''

    def menu_copy(self):
        s = self._get_selected_text()
        if s:
            app_proc(PROC_SET_CLIP, s)
            msg_status(_('ExTerminal: copied'))

    def menu_paste(self):
        try:
            s = app_proc(PROC_GET_CLIP, '')
        except Exception:
            s = ''
        if s:
            self.write(s)

    def _current_shell_base(self):
        return os.path.basename((self.shell_str or '').strip().strip('"').strip("'")).lower()

    def _apply_codepage_live(self, cp):
        # Apply to running Windows shell and update terminal encoding.
        if not IS_WIN:
            return
        try:
            cp = int(cp)
        except Exception:
            return
        b = self._current_shell_base()
        if b in ('powershell.exe', 'powershell', 'pwsh', 'pwsh.exe'):
            # Try to switch console CP and .NET output/input encoding.
            if cp == 65001:
                cmd = "chcp 65001 >$null; [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); [Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false)\r"
            else:
                cmd = "chcp {cp} >$null; $enc=[System.Text.Encoding]::GetEncoding({cp}); [Console]::OutputEncoding=$enc; [Console]::InputEncoding=$enc\r".format(cp=cp)
            self.write(cmd)
            self.encoding = 'utf-8' if cp == 65001 else ('cp866' if cp == 866 else ('cp850' if cp == 850 else 'cp%d' % cp))
            self.codepage = cp
        elif b in ('cmd.exe', 'cmd'):
            self.write("chcp {cp} >nul\r".format(cp=cp))
            self.encoding = 'utf-8' if cp == 65001 else ('cp866' if cp == 866 else ('cp850' if cp == 850 else 'cp%d' % cp))
            self.codepage = cp
        else:
            msg_status(_('ExTerminal: codepage applies to cmd.exe/powershell only'))
            return
        # persist in config json
        try:
            fn = os.path.join(app_path(APP_DIR_SETTINGS), 'exterminal.json')
            j = {}
            if os.path.isfile(fn):
                with open(fn, 'r', encoding='utf-8') as f:
                    j = json.load(f) or {}
            j['codepage_windows'] = str(cp)
            with open(fn, 'w', encoding='utf-8') as f:
                json.dump(j, f, indent=2, ensure_ascii=False)
        except Exception:
            pass
        msg_status(_('ExTerminal: code page {}').format(cp))

    def menu_set_codepage(self, cp):
        self._apply_codepage_live(cp)

    def _open_folder_in_manager(self, path):
        if not path:
            path = os.path.expanduser('~')
        if not os.path.isdir(path):
            path = os.path.dirname(path) or os.path.expanduser('~')
        if IS_WIN:
            candidates = [
                ('totalcmd.exe', [path]),
                ('totalcmd64.exe', [path]),
                ('doublecmd.exe', [path]),
                ('explorer.exe', [path]),
            ]
        else:
            candidates = [
                ('dolphin', [path]),
                ('nemo', [path]),
                ('caja', [path]),
                ('thunar', [path]),
                ('doublecmd', [path]),
                ('xdg-open', [path]),
            ]
        for exe, args in candidates:
            p = shutil.which(exe)
            if p:
                try:
                    Popen([p] + args)  # pylint: disable=consider-using-with
                    return True
                except Exception:
                    continue
        # last resort
        try:
            if IS_WIN:
                os.startfile(path)  # type: ignore[attr-defined]  # pylint: disable=no-member
            else:
                Popen(['xdg-open', path])  # pylint: disable=consider-using-with
            return True
        except Exception:
            return False

    def menu_open_folder(self):
        p = self.cwd or os.path.expanduser('~')
        ok = self._open_folder_in_manager(p)
        if not ok:
            msg_status(_('ExTerminal: cannot open folder'))

    def _search_web(self, template):
        q = self._get_selected_text().strip()
        if not q:
            q = dlg_input(_('Search web for:'), '')
        if not q:
            return
        url = template.format(urllib.parse.quote_plus(q))
        try:
            webbrowser.open(url)
        except Exception:
            pass

    def memo_on_menu(self, id_dlg, id_ctl, data='', info=''):
        # Context menu (Konsole-like template + ExTerminal extras)
        h = menu_proc(0, MENU_CREATE)
        profiles = self._load_profiles()
        names = sorted(profiles.keys())

        menu_proc(h, MENU_ADD, caption=_('Copy'), command=self.menu_copy)
        menu_proc(h, MENU_ADD, caption=_('Paste'), command=self.menu_paste)
        menu_proc(h, MENU_ADD, caption='-')

        # Open folder submenu
        h_open = menu_proc(h, MENU_ADD, caption=_('Open folder in file manager'), command='')
        if IS_WIN:
            for label, exe in [('Total Commander', 'totalcmd.exe'), ('Double Commander', 'doublecmd.exe'), ('Windows Explorer', 'explorer.exe')]:
                menu_proc(h_open, MENU_ADD, caption=label, command=lambda e=exe: self._open_folder_specific(e))
        else:
            for label, exe in [('Dolphin', 'dolphin'), ('Nemo', 'nemo'), ('Caja', 'caja'), ('Thunar', 'thunar'), ('Double Commander', 'doublecmd')]:
                menu_proc(h_open, MENU_ADD, caption=label, command=lambda e=exe: self._open_folder_specific(e))

        # Search selected in internet submenu
        h_search = menu_proc(h, MENU_ADD, caption=_('Search selected in internet'), command='')
        menu_proc(h_search, MENU_ADD, caption='DuckDuckGo', command=lambda: self._search_web('https://duckduckgo.com/?q={}'))
        menu_proc(h_search, MENU_ADD, caption='Google', command=lambda: self._search_web('https://www.google.com/search?q={}'))
        menu_proc(h_search, MENU_ADD, caption='Wikipedia', command=lambda: self._search_web('https://en.wikipedia.org/w/index.php?search={}'))
        menu_proc(h_search, MENU_ADD, caption='YouTube', command=lambda: self._search_web('https://www.youtube.com/results?search_query={}'))
        menu_proc(h, MENU_ADD, caption='-')

        # Codepage submenu
        h_cp = menu_proc(h, MENU_ADD, caption=_('Set code page'), command='')
        for label, cp in [('Auto (config)', None), ('UTF-8 (65001)', 65001), ('CP866 (DOS Cyrillic)', 866), ('CP850', 850), ('CP1251 (Windows Cyrillic)', 1251), ('CP437', 437)]:
            if cp is None:
                menu_proc(h_cp, MENU_ADD, caption=label, command=self.menu_set_codepage_auto)
            else:
                menu_proc(h_cp, MENU_ADD, caption=label, command=lambda c=cp: self.menu_set_codepage(c))
        menu_proc(h, MENU_ADD, caption='-')

        # View / font
        h_view = menu_proc(h, MENU_ADD, caption=_('View'), command='')
        menu_proc(h_view, MENU_ADD, caption=_('Current font size: {}').format(self._get_font_size()), command=lambda: None)
        menu_proc(h_view, MENU_ADD, caption='-')
        menu_proc(h_view, MENU_ADD, caption=_('Increase font size'), command=self.menu_font_increase)
        menu_proc(h_view, MENU_ADD, caption=_('Decrease font size'), command=self.menu_font_decrease)
        menu_proc(h_view, MENU_ADD, caption=_('Reset font size'), command=self.menu_font_reset)

        # Session log submenu
        h_log = menu_proc(h, MENU_ADD, caption=_('Session log'), command='')
        menu_proc(h_log, MENU_ADD, caption=_('Save last lines... (default 1000)'), command=self.menu_save_log_last)
        menu_proc(h_log, MENU_ADD, caption=_('Save all session log...'), command=self.menu_save_log_all)
        menu_proc(h_log, MENU_ADD, caption=_('Do not save session log'), command=self.menu_disable_log)
        menu_proc(h_log, MENU_ADD, caption='-')
        menu_proc(h_log, MENU_ADD, caption=_('Clear console session log'), command=self.menu_clear_session_log)
        menu_proc(h_log, MENU_ADD, caption=_('Clear screen'), command=self.menu_clear_screen)

        # Tab properties submenu
        h_tab = menu_proc(h, MENU_ADD, caption=_('Terminal tab properties'), command='')
        menu_proc(h_tab, MENU_ADD, caption=_('Tab header format...'), command=self.menu_set_tab_title_format)
        h_col = menu_proc(h_tab, MENU_ADD, caption=_('Tab color'), command='')
        for col in ['default', 'red', 'green', 'blue', 'yellow', 'orange', 'purple', 'gray']:
            cap = ('✓ ' if str(self.tab_color).lower() == col else '') + col
            menu_proc(h_col, MENU_ADD, caption=cap, command=lambda c=col: self._set_tab_color(c))
        menu_proc(h_tab, MENU_ADD, caption=('✓ ' if self.opt_show_caption else '') + _('Show tab/header bar'), command=self.menu_toggle_show_tabs)

        # Profiles / Themes (Konsole-like)
        h_prof = menu_proc(h, MENU_ADD, caption=_('Profiles / Themes'), command='')
        menu_proc(h_prof, MENU_ADD, caption=_('Save current as profile...'), command=self.profile_add)
        h_load = menu_proc(h_prof, MENU_ADD, caption=_('Load profile/theme'), command='')
        h_save = menu_proc(h_prof, MENU_ADD, caption=_('Save (overwrite) profile'), command='')
        h_del  = menu_proc(h_prof, MENU_ADD, caption=_('Delete profile'), command='')
        if names:
            for nm in names:
                menu_proc(h_load, MENU_ADD, caption=nm, command=lambda n=nm: self._profile_load_name(n))
                menu_proc(h_save, MENU_ADD, caption=nm, command=lambda n=nm: self._profile_save_name(n))
                menu_proc(h_del,  MENU_ADD, caption=nm, command=lambda n=nm: self._profile_delete_name(n))
        else:
            menu_proc(h_load, MENU_ADD, caption=_('(no profiles yet)'), command=lambda: None)
            menu_proc(h_save, MENU_ADD, caption=_('(no profiles yet)'), command=lambda: None)
            menu_proc(h_del,  MENU_ADD, caption=_('(no profiles yet)'), command=lambda: None)
        menu_proc(h_prof, MENU_ADD, caption='-')
        h_themes = menu_proc(h_prof, MENU_ADD, caption=_('Built-in themes'), command='')
        for tname in ['Default', 'Dark', 'Light', 'Green on Black', 'Solarized Dark']:
            menu_proc(h_themes, MENU_ADD, caption=tname, command=lambda tn=tname: self.apply_builtin_theme(tn))

        menu_proc(h, MENU_SHOW)
        return False

    def _set_tab_color(self, color):
        self.tab_color = color
        self._apply_tab_color()
        self._apply_tab_title()
        msg_status(_('ExTerminal: tab color {}').format(color))

    def menu_toggle_show_tabs(self):
        self.opt_show_caption = not self.opt_show_caption
        try:
            dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='header', prop={'vis': self.opt_show_caption})
        except Exception:
            pass
        # caption bar visibility only; bottom-panel tab itself is managed by CudaText
        msg_status(_('ExTerminal: header {}').format('ON' if self.opt_show_caption else 'OFF'))

    def _open_folder_specific(self, exe):
        path = self.cwd or os.path.expanduser('~')
        p = shutil.which(exe)
        if not p and IS_WIN and exe.lower() == 'explorer.exe':
            p = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'explorer.exe')
        if p:
            try:
                Popen([p, path])  # pylint: disable=consider-using-with
                return
            except Exception:
                pass
        # fallback to generic opener
        self.menu_open_folder()

    def menu_set_codepage_auto(self):
        # reset to auto in config; active session keeps current encoding until restart/new session
        try:
            fn = os.path.join(app_path(APP_DIR_SETTINGS), 'exterminal.json')
            j = {}
            if os.path.isfile(fn):
                with open(fn, 'r', encoding='utf-8') as f:
                    j = json.load(f) or {}
            j['codepage_windows'] = 'auto'
            with open(fn, 'w', encoding='utf-8') as f:
                json.dump(j, f, indent=2, ensure_ascii=False)
            msg_status(_('ExTerminal: code page set to auto (new sessions)'))
        except Exception:
            pass

    def _get_font_size(self):
        # CudaText editor API may not expose PROP_FONT_SIZE; use dlg ctl prop as primary.
        try:
            p = dlg_proc(self.h_dlg, DLG_CTL_PROP_GET, name='memo')
            if isinstance(p, dict) and p.get('font_size'):
                return int(p.get('font_size'))
        except Exception:
            pass
        return int(getattr(self, 'default_font_size', Terminal.font_size) or Terminal.font_size)

    def _set_font_size(self, fs):
        try:
            fs = int(fs)
        except Exception:
            return
        fs = max(fs, 6)
        fs = min(fs, 72)
        try:
            # Preferred for embedded dlg editor control
            dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='memo', prop={'font_size': fs})
            Terminal.font_size = fs
            self.default_font_size = fs
            # font change affects visible rows/cols; recalc terminal size
            self.terminal_resize()
            try:
                if self.screen:
                    self.screen.memo_update()
                    self.screen.refresh_caret()
            except Exception:
                pass
            try:
                self.memo.action(EDACTION_UPDATE)
            except Exception:
                pass
            msg_status(_('ExTerminal: font size {}').format(fs))
        except Exception as e:
            try:
                msg_status(_('ExTerminal: font size error: {}').format(e))
            except Exception:
                pass

    def _change_font_size(self, delta):
        self._set_font_size(self._get_font_size() + int(delta))

    def menu_font_increase(self):
        self._change_font_size(1)

    def menu_font_decrease(self):
        self._change_font_size(-1)

    def menu_font_reset(self):
        self._set_font_size(getattr(self, 'default_font_size', 11))

    def _append_session_log(self, chunk):
        if not chunk:
            return
        if self.log_mode == 'none':
            return
        # keep as text chunks; trim by line count approximation
        self.session_log.append(chunk)
        if self.log_mode == 'last':
            # rough trim: keep last N lines worth of text
            text = ''.join(self.session_log)
            lines = text.splitlines()[-self.log_last_lines:]
            self.session_log = [('\n'.join(lines) + ('\n' if text.endswith('\n') else ''))] if lines else []

    def _session_log_text(self):
        if self.log_mode == 'none':
            return ''
        text = ''.join(self.session_log)
        if self.log_mode == 'last':
            lines = text.splitlines()[-self.log_last_lines:]
            return '\n'.join(lines)
        return text

    def _save_log_to_file(self, path):
        try:
            txt = self._session_log_text()
            if not txt:
                msg_status(_('ExTerminal: log is empty'))
                return
            with open(path, 'w', encoding='utf-8', errors='replace') as f:
                f.write(txt)
            msg_status(_('ExTerminal: log saved'))
        except Exception as e:
            msg_box(_('Cannot save log:\n{}').format(e), MB_OK+MB_ICONERROR)

    def menu_save_log_last(self):
        n = dlg_input(_('Save last N lines:'), str(self.log_last_lines))
        if not n:
            return
        try:
            n = max(1, int(n))
        except Exception:
            msg_status(_('ExTerminal: bad number'))
            return
        self.log_last_lines = n
        self.log_mode = 'last'
        fn = os.path.join(app_path(APP_DIR_SETTINGS), 'exterminal_session.log')
        fn = dlg_input(_('Save log to file:'), fn)
        if not fn:
            return
        self._save_log_to_file(fn)

    def menu_save_log_all(self):
        self.log_mode = 'all'
        fn = os.path.join(app_path(APP_DIR_SETTINGS), 'exterminal_session.log')
        fn = dlg_input(_('Save log to file:'), fn)
        if not fn:
            return
        self._save_log_to_file(fn)

    def menu_disable_log(self):
        self.log_mode = 'none'
        self.session_log = []
        msg_status(_('ExTerminal: session log disabled'))

    def menu_clear_session_log(self):
        self.session_log = []
        msg_status(_('ExTerminal: session log cleared'))

    def menu_clear_screen(self):
        # Clear visible terminal screen/history in emulator state.
        try:
            self.screen.erase_in_display(3)
            self.screen.memo_update()
            self.screen.refresh_caret()
            self.memo.action(EDACTION_UPDATE)
        except Exception:
            pass

    def _tab_caption(self):
        fmt = self.tab_title_format or '%d : %n'
        now = time.strftime('%H:%M:%S')
        n = self.name.replace('ExTerminal ', '') if self.name.startswith('ExTerminal ') else self.name
        user = ''
        host = ''
        try:
            user = getpass.getuser()
        except Exception:
            user = os.environ.get('USER','')
        try:
            host = os.uname().nodename
        except Exception:
            host = os.environ.get('HOSTNAME','')
        # Konsole-like tokens (subset): %d dir, %n number/name, %u user, %H host
        d = self.cwd or ''
        cap = fmt
        cap = cap.replace('%d', d)
        cap = cap.replace('%n', str(n))
        cap = cap.replace('%u', user)
        cap = cap.replace('%H', host)
        cap = cap.replace('%t', now)
        return cap or self.name

    def _apply_tab_title(self):
        cap = self._tab_caption()
        # NOTE: do not call PROC_BOTTOMPANEL_SET_PROP here with empty icon,
        # it would erase the plugin-managed numbered/active icon.
        # also update embedded form header
        try:
            dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='header', prop={'cap': cap})
            if self.opt_show_caption:
                dlg_proc(self.h_dlg, DLG_PROP_SET, name='form', prop={'cap': cap})
        except Exception:
            pass

    def menu_set_tab_title_format(self):
        s = dlg_input(_('Tab header format (%d dir, %n number, %u user, %H host):'), self.tab_title_format)
        if s is None:
            return
        self.tab_title_format = s.strip() or '%d : %n'
        self._apply_tab_title()

    def _tab_color_value(self):
        color_map = {
            'default': None,
            'red': 0xB85C5C,
            'green': 0x4F8A5B,
            'blue': 0x4E79A7,
            'yellow': 0xB89B2E,
            'orange': 0xC97C3D,
            'purple': 0x7E63B8,
            'gray': 0x666666,
        }
        return color_map.get(str(self.tab_color).lower(), None)

    def _apply_tab_color(self):
        # No direct CudaText API for bottom panel tab color; emulate via header bar colors.
        c = self._tab_color_value()
        try:
            if c is None:
                # reset header colors to theme-ish defaults
                theme = app_proc(PROC_THEME_UI_DICT_GET, '')
                bg = theme.get('TabBg', {}).get('color', None)
                fg = theme.get('TabFont', {}).get('color', None)
                prop = {}
                if bg is not None:
                    prop['color'] = bg
                if fg is not None:
                    prop['font_color'] = fg
                if prop:
                    dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='header', prop=prop)
            else:
                # pick readable text color
                fg = 0xFFFFFF
                dlg_proc(self.h_dlg, DLG_CTL_PROP_SET, name='header', prop={'color': c, 'font_color': fg})
        except Exception:
            pass

    def menu_set_tab_color(self):
        # simple input cycle/list via text input (portable)
        s = dlg_input(_('Tab color (default, red, green, blue, yellow, orange, purple, gray):'), str(self.tab_color))
        if s is None:
            return
        self.tab_color = (s or 'default').strip().lower()
        self._apply_tab_color()
        self._apply_tab_title()

    def profile_add(self):
        name = dlg_input(_('Profile name:'), '')
        if not name:
            return
        profiles = self._load_profiles()
        if name in profiles:
            if msg_box(_('Profile "{}" exists. Overwrite?').format(name), MB_YESNO+MB_ICONQUESTION) != ID_YES:
                return
        profiles[name] = self._current_profile()
        self._save_profiles(profiles)
        msg_status(_('ExTerminal: profile saved: {}').format(name))

    def profile_save(self):
        profiles = self._load_profiles()
        names = sorted(profiles.keys())
        if not names:
            self.profile_add()
            return
        # simple picker via input for now
        name = dlg_input(_('Profile name to overwrite:'), names[0])
        if not name:
            return
        profiles[name] = self._current_profile()
        self._save_profiles(profiles)
        msg_status(_('ExTerminal: profile saved: {}').format(name))

    def profile_load(self):
        profiles = self._load_profiles()
        names = sorted(profiles.keys())
        if not names:
            msg_status(_('ExTerminal: no profiles'))
            return
        name = dlg_input(_('Load profile name:'), names[0])
        if not name:
            return
        self._profile_load_name(name)

    def profile_delete(self):
        profiles = self._load_profiles()
        names = sorted(profiles.keys())
        if not names:
            msg_status(_('ExTerminal: no profiles'))
            return
        name = dlg_input(_('Delete profile name:'), names[0])
        if not name:
            return
        self._profile_delete_name(name)

    def _profile_load_name(self, name):
        profiles = self._load_profiles()
        p = profiles.get(name)
        if p is None:
            msg_status(_('ExTerminal: profile not found'))
            return
        self._apply_profile(p)
        msg_status(_('ExTerminal: profile loaded: {}').format(name))

    def _profile_save_name(self, name):
        profiles = self._load_profiles()
        profiles[name] = self._current_profile()
        self._save_profiles(profiles)
        msg_status(_('ExTerminal: profile saved: {}').format(name))

    def _profile_delete_name(self, name):
        profiles = self._load_profiles()
        if name not in profiles:
            msg_status(_('ExTerminal: profile not found'))
            return
        if msg_box(_('Delete profile "{}"?').format(name), MB_YESNO+MB_ICONWARNING) != ID_YES:
            return
        del profiles[name]
        self._save_profiles(profiles)
        msg_status(_('ExTerminal: profile deleted: {}').format(name))

    def apply_builtin_theme(self, name, quiet=False):
        # Konsole-like built-in themes (simple presets)
        presets = {
            'default': {'name':'Default', 'themed': True, 'colors_enabled': True, 'color_text': None, 'color_bg': None, 'tab_color': 'default'},
            'dark': {'name':'Dark', 'themed': False, 'colors_enabled': True, 'color_text': 0xD0D0D0, 'color_bg': 0x1E1E1E, 'tab_color': 'gray'},
            'light': {'name':'Light', 'themed': False, 'colors_enabled': True, 'color_text': 0x222222, 'color_bg': 0xF5F5F5, 'tab_color': 'default'},
            'green on black': {'name':'Green on Black', 'themed': False, 'colors_enabled': True, 'color_text': 0x66FF66, 'color_bg': 0x000000, 'tab_color': 'green'},
            'solarized dark': {'name':'Solarized Dark', 'themed': False, 'colors_enabled': True, 'color_text': 0x93A1A1, 'color_bg': 0x002B36, 'tab_color': 'blue'},
        }
        key = (name or '').strip().lower()
        p = presets.get(key)
        if not p:
            return False
        self._apply_profile(p)
        if not quiet:
            msg_status(_('ExTerminal: theme applied: {}').format(p['name']))
        return True

    def _apply_start_env_overrides(self):
        # Optional per-user overrides (from shell/profile env) for new terminal sessions.
        # Examples:
        #   export EXTERMINAL_THEME="Dark"
        #   export EXTERMINAL_TAB_COLOR="blue"
        #   export EXTERMINAL_PROFILE="myprofile"
        theme = os.environ.get('EXTERMINAL_THEME', '').strip()
        tab_color = os.environ.get('EXTERMINAL_TAB_COLOR', '').strip()
        profile = os.environ.get('EXTERMINAL_PROFILE', '').strip()

        applied = []
        if profile:
            profiles = self._load_profiles()
            if profile in profiles:
                self._apply_profile(profiles[profile])
                applied.append('profile=' + profile)
            else:
                # try case-insensitive match
                lut = {k.lower(): k for k in profiles.keys()}
                k = lut.get(profile.lower())
                if k:
                    self._apply_profile(profiles[k])
                    applied.append('profile=' + k)
        if theme:
            if self.apply_builtin_theme(theme, quiet=True):
                applied.append('theme=' + theme)
        if tab_color:
            self.tab_color = tab_color.lower()
            self._apply_tab_color()
            self._apply_tab_title()
            applied.append('tab_color=' + self.tab_color)

        if applied:
            try:
                msg_status(_('ExTerminal: env overrides: {}').format(', '.join(applied)))
            except Exception:
                pass

    def close(self):
        if getattr(self, '_closed', False):
            return
        self._closed = True
        try:
            timer_proc(TIMER_STOP, self.timer_update, 20, tag='')
        except Exception:
            pass
        self.stop_t = True
        try:
            app_proc(PROC_BOTTOMPANEL_REMOVE, self.name)
        except Exception:
            pass
        try:
            dlg_proc(self.h_dlg, DLG_HIDE)
        except Exception:
            pass
        try:
            dlg_proc(self.h_dlg, DLG_FREE)
        except Exception:
            pass
        # help CudaText repaint after embedded form removal
        try:
            ed.focus()
        except Exception:
            pass
        try:
            ed.action(EDACTION_UPDATE)
        except Exception:
            pass
        try:
            ed.cmd(cmds.cmd_RepaintEditor)
        except Exception:
            pass


class ControlTh(Thread):
    def __init__(self, Cmd):
        Thread.__init__(self, daemon=True)
        self.Cmd = Cmd

    def add_buf(self, s):
        self.Cmd.block.acquire()

        self.Cmd.btextchanged = True
        self.Cmd.btext += s

        self.Cmd.block.release()

    def run(self):
        while True:
            if self.Cmd.stop_t:
                return
            if IS_WIN:
                if not self.Cmd.shell.is_alive:
                    # shell will be restarted automatically
                    self.Cmd.shell = None
                    return
                s = self.Cmd.shell.read()
            else:
                if self.Cmd.shell.poll() is not None:
                    # shell will be restarted automatically
                    self.Cmd.shell = None
                    return
                s = os.read(self.Cmd.master,8)
                # Note: asciinema play https://asciinema.org/a/439918

            if s:
                if DEBUG_READ:
                    print(s)
                self.add_buf(s)
            else:
                sleep(0.05) # reduces CPU usage while doing nothing!

def get_hotkeys(plugcmd):
    lcmds   = app_proc(PROC_GET_COMMANDS, '')
    try:
        cfg_keys = [
            (cmd['key1'], cmd['key2'])
            for cmd in lcmds
            if cmd['type'] == 'plugin'
            and cmd['p_module'] == 'cuda_exterminal'
            and cmd['p_method'] == plugcmd
        ][0]
    except Exception:
        return ()
    return cfg_keys

def is_toggle_focus_hotkey(key, data):
    str_key =\
    ('Meta+' if 'm' in data else '')+\
    ('Shift+' if 's' in data else '')+\
    ('Ctrl+' if 'c' in data else '')+\
    ('Alt+' if 'a' in data else '')+\
    app_proc(PROC_HOTKEY_INT_TO_STR, key)

    for hotkey in get_hotkeys('toggle_focus'):
        if hotkey and str_key == hotkey:
            return True
    return False
