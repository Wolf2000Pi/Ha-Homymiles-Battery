<p align="center">
  <img src="docs/hoymiles-logo.svg" alt="Hoymiles" height="58">
</p>

# Hoymiles Micro Energy Storage (MQTT) for Home Assistant

[English](README.md) | [Deutsch](README.de.md)

Custom integration for Hoymiles Micro Energy Storage devices (HiBattery, MS-A2) via MQTT, based on the *Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5*.

## Features

- Sensors: PV power, grid and off-grid port power, battery power and SOC, battery temperature and voltage, WiFi signal, system aggregates and daily energy values
- Power on/off switch
- EMS mode select (`general`, `mqtt_ctrl`, `tou_plan`), master only
- Power control (-1000 to 1000 W, re-sent every 30 s), master only
- Output power limit (100 to 2000 W), master only
- Reboot button

TOU (time-of-use) schedules are not supported.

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

The device ID is the serial number as it appears in the MQTT topics (`homeassistant/sensor/<dev_id>/...`).

## Notes

- Power control only has an effect when the EMS mode is set to `mqtt_ctrl`.
- The device does not report switch and setpoint values back, so these entities show as *assumed state*.
- The slave unit only provides sensors and the power switch. System-level values are reported by the master only.

## Screenshots

Put images in a `docs/` folder and reference them like this:

```markdown
![Device overview](docs/screenshot-device.png)
```

## Credits

Protocol: Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5.
