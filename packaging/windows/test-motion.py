"""Sample visible changes to Aorta's welcome animation on an interactive Windows desktop."""

import argparse
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time


user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
user.GetDC.restype = w.HDC
gdi.CreateCompatibleDC.restype = w.HDC
gdi.CreateCompatibleBitmap.restype = w.HBITMAP
gdi.SelectObject.restype = w.HGDIOBJ


def editor_window(process):
    matches = []

    @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def find(hwnd, _):
        pid = w.DWORD()
        user.GetWindowThreadProcessId(w.HWND(hwnd), c.byref(pid))
        if pid.value == process.pid and user.IsWindowVisible(w.HWND(hwnd)):
            name = c.create_unicode_buffer(64)
            user.GetClassNameW(w.HWND(hwnd), name, len(name))
            if name.value == "gdkWindowToplevel":
                matches.append(w.HWND(hwnd))
        return True

    deadline = time.monotonic() + 10
    while process.poll() is None and time.monotonic() < deadline:
        user.EnumWindows(find, 0)
        if matches:
            return matches[0]
        time.sleep(.05)
    raise RuntimeError("Aorta did not open a window")


def measure(hwnd, seconds, large):
    rect = w.RECT()
    if not user.GetClientRect(hwnd, c.byref(rect)):
        raise c.WinError(c.get_last_error())
    width, height = rect.right, rect.bottom
    if width < 320 or height < 240:
        raise RuntimeError("Expected the Aorta editor window")
    # Include several moving vessels beside the heart. The heart itself has a
    # deliberate rest between beats. Read only this window, never the desktop.
    x = width * 2 // 5 if large else width * 3 // 4
    y, cols, rows = height // 6, 64, height // 2
    src = w.HDC(user.GetDC(hwnd))
    dst = w.HDC(gdi.CreateCompatibleDC(src))
    bitmap = w.HBITMAP(gdi.CreateCompatibleBitmap(src, cols, rows))
    previous = w.HGDIOBJ(gdi.SelectObject(dst, bitmap))
    pixels = c.create_string_buffer(cols * rows * 4)
    changes, samples = [], 0
    try:
        last = None
        start = time.perf_counter()
        while time.perf_counter() - start < seconds:
            if user.IsIconic(hwnd) or not user.IsWindowVisible(hwnd):
                raise RuntimeError("Keep the editor visible for the full sample")
            if not gdi.BitBlt(dst, 0, 0, cols, rows, src, x, y, 0x00CC0020):  # SRCCOPY
                raise c.WinError(c.get_last_error())
            if not gdi.GetBitmapBits(bitmap, len(pixels), pixels):
                raise c.WinError(c.get_last_error())
            samples += 1
            now = time.perf_counter()
            frame = pixels.raw
            if last is not None and frame != last:
                changes.append(now)
            last = frame
            time.sleep(.002)
        elapsed = time.perf_counter() - start
    finally:
        gdi.SelectObject(dst, previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dst)
        user.ReleaseDC(hwnd, src)
    if len(changes) < 3:
        raise RuntimeError("No sustained animation detected in the vessel strip")
    gaps = [(b - a) * 1000 for a, b in zip(changes, changes[1:])]
    p95 = statistics.quantiles(gaps, n=20, method="inclusive")[-1]
    print(f"{width}x{height} client, {user.GetDpiForWindow(hwnd)} DPI, "
          f"{samples / elapsed:.0f} samples/s over {elapsed:.1f}s")
    print(f"{len(changes) / elapsed:.1f} visual updates/s, "
          f"median {statistics.median(gaps):.1f} ms, p95 {p95:.1f} ms, max {max(gaps):.1f} ms")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("editor", type=Path)
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--insane", action="store_true")
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--maximize", action="store_true")
    size.add_argument("--simulate-150", action="store_true",
                      help="Render a 2560x1600 window at 144 GTK DPI on a 100%% desktop")
    parser.add_argument("--theme", default="pulse", choices=["pulse", "vein", "bone"])
    args = parser.parse_args()
    if not 1 <= args.seconds <= 300:
        parser.error("--seconds must be between 1 and 300")
    user.SetProcessDpiAwarenessContext(c.c_void_p(-4))  # PER_MONITOR_AWARE_V2
    with tempfile.TemporaryDirectory() as folder:
        settings = Path(folder) / "Aorta"
        settings.mkdir()
        (settings / "appearance").write_text(f"theme={args.theme}\ninsane={str(args.insane).lower()}\n")
        env = dict(os.environ, APPDATA=folder)
        if args.simulate_150:
            env["GDK_WIN32_FONT_RESOLUTION"] = "144"
        process = subprocess.Popen([args.editor.resolve()], cwd=folder, env=env,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        hwnd = None
        try:
            hwnd = editor_window(process)
            if args.maximize:
                user.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            if args.simulate_150:
                # Keep the test process's large client area even on a smaller monitor.
                time.sleep(.5)
                if not user.SetWindowPos(hwnd, 0, 0, 0, 2560, 1600, 0x0440):
                    raise c.WinError(c.get_last_error())
                print("Simulated 150% GTK layout, 2560x1600 window")
            time.sleep(1)
            measure(hwnd, args.seconds, args.simulate_150)
        finally:
            if hwnd and process.poll() is None:
                user.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()
