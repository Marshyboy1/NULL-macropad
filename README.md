## NULL-macropad
## The hackpad
![The-whole-project](https://i.imgur.com/EAyIyLz.png)

This project was quite fun to build.
## Description
The NULL (pad) is a 4key macropad that has a rotary encoder, an oled display and can be fully customized based on your preferences.

* Keyboard Maintainer: [Matias](https://github.com/Marshyboy1)
* Hardware Supported: *This macropad uses and supports the seeed studio xiao RP2040, MX-Style switches, EC11 Rotary encoders and a  0.91 inch OLED display*
* Hardware Availability: *Just search up the names of the supported hardware. You'll find them directly and what costs fit your budget best based on shipping costs*
  
## Disclaimer
At the time of build I realised I have forgotten to put tolerances in the case therefore the PCB might have a really tight fit or won't fit at all. You can use the case file and fix the tolerances for now, or wait till i am able to fix it.
## Schematic
![Schematic](https://i.imgur.com/KAyAQth.png)
## PCB Look
![PCB Look](https://i.imgur.com/AGgp225.png)
## PCB Design
![PCB Design](https://i.imgur.com/MZWd1Xc.png)
![PCB Design with silkscreen](https://i.imgur.com/HRaQOKm.png)

## Production folder
In the productionv1 folder you are going to find the base files to make this project. The case file, pcb gerber file and the .uf2 file.
## Firmware
This macropad uses KMK lib,CircuitPython lib and python written firmware.
I will leave the necessery files in the "Firmware setup" folder.

## Firmware setup
## Firmware Installation

1. **Enter Bootloader Mode & Flash CircuitPython:**
   * Plug the XIAO RP2040 into your PC.
   * Hold the **B** (Boot) button on the board, press and release the **R** (Reset) button, then release **B**. A USB drive named **`RPI-RP2`** will appear.
   * Drag `adafruit-circuitpython-seeeduino_xiao_rp2040-en_GB-10.3.2.uf2` onto the **`RPI-RP2`** drive.
   * The board will automatically restart and reconnect as a new drive named **`CIRCUITPY`**. Once it reconnects, the initial setup is complete and the drive will look like this:

   ![Initial setup](https://i.imgur.com/7oWRYJy.png)

2. **Install the Required Libraries:**
   * Open the **`CIRCUITPY`** drive and open its **`lib`** folder (create a lowercase `lib` folder if one isn't there).
   * Drag the **`adafruit_display_text`**, **`adafruit_hid`**, and **`kmk`** folders—along with **`adafruit_displayio_ssd1306.mpy`**—into **`CIRCUITPY/lib/`**.

3. **Upload the Macropad Firmware:**
   * Replace `code.py` in the root of the **`CIRCUITPY`** drive with the `code.py` from this repository's `firmware` folder.
   * The macropad will reload automatically within one second and is ready to use.


## BOM 
|--> 1x seeed studio rp2040

|--> 4x mx style switches-

|--> 1x EC11 Rotary Encoder

|--> 1x 0.91 inch oled display

|--> 4x M2x2mm Heatset inserts

|--> 1x Case (1x 3d printed part)

|--> 4x M3x16mm screws(depends on how big your case is. for ex. i am using 3Mx10mm screws)
