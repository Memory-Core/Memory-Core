"""Find and restore dedicated Chrome and Edge windows."""

import ctypes as ct
from ctypes import wintypes as win
import json
import ntpath
import subprocess
import time


SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SW_SHOWMINNOACTIVE = 7
SW_RESTORE = 9
SWP_SHOWWINDOW = 0x0040
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_HIDEWINDOW = 0x0080
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_CAPTION = 0x00C00000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
LWA_ALPHA = 0x0002
GW_OWNER = 4
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
WPF_RESTORETOMAXIMIZED = 0x0002
MONITOR_DEFAULTTONEAREST = 2


class MonitorInfo(ct.Structure):
    _fields_ = [("size", win.DWORD), ("monitor", win.RECT), ("work", win.RECT), ("flags", win.DWORD)]


class WindowPlacement(ct.Structure):
    _fields_ = [("length", win.UINT), ("flags", win.UINT), ("show_cmd", win.UINT),
                ("min_position", win.POINT), ("max_position", win.POINT), ("normal_position", win.RECT)]


def _uses_profile(argv, profile_dir):
    switches = []
    for arg in argv[1:]:
        if arg == "--":
            break
        # Chromium on Windows also accepts single dash and slash prefixes.
        prefix = next((p for p in ("--", "-", "/") if arg.startswith(p)), "")
        if prefix:
            name, _, value = arg[len(prefix):].partition("=")
            switches.append((name.lower(), value))
    if any(name == "type" for name, _ in switches):
        return False
    paths = [value for name, value in switches if name == "user-data-dir"]
    return (len(paths) == 1 and ntpath.isabs(paths[0])
            and ntpath.normcase(ntpath.normpath(paths[0])) == ntpath.normcase(ntpath.normpath(profile_dir)))


class WindowsChrome:
    def __init__(self):
        self.user = user = ct.WinDLL("user32", use_last_error=True)
        self.shell = shell = ct.WinDLL("shell32", use_last_error=True)
        self.kernel = kernel = ct.WinDLL("kernel32", use_last_error=True)
        self.enum_proc = ct.WINFUNCTYPE(win.BOOL, win.HWND, win.LPARAM)
        user.EnumWindows.argtypes = (self.enum_proc, win.LPARAM)
        user.GetWindowThreadProcessId.argtypes = (win.HWND, ct.POINTER(win.DWORD))
        user.GetWindow.argtypes = (win.HWND, win.UINT)
        user.GetWindow.restype = win.HWND
        user.GetClassNameW.argtypes = (win.HWND, win.LPWSTR, ct.c_int)
        user.GetWindowTextLengthW.argtypes = (win.HWND,)
        user.IsWindowVisible.argtypes = user.IsIconic.argtypes = (win.HWND,)
        user.GetForegroundWindow.restype = win.HWND
        user.SetForegroundWindow.argtypes = (win.HWND,)
        user.ShowWindowAsync.argtypes = (win.HWND, ct.c_int)
        user.MonitorFromRect.argtypes = (ct.POINTER(win.RECT), win.DWORD)
        user.MonitorFromRect.restype = win.HANDLE
        user.GetMonitorInfoW.argtypes = (win.HANDLE, ct.POINTER(MonitorInfo))
        user.GetWindowRect.argtypes = (win.HWND, ct.POINTER(win.RECT))
        user.GetWindowPlacement.argtypes = user.SetWindowPlacement.argtypes = (win.HWND, ct.POINTER(WindowPlacement))
        user.ShowWindow.argtypes = (win.HWND, ct.c_int)
        user.SetWindowPos.argtypes = (win.HWND, win.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, win.UINT)
        user.SetLayeredWindowAttributes.argtypes = (win.HWND, win.COLORREF, win.BYTE, win.DWORD)
        style_suffix = "LongPtrW" if ct.sizeof(ct.c_void_p) == 8 else "LongW"
        self.get_style = getattr(user, "GetWindow" + style_suffix)
        self.get_style.argtypes = (win.HWND, ct.c_int)
        self.get_style.restype = ct.c_ssize_t
        self.set_style = getattr(user, "SetWindow" + style_suffix)
        self.set_style.argtypes = (win.HWND, ct.c_int, ct.c_ssize_t)
        self.set_style.restype = ct.c_ssize_t
        shell.CommandLineToArgvW.argtypes = (win.LPCWSTR, ct.POINTER(ct.c_int))
        shell.CommandLineToArgvW.restype = ct.POINTER(win.LPWSTR)
        kernel.LocalFree.argtypes = (win.HLOCAL,)
        kernel.LocalFree.restype = win.HLOCAL

    def owner_pid(self, hwnd):
        pid = win.DWORD()
        self.user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
        return pid.value

    def minimized_frames(self):
        return self.frames(minimized_only=True)

    def frames(self, *, minimized_only=False):
        user = self.user
        frames = {}

        @self.enum_proc
        def collect(hwnd, _):
            if (user.IsWindowVisible(hwnd) and not user.GetWindow(hwnd, GW_OWNER)
                    and (not minimized_only or user.IsIconic(hwnd))):
                name = ct.create_unicode_buffer(128)
                user.GetClassNameW(hwnd, name, len(name))
                if (name.value == "Chrome_WidgetWin_1" and user.GetWindowTextLengthW(hwnd)
                        and self.get_style(hwnd, GWL_STYLE) & WS_CAPTION == WS_CAPTION):
                    if pid := self.owner_pid(hwnd):
                        frames[hwnd] = pid
            return True

        user.EnumWindows(collect, 0)
        return frames

    def _command_line_args(self, command_line):
        argc = ct.c_int()
        argv = self.shell.CommandLineToArgvW(command_line, ct.byref(argc))
        if not argv:
            return []
        try:
            return argv[:argc.value]
        finally:
            self.kernel.LocalFree(argv)

    def profile_pids(self, profile_dir, pids=None):
        if pids is not None and not pids:
            return set()
        browser_filter = "(Name='chrome.exe' OR Name='msedge.exe')"
        if pids is not None:
            queries = " OR ".join(f"ProcessId={pid}" for pid in sorted(pids))
            browser_filter += f" AND ({queries})"
        script = (
            "$ErrorActionPreference='Stop'; [Console]::OutputEncoding = [Text.UTF8Encoding]::new(); "
            f'$rows = @(Get-CimInstance Win32_Process -Filter "{browser_filter}" | '
            "Select-Object ProcessId,CommandLine); ConvertTo-Json -InputObject $rows -Compress"
        )
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                                capture_output=True, encoding="utf-8", timeout=5, check=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        return {row["ProcessId"] for row in json.loads(result.stdout) if row.get("CommandLine")
                and _uses_profile(self._command_line_args(row["CommandLine"]), profile_dir)}

    def reveal_profile(self, profile_dir):
        frames = self.frames()
        pids = self.profile_pids(profile_dir)
        windows = [(hwnd, pid) for hwnd, pid in frames.items() if pid in pids]
        if not windows:
            if pids:
                raise ValueError("The dedicated browser is already running. Wait for its window and run Open-Browser.cmd again.")
            return False
        if len(windows) > 1:
            raise ValueError("Several windows use this dedicated browser profile. Select the Gemini window from the taskbar.")
        hwnd, pid = windows[0]
        if self.owner_pid(hwnd) != pid:
            raise ValueError("The dedicated browser window changed. Run Open-Browser.cmd again.")
        self.reveal(hwnd)
        return True

    def reveal(self, hwnd):
        user = self.user
        if user.IsIconic(hwnd):
            if not user.ShowWindowAsync(hwnd, SW_RESTORE):
                raise ct.WinError(ct.get_last_error())
            deadline = time.monotonic() + 2
            while user.IsIconic(hwnd):
                if time.monotonic() >= deadline:
                    raise OSError("The dedicated browser window stayed minimized.")
                time.sleep(.05)

        rect = win.RECT()
        if not user.GetWindowRect(hwnd, ct.byref(rect)):
            raise ct.WinError(ct.get_last_error())
        style = self.get_style(hwnd, GWL_EXSTYLE)
        if style & WS_EX_TOOLWINDOW:
            self._set_extended_style(hwnd, (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW)
        if not user.MonitorFromRect(ct.byref(rect), 0):
            monitor = user.MonitorFromRect(ct.byref(rect), MONITOR_DEFAULTTONEAREST)
            info = MonitorInfo(size=ct.sizeof(MonitorInfo))
            if not monitor or not user.GetMonitorInfoW(monitor, ct.byref(info)):
                raise ct.WinError(ct.get_last_error())
            work = info.work
            width = min(rect.right - rect.left, work.right - work.left)
            height = min(rect.bottom - rect.top, work.bottom - work.top)
            x = work.left + (work.right - work.left - width) // 2
            y = work.top + (work.bottom - work.top - height) // 2
            if not user.SetWindowPos(hwnd, None, x, y, width, height, SWP_SHOWWINDOW | SWP_NOACTIVATE):
                raise ct.WinError(ct.get_last_error())
        if not user.SetForegroundWindow(hwnd) and not user.SetWindowPos(
                hwnd, None, 0, 0, 0, 0, SWP_SHOWWINDOW | SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE):
            raise ct.WinError(ct.get_last_error())

    def _set_extended_style(self, hwnd, style):
        ct.set_last_error(0)
        self.set_style(hwnd, GWL_EXSTYLE, style)
        if error := ct.get_last_error():
            raise ct.WinError(error)

    def restore_offscreen(self, hwnd):
        user = self.user
        width, height = 1280, 900
        left, top = user.GetSystemMetrics(SM_XVIRTUALSCREEN), user.GetSystemMetrics(SM_YVIRTUALSCREEN)
        x = min(-2400, left - width - 1)
        y = min(-2400, top - height - 1)
        flags = SWP_NOACTIVATE | SWP_NOZORDER
        style = self.get_style(hwnd, GWL_EXSTYLE)
        if style & WS_EX_LAYERED:
            raise OSError("Chrome already has a layered window style")

        # A visible iconic Chrome can take focus even with SW_SHOWNOACTIVATE.
        # Hide it first without activation and mask the frame until it is off-screen.
        self._set_extended_style(hwnd, style | WS_EX_LAYERED)
        hidden = False
        moved = False
        try:
            if not user.SetLayeredWindowAttributes(hwnd, 0, 0, LWA_ALPHA):
                raise ct.WinError(ct.get_last_error())
            if not user.SetWindowPos(hwnd, None, 0, 0, 0, 0, flags | SWP_HIDEWINDOW | SWP_NOMOVE | SWP_NOSIZE):
                raise ct.WinError(ct.get_last_error())
            hidden = True
            placement = WindowPlacement(length=ct.sizeof(WindowPlacement))
            if not user.GetWindowPlacement(hwnd, ct.byref(placement)):
                raise ct.WinError(ct.get_last_error())
            if placement.flags & WPF_RESTORETOMAXIMIZED:
                # Keep a normal frame so the taskbar can maximize it back onto a display.
                placement.flags &= ~WPF_RESTORETOMAXIMIZED
                placement.show_cmd = SW_HIDE
                if not user.SetWindowPlacement(hwnd, ct.byref(placement)):
                    raise ct.WinError(ct.get_last_error())
            user.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
            if user.IsIconic(hwnd):
                raise OSError("Chrome window remained minimized")
            if not user.SetWindowPos(hwnd, None, x, y, width, height, flags):
                raise ct.WinError(ct.get_last_error())
            rect = win.RECT()
            if not user.GetWindowRect(hwnd, ct.byref(rect)) or (rect.right > left and rect.bottom > top):
                raise OSError("Chrome window did not move off-screen")
            moved = True
        finally:
            if hidden and not moved:
                user.ShowWindow(hwnd, SW_SHOWMINNOACTIVE)
            self._set_extended_style(hwnd, self.get_style(hwnd, GWL_EXSTYLE) & ~WS_EX_LAYERED)
