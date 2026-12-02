# 測試用假 keyboard 套件：用 DOWN 集合模擬按住的鍵
DOWN = set()
KNOWN = set("abcdefghijklmnopqrstuvwxyz0123456789") | {
    "space", "enter", "tab", "esc", "left shift", "right shift", "left ctrl", "right ctrl", "ctrl", "shift",
    "alt", "left alt", "up", "down", "left", "right"} | {"f%d" % i for i in range(1, 13)}
def is_pressed(k):
    if not isinstance(k, str):
        raise TypeError("bad key")
    if k not in KNOWN and "+" not in k:
        raise ValueError("Key %r is not mapped to any known key." % k)
    return k in DOWN
def key_to_scan_codes(k):
    if k not in KNOWN: raise ValueError(k)
    return (1,)
def hook(cb): return cb
def unhook(h): pass
def read_event(): raise RuntimeError("no events in test")
