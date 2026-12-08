# 🤖 AIS-01 — Autonomous Inventory Scanner

**Low-Cost Autonomous Mobile Robot for Dual-Modal Retail & Warehouse Audits**

![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%203B%2B-C51A4A?style=for-the-badge&logo=raspberrypi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Live%20Dashboard-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)

---

## 📖 Overview

Manual inventory audits in retail stores, stockrooms, and warehouses are slow, repetitive, and prone to human error. **AIS-01** is an autonomous, low-cost wheeled robot built on a **Raspberry Pi 3 Model B+** designed to automate routine shelf scanning.

By combining **optical 1D/2D Barcode & QR recognition** (`OpenCV` + `pyzbar`) with **13.56 MHz SPI RFID reading** (`MFRC522`), AIS-01 patrols aisles using a timed **"Step-and-Scan"** rhythm, logs deduplicated stock data locally into **SQLite3**, and streams a live annotated **MJPEG video feed** to a **Flask** web dashboard over Wi-Fi.

<div align="center">
  <img src="assets/prototype.jpeg" alt="AIS-01 Prototype" width="75%" />
</div>

---

## ⚡ Key Highlights

| Metric | AIS-01 Performance |
| :--- | :--- |
| **Overall Scan Accuracy** | **96.8%** *(vs. 88.5% manual baseline)* |
| **Average Scan Speed** | **0.8s / item** *(5.25x faster than manual)* |
| **Patrol Rhythm** | **1.2s Drive** → **0.8s Stationary Scan** |
| **Live Stream & Control** | **15–20 FPS MJPEG** · **< 200 ms** command latency |
| **Battery Endurance** | **2.5 hours** continuous operation (7.4V Li-Ion) |

### Core Capabilities
- **🔍 Dual-Modal Identification:** Simultaneously decodes optical 1D barcodes / 2D QR codes via the CSI Pi Camera (`OpenCV` + `pyzbar`) and proximity RFID tags via the `MFRC522` SPI module.
- **⏱️ Step-and-Scan Patrol Logic:** Alternates between a **1.2-second drive pulse** and a **0.8-second stationary scan pause**, eliminating camera motion blur and stabilizing RFID polling.
- **🛡️ Duplicate Filtering:** Enforces a **5-second per-code software debounce window** before committing records to SQLite3, preventing redundant database entries.
- **🌐 Real-Time Web Dashboard:** Streams live annotated MJPEG video (with bounding boxes around decoded barcodes), provides remote `Start Patrol` / `Stop Bot` controls, and refreshes the scan log every 2 seconds over local Wi-Fi.
- **🔋 Regulated Dual-Rail Power:** Splits a `7.4V` Li-Ion (2× 18650) battery pack between raw motor power for the L298N driver and a regulated `5.0V` rail via an LM2596 buck converter for the Raspberry Pi.

---

## 🧠 System Architecture & Methodology

### 1. Dual-Modal Data & Power Pipeline
```mermaid
flowchart LR
    subgraph Power["Dual-Rail Power (7.4V Li-Ion)"]
        BAT[2x 18650 Pack 7.4V] -->|Raw 7.4V| L298N[L298N Motor Driver]
        BAT -->|LM2596 Buck 5.0V| RPI[Raspberry Pi 3B+]
    end

    subgraph Sensors["Dual-Modal Inputs"]
        CAM[Pi Camera CSI] -->|OpenCV + pyzbar| RPI
        RFID[MFRC522 SPI] -->|13.56 MHz Tags| RPI
    end

    RPI -->|PWM & Direction| L298N
    RPI -->|5s Debounce Filter| DB[(SQLite3 inventory.db)]
    RPI -->|MJPEG + REST API| WEB[Flask Web Dashboard]
```

### 2. Step-and-Scan Patrol Loop
```mermaid
flowchart TD
    A[Start Patrol via Flask UI] --> B[Drive Forward: 1.2s Pulse]
    B --> C[Halt Motors: 0.8s Stationary Pause]
    C --> D[Capture Pi Camera Frame + Poll MFRC522 RFID]
    D --> E{Code / Tag Detected?}
    E -->|No| F{Stop Command Received?}
    E -->|Yes| G{Seen in Last 5s?}
    G -->|Yes: Duplicate| F
    G -->|No: Unique| H[Log to SQLite3 & Draw Bounding Box]
    H --> F
    F -->|No| B
    F -->|Yes| I[Stop Motors & Standby]
```

### Visual Diagrams
| System Block Diagram | Step-and-Scan Flowchart |
| :---: | :---: |
| ![System Architecture](assets/architecture_diagram.png) | ![Step-and-Scan Flowchart](assets/flowchart.png) |

---

## 🛠️ Hardware Bill of Materials (BOM)

| Component | Role in AIS-01 |
| :--- | :--- |
| **Raspberry Pi 3 Model B+** | Central compute unit running Raspberry Pi OS, vision pipeline, SQLite3, and Flask |
| **Pi Camera Module (CSI)** | Captures live shelf imagery for optical barcode and QR code decoding |
| **MFRC522 RFID Reader** | Reads 13.56 MHz RFID tags over the hardware SPI bus |
| **L298N Dual H-Bridge Driver** | Controls speed (PWM) and direction of the two DC drive motors |
| **2WD Acrylic Chassis + 2× BO Motors** | Differential-drive mobile base |
| **7.4V Li-Ion Battery Pack (2× 18650)** | Main onboard power source |
| **LM2596 DC-DC Buck Converter** | Steps down 7.4V battery voltage to a stable 5.0V for the Raspberry Pi |
| **Mini Breadboard & Jumper Wires** | Power distribution rails and GPIO interconnections |

---

## 🔌 Wiring & GPIO Pinout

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

> **Hardware Note:** Connect the Pi Camera Module directly to the Raspberry Pi CSI ribbon port and ensure both **Camera** and **SPI** interfaces are enabled via `sudo raspi-config`.

---

## 🚀 Installation & Setup

### 1. Enable Hardware Interfaces
```bash
sudo raspi-config
```
Navigate to **Interface Options**, enable both **Legacy Camera** (or CSI camera interface) and **SPI**, then reboot.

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

## 🗄️ Database Schema

`scanner_bot.py` automatically creates `inventory.db` on startup using [`schema.sql`](schema.sql):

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

## 📊 Performance & Test Results

### Baseline Comparison
| Method | Scan Success Rate (Accuracy) | Average Time per Item | Speedup |
| :--- | :--- | :--- | :--- |
| **Manual Baseline** | 88.5% | 4.2 seconds | 1.0× |
| **AIS-01 (Proposed Robot)** | **96.8%** | **0.8 seconds** | **5.25× faster** |

### Subsystem Validation
| Subsystem Test | Procedure | Measured Result |
| :--- | :--- | :--- |
| **Step-and-Scan Navigation** | Automated drive-and-pause loop on flat aisle flooring | **20/20** successful patrol cycles; 1.2s drive / 0.8s pause with zero faults |
| **Barcode / QR Scanning** | Scan labelled items at controlled distances & indoor lighting | **48/50** decodes (**96%**) at 10–25 cm; 0.4s avg decode time; 0 false reads |
| **RFID Reading** | Present compatible tags across positions & orientations | **50/50** reads (**100%**) within 0–5 cm range; 0 missed reads |
| **Database Integrity** | Compare logged SQLite records against physical stock list | **100%** match; 0 malformed rows; 5s debounce blocked 14 duplicates |
| **Flask Dashboard** | Open live interface over local Wi-Fi | Loaded in **< 1.5s**; **15–20 FPS** MJPEG stream; **< 200 ms** command latency |
| **Battery Endurance** | Continuous motor actuation + live vision processing | **2.5 hours** runtime; stable 5.0V output via LM2596 buck converter |

<div align="center">
  <img src="assets/performance_graph.png" alt="Scan Accuracy vs Distance" width="80%" />
</div>

---

## 📁 Repository Structure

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

## 📁 Repository Structure
<img width="2530" height="1382" alt="example" src="https://github.com/user-attachments/assets/e6aa4834-8a0e-4b34-9a91-34a2089ccc81" />

---

## 🗺️ Future Roadmap

- [ ] **Obstacle Avoidance:** Add ultrasonic (`HC-SR04`) or ToF sensors for dynamic aisle navigation.
- [ ] **CSV / ERP Export:** One-click inventory export from the Flask dashboard to CSV/Excel.
- [ ] **Multi-Shelf Elevation:** Motorized camera tilt/pan or vertical mast for scanning multi-tier racks.

---

## 👥 Team

- **Johane E Kuro** ([@kurocancer](https://github.com/kurocancer))
- **Devisaran** ([@saran729](https://github.com/saran729))
- **Akshit Jaswal**
- **Abhishek** ([@abhisheknaik09](https://github.com/Abhisheknaik09))
- **Sania** ([@m1dn1ght-ra1n](https://github.com/m1dn1ght-ra1n))
- **Nora**

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
