"""Shared helpers and base entity for Hoymiles devices."""

from __future__ import annotations

from typing import Any

from homeassistant.components import mqtt
from homeassistant.core import HomeAssistant, callback
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import CONF_MASTER_ID, CONF_SLAVE_ID, DOMAIN, signal_name


def configured_devices(entry: ConfigEntry) -> list[tuple[str, bool]]:
    """Return a list of (dev_id, is_master) for the config entry."""
    devices: list[tuple[str, bool]] = [(entry.data[CONF_MASTER_ID], True)]
    if slave := entry.data.get(CONF_SLAVE_ID):
        devices.append((slave, False))
    return devices


def get_channel_data(
    hass: HomeAssistant, entry_id: str, dev_id: str, channel: str
) -> dict[str, Any]:
    """Return the last received payload of a channel."""
    return (
        hass.data[DOMAIN][entry_id]["devices"][dev_id]["data"].get(channel, {})
    )


async def async_publish(hass: HomeAssistant, topic: str, payload: str) -> None:
    """Publish a command with QoS 1 and no retain, as required by the protocol."""
    await mqtt.async_publish(hass, topic, payload, qos=1, retain=False)


class HoymilesEntity(Entity):
    """Base class for all Hoymiles entities."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    # Channel whose updates trigger _handle_update. None for command-only entities.
    _channel: str | None = None

    def __init__(self, entry_id: str, dev_id: str, model: str) -> None:
        """Initialize the entity."""
        self._entry_id = entry_id
        self._dev_id = dev_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, dev_id)},
            name=f"{model} {dev_id}",
            manufacturer="Hoymiles",
            model=model,
            serial_number=dev_id,
        )

    def _channel_data(self, channel: str | None = None) -> dict[str, Any]:
        """Return the latest data for the given (or default) channel."""
        return get_channel_data(
            self.hass, self._entry_id, self._dev_id, channel or self._channel
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to channel updates when added."""
        if self._channel is not None:
            self.async_on_remove(
                async_dispatcher_connect(
                    self.hass,
                    signal_name(self._entry_id, self._dev_id, self._channel),
                    self._handle_update,
                )
            )
        self._handle_update()

    @callback
    def _handle_update(self) -> None:
        """Handle a channel update. Subclasses override this."""
        self.async_write_ha_state()
