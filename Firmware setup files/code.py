import json
import os
import board
import busio

from kmk.kmk_keyboard import KMKKeyboard
from kmk.keys import KC
from kmk.scanners.keypad import KeysScanner
from kmk.modules.layers import Layers
from kmk.modules.encoder import EncoderHandler
from kmk.extensions import Extension
from kmk.extensions.media_keys import MediaKeys
from kmk.extensions.display import Display, TextEntry, ImageEntry
from kmk.extensions.display.ssd1306 import SSD1306

# ---------------------------------------------------------------------------
# 1. Default Configuration (used if config.json is missing or incomplete)
# ---------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "layers": [
        {
            "name": "WASD",
            "keys": ["KC.W", "KC.A", "KC.S", "KC.D", "KC.MUTE"],
            "encoder": ["KC.VOLD", "KC.VOLU"],
        },
        {
            "name": "MEDIA",
            "keys": ["KC.MPLY", "KC.MPRV", "KC.MNXT", "KC.TO(0)", "KC.MUTE"],
            "encoder": ["KC.VOLD", "KC.VOLU"],
        },
    ],
    "oled": {
        "title": "NULL MACROPAD",
        "inverted_header": True,
        "show_counter": True,
        "show_logo": True,
        "logo_path": "/logo.bmp",
    },
}


def load_config(path="/config.json"):
    try:
        with open(path, "r") as f:
            data = json.load(f)
        if not isinstance(data.get("layers"), list) or len(data["layers"]) == 0:
            data["layers"] = DEFAULT_CONFIG["layers"]
        oled = DEFAULT_CONFIG["oled"].copy()
        if isinstance(data.get("oled"), dict):
            oled.update(data["oled"])
        data["oled"] = oled
        return data
    except Exception as e:
        print("Using default config (config.json not loaded):", e)
        return DEFAULT_CONFIG


def file_exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


def parse_kc(expr):
    """Safely converts strings like 'KC.W', 'KC.TO(1)', or 'KC.LCTL(KC.C)' into KMK keycodes."""
    if not isinstance(expr, str):
        return KC.NO
    s = expr.strip()
    if not s:
        return KC.NO
    if s.startswith("KC."):
        s = s[3:]

    if "(" in s and s.endswith(")"):
        open_idx = s.index("(")
        func_name = s[:open_idx].strip()
        inner_str = s[open_idx + 1 : -1].strip()
        func = getattr(KC, func_name, None)
        if callable(func):
            if func_name in ("TO", "MO", "TG", "DF", "LT", "TT", "LM", "OSL"):
                try:
                    if "," in inner_str:
                        idx_str, key_str = [p.strip() for p in inner_str.split(",", 1)]
                        return func(int(idx_str), parse_kc(key_str))
                    return func(int(inner_str))
                except Exception as e:
                    print("Invalid layer keycode:", expr, e)
                    return KC.NO
            return func(parse_kc(inner_str))

    key = getattr(KC, s, None)
    if key is None:
        print("Unknown keycode:", expr)
        return KC.NO
    return key


config = load_config()

# ---------------------------------------------------------------------------
# 2. Initialize Keyboard, Layers & Media Keys
# ---------------------------------------------------------------------------
keyboard = KMKKeyboard()
keyboard.modules.append(Layers())
keyboard.extensions.append(MediaKeys())

# Hardware pin mapping for Null Macropad v2 (Direct-to-GND)
PINS = [
    board.D9,   # Switch 1 (Top Middle)
    board.D7,   # Switch 2 (Bottom Left)
    board.D10,  # Switch 3 (Bottom Middle)
    board.D8,   # Switch 4 (Bottom Right)
    board.D6,   # Encoder Push Button
]
keyboard.matrix = KeysScanner(pins=PINS, value_when_pressed=False)

# Build multi-layer keymap and encoder map from config.json
keymap = []
encoder_map = []
layer_names = []

for idx, layer in enumerate(config["layers"]):
    layer_names.append(str(layer.get("name", f"L{idx}")))
    raw_keys = layer.get("keys", [])
    padded_keys = (raw_keys + ["KC.NO"] * 5)[:5]
    keymap.append([parse_kc(k) for k in padded_keys])

    raw_enc = layer.get("encoder", ["KC.VOLD", "KC.VOLU"])
    ccw = parse_kc(raw_enc[0]) if len(raw_enc) > 0 else KC.VOLD
    cw = parse_kc(raw_enc[1]) if len(raw_enc) > 1 else KC.VOLU
    encoder_map.append(((ccw, cw),))

keyboard.keymap = keymap

# Rotary encoder (Left = index 0, Right = index 1)
encoder_handler = EncoderHandler()
encoder_handler.pins = ((board.D2, board.D3, None, False, 4),)
encoder_handler.map = encoder_map
keyboard.modules.append(encoder_handler)

# ---------------------------------------------------------------------------
# 3. Configure 128x32 SSD1306 OLED Display
# ---------------------------------------------------------------------------
i2c_bus = busio.I2C(board.SCL, board.SDA)
oled_driver = SSD1306(i2c=i2c_bus, device_address=0x3C)

oled_cfg = config["oled"]
logo_path = oled_cfg.get("logo_path", "/logo.bmp")
has_logo = bool(oled_cfg.get("show_logo", True)) and file_exists(logo_path)

# Shift text right when a 32x32 BMP icon is displayed on the left
text_x = 38 if has_logo else 0
title_text = str(oled_cfg.get("title", "NULL MACROPAD"))
if oled_cfg.get("inverted_header", True) and not has_logo:
    title_entry = TextEntry(text=f" {title_text} ", x=64, y=0, x_anchor="M", inverted=True)
else:
    title_entry = TextEntry(
        text=title_text,
        x=text_x,
        y=0,
        inverted=bool(oled_cfg.get("inverted_header", False)),
    )

initial_mode = f"Mode: {layer_names[0]}" if layer_names else "Mode: Ready"
mode_entry = TextEntry(text=initial_mode, x=text_x, y=18)

show_counter = bool(oled_cfg.get("show_counter", True))
counter_entry = TextEntry(text="0", x=127, y=18, x_anchor="R") if show_counter else None

entries = []
if has_logo:
    entries.append(ImageEntry(image=logo_path, x=0, y=0))
entries.append(title_entry)
entries.append(mode_entry)
if counter_entry is not None:
    entries.append(counter_entry)

display = Display(
    display=oled_driver,
    entries=entries,
    width=128,
    height=32,
)
keyboard.extensions.append(display)

# ---------------------------------------------------------------------------
# 4. Live OLED Status Extension (updates active layer & hit counter)
# ---------------------------------------------------------------------------
class ConfigOledUpdater(Extension):
    def __init__(self):
        self.press_count = 0
        self.last_count = -1
        self.last_layer = -1

    def on_runtime_enable(self, sandbox):
        return

    def on_runtime_disable(self, sandbox):
        return

    def during_bootup(self, sandbox):
        return

    def before_matrix_scan(self, sandbox):
        active_layer = keyboard.active_layers[0] if keyboard.active_layers else 0
        if active_layer != self.last_layer and getattr(mode_entry, "widget", None):
            name = layer_names[active_layer] if active_layer < len(layer_names) else f"L{active_layer}"
            mode_entry.widget.text = f"Mode: {name}"
            self.last_layer = active_layer

        if (
            counter_entry is not None
            and self.press_count != self.last_count
            and getattr(counter_entry, "widget", None)
        ):
            counter_entry.widget.text = str(self.press_count)
            self.last_count = self.press_count

    def after_matrix_scan(self, sandbox):
        return

    def before_hid_send(self, sandbox):
        if sandbox.matrix_update and sandbox.matrix_update.pressed:
            self.press_count += 1

    def after_hid_send(self, sandbox):
        return

    def on_powersave_enable(self, sandbox):
        return

    def on_powersave_disable(self, sandbox):
        return


keyboard.extensions.append(ConfigOledUpdater())

if __name__ == "__main__":
    keyboard.go()