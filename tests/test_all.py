# -*- coding: utf-8 -*-
"""Bigder 鍵盤模擬 全功能測試（Linux + Xvfb，用假的 keyboard / vgamepad / user32，不需要 Windows）
用法（在 repo 根目錄）：xvfb-run -a python3 -u tests/test_all.py .
需要：python3-tk、xvfb"""
import ctypes, importlib.util, importlib.machinery, json, math, os, shutil, sys, threading, time, traceback

SRC = sys.argv[1]
WORK = "/tmp/bkrun"
shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK)
for f in ("bigder_kb.pyw", "pad_art.py"):
    shutil.copy(os.path.join(SRC, f), WORK)
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "stubs"), WORK]
import keyboard, vgamepad

spec = importlib.util.spec_from_file_location("bk", os.path.join(WORK, "bigder_kb.pyw"),
                                              loader=importlib.machinery.SourceFileLoader("bk", os.path.join(WORK, "bigder_kb.pyw")))
bk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bk)


# ---------- 假的 Windows user32（游標、滑鼠鍵、視窗位置）----------
class FakeUser32:
    def __init__(self):
        self.pos = [500, 500]; self.buttons = set()
    def GetCursorPos(self, ref):
        ref._obj.x, ref._obj.y = int(self.pos[0]), int(self.pos[1]); return 1
    def SetCursorPos(self, x, y):
        self.pos = [x, y]; return 1
    def GetAsyncKeyState(self, vk):
        return 0x8000 if vk in self.buttons else 0
    def GetForegroundWindow(self): return 1
    def GetWindowRect(self, h, ref):
        r = ref._obj
        for k, v in (("left", 0), ("top", 0), ("right", 1000), ("bottom", 1000)):
            if hasattr(r, k): setattr(r, k, v)
        return 1
    def __getattr__(self, n):
        return lambda *a, **k: 0
U = FakeUser32()
bk._user32 = U

RESULTS = []
def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("  ✅ " if ok else "  ❌ ") + name + (("  — " + detail) if detail and not ok else ""))

def section(t):
    print("\n■ " + t)

def run_engine(cfg, actions, settle=0.15):
    """啟動引擎 → 依序執行 actions（函式）→ 回傳每一步之後最後送出的手把狀態"""
    keyboard.DOWN.clear(); U.buttons.clear(); vgamepad.SENT.clear()
    eng = bk.Engine()
    eng.start(cfg)
    states = []
    try:
        for act in actions:
            act(eng)
            time.sleep(settle)
            states.append(vgamepad.SENT[-1] if vgamepad.SENT else None)
    finally:
        err = eng.error
        eng.stop()
    return states, err, eng

def press(*keys):
    return lambda e: (keyboard.DOWN.clear(), keyboard.DOWN.update(keys))


# =====================================================================
section("1. 設定檔驗證（Claude Security F1 及延伸）")
D = bk.merge_default({})
check("預設設定可以產生", isinstance(D, dict) and D["toggle_key"] == "f8")
check("預設按鍵對應全部是合法動作", all(v in bk.ALL_ACTIONS for v in D["mapping"].values()))
bad_inputs = {
    "F1：toggle_key 是數字": {"toggle_key": 5},
    "F1：toggle_key 是不存在的滑鼠鍵": {"toggle_key": "mouse_zz"},
    "half_stick_key 是物件": {"half_stick_key": {"a": 1}},
    "poll_hz 超大": {"poll_hz": 1e12},
    "poll_hz 是字串": {"poll_hz": "fast"},
    "poll_hz 是 NaN": {"poll_hz": float("nan")},
    "mapping 是清單": {"mapping": [1, 2]},
    "mapping 值不是動作": {"mapping": {"w": "FLY", "j": 3, "k": "A"}},
    "mouse 是字串": {"mouse": "x"},
    "mouse 數值亂填": {"mouse": {"deadzone_px": -5, "full_px": "x", "sensitivity": 1e99, "smoothing": 7,
                              "hold_key": 3, "mode": None, "center": 1, "stick": [], "buttons": {"left": "RT", "zz": "A", "right": 9}}},
    "macros 是字串": {"macros": "x"},
    "macros 內容亂填": {"macros": [1, None, {"name": 3, "trigger": [1], "steps": "x"},
                                {"steps": [1, {"actions": "A", "hold_ms": "x", "gap_ms": -9}, {"actions": ["A", 3], "hold_ms": 1e30}]}]},
    "巨集有 10 萬步": {"macros": [{"name": "大", "trigger": "", "steps": [{"actions": ["A"], "hold_ms": 50, "gap_ms": 50}] * 100000}]},
}
for name, cfg in bad_inputs.items():
    try:
        c = bk.merge_default(json.loads(json.dumps(cfg, allow_nan=True)))
        ok = (isinstance(c["toggle_key"], str) and isinstance(c["half_stick_key"], str)
              and 60 <= c["poll_hz"] <= 1000 and isinstance(c["mapping"], dict)
              and all(v in bk.ALL_ACTIONS for v in c["mapping"].values())
              and isinstance(c["mouse"]["hold_key"], str) and 0 <= c["mouse"]["deadzone_px"] <= 2000
              and 0 <= c["mouse"]["smoothing"] <= 0.95 and all(k in bk.MOUSE_VK for k in c["mouse"]["buttons"])
              and isinstance(c["macros"], list)
              and all(isinstance(m, dict) and isinstance(m["steps"], list) and len(m["steps"]) <= bk.MAX_STEPS for m in c["macros"])
              and all(isinstance(st.get("hold_ms", 50), (int, float)) for m in c["macros"] for st in m["steps"]))
        check("擋下：" + name, ok, json.dumps(c, ensure_ascii=False)[:200])
    except Exception as e:
        check("擋下：" + name, False, repr(e))
check("fmt_key 不認得的滑鼠鍵不會當掉", bk.fmt_key("mouse_zz") == "MOUSE_ZZ")

section("2. 舊版巨集自動換算（v1.3 起間隔從按下開始算）")
old = bk.merge_default({"macros": [{"name": "舊", "trigger": "1", "steps": [
    {"actions": ["LS_DOWN"], "hold_ms": 40, "gap_ms": 20}, {"actions": ["X"], "hold_ms": 60, "gap_ms": 0}]}]})
st = old["macros"][0]["steps"]
check("舊間隔 20 → 新間隔 60（按住 40＋20）", st[0]["gap_ms"] == 60 and old["macros"][0]["timing"] == "press")
again = bk.merge_default(json.loads(json.dumps(old)))
check("已換算過的不會再換算一次", again["macros"][0]["steps"][0]["gap_ms"] == 60)
v12 = bk.merge_default({"macros": [{"name": "v1.2", "trigger": "", "timing": "press",
                                    "steps": [{"actions": ["LB"], "hold_ms": 300, "gap_ms": 0, "until": 2, "keep": ["LB"]}]}]})
check("v1.1/v1.2 的 keep、until 欄位會被清掉", "until" not in v12["macros"][0]["steps"][0] and "keep" not in v12["macros"][0]["steps"][0])

section("3. 招式表文字")
check("↓↘→+X 顯示正確", bk.step_text(["LS_DOWN", "LS_RIGHT", "X"]).endswith("X"), bk.step_text(["LS_DOWN", "LS_RIGHT", "X"]))

section("4. 引擎：一般按鍵 → 手把（Xbox）")
cfg = bk.merge_default({"mouse": {"enabled": False}})
states, err, _ = run_engine(cfg, [press(), press("j"), press("w"), press("w", "d"), press("w", "left ctrl"), press("z"), press()])
check("引擎啟動沒有錯誤", err is None, err)
check("沒按鍵：手把歸零", states[0] and not states[0][2] and states[0][3] == (0.0, 0.0))
check("J → A 鍵", states[1] and "XUSB_GAMEPAD_A" in states[1][2], str(states[1]))
check("W → 左搖桿往上", states[2] and states[2][3][1] > 0.99, str(states[2][3]))
lx, ly = states[3][3]
check("W+D → 斜右上（約 0.707）", abs(lx - 0.7071) < 0.01 and abs(ly - 0.7071) < 0.01, str((lx, ly)))
check("按住左 Ctrl 慢走 → 搖桿一半", abs(states[4][3][1] - 0.5) < 0.01, str(states[4][3]))
check("Z → LT 扳機", states[5][5] == 1.0, str(states[5]))
check("全部放開 → 歸零", not states[6][2] and states[6][3] == (0.0, 0.0) and states[6][5] == 0.0)

section("5. 引擎：F8 暫停 / 恢復")
states, err, eng = run_engine(cfg, [press("j"), press("f8"), press(), press("j"), press("f8"), press(), press("j")])
check("按 F8 後 J 沒作用（暫停）", "XUSB_GAMEPAD_A" not in states[3][2], str(states[3]))
check("再按 F8 恢復，J 又有作用", "XUSB_GAMEPAD_A" in states[6][2], str(states[6]))

section("6. 引擎：PS4 手把")
cfg_ps = bk.merge_default({"pad_type": "ds4", "mouse": {"enabled": False}})
states, err, _ = run_engine(cfg_ps, [press("j"), press("t"), press("w")])
check("PS4 引擎沒有錯誤", err is None, err)
check("PS4：J → ✕（CROSS）", states[0] and any("CROSS" in b for b in states[0][2]), str(states[0]))
check("PS4：T → 十字鍵上", states[1] and states[1][7] and "NORTH" in str(states[1][7]), str(states[1]))
check("PS4：W → 左搖桿往上（PS4 的 Y 軸方向相反）", states[2] and states[2][3][1] < -0.99, str(states[2][3]))

section("7. 引擎：F1 壞設定檔不會讓引擎出錯")
evil = bk.merge_default({"toggle_key": "mouse_zz", "half_stick_key": "notakey", "mouse": {"enabled": False}})
states, err, _ = run_engine(evil, [press("j"), press()])
check("toggle_key＝mouse_zz 時引擎照常運作", err is None and "XUSB_GAMEPAD_A" in states[0][2], str(err))
raw_evil = {"toggle_key": "notakey", "half_stick_key": "alsobad", "mouse": {"enabled": False}}
states, err, _ = run_engine(bk.merge_default(raw_evil), [press("j")])
check("鍵名不存在（keyboard 丟 ValueError）時引擎照常運作", err is None, str(err))

section("8. 巨集時間（按下後隔多久按下一步）")
mac = {"name": "LB→X", "trigger": "1", "enabled": True, "timing": "press", "steps": [
    {"actions": ["LB"], "hold_ms": 300, "gap_ms": 150}, {"actions": ["X"], "hold_ms": 100, "gap_ms": 150},
    {"actions": ["A"], "hold_ms": 100, "gap_ms": 0}]}
cfg_m = bk.merge_default({"macros": [mac], "mouse": {"enabled": False}})
keyboard.DOWN.clear(); vgamepad.SENT.clear()
eng = bk.Engine(); eng.start(cfg_m); time.sleep(0.1)
keyboard.DOWN.add("1"); time.sleep(0.05); keyboard.DOWN.discard("1"); time.sleep(0.7)
eng.stop()
sent = [s for s in vgamepad.SENT]
def first_time(cond):
    for s in sent:
        if cond(s): return s[0]
t_lb = first_time(lambda s: "XUSB_GAMEPAD_LEFT_SHOULDER" in s[2])
t_x = first_time(lambda s: "XUSB_GAMEPAD_X" in s[2])
t_lb_off = first_time(lambda s: t_lb and s[0] > t_lb and "XUSB_GAMEPAD_LEFT_SHOULDER" not in s[2])
t_a = first_time(lambda s: "XUSB_GAMEPAD_A" in s[2])
ok = None not in (t_lb, t_x, t_lb_off, t_a)
if ok:
    dx, doff, da = (t_x - t_lb) * 1000, (t_lb_off - t_lb) * 1000, (t_a - t_lb) * 1000
    print("     實測：X 在 LB 後 %.0fms、LB 放開 %.0fms、A 在 %.0fms" % (dx, doff, da))
    check("X 在 LB 按下後約 150ms 按下", 140 <= dx <= 175, "%.0f" % dx)
    check("LB 在約 300ms 才放開（和 X 重疊）", 290 <= doff <= 325, "%.0f" % doff)
    both = any("XUSB_GAMEPAD_LEFT_SHOULDER" in s[2] and "XUSB_GAMEPAD_X" in s[2] for s in sent)
    check("中間有 LB＋X 同時按著", both)
    check("A 在約 300ms 按下", 290 <= da <= 325, "%.0f" % da)
else:
    check("巨集有播放", False, str((t_lb, t_x, t_lb_off, t_a)))

section("9. 滑鼠右搖桿（方向模式、按住中鍵瞄準）")
cfg_mouse = bk.merge_default({})
U.pos = [500, 500]
def mouse(dx=0, dy=0, mid=None):
    def f(e):
        keyboard.DOWN.clear()
        if mid is True: U.buttons.add(0x04)
        if mid is False: U.buttons.discard(0x04)
        U.pos = [U.pos[0] + dx, U.pos[1] + dy]
    return f
seq = [mouse(mid=True), mouse(dx=100), mouse(dy=-100), mouse(dx=-120), mouse(dx=-120), mouse(mid=False)]
states, err, _ = run_engine(cfg_mouse, seq, settle=0.06)
ang = lambda s: math.degrees(math.atan2(s[4][1], s[4][0])) if s and s[4] != (0.0, 0.0) else None
print("     角度：", [None if a is None else round(a) for a in map(ang, states)])
check("滑鼠引擎沒有錯誤", err is None, err)
check("剛按中鍵：搖桿不動", states[0][4] == (0.0, 0.0))
check("往右 → 右搖桿朝右且推到底", ang(states[1]) is not None and abs(ang(states[1])) < 5 and abs(math.hypot(*states[1][4]) - 1) < 0.01, str(states[1][4]))
check("再往上 → 角度轉向上方", ang(states[2]) is not None and 20 < ang(states[2]) < 100, str(ang(states[2])))
check("往左回拉 → 轉向左邊", ang(states[4]) is not None and abs(ang(states[4])) > 120, str(ang(states[4])))
check("放開中鍵 → 回到中間", states[5][4] == (0.0, 0.0))
U.buttons.clear()
states, err, _ = run_engine(cfg_mouse, [lambda e: U.buttons.add(0x01), lambda e: U.buttons.discard(0x01)])
check("滑鼠左鍵 → RT", states[0][6] == 1.0 and states[1][6] == 0.0, str(states))

section("10. 執行中修改設定（Xbox → PS4 即時切換）")
keyboard.DOWN.clear(); vgamepad.SENT.clear()
eng = bk.Engine(); eng.start(cfg); time.sleep(0.1)
eng.new_cfg = cfg_ps; time.sleep(0.8); keyboard.DOWN.add("j"); time.sleep(0.1)
last = vgamepad.SENT[-1]; eng.stop()
check("切換後送出的是 PS4 手把", last[1] == "VDS4Gamepad" and any("CROSS" in b for b in last[2]), str(last[:3]))

# =====================================================================
section("11. 介面（在虛擬螢幕上真的開視窗）")
import tkinter as tk
MSG = []
for fn in ("showinfo", "showwarning", "showerror"):
    setattr(bk.messagebox, fn, lambda *a, _fn=fn, **k: MSG.append((_fn, a)))
bk.messagebox.askyesno = lambda *a, **k: True
bk.messagebox.askyesnocancel = lambda *a, **k: False
FILES = {}
bk.filedialog.askopenfilename = lambda **k: FILES.get("open", "")
bk.filedialog.asksaveasfilename = lambda **k: FILES.get("save", "")

def make_app():
    root = tk.Tk()
    app = bk.App(root)
    root.update()
    return root, app

try:
    root, app = make_app()
    check("視窗可以開啟", True)
    check("版本是 v1.5、日期 2026-12-02", bk.APP_VERSION == "v1.5" and bk.APP_DATE == "2026-12-02", bk.APP_VERSION)
    tabs = app.nb.tabs()
    for k in tabs:
        app.select_tab(k); root.update()
    check("切換每個分頁不出錯（共 %d 頁）" % len(tabs), len(tabs) >= 3)
    app.m_padtype.set(dict(bk.PAD_TYPES)["ds4"]); app.padtype_changed(); root.update()
    t_ps = root.title()
    app.m_padtype.set(dict(bk.PAD_TYPES)["xbox"]); app.padtype_changed(); root.update()
    check("切換 PS4 / Xbox 模式，標題跟著改", "PS4" in t_ps and "Xbox" in root.title(), t_ps)
    # 巨集：新增、加步驟、設時間、選按鈕、測試播放
    n0 = len(app.macros)
    app.add_macro(); root.update()
    check("新增巨集", len(app.macros) == n0 + 1 and app.macros[-1]["timing"] == "press")
    for _ in range(25):
        app.add_step()
    root.update()
    check("加步驟最多 20 步", len(app.cur_steps()) == bk.MAX_STEPS, str(len(app.cur_steps())))
    app.cur_steps()[0]["actions"] = ["LB"]; app.cur_steps()[0]["hold_ms"] = 300; app.cur_steps()[0]["gap_ms"] = 150
    app.render_steps(); app.update_total(); root.update()
    app.move_step(0, 1); app.move_step(1, -1); app.del_step(len(app.cur_steps()) - 1); root.update()
    check("步驟上移 / 下移 / 刪除", len(app.cur_steps()) == bk.MAX_STEPS - 1 and app.cur_steps()[0]["actions"] == ["LB"])
    app.dup_macro(); root.update()
    check("複製巨集", len(app.macros) == n0 + 2)
    app.del_macro(); root.update()
    check("刪除巨集", len(app.macros) == n0 + 1)
    line = app.step_line(app.cur_steps(), 0)
    check("招式表在重疊時顯示「＆」", line.endswith("＆"), line)
    # 存檔、重新讀取
    app.save(quiet=True); root.update()
    again = app.read_profile(app.profile)
    check("存檔後重新讀取，巨集還在", len(again["macros"]) == len(app.macros))
    # 匯出 / 匯入巨集
    FILES["save"] = "/tmp/bkrun/macros_export.json"
    app.export_macros(); root.update()
    check("匯出巨集檔案", os.path.exists(FILES["save"]))
    FILES["open"] = FILES["save"]
    before = len(app.macros); app.import_macros(); root.update()
    check("匯入巨集", len(app.macros) > before, str(MSG[-1:]))
    # 匯出 / 匯入設定檔（含 F1 惡意檔案）
    FILES["save"] = "/tmp/bkrun/profile_export.json"; app.export_profile(); root.update()
    check("匯出設定檔", os.path.exists(FILES["save"]))
    evil_path = "/tmp/bkrun/evil.json"
    json.dump({"kb2xbox": "profile", "toggle_key": 5, "half_stick_key": "mouse_zz", "poll_hz": 1e12,
               "mapping": {"w": "LS_UP", "q": 7}, "mouse": {"hold_key": 9, "buttons": {"zz": "A"}},
               "macros": [{"name": "大", "trigger": "", "steps": [{"actions": ["A"]}] * 50000}]},
              open(evil_path, "w"))
    FILES["open"] = evil_path
    app.ask_name = lambda *a, **k: "惡意測試"
    MSG.clear(); app.import_profile(); root.update()
    check("匯入 F1 惡意設定檔不當掉", app.cfg["toggle_key"] == "f8" or isinstance(app.cfg["toggle_key"], str), str(app.cfg.get("toggle_key")))
    check("惡意的 5 萬步巨集被截成 20 步", all(len(m["steps"]) <= bk.MAX_STEPS for m in app.macros))
    app.refresh_keys(); app.update_pad_canvas(); root.update()
    check("按鍵頁面重畫不出錯（F1 的 fmt_key）", True)
    # 開始 / 停止（真的跑引擎）
    MSG.clear(); app.toggle_run(); root.update(); time.sleep(0.3); root.update()
    running = app.engine.running
    app.toggle_run(); root.update()
    check("按「開始」→ 引擎跑起來，再按停止", running and not app.engine.running, str(MSG))
    # 浮水印
    app.overlay_visible = True
    for key in ("pad", "macros"):
        try:
            app.ov_data[key]["enabled"] = True
        except Exception:
            pass
    app.update_overlay(); root.update()
    check("圖像提示（浮水印）可以顯示", True)
    for _ in range(5):
        app.tick(); root.update()
    check("定時更新（tick）正常", True)
    root.destroy()
except Exception:
    check("介面測試", False, traceback.format_exc()[-800:])

section("12. 壞掉的「上次使用的設定檔」：程式還是打得開")
try:
    pdir = os.path.join(WORK, "設定檔")
    with open(os.path.join(pdir, "壞掉.json"), "w", encoding="utf-8") as f:
        f.write('{"toggle_key": 5, "mapping": "x", "macros": [{"steps": 3}]}')
    json.dump({"profile": "壞掉"}, open(os.path.join(WORK, "上次使用的設定檔.json"), "w", encoding="utf-8"), ensure_ascii=False)
    root, app = make_app()
    check("用壞設定檔開啟：視窗正常開啟", app.profile == "壞掉" and isinstance(app.cfg["toggle_key"], str), app.profile)
    root.destroy()
    with open(os.path.join(pdir, "壞掉.json"), "w", encoding="utf-8") as f:
        f.write("這不是 JSON")
    root, app = make_app()
    check("設定檔不是 JSON：視窗照樣開啟", True)
    root.destroy()
except Exception:
    check("壞設定檔開啟", False, traceback.format_exc()[-800:])

# =====================================================================
ok = sum(1 for _, o, _ in RESULTS if o)
print("\n==== 結果：%d / %d 通過 ====" % (ok, len(RESULTS)))
for n, o, d in RESULTS:
    if not o:
        print("失敗：", n, d)
os._exit(0 if ok == len(RESULTS) else 1)
