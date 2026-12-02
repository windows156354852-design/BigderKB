# 測試用假 vgamepad：記錄每次 update() 送出的手把狀態
import enum
class _E:
    def __getattr__(self, n): return n
XUSB_BUTTON = _E(); DS4_BUTTONS = _E(); DS4_SPECIAL_BUTTONS = _E(); DS4_DPAD_DIRECTIONS = _E()
SENT = []
class _Pad:
    def __init__(self): self.reset()
    def reset(self):
        self.buttons=set(); self.L=(0.0,0.0); self.R=(0.0,0.0); self.lt=self.rt=0.0; self.dpad=None
    def press_button(self, button): self.buttons.add(button)
    def release_button(self, button): self.buttons.discard(button)
    def press_special_button(self, special_button): self.buttons.add(special_button)
    def directional_pad(self, direction): self.dpad=direction
    def left_joystick_float(self, x_value_float, y_value_float): self.L=(x_value_float,y_value_float)
    def right_joystick_float(self, x_value_float, y_value_float): self.R=(x_value_float,y_value_float)
    def left_trigger_float(self, value_float): self.lt=value_float
    def right_trigger_float(self, value_float): self.rt=value_float
    def update(self):
        import time
        SENT.append((time.perf_counter(), type(self).__name__, frozenset(self.buttons), self.L, self.R, self.lt, self.rt, self.dpad))
class VX360Gamepad(_Pad): pass
class VDS4Gamepad(_Pad): pass
