"""Select platform: EMS operating mode (master only)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MODEL_MASTER
from .entity import HoymilesEntity, async_publish, configured_devices

EMS_MODES = ["general", "mqtt_ctrl", "tou_plan"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the EMS mode select. Only master/standalone units support it."""
    async_add_entities(
        [
            HoymilesEmsModeSelect(entry.entry_id, dev_id, MODEL_MASTER)
            for dev_id, is_master in configured_devices(entry)
            if is_master
        ]
    )


class HoymilesEmsModeSelect(HoymilesEntity, SelectEntity):
    """EMS mode. The current mode is read from the system/state channel."""

    _attr_translation_key = "ems_mode"
    _attr_options = EMS_MODES
    _channel = "system"

    def __init__(self, entry_id: str, dev_id: str, model: str) -> None:
        """Initialize the select."""
        super().__init__(entry_id, dev_id, model)
        self._attr_unique_id = f"{dev_id}_ems_mode"

    @callback
    def _handle_update(self) -> None:
        """Update the current option from the system channel."""
        mode = self._channel_data().get("ems_mode")
        self._attr_current_option = mode if mode in EMS_MODES else None
        self.async_write_ha_state()

    async def async_select_option(self, option: str) -> None:
        """Send the EMS mode command."""
        await async_publish(
            self.hass, f"homeassistant/select/{self._dev_id}/ems_mode/command", option
        )
