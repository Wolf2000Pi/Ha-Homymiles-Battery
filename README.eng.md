<p align="center">
  <img src="docs/hoymiles-logo.svg" alt="Hoymiles" height="58">
</p>

# Hoymiles Micro Energy Storage (MQTT) for Home Assistant

[🇩🇪 Deutsch](README.md) | 🇩🇪 Deutsch 🇬🇧 English

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Wolf2000Pi&repository=Ha-Homymiles-Battery&category=integration)

[![GitHub Release](https://img.shields.io/github/v/release/Wolf2000Pi/Ha-Homymiles-Battery)](https://github.com/Wolf2000Pi/Ha-Homymiles-Battery/releases)
[![GitHub Pre-Release](https://img.shields.io/github/v/release/Wolf2000Pi/Ha-Homymiles-Battery?include_prereleases&label=pre-release)](https://github.com/Wolf2000Pi/Ha-Homymiles-Battery/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Downloads](https://img.shields.io/github/downloads/Wolf2000Pi/Ha-Homymiles-Battery/total)](https://github.com/Wolf2000Pi/Ha-Homymiles-Battery/releases)

Custom integration for Hoymiles Micro Energy Storage devices (HiBattery, MS-A2) via MQTT, based on the *Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5*.

## Features

- Sensors: PV power, grid and off-grid port power, battery charge and discharge power (split from the signed value), battery SOC, battery temperature and voltage, WiFi signal, system aggregates and daily energy values
- Device model and firmware version are read from the device's config message
- Power on/off switch
- Grid backup switch (master only): charges the battery from the grid to 100 % via a TOU schedule. Charge power is 1000 W per battery unit, capped at 2000 W because the device rejects higher values
- EMS mode select (`general`, `mqtt_ctrl`, `tou_plan`), master only
- Power control (-1000 to 1000 W, re-sent every 30 s), master only
- Output power limit (100 to 2000 W, or the range published by the device), master only
- Per-phase output power (phase A/B/C), master only, only if *Multi-phase master* is enabled during setup
- Reboot button

Full TOU (time-of-use) schedule editing is not supported. The grid backup switch is the only TOU function and uses one fixed schedule.

### Grid backup switch

- **On:** sets the EMS mode to `tou_plan`, sends a daily schedule (force charge, 00:00 to 24:00, target SOC 100 %) and a weekly schedule that applies it to all seven days. Each step waits for the device's acknowledgment. If a step fails or times out, the switch stays off and the error is shown in the attribute `last_error`.
- **Charge power:**
  - Single-phase or battery-only master: 1000 W.
  - Multi-phase master (option *Multi-phase master* enabled): 1000 W per phase, capped at 2000 W in total. With two batteries this gives 2 × 1000 W = 2000 W.
  - The device rejects a charge power above 2000 W (ack status 7: `pc value ... out of range [100, 2000]`), so 3000 W is not possible.
- **Off:** sets the EMS mode back to `general`.
- The power control (`mqtt_ctrl`) has no effect while grid backup is on.
- The protocol does not say what the device does once the battery reaches 100 %. Test this on your device before relying on it as backup.

## Requirements

- Home Assistant 2024.1 or newer
- The **MQTT** integration set up and connected to the same broker as the devices

## Installation

### Via HACS

1. In HACS, open **Integrations**, then the menu (⋮) and **Custom repositories**.
2. Add this repository URL with category **Integration**.
3. Search for *Hoymiles Micro Energy Storage (MQTT)* and install it.
4. Restart Home Assistant.

### Manual

1. Copy `custom_components/hoymiles_mqtt` into your Home Assistant `config/custom_components/` folder.
2. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & services → Add integration**.
2. Search for *Hoymiles Micro Energy Storage*.
3. Enter the device IDs:
   - **Master ID**, e.g. `MSA-012345678910`
   - **Slave ID** (optional), e.g. `MSA-012345678911`
   - **Multi-phase master**: enable only for a three-phase master. Single-phase and battery-only installations leave it off. The min/max limits for the per-phase output power come from the device. If you changed the minimum output power in the S-Miles app, check the value there.

The device ID is the serial number as it appears in the MQTT topics (`homeassistant/sensor/<dev_id>/...`).

## Notes

- Power control only has an effect when the EMS mode is set to `mqtt_ctrl`.
- The device does not report switch and setpoint values back, so these entities show as *assumed state*.
- The slave unit only provides sensors and the power switch. System-level values are reported by the master only.
- Battery charge and discharge use the sign of the device's battery power. Charging is shown as a positive value in *Battery charging power*. If your device reports the opposite sign, the two sensors are swapped in `sensor.py` (`split_sign`).
- Missing values for numeric sensors show 0 once the device has published a channel. Before the first message, they show as unknown.

## Screenshots

![Device overview](docs/Hoy1-1.PNG)
![Device overview](docs/Hoy2.PNG)
![Device overview](docs/Hoy3.PNG)

## Credits

Protocol: Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5.
