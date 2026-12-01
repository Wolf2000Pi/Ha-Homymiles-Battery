"""The Hoymiles Micro Energy Storage MQTT integration."""

from __future__ import annotations

import json
import logging
from typing import Any

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import DOMAIN, STATE_CHANNELS, signal_name, state_topic
from .entity import configured_devices

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.BUTTON,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the integration from a config entry."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT integration is not available")

    store: dict[str, Any] = {"devices": {}, "unsubs": []}
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = store

    for dev_id, is_master in configured_devices(entry):
        store["devices"][dev_id] = {"data": {}}
        for channel in STATE_CHANNELS:
            # System-level data is only published by master/standalone units.
            if channel == "system" and not is_master:
                continue
            unsub = await mqtt.async_subscribe(
                hass,
                state_topic(dev_id, channel),
                _make_handler(hass, entry.entry_id, dev_id, channel),
            )
            store["unsubs"].append(unsub)

        # Device info (model, firmware) comes from the device's retained config message.
        unsub = await mqtt.async_subscribe(
            hass,
            f"homeassistant/switch/{dev_id}/config",
            _make_config_handler(hass, entry, dev_id),
        )
        store["unsubs"].append(unsub)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        store = hass.data[DOMAIN].pop(entry.entry_id)
        for unsub in store["unsubs"]:
            unsub()
    return unload_ok


def _make_config_handler(hass: HomeAssistant, entry: ConfigEntry, dev_id: str):
    """Update the device registry entry with model and firmware from the device."""

    @callback
    def _handle(msg: Any) -> None:
        try:
            payload = json.loads(msg.payload)
        except (TypeError, ValueError):
            return
        if not isinstance(payload, dict):
            return
        device = payload.get("device")
        if not isinstance(device, dict):
            return

        model = device.get("model")
        sw_version = device.get("sw_version")
        if not model and not sw_version:
            return

        dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, dev_id)},
            manufacturer=device.get("manufacturer") or "Hoymiles",
            model=model,
            sw_version=sw_version,
        )

    return _handle


def _make_handler(hass: HomeAssistant, entry_id: str, dev_id: str, channel: str):
    """Create an MQTT message handler for one device channel."""

    @callback
    def _handle(msg: Any) -> None:
        try:
            payload = json.loads(msg.payload)
        except (TypeError, ValueError):
            _LOGGER.debug("Ignoring non-JSON payload on %s", msg.topic)
            return
        if not isinstance(payload, dict):
            return
        hass.data[DOMAIN][entry_id]["devices"][dev_id]["data"][channel] = payload
        async_dispatcher_send(hass, signal_name(entry_id, dev_id, channel))

    return _handle
