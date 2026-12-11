<p align="center">
  <img src="docs/hoymiles-logo.svg" alt="Hoymiles" height="58">
</p>

# Hoymiles Micro Energy Storage (MQTT) für Home Assistant

[English](README.eng.md) | [Deutsch](README.md)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Wolf2000Pi&repository=Ha-Homymiles-Battery&category=integration)

[![GitHub Release](https://img.shields.io/github/v/release/Wolf2000Pi/Ha-Homymiles-Battery)](https://github.com/Wolf2000Pi/Ha-Homymiles-Battery/releases)
[![GitHub Pre-Release](https://img.shields.io/github/v/release/Wolf2000Pi/Ha-Homymiles-Battery?include_prereleases&label=pre-release)](https://github.com/Wolf2000Pi/Ha-Homymiles-Battery/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Downloads](https://img.shields.io/github/downloads/Wolf2000Pi/Ha-Homymiles-Battery/total)](https://github.com/Wolf2000Pi/Ha-Homymiles-Battery/releases)

Custom Integration für Hoymiles Micro Energy Storage Geräte (HiBattery, MS-A2) über MQTT, basierend auf dem *Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5*.

## Funktionen

- Sensoren: PV-Leistung, Leistung an Grid- und Off-grid-Port, Batterie-Lade- und Entladeleistung (aus dem Vorzeichen des Batteriewerts), Batterie-SOC, Batterietemperatur und -spannung, WLAN-Signal, Systemwerte und Tagesenergien
- Gerätemodell und Firmware-Version werden aus der Konfigurationsnachricht des Geräts übernommen
- Ein-/Ausschalter für das Gerät
- Netz-Backup-Schalter (nur Master): lädt den Akku vom Netz auf 100 % über einen Zeitplan. Ladeleistung 1000 W pro Batterie-Einheit, begrenzt auf 2000 W, weil das Gerät höhere Werte ablehnt
- EMS-Modus-Auswahl (`general`, `mqtt_ctrl`, `tou_plan`) - nur Master
- Leistungsregelung (-1000 bis 1000 W, wird alle 30 s erneut gesendet) - nur Master
- Ausgangsleistungsbegrenzung (100 bis 2000 W bzw. der vom Gerät gemeldete Bereich) - nur Master
- Ausgangsleistung pro Phase (Phase A/B/C) - nur Master und nur, wenn bei der Einrichtung *Mehrphasiger Master* aktiviert ist
- Neustart-Button

Die freie Bearbeitung von TOU-Zeitplänen (Time-of-Use) wird nicht unterstützt. Der Netz-Backup-Schalter ist die einzige TOU-Funktion und nutzt einen festen Zeitplan.

### Netz-Backup-Schalter

- **Ein:** setzt den EMS-Modus auf `tou_plan`, sendet einen Tagesplan (Zwangsladen, 00:00 bis 24:00, Ziel-SOC 100 %) und einen Wochenplan, der ihn auf alle sieben Tage anwendet. Jeder Schritt wartet auf die Bestätigung des Geräts. Schlägt ein Schritt fehl oder läuft die Zeit ab, bleibt der Schalter aus, und der Fehler steht im Attribut `last_error`.
- **Ladeleistung:**
  - Einphasiger oder Batterie-Master: 1000 W.
  - Mehrphasiger Master (Option *Mehrphasiger Master* aktiviert): 1000 W pro Phase, insgesamt begrenzt auf 2000 W. Bei zwei Batterien ergibt das 2 × 1000 W = 2000 W.
  - Das Gerät lehnt eine Ladeleistung über 2000 W ab (Ack-Status 7: `pc value ... out of range [100, 2000]`), 3000 W sind also nicht möglich.
- **Aus:** setzt den EMS-Modus zurück auf `general`.
- Die Leistungsregelung (`mqtt_ctrl`) wirkt nicht, solange Netz-Backup aktiv ist.
- Das Protokoll sagt nicht, was das Gerät macht, wenn der Akku 100 % erreicht. Teste das an deinem Gerät, bevor du dich darauf verlässt.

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
   - **Mehrphasiger Master**: nur bei einem dreiphasigen Master aktivieren. Einphasige Anlagen und Anlagen mit nur einer Batterie lassen die Option aus. Die Grenzen (Min/Max) der Phasen-Ausgangsleistung übernimmt die Integration vom Gerät. Wenn du die minimale Ausgangsleistung in der S-Miles App geändert hast, prüfe den Wert dort.

Die Geräte-ID ist die Seriennummer, wie sie in den MQTT-Topics steht (`homeassistant/sensor/<dev_id>/...`).

## Hinweise

- Die Leistungsregelung wirkt nur, wenn der EMS-Modus auf `mqtt_ctrl` steht.
- Das Gerät meldet Schalter- und Sollwert-Einstellungen nicht zurück, deshalb sind diese Entitäten als *angenommener Zustand* markiert.
- Das Slave-Gerät liefert nur Sensoren und den Ein-/Ausschalter.
- Lade- und Entladeleistung ergeben sich aus dem Vorzeichen der Batterieleistung. Laden wird als positiver Wert in *Batterie-Ladeleistung* angezeigt. Meldet dein Gerät das umgekehrte Vorzeichen, tausche die beiden Sensoren in `sensor.py` (`split_sign`).
- Fehlende Werte zeigen numerische Sensoren als 0, sobald das Gerät einen Kanal gesendet hat. Vor der ersten Nachricht sind sie unbekannt.

## Screenshots

![Device overview](docs/Hoy1-1.PNG)
![Device overview](docs/Hoy2.PNG)
![Device overview](docs/Hoy3.PNG)

## Quellen

Protokoll: Hoymiles Micro Energy Storage MQTT Protocol Development Guide V0.5.
