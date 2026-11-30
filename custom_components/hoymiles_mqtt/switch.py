"""Switch platform: device power on/off."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MODEL_MASTER, MODEL_SLAVE
from .entity import HoymilesEntity, async_publish, configured_devices


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the power switches."""
    async_add_entities(
        [
            HoymilesPowerSwitch(entry.entry_id, dev_id, MODEL_MASTER if is_master else MODEL_SLAVE)
            for dev_id, is_master in configured_devices(entry)
        ]
    )


class HoymilesPowerSwitch(HoymilesEntity, SwitchEntity):
    """Power on/off control. The device does not publish its power state."""

    _attr_translation_key = "power"
    _attr_assumed_state = True

    def __init__(self, entry_id: str, dev_id: str, model: str) -> None:
        """Initialize the switch."""
        super().__init__(entry_id, dev_id, model)
        self._attr_unique_id = f"{dev_id}_power"
        self._attr_is_on: bool | None = None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the device on."""
        await async_publish(self.hass, f"homeassistant/switch/{self._dev_id}/set", "ON")
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the device off."""
        await async_publish(self.hass, f"homeassistant/switch/{self._dev_id}/set", "OFF")
        self._attr_is_on = False
        self.async_write_ha_state()
