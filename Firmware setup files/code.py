import board
import busio

from kmk.kmk_keyboard import KMKKeyboard
from kmk.keys import KC
from kmk.scanners.keypad import KeysScanner
from kmk.modules.encoder import EncoderHandler
from kmk.extensions.media_keys import MediaKeys
from kmk.extensions.display import Display, TextEntry
from kmk.extensions.display.ssd1306 import SSD1306

keyboard = KMKKeyboard()

# 1. Enable media keys (for the volume knob and mute button)
keyboard.extensions.append(MediaKeys())

# 2. Direct-to-GND switches in physical inverted-T WASD order
PINS = [
    board.D9,   # Switch 1 (Top Middle)    -> W
    board.D7,   # Switch 2 (Bottom Left)   -> A
    board.D10,  # Switch 3 (Bottom Middle) -> S
    board.D8,   # Switch 4 (Bottom Right)  -> D
    board.D6,   # Encoder Push Button      -> Mute
]

keyboard.matrix = KeysScanner(
    pins=PINS,
    value_when_pressed=False,
)

# 3. Rotary encoder rotation (A=D2, B=D3, 4 pulses per detent)
encoder_handler = EncoderHandler()
encoder_handler.pins = (
    (board.D2, board.D3, None, False, 4),
)
encoder_handler.map = [
    ((KC.VOLD, KC.VOLU),),  # Layer 0: (Turn Left / CCW, Turn Right / CW)
]
keyboard.modules.append(encoder_handler)

# 4. 0.91" 128x32 SSD1306 OLED Display (SDA=D4, SCL=D5)
i2c_bus = busio.I2C(board.SCL, board.SDA)
oled_driver = SSD1306(i2c=i2c_bus, device_address=0x3C)

display = Display(
    display=oled_driver,
    entries=[
        TextEntry(text="Null Macropad v2", x=0, y=0),
        TextEntry(text="Mode: WASD", x=0, y=16),
    ],
    width=128,
    height=32,
)
keyboard.extensions.append(display)

# 5. WASD Keymap (matches the exact order of PINS above)
keyboard.keymap = [
    [
        KC.W,     # Switch 1 (D9): Top Middle
        KC.A,     # Switch 2 (D7): Bottom Left
        KC.S,     # Switch 3 (D10): Bottom Middle
        KC.D,     # Switch 4 (D8): Bottom Right
        KC.MUTE,  # Encoder Click (D6): Mute
    ]
]

if __name__ == "__main__":
    keyboard.go()