# AIS-01 — Autonomous Inventory Scanner

![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%203B%2B-C51A4A?style=flat-square&logo=raspberrypi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Live%20Dashboard-000000?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite3-003B57?style=flat-square&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981?style=flat-square)

**AIS-01** is a low-cost autonomous wheeled mobile robot built on a **Raspberry Pi 3 Model B+** designed to automate routine inventory audits in retail stores, stockrooms, and warehouses. It combines dual-modal scanning (**OpenCV + `pyzbar` optical Barcode/QR recognition** and **MFRC522 SPI RFID tag reading**) with a timed **"Step-and-Scan"** patrol rhythm, local **SQLite3** logging, and a real-time **Flask** web dashboard with an MJPEG camera feed.

![AIS-01 Prototype](assets/prototype.jpg)

---

## Key Features

* **Dual-Modal Identification:** Simultaneously captures optical 1D barcodes / 2D QR codes via the Pi Camera Module (`OpenCV` + `pyzbar`) and proximity RFID tags via an `MFRC522` reader over SPI.
* **Step-and-Scan Patrol Logic:** Alternates between a **1.2-second drive pulse** and a **0.8-second stationary scan pause** to eliminate camera motion blur and stabilize RFID polling.
* **Duplicate Filtering:** Enforces a 5-second per-code software debounce window before committing records to SQLite3.
* **Real-Time Web Dashboard:** Streams live annotated MJPEG video (with bounding boxes drawn around decoded barcodes), provides remote `Start Patrol` / `Stop Bot` controls, and updates the live scan log every 2 seconds over local Wi-Fi.
* **Regulated Dual-Rail Power:** Splits a `7.4V` Li-Ion (2x 18650) battery pack between raw motor power for the L298N driver and a regulated `5.0V` rail via an LM2596 buck converter for the Raspberry Pi.

---

## System Architecture & Methodology

### Block Diagram
![System Architecture](assets/architecture_diagram.png)

### Patrol Flowchart
![Step-and-Scan Flowchart](assets/flowchart.png)

---

## Hardware Bill of Materials (BOM)

| Component | Role |
| :--- | :--- |
| **Raspberry Pi 3 Model B+** | Central compute unit running Raspberry Pi OS, vision pipeline, SQLite, and Flask |
| **Pi Camera Module (CSI)** | Captures live shelf imagery for optical barcode and QR code decoding |
| **MFRC522 RFID Reader** | Reads 13.56 MHz RFID tags over the hardware SPI bus |
| **L298N Dual H-Bridge Driver** | Controls speed (PWM) and direction of the two DC drive motors |
| **2WD Acrylic Chassis + 2x BO Motors** | Differential-drive mobile base |
| **7.4V Li-Ion Battery Pack (2x 18650)** | Main onboard power source |
| **LM2596 DC-DC Buck Converter** | Steps down 7.4V battery voltage to a stable 5.0V for the Raspberry Pi |
| **Mini Breadboard & Jumper Wires** | Power distribution rails and GPIO interconnections |

---

## Wiring & GPIO Pinout

### L298N Motor Driver → Raspberry Pi 3B+
| L298N Pin | Raspberry Pi BCM GPIO | Physical Pin | Function |
| :--- | :--- | :--- | :--- |
| `IN1` | `GPIO 17` | Pin 11 | Left Motor Forward |
| `IN2` | `GPIO 27` | Pin 13 | Left Motor Backward |
| `IN3` | `GPIO 22` | Pin 15 | Right Motor Forward |
| `IN4` | `GPIO 23` | Pin 16 | Right Motor Backward |
| `12V / VCC` | — | — | Direct `7.4V` from Li-Ion Pack |
| `GND` | `GND` | Pin 6 / Pin 9 | Common Ground (Battery + Pi + LM2596) |

### MFRC522 RFID Reader → Raspberry Pi 3B+ (SPI)
| MFRC522 Pin | Raspberry Pi BCM GPIO | Physical Pin |
| :--- | :--- | :--- |
| `SDA (CS)` | `GPIO 8 (CE0)` | Pin 24 |
| `SCK` | `GPIO 11 (SCLK)` | Pin 23 |
| `MOSI` | `GPIO 10 (MOSI)` | Pin 19 |
| `MISO` | `GPIO 9 (MISO)` | Pin 21 |
| `RST` | `GPIO 25` | Pin 22 |
| `3.3V` | `3.3V` | Pin 1 |
| `GND` | `GND` | Pin 6 |

> **Note:** Connect the Pi Camera Module directly to the Raspberry Pi CSI ribbon port and ensure both **Camera** and **SPI** interfaces are enabled via `sudo raspi-config`.

---

## Installation & Setup

### 1. Enable Hardware Interfaces
```bash
sudo raspi-config
```
Navigate to **Interface Options** and enable both **Legacy Camera** (or CSI camera interface) and **SPI**, then reboot.

### 2. Install System Dependencies
Installing `libzbar0` and `libatlas-base-dev` prevents `libcblas.so.3` and shared-library import errors on Raspberry Pi OS:
```bash
sudo apt update
sudo apt install -y python3-pip sqlite3 libzbar0 libatlas-base-dev
```

### 3. Clone Repository & Install Python Packages
```bash
git clone [https://github.com/kurocancer/AIS-01.git](https://github.com/kurocancer/AIS-01.git)
cd AIS-01
pip3 install -r requirements.txt
```

### 4. Run the Robot
```bash
python3 scanner_bot.py
```

### 5. Open the Live Dashboard
Find your Raspberry Pi's local IP address (`hostname -I`) and open a browser on any phone or laptop connected to the same Wi-Fi network:
```text
http://<RASPBERRY_PI_IP>:5000
```

---

## Database Schema

`scanner_bot.py` automatically creates `inventory.db` on startup using the schema defined in [`schema.sql`](schema.sql):

```sql
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL,
    scan_type TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

To inspect logged records manually from the Raspberry Pi terminal:
```bash
sqlite3 inventory.db
.headers on
.mode column
SELECT * FROM scans;
```

---

## Performance & Test Results

### Baseline Comparison
| Method | Scan Success Rate (Accuracy) | Average Time per Item |
| :--- | :--- | :--- |
| **Manual Baseline** | 88.5% | 4.2 seconds |
| **Proposed Robot (AIS-01)** | **96.8%** | **0.8 seconds** |

### Subsystem Validation
| Test | Procedure | Result |
| :--- | :--- | :--- |
| **Timed Step-and-Scan Navigation** | Execute automated drive-and-pause loop on flat aisle flooring | 20/20 successful patrol cycles; 1.2s drive / 0.8s pause timing with zero hardware faults |
| **Barcode / QR Scanning** | Scan labelled items at controlled distances and indoor lighting | 48/50 decodes (**96%**) at 10–25 cm; 0.4s avg decode time; 0 false reads |
| **RFID Reading** | Present compatible tags across positions and orientations | 50/50 reads (**100%**) within 0–5 cm range; 0 missed reads |
| **Database Integrity** | Compare logged SQLite records against physical stock list | 100% match; 0 malformed rows; 5s debounce prevented 14 duplicate entries |
| **Flask Dashboard** | Open live interface over local Wi-Fi | Loaded in < 1.5s; 15–20 FPS MJPEG stream; < 200 ms command latency |
| **Battery Endurance** | Continuous motor actuation + live vision processing | 2.5 hours runtime; stable 5.0V output via LM2596 buck converter |

![Scan Accuracy vs Distance](assets/performance_graph.png)

---

## Repository Structure

```text
AIS-01/
├── assets/
│   ├── prototype.jpg
│   ├── architecture_diagram.png
│   ├── flowchart.png
│   └── performance_graph.png
├── scanner_bot.py
├── schema.sql
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## Team

* **Johane E Kuro** ([@kurocancer](https://github.com/kurocancer))
* **Devisaran**
* **Akshit Jaswal**
* **Abhishek**
* **Sania**
* **Nora**

---

## License

This project is licensed under the [MIT License](LICENSE).
