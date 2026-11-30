"""Number platform: power regulation and output power limits (master only)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import Any

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .const import MODEL_MASTER
from .entity import HoymilesEntity, async_publish, configured_devices

# The device reverts to self-consumption if power_ctrl is not re-sent within 1 minute.
POWER_CTRL_REFRESH = timedelta(seconds=30)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the number entities. Only master/standalone units support them."""
    entities: list[HoymilesPowerNumber] = []
    for dev_id, is_master in configured_devices(entry):
        if not is_master:
            continue
        entities.append(
            HoymilesPowerNumber(
                entry.entry_id,
                dev_id,
                MODEL_MASTER,
                translation_key="power_control",
                unique_suffix="power_ctrl",
                min_value=-1000,
                max_value=1000,
                step=0.1,
                fmt=lambda v: f"{v:.1f}",
                refresh=True,
            )
        )
        entities.append(
            HoymilesPowerNumber(
                entry.entry_id,
                dev_id,
                MODEL_MASTER,
                translation_key="output_power_limit",
                unique_suffix="output_power",
                min_value=100,
                max_value=2000,
                step=1,
                fmt=lambda v: str(int(v)),
                refresh=False,
            )
        )
    async_add_entities(entities)


class HoymilesPowerNumber(HoymilesEntity, NumberEntity):
    """A writable power value sent to the device. The device publishes no readback."""

    _attr_device_class = NumberDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_mode = NumberMode.BOX
    _attr_assumed_state = True

    def __init__(
        self,
        entry_id: str,
        dev_id: str,
        model: str,
        *,
        translation_key: str,
        unique_suffix: str,
        min_value: float,
        max_value: float,
        step: float,
        fmt: Callable[[float], str],
        refresh: bool,
    ) -> None:
        """Initialize the number entity."""
        super().__init__(entry_id, dev_id, model)
        self._attr_translation_key = translation_key
        self._attr_unique_id = f"{dev_id}_{unique_suffix}"
        self._attr_native_min_value = min_value
        self._attr_native_max_value = max_value
        self._attr_native_step = step
        self._attr_native_value: float | None = None
        self._command_topic = f"homeassistant/number/{dev_id}/{unique_suffix}/set"
        self._fmt = fmt
        self._refresh = refresh

    async def async_added_to_hass(self) -> None:
        """Start periodic re-sending where the protocol requires it."""
        await super().async_added_to_hass()
        if self._refresh:
            self.async_on_remove(
                async_track_time_interval(
                    self.hass, self._async_refresh, POWER_CTRL_REFRESH
                )
            )

    async def async_set_native_value(self, value: float) -> None:
        """Send the new value to the device."""
        self._attr_native_value = value
        await self._async_publish()
        self.async_write_ha_state()

    async def _async_publish(self) -> None:
        if self._attr_native_value is None:
            return
        await async_publish(
            self.hass, self._command_topic, self._fmt(self._attr_native_value)
        )

    async def _async_refresh(self, _now: Any) -> None:
        """Re-send the current setpoint so the device does not revert."""
        await self._async_publish()
