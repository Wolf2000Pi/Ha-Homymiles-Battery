<p align="center">
  <img src="docs/hoymiles-logo.svg" alt="Hoymiles" height="58">
</p>

# Hoymiles Micro Energy Storage (MQTT) für Home Assistant

[🇬🇧 English](README.md) | 🇩🇪 Deutsch

Custom Integration für Hoymiles Micro Energy Storage Geräte (HiBattery, MS-A2) über MQTT, basierend auf dem *Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5*.

## Funktionen

- Sensoren: PV-Leistung, Leistung an Grid- und Off-grid-Port, Batterieleistung und SOC, Batterietemperatur und -spannung, WLAN-Signal, Systemwerte und Tagesenergien
- Ein-/Ausschalter für das Gerät
- EMS-Modus-Auswahl (`general`, `mqtt_ctrl`, `tou_plan`) - nur Master
- Leistungsregelung (-1000 bis 1000 W, wird alle 30 s erneut gesendet) - nur Master
- Ausgangsleistungsbegrenzung (100 bis 2000 W) - nur Master
- Neustart-Button

TOU-Zeitpläne (Time-of-Use) werden nicht unterstützt.

## Voraussetzungen

- Home Assistant 2024.1 oder neuer
- Die Integration **MQTT** ist eingerichtet und mit demselben Broker verbunden wie die Geräte

## Installation

### Über HACS

1. In HACS **Integrationen** öffnen → Menü (⋮) → **Benutzerdefinierte Repositories**.
2. Die URL dieses Repositorys eintragen, Kategorie **Integration**.
3. Nach *Hoymiles Micro Energy Storage (MQTT)* suchen und installieren.
4. Home Assistant neu starten.

### Manuell

1. Den Ordner `custom_components/hoymiles_mqtt` in `config/custom_components/` deines Home Assistant kopieren.
2. Home Assistant neu starten.

## Einrichtung

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen** öffnen.
2. Nach *Hoymiles Micro Energy Storage* suchen.
3. Die Geräte-IDs eingeben:
   - **Master-ID**, z. B. `MSA-012345678910`
   - **Slave-ID** (optional), z. B. `MSA-012345678911`

Die Geräte-ID ist die Seriennummer, wie sie in den MQTT-Topics steht (`homeassistant/sensor/<dev_id>/...`).

## Hinweise

- Die Leistungsregelung wirkt nur, wenn der EMS-Modus auf `mqtt_ctrl` steht.
- Das Gerät meldet Schalter- und Sollwert-Einstellungen nicht zurück, deshalb sind diese Entitäten als *angenommener Zustand* markiert.
- Das Slave-Gerät liefert nur Sensoren und den Ein-/Ausschalter.

## Screenshots

<!-- Bilder in den Ordner docs/ legen und so einbinden: -->
<!-- ![Geräteübersicht](docs/screenshot-geraet.png) -->

## Quellen

Protokoll: Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5.
