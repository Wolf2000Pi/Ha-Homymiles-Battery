"""Sensor platform for the Hoymiles Micro Energy Storage integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfElectricPotential,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MODEL_MASTER, MODEL_SLAVE
from .entity import HoymilesEntity, configured_devices


@dataclass(frozen=True, kw_only=True)
class HoymilesSensorDescription(SensorEntityDescription):
    """Describes a Hoymiles sensor."""

    channel: str = "quick"
    scale: float = 1.0
    master_only: bool = False


_POWER = {
    "device_class": SensorDeviceClass.POWER,
    "native_unit_of_measurement": UnitOfPower.WATT,
    "state_class": SensorStateClass.MEASUREMENT,
}
_SOC = {
    "device_class": SensorDeviceClass.BATTERY,
    "native_unit_of_measurement": PERCENTAGE,
    "state_class": SensorStateClass.MEASUREMENT,
}
_ENERGY_DAY = {
    "device_class": SensorDeviceClass.ENERGY,
    "native_unit_of_measurement": UnitOfEnergy.KILO_WATT_HOUR,
    "state_class": SensorStateClass.TOTAL,
    "scale": 0.001,  # protocol reports Wh
    "channel": "system",
    "master_only": True,
}

SENSORS: tuple[HoymilesSensorDescription, ...] = (
    # Second-granularity data (quick/state)
    HoymilesSensorDescription(key="pv_p", name="PV input power", **_POWER),
    HoymilesSensorDescription(key="grid_on_p", name="Grid port power", **_POWER),
    HoymilesSensorDescription(key="grid_off_p", name="Off-grid port power", **_POWER),
    HoymilesSensorDescription(key="bat_p", name="Battery power", **_POWER),
    HoymilesSensorDescription(key="soc", name="Battery SOC", **_SOC),
    HoymilesSensorDescription(key="bat_sts", name="Battery state"),
    HoymilesSensorDescription(key="sys_soc", name="System SOC", **_SOC),
    HoymilesSensorDescription(key="sys_pv_p", name="Off-grid PV power", **_POWER),
    HoymilesSensorDescription(key="sys_pv2_p", name="Grid-tied PV power", **_POWER),
    HoymilesSensorDescription(key="sys_bat_p", name="System battery power", **_POWER),
    HoymilesSensorDescription(key="sys_grid_p", name="System grid power", **_POWER),
    HoymilesSensorDescription(key="sys_load_p", name="System load power", **_POWER),
    HoymilesSensorDescription(key="sys_plug_p", name="AC outlet power", **_POWER),
    HoymilesSensorDescription(key="sys_sp_p", name="Smart socket power", **_POWER),
    HoymilesSensorDescription(key="sys_eps_p", name="EPS output power", **_POWER),
    # Device detailed data (device/state, every 5 min)
    HoymilesSensorDescription(
        key="bat_temp",
        name="Battery temperature",
        channel="device",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    HoymilesSensorDescription(
        key="bat_v",
        name="Battery voltage",
        channel="device",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        scale=1.0,
    ),
    HoymilesSensorDescription(
        key="rssi",
        name="WiFi signal",
        channel="device",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Aggregated daily energy (system/state, master only)
    HoymilesSensorDescription(key="pv_e", name="Off-grid PV energy today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="pv2_e", name="Grid-tied PV energy today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="chg_e", name="Battery charge today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="dchg_e", name="Battery discharge today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="plug_in_e", name="Outlet import today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="plug_out_e", name="Outlet export today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="eps_in_e", name="EPS input total today", **_ENERGY_DAY),
    HoymilesSensorDescription(key="eps_out_e", name="EPS output total today", **_ENERGY_DAY),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hoymiles sensors."""
    entities: list[HoymilesSensor] = []
    for dev_id, is_master in configured_devices(entry):
        model = MODEL_MASTER if is_master else MODEL_SLAVE
        for description in SENSORS:
            # Aggregated system values (sys_*, daily energy) come only from the master.
            system_value = description.master_only or description.key.startswith("sys_")
            if system_value and not is_master:
                continue
            entities.append(HoymilesSensor(entry.entry_id, dev_id, model, description))
    async_add_entities(entities)


class HoymilesSensor(HoymilesEntity, SensorEntity):
    """A sensor reading one value from a Hoymiles MQTT channel."""

    entity_description: HoymilesSensorDescription

    def __init__(
        self,
        entry_id: str,
        dev_id: str,
        model: str,
        description: HoymilesSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry_id, dev_id, model)
        self.entity_description = description
        self._channel = description.channel
        self._attr_unique_id = f"{dev_id}_{description.channel}_{description.key}"

    @callback
    def _handle_update(self) -> None:
        """Read the value from the latest payload."""
        description = self.entity_description
        raw: Any = self._channel_data().get(description.key)

        value: Any = None
        if isinstance(raw, bool):
            value = None
        elif isinstance(raw, (int, float)):
            value = round(raw * description.scale, 4)
        elif isinstance(raw, str):
            value = raw

        self._attr_native_value = value
        self.async_write_ha_state()
