# Flash Sintering DAQ & Control Pipeline

Automated high-speed data acquisition (DAQ) and power supply sequencing architecture for laser-assisted flash sintering experiments using the LabJack T8 and Python LJM.

![Process Run](docs/sample_plot.png)

## Overview

This repository provides an automated data collection and event-triggered acquisition pipeline designed for real-time monitoring of rapid electrical breakdowns and current runaway in ceramic flash sintering.

### Key Features
* **High-Speed Multi-Channel Stream**: Streams synchronous differential analog inputs (`AIN0`–`AIN3`) for voltage and current channels.
* **Pre-Trigger Circular Buffer**: Maintains a continuous 2.0-second rolling history buffer to capture pre-breakdown baseline dynamics before microarc onset.
* **Adaptive Threshold Triggering**: Automatically detects voltage collapse and current surges to transition from rolling buffer to active experiment logging.
* **Hardware Interlock & Sequencing**: Controls high-voltage power supply states safely via LabJack flexible digital I/O (`FIO0`).
* **Post-Processing & Smoothing**: Isolates active sintering windows, applies rolling-average noise reduction, and outputs publication-grade dual-axis figures.

---

## Hardware Configuration

* **DAQ Device**: LabJack T8 (USB / Ethernet)
* **Channels**:
  * `AIN0`: IsoBlock High-Voltage Current Sensor
  * `AIN1`: IsoBlock High-Voltage Potential Divider
  * `AIN2`: EA High-Voltage DC Power Supply Monitor (Voltage)
  * `AIN3`: EA High-Voltage DC Power Supply Monitor (Current)
  * `FIO0`: Power Supply Inhibit / Trigger Interlock Line

---

## Directory Structure

```text
flash-sintering-daq/
├── config/
│   └── daq_config.json          # Hardware sample rates, ranges, and calibration offsets
├── data/
│   ├── raw/                     # Raw trial CSV outputs (gitignored)
│   ├── processed/               # Sliced/filtered datasets (gitignored)
│   └── sample_trial.csv         # Demonstration trial data
├── docs/
│   └── sample_plot.png          # Visual verification plot
├── scripts/
│   ├── run_diagnostics.py       # LJM communication check & raw register read
│   ├── daq_stream_trigger.py    # Main stream loop, trigger logic, and CSV logging
│   └── process_sintering_run.py # Sintering window isolation & smoothing pipeline
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

---

## Installation & Setup

1. **Install LJM Drivers**: Download and install the [LabJack LJM Driver](https://labjack.com/pages/support?doc=/software-driver/installer-downloads/ljm-software-installers/) for your operating system.
2. **Install Python Dependencies**:

```bash
pip install -r requirements.txt
```

---

## Usage

### 1. Hardware Diagnostics
Verify hardware communication, check active stream addresses, and print instantaneous pin readings:

```bash
python scripts/run_diagnostics.py
```

### 2. Live DAQ Stream & Acquisition
Arm the power supply interlock, wait for breakdown event, and log trial data:

```bash
python scripts/daq_stream_trigger.py
```

### 3. Data Processing & Visualization
Process a raw trial CSV (or test using the built-in sample data):

```bash
# Run on sample dataset
python scripts/process_sintering_run.py

# Run on a specific trial run
python scripts/process_sintering_run.py data/raw/Trial_01.csv
```

---

## License

Distributed under the MIT License. See `LICENSE` for details.
