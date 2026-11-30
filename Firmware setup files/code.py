import json
import time
import board
import busio
import displayio
import terminalio
from adafruit_display_text import label

from kmk.kmk_keyboard import KMKKeyboard
from kmk.keys import KC
from kmk.scanners.keypad import KeysScanner
from kmk.modules import Module
from kmk.modules.layers import Layers
from kmk.modules.encoder import EncoderHandler
from kmk.extensions import Extension
from kmk.extensions.media_keys import MediaKeys
from kmk.extensions.display import Display, TextEntry, ImageEntry
from kmk.extensions.display.ssd1306 import SSD1306

# =====================================================================
# 1. LOAD CONFIGURATION FROM CIRCUITPY/config.json
# =====================================================================
DEFAULT_CONFIG = {
    "knob_double_click_layer": False,
    "knob_tap_timeout_ms": 300,
    "layers": [
        {
            "name": "WASD",
            "keys": ["KC.W", "KC.A", "KC.S", "KC.D", "KC.MUTE"],
            "encoder": ["KC.VOLD", "KC.VOLU"],
        }
    ],
    "oled": {
        "title": "NULL MACROPAD",
        "inverted_header": True,
        "show_mode": True,
        "show_counter": True,
        "show_logo": True,
        "never_off": False,
        "sleep_timeout_sec": 60,
        "logo_path": "/logo.bmp",
    },
}

try:
    with open("/config.json", "r") as f:
        config = json.load(f)
except Exception as e:
    print("Using default config:", e)
    config = DEFAULT_CONFIG


# =====================================================================
# 2. KEYCODE PARSER (AVOIDS KC.TD LOOKUP ERRORS ON MINIMAL KMK BUILDS)
# =====================================================================
def _split_top_level_args(arg_str):
    parts = []
    depth = 0
    current = []
    for ch in arg_str:
        if ch == "(":
            depth += 1
            current.append(ch)
        elif ch == ")":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        parts.append("".join(current).strip())
    return [p for p in parts if p]


def extract_single_knob_code(code_str):
    """Unwrap 'KC.TD(KC.MUTE, KC.TO(1))' -> 'KC.MUTE' so KC never logs Invalid key: TD."""
    if not isinstance(code_str, str):
        return "KC.NO"
    s = code_str.strip()
    if s.startswith("KC.TD(") and s.endswith(")"):
        inner = s[6:-1].strip()
        args = _split_top_level_args(inner)
        if args:
            return args[0]
    return s


def parse_keycode(code_str):
    if not isinstance(code_str, str):
        return KC.NO
    s = extract_single_knob_code(code_str).strip()
    if not s:
        return KC.NO

    expr = s[3:] if s.startswith("KC.") else s
    if "(" in expr and expr.endswith(")"):
        paren_idx = expr.index("(")
        func_name = expr[:paren_idx].strip()
        inner = expr[paren_idx + 1 : -1].strip()
        fn = getattr(KC, func_name, None)
        if callable(fn):
            raw_args = _split_top_level_args(inner)
            parsed_args = [
                int(arg) if arg.isdigit() else parse_keycode(arg)
                for arg in raw_args
            ]
            try:
                return fn(*parsed_args)
            except Exception as err:
                print("Keycode call error:", s, err)
                return KC.NO

    return getattr(KC, expr, KC.NO)


# =====================================================================
# 3. SELF-CONTAINED DOUBLE-CLICK KNOB LAYER CYCLING MODULE
# =====================================================================
class KnobDoubleClickModule(Module):
    """Cycles active layers when key index 4 (D6 knob press) is double-tapped."""

    def __init__(self, enabled, num_layers, tap_timeout_ms=300, knob_key_index=4):
        self.enabled = bool(enabled) and num_layers > 1
        self.num_layers = num_layers
        self.tap_timeout_sec = max(0.15, int(tap_timeout_ms) / 1000.0)
        self.knob_key_index = knob_key_index
        self.last_press_time = 0.0
        self.awaiting_second_tap = False
        self.suppress_next_release = False

    def during_bootup(self, keyboard):
        pass

    def before_matrix_scan(self, keyboard):
        pass

    def after_matrix_scan(self, keyboard):
        if not self.enabled:
            return

        event = keyboard.matrix_update
        if event is None or event.key_number != self.knob_key_index:
            return

        now = time.monotonic()
        if event.pressed:
            if self.awaiting_second_tap and (now - self.last_press_time) <= self.tap_timeout_sec:
                # Second tap detected within window: suppress duplicate key and switch layer
                self.awaiting_second_tap = False
                self.suppress_next_release = True
                keyboard.matrix_update = None

                current_layer = keyboard.active_layers[0] if keyboard.active_layers else 0
                next_layer = (current_layer + 1) % self.num_layers
                keyboard.active_layers = [next_layer]
            else:
                self.last_press_time = now
                self.awaiting_second_tap = True
        else:
            if self.suppress_next_release:
                self.suppress_next_release = False
                keyboard.matrix_update = None

    def before_hid_send(self, keyboard):
        pass

    def after_hid_send(self, keyboard):
        pass

    def on_powersave_enable(self, keyboard):
        pass

    def on_powersave_disable(self, keyboard):
        pass


# =====================================================================
# 4. KEYBOARD & HARDWARE PIN SETUP (XIAO RP2040)
# =====================================================================
keyboard = KMKKeyboard()

# Switch matrix: D8 (Key 1), D9 (Key 2), D7 (Key 3), D10 (Key 4), D6 (Knob Press)
keyboard.matrix = KeysScanner(
    pins=(board.D8, board.D9, board.D7, board.D10, board.D6),
    value_when_pressed=False,
    pull=True,
)

raw_layers = config.get("layers", DEFAULT_CONFIG["layers"])
has_td_in_config = any(
    isinstance(l.get("keys"), list)
    and len(l["keys"]) >= 5
    and str(l["keys"][4]).strip().startswith("KC.TD(")
    for l in raw_layers
)
knob_dbl_enabled = bool(config.get("knob_double_click_layer", False)) or has_td_in_config
knob_tap_ms = int(config.get("knob_tap_timeout_ms", 300))

keyboard.modules.append(Layers())
keyboard.modules.append(
    KnobDoubleClickModule(
        enabled=knob_dbl_enabled,
        num_layers=len(raw_layers),
        tap_timeout_ms=knob_tap_ms,
        knob_key_index=4,
    )
)

encoder_handler = EncoderHandler()
encoder_handler.pins = ((board.D2, board.D3, None, False),)
keyboard.modules.append(encoder_handler)
keyboard.extensions.append(MediaKeys())

keymap = []
encoder_map = []
layer_names = []

for idx, layer in enumerate(raw_layers):
    layer_names.append(str(layer.get("name", f"L{idx}")))
    raw_keys = list(layer.get("keys", ["KC.NO"] * 5))
    while len(raw_keys) < 5:
        raw_keys.append("KC.NO")

    keymap.append([
        parse_keycode(raw_keys[0]),
        parse_keycode(raw_keys[1]),
        parse_keycode(raw_keys[2]),
        parse_keycode(raw_keys[3]),
        parse_keycode(raw_keys[4]),
    ])

    raw_enc = list(layer.get("encoder", ["KC.VOLD", "KC.VOLU"]))
    while len(raw_enc) < 2:
        raw_enc.append("KC.NO")
    encoder_map.append(((parse_keycode(raw_enc[0]), parse_keycode(raw_enc[1])),))

keyboard.keymap = keymap
encoder_handler.map = encoder_map


# =====================================================================
# 5. OLED DISPLAY & IDLE SCREEN TIMEOUT EXTENSION
# =====================================================================
oled_cfg = config.get("oled", DEFAULT_CONFIG["oled"])
never_off = bool(oled_cfg.get("never_off", False))
sleep_timeout_sec = int(oled_cfg.get("sleep_timeout_sec", 60))

display_ext = None
oled_driver = None

try:
    displayio.release_displays()
    i2c_bus = busio.I2C(board.D5, board.D4)
    oled_driver = SSD1306(i2c=i2c_bus, device_address=0x3C)

    entries = []
    text_x = 4
    if oled_cfg.get("show_logo", True):
        entries.append(ImageEntry(image=oled_cfg.get("logo_path", "/logo.bmp"), x=0, y=0))
        text_x = 38

    title_str = str(oled_cfg.get("title", "NULL MACROPAD"))[:15]
    entries.append(
        TextEntry(
            text=title_str,
            x=text_x,
            y=2,
            inverted=bool(oled_cfg.get("inverted_header", True)),
        )
    )

    if oled_cfg.get("show_mode", True):
        first_mode = layer_names[0] if layer_names else "L0"
        entries.append(TextEntry(text=f"Mode: {first_mode}", x=text_x, y=18))

    if oled_cfg.get("show_counter", True):
        entries.append(TextEntry(text="0", x=114, y=18))

    # Disable KMK's built-in 60s default off_time so ConfigOledUpdater controls sleep/wake cleanly
    display_ext = Display(
        display=oled_driver,
        entries=entries,
        width=128,
        height=32,
        dim_time=0,
        off_time=0,
    )
    keyboard.extensions.append(display_ext)
except Exception as oled_err:
    print("OLED setup skipped:", oled_err)
    display_ext = None
    oled_driver = None


class ConfigOledUpdater(Extension):
    """Updates layer mode & counter text and manages OLED idle sleep / never_off."""

    def __init__(self, disp_ext, driver, names, cfg):
        self.disp_ext = disp_ext
        self.driver = driver
        self.layer_names = names
        self.never_off = bool(cfg.get("never_off", False))
        self.timeout_sec = int(cfg.get("sleep_timeout_sec", 60))
        self.show_logo = bool(cfg.get("show_logo", True))
        self.show_mode = bool(cfg.get("show_mode", True))
        self.show_counter = bool(cfg.get("show_counter", True))
        self.last_activity = time.monotonic()
        self.is_sleeping = False
        self.last_layer = -1
        self.press_count = 0
        self.saved_root_group = None

    def _wake(self):
        if self.driver is None or not self.is_sleeping:
            return
        try:
            if hasattr(self.driver, "display") and self.driver.display is not None:
                try:
                    self.driver.display.wake()
                except Exception:
                    if self.saved_root_group is not None:
                        self.driver.display.root_group = self.saved_root_group
        except Exception:
            pass
        self.is_sleeping = False

    def _sleep(self):
        if self.driver is None or self.is_sleeping:
            return
        try:
            if hasattr(self.driver, "display") and self.driver.display is not None:
                try:
                    self.driver.display.sleep()
                except Exception:
                    self.saved_root_group = self.driver.display.root_group
                    self.driver.display.root_group = None
        except Exception:
            pass
        self.is_sleeping = True

    def on_runtime_enable(self, sandbox):
        pass

    def on_runtime_disable(self, sandbox):
        pass

    def during_bootup(self, sandbox):
        pass

    def before_matrix_scan(self, sandbox):
        if self.disp_ext is None:
            return

        now = time.monotonic()

        # Prevent KMK Display internal timer from ever sleeping if never_off is enabled
        if self.never_off:
            self.disp_ext._prev_time = now
            self._wake()

        # Check active layer updates
        active_layer = sandbox.active_layers[0] if sandbox.active_layers else 0
        if active_layer != self.last_layer:
            self.last_layer = active_layer
            self.last_activity = now
            self._wake()
            if self.show_mode and active_layer < len(self.layer_names):
                mode_idx = 2 if self.show_logo else 1
                if mode_idx < len(self.disp_ext.entries):
                    self.disp_ext.entries[mode_idx].text = f"Mode: {self.layer_names[active_layer]}"
                    self.disp_ext.render(active_layer)

        # Enforce idle sleep timeout when never_off is False
        if not self.never_off and self.timeout_sec > 0 and not self.is_sleeping:
            if (now - self.last_activity) >= self.timeout_sec:
                self._sleep()

    def after_matrix_scan(self, sandbox):
        if self.disp_ext is None:
            return

        if sandbox.matrix_update is not None or getattr(sandbox, "keys_pressed", None):
            self.notify_activity()
            if sandbox.matrix_update is not None and getattr(sandbox.matrix_update, "pressed", False):
                self.press_count += 1
                if self.show_counter:
                    cnt_idx = (2 if self.show_logo else 1) + (1 if self.show_mode else 0)
                    if cnt_idx < len(self.disp_ext.entries):
                        self.disp_ext.entries[cnt_idx].text = str(self.press_count % 1000)
                        active_layer = sandbox.active_layers[0] if sandbox.active_layers else 0
                        self.disp_ext.render(active_layer)

    def notify_activity(self):
        self.last_activity = time.monotonic()
        self._wake()

    def before_hid_send(self, sandbox):
        if getattr(sandbox, "hid_pending", False) or getattr(sandbox, "_hid_pending", False):
            self.notify_activity()

    def after_hid_send(self, sandbox):
        pass

    def on_powersave_enable(self, sandbox):
        pass

    def on_powersave_disable(self, sandbox):
        pass


if display_ext is not None:
    oled_updater = ConfigOledUpdater(display_ext, oled_driver, layer_names, oled_cfg)
    keyboard.extensions.append(oled_updater)
    if hasattr(encoder_handler, "on_move_do"):
        _orig_on_move_do = encoder_handler.on_move_do

        def _wake_on_encoder_move(kb, encoder_id, state):
            oled_updater.notify_activity()
            return _orig_on_move_do(kb, encoder_id, state)

        encoder_handler.on_move_do = _wake_on_encoder_move

if __name__ == "__main__":
    keyboard.go()