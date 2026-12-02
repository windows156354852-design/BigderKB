# -*- coding: utf-8 -*-
"""
Bigder 鍵盤模擬 —— 用鍵盤＋滑鼠模擬 Xbox 360 / PS4 手把（Bigder 製作）
需求：Windows 10/11、Python 3.9+、pip install vgamepad keyboard
設定會存在同資料夾的 config.json（與命令列版 kb2xbox.py 共用格式）
"""
import ctypes
import json
import os
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import shutil
from fractions import Fraction
try:
    import pad_art                 # 立體手把底圖（PNG）
except Exception:
    pad_art = None

try:
    import keyboard
    import vgamepad as vg
    IMPORT_ERROR = None
except Exception as _e:  # 讓介面還是能打開，按「開始」時再提示
    keyboard = None
    vg = None
    IMPORT_ERROR = _e

APP_TITLE = "Bigder 鍵盤模擬"
APP_VERSION = "v1.5"
APP_DATE = "2026-12-02"   # 最後修改日期

# ---------------- 介面配色（拉絲槍灰金屬風） ----------------
C_BG = "#23272e"          # 機身
C_PLATE = "#2a2f37"       # 金屬面板
C_GROOVE = "#131519"      # 凹槽（輸入框、畫布）
C_FIELD = "#181b20"
C_BORDER = "#454c59"
C_EDGE = "#3c424e"
C_TXT = "#d1d5db"
C_TXT_HI = "#e5e7eb"
C_MUTED = "#8b93a1"
C_DIM = "#6b7280"
C_AMBER = "#f59e0b"
C_AMBER_HI = "#fbbf24"
C_CYAN = "#06b6d4"
C_GREEN = "#10b981"
C_RED = "#ef4444"
FONT = "Microsoft JhengHei UI"
MONO = "Consolas"


def apply_theme(root):
    """把 ttk 元件換成深色金屬風格"""
    root.configure(bg=C_BG)
    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", background=C_BG, foreground=C_TXT, fieldbackground=C_FIELD, bordercolor=C_BORDER,
                 darkcolor="#1b1e24", lightcolor="#3a404a", troughcolor="#111317", focuscolor=C_AMBER,
                 selectbackground=C_AMBER, selectforeground="#111", insertcolor=C_TXT, font=(FONT, 10))
    st.configure("TFrame", background=C_BG)
    st.configure("TLabel", background=C_BG, foreground=C_TXT)
    st.configure("TLabelframe", background=C_BG, bordercolor=C_EDGE, lightcolor=C_EDGE, darkcolor="#15171b",
                 relief="groove", borderwidth=2)
    st.configure("TLabelframe.Label", background=C_BG, foreground=C_AMBER_HI, font=(FONT, 10, "bold"))
    st.configure("TButton", background="#2f343e", foreground=C_TXT_HI, bordercolor="#48505e",
                 lightcolor="#414854", darkcolor="#1f2329", relief="raised", padding=(8, 1))
    st.map("TButton", background=[("pressed", "#181b20"), ("active", "#3b414c")],
           bordercolor=[("active", C_AMBER)], foreground=[("disabled", C_DIM)])
    st.configure("Amber.TButton", background=C_AMBER, foreground="#111317", bordercolor="#fde68a",
                 lightcolor="#fcd34d", darkcolor="#b45309", font=(FONT, 10, "bold"))
    st.map("Amber.TButton", background=[("pressed", "#d97706"), ("active", C_AMBER_HI)])
    st.configure("TMenubutton", background="#2f343e", foreground=C_TXT_HI, bordercolor="#48505e",
                 arrowcolor=C_MUTED, padding=(8, 3))
    st.map("TMenubutton", background=[("active", "#3b414c")])
    st.configure("TNotebook", background=C_BG, bordercolor=C_EDGE, tabmargins=(2, 4, 2, 0))
    st.configure("TNotebook.Tab", background="#1b1e24", foreground="#9ca3af", bordercolor=C_EDGE,
                 lightcolor="#2f343e", padding=(16, 6), font=(FONT, 10, "bold"))
    st.map("TNotebook.Tab", background=[("selected", C_BG), ("active", "#2b303a")],
           foreground=[("selected", C_AMBER_HI), ("active", C_TXT_HI)], lightcolor=[("selected", C_AMBER)],
           bordercolor=[("selected", C_AMBER)],
           expand=[("selected", (4, 6, 4, 0))],                       # 選中的頁籤放大
           padding=[("selected", (22, 9))], font=[("selected", (FONT, 12, "bold"))])
    st.configure("Red.TButton", background="#b91c1c", foreground="#ffffff", bordercolor="#fca5a5",
                 lightcolor="#ef4444", darkcolor="#7f1d1d", font=(FONT, 10, "bold"))
    st.map("Red.TButton", background=[("pressed", "#7f1d1d"), ("active", C_RED)])
    st.configure("Big.Amber.TButton", padding=(18, 6), font=(FONT, 12, "bold"))
    st.configure("Big.Red.TButton", padding=(18, 6), font=(FONT, 12, "bold"))
    for w in ("TCombobox", "TSpinbox", "TEntry"):
        st.configure(w, fieldbackground=C_FIELD, background="#2f343e", foreground=C_TXT_HI,
                     arrowcolor=C_MUTED, bordercolor="#3e4552", lightcolor="#2f343e", darkcolor="#111317",
                     insertcolor=C_TXT_HI)
    st.map("TCombobox", fieldbackground=[("readonly", C_FIELD)], foreground=[("readonly", C_AMBER_HI)],
           selectbackground=[("readonly", C_FIELD)], selectforeground=[("readonly", C_AMBER_HI)],
           bordercolor=[("focus", C_AMBER)])
    for w in ("TCheckbutton", "TRadiobutton"):
        st.configure(w, background=C_BG, foreground=C_TXT, indicatorbackground=C_FIELD,
                     indicatorforeground=C_AMBER, upperbordercolor=C_BORDER, lowerbordercolor="#111317")
        st.map(w, indicatorbackground=[("selected", C_AMBER), ("active", "#2f343e")],
               foreground=[("active", C_AMBER_HI)], background=[("active", C_BG)])
    st.configure("Horizontal.TScale", background="#5c6575", troughcolor="#111317", bordercolor="#7c8699",
                 lightcolor="#646d7d", darkcolor="#242830")
    st.map("Horizontal.TScale", background=[("active", C_AMBER)])
    st.configure("TSeparator", background=C_EDGE)
    st.layout("Hidden.TNotebook.Tab", [])                    # 頁籤自己畫（金屬按鈕），隱藏內建的
    st.configure("Hidden.TNotebook", background=C_BG, borderwidth=0, tabmargins=0)
    root.option_add("*TCombobox*Listbox.background", C_FIELD)
    root.option_add("*TCombobox*Listbox.foreground", C_TXT_HI)
    root.option_add("*TCombobox*Listbox.selectBackground", C_AMBER)
    root.option_add("*TCombobox*Listbox.selectForeground", "#111317")
    root.option_add("*Menu.background", "#2a2f37")
    root.option_add("*Menu.foreground", C_TXT_HI)
    root.option_add("*Menu.activeBackground", C_AMBER)
    root.option_add("*Menu.activeForeground", "#111317")
    root.option_add("*Toplevel.background", C_BG)

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")        # 舊版設定（第一次啟動時會轉成設定檔）
PROFILE_DIR = os.path.join(BASE_DIR, "設定檔")             # 每個設定檔一個 .json（檔名＝設定檔名稱）
STATE_PATH = os.path.join(BASE_DIR, "上次使用的設定檔.json")  # 記住上次用哪個設定檔
OLD_PROFILE_DIR = os.path.join(BASE_DIR, "profiles")       # 舊版資料夾名稱
OLD_STATE_PATH = os.path.join(BASE_DIR, "last_profile.json")
BAD_CHARS = '\\/:*?"<>|'


MAX_MS = 86400000          # 巨集時間上限（一天）；太大的整數加總後轉成小數會溢位


def num_or(v, default):
    """設定檔裡的數值：轉不成有限的數字（例如 "x"、null、NaN）就用預設值"""
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return default
    if f != f or f in (float("inf"), float("-inf")):
        return default
    return v if isinstance(v, (int, float)) else (int(f) if f.is_integer() else f)


def merge_default(cfg):
    """設定檔（包含別人分享、匯入的）一律經過這裡：型別或數值不對的欄位改回預設值，
    避免壞掉的設定讓介面或引擎丟出例外（存檔後每次開啟都當掉）"""
    base = json.loads(json.dumps(DEFAULT_CONFIG))
    d = json.loads(json.dumps(DEFAULT_CONFIG))
    base.update({k: v for k, v in cfg.items() if k not in ("mouse", "overlay")})
    if isinstance(cfg.get("mouse"), dict):
        base["mouse"].update(cfg["mouse"])
    for k in ("pad_type", "toggle_key", "half_stick_key"):
        if not isinstance(base[k], str):
            base[k] = d[k]
    # 輪詢頻率限制在 60～1000Hz：太大會讓引擎變成空轉迴圈吃滿 CPU
    base["poll_hz"] = int(max(60, min(1000, num_or(base["poll_hz"], d["poll_hz"]))))
    if not isinstance(base["mapping"], dict):
        base["mapping"] = d["mapping"]
    base["mapping"] = {k: v for k, v in base["mapping"].items() if isinstance(v, str) and v in ALL_ACTIONS}
    m = base["mouse"]
    for k, lo, hi in (("deadzone_px", 0, 2000), ("full_px", 1, 10000),
                      ("sensitivity", 0.01, 100), ("smoothing", 0, 0.95)):
        m[k] = max(lo, min(hi, num_or(m[k], d["mouse"][k])))
    if not isinstance(m["hold_key"], str):
        m["hold_key"] = d["mouse"]["hold_key"]
    for k in ("mode", "center", "stick"):
        if not isinstance(m.get(k), str):
            m[k] = d["mouse"][k]
    if not isinstance(m["buttons"], dict):
        m["buttons"] = d["mouse"]["buttons"]
    m["buttons"] = {k: v for k, v in m["buttons"].items()
                    if isinstance(v, str) and v in ALL_ACTIONS and k in MOUSE_VK}
    if not isinstance(base["macros"], list):
        base["macros"] = d["macros"]
    normalize_macros(base["macros"])
    return base


def list_profiles():
    if not os.path.isdir(PROFILE_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(PROFILE_DIR) if f.lower().endswith(".json"))


def profile_path(name):
    return os.path.join(PROFILE_DIR, name + ".json")

# (動作代碼, 顯示名稱)
LEFT_ACTIONS = [
    ("LS_UP", "左搖桿 ↑"), ("LS_DOWN", "左搖桿 ↓"), ("LS_LEFT", "左搖桿 ←"), ("LS_RIGHT", "左搖桿 →"),
    ("RS_UP", "右搖桿 ↑"), ("RS_DOWN", "右搖桿 ↓"), ("RS_LEFT", "右搖桿 ←"), ("RS_RIGHT", "右搖桿 →"),
    ("DPAD_UP", "十字鍵 ↑"), ("DPAD_DOWN", "十字鍵 ↓"), ("DPAD_LEFT", "十字鍵 ←"), ("DPAD_RIGHT", "十字鍵 →"),
]
RIGHT_ACTIONS = [
    ("A", "A"), ("B", "B"), ("X", "X"), ("Y", "Y"),
    ("LB", "LB 左肩鍵"), ("RB", "RB 右肩鍵"), ("LT", "LT 左扳機"), ("RT", "RT 右扳機"),
    ("BACK", "Back 返回"), ("START", "Start 開始"),
    ("LS", "按下左搖桿 L3"), ("RS", "按下右搖桿 R3"),
    ("GUIDE", "Guide 鍵"), ("TOUCHPAD", "觸控板（PS 限定）"),
]
XBOX_LABELS = dict(RIGHT_ACTIONS)
PS_LABELS = {"A": "✕ 叉叉", "B": "○ 圓圈", "X": "□ 方塊", "Y": "△ 三角",
             "LB": "L1", "RB": "R1", "LT": "L2", "RT": "R2", "BACK": "Share", "START": "Options",
             "LS": "L3 按下左搖桿", "RS": "R3 按下右搖桿", "GUIDE": "PS 鍵", "TOUCHPAD": "觸控板"}
XBOX_SHORT = {"DPAD_UP": "十字↑", "DPAD_DOWN": "十字↓", "DPAD_LEFT": "十字←", "DPAD_RIGHT": "十字→",
              "TOUCHPAD": "觸控板", "BACK": "Back", "START": "Start", "LS": "L3", "RS": "R3", "GUIDE": "Guide"}
PS_SHORT = dict(XBOX_SHORT, A="✕", B="○", X="□", Y="△", LB="L1", RB="R1", LT="L2", RT="R2",
                BACK="Share", START="Options", LS="L3", RS="R3", GUIDE="PS")
PAD_TYPES = [("xbox", "Xbox 360 手把"), ("ds4", "PS4 手把（DualShock 4）")]
SHORT = dict(XBOX_SHORT)        # 即時顯示用的簡短名稱（會隨手把類型切換）
ALL_ACTIONS = [a for a, _ in LEFT_ACTIONS + RIGHT_ACTIONS]
AXES = {"LS_UP", "LS_DOWN", "LS_LEFT", "LS_RIGHT", "RS_UP", "RS_DOWN", "RS_LEFT", "RS_RIGHT", "LT", "RT"}
BUTTON_NAMES = [a for a in ALL_ACTIONS if a not in AXES]

MOUSE_CHOICES = [("", "—"), ("left", "左鍵"), ("right", "右鍵"), ("middle", "中鍵"),
                 ("x1", "側鍵1"), ("x2", "側鍵2")]
MOUSE_VK = {"left": 0x01, "right": 0x02, "middle": 0x04, "x1": 0x05, "x2": 0x06}
TRIG_SEP = " + "                    # 組合鍵在設定檔裡的分隔，例如 "alt + 1"、"mouse_x1 + 1"
TOKEN_LABEL = {"mouse_left": "滑鼠左鍵", "mouse_right": "滑鼠右鍵", "mouse_middle": "滑鼠中鍵",
               "mouse_x1": "滑鼠側鍵1", "mouse_x2": "滑鼠側鍵2", "alt": "Alt", "ctrl": "Ctrl",
               "shift": "Shift", "left ctrl": "左Ctrl", "right ctrl": "右Ctrl", "left shift": "左Shift",
               "right shift": "右Shift", "right alt": "右Alt", "windows": "Win"}


def split_trigger(trig):
    return [t.strip().lower() for t in (trig or "").split(TRIG_SEP) if t.strip()]


def trigger_text(trig):
    toks = split_trigger(trig)
    if not toks:
        return ""
    return " + ".join(fmt_key(t) for t in toks)


HOLD_CHOICES = [("middle", "按住滑鼠中鍵"), ("right", "按住滑鼠右鍵"), ("left", "按住滑鼠左鍵"),
                ("x1", "按住側鍵1"), ("x2", "按住側鍵2"), ("", "一直啟用（不用按）")]

DEFAULT_CONFIG = {
    "pad_type": "xbox",
    "toggle_key": "f8",
    "quit_key": "f10",
    "half_stick_key": "left ctrl",
    "poll_hz": 250,
    "mapping": {
        "w": "LS_UP", "s": "LS_DOWN", "a": "LS_LEFT", "d": "LS_RIGHT",
        "up": "RS_UP", "down": "RS_DOWN", "left": "RS_LEFT", "right": "RS_RIGHT",
        "j": "A", "k": "B", "u": "X", "i": "Y",
        "q": "LB", "e": "RB", "z": "LT", "c": "RT",
        "t": "DPAD_UP", "g": "DPAD_DOWN", "f": "DPAD_LEFT", "h": "DPAD_RIGHT",
        "space": "A", "left shift": "LS", "r": "RS", "tab": "BACK", "enter": "START",
    },
    "mouse": {
        "enabled": True, "stick": "RS", "mode": "position", "center": "window",
        "deadzone_px": 30, "full_px": 200, "always_full": True,
        "sensitivity": 1.0, "smoothing": 0.5,
        "hold_key": "middle",
        "buttons": {"left": "RT", "right": "LT", "x1": "LB", "x2": "RB"},
    },
    "macros": [
        {"name": "範例：↓↘→ + X", "trigger": "1", "enabled": False, "timing": "press", "steps": [
            {"actions": ["LS_DOWN"], "hold_ms": 40, "gap_ms": 60},
            {"actions": ["LS_DOWN", "LS_RIGHT"], "hold_ms": 40, "gap_ms": 60},
            {"actions": ["LS_RIGHT"], "hold_ms": 40, "gap_ms": 40},
            {"actions": ["LS_RIGHT", "X"], "hold_ms": 60, "gap_ms": 0},
        ]},
    ],
}


def normalize_macros(macros):
    """v1.3 起「下一步間隔」從按下開始算（timing＝press）。
    舊版的間隔是從放開後才算：轉換成 新間隔＝按住＋舊間隔，播放出來的時間跟以前一模一樣。
    巨集可能來自別人分享的檔案：不是物件的巨集／步驟丟掉，型別不對的欄位改成空值或預設值"""
    if not isinstance(macros, list):
        return macros
    macros[:] = [m for m in macros if isinstance(m, dict)]
    for m in macros:
        for k in ("name", "trigger"):
            if not isinstance(m.get(k, ""), str):
                m[k] = ""
        steps = m.get("steps")
        steps = m["steps"] = [st for st in steps if isinstance(st, dict)] if isinstance(steps, list) else []
        del steps[MAX_STEPS:]                 # 超過步數上限的丟掉：上萬步會讓介面畫到當掉
        for st in steps:
            acts = st.get("actions", [])
            st["actions"] = [a for a in acts if isinstance(a, str)] if isinstance(acts, list) else []
            for k in ("hold_ms", "gap_ms"):
                if k in st:
                    st[k] = max(0, min(MAX_MS, num_or(st[k], 50)))
        if m.get("timing") != "press":
            for st in steps:
                st["gap_ms"] = max(1, int(st.get("hold_ms", 50))) + max(0, int(st.get("gap_ms", 50)))
            m["timing"] = "press"
        for st in steps:                      # v1.1 / v1.2 的試驗功能已移除
            st.pop("until", None)
            st.pop("keep", None)
    return macros
ACTION_LABELS = dict(LEFT_ACTIONS + RIGHT_ACTIONS)


def set_label_style(pad_type):
    """切換 Xbox / PS 的按鍵名稱（動作代碼不變，所以同一份設定兩種手把都能用）"""
    ACTION_LABELS.update(PS_LABELS if pad_type == "ds4" else XBOX_LABELS)
    SHORT.clear()
    SHORT.update(PS_SHORT if pad_type == "ds4" else XBOX_SHORT)
MAX_STEPS = 20


# ---------------- 滑鼠（Windows API） ----------------
_user32 = ctypes.windll.user32 if hasattr(ctypes, "windll") else None
_winmm = ctypes.windll.winmm if hasattr(ctypes, "windll") else None   # 提高計時精準度到 1 毫秒


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def cursor_pos():
    pt = _POINT()
    _user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def mouse_down(name):
    return bool(_user32.GetAsyncKeyState(MOUSE_VK[name]) & 0x8000)


def aim_center(where):
    if where == "window":
        hwnd = _user32.GetForegroundWindow()
        r = _RECT()
        if hwnd and _user32.GetWindowRect(hwnd, ctypes.byref(r)) and r.right > r.left:
            return (r.left + r.right) // 2, (r.top + r.bottom) // 2
    return _user32.GetSystemMetrics(0) // 2, _user32.GetSystemMetrics(1) // 2


class MouseStick:
    def __init__(self, m):
        self.mode = m.get("mode", "position")
        self.center_on = m.get("center", "window")
        self.dead = float(m.get("deadzone_px", 30))
        self.full = max(self.dead + 1, float(m.get("full_px", 200)))
        self.always_full = bool(m.get("always_full", True))
        self.sens = float(m.get("sensitivity", 1.0))
        self.smooth = min(0.95, max(0.0, float(m.get("smoothing", 0.5))))
        self.hold = m.get("hold_key", "")
        self.anchor = None
        self.vx = self.vy = 0.0
        self.engaged = False                  # 方向模式：目前是否已推出死區
        # 方向模式的平滑：250Hz 下 0.5 約只延遲 6 毫秒，但能消掉游標靠近中心時的方向亂跳
        self.aim_smooth = min(0.6, self.smooth)
        # 「拉繩」半徑：按住啟動鍵時，游標離中心超過這個距離，中心會跟著游標走，
        # 反方向瞄準只要把滑鼠往回帶一點點就好，不用拉回很遠的原點
        self.leash = max(self.dead + 15, 40.0) if self.always_full else self.full

    def held(self):
        if self.hold in MOUSE_VK:
            return mouse_down(self.hold)
        try:
            return keyboard.is_pressed(self.hold)
        except ValueError:
            return False

    def read(self):
        if self.hold:
            # 按住啟動鍵時：以「按下那一刻的游標位置」當中心；放開就回彈到中間
            if not self.held():
                self.anchor = None
                self.vx = self.vy = 0.0
                self.engaged = False
                return 0.0, 0.0
            if self.anchor is None:
                self.anchor = tuple(float(v) for v in cursor_pos())
                return 0.0, 0.0
            cx, cy = self.anchor
        else:
            cx, cy = aim_center(self.center_on)
        x, y = cursor_pos()
        dx, dy = x - cx, cy - y
        if self.mode == "delta":
            cx, cy = int(round(cx)), int(round(cy))
            dx, dy = x - cx, cy - y
            _user32.SetCursorPos(cx, cy)
            tx = max(-1.0, min(1.0, dx * self.sens / 15.0))
            ty = max(-1.0, min(1.0, dy * self.sens / 15.0))
            self.vx = self.vx * self.smooth + tx * (1 - self.smooth)
            self.vy = self.vy * self.smooth + ty * (1 - self.smooth)
            if abs(self.vx) < 0.02 and abs(self.vy) < 0.02:
                self.vx = self.vy = 0.0
            return self.vx, self.vy
        # ---- 方向模式（俯視角瞄準）----
        dist = (dx * dx + dy * dy) ** 0.5
        # 死區加「遲滯」：推出去要超過死區，收回來要小於死區的 6 成才算回中，避免在邊界一直 0／1 跳
        if dist < (self.dead * 0.6 if self.engaged else self.dead):
            if self.hold and self.engaged and self.always_full:
                return self.vx, self.vy           # 按住瞄準時游標回到中心附近：維持上一個方向，不突然放開
            self.engaged = False
            self.vx = self.vy = 0.0
            return 0.0, 0.0
        self.engaged = True
        if self.hold and dist > self.leash:       # 拉繩：中心跟著游標移動
            k = (dist - self.leash) / dist
            ax, ay = self.anchor
            self.anchor = (ax + dx * k, ay - dy * k)
            dx, dy, dist = dx * (1 - k), dy * (1 - k), self.leash
        mag = 1.0 if self.always_full else min(1.0, (dist - self.dead) / max(1.0, self.full - self.dead))
        tx, ty = dx / dist * mag, dy / dist * mag
        a = self.aim_smooth
        if (self.vx == 0.0 and self.vy == 0.0) or self.vx * tx + self.vy * ty < 0:
            a = 0.0                               # 剛推出去、或急轉超過 90 度：直接到位，不平滑
        self.vx = self.vx * a + tx * (1 - a)
        self.vy = self.vy * a + ty * (1 - a)
        if self.always_full:                      # 有方向就推到底：平滑後重新拉回滿格，只平滑「角度」
            n = (self.vx * self.vx + self.vy * self.vy) ** 0.5
            if n > 1e-6:
                self.vx, self.vy = self.vx / n, self.vy / n
        return self.vx, self.vy


def stick(pressed, prefix, scale):
    x = (1 if pressed[prefix + "_RIGHT"] else 0) - (1 if pressed[prefix + "_LEFT"] else 0)
    y = (1 if pressed[prefix + "_UP"] else 0) - (1 if pressed[prefix + "_DOWN"] else 0)
    if x and y:
        x *= 0.7071
        y *= 0.7071
    return x * scale, y * scale


def arrow(x, y):
    if abs(x) < 0.15 and abs(y) < 0.15:
        return ""
    import math
    dirs = ["→", "↗", "↑", "↖", "←", "↙", "↓", "↘"]
    return dirs[int(round(math.atan2(y, x) / (math.pi / 4))) % 8]


# ---------------- 虛擬手把（Xbox / PS4） ----------------
class XboxPad:
    kind = "xbox"

    def __init__(self):
        self.pad = vg.VX360Gamepad()
        x = vg.XUSB_BUTTON
        self.map = {"A": x.XUSB_GAMEPAD_A, "B": x.XUSB_GAMEPAD_B, "X": x.XUSB_GAMEPAD_X, "Y": x.XUSB_GAMEPAD_Y,
                    "LB": x.XUSB_GAMEPAD_LEFT_SHOULDER, "RB": x.XUSB_GAMEPAD_RIGHT_SHOULDER,
                    "BACK": x.XUSB_GAMEPAD_BACK, "START": x.XUSB_GAMEPAD_START, "GUIDE": x.XUSB_GAMEPAD_GUIDE,
                    "LS": x.XUSB_GAMEPAD_LEFT_THUMB, "RS": x.XUSB_GAMEPAD_RIGHT_THUMB,
                    "DPAD_UP": x.XUSB_GAMEPAD_DPAD_UP, "DPAD_DOWN": x.XUSB_GAMEPAD_DPAD_DOWN,
                    "DPAD_LEFT": x.XUSB_GAMEPAD_DPAD_LEFT, "DPAD_RIGHT": x.XUSB_GAMEPAD_DPAD_RIGHT}

    def reset(self):
        self.pad.reset()

    def update(self):
        self.pad.update()

    def send(self, buttons, lx, ly, rx, ry, lt, rt):
        p = self.pad
        p.reset()
        for b in buttons:
            if b in self.map:
                p.press_button(button=self.map[b])
        p.left_joystick_float(x_value_float=lx, y_value_float=ly)
        p.right_joystick_float(x_value_float=rx, y_value_float=ry)
        p.left_trigger_float(value_float=1.0 if lt else 0.0)
        p.right_trigger_float(value_float=1.0 if rt else 0.0)
        p.update()


class DS4Pad:
    kind = "ds4"

    def __init__(self):
        self.pad = vg.VDS4Gamepad()
        b = vg.DS4_BUTTONS
        self.map = {"A": b.DS4_BUTTON_CROSS, "B": b.DS4_BUTTON_CIRCLE, "X": b.DS4_BUTTON_SQUARE,
                    "Y": b.DS4_BUTTON_TRIANGLE, "LB": b.DS4_BUTTON_SHOULDER_LEFT, "RB": b.DS4_BUTTON_SHOULDER_RIGHT,
                    "BACK": b.DS4_BUTTON_SHARE, "START": b.DS4_BUTTON_OPTIONS,
                    "LS": b.DS4_BUTTON_THUMB_LEFT, "RS": b.DS4_BUTTON_THUMB_RIGHT}
        sp = vg.DS4_SPECIAL_BUTTONS
        self.special = {"GUIDE": sp.DS4_SPECIAL_BUTTON_PS, "TOUCHPAD": sp.DS4_SPECIAL_BUTTON_TOUCHPAD}
        d = vg.DS4_DPAD_DIRECTIONS
        self.dpad = {(0, 1): d.DS4_BUTTON_DPAD_NORTH, (1, 1): d.DS4_BUTTON_DPAD_NORTHEAST,
                     (1, 0): d.DS4_BUTTON_DPAD_EAST, (1, -1): d.DS4_BUTTON_DPAD_SOUTHEAST,
                     (0, -1): d.DS4_BUTTON_DPAD_SOUTH, (-1, -1): d.DS4_BUTTON_DPAD_SOUTHWEST,
                     (-1, 0): d.DS4_BUTTON_DPAD_WEST, (-1, 1): d.DS4_BUTTON_DPAD_NORTHWEST,
                     (0, 0): d.DS4_BUTTON_DPAD_NONE}
        self.trig = (b.DS4_BUTTON_TRIGGER_LEFT, b.DS4_BUTTON_TRIGGER_RIGHT)

    def reset(self):
        self.pad.reset()

    def update(self):
        self.pad.update()

    def send(self, buttons, lx, ly, rx, ry, lt, rt):
        p = self.pad
        p.reset()
        for k in buttons:
            if k in self.map:
                p.press_button(button=self.map[k])
            elif k in self.special:
                p.press_special_button(special_button=self.special[k])
        dx = ("DPAD_RIGHT" in buttons) - ("DPAD_LEFT" in buttons)
        dy = ("DPAD_UP" in buttons) - ("DPAD_DOWN" in buttons)
        p.directional_pad(direction=self.dpad[(dx, dy)])
        # PS4 的 Y 軸是往下為正，所以反過來
        p.left_joystick_float(x_value_float=lx, y_value_float=-ly)
        p.right_joystick_float(x_value_float=rx, y_value_float=-ry)
        p.left_trigger_float(value_float=1.0 if lt else 0.0)
        p.right_trigger_float(value_float=1.0 if rt else 0.0)
        if lt:
            p.press_button(button=self.trig[0])
        if rt:
            p.press_button(button=self.trig[1])
        p.update()


def make_pad(kind):
    return DS4Pad() if kind == "ds4" else XboxPad()


# ---------------- 手把引擎 ----------------
class Engine:
    def __init__(self):
        self.pad = None
        self.thread = None
        self.running = False
        self.enabled = True
        self.status = "未啟動"
        self.live = ""
        self.live_set = set()     # 目前按下的動作（給手把圖亮燈）
        self.error = None
        self.play_now = None      # 介面「測試播放」用
        self.new_cfg = None       # 執行中修改設定時，由介面放進來

    def start(self, cfg):
        if self.running:
            return
        kind = cfg.get("pad_type", "xbox")
        if self.pad is None or self.pad.kind != kind:
            self.pad = None
            self.pad = make_pad(kind)
            time.sleep(0.3)
        self.cfg = cfg
        self.new_cfg = None
        self.enabled = True
        self.running = True
        self.error = None
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1)
        if self.pad:
            self.pad.reset()
            self.pad.update()
        self.status = "已停止"
        self.live = ""
        self.live_set = set()

    def _loop(self):
        if _winmm:
            _winmm.timeBeginPeriod(1)
        try:
            while self.running:
                if self.new_cfg is not None:          # 介面改了設定 → 立即套用
                    self.cfg, self.new_cfg = self.new_cfg, None
                    kind = self.cfg.get("pad_type", "xbox")
                    if self.pad.kind != kind:          # 換手把類型 → 拔掉舊的、插上新的
                        self.pad.reset()
                        self.pad.update()
                        self.pad = None
                        time.sleep(0.2)
                        self.pad = make_pad(kind)
                        time.sleep(0.3)
                self._run(self.cfg)
        except Exception as e:
            self.error = str(e)
            self.status = "發生錯誤"
        finally:
            if _winmm:
                _winmm.timeEndPeriod(1)
            self.pad.reset()
            self.pad.update()
            self.running = False

    def _run(self, cfg):
        mapping = cfg.get("mapping", {})
        toggle_key = cfg.get("toggle_key", "f8")
        half_key = cfg.get("half_stick_key", "")
        rate = max(60, int(cfg.get("poll_hz", 250)))
        m = cfg.get("mouse", {})
        use_mouse = bool(m.get("enabled", False)) and _user32 is not None
        mstick = MouseStick(m) if use_mouse else None
        mstick_name = m.get("stick", "RS")
        mbuttons = dict(m.get("buttons", {})) if use_mouse else {}
        mbuttons.pop(m.get("hold_key", ""), None)   # 啟動鍵不再當一般按鍵

        # 每個巨集拆成（主鍵, 修飾鍵們, 巨集）；按下主鍵的瞬間、修飾鍵都按著 → 觸發
        parsed = []
        for m in cfg.get("macros", []):
            toks = split_trigger(m.get("trigger"))
            if m.get("enabled", True) and toks and m.get("steps"):
                parsed.append((toks[-1], toks[:-1], m))
        last_main = {main: False for main, _, _ in parsed}
        active = None             # (時間表, 結束時間, 名稱)

        def tok_down(t):
            if t.startswith("mouse_"):
                b = t[6:]
                return b in MOUSE_VK and _user32 is not None and mouse_down(b)
            try:
                return keyboard.is_pressed(t)
            except ValueError:
                return False

        def key_down(k):          # 鍵盤套件不認得的鍵名（例如匯入的設定檔寫錯）→ 當作沒按
            try:
                return bool(k) and keyboard.is_pressed(k)
            except ValueError:
                return False

        def schedule(m):
            # 每一步：按下後按住 hold_ms 才放開；「下一步間隔」從這一步「按下」開始算，
            # 所以間隔比按住短時，下一步會在這一步還沒放開時就按下（兩個鍵重疊）
            t = time.perf_counter()
            sch, end = [], t
            for st in m.get("steps", []):
                hold = max(1, int(st.get("hold_ms", 50))) / 1000.0
                gap = max(0, int(st.get("gap_ms", 50))) / 1000.0
                sch.append((t, t + hold, [a for a in st.get("actions", []) if a in ALL_ACTIONS]))
                end = max(end, t + hold)
                t += gap
            return sch, end, m.get("name", "")

        pad = self.pad
        held = set()
        last_toggle = False
        self.status = "啟用中（%s 暫停）" % toggle_key.upper()
        if True:
            while self.running and self.new_cfg is None:
                t = key_down(toggle_key)
                if t and not last_toggle:
                    self.enabled = not self.enabled
                    pad.reset()
                    pad.update()
                    held.clear()
                    self.status = ("啟用中（%s 暫停）" if self.enabled else "已暫停（%s 恢復）") % toggle_key.upper()
                    self.live = ""
                    active = None
                last_toggle = t

                if self.enabled:
                    now = time.perf_counter()
                    if self.play_now:
                        active = schedule(self.play_now)
                        self.play_now = None
                    held_cache = {}

                    def down_c(t):
                        if t not in held_cache:
                            held_cache[t] = tok_down(t)
                        return held_cache[t]
                    # 修飾鍵都按著的巨集，它的主鍵暫時不做一般按鍵對應
                    blocked = {main for main, mods, _ in parsed if all(down_c(x) for x in mods)}
                    for main in last_main:
                        d = down_c(main)
                        if d and not last_main[main] and active is None:
                            cands = [(len(mods), m) for mn, mods, m in parsed
                                     if mn == main and all(down_c(x) for x in mods)]
                            if cands:   # 同一個主鍵有多個巨集時，修飾鍵最多的優先（Alt+1 優先於 1）
                                active = schedule(max(cands, key=lambda c: c[0])[1])
                        last_main[main] = d

                    pressed = {a: False for a in AXES}
                    want = set()
                    for key, action in mapping.items():
                        if key in blocked:        # 巨集的觸發主鍵不做一般對應
                            continue
                        try:
                            down = keyboard.is_pressed(key)
                        except ValueError:
                            down = False
                        if down:
                            if action in AXES:
                                pressed[action] = True
                            else:
                                want.add(action)
                    for mname, action in mbuttons.items():
                        if "mouse_" + mname in blocked:
                            continue
                        if mname in MOUSE_VK and mouse_down(mname):
                            if action in AXES:
                                pressed[action] = True
                            else:
                                want.add(action)

                    macro_name = ""
                    if active:
                        sch, end, macro_name = active
                        if now >= end:
                            active = None
                            macro_name = ""
                        else:
                            for st, en, acts in sch:
                                if st <= now < en:
                                    for a in acts:
                                        if a in AXES:
                                            pressed[a] = True
                                        else:
                                            want.add(a)

                    held = want

                    scale = 0.5 if key_down(half_key) else 1.0
                    lx, ly = stick(pressed, "LS", scale)
                    rx, ry = stick(pressed, "RS", 1.0)
                    if use_mouse:
                        mx, my = mstick.read()
                        if mstick_name == "LS" and lx == 0 and ly == 0:
                            lx, ly = mx * scale, my * scale
                        elif mstick_name == "RS" and rx == 0 and ry == 0:
                            rx, ry = mx, my
                    pad.send(held, lx, ly, rx, ry, pressed["LT"], pressed["RT"])
                    ls = set(held) | {a for a in ("LT", "RT") if pressed[a]}
                    for pre, (x, y) in (("LS", (lx, ly)), ("RS", (rx, ry))):
                        if x > 0.3:
                            ls.add(pre + "_RIGHT")
                        if x < -0.3:
                            ls.add(pre + "_LEFT")
                        if y > 0.3:
                            ls.add(pre + "_UP")
                        if y < -0.3:
                            ls.add(pre + "_DOWN")
                    self.live_set = ls

                    parts = [SHORT.get(b, b) for b in BUTTON_NAMES if b in held]
                    if pressed["LT"]:
                        parts.append(SHORT.get("LT", "LT"))
                    if pressed["RT"]:
                        parts.append(SHORT.get("RT", "RT"))
                    a1, a2 = arrow(lx, ly), arrow(rx, ry)
                    if a1:
                        parts.append("左搖桿" + a1)
                    if a2:
                        parts.append("右搖桿" + a2)
                    if macro_name:
                        parts.insert(0, "【巨集：%s】" % macro_name)
                    self.live = "  ".join(parts)
                time.sleep(1.0 / rate)
        pad.reset()
        pad.update()


# ---------------- 手把示意圖 ----------------
GROUP_ORDER = ["LT", "LB", "RT", "RB", "BACK", "START", "GUIDE", "TOUCHPAD",
               "LS_UP", "LS_DOWN", "LS_LEFT", "LS_RIGHT", "LS",
               "RS_UP", "RS_DOWN", "RS_LEFT", "RS_RIGHT", "RS",
               "DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT",
               "A", "B", "X", "Y"]


def label_group(a):
    if a.startswith("LS"):
        return "LS"
    if a.startswith("RS"):
        return "RS"
    if a.startswith("DPAD"):
        return "DPAD"
    if a in ("A", "B", "X", "Y"):
        return "FACE"
    if a in ("LT", "LB"):
        return "LSHOULDER"
    if a in ("RT", "RB"):
        return "RSHOULDER"
    return a
ARROW8 = {(0, 1): "↑", (1, 1): "↗", (1, 0): "→", (1, -1): "↘", (0, -1): "↓", (-1, -1): "↙", (-1, 0): "←", (-1, 1): "↖"}
DIR_SHORT = {"LS_UP": "左↑", "LS_DOWN": "左↓", "LS_LEFT": "左←", "LS_RIGHT": "左→",
             "RS_UP": "右↑", "RS_DOWN": "右↓", "RS_LEFT": "右←", "RS_RIGHT": "右→"}


def fmt_key(k):
    """按鍵顯示一律大寫（滑鼠鍵顯示中文）"""
    return TOKEN_LABEL.get(k, k.upper()) if k.startswith("mouse_") else k.upper()


def short_name(a):
    return DIR_SHORT.get(a) or SHORT.get(a, a)


def step_text(actions, keep=()):
    """把一步的動作轉成招式表文字，例如 ['LS_DOWN','LS_RIGHT','X'] → '↘+X'；
    keep（按住到結束）的按鈕會標成「按住LB」"""
    keep = [a for a in keep if a in actions]
    rest = [a for a in actions if a not in keep]
    held = ["按住" + short_name(a) for a in ALL_ACTIONS if a in keep]
    if held:
        body = step_text(rest) if rest else ""
        return "+".join(held + ([body] if body else []))
    acts, out = set(actions), []
    for pre, mark in (("LS", ""), ("RS", "R"), ("DPAD", "十")):
        dx = ((pre + "_RIGHT") in acts) - ((pre + "_LEFT") in acts)
        dy = ((pre + "_UP") in acts) - ((pre + "_DOWN") in acts)
        if dx or dy:
            out.append(mark + ARROW8[(dx, dy)])
    out += [SHORT.get(a, a) for a in ALL_ACTIONS if a in acts and a not in AXES and not a.startswith("DPAD")]
    out += [SHORT.get(a, a) for a in ("LT", "RT") if a in acts]
    return "+".join(out) or "（空）"


class PadCanvas(tk.Canvas):
    """通用手把示意圖：按鍵旁邊標示被設定的鍵（拉到外側並用線連起來）。
    highlight（黃色）＝正在設定或滑鼠停留，live（綠色）＝目前按下"""
    OX = 150                 # 手把本體往右移，左右留空間放標籤
    W, H = 340 + 2 * 150, 300
    BODY, LINE = "#2b303a", "#6b7485"
    BTN, HL, LIVE = "#353b45", C_AMBER, C_GREEN
    ARROW, DPAD, KNOB = "#59616f", "#454c59", "#4a5160"

    def __init__(self, master, on_click=None, on_hover=None, bg=C_GROOVE, caption=True, dark=False):
        super().__init__(master, width=self.W, height=self.H, highlightthickness=0, bg=bg)
        self.dark = dark          # 浮水印模式：標籤用白字加黑影，深色遊戲畫面上也看得清楚
        self.on_click, self.on_hover = on_click, on_hover
        self.bgc, self.caption = bg, caption
        self.items, self.anchor = {}, {}
        self.kind, self.sig = None, None
        self.state = (frozenset(), frozenset())
        self.sc = 1.0

    def fs(self, n):
        return max(6, int(round(n * self.sc)))

    def _add(self, action, item, base):
        self.items.setdefault(action, []).append((item, base))
        if self.on_click:
            self.tag_bind(item, "<Button-1>", lambda e, a=action: self.on_click(a))
        if self.on_hover:
            self.tag_bind(item, "<Enter>", lambda e, a=action: self.on_hover(a))
            self.tag_bind(item, "<Leave>", lambda e: self.on_hover(None))

    @staticmethod
    def _rpts(x1, y1, x2, y2, r):
        return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]

    def _rbox(self, x1, y1, x2, y2, r, **kw):
        return self.create_polygon(self._rpts(x1, y1, x2, y2, r), smooth=True, **kw)

    def _text(self, x, y, text, size, bold=False, **kw):
        kw.setdefault("fill", C_TXT_HI)
        return self.create_text(x, y, text=text, font=(FONT, self.fs(size), "bold" if bold else ""), **kw)

    def _button(self, action, x, y, r, text, base=None, font=9, color=None):
        """立體圓鈕：底部陰影＋本體＋上緣反光弧"""
        base = base or self.BTN
        self.create_oval(x - r, y - r + 1.6, x + r, y + r + 1.6, fill="#08090b", outline="")
        it = self.create_oval(x - r, y - r, x + r, y + r, fill=base, outline="#14171c", width=1.2)
        self._add(action, it, base)
        self.create_arc(x - r + 2, y - r + 2, x + r - 2, y + r - 2, start=35, extent=110, style="arc",
                        outline="#8d97a8", width=1.3)
        self.create_arc(x - r + 2, y - r + 2, x + r - 2, y + r - 2, start=215, extent=110, style="arc",
                        outline="#1a1d22", width=1.3)
        self.anchor[action] = (x, y)
        self.anchor_r[action] = r
        if text:
            c = color or C_TXT_HI
            self._add(action, self._text(x, y, text, font, True, fill=c), "TEXT:" + c)

    def _stick(self, prefix, x, y, label):
        r = 20
        for d, (dx, dy) in {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}.items():
            cx, cy = x + dx * (r + 9), y + dy * (r + 9)
            if dx == 0:
                pts = [cx - 6, cy - 4 * dy, cx + 6, cy - 4 * dy, cx, cy + 5 * dy]
            else:
                pts = [cx - 4 * dx, cy - 6, cx - 4 * dx, cy + 6, cx + 5 * dx, cy]
            act = "%s_%s" % (prefix, d)
            self._add(act, self.create_polygon(pts, fill=self.ARROW, outline=""), self.ARROW)
            self.anchor[act] = (cx, cy)
        # 搖桿：外圈底座＋凸起的蘑菇頭＋中間凹面
        self.create_oval(x - r - 3, y - r - 3, x + r + 3, y + r + 3, fill="#1b1e24", outline="#0b0c0e")
        self._button(prefix, x, y, r, "", base=self.KNOB)
        ri = r - 6
        inner = self.create_oval(x - ri, y - ri, x + ri, y + ri, fill="#3d434e", outline="#2a2f37", width=1)
        self._add(prefix, inner, "#3d434e")
        self.create_arc(x - ri, y - ri, x + ri, y + ri, start=215, extent=110, style="arc",
                        outline="#6b7485", width=1)
        self._add(prefix, self._text(x, y, label, 8, True, fill=C_TXT_HI), "TEXT:" + C_TXT_HI)

    def _dpad(self, x, y):
        a, b = 8, 24
        rects = {"DPAD_UP": (x - a, y - b, x + a, y - a), "DPAD_DOWN": (x - a, y + a, x + a, y + b),
                 "DPAD_LEFT": (x - b, y - a, x - a, y + a), "DPAD_RIGHT": (x + a, y - a, x + b, y + a)}
        # 十字鍵：陰影＋四個方向＋中心凹點＋方向小三角
        self.create_polygon(x - a, y - b + 2, x + a, y - b + 2, x + a, y - a + 2, x + b, y - a + 2, x + b, y + a + 2,
                            x + a, y + a + 2, x + a, y + b + 2, x - a, y + b + 2, x - a, y + a + 2, x - b, y + a + 2,
                            x - b, y - a + 2, x - a, y - a + 2, fill="#08090b", outline="")
        self.create_rectangle(x - a, y - a, x + a, y + a, fill=self.DPAD, outline="")
        tri = {"DPAD_UP": (0, -1), "DPAD_DOWN": (0, 1), "DPAD_LEFT": (-1, 0), "DPAD_RIGHT": (1, 0)}
        for act, (x1, y1, x2, y2) in rects.items():
            self._add(act, self.create_rectangle(x1, y1, x2, y2, fill=self.DPAD, outline="#14171c"), self.DPAD)
            self.create_line(x1 + 1, y1 + 1, x2 - 1, y1 + 1, fill="#6b7485")
            self.anchor[act] = ((x1 + x2) / 2, (y1 + y2) / 2)
            dx, dy = tri[act]
            cx, cy = x + dx * 17, y + dy * 17
            if dx == 0:
                pts = [cx - 3, cy - 2 * dy, cx + 3, cy - 2 * dy, cx, cy + 3 * dy]
            else:
                pts = [cx - 2 * dx, cy - 3, cx - 2 * dx, cy + 3, cx + 3 * dx, cy]
            self._add(act, self.create_polygon(pts, fill="#8b93a1", outline=""), "TEXT:#8b93a1")
        self.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#2a2f37", outline="#14171c")

    def draw(self, kind, labels=None, scale=1.0, mode="full"):
        """labels：{動作: 顯示的鍵}；scale：縮放倍率；
        mode：full＝手把＋文字、text＝只顯示左右兩邊的文字、pad＝只顯示手把"""
        self.delete("all")
        self.mode = mode
        if mode == "pad":
            labels = {}
        self.items, self.anchor = {}, {}
        self.anchor_r = {}
        self.kind, self.sc = kind, scale
        labels = labels or {}
        ps = kind == "ds4"
        o = self.OX
        L = PS_SHORT if ps else {"A": "A", "B": "B", "X": "X", "Y": "Y", "LB": "LB", "RB": "RB", "LT": "LT", "RT": "RT"}
        if self.caption:                                     # 主視窗：藍圖格線背景
            for gx in range(0, self.W, 20):
                self.create_line(gx, 0, gx, self.H, fill="#1a1d22", tags=("grid",))
            for gy in range(0, self.H, 20):
                self.create_line(0, gy, self.W, gy, fill="#1a1d22", tags=("grid",))
        for act, x1 in (("LT", 48), ("RT", 232)):
            self._rbox(o + x1, 16, o + x1 + 60, 42, 8, fill="#08090b", outline="")
            it = self._rbox(o + x1, 14, o + x1 + 60, 40, 8, fill=self.BTN, outline="#14171c", width=1.2)
            self._add(act, it, self.BTN)
            self.create_line(o + x1 + 8, 16, o + x1 + 52, 16, fill="#8d97a8", width=1.3)
            self._add(act, self._text(o + x1 + 30, 28, L[act], 9, True), "TEXT:" + C_TXT_HI)
            self.anchor[act] = (o + x1 + (0 if act == "LT" else 60), 27)
        for act, x1 in (("LB", 40), ("RB", 228)):
            self._rbox(o + x1, 48, o + x1 + 72, 66, 7, fill="#08090b", outline="")
            it = self._rbox(o + x1, 46, o + x1 + 72, 64, 7, fill=self.BTN, outline="#14171c", width=1.2)
            self._add(act, it, self.BTN)
            self.create_line(o + x1 + 8, 48, o + x1 + 64, 48, fill="#8d97a8", width=1.3)
            self._add(act, self._text(o + x1 + 36, 55, L[act], 8, True), "TEXT:" + C_TXT_HI)
            self.anchor[act] = (o + x1 + (0 if act == "LB" else 72), 55)
        self.use_art = pad_art is not None and mode != "text"
        if not self.use_art:                                   # 沒有底圖時用簡單外形
            body = [70, 70, 270, 70, 310, 100, 334, 200, 318, 262, 270, 266, 228, 214, 112, 214,
                    70, 266, 22, 262, 6, 200, 30, 100]
            self.create_polygon([v + (o if i % 2 == 0 else 0) for i, v in enumerate(body)],
                                smooth=True, fill=self.BODY, outline=self.LINE, width=2)
        if ps:
            self._dpad(o + 78, 118)
            self._stick("LS", o + 128, 178, "L3")
            self._stick("RS", o + 212, 178, "R3")
            it = self._rbox(o + 130, 76, o + 210, 124, 8, fill=self.BTN, outline=self.LINE, width=1.5)
            self._add("TOUCHPAD", it, self.BTN)
            self._add("TOUCHPAD", self._text(o + 170, 100, "觸控板", 8), None)
            self.anchor["TOUCHPAD"] = (o + 170, 100)
            self._button("BACK", o + 116, 84, 7, "")
            self._button("START", o + 224, 84, 7, "")
            self._text(o + 116, 70, "Share", 7)
            self._text(o + 224, 70, "Options", 7)
            self._button("GUIDE", o + 170, 146, 9, "PS", font=7)
        else:
            self._stick("LS", o + 78, 118, "L3")
            self._dpad(o + 128, 180)
            self._stick("RS", o + 212, 180, "R3")
            self._button("BACK", o + 142, 112, 8, "")
            self._button("START", o + 198, 112, 8, "")
            self._text(o + 142, 128, "Back", 7)
            self._text(o + 198, 128, "Start", 7)
            self._button("GUIDE", o + 170, 86, 12, "⊙", font=10)
        face_colors = ({"A": "#7dd3fc", "B": "#f87171", "X": "#f9a8d4", "Y": "#6ee7b7"} if ps else
                       {"A": "#34d399", "B": "#f87171", "X": "#60a5fa", "Y": "#fbbf24"})
        for act, (dx, dy) in {"Y": (0, -1), "A": (0, 1), "X": (-1, 0), "B": (1, 0)}.items():
            self._button(act, o + 262 + dx * 22, 118 + dy * 22, 11, L[act], font=9 if ps else 10,
                         color=face_colors[act])

        body_ids = set(self.find_all())
        self._draw_labels(labels)
        width = self.W
        if mode == "text":                                   # 只留文字：刪掉手把和連線，右欄往左靠
            for i in body_ids | set(self.line_ids):
                self.delete(i)
            self.move("rlabel", -(340 - 24), 0)
            alive = set(self.find_all())
            self.items = {a: [(i, b) for i, b in lst if i in alive] for a, lst in self.items.items()}
            width = self.W - (340 - 24)
        if self.caption:
            self._text(self.W // 2, self.H - 12, "琥珀＝設定中　綠＝按下中　點圖上的鍵也能設定", 9, fill=C_MUTED)
        if scale != 1.0:
            self.scale("all", 0, 0, scale, scale)
        if self.use_art:                                       # 立體底圖（縮放後再放，放在最底層）
            self.body_img = self.art_image(kind, scale)
            im = self.create_image(o * scale, 0, image=self.body_img, anchor="nw")
            self.tag_lower(im)
            self.tag_lower("grid")
        if mode == "text":
            for bg, it in self.text_pairs:                     # 縮放後依文字實際大小重算底色框
                a1, b1, a2, b2 = self.bbox(it)
                p = max(3, 5 * scale)
                self.coords(bg, *self._rpts(a1 - p, b1 - 1, a2 + p, b2 + 1, p))
            x1, y1, x2, y2 = self.bbox("all") or (0, 0, width, self.H)
            self.move("all", -x1 + 4, -y1 + 4)               # 文字模式裁掉多餘空白
            self.config(width=int(x2 - x1 + 8), height=int(y2 - y1 + 8))
        else:
            self.config(width=int(width * scale), height=int(self.H * scale))
        self.state = (frozenset(), frozenset())
        self.refresh(set(), set(), force=True)

    def _draw_labels(self, labels):
        """標籤放在手把左右兩側，盡量靠近自己的按鍵；太遠就用線連過去"""
        center = self.OX + 170
        sides = {"L": [], "R": []}
        for act, text in labels.items():
            if act in self.anchor and text:
                x, y = self.anchor[act]
                sides["L" if x < center - 5 else "R"].append([y, act, text])
        gap, top, bottom = 17, 12, self.H - (30 if self.caption else 10)
        self.line_ids = []
        self.text_pairs = []
        text_mode = getattr(self, "mode", "full") == "text"
        if text_mode:
            gap = 21
        for side, lst in sides.items():
            # 同一類（左搖桿、右搖桿、十字鍵、ABXY…）排在一起；各組依在手把上的高度排序
            groups = {}
            for item in lst:
                groups.setdefault(label_group(item[1]), []).append(item)
            ordered, ideal, starts = [], [], set()
            for gname, items in sorted(groups.items(), key=lambda kv: sum(i[0] for i in kv[1]) / len(kv[1])):
                items.sort(key=lambda i: GROUP_ORDER.index(i[1]) if i[1] in GROUP_ORDER else 99)
                mid = sum(i[0] for i in items) / len(items)
                starts.add(len(ordered))
                for k, it in enumerate(items):
                    ordered.append(it)
                    ideal.append(mid - (len(items) - 1) * gap / 2 + k * gap)
            lst[:] = ordered
            ys = []
            for i, y in enumerate(ideal):                   # 往下推開避免重疊；組與組之間多留一點空
                extra = 5 if (i in starts and i > 0) else 0
                ys.append(max(y, ys[-1] + gap + extra) if ys else max(y, top))
            if ys and ys[-1] > bottom:                         # 超出底部 → 整排往上推
                ys[-1] = bottom
                for i in range(len(ys) - 2, -1, -1):
                    ys[i] = min(ys[i], ys[i + 1] - gap)
            for (y0, act, text), y in zip(lst, ys):
                ax, ay = self.anchor[act]
                r = self.anchor_r.get(act, 0)                 # 線接到按鍵邊緣，不蓋住按鍵上的字
                if r:
                    ax += -r if side == "L" else r
                if len(text) > 16:
                    text = text[:15] + "…"
                tx = self.OX - 8 if side == "L" else self.OX + 340 + 8
                self.line_ids.append(self.create_line(ax, ay, tx + (4 if side == "L" else -4), y,
                                                      fill="#dadce0" if self.dark else "#59616f", width=1, dash=(3, 2)))
                self.line_ids.append(self.create_oval(ax - 2, ay - 2, ax + 2, ay + 2, fill=C_AMBER, outline=""))
                anc = "e" if side == "L" else "w"
                tag = ("rlabel",) if side == "R" else ()
                label = "%s：%s" % (short_name(act), text)
                if text_mode:
                    # 只顯示文字時，每格加底色，按下時這一格會亮
                    it = self._text(tx, y, label, 9, True, anchor=anc, fill="#ffffff", tags=tag)
                    x1, y1, x2, y2 = self.bbox(it)
                    bg = self._rbox(x1 - 5, y1 - 1, x2 + 5, y2 + 1, 5, fill="#1c1f24", outline=C_BORDER, tags=tag)
                    self.tag_lower(bg, it)
                    self.text_pairs.append((bg, it))
                    self._add(act, bg, "#1c1f24")
                    self._add(act, it, None)
                    continue
                if self.dark:
                    self._text(tx + 1, y + 1, label, 9, True, anchor=anc, fill="#000000", tags=tag)
                    self._text(tx - 1, y - 1, label, 9, True, anchor=anc, fill="#000000", tags=tag)
                it = self._text(tx, y, label, 9, self.dark, anchor=anc,
                                fill="#ffffff" if self.dark else C_TXT, tags=tag)
                self._add(act, it, None)

    _art_cache = {}

    def art_image(self, kind, scale):
        """底圖是 2 倍解析度，用整數放大 / 縮小組合出需要的大小"""
        key = (kind, round(scale, 2))
        if key not in PadCanvas._art_cache:
            base_key = ("base", kind)
            if base_key not in PadCanvas._art_cache:
                data = "".join(pad_art.DS4 if kind == "ds4" else pad_art.XBOX)
                PadCanvas._art_cache[base_key] = tk.PhotoImage(data=data, format="png")
            img = PadCanvas._art_cache[base_key]
            f = Fraction(scale / 2.0).limit_denominator(6)
            if f.numerator > 1:
                img = img.zoom(f.numerator)
            if f.denominator > 1:
                img = img.subsample(f.denominator)
            PadCanvas._art_cache[key] = img
        return PadCanvas._art_cache[key]

    def refresh(self, highlight, live, force=False):
        st = (frozenset(highlight), frozenset(live))
        if st == self.state and not force:
            return
        self.state = st
        for act, lst in self.items.items():
            color = self.HL if act in highlight else (self.LIVE if act in live else None)
            for item, base in lst:
                if base is None:
                    continue
                if base.startswith("TEXT:"):           # 文字：亮燈時改成深色，才看得清楚
                    self.itemconfigure(item, fill="#111317" if color else base[5:])
                else:
                    self.itemconfigure(item, fill=color or base)


# ---------------- 浮水印（疊在遊戲畫面上） ----------------
KEY_COLOR = "#010203"     # 這個顏色會被當成透明
OV_PATH = os.path.join(BASE_DIR, "圖像提示設定.json")   # 浮水印設定獨立存放，不放進設定檔
OV_DEFAULT = {
    "toggle_key": "f9",
    "pad": {"enabled": False, "mode": "full", "live": True, "scale": 80, "opacity": 60,
            "locked": False, "x": None, "y": None},
    "macros": {"enabled": False, "scale": 100, "opacity": 70, "locked": False, "x": None, "y": None},
}


class OverlayWindow:
    """一個可拖曳 / 可鎖定（鎖定後滑鼠穿透）的透明浮水印視窗"""

    def __init__(self, root, on_moved):
        self.root, self.on_moved = root, on_moved
        self.win, self.sig, self.locked = None, None, None
        self.content = None
        self._drag = None

    def hide(self):
        if self.win is not None:
            self.win.destroy()
        self.win, self.sig, self.content = None, None, None

    def _make(self, locked):
        self.hide()
        w = tk.Toplevel(self.root)
        w.overrideredirect(True)
        w.configure(bg=KEY_COLOR)
        try:
            w.attributes("-topmost", True)
            w.attributes("-transparentcolor", KEY_COLOR)
        except tk.TclError:
            pass
        self.win, self.locked = w, locked
        w.update_idletasks()
        if _user32 is not None:
            try:
                hwnd = _user32.GetParent(w.winfo_id()) or w.winfo_id()
                ex = _user32.GetWindowLongW(hwnd, -20)
                ex |= 0x80 | 0x08000000                 # 工具視窗、不搶焦點
                if locked:
                    ex |= 0x80000 | 0x20                # 鎖定 → 滑鼠穿透
                _user32.SetWindowLongW(hwnd, -20, ex)
            except Exception:
                pass
        if not locked:                                  # 沒鎖定 → 可以拖曳
            w.bind("<ButtonPress-1>", self._press)
            w.bind("<B1-Motion>", self._motion)
            w.bind("<ButtonRelease-1>", self._release)

    def _press(self, e):
        self._drag = (e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y())

    def _motion(self, e):
        if self._drag:
            self.win.geometry("+%d+%d" % (e.x_root - self._drag[0], e.y_root - self._drag[1]))

    def _release(self, e):
        if self._drag:
            self._drag = None
            self.on_moved(self.win.winfo_x(), self.win.winfo_y())

    def show(self, o, sig_data, build, default_pos):
        locked = bool(o.get("locked", False))
        sig = json.dumps([o.get("scale"), o.get("opacity"), sig_data], sort_keys=True, ensure_ascii=False)
        if self.win is None or self.locked != locked:
            self._make(locked)
            self.sig = None
        if sig != self.sig:
            self.sig = sig
            for c in self.win.winfo_children():
                c.destroy()
            if not locked:
                tk.Label(self.win, text="✥ 拖曳這裡移動　（到「圖像提示」勾選鎖定後，滑鼠會穿透）",
                         bg=C_AMBER, fg="#111317", font=(FONT, 9, "bold")).pack(fill="x")
            self.win.attributes("-alpha", max(0.1, min(1.0, o.get("opacity", 60) / 100.0)))
            self.content = build(self.win, max(0.3, o.get("scale", 100) / 100.0))
            self.win.update_idletasks()
            ww, wh = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
            x, y = o.get("x"), o.get("y")
            if x is None or y is None:
                x, y = default_pos(ww, wh, self.win.winfo_screenwidth(), self.win.winfo_screenheight())
            self.win.geometry("%dx%d+%d+%d" % (ww, wh, x, y))
        return self.content


# ---------------- 介面 ----------------
class App:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.resizable(False, False)
        self.engine = Engine() if IMPORT_ERROR is None else None
        self.capturing = False
        self.pending_key = None
        self.keys = {a: ["", ""] for a in ALL_ACTIONS}       # 每個動作最多 2 個鍵
        self.key_btns = {}
        self.mouse_vars = {}
        self.macros = []
        self.cur_macro = None
        self.row_labels = {}
        self.ov_pad = OverlayWindow(root, lambda x, y: self.ov_moved("pad", x, y))
        self.ov_mac = OverlayWindow(root, lambda x, y: self.ov_moved("macros", x, y))
        self.hover_action = None
        self.capture_action = None
        self.profile = "預設"
        try:
            self.cfg = self.load()
        except Exception:
            self.cfg = merge_default({})
        self.build()
        try:
            self.apply_cfg(self.cfg)
        except Exception as e:                # 設定檔有沒預料到的問題：改用預設值開啟，不要整個程式打不開
            self.cfg = merge_default({})
            self.apply_cfg(self.cfg)
            messagebox.showwarning(APP_TITLE, "設定檔「%s」讀取失敗，已暫時改用預設值開啟。\n\n%s" % (self.profile, e))
        self.refresh_profiles()
        self.mark_saved()
        self.remember_profile()
        self.tick()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ----- 設定檔 -----
    def load(self):
        """準備設定檔資料夾，回傳上次使用的設定檔內容"""
        os.makedirs(PROFILE_DIR, exist_ok=True)
        # 舊版英文資料夾 → 搬到新的中文資料夾
        if os.path.isdir(OLD_PROFILE_DIR):
            for f in os.listdir(OLD_PROFILE_DIR):
                src, dst = os.path.join(OLD_PROFILE_DIR, f), os.path.join(PROFILE_DIR, f)
                if f.lower().endswith(".json") and not os.path.exists(dst):
                    shutil.move(src, dst)
            try:
                os.rmdir(OLD_PROFILE_DIR)
            except OSError:
                pass
        if os.path.exists(OLD_STATE_PATH) and not os.path.exists(STATE_PATH):
            try:
                shutil.move(OLD_STATE_PATH, STATE_PATH)
            except OSError:
                pass
        if not list_profiles():
            first = json.loads(json.dumps(DEFAULT_CONFIG))
            if os.path.exists(CONFIG_PATH):                    # 沿用舊版 config.json
                try:
                    with open(CONFIG_PATH, encoding="utf-8") as f:
                        first = merge_default(json.load(f))
                except Exception:
                    pass
            self.write_profile("預設", first)
        names = list_profiles()
        last = ""
        try:
            with open(STATE_PATH, encoding="utf-8") as f:
                last = json.load(f).get("profile", "")
        except Exception:
            pass
        self.profile = last if last in names else names[0]
        return self.read_profile(self.profile)

    def read_profile(self, name):
        try:
            with open(profile_path(name), encoding="utf-8") as f:
                return merge_default(json.load(f))
        except Exception as e:
            messagebox.showwarning(APP_TITLE, "設定檔「%s」讀取失敗，改用預設值。\n%s" % (name, e))
            return json.loads(json.dumps(DEFAULT_CONFIG))

    def write_profile(self, name, cfg):
        os.makedirs(PROFILE_DIR, exist_ok=True)
        with open(profile_path(name), "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)

    def remember_profile(self):
        try:
            with open(STATE_PATH, "w", encoding="utf-8") as f:
                json.dump({"profile": self.profile}, f, ensure_ascii=False)
        except Exception:
            pass

    def collect(self):
        mapping = {}
        for a in ALL_ACTIONS:
            for k in self.keys[a]:
                if k:
                    mapping[k] = a
        mbtn = {}
        for a in ALL_ACTIONS:
            label = self.mouse_vars[a].get()
            code = next((c for c, l in MOUSE_CHOICES if l == label), "")
            if code:
                mbtn[code] = a

        def num(var, default):
            try:
                return float(var.get())
            except (ValueError, tk.TclError):
                return default

        return {
            "pad_type": self.pad_code(),
            "toggle_key": self.toggle_key,
            "quit_key": self.cfg.get("quit_key", "f10"),
            "half_stick_key": self.half_key,
            "poll_hz": self.cfg.get("poll_hz", 250),
            "mapping": mapping,
            "mouse": {
                "enabled": self.m_enabled.get(),
                "stick": "RS" if self.m_stick.get().startswith("右") else "LS",
                "mode": "position" if self.m_mode.get().startswith("方向") else "delta",
                "center": "window" if self.m_center.get().startswith("目前") else "screen",
                "deadzone_px": num(self.m_dead, 30),
                "full_px": num(self.m_full, 200),
                "always_full": self.m_always.get(),
                "sensitivity": num(self.m_sens, 1.0),
                "smoothing": self.cfg.get("mouse", {}).get("smoothing", 0.5),
                "hold_key": next((c for c, l in HOLD_CHOICES if l == self.m_hold.get()), ""),
                "buttons": mbtn,
            },
            "macros": json.loads(json.dumps(self.macros)),
        }

    def save(self, quiet=False):
        self.cfg = self.collect()
        try:
            self.write_profile(self.profile, self.cfg)
            self.mark_saved()
            self.remember_profile()
            if not quiet:
                self.status_var.set("已儲存設定檔「%s」" % self.profile)
            return True
        except Exception as e:
            messagebox.showerror(APP_TITLE, "儲存失敗：%s" % e)
            return False

    # ----- 多組設定檔 -----
    def snapshot(self):
        return json.dumps(self.collect(), sort_keys=True, ensure_ascii=False)

    def mark_saved(self):
        self._saved_json = self.snapshot()

    def is_dirty(self):
        return self.snapshot() != getattr(self, "_saved_json", None)

    def ask_name(self, title, initial=""):
        while True:
            name = simpledialog.askstring(title, "設定檔名稱：", initialvalue=initial, parent=self.root)
            if name is None:
                return None
            name = name.strip()
            if not name:
                continue
            if any(c in BAD_CHARS for c in name):
                messagebox.showwarning(APP_TITLE, "名稱不能包含這些符號：%s" % BAD_CHARS)
                initial = name
                continue
            return name

    def refresh_profiles(self):
        self.profile_cb["values"] = list_profiles()
        self.profile_var.set(self.profile)

    def confirm_leave(self):
        """有未儲存的變更時詢問；回傳 False 代表使用者取消"""
        if not self.is_dirty():
            return True
        ans = messagebox.askyesnocancel(APP_TITLE, "設定檔「%s」有變更還沒儲存，要先儲存嗎？" % self.profile)
        if ans is None:
            return False
        if ans:
            return self.save(quiet=True)
        return True

    def switch_profile(self, event=None):
        new = self.profile_var.get()
        if new == self.profile:
            return
        if not self.confirm_leave():
            self.profile_var.set(self.profile)
            return
        self.profile = new
        self.cfg = self.read_profile(new)
        self.apply_cfg(self.cfg)
        self.mark_saved()
        self.remember_profile()
        self.status_var.set("已切換到設定檔「%s」" % new)

    def save_as(self):
        name = self.ask_name("另存新設定", self.profile + " 2")
        if not name:
            return
        if name in list_profiles() and not messagebox.askyesno(APP_TITLE, "「%s」已經存在，要覆蓋嗎？" % name):
            return
        self.profile = name
        self.save(quiet=True)
        self.refresh_profiles()
        self.status_var.set("已另存為設定檔「%s」" % name)

    def rename_profile(self):
        name = self.ask_name("重新命名", self.profile)
        if not name or name == self.profile:
            return
        if name in list_profiles():
            messagebox.showwarning(APP_TITLE, "「%s」已經存在" % name)
            return
        try:
            os.rename(profile_path(self.profile), profile_path(name))
        except Exception as e:
            messagebox.showerror(APP_TITLE, "重新命名失敗：%s" % e)
            return
        self.profile = name
        self.remember_profile()
        self.refresh_profiles()

    # ----- 匯入 / 匯出 -----
    FILE_TYPES = [("Bigder 鍵盤模擬設定 (*.json)", "*.json"), ("所有檔案", "*.*")]

    def read_json_file(self, title):
        path = filedialog.askopenfilename(title=title, filetypes=self.FILE_TYPES, parent=self.root)
        if not path:
            return None, None
        try:
            with open(path, encoding="utf-8-sig") as f:
                return path, json.load(f)
        except Exception as e:
            messagebox.showerror(APP_TITLE, "讀取失敗：%s" % e)
            return None, None

    def write_json_file(self, title, default_name, data):
        path = filedialog.asksaveasfilename(title=title, initialfile=default_name, defaultextension=".json",
                                            filetypes=self.FILE_TYPES, parent=self.root)
        if not path:
            return None
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return path
        except Exception as e:
            messagebox.showerror(APP_TITLE, "匯出失敗：%s" % e)
            return None

    def export_profile(self):
        data = {"kb2xbox": "profile", "name": self.profile}
        data.update(self.collect())
        path = self.write_json_file("匯出設定檔", "Bigder設定_%s.json" % self.profile, data)
        if path:
            self.status_var.set("已匯出設定檔「%s」（含巨集）→ %s" % (self.profile, path))

    def import_profile(self):
        path, data = self.read_json_file("匯入設定檔")
        if data is None:
            return
        if not isinstance(data, dict) or not ("mapping" in data or "macros" in data):
            messagebox.showerror(APP_TITLE, "這個檔案不是 Bigder 鍵盤模擬的設定檔")
            return
        default = data.get("name") or os.path.splitext(os.path.basename(path))[0].replace("Bigder設定_", "").replace("KB2Xbox設定_", "")
        name = self.ask_name("匯入設定檔", default)
        if not name:
            return
        if name in list_profiles() and not messagebox.askyesno(APP_TITLE, "「%s」已經存在，要覆蓋嗎？" % name):
            return
        if not self.confirm_leave():
            return
        cfg = merge_default({k: v for k, v in data.items() if k not in ("kb2xbox", "name")})
        try:
            self.write_profile(name, cfg)
        except Exception as e:
            messagebox.showerror(APP_TITLE, "匯入失敗：%s" % e)
            return
        self.profile = name
        self.cfg = cfg
        self.apply_cfg(cfg)
        self.mark_saved()
        self.remember_profile()
        self.refresh_profiles()
        self.status_var.set("已匯入並切換到設定檔「%s」（巨集 %d 個）" % (name, len(cfg.get("macros", []))))

    def export_macros(self):
        if not self.macros:
            messagebox.showinfo(APP_TITLE, "目前沒有巨集可以匯出")
            return
        items = self.macros
        if self.cur_macro is not None and len(self.macros) > 1:
            ans = messagebox.askyesnocancel(
                APP_TITLE, "要匯出哪些巨集？\n\n是：只匯出選取的「%s」\n否：匯出全部 %d 個"
                % (self.macros[self.cur_macro].get("name", ""), len(self.macros)))
            if ans is None:
                return
            if ans:
                items = [self.macros[self.cur_macro]]
        default = ("Bigder巨集_%s.json" % items[0].get("name", "")) if len(items) == 1 \
            else "Bigder巨集_%s_全部.json" % self.profile
        for c in BAD_CHARS:
            default = default.replace(c, "_")
        data = {"kb2xbox": "macros", "macros": json.loads(json.dumps(items))}
        path = self.write_json_file("匯出巨集", default, data)
        if path:
            self.status_var.set("已匯出 %d 個巨集 → %s" % (len(items), path))

    def import_macros(self):
        path, data = self.read_json_file("匯入巨集（也可以選完整的設定檔，只取裡面的巨集）")
        if data is None:
            return
        items = data.get("macros") if isinstance(data, dict) else data
        if not isinstance(items, list) or not all(isinstance(m, dict) and "steps" in m for m in items):
            messagebox.showerror(APP_TITLE, "這個檔案裡沒有可以匯入的巨集")
            return
        if not items:
            messagebox.showinfo(APP_TITLE, "檔案裡的巨集是空的")
            return
        used = {m.get("trigger") for m in self.macros if m.get("trigger")}
        cleared = []
        for m in normalize_macros(json.loads(json.dumps(items))):
            if m.get("trigger") and m["trigger"] in used:      # 觸發鍵重複 → 清掉，請使用者重設
                cleared.append(m.get("name", ""))
                m["trigger"] = ""
            elif m.get("trigger"):
                used.add(m["trigger"])
            self.macros.append(m)
        self.refresh_macro_list(select=len(self.macros) - 1)
        msg = "已匯入 %d 個巨集到「%s」，記得按「儲存」" % (len(items), self.profile)
        if cleared:
            msg += "；觸發鍵重複已清除：%s" % "、".join(cleared)
        self.status_var.set(msg)

    def delete_profile(self):
        names = list_profiles()
        if len(names) <= 1:
            messagebox.showinfo(APP_TITLE, "至少要保留一個設定檔")
            return
        if not messagebox.askyesno(APP_TITLE, "確定刪除設定檔「%s」？（無法復原）" % self.profile):
            return
        try:
            os.remove(profile_path(self.profile))
        except Exception as e:
            messagebox.showerror(APP_TITLE, "刪除失敗：%s" % e)
            return
        self.profile = list_profiles()[0]
        self.cfg = self.read_profile(self.profile)
        self.apply_cfg(self.cfg)
        self.mark_saved()
        self.remember_profile()
        self.refresh_profiles()
        self.status_var.set("已刪除，目前使用設定檔「%s」" % self.profile)

    def apply_cfg(self, cfg):
        self.keys = {a: ["", ""] for a in ALL_ACTIONS}
        for k, a in cfg.get("mapping", {}).items():
            if a in self.keys:
                slot = 0 if not self.keys[a][0] else 1
                if not self.keys[a][slot]:
                    self.keys[a][slot] = k
        for a in ALL_ACTIONS:
            self.mouse_vars[a].set("—")
        m = cfg.get("mouse", {})
        for code, a in m.get("buttons", {}).items():
            if a in self.mouse_vars:
                self.mouse_vars[a].set(dict(MOUSE_CHOICES).get(code, "—"))
        self.toggle_key = cfg.get("toggle_key", "f8")
        self.half_key = cfg.get("half_stick_key", "")
        self.m_enabled.set(bool(m.get("enabled", True)))
        self.m_stick.set("右搖桿" if m.get("stick", "RS") == "RS" else "左搖桿")
        self.m_mode.set("方向（俯視角遊戲）" if m.get("mode", "position") == "position" else "移動量（第一人稱）")
        self.m_center.set("目前視窗中心" if m.get("center", "window") == "window" else "螢幕中心")
        self.m_dead.set(str(int(m.get("deadzone_px", 30))))
        self.m_full.set(str(int(m.get("full_px", 200))))
        self.m_always.set(bool(m.get("always_full", True)))
        self.m_sens.set(str(m.get("sensitivity", 1.0)))
        self.m_hold.set(dict(HOLD_CHOICES).get(m.get("hold_key", ""), "一直啟用（不用按）"))
        self.m_padtype.set(dict(PAD_TYPES).get(cfg.get("pad_type", "xbox"), PAD_TYPES[0][1]))
        self.padtype_changed(render=False)
        self.hold_selected(quiet=True)
        self.refresh_keys()
        self.macros = json.loads(json.dumps(cfg.get("macros", [])))
        self.cur_macro = None
        self.refresh_macro_list(select=0 if self.macros else None)

    # ----- 畫面 -----
    def build(self):
        pad = {"padx": 4, "pady": 1}
        outer = ttk.Frame(self.root, padding=8)
        outer.pack(fill="both")
        # 最上方：金屬標題列（品牌、引擎狀態燈、虛擬手把切換）
        self.build_titlebar(outer)

        # 金屬頁籤列（跟美術藍圖一樣：金屬按鈕＋指示燈，選中的有琥珀色框、凹下、字變大）
        self.tab_strip = tk.Frame(outer, bg="#2a2f37", highlightthickness=1, highlightbackground="#3c424e")
        self.tab_strip.pack(fill="x", pady=(0, 6))
        nb = ttk.Notebook(outer, style="Hidden.TNotebook")
        nb.pack(fill="both")
        self.nb = nb
        top = ttk.Frame(nb, padding=6)
        mtab = ttk.Frame(nb, padding=6)
        otab = ttk.Frame(nb, padding=10)
        nb.add(top, text="按鍵對應")
        nb.add(mtab, text="巨集")
        nb.add(otab, text="圖像提示")
        self.tab_widgets = []
        for i, name in enumerate(("按鍵對應", "巨集", "圖像提示")):
            fr = tk.Frame(self.tab_strip, cursor="hand2", highlightthickness=1)
            fr.pack(side="left", padx=(6 if i == 0 else 3, 3), pady=5)
            led = tk.Canvas(fr, width=10, height=10, highlightthickness=0)
            dot = led.create_oval(1, 1, 9, 9, outline="#0d0f12")
            led.pack(side="left", padx=(14, 6))
            lab = tk.Label(fr, text=name)
            lab.pack(side="left", padx=(0, 16))
            for w in (fr, led, lab):
                w.bind("<Button-1>", lambda e, k=i: self.select_tab(k))
                w.bind("<Enter>", lambda e, k=i: self.hover_tab(k, True))
                w.bind("<Leave>", lambda e, k=i: self.hover_tab(k, False))
            self.tab_widgets.append((fr, led, dot, lab))
        nb.bind("<<NotebookTabChanged>>", lambda e: self.style_tabs())
        self.style_tabs()
        self.build_macro_tab(mtab)
        self.build_overlay_tab(otab)

        ttk.Label(top, text="點「按鍵」按鈕後按下鍵盤上的鍵即可設定；右鍵點按鈕＝清除；Esc＝取消",
                  foreground=C_MUTED).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        for col, actions in enumerate([LEFT_ACTIONS, RIGHT_ACTIONS]):
            box = ttk.LabelFrame(top, text="移動 / 方向" if col == 0 else "按鈕", padding=6)
            box.grid(row=1, column=col, sticky="n", padx=4)
            for c, h in enumerate(["手把", "按鍵 1", "按鍵 2", "滑鼠"]):
                ttk.Label(box, text=h, foreground=C_MUTED).grid(row=0, column=c, **pad)
            for r, (code, label) in enumerate(actions, start=1):
                lab = ttk.Label(box, text=label, width=14)
                lab.grid(row=r, column=0, sticky="w", **pad)
                self.row_labels[code] = lab
                row_widgets = [lab]
                for slot in (0, 1):
                    b = ttk.Button(box, width=11, takefocus=False,
                                   command=lambda a=code, s=slot: self.capture(a, s))
                    b.bind("<Button-3>", lambda e, a=code, s=slot: self.clear_key(a, s))
                    b.grid(row=r, column=1 + slot, **pad)
                    self.key_btns[(code, slot)] = b
                    row_widgets.append(b)
                var = tk.StringVar(value="—")
                cb = ttk.Combobox(box, textvariable=var, width=6, state="readonly",
                                  values=[l for _, l in MOUSE_CHOICES])
                cb.bind("<<ComboboxSelected>>", lambda e, a=code: self.mouse_selected(a))
                cb.grid(row=r, column=3, **pad)
                self.mouse_vars[code] = var
                row_widgets.append(cb)
                for w in row_widgets:        # 滑鼠停在這一列 → 手把圖上對應的鍵亮起
                    w.bind("<Enter>", lambda e, a=code: self.set_hover(a), add="+")
                    w.bind("<Leave>", lambda e: self.set_hover(None), add="+")

        pic = ttk.LabelFrame(top, text="手把示意圖", padding=4)
        pic.grid(row=1, column=2, rowspan=2, sticky="n", padx=4)
        self.pad_canvas = PadCanvas(pic, on_click=lambda a: self.capture(a, 0), on_hover=self.set_hover)
        self.pad_canvas.pack()
        self.pic_hint = tk.StringVar()
        ttk.Label(pic, textvariable=self.pic_hint, foreground=C_AMBER_HI,
                  font=("Microsoft JhengHei UI", 11, "bold")).pack(pady=(4, 0))

        # 其他設定
        opt = ttk.LabelFrame(top, text="其他設定", padding=6)
        opt.grid(row=2, column=0, columnspan=2, sticky="ew", padx=4, pady=6)

        ttk.Label(opt, text="暫停 / 恢復熱鍵").grid(row=0, column=0, sticky="w", **pad)
        self.toggle_btn = ttk.Button(opt, width=11, takefocus=False, command=lambda: self.capture("__toggle__", 0))
        self.toggle_btn.grid(row=0, column=1, **pad)
        ttk.Label(opt, text="慢走鍵（按住左搖桿只推一半）").grid(row=0, column=2, sticky="w", **pad)
        self.half_btn = ttk.Button(opt, width=11, takefocus=False, command=lambda: self.capture("__half__", 0))
        self.half_btn.bind("<Button-3>", lambda e: self.clear_key("__half__", 0))
        self.half_btn.grid(row=0, column=3, **pad)

        self.m_enabled = tk.BooleanVar()
        self.m_stick = tk.StringVar()
        self.m_mode = tk.StringVar()
        self.m_center = tk.StringVar()
        self.m_dead = tk.StringVar()
        self.m_full = tk.StringVar()
        self.m_always = tk.BooleanVar()
        self.m_sens = tk.StringVar()
        self.m_hold = tk.StringVar()

        ttk.Checkbutton(opt, text="用滑鼠控制", variable=self.m_enabled).grid(row=1, column=0, sticky="w", **pad)
        ttk.Combobox(opt, textvariable=self.m_stick, width=9, state="readonly",
                     values=["右搖桿", "左搖桿"]).grid(row=1, column=1, **pad)
        ttk.Label(opt, text="模式").grid(row=1, column=2, sticky="w", **pad)
        ttk.Combobox(opt, textvariable=self.m_mode, width=18, state="readonly",
                     values=["方向（俯視角遊戲）", "移動量（第一人稱）"]).grid(row=1, column=3, **pad)

        ttk.Label(opt, text="搖桿中心").grid(row=2, column=0, sticky="w", **pad)
        ttk.Combobox(opt, textvariable=self.m_center, width=12, state="readonly",
                     values=["目前視窗中心", "螢幕中心"]).grid(row=2, column=1, **pad)
        ttk.Checkbutton(opt, text="有方向就推到底", variable=self.m_always).grid(row=2, column=2, sticky="w", **pad)
        f = ttk.Frame(opt)
        f.grid(row=2, column=3, sticky="w")
        ttk.Label(f, text="死區").pack(side="left")
        ttk.Spinbox(f, from_=0, to=300, width=4, textvariable=self.m_dead).pack(side="left", padx=2)
        ttk.Label(f, text="推滿距離").pack(side="left")
        ttk.Spinbox(f, from_=20, to=1000, width=5, textvariable=self.m_full).pack(side="left", padx=2)
        ttk.Label(f, text="靈敏度").pack(side="left")
        ttk.Spinbox(f, from_=0.1, to=10, increment=0.1, width=4, textvariable=self.m_sens).pack(side="left", padx=2)

        ttk.Label(opt, text="滑鼠搖桿啟動").grid(row=3, column=0, sticky="w", **pad)
        hc = ttk.Combobox(opt, textvariable=self.m_hold, width=16, state="readonly",
                          values=[l for _, l in HOLD_CHOICES])
        hc.grid(row=3, column=1, sticky="w", **pad)
        hc.bind("<<ComboboxSelected>>", lambda e: self.hold_selected())
        ttk.Label(opt, foreground=C_MUTED, text="按住時移動滑鼠才推搖桿（以按下的位置為中心），放開就回彈").grid(
            row=3, column=2, columnspan=2, sticky="e", **pad)



        # 控制列（兩個頁籤共用）
        top = outer
        bar = ttk.Frame(top)
        bar.pack(fill="x", pady=(8, 0))

        ttk.Label(bar, text="設定檔").pack(side="left")
        self.profile_var = tk.StringVar()
        self.profile_cb = ttk.Combobox(bar, textvariable=self.profile_var, width=18, state="readonly")
        self.profile_cb.pack(side="left", padx=4)
        self.profile_cb.bind("<<ComboboxSelected>>", self.switch_profile)
        ttk.Button(bar, text="儲存", width=6, command=self.save).pack(side="left", padx=2)
        ttk.Button(bar, text="另存新設定", command=self.save_as).pack(side="left", padx=2)
        mb = ttk.Menubutton(bar, text="管理 ▾")
        menu = tk.Menu(mb, tearoff=False)
        menu.add_command(label="重新命名…", command=self.rename_profile)
        menu.add_command(label="刪除這個設定檔", command=self.delete_profile)
        menu.add_separator()
        menu.add_command(label="匯入設定檔…", command=self.import_profile)
        menu.add_command(label="匯出設定檔…", command=self.export_profile)
        menu.add_separator()
        menu.add_command(label="恢復預設值", command=self.reset_default)
        menu.add_command(label="打開設定檔資料夾", command=lambda: os.startfile(PROFILE_DIR)
                         if hasattr(os, "startfile") else None)
        mb["menu"] = menu
        mb.pack(side="left", padx=2)
        self.dirty_var = tk.StringVar()
        ttk.Label(bar, textvariable=self.dirty_var, foreground=C_RED).pack(side="left", padx=6)

        self.status_var = tk.StringVar(value="未啟動")
        self.live_var = tk.StringVar(value="")
        # 底部狀態列：左邊狀態訊息、右邊即時按鍵顯示（同一列，節省高度）
        st = tk.Frame(top, bg="#15171b", highlightthickness=1, highlightbackground="#0b0c0e")
        st.pack(fill="x", pady=(8, 0))
        tk.Label(st, text="STATUS", bg="#15171b", fg=C_DIM, font=(MONO, 9, "bold")).pack(side="left", padx=(10, 6), pady=6)
        tk.Label(st, textvariable=self.status_var, bg="#15171b", fg=C_TXT, font=(FONT, 9),
                 anchor="w").pack(side="left", fill="x", expand=True)
        livebox = tk.Frame(st, bg=C_GROOVE, highlightthickness=1, highlightbackground="#2d333d")
        livebox.pack(side="right", padx=6, pady=4)
        tk.Label(livebox, text="LIVE", bg=C_GROOVE, fg=C_GREEN, font=(MONO, 9, "bold")).pack(side="left", padx=(8, 6))
        tk.Label(livebox, textvariable=self.live_var, bg=C_GROOVE, fg=C_AMBER_HI, font=(FONT, 12, "bold"),
                 width=42, anchor="w").pack(side="left", padx=(0, 8), pady=2)

    # ----- 頁籤 -----
    def select_tab(self, k):
        self.nb.select(k)
        self.style_tabs()

    def hover_tab(self, k, on):
        if k != self.nb.index("current"):
            fr, led, dot, lab = self.tab_widgets[k]
            bg = "#3b414c" if on else "#2f343e"
            for w in (fr, led, lab):
                w.config(bg=bg)

    def style_tabs(self):
        cur = self.nb.index("current") if self.nb.tabs() else 0
        for k, (fr, led, dot, lab) in enumerate(self.tab_widgets):
            on = k == cur
            bg = "#1b1e24" if on else "#2f343e"
            fr.config(bg=bg, highlightbackground=C_AMBER if on else "#48505e",
                      highlightthickness=2 if on else 1, relief="sunken" if on else "raised", bd=1)
            led.config(bg=bg)
            led.itemconfigure(dot, fill=C_AMBER if on else "#272b33")
            lab.config(bg=bg, fg=C_AMBER_HI if on else C_TXT,
                       font=(FONT, 12, "bold") if on else (FONT, 10, "bold"))
            pad = 9 if on else 5
            lab.pack_configure(pady=pad)

    # ----- 標題列 -----
    def build_titlebar(self, parent):
        bar = tk.Frame(parent, bg="#2b303a", highlightthickness=1, highlightbackground="#101215")
        bar.pack(fill="x", pady=(0, 8))

        def screw(master):
            c = tk.Canvas(master, width=16, height=16, bg="#2b303a", highlightthickness=0)
            c.create_oval(1, 1, 15, 15, fill="#4b525e", outline="#111317")
            c.create_oval(3, 3, 13, 13, fill="#373c45", outline="")
            c.create_polygon(5, 8, 6.5, 5.4, 9.5, 5.4, 11, 8, 9.5, 10.6, 6.5, 10.6, fill="#121417")
            return c
        screw(bar).pack(side="left", padx=(10, 8), pady=8)
        badge = tk.Canvas(bar, width=26, height=26, bg="#2b303a", highlightthickness=0)
        badge.create_rectangle(1, 1, 25, 25, fill=C_AMBER, outline="#fde68a")
        badge.create_text(13, 13, text="B", fill="#111317", font=(MONO, 13, "bold"))
        badge.pack(side="left")
        tk.Label(bar, text="BIGDER 鍵盤模擬", bg="#2b303a", fg=C_TXT_HI,
                 font=(FONT, 12, "bold")).pack(side="left", padx=(8, 4))
        tk.Label(bar, text=APP_VERSION, bg="#2b303a", fg=C_AMBER_HI, font=(MONO, 10, "bold")).pack(side="left")
        tk.Label(bar, text="// VIRTUAL GAMEPAD EMULATOR", bg="#2b303a", fg=C_DIM,
                 font=(MONO, 9)).pack(side="left", padx=10)
        screw(bar).pack(side="right", padx=(8, 10))

        # 中間的凹槽儀表條
        groove = tk.Frame(bar, bg=C_GROOVE, highlightthickness=1, highlightbackground="#0b0c0e")
        groove.pack(side="right", padx=6, pady=6)
        self.led = tk.Canvas(groove, width=12, height=12, bg=C_GROOVE, highlightthickness=0)
        self.led_dot = self.led.create_oval(2, 2, 11, 11, fill="#3a404a", outline="#0d0f12")
        self.led.pack(side="left", padx=(10, 4), pady=6)
        self.led_text = tk.Label(groove, text="ENGINE: STOPPED", bg=C_GROOVE, fg=C_MUTED, font=(MONO, 9, "bold"))
        self.led_text.pack(side="left", padx=(0, 10))
        tk.Frame(groove, bg="#3f4652", width=1, height=16).pack(side="left", padx=4)
        tk.Label(groove, text="PAD", bg=C_GROOVE, fg=C_MUTED, font=(MONO, 9, "bold")).pack(side="left", padx=(8, 2))
        self.m_padtype = tk.StringVar(value=PAD_TYPES[0][1])
        self.pad_btns = []
        for code, lab in PAD_TYPES:
            text = "🎮  XBOX 360" if code == "xbox" else "🎮  PS4 DUALSHOCK 4"
            b = tk.Radiobutton(groove, text=text, value=lab, variable=self.m_padtype, command=self.padtype_changed,
                               bg="#2f343e", fg=C_TXT, selectcolor=C_AMBER, activebackground="#3b414c",
                               activeforeground=C_AMBER_HI, font=(FONT, 11, "bold"), highlightthickness=2,
                               highlightbackground="#0b0c0e", indicatoron=False, relief="raised", offrelief="raised",
                               bd=2, padx=14, pady=5, cursor="hand2")
            b.pack(side="left", padx=4, pady=4)
            self.pad_btns.append(b)
        tk.Frame(groove, bg=C_GROOVE, width=6).pack(side="left")

        # 開始 / 停止（放在標題列最右邊，最顯眼的位置）
        self.start_btn = ttk.Button(bar, text="▶ 開始", width=10, command=self.toggle_run, style="Big.Amber.TButton")
        self.start_btn.pack(side="right", padx=(4, 8), before=groove)

    def update_titlebar(self):
        if self.engine and self.engine.running:
            if self.engine.enabled:
                color, txt, fg = C_GREEN, "ENGINE: RUNNING", C_GREEN
            else:
                color, txt, fg = C_AMBER, "ENGINE: PAUSED", C_AMBER_HI
        else:
            color, txt, fg = "#3a404a", "ENGINE: STOPPED", C_MUTED
        self.led.itemconfigure(self.led_dot, fill=color)
        self.led_text.config(text=txt, fg=fg)
        # 選中的手把類型：琥珀色底、深色字、凹下去；沒選的：金屬灰、凸起
        for b in self.pad_btns:
            on = b.cget("value") == self.m_padtype.get()
            b.config(fg="#111317" if on else C_TXT, relief="sunken" if on else "raised",
                     highlightbackground=C_AMBER_HI if on else "#0b0c0e")

    # ----- 圖像提示（浮水印）頁籤：設定獨立存在「圖像提示設定.json」，不跟著設定檔切換 -----
    def load_ov(self):
        o = json.loads(json.dumps(OV_DEFAULT))
        try:
            with open(OV_PATH, encoding="utf-8") as f:
                d = json.load(f)
            o["toggle_key"] = d.get("toggle_key", o["toggle_key"])
            for k in ("pad", "macros"):
                o[k].update(d.get(k, {}))
        except Exception:
            pass
        return o

    def save_ov(self):
        try:
            with open(OV_PATH, "w", encoding="utf-8") as f:
                json.dump(self.ov_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def build_overlay_tab(self, f):
        self.ov_data = self.load_ov()
        self.overlay_visible = True
        self._last_ov_key = False
        self.ov_vars = {}
        self.ov_key = self.ov_data["toggle_key"]

        ttk.Label(f, text="把手把示意圖、招式表以半透明浮水印疊在遊戲畫面上（這頁的設定是全域的，不會跟著設定檔切換）。",
                  font=("Microsoft JhengHei UI", 10)).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        kf = ttk.Frame(f)
        kf.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 6))
        ttk.Label(kf, text="快速開關鍵（兩個浮水印一起隱藏 / 顯示）").pack(side="left")
        self.ov_key_btn = ttk.Button(kf, width=11, takefocus=False, command=lambda: self.capture("__ovkey__", 0))
        self.ov_key_btn.bind("<Button-3>", lambda e: self.clear_key("__ovkey__", 0))
        self.ov_key_btn.pack(side="left", padx=6)
        self.ov_key_btn.config(text=fmt_key(self.ov_key) if self.ov_key else "（未設定）")

        def section(parent, key, title, col):
            d = self.ov_data[key]
            box = ttk.LabelFrame(parent, text=title, padding=10)
            box.grid(row=2, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0))
            v = {"enabled": tk.BooleanVar(value=d["enabled"]), "scale": tk.IntVar(value=d["scale"]),
                 "opacity": tk.IntVar(value=d["opacity"]), "locked": tk.BooleanVar(value=d["locked"])}
            r = 0
            ttk.Checkbutton(box, text="顯示", variable=v["enabled"]).grid(row=r, column=0, columnspan=3, sticky="w")
            r += 1
            if key == "pad":
                v["mode"] = tk.StringVar(value=d["mode"])
                v["live"] = tk.BooleanVar(value=d["live"])
                mf = ttk.Frame(box)
                mf.grid(row=r, column=0, columnspan=3, sticky="w", pady=4)
                ttk.Label(mf, text="顯示方式").pack(side="left")
                for val, lab in (("full", "手把＋文字"), ("text", "只顯示文字"), ("pad", "只顯示手把")):
                    ttk.Radiobutton(mf, text=lab, value=val, variable=v["mode"]).pack(side="left", padx=6)
                r += 1
                ttk.Checkbutton(box, text="按下時亮綠燈（只顯示文字時，那一格會亮）",
                                variable=v["live"]).grid(row=r, column=0, columnspan=3, sticky="w")
                r += 1
            for name, lab, lo, hi in (("scale", "大小", 40, 200), ("opacity", "深淺（不透明度）", 10, 100)):
                txt = tk.StringVar(value="%d%%" % v[name].get())
                ttk.Label(box, text=lab).grid(row=r, column=0, sticky="w")
                ttk.Scale(box, from_=lo, to=hi, variable=v[name], length=240,
                          command=lambda val, t=txt: t.set("%d%%" % float(val))).grid(row=r, column=1, padx=6, pady=3)
                ttk.Label(box, textvariable=txt, width=5).grid(row=r, column=2, sticky="w")
                r += 1
            lf = ttk.Frame(box)
            lf.grid(row=r, column=0, columnspan=3, sticky="w", pady=(6, 0))
            ttk.Checkbutton(lf, text="鎖定位置", variable=v["locked"]).pack(side="left")
            ttk.Button(lf, text="重設位置", command=lambda k=key: self.reset_ov_pos(k)).pack(side="left", padx=10)
            ttk.Label(box, foreground=C_MUTED, text="不鎖定：用滑鼠拖曳浮水印移動\n鎖定：固定不動，滑鼠會穿透（不擋遊戲操作）",
                      justify="left").grid(row=r + 1, column=0, columnspan=3, sticky="w", pady=(4, 0))
            self.ov_vars[key] = v

        section(f, "pad", "手把示意圖", 0)
        section(f, "macros", "招式表（已啟用的巨集）", 1)
        ttk.Label(f, foreground=C_DIM, justify="left", text=(
            "小提醒：\n"
            "・浮水印只能疊在「視窗化」或「無邊框視窗」的遊戲上；獨佔全螢幕的遊戲會蓋過它。\n"
            "・Steam 遠端同樂的畫面是一般視窗，可以正常顯示。\n"
            "・這頁的修改會自動儲存。"
        )).grid(row=3, column=0, columnspan=2, sticky="w", pady=(12, 0))

        # 製作聲明
        about = tk.Frame(f, bg=C_GROOVE, highlightthickness=1, highlightbackground="#0b0c0e")
        about.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(18, 0))
        logo = tk.Canvas(about, width=34, height=34, bg=C_GROOVE, highlightthickness=0)
        logo.create_rectangle(2, 2, 32, 32, fill=C_AMBER, outline="#fde68a")
        logo.create_text(17, 17, text="B", fill="#111317", font=(MONO, 16, "bold"))
        logo.pack(side="left", padx=12, pady=10)
        txt = tk.Frame(about, bg=C_GROOVE)
        txt.pack(side="left", pady=8)
        tk.Label(txt, text="Bigder 鍵盤模擬 %s　//　Bigder 製作" % APP_VERSION, bg=C_GROOVE, fg=C_AMBER_HI,
                 font=(FONT, 11, "bold")).pack(anchor="w")
        tk.Label(txt, bg=C_GROOVE, fg=C_MUTED, font=(FONT, 9), justify="left", text=(
            "本程式由 Bigder 設計製作，僅供個人學習與娛樂使用。\n"
            "虛擬手把功能使用開源元件 ViGEmBus、vgamepad 與 keyboard，版權屬於各原作者。"
        )).pack(anchor="w")
        right = tk.Frame(about, bg=C_GROOVE)
        right.pack(side="right", padx=12)
        tk.Label(right, text="© 2026 Bigder", bg=C_GROOVE, fg=C_DIM, font=(MONO, 9)).pack(anchor="e")
        tk.Label(right, text="修改日期 " + APP_DATE, bg=C_GROOVE, fg=C_MUTED, font=(MONO, 9)).pack(anchor="e")

    def ov_settings(self, key):
        """把畫面上的值寫回 ov_data（位置保留）"""
        d, v = self.ov_data[key], self.ov_vars[key]
        for k, var in v.items():
            d[k] = var.get() if not isinstance(var, tk.IntVar) else int(var.get())
        return d

    def reset_ov_pos(self, key):
        self.ov_data[key]["x"] = self.ov_data[key]["y"] = None
        (self.ov_pad if key == "pad" else self.ov_mac).sig = None
        self.save_ov()

    def ov_moved(self, key, x, y):
        self.ov_data[key]["x"], self.ov_data[key]["y"] = x, y
        self.save_ov()

    def pad_labels(self):
        """每個手把動作目前被設定的鍵（給示意圖標示）"""
        out = {}
        for a in ALL_ACTIONS:
            ks = [fmt_key(k) for k in self.keys[a] if k]
            m = self.mouse_vars[a].get()
            if m != "—":
                ks.append("滑鼠" + m)
            if ks:
                out[a] = " / ".join(ks)
        if self.m_enabled.get():
            st = "RS" if self.m_stick.get().startswith("右") else "LS"
            hold = self.hold_code()
            note = "滑鼠" + ("（按住%s）" % dict(MOUSE_CHOICES)[hold] if hold else "")
            out[st] = (out[st] + " / " + note) if st in out else note
        return out

    @staticmethod
    def step_line(steps, i):
        """招式表的一步，有「持續到」時標成「LB(按到第2步)」"""
        st = steps[i]
        txt = step_text(st.get("actions", []))
        # 下一步在這一步放開前就按下 → 用「＆」表示重疊
        if i + 1 < len(steps) and int(st.get("gap_ms", 50)) < int(st.get("hold_ms", 50)):
            txt += "＆"
        return txt

    def macro_lines(self):
        lines = []
        for m in self.macros:
            if m.get("enabled", True) and m.get("trigger") and m.get("steps"):
                lines.append("[%s]  %s：%s" % (trigger_text(m["trigger"]), m.get("name") or "巨集",
                                              " ▸ ".join(self.step_line(m["steps"], i)
                                                         for i in range(len(m["steps"])))))
        return lines

    def update_overlay(self):
        pad_o, mac_o = self.ov_settings("pad"), self.ov_settings("macros")
        self.ov_data["toggle_key"] = self.ov_key
        js = json.dumps(self.ov_data, sort_keys=True, ensure_ascii=False)
        if js != getattr(self, "_ov_saved", None):          # 有變動就自動存檔
            self._ov_saved = js
            self.save_ov()
        if keyboard is not None and self.ov_key and (pad_o["enabled"] or mac_o["enabled"]):
            try:
                down = keyboard.is_pressed(self.ov_key)
            except ValueError:
                down = False
            if down and not self._last_ov_key:
                self.overlay_visible = not self.overlay_visible
            self._last_ov_key = down
        live = self.engine.live_set if (self.engine and self.engine.running) else set()

        # 手把示意圖
        if pad_o["enabled"] and self.overlay_visible:
            kind, labels, mode = self.pad_code(), self.pad_labels(), pad_o["mode"]

            def build_pad(win, sc):
                pc = PadCanvas(win, bg=KEY_COLOR, caption=False, dark=True)
                pc.draw(kind, labels, scale=sc, mode=mode)
                pc.pack(anchor="w")
                return pc
            pc = self.ov_pad.show(pad_o, [kind, labels, mode], build_pad,
                                  lambda ww, wh, sw, sh: (sw - ww - 20, 20))
            if pc is not None:
                pc.refresh(set(), live if pad_o["live"] else set())
        else:
            self.ov_pad.hide()

        # 招式表
        lines = self.macro_lines()
        if mac_o["enabled"] and self.overlay_visible:
            def build_mac(win, sc):
                c = tk.Canvas(win, bg=KEY_COLOR, highlightthickness=0)
                fsz = max(7, int(round(11 * sc)))
                y, pad, maxw = int(8 * sc), int(10 * sc), 0
                ids = [c.create_text(pad, y, text="招式表", anchor="nw", fill="#fbbc04",
                                     font=("Microsoft JhengHei UI", fsz + 1, "bold"))]
                y += int((fsz + 10) * 1.5)
                for line in (lines or ["（目前沒有啟用的巨集）"]):
                    ids.append(c.create_text(pad, y, text=line, anchor="nw", fill="#ffffff",
                                             font=("Microsoft JhengHei UI", fsz)))
                    y += int(fsz * 1.9)
                for i in ids:
                    maxw = max(maxw, c.bbox(i)[2])
                bg = c.create_rectangle(0, 0, maxw + pad, y + pad // 2, fill="#1c1f24", outline=C_BORDER)
                c.tag_lower(bg)
                c.config(width=maxw + pad + 1, height=y + pad // 2 + 1)
                c.pack(anchor="w")
                return c
            self.ov_mac.show(mac_o, [lines], build_mac,
                             lambda ww, wh, sw, sh: (sw - ww - 20, int(sh * 0.55)))
        else:
            self.ov_mac.hide()

    # ----- 巨集頁籤 -----
    def build_macro_tab(self, parent):
        left = ttk.Frame(parent)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        ttk.Label(left, text="巨集清單（✔＝啟用）").pack(anchor="w")
        self.macro_list = tk.Listbox(left, width=26, height=22, exportselection=False, font=(FONT, 10),
                                     bg=C_GROOVE, fg=C_TXT, selectbackground=C_AMBER, selectforeground="#111317",
                                     highlightthickness=1, highlightbackground="#0b0c0e", highlightcolor=C_AMBER,
                                     relief="flat", activestyle="none")
        self.macro_list.pack(fill="y", pady=4)
        self.macro_list.bind("<<ListboxSelect>>", lambda e: self.select_macro())
        lb = ttk.Frame(left)
        lb.pack(fill="x")
        ttk.Button(lb, text="＋ 新增", width=7, command=self.add_macro).pack(side="left", padx=1)
        ttk.Button(lb, text="複製", width=6, command=self.dup_macro).pack(side="left", padx=1)
        ttk.Button(lb, text="刪除", width=6, command=self.del_macro).pack(side="left", padx=1)
        lb2 = ttk.Frame(left)
        lb2.pack(fill="x", pady=(3, 0))
        ttk.Button(lb2, text="匯入巨集…", command=self.import_macros).pack(side="left", padx=1, expand=True, fill="x")
        ttk.Button(lb2, text="匯出巨集…", command=self.export_macros).pack(side="left", padx=1, expand=True, fill="x")

        right = ttk.Frame(parent)
        right.grid(row=0, column=1, sticky="nsew")
        self.mc_right = right
        head = ttk.Frame(right)
        head.pack(fill="x")
        ttk.Label(head, text="名稱").pack(side="left")
        self.mc_name = tk.StringVar()
        ttk.Entry(head, textvariable=self.mc_name, width=22).pack(side="left", padx=4)
        self.mc_name.trace_add("write", lambda *a: self.macro_field_changed())
        ttk.Label(head, text="觸發鍵").pack(side="left", padx=(10, 0))
        self.mc_trig_btn = ttk.Button(head, width=20, takefocus=False, command=self.capture_combo)
        self.mc_trig_btn.bind("<Button-3>", lambda e: self.set_key("__macro__", 0, "__clear__"))
        self.mc_trig_btn.pack(side="left", padx=4)
        self.mc_enabled = tk.BooleanVar()
        ttk.Checkbutton(head, text="啟用", variable=self.mc_enabled,
                        command=self.macro_field_changed).pack(side="left", padx=10)

        ttk.Label(right, foreground=C_MUTED, text=(
            "按一下觸發鍵，就會依序自動按出下面的按鈕。每一步可以同時按多個按鈕（例如 ↓ + → ＝ 斜下）。\n"
            "「按住」＝這個鍵按多久才放開；「按下後隔多久按下一步」＝從這一步按下開始算，多久後按下一步（單位毫秒，1000＝1 秒）。\n"
            "間隔比按住短，兩個鍵就會重疊。例：LB 按住 300、間隔 150 → X ＝ LB 按下 0.15 秒後按 X，LB 在 0.3 秒時才放開。"
        )).pack(anchor="w", pady=(6, 4))

        self.steps_frame = ttk.LabelFrame(right, text="按鍵順序", padding=6)
        self.steps_frame.pack(fill="x")

        tools = ttk.Frame(right)
        tools.pack(fill="x", pady=6)
        ttk.Button(tools, text="＋ 新增一步", command=self.add_step).pack(side="left", padx=2)
        ttk.Label(tools, text="全部按住").pack(side="left", padx=(12, 2))
        self.all_hold = tk.StringVar(value="50")
        ttk.Spinbox(tools, from_=1, to=5000, increment=10, width=5, textvariable=self.all_hold).pack(side="left")
        ttk.Label(tools, text="ms　全部間隔").pack(side="left", padx=2)
        self.all_gap = tk.StringVar(value="50")
        ttk.Spinbox(tools, from_=0, to=5000, increment=10, width=5, textvariable=self.all_gap).pack(side="left")
        ttk.Label(tools, text="ms").pack(side="left", padx=2)
        ttk.Button(tools, text="套用到全部", command=self.apply_all_timing).pack(side="left", padx=4)
        ttk.Button(tools, text="▶ 測試播放", command=self.test_macro).pack(side="left", padx=(12, 2))
        self.mc_total = tk.StringVar()
        ttk.Label(right, textvariable=self.mc_total, foreground=C_AMBER_HI).pack(anchor="w")
        ttk.Label(right, foreground=C_DIM, text=(
            "小提醒：遊戲大多每秒讀取 60 次手把（約 16 毫秒一次），按住時間建議至少 30～50 毫秒，太短遊戲可能讀不到。"
        )).pack(anchor="w", pady=(4, 0))
        self.render_steps()

    def macro_label(self, m):
        return "%s %s  [%s]" % ("✔" if m.get("enabled", True) else "✖", m.get("name") or "（未命名）",
                                trigger_text(m.get("trigger")) or "未設定")

    def refresh_macro_list(self, select=None):
        self.macro_list.delete(0, "end")
        for m in self.macros:
            self.macro_list.insert("end", self.macro_label(m))
        if select is not None and 0 <= select < len(self.macros):
            self.macro_list.selection_clear(0, "end")
            self.macro_list.selection_set(select)
            self.select_macro(select)
        elif not self.macros:
            self.cur_macro = None
            self.render_steps()

    def select_macro(self, idx=None):
        if idx is None:
            sel = self.macro_list.curselection()
            if not sel:
                return
            idx = sel[0]
        self.cur_macro = idx
        m = self.macros[idx]
        self._loading = True
        self.mc_name.set(m.get("name", ""))
        self.mc_enabled.set(bool(m.get("enabled", True)))
        self._loading = False
        self.mc_trig_btn.config(text=trigger_text(m.get("trigger")) or "（未設定）")
        self.render_steps()

    def macro_field_changed(self):
        if getattr(self, "_loading", False) or self.cur_macro is None:
            return
        m = self.macros[self.cur_macro]
        m["name"] = self.mc_name.get()
        m["enabled"] = self.mc_enabled.get()
        self.macro_list.delete(self.cur_macro)
        self.macro_list.insert(self.cur_macro, self.macro_label(m))
        self.macro_list.selection_set(self.cur_macro)

    def add_macro(self):
        self.macros.append({"name": "新巨集 %d" % (len(self.macros) + 1), "trigger": "", "enabled": True,
                            "timing": "press", "steps": [{"actions": ["A"], "hold_ms": 50, "gap_ms": 100}]})
        self.refresh_macro_list(select=len(self.macros) - 1)

    def dup_macro(self):
        if self.cur_macro is None:
            return
        m = json.loads(json.dumps(self.macros[self.cur_macro]))
        m["name"] = (m.get("name") or "") + " 複本"
        m["trigger"] = ""
        self.macros.insert(self.cur_macro + 1, m)
        self.refresh_macro_list(select=self.cur_macro + 1)

    def del_macro(self):
        if self.cur_macro is None:
            return
        if messagebox.askyesno(APP_TITLE, "確定刪除「%s」？" % self.macros[self.cur_macro].get("name", "")):
            del self.macros[self.cur_macro]
            self.refresh_macro_list(select=min(self.cur_macro, len(self.macros) - 1) if self.macros else None)

    def cur_steps(self):
        return self.macros[self.cur_macro]["steps"] if self.cur_macro is not None else None

    def render_steps(self):
        for w in self.steps_frame.winfo_children():
            w.destroy()
        steps = self.cur_steps()
        if steps is None:
            ttk.Label(self.steps_frame, text="左邊按「＋ 新增」建立第一個巨集").grid(row=0, column=0, pady=20)
            self.mc_trig_btn.config(text="（未設定）")
            self.mc_total.set("")
            return
        pad = {"padx": 3, "pady": 2}
        for c, h in enumerate(["#", "手把按鈕（可多選＝同時按）", "按住 ms", "按下後隔多久按下一步 ms", ""]):
            ttk.Label(self.steps_frame, text=h, foreground=C_MUTED).grid(row=0, column=c, **pad)
        for i, st in enumerate(steps):
            r = i + 1
            ttk.Label(self.steps_frame, text=str(r), width=3).grid(row=r, column=0, **pad)
            txt = " + ".join(ACTION_LABELS.get(a, a) for a in st.get("actions", []))
            ttk.Button(self.steps_frame, width=30, takefocus=False, text=txt or "（點我選按鈕）",
                       command=lambda i=i: self.pick_actions(i)).grid(row=r, column=1, **pad)
            hv = tk.StringVar(value=str(st.get("hold_ms", 50)))
            gv = tk.StringVar(value=str(st.get("gap_ms", 50)))
            ttk.Spinbox(self.steps_frame, from_=1, to=5000, increment=10, width=6, textvariable=hv).grid(row=r, column=2, **pad)
            ttk.Spinbox(self.steps_frame, from_=0, to=5000, increment=10, width=6, textvariable=gv).grid(row=r, column=3, **pad)

            def changed(*_a, st=st, hv=hv, gv=gv):
                try:
                    st["hold_ms"] = max(1, int(float(hv.get())))
                except ValueError:
                    pass
                try:
                    st["gap_ms"] = max(0, int(float(gv.get())))
                except ValueError:
                    pass
                self.update_total()
            hv.trace_add("write", changed)
            gv.trace_add("write", changed)
            ops = ttk.Frame(self.steps_frame)
            ops.grid(row=r, column=4, **pad)
            ttk.Button(ops, text="↑", width=2, takefocus=False, command=lambda i=i: self.move_step(i, -1)).pack(side="left")
            ttk.Button(ops, text="↓", width=2, takefocus=False, command=lambda i=i: self.move_step(i, 1)).pack(side="left")
            ttk.Button(ops, text="✕", width=2, takefocus=False, command=lambda i=i: self.del_step(i)).pack(side="left")
        self.update_total()

    def update_total(self):
        steps = self.cur_steps()
        if not steps:
            self.mc_total.set("")
            return
        t = total = 0
        for s in steps:                     # 每一步從「按下」開始算間隔，整套長度＝最晚放開的時間
            total = max(total, t + int(s.get("hold_ms", 50)))
            t += int(s.get("gap_ms", 50))
        self.mc_total.set("共 %d 步，整套約 %d 毫秒（%.2f 秒）" % (len(steps), total, total / 1000.0))

    def add_step(self):
        steps = self.cur_steps()
        if steps is None:
            return
        if len(steps) >= MAX_STEPS:
            messagebox.showinfo(APP_TITLE, "一個巨集最多 %d 步" % MAX_STEPS)
            return
        last = steps[-1] if steps else {"hold_ms": 50, "gap_ms": 100}
        steps.append({"actions": [], "hold_ms": last.get("hold_ms", 50), "gap_ms": last.get("gap_ms", 100)})
        self.render_steps()
        self.pick_actions(len(steps) - 1)

    def del_step(self, i):
        steps = self.cur_steps()
        del steps[i]
        self.render_steps()

    def move_step(self, i, d):
        steps = self.cur_steps()
        j = i + d
        if 0 <= j < len(steps):
            steps[i], steps[j] = steps[j], steps[i]
            self.render_steps()

    def apply_all_timing(self):
        steps = self.cur_steps()
        if not steps:
            return
        try:
            h = max(1, int(float(self.all_hold.get())))
            g = max(0, int(float(self.all_gap.get())))
        except ValueError:
            messagebox.showwarning(APP_TITLE, "請輸入數字")
            return
        for st in steps:
            st["hold_ms"], st["gap_ms"] = h, g
        self.render_steps()

    def pick_actions(self, i):
        st = self.cur_steps()[i]
        win = tk.Toplevel(self.root)
        win.title("第 %d 步：選擇要同時按的按鈕" % (i + 1))
        win.transient(self.root)
        win.resizable(False, False)
        win.grab_set()
        vars_ = {}
        frm = ttk.Frame(win, padding=10)
        frm.pack()
        for col, actions in enumerate([LEFT_ACTIONS, RIGHT_ACTIONS]):
            for r, (code, label) in enumerate(actions):
                v = tk.BooleanVar(value=code in st.get("actions", []))
                ttk.Checkbutton(frm, text=ACTION_LABELS[code], variable=v).grid(row=r, column=col, sticky="w", padx=10, pady=1)
                vars_[code] = v

        def ok():
            st["actions"] = [a for a in ALL_ACTIONS if vars_[a].get()]
            win.destroy()
            self.render_steps()
        bf = ttk.Frame(win, padding=(10, 0, 10, 10))
        bf.pack(fill="x")
        ttk.Button(bf, text="確定", command=ok).pack(side="right", padx=4)
        ttk.Button(bf, text="取消", command=win.destroy).pack(side="right")
        win.bind("<Return>", lambda e: ok())
        win.bind("<Escape>", lambda e: win.destroy())

    def test_macro(self):
        if self.cur_macro is None:
            return
        if not (self.engine and self.engine.running):
            messagebox.showinfo(APP_TITLE, "請先按下方的「▶ 開始」，再按測試播放。")
            return
        self.engine.play_now = json.loads(json.dumps(self.macros[self.cur_macro]))

    def refresh_keys(self):
        for (a, s), b in self.key_btns.items():
            b.config(text=fmt_key(self.keys[a][s]) if self.keys[a][s] else "（未設定）")
        self.toggle_btn.config(text=fmt_key(self.toggle_key) if self.toggle_key else "（未設定）")
        self.half_btn.config(text=fmt_key(self.half_key) if self.half_key else "（未設定）")

    # ----- 按鍵擷取 -----
    def capture(self, action, slot):
        if keyboard is None:
            self.show_import_error()
            return
        if self.capturing:
            return
        self.capturing = True
        self.capture_action = action
        btn = {"__toggle__": self.toggle_btn, "__half__": self.half_btn,
               "__macro__": self.mc_trig_btn, "__ovkey__": self.ov_key_btn}.get(action) or self.key_btns[(action, slot)]
        btn.config(text="請按鍵…")
        self.root.focus_set()

        def wait():
            while True:
                ev = keyboard.read_event()
                if ev.event_type == "down":
                    break
            name = (ev.name or "").lower()
            # 等放開，避免剛設定完就觸發
            while name and keyboard.is_pressed(name):
                time.sleep(0.02)
            self.pending_key = (action, slot, name)   # 交給主執行緒的 tick() 處理

        threading.Thread(target=wait, daemon=True).start()

    def capture_combo(self):
        """擷取巨集觸發鍵：可單鍵，也可組合（先按住 Alt / Ctrl / 滑鼠側鍵…再按另一個鍵），全部放開後完成"""
        if keyboard is None:
            self.show_import_error()
            return
        if self.capturing or self.cur_macro is None:
            return
        self.capturing = True
        self.mc_trig_btn.config(text="請按鍵或組合鍵…")
        self.status_var.set("先按住 Alt / Ctrl / Shift / 滑鼠側鍵等，再按另一個鍵；全部放開就完成。Esc 取消")
        self.root.focus_set()

        def worker():
            order, held, esc = [], set(), [False]

            def on_event(e):
                n = (e.name or "").lower()
                if not n:
                    return
                if e.event_type == "down":
                    if n == "esc":
                        esc[0] = True
                    held.add(n)
                    if n not in order:
                        order.append(n)
                else:
                    held.discard(n)

            hook = keyboard.hook(on_event)
            result, seen, t0 = "", False, time.time()
            try:
                while time.time() - t0 < 10:
                    if esc[0]:
                        break
                    mouse_held = set()
                    if _user32 is not None:
                        for b in ("right", "middle", "x1", "x2"):   # 左鍵不收，避免誤點
                            if mouse_down(b):
                                mouse_held.add("mouse_" + b)
                    for t in mouse_held:
                        if t not in order:
                            order.append(t)
                    if held or mouse_held:
                        seen = True
                    elif seen:
                        result = TRIG_SEP.join(order)
                        break
                    time.sleep(0.01)
            finally:
                keyboard.unhook(hook)
            self.pending_key = ("__macro__", 0, result)

        threading.Thread(target=worker, daemon=True).start()

    def trigger_warning(self, trig):
        toks = split_trigger(trig)
        if not toks:
            return "已清除觸發鍵"
        msgs = ["觸發鍵設為「%s」" % trigger_text(trig)]
        main, mods = toks[-1], toks[:-1]

        def used_by(t):
            if t.startswith("mouse_"):
                label = dict(MOUSE_CHOICES).get(t[6:], "")
                return [ACTION_LABELS[a] for a in ALL_ACTIONS if label and self.mouse_vars[a].get() == label]
            return [ACTION_LABELS[a] for a in ALL_ACTIONS if t in self.keys[a]]
        u = used_by(main)
        if u:
            msgs.append("「%s」原本對應 %s，組合成立時只觸發巨集" % (trigger_text(main), "、".join(u)))
        for md in mods:
            u = used_by(md)
            if u:
                msgs.append("注意：按住「%s」時仍會送出 %s" % (trigger_text(md), "、".join(u)))
        return "；".join(msgs)

    def set_key(self, action, slot, name):
        self.capturing = False
        self.capture_action = None
        if name and name != "esc":
            if action == "__toggle__":
                self.toggle_key = name
            elif action == "__half__":
                self.half_key = name
            elif action == "__ovkey__":
                self.ov_key = name
                self.ov_key_btn.config(text=fmt_key(name))
                return
            elif action == "__macro__":
                if self.cur_macro is not None:
                    name = "" if name == "__clear__" else name
                    self.macros[self.cur_macro]["trigger"] = name
                    self.status_var.set(self.trigger_warning(name))
                    self.refresh_macro_list(select=self.cur_macro)
                return
            else:
                for a in ALL_ACTIONS:                    # 同一個鍵只能對應一個動作
                    for s in (0, 1):
                        if self.keys[a][s] == name:
                            self.keys[a][s] = ""
                self.keys[action][slot] = name
        if action == "__macro__":               # 取消擷取 → 還原按鈕文字
            if self.cur_macro is not None:
                self.mc_trig_btn.config(text=trigger_text(self.macros[self.cur_macro].get("trigger")) or "（未設定）")
                self.status_var.set("已取消設定觸發鍵")
            return
        self.refresh_keys()

    def clear_key(self, action, slot):
        if action == "__ovkey__":
            self.ov_key = ""
            self.ov_key_btn.config(text="（未設定）")
            return
        if action == "__half__":
            self.half_key = ""
        elif action in self.keys:
            self.keys[action][slot] = ""
        self.refresh_keys()

    def set_hover(self, action):
        self.hover_action = action

    def update_pad_canvas(self):
        labels = self.pad_labels()
        sig = (self.pad_code(), json.dumps(labels, sort_keys=True, ensure_ascii=False))
        if sig != self.pad_canvas.sig:
            self.pad_canvas.draw(self.pad_code(), labels)
            self.pad_canvas.sig = sig
        hl = {a for a in (self.capture_action, self.hover_action) if a in ALL_ACTIONS}
        live = self.engine.live_set if (self.engine and self.engine.running) else set()
        self.pad_canvas.refresh(hl, live)
        a = self.capture_action if self.capture_action in ALL_ACTIONS else self.hover_action
        if a in ALL_ACTIONS:
            keys = [fmt_key(k) for k in self.keys[a] if k]
            mouse = self.mouse_vars[a].get()
            if mouse != "—":
                keys.append("滑鼠" + mouse)
            if self.capture_action == a:
                self.pic_hint.set("設定「%s」：請按鍵…" % ACTION_LABELS[a])
            else:
                self.pic_hint.set("%s ＝ %s" % (ACTION_LABELS[a], "、".join(keys) or "（未設定）"))
        else:
            self.pic_hint.set("")

    def pad_code(self):
        return next((c for c, l in PAD_TYPES if l == self.m_padtype.get()), "xbox")

    def padtype_changed(self, render=True):
        set_label_style(self.pad_code())
        for code, lab in self.row_labels.items():
            lab.config(text=ACTION_LABELS[code])
        self.root.title(APP_TITLE + ("（PS4 模式）" if self.pad_code() == "ds4" else "（Xbox 模式）"))
        if getattr(self, "pad_canvas", None):
            self.pad_canvas.sig = None           # 下一次 tick 重畫
        if render:
            self.render_steps()

    def hold_code(self):
        return next((c for c, l in HOLD_CHOICES if l == self.m_hold.get()), "")

    def hold_selected(self, quiet=False):
        code = self.hold_code()
        if not code:
            return
        label = dict(MOUSE_CHOICES)[code]
        for a, v in self.mouse_vars.items():
            if v.get() == label:
                v.set("—")
                if not quiet:
                    self.status_var.set("「滑鼠%s」改當搖桿啟動鍵，已從「%s」的對應移除" % (label, ACTION_LABELS[a]))

    def mouse_selected(self, action):
        chosen = self.mouse_vars[action].get()
        code = next((c for c, l in MOUSE_CHOICES if l == chosen), "")
        if code and code == self.hold_code():
            self.mouse_vars[action].set("—")
            self.status_var.set("滑鼠%s 已用來啟動滑鼠搖桿，不能再對應按鍵（可在「其他設定」更改）" % chosen)
            return
        if chosen != "—":
            for a, v in self.mouse_vars.items():
                if a != action and v.get() == chosen:
                    v.set("—")

    def reset_default(self):
        if messagebox.askyesno(APP_TITLE, "要把目前設定檔「%s」恢復成預設值嗎？\n（按「儲存」之後才會寫入）" % self.profile):
            self.cfg = json.loads(json.dumps(DEFAULT_CONFIG))
            self.apply_cfg(self.cfg)

    # ----- 執行 -----
    def show_import_error(self):
        messagebox.showerror(APP_TITLE, "缺少必要套件或驅動：\n%s\n\n請在命令提示字元執行：\npip install vgamepad keyboard\n"
                             "（安裝時跳出 ViGEmBus 視窗請按同意）" % IMPORT_ERROR)

    def toggle_run(self):
        if self.engine is None:
            self.show_import_error()
            return
        if self.engine.running:
            self.engine.stop()
            self.start_btn.config(text="▶ 開始", style="Big.Amber.TButton")
        else:
            self.save(quiet=True)
            self._last_cfg_json = json.dumps(self.cfg, sort_keys=True, ensure_ascii=False)
            try:
                self.engine.start(self.cfg)
            except Exception as e:
                messagebox.showerror(APP_TITLE, "無法建立虛擬手把：%s\n\n請確認已安裝 ViGEmBus 驅動。" % e)
                return
            self.start_btn.config(text="■ 停止", style="Big.Red.TButton")

    def sync_live_cfg(self):
        """執行中每 0.4 秒檢查一次介面設定，有變動就即時套用（不用停止再開始）"""
        now = time.time()
        if now - getattr(self, "_last_sync", 0) < 0.4:
            return
        self._last_sync = now
        cfg = self.collect()
        js = json.dumps(cfg, sort_keys=True, ensure_ascii=False)
        if js != getattr(self, "_last_cfg_json", None):
            self._last_cfg_json = js
            self.cfg = cfg
            self.engine.new_cfg = cfg

    def tick(self):
        try:
            self.update_pad_canvas()
            self.update_titlebar()
        except Exception:
            pass
        try:
            self.update_overlay()
        except Exception as e:
            self.status_var.set("浮水印錯誤：%s" % e)
        now = time.time()
        if now - getattr(self, "_last_dirty_check", 0) > 0.5:
            self._last_dirty_check = now
            try:
                self.dirty_var.set("● 未儲存" if self.is_dirty() else "")
            except Exception:
                pass
        if self.engine and self.engine.running and not self.capturing:
            try:
                self.sync_live_cfg()
            except Exception:
                pass
        if self.pending_key:
            pk, self.pending_key = self.pending_key, None
            self.set_key(*pk)
        if self.engine:
            if self.engine.running or self.engine.status in ("已停止", "發生錯誤"):
                self.status_var.set(self.engine.status + (("：" + self.engine.error) if self.engine.error else ""))
            self.live_var.set(self.engine.live if self.engine.running else "")
            if not self.engine.running and self.start_btn.cget("text") != "▶ 開始":
                self.start_btn.config(text="▶ 開始", style="Big.Amber.TButton")
        self.root.after(80, self.tick)

    def on_close(self):
        if not self.confirm_leave():
            return
        if self.engine and self.engine.running:
            self.engine.stop()
        self.root.destroy()


def main():
    # Python 預設每 5 毫秒才在執行緒之間切換一次；介面在重畫時，手把引擎（每 4 毫秒更新）
    # 會被卡住而一頓一頓。改成 1 毫秒切換，讓引擎能準時送出搖桿位置
    sys.setswitchinterval(0.001)
    root = tk.Tk()
    apply_theme(root)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
