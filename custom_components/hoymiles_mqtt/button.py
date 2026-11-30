"""Button platform: device reboot."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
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
    """Set up the reboot buttons."""
    async_add_entities(
        [
            HoymilesRebootButton(entry.entry_id, dev_id, MODEL_MASTER if is_master else MODEL_SLAVE)
            for dev_id, is_master in configured_devices(entry)
        ]
    )


class HoymilesRebootButton(HoymilesEntity, ButtonEntity):
    """Reboot the device."""

    _attr_translation_key = "reboot"
    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, entry_id: str, dev_id: str, model: str) -> None:
        """Initialize the button."""
        super().__init__(entry_id, dev_id, model)
        self._attr_unique_id = f"{dev_id}_reboot"

    async def async_press(self) -> None:
        """Send the reboot command."""
        await async_publish(
            self.hass, f"homeassistant/button/{self._dev_id}/reboot/trigger", "RESTART"
        )
