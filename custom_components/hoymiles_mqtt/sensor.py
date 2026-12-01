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
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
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
    # "positive" keeps only values > 0, "negative" keeps only values < 0 (as absolute value).
    # None shows the raw signed value.
    split_sign: str | None = None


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
    HoymilesSensorDescription(key="pv_p", translation_key="pv_p", **_POWER),
    HoymilesSensorDescription(key="grid_on_p", translation_key="grid_on_p", **_POWER),
    HoymilesSensorDescription(key="grid_off_p", translation_key="grid_off_p", **_POWER),
    HoymilesSensorDescription(key="bat_p", translation_key="bat_p", **_POWER),
    HoymilesSensorDescription(
        key="bat_p", translation_key="bat_charge_p", split_sign="positive", **_POWER
    ),
    HoymilesSensorDescription(
        key="bat_p", translation_key="bat_discharge_p", split_sign="negative", **_POWER
    ),
    HoymilesSensorDescription(key="soc", translation_key="soc", **_SOC),
    HoymilesSensorDescription(key="bat_sts", translation_key="bat_sts"),
    HoymilesSensorDescription(key="sys_soc", translation_key="sys_soc", **_SOC),
    HoymilesSensorDescription(key="sys_pv_p", translation_key="sys_pv_p", **_POWER),
    HoymilesSensorDescription(key="sys_pv2_p", translation_key="sys_pv2_p", **_POWER),
    HoymilesSensorDescription(key="sys_bat_p", translation_key="sys_bat_p", **_POWER),
    HoymilesSensorDescription(
        key="sys_bat_p",
        translation_key="sys_bat_charge_p",
        split_sign="positive",
        **_POWER,
    ),
    HoymilesSensorDescription(
        key="sys_bat_p",
        translation_key="sys_bat_discharge_p",
        split_sign="negative",
        **_POWER,
    ),
    HoymilesSensorDescription(key="sys_grid_p", translation_key="sys_grid_p", **_POWER),
    HoymilesSensorDescription(key="sys_load_p", translation_key="sys_load_p", **_POWER),
    HoymilesSensorDescription(key="sys_plug_p", translation_key="sys_plug_p", **_POWER),
    HoymilesSensorDescription(key="sys_sp_p", translation_key="sys_sp_p", **_POWER),
    HoymilesSensorDescription(key="sys_eps_p", translation_key="sys_eps_p", **_POWER),
    # Device detailed data (device/state, every 5 min)
    HoymilesSensorDescription(
        key="bat_temp",
        translation_key="bat_temp",
        channel="device",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    HoymilesSensorDescription(
        key="bat_v",
        translation_key="bat_v",
        channel="device",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    HoymilesSensorDescription(
        key="rssi",
        translation_key="rssi",
        channel="device",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Aggregated daily energy (system/state, master only)
    HoymilesSensorDescription(key="pv_e", translation_key="pv_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="pv2_e", translation_key="pv2_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="chg_e", translation_key="chg_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="dchg_e", translation_key="dchg_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="plug_in_e", translation_key="plug_in_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="plug_out_e", translation_key="plug_out_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="eps_in_e", translation_key="eps_in_e", **_ENERGY_DAY),
    HoymilesSensorDescription(key="eps_out_e", translation_key="eps_out_e", **_ENERGY_DAY),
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
        # Use the translation key (unique per entity) so derived sensors that share
        # a data key (e.g. bat_charge_p and bat_p) do not collide.
        self._attr_unique_id = (
            f"{dev_id}_{description.channel}_{description.translation_key or description.key}"
        )

    @callback
    def _handle_update(self) -> None:
        """Read the value from the latest payload."""
        description = self.entity_description
        channel = self._channel_data()

        # Nothing received yet on this channel: unknown.
        if not channel:
            self._attr_native_value = None
            self.async_write_ha_state()
            return

        raw: Any = channel.get(description.key)

        if raw is None:
            # Channel has data, but this key is missing: numeric sensors show 0,
            # text sensors show unknown.
            value: Any = None if description.native_unit_of_measurement is None else 0
        elif isinstance(raw, bool):
            value = int(raw)
        elif isinstance(raw, (int, float)):
            number = raw * description.scale
            if description.split_sign == "positive":
                number = max(number, 0)
            elif description.split_sign == "negative":
                number = max(-number, 0)
            value = round(number, 4)
        else:
            value = str(raw)

        self._attr_native_value = value
        self.async_write_ha_state()
