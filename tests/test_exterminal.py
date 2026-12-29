"""Unit tests for cuda_exterminal helpers (with CudaText API mocks)."""
import os
import sys
import types
import unittest
import importlib
import inspect
from unittest import mock


def _make_cudatext_mock():
    m = types.ModuleType('cudatext')
    m.__path__ = []  # package-like

    def __getattr__(name):
        # Return a harmless default for constants/functions.
        if name.startswith('PROP_') or name.startswith('PROC_') or name.startswith('DLG_') \
           or name.startswith('MENU_') or name.startswith('ALIGN_') or name.startswith('COLOR_') \
           or name.startswith('EDACTION_') or name.startswith('DBORDER_') or name.startswith('MB_') \
           or name.startswith('ID_') or name.startswith('CARET_') or name.startswith('TIMER_') \
           or name.startswith('APP_') or name.startswith('LOG_') or name.startswith('CURSOR_') \
           or name.startswith('STATUSBAR_') or name.startswith('BTNKIND_') or name.startswith('SPLITTER_') \
           or name.startswith('FINDER_') or name.startswith('HINTPOS_') or name.startswith('VMODE_') \
           or name.startswith('MARKERS_') or name.startswith('SCROLLSTYLE_') or name.startswith('LEXER_') \
           or name.startswith('GROUPS_') or name.startswith('FOLDING_') or name.startswith('COMMANDS_') \
           or name.startswith('TOOLBAR_') or name.startswith('BTN_') or name.startswith('TREE_') \
           or name.startswith('LISTBOX_') or name.startswith('IMAGELIST_') or name.startswith('IMAGE_') \
           or name.startswith('CANVAS_') or name.startswith('BITMAP_') or name.startswith('GAP_') \
           or name.startswith('DIM_') or name.startswith('DECOR_') or name.startswith('HOTSPOT_') \
           or name.startswith('INI_') or name.startswith('EDSTATE_') or name.startswith('APPSTATE_') \
           or name.startswith('WND_') or name.startswith('FONT_') or name.startswith('PEN_') \
           or name.startswith('BRUSH_') or name.startswith('ANTIALIAS_') or name.startswith('TOKEN_') \
           or name.startswith('LINESTATE_') or name.startswith('LINENUM_') or name.startswith('WRAP_') \
           or name.startswith('DMENU_') or name.startswith('CLIP_') or name.startswith('BOOKMARK') \
           or name.startswith('DIRW') or name.startswith('LINEEND_') or name.startswith('CONVERT_') \
           or name.startswith('SEL_') or name.startswith('EMMET_'):
            return 0
        # callable defaults
        def _fn(*a, **k):
            return None
        return _fn

    m.__getattr__ = __getattr__  # type: ignore[attr-defined]

    # explicit names used during import / module body
    m.MB_OK = 0
    m.MB_ICONERROR = 0
    m.MB_ICONWARNING = 0
    m.MB_ICONQUESTION = 0
    m.MB_YESNO = 0
    m.ID_YES = 1
    m.ID_NO = 0
    m.APP_DIR_SETTINGS = 'settings'
    m.PROP_FN = 0
    m.PROP_FOCUSED = 0
    m.PROC_IDLE = 0
    m.PROC_BOTTOMPANEL_ACTIVATE = 0
    m.PROC_BOTTOMPANEL_ADD_DIALOG = 0
    m.PROC_BOTTOMPANEL_REMOVE = 0
    m.PROC_BOTTOMPANEL_SET_PROP = 0
    m.PROC_THEME_UI_DICT_GET = 0
    m.PROC_HOTKEY_INT_TO_STR = 0
    m.PROC_GET_COMMANDS = 0
    m.PROC_EXEC_PYTHON = 0
    m.PROC_SET_CLIP = 0
    m.PROC_GET_CLIP = 0
    m.DLG_CREATE = 0
    m.DLG_PROP_SET = 0
    m.DLG_PROP_GET = 0
    m.DLG_CTL_ADD = 0
    m.DLG_CTL_PROP_SET = 0
    m.DLG_CTL_PROP_GET = 0
    m.DLG_FREE = 0
    m.DLG_HIDE = 0
    m.MENU_CREATE = 0
    m.MENU_ADD = 0
    m.MENU_SET_ENABLED = 0
    m.MENU_SHOW = 0
    m.EDACTION_UPDATE = 0
    m.DBORDER_SIZE = 0
    m.ALIGN_TOP = 0
    m.ALIGN_CLIENT = 0
    m.CARET_OPTION_NO_SCROLL = 0
    m.COLOR_ID_TextFont = 0
    m.COLOR_ID_TextBg = 0
    m.TIMER_START = 0
    m.TIMER_START_ONE = 0
    m.TIMER_STOP = 0
    m.SCROLLSTYLE_HIDE = 0

    def app_path(kind):
        return '/tmp/cudatext-test-settings'
    m.app_path = app_path

    def app_api_version():
        return '1.0.500'
    m.app_api_version = app_api_version

    def app_proc(proc, arg=''):
        if proc == m.PROC_GET_COMMANDS:
            return []
        if proc == m.PROC_THEME_UI_DICT_GET:
            return {
                'TabBg': {'color': 0},
                'TabFont': {'color': 0},
                'EdTextFont': {'color': 0xFFFFFF},
                'EdTextBg': {'color': 0x000000},
            }
        if proc == m.PROC_HOTKEY_INT_TO_STR:
            return ''
        return None
    m.app_proc = app_proc

    def ini_read(fn, sec, key, val=''):
        return val
    def ini_write(fn, sec, key, val):
        return None
    m.ini_read = ini_read
    m.ini_write = ini_write

    def msg_box(*a, **k):
        return 0
    def msg_status(*a, **k):
        return None
    def dlg_input(*a, **k):
        return ''
    def dlg_proc(*a, **k):
        return 0
    def menu_proc(*a, **k):
        return 0
    def timer_proc(*a, **k):
        return None
    def file_open(*a, **k):
        return None

    m.msg_box = msg_box
    m.msg_status = msg_status
    m.dlg_input = dlg_input
    m.dlg_proc = dlg_proc
    m.menu_proc = menu_proc
    m.timer_proc = timer_proc
    m.file_open = file_open

    class _DummyEd:
        def get_prop(self, *a, **k):
            return ''
        def focus(self):
            return None
        def cmd(self, *a, **k):
            return None
        def action(self, *a, **k):
            return None
        def get_text_sel(self):
            return ''
        def get_carets(self):
            return [(0, 0)]
        def get_text_line(self, n):
            return ''
        def get_line_count(self):
            return 0
        def set_caret(self, *a, **k):
            return None
    m.ed = _DummyEd()
    m.Editor = object

    # export names for `from cudatext import *`
    m.__all__ = [k for k in vars(m).keys() if not k.startswith('_')]
    return m


def _install_mocks():
    # Keep real os/sys/json etc. Mock CudaText-specific modules.
    sys.modules['cudatext'] = _make_cudatext_mock()

    m_cmd = types.ModuleType('cudatext_cmd')
    def _cmd_getattr(name):
        return 0
    m_cmd.__getattr__ = _cmd_getattr  # type: ignore[attr-defined]
    sys.modules['cudatext_cmd'] = m_cmd

    m_keys = types.ModuleType('cudatext_keys')
    def _keys_getattr(name):
        return 0
    m_keys.__getattr__ = _keys_getattr  # type: ignore[attr-defined]
    # common keys
    for n in ['VK_ENTER','VK_TAB','VK_DELETE','VK_BACKSPACE','VK_UP','VK_DOWN','VK_RIGHT','VK_LEFT',
              'VK_PAGEUP','VK_PAGEDOWN','VK_HOME','VK_END','VK_ESCAPE','VK_SPACE','VK_INSERT']:
        setattr(m_keys, n, hash(n) % 1000)
    for i in range(1, 13):
        setattr(m_keys, f'VK_F{i}', 100+i)
    sys.modules['cudatext_keys'] = m_keys

    m_cudax = types.ModuleType('cudax_lib')
    def get_translation(_fn):
        return lambda s: s
    def get_opt(*a, **k):
        return None
    m_cudax.get_translation = get_translation
    m_cudax.get_opt = get_opt
    sys.modules['cudax_lib'] = m_cudax

    # Mock memoscreen / conpty submodules so terminal can import.
    m_memoscreen = types.ModuleType('cuda_exterminal.memoscreen')
    class Dummy:
        def __init__(self, *a, **k): pass
    m_memoscreen.MemoScreen = Dummy
    m_memoscreen.DebugScreen = Dummy
    m_memoscreen.Stream = Dummy
    m_memoscreen.ctrl = types.SimpleNamespace(ESC='\x1b', BS='\x7f', DEL='\x7f')
    m_memoscreen.colmap = {}
    sys.modules['cuda_exterminal.memoscreen'] = m_memoscreen

    m_conpty_pkg = types.ModuleType('cuda_exterminal.conpty')
    m_conpty = types.ModuleType('cuda_exterminal.conpty.conpty')
    m_conpty.ConPty = Dummy
    sys.modules['cuda_exterminal.conpty'] = m_conpty_pkg
    sys.modules['cuda_exterminal.conpty.conpty'] = m_conpty

    # Ensure settings dir exists for code that may touch it.
    os.makedirs('/tmp/cudatext-test-settings', exist_ok=True)


def _import_fresh():
    _install_mocks()
    # Remove cached plugin modules so mocks apply.
    for name in list(sys.modules.keys()):
        if name == 'cuda_exterminal' or name.startswith('cuda_exterminal.'):
            # keep our memoscreen/conpty mocks
            if name in ('cuda_exterminal.memoscreen', 'cuda_exterminal.conpty', 'cuda_exterminal.conpty.conpty'):
                continue
            del sys.modules[name]
    # Also need the package itself loadable from this folder.
    # Add parent of cuda_exterminal to path.
    here = os.path.dirname(os.path.abspath(__file__))
    pkg_dir = os.path.dirname(here)
    parent = os.path.dirname(pkg_dir)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    # Reinstall mocks after purge (purge may have removed them)
    _install_mocks()
    mod = importlib.import_module('cuda_exterminal')
    return mod


class TestExTerminalHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _import_fresh()

    def test_str_to_bool(self):
        self.assertTrue(self.mod.str_to_bool('1'))
        self.assertFalse(self.mod.str_to_bool('0'))
        self.assertFalse(self.mod.str_to_bool(''))
        self.assertTrue(self.mod.str_to_bool('true'))

    def test_bool_to_str(self):
        self.assertEqual(self.mod.bool_to_str(True), 'true')
        self.assertEqual(self.mod.bool_to_str(False), 'false')

    def test_terminal_number(self):
        self.assertEqual(self.mod._terminal_number('ExTerminal 1'), 1)
        self.assertEqual(self.mod._terminal_number('ExTerminal 12'), 12)
        self.assertEqual(self.mod._terminal_number('ExTerminal'), 0)
        self.assertEqual(self.mod._terminal_number(''), 0)

    def test_numbered_icon_path(self):
        # Canonical unified naming in icons/ subfolder:
        #   icons/ex_terminal_N.png / icons/ex_terminal_active_N.png
        p = self.mod._numbered_icon_path('/tmp/ex_terminal.png', 2, active=False)
        self.assertEqual(p, '/tmp/icons/ex_terminal_2.png')
        p = self.mod._numbered_icon_path('/tmp/ex_terminal.png', 3, active=True)
        self.assertEqual(p, '/tmp/icons/ex_terminal_active_3.png')

    def test_ensure_numbered_icon_generates_in_icons_dir(self):
        import tempfile, shutil
        from PIL import Image
        td = tempfile.mkdtemp(prefix='exterm-icons-')
        try:
            base = os.path.join(td, 'ex_terminal.png')
            Image.new('RGBA', (20, 20), (40, 50, 60, 255)).save(base)
            out = self.mod._ensure_numbered_icon(base, 1, active=False)
            self.assertTrue(out.endswith(os.path.join('icons', 'ex_terminal_1.png')), out)
            self.assertTrue(os.path.isfile(out))
            out2 = self.mod._ensure_numbered_icon(base, 1, active=True)
            self.assertTrue(out2.endswith(os.path.join('icons', 'ex_terminal_active_1.png')), out2)
            self.assertTrue(os.path.isfile(out2))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_icon_for_terminal_numbering(self):
        cmd = self.mod.Command.__new__(self.mod.Command)
        t1 = types.SimpleNamespace(name='ExTerminal 1')
        t2 = types.SimpleNamespace(name='ExTerminal 2')
        cmd.terminals = [t1, t2]
        icon1 = cmd._icon_for_terminal(t1, active=False)
        icon2 = cmd._icon_for_terminal(t2, active=True)
        # _ensure_numbered_icon() prefers pre-generated ex_terminal_1.png /
        # ex_terminal_active_2.png and falls back to ex_terminal_n1.png /
        # ex_terminal_active_n2.png when those files are absent.
        self.assertTrue('_n1' in icon1 or '_1.png' in icon1, icon1)
        self.assertTrue('_active_n2' in icon2 or '_active_2.png' in icon2, icon2)

    def test_main_button_switches_state_icon(self):
        cmd = self.mod.Command.__new__(self.mod.Command)
        calls = []
        cmd._set_bottompanel_icon = lambda name, icon, hint: calls.append((name, icon, hint))
        cmd._last_icon_state = None
        t1 = types.SimpleNamespace(name='ExTerminal 1')
        cmd.terminals = [t1]
        cmd.last_touched = t1

        cmd._update_terminal_icons(active=t1)
        main_calls = [c for c in calls if c[0] == 'ExTerminal']
        tab_calls = [c for c in calls if c[0] == t1.name]
        self.assertTrue(main_calls)
        self.assertTrue(tab_calls)
        # The start button is never re-enumerated: it stays the red chevron icon.
        self.assertEqual(main_calls[-1][1], self.mod.fn_icon_start)
        # The opened terminal tab carries its own number badge (terminal 1).
        self.assertTrue('_1.png' in tab_calls[-1][1] or '_n1' in tab_calls[-1][1], tab_calls[-1][1])

        calls[:] = []
        cmd.terminals = []
        cmd.last_touched = None
        cmd._last_icon_state = None
        cmd._update_terminal_icons()
        inactive_calls = [c for c in calls if c[0] == 'ExTerminal']
        self.assertTrue(inactive_calls)
        # No terminals: still the same started icon (red outlined chevron badge).
        self.assertEqual(inactive_calls[-1][1], self.mod.fn_icon_start)

    def test_start_icon_never_enumerated(self):
        # Terminal 0 is the start control: active/inactive are both the chevron.
        out = self.mod._ensure_numbered_icon(self.mod.fn_icon, 0, active=False)
        self.assertEqual(out, self.mod.fn_icon_start)
        out = self.mod._ensure_numbered_icon(self.mod.fn_icon, 0, active=True)
        self.assertEqual(out, self.mod.fn_icon_start)

        cmd = self.mod.Command.__new__(self.mod.Command)
        t0 = types.SimpleNamespace(name='ExTerminal 0')
        self.assertEqual(cmd._icon_for_terminal(t0, active=False), self.mod.fn_icon_start)
        self.assertEqual(cmd._icon_for_terminal(t0, active=True), self.mod.fn_icon_start)


    def test_next_terminal_number_reuses_and_limits(self):
        cmd = self.mod.Command.__new__(self.mod.Command)
        cmd.terminals = []
        self.assertEqual(cmd._next_terminal_number(), 1)
        cmd.terminals = [types.SimpleNamespace(name='ExTerminal 1')]
        self.assertEqual(cmd._next_terminal_number(), 2)
        cmd.terminals = [types.SimpleNamespace(name='ExTerminal 2'), types.SimpleNamespace(name='ExTerminal 4')]
        self.assertEqual(cmd._next_terminal_number(), 1)
        cmd.terminals = [types.SimpleNamespace(name='ExTerminal {}'.format(i)) for i in range(1, self.mod.TERMINALS_LIMIT + 1)]
        self.assertEqual(cmd._next_terminal_number(), self.mod.TERMINALS_LIMIT + 1)

    def test_normalize_shell_known(self):
        self.assertEqual(self.mod.normalize_shell('bash', ['bash', 'fish', 'zsh'], 'bash'), 'bash')
        self.assertEqual(self.mod.normalize_shell('fish', ['bash', 'fish', 'zsh'], 'bash'), 'fish')
        self.assertEqual(self.mod.normalize_shell('', ['bash', 'fish'], 'bash'), 'bash')
        self.assertEqual(self.mod.normalize_shell(None, ['bash', 'fish'], 'bash'), 'bash')

    def test_normalize_shell_custom_path_kept(self):
        # custom shell path should be preserved
        self.assertEqual(self.mod.normalize_shell('/usr/bin/zsh', ['bash', 'fish'], 'bash'), '/usr/bin/zsh')

    def test_normalize_codepage(self):
        self.assertEqual(self.mod.normalize_codepage('auto'), 'auto')
        self.assertEqual(self.mod.normalize_codepage(''), 'auto')
        self.assertEqual(self.mod.normalize_codepage(None), 'auto')
        self.assertEqual(self.mod.normalize_codepage('866'), '866')
        self.assertEqual(self.mod.normalize_codepage('cp866'), '866')
        self.assertEqual(self.mod.normalize_codepage('65001'), '65001')
        self.assertEqual(self.mod.normalize_codepage('850'), '850')
        self.assertEqual(self.mod.normalize_codepage('garbage'), 'auto')

    def test_encoding_for_codepage(self):
        self.assertEqual(self.mod.encoding_for_codepage(65001), 'utf-8')
        self.assertEqual(self.mod.encoding_for_codepage(866), 'cp866')
        self.assertEqual(self.mod.encoding_for_codepage(850), 'cp850')
        # None falls back to utf-8 in implementation
        self.assertEqual(self.mod.encoding_for_codepage(None), 'utf-8')

    def test_shell_type_checks(self):
        self.assertTrue(self.mod.is_powershell('powershell'))
        self.assertTrue(self.mod.is_powershell('powershell.exe'))
        self.assertFalse(self.mod.is_powershell('cmd.exe'))
        self.assertTrue(self.mod.is_cmdexe('cmd.exe'))
        self.assertTrue(self.mod.is_cmdexe('cmd'))
        self.assertFalse(self.mod.is_cmdexe('bash'))

    def test_is_external_terminal(self):
        self.assertTrue(self.mod.is_external_terminal('kitty'))
        self.assertTrue(self.mod.is_external_terminal('zutty'))
        self.assertTrue(self.mod.is_external_terminal('/usr/bin/zutty -e bash'))
        self.assertFalse(self.mod.is_external_terminal('bash'))
        self.assertFalse(self.mod.is_external_terminal('zsh'))

    def test_external_terminal_launch_is_single_and_hides_panel(self):
        # One activation must create exactly one zutty window and must hide the
        # bottom panel so no empty ExTerminal area is left behind.
        cmd = self.mod.Command.__new__(self.mod.Command)
        cmd.terminals = []
        cmd.last_touched = None
        cmd._last_icon_state = None
        cmd._last_external_launch = ('', 0.0)
        cmd._external_processes = []
        cmd._external_poll_timer_started = False
        cmd._update_terminal_icons = lambda active=None: None

        old_is_win = self.mod.IS_WIN
        old_is_mac = self.mod.IS_MAC
        old_hide_cmd = self.mod.cmds.cmd_HideBottomPanel
        self.mod.IS_WIN = False
        self.mod.IS_MAC = False
        self.mod.cmds.cmd_HideBottomPanel = 4321
        cmd.shell_unix = '/usr/bin/zutty -e bash'
        cmd.shell_mac = 'bash'
        cmd.shell_win = 'cmd.exe'
        cmd.shell_str = ''
        try:
            with mock.patch('subprocess.Popen') as popen, mock.patch('subprocess.run'), \
                 mock.patch.object(self.mod.ed, 'cmd') as ed_cmd:
                cmd.new_terminal_tab()
                cmd.new_terminal_tab()
        finally:
            self.mod.IS_WIN = old_is_win
            self.mod.IS_MAC = old_is_mac
            self.mod.cmds.cmd_HideBottomPanel = old_hide_cmd

        self.assertEqual(popen.call_count, 1)
        self.assertEqual(popen.call_args[0][0], ['/usr/bin/zutty', '-e', 'bash'])
        self.assertEqual(len(cmd._external_processes), 1)
        self.assertTrue(any(c.args and c.args[0] == 4321 for c in ed_cmd.call_args_list))

    def test_external_terminal_exit_hides_bottom_panel(self):
        cmd = self.mod.Command.__new__(self.mod.Command)
        cmd.terminals = []
        hidden = []
        cmd._hide_bottom_panel = lambda: hidden.append(True)
        cmd._external_poll_timer_started = True
        proc = mock.Mock()
        proc.poll.return_value = 0
        cmd._external_processes = [proc]

        old_timer_proc = self.mod.timer_proc
        stopped = []
        self.mod.timer_proc = lambda *a, **k: stopped.append((a, k))
        try:
            cmd._poll_external_terminals()
        finally:
            self.mod.timer_proc = old_timer_proc

        self.assertEqual(cmd._external_processes, [])
        self.assertEqual(hidden, [True])
        self.assertFalse(cmd._external_poll_timer_started)
        self.assertTrue(stopped)

    def test_shell_basename_display(self):
        self.assertEqual(self.mod.shell_basename_display('powershell.exe'), 'powershell')
        self.assertEqual(self.mod.shell_basename_display('cmd.exe'), 'cmd.exe')
        self.assertEqual(self.mod.shell_basename_display('bash'), 'bash')

    def test_resolve_windows_codepage_auto_non_windows(self):
        # On linux (IS_WIN False in our module? depends) force behavior
        mod = self.mod
        old = mod.IS_WIN
        try:
            mod.IS_WIN = False
            self.assertIsNone(mod.resolve_windows_codepage('auto', 'bash'))
        finally:
            mod.IS_WIN = old

    def test_resolve_windows_codepage_explicit(self):
        mod = self.mod
        old = mod.IS_WIN
        try:
            mod.IS_WIN = True
            self.assertEqual(mod.resolve_windows_codepage('866', 'cmd.exe'), 866)
            self.assertEqual(mod.resolve_windows_codepage('65001', 'powershell'), 65001)
        finally:
            mod.IS_WIN = old

    def test_resolve_windows_codepage_auto_windows10(self):
        mod = self.mod
        old_win, old_major, old_getcp = mod.IS_WIN, mod.get_windows_major, mod.get_windows_console_cp
        try:
            mod.IS_WIN = True
            mod.get_windows_major = lambda: 10
            mod.get_windows_console_cp = lambda: 866
            # Win10+ should prefer UTF-8
            self.assertEqual(mod.resolve_windows_codepage('auto', 'cmd.exe'), 65001)
            self.assertEqual(mod.resolve_windows_codepage('auto', 'powershell'), 65001)
        finally:
            mod.IS_WIN, mod.get_windows_major, mod.get_windows_console_cp = old_win, old_major, old_getcp

    def test_resolve_windows_codepage_auto_win7(self):
        mod = self.mod
        old_win, old_major, old_getcp = mod.IS_WIN, mod.get_windows_major, mod.get_windows_console_cp
        try:
            mod.IS_WIN = True
            mod.get_windows_major = lambda: 6
            mod.get_windows_console_cp = lambda: 866
            # Win7 powershell defaults to utf-8 by our rule
            self.assertEqual(mod.resolve_windows_codepage('auto', 'powershell'), 65001)
            # Win7 cmd uses detected OEM cp
            self.assertEqual(mod.resolve_windows_codepage('auto', 'cmd.exe'), 866)
        finally:
            mod.IS_WIN, mod.get_windows_major, mod.get_windows_console_cp = old_win, old_major, old_getcp


class TestTerminalHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mod = _import_fresh()
        # terminal module is imported by package; access it
        cls.term = sys.modules['cuda_exterminal.terminal']

    def test_is_powershell_cmd(self):
        self.assertTrue(self.term._is_powershell_cmd('powershell'))
        self.assertTrue(self.term._is_powershell_cmd('powershell.exe'))
        self.assertTrue(self.term._is_powershell_cmd('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'))
        self.assertFalse(self.term._is_powershell_cmd('cmd.exe'))

    def test_is_cmdexe_cmd(self):
        self.assertTrue(self.term._is_cmdexe_cmd('cmd.exe'))
        self.assertTrue(self.term._is_cmdexe_cmd('cmd'))
        self.assertFalse(self.term._is_cmdexe_cmd('bash'))

    def test_is_zutty_cmd(self):
        self.assertTrue(self.term._is_zutty_cmd('zutty'))
        self.assertTrue(self.term._is_zutty_cmd('/usr/bin/zutty'))
        self.assertFalse(self.term._is_zutty_cmd('kitty'))

    def test_close_button_small_square_top_right(self):
        self.assertEqual(self.term.CLOSE_BUTTON_CAPTION, '\u00d7')
        self.assertEqual(self.term.CLOSE_BUTTON_SIZE, 22)
        self.assertEqual(self.term.CLOSE_BUTTON_MARGIN_X, 2)
        self.assertEqual(self.term.CLOSE_BUTTON_MARGIN_Y, 1)
        self.assertEqual(self.term.TERMINAL_HEADER_HEIGHT, 24)
        src = inspect.getsource(self.term.Terminal.__init__)
        self.assertIn("'name': 'btn_close'", src)
        self.assertIn("'cap': _(CLOSE_BUTTON_CAPTION)", src)
        self.assertIn("'hint': _('Close')", src)
        self.assertIn("'align': ALIGN_NONE", src)
        self.assertIn("'w': CLOSE_BUTTON_SIZE", src)
        self.assertIn("'h': CLOSE_BUTTON_SIZE", src)
        self.assertIn("'a_l': None", src)
        self.assertIn("'a_b': None", src)
        self.assertIn("'a_r': ('', ']')", src)
        self.assertIn("'a_t': ('', '[')", src)
        self.assertIn("'sp_r': CLOSE_BUTTON_MARGIN_X", src)
        self.assertIn("'sp_t': CLOSE_BUTTON_MARGIN_Y", src)
        self.assertIn("'h': TERMINAL_HEADER_HEIGHT", src)
        self.assertIn("'vis': self.opt_show_caption", src)

    def test_shell_launch_command_plain(self):
        # On non-Windows platform tests run on linux, so just returns original
        self.assertEqual(self.term._shell_launch_command('bash', None), 'bash')
        self.assertEqual(self.term._shell_launch_command('zsh', None), 'zsh')

    def test_shell_rcfile_disabled(self):
        self.assertIsNone(self.term._shell_rcfile('bash', False))
        self.assertIsNone(self.term._shell_rcfile('zsh', False))

    def test_shell_rcfile_bash(self):
        rc = self.term._shell_rcfile('bash', True)
        self.assertIsNotNone(rc)
        self.assertEqual(rc[0], 'bash')
        self.assertEqual(rc[1][0], 'bash')
        self.assertIn('--rcfile', rc[1])

    def test_shell_rcfile_zsh(self):
        rc = self.term._shell_rcfile('zsh', True)
        self.assertIsNotNone(rc)
        self.assertEqual(rc[0], 'zsh')
        self.assertEqual(rc[1], ['zsh'])
        # has zdotdir
        self.assertTrue(len(rc) >= 4)
        self.assertTrue(rc[3])

    def test_shell_rcfile_fish(self):
        rc = self.term._shell_rcfile('fish', True)
        self.assertIsNotNone(rc)
        self.assertEqual(rc[0], 'fish')
        self.assertIn('-C', rc[1])


if __name__ == '__main__':
    unittest.main()
