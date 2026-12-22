# SurVibe

The Design uses Waveshare's ESP32-P4-WIFI6-Touch-LCD-4.3-C Display+Board and a 1500 mah battery. Waveshare's board comes with Wi-Fi 6 and Bluetooth built in making it ideal for my project which is SurVibe, a AI Agentic controller that can control your running agents and their tasks. The Custom part is mainly the casing, I learned that Apple's macbooks are "Unibody", aka it means it's one aluminum metal slab that is scraped of for a single piece of aluminum, which I also incorporated in my design, for best durability and aesthetics. The part I am most proud of the the device itself, this is the first time I have ever made anything like this- and I can't wait for it to be in my hands!

## Pictures

Front, with the "SurVibe" engraving and power key on the side:

![Front in FreeCAD](images/cad_front.png)

Back, with the camera hole:

![Back in FreeCAD](images/cad_back.png)

Inside, with the orange back off:

![Inside in FreeCAD](images/cad_inside.png)

## Wiring

No soldering. Everything plugs into the board.

![Wiring diagram](images/wiring.png)

## CAD files

| File | What it is |
|---|---|
| [SurVibe_v2_full_assembly.step](cad/SurVibe_v2_full_assembly.step) | Full assembly with the electronics: screen, Waveshare board, battery, speaker and camera, plus the frame, back, key, screws and tape |
| [SurVibe_v2.FCStd](cad/SurVibe_v2.FCStd) | Source CAD for FreeCAD. The main sizes are in the "Sizes" sheet |
| [survibe_v2.py](cad/survibe_v2.py) | The same design as CadQuery code |
| [frame.step](cad/print_and_cnc/frame.step), [back_sheet_orange.3mf](cad/print_and_cnc/back_sheet_orange.3mf), [power_key.stl](cad/print_and_cnc/power_key.stl) | Files to order the frame, back and power key |
| [Older versions](Model%20Revisions) | All 16 earlier designs |

## Parts

| # | Part | Qty | Price | Shipping | Total |
|---|---|---|---|---|---|
| 1 | [Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C (SKU 33875)](https://www.waveshare.com/esp32-p4-wifi6-touch-lcd-4.3.htm?sku=33875) | 1 | $43.99 | $8.00 | $51.99 |
| 2 | [EHAO 504050 LiPo battery, 3.7V 1500mAh, JST 1.25mm 2-pin plug](https://www.ebay.com/itm/115332067605) | 1 | $6.79 | $2.99 | $9.78 |
| 3 | [M2.5 x 5mm countersunk socket screws, A2 stainless, pack of 5](https://www.ebay.com/itm/295089735766) | 1 | $4.11 | $0.00 | $4.11 |
| 4 | [Double-sided phone repair tape, 2mm x 10m](https://www.ebay.com/itm/880093222203) | 1 | $5.99 | $0.00 | $5.99 |
| 5 | [CNC aluminum 6061 frame, bead blast + dark gray matte anodize](https://jlccnc.com/cnc-machining-quote) | 1 | $60.84 | $3.30 | $64.14 |
| 6 | [Orange back, JLC3DP Full Color Resin, no finish](https://jlc3dp.com/3d-printing-quote) | 1 | $7.02 | $3.12 | $10.14 |
| 7 | [Power key, JLC3DP Black Resin, no finish](https://jlc3dp.com/3d-printing-quote) | 1 | $1.05 | $0.00 | $1.05 |
| 8 | [JLCCNC $10 coupon](https://jlccnc.com/cnc-machining-quote) | 1 | -$10.00 | $0.00 | -$10.00 |
| | **Total including shipping, before tax** | | **$119.79** | **$17.41** | **$137.20** |
