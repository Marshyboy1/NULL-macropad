# NULL-macropad

![The-whole-project](https://i.imgur.com/EAyIyLz.png)

A compact, customizable 4-key macropad built around the Seeed Studio XIAO RP2040, featuring a clickable rotary encoder, a 0.91" OLED display, and a browser-based configurator. This project was a lot of fun to build—and because every switch is wired directly to ground, no diodes are required.

- **Maintainer:** [Matias](https://github.com/Marshyboy1)
- **Supported Hardware:** Seeed Studio XIAO RP2040, MX-style switches, EC11 rotary encoder, 0.91" 128×32 I2C OLED display (SSD1306)

> **Case Tolerance Disclaimer:** When designing v1, I forgot to add clearance tolerances to the 3D-printed case, so the PCB will either be a very tight fit or require slight filing. You can adjust the CAD/case file yourself for now or wait for an updated case revision.

---

## Hardware & PCB Design

### Schematic
![Schematic](https://i.imgur.com/KAyAQth.png)

### PCB Renders & Layout
![PCB Look](https://i.imgur.com/AGgp225.png)
![PCB Design](https://i.imgur.com/MZWd1Xc.png)
![PCB Design with silkscreen](https://i.imgur.com/HRaQOKm.png)

---

## Bill of Materials (BOM)

| Qty | Component | Notes |
| :--- | :--- | :--- |
| 1× | Seeed Studio XIAO RP2040 | Microcontroller |
| 4× | MX-style hall effect or mechanical switches | + 4× keycaps |
| 1× | EC11 rotary encoder | With push-button click |
| 1× | 0.91" OLED display (128×32) | I2C SSD1306 (`0x3C`) |
| 1× | 3D-printed case | Found in `productionv1/` |
| 4× | M2×2mm heatset inserts | Subject to change based on final screw test |
| 4× | Screws *(TBD — placeholder)* | Exact thread size and length currently being tested |

*(I also recommand getting hall effect switches for better customization and performance)*          
*(Parts can be sourced from AliExpress, Amazon, or your local electronics supplier.)*

---

## Repository Structure

- **`productionv1/`** — PCB Gerber files, 3D case files, and the CircuitPython `.uf2` bootloader image.
- **`firmware/`** — `code.py`, `config.json`, and the required CircuitPython libraries.
- **`docs/`** — Web-based keymap and OLED configurator.

---

## Firmware Installation

1. **Enter Bootloader Mode & Flash CircuitPython:**
   - Plug the XIAO RP2040 into your PC.
   - Hold the **B** (Boot) button on the board, press and release the **R** (Reset) button, then release **B**. A USB drive named **`RPI-RP2`** will appear.
   - Drag `adafruit-circuitpython-seeeduino_xiao_rp2040-en_GB-10.3.2.uf2` (from `productionv1/`) onto the **`RPI-RP2`** drive.
   - The board will restart and reconnect as **`CIRCUITPY`**. Once it reconnects, the drive will look like this:

   ![Initial setup](https://i.imgur.com/7oWRYJy.png)

2. **Install the Required Libraries:**
   - Open the **`CIRCUITPY`** drive and open its **`lib`** folder (create a lowercase `lib` folder if it isn't there).
   - Copy **`adafruit_display_text`**, **`adafruit_hid`**, **`kmk`**, and **`adafruit_displayio_ssd1306.mpy`** from `firmware/lib/` into **`CIRCUITPY/lib/`**.

3. **Upload the Firmware & Default Config:**
   - Copy **`code.py`** and **`config.json`** from the `firmware/` folder into the root of **`CIRCUITPY`** (replacing the existing `code.py`).
   - The macropad will reload automatically within one second and default to **WASD + Volume/Mute**.

---

## Customizing Keys & OLED Graphics

You can remap keys, add layers, or upload a custom 32×32 monochrome OLED icon without editing Python code:

1. Open the **[NULL-macropad Web Configurator](https://marshyboy1.github.io/NULL-macropad/)** in Chrome or Edge.
2. Click **Connect Drive** and select your **`CIRCUITPY`** folder (or click **Export** to download `config.json` and `logo.bmp` manually).
3. Customize your layers, encoder rotation, and OLED layout, then click **Save to Drive**. The pad updates immediately.
