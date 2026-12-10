"""Switch platform: device power on/off and grid backup charging."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from homeassistant.components import mqtt
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MODEL_MASTER, MODEL_SLAVE
from .entity import HoymilesEntity, async_publish, configured_devices

_LOGGER = logging.getLogger(__name__)

# Grid backup: force-charge to 100 % all day at up to 1000 W (protocol mode 1).
BACKUP_TARGET_SOC = 100
BACKUP_CHARGE_POWER = 1000
BACKUP_MIN_SOC = 10  # sl is required by the protocol but ignored in mode 1
BACKUP_DAY_INDEX = 1
ALL_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

ACK_TIMEOUT = 30  # seconds to wait for a device acknowledgment
MODE_SETTLE_DELAY = 5  # seconds to let the device apply tou_plan before sending schedules
TOU_NOT_ENABLED = 10  # ack status: EMS mode not yet set to tou_plan


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the switches."""
    entities: list[SwitchEntity] = []
    for dev_id, is_master in configured_devices(entry):
        model = MODEL_MASTER if is_master else MODEL_SLAVE
        entities.append(HoymilesPowerSwitch(entry.entry_id, dev_id, model))
        # Grid backup needs TOU, which the protocol only offers on master/standalone units.
        if is_master:
            entities.append(HoymilesBackupSwitch(entry.entry_id, dev_id, model))
    async_add_entities(entities)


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


class HoymilesBackupSwitch(HoymilesEntity, SwitchEntity):
    """Grid backup: charge the battery from the grid to 100 % via a TOU schedule.

    On: sets EMS mode to tou_plan, sends a day schedule (force charge, all day)
    and a week schedule that applies it to every weekday, waiting for each ack.
    Off: sets EMS mode back to general.
    """

    _attr_translation_key = "grid_backup"
    _attr_assumed_state = False
    _channel = "system"

    def __init__(self, entry_id: str, dev_id: str, model: str) -> None:
        """Initialize the switch."""
        super().__init__(entry_id, dev_id, model)
        self._attr_unique_id = f"{dev_id}_grid_backup"
        self._attr_is_on = False
        self._last_error: str | None = None
        self._ems_topic = f"homeassistant/select/{dev_id}/ems_mode/command"
        self._day_topic = f"homeassistant/sensor/{dev_id}/tou_day_plan/set"
        self._day_ack_topic = f"homeassistant/sensor/{dev_id}/tou_day_plan/ack"
        self._week_topic = f"homeassistant/sensor/{dev_id}/tou_week_plan/set"
        self._week_ack_topic = f"homeassistant/sensor/{dev_id}/tou_week_plan/ack"
        self._ack_queues: dict[str, asyncio.Queue[dict[str, Any]]] = {
            self._day_ack_topic: asyncio.Queue(),
            self._week_ack_topic: asyncio.Queue(),
        }

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the last error so it is visible in the UI."""
        if self._last_error:
            return {"last_error": self._last_error}
        return None

    @callback
    def _handle_update(self) -> None:
        """Follow the device's actual EMS mode from the system channel."""
        mode = self._channel_data().get("ems_mode")
        if mode is not None:
            self._attr_is_on = mode == "tou_plan"
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Configure force charging to 100 % and wait for the device to accept it."""
        self._last_error = None
        unsub_trace = await self._async_trace_device_messages()
        try:
            await self._async_run_backup_on()
        finally:
            unsub_trace()

    async def _async_trace_device_messages(self) -> Any:
        """Log every device message during setup, to find the real ack topic."""

        @callback
        def _trace(msg: Any) -> None:
            # Skip the per-second and per-5-minute status streams.
            if msg.topic.endswith(("/quick/state", "/device/state", "/system/state")):
                return
            _LOGGER.info("Netz-Backup trace: %s: %s", msg.topic, msg.payload)

        return await mqtt.async_subscribe(
            self.hass, f"homeassistant/+/{self._dev_id}/#", _trace
        )

    async def _async_run_backup_on(self) -> None:
        """Send the EMS mode and both schedules, waiting for each ack."""
        await async_publish(self.hass, self._ems_topic, "tou_plan")
        # The protocol applies schedules only once the mode is tou_plan.
        await asyncio.sleep(MODE_SETTLE_DELAY)

        day_payload = {
            "day_idx": BACKUP_DAY_INDEX,
            "day_plan": [
                {
                    "mode": 1,  # force charge
                    "ts": 0,
                    "te": 96,  # 00:00 to 24:00
                    "sh": BACKUP_TARGET_SOC,
                    "sl": BACKUP_MIN_SOC,
                    "pc": BACKUP_CHARGE_POWER,
                    "pd": BACKUP_CHARGE_POWER,
                }
            ],
        }
        ack = await self._push_plan(self._day_topic, self._day_ack_topic, day_payload)
        if ack is None:
            raise await self._abort("Daily schedule: no acknowledgment from device (timeout).")
        if ack.get("status") != 0:
            raise await self._abort(
                f"Daily schedule rejected: {ack.get('err_msg')} (status {ack.get('status')})."
            )

        week_payload = {
            "week_plan": [{"week": ALL_WEEKDAYS, "day_idx": BACKUP_DAY_INDEX}],
        }
        ack = await self._push_plan(self._week_topic, self._week_ack_topic, week_payload)
        if ack is None:
            raise await self._abort("Weekly schedule: no acknowledgment from device (timeout).")
        if ack.get("status") != 0:
            raise await self._abort(
                f"Weekly schedule rejected: {ack.get('err_msg')} (status {ack.get('status')})."
            )

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Return the device to its native energy management."""
        self._last_error = None
        await async_publish(self.hass, self._ems_topic, "general")
        self._attr_is_on = False
        self.async_write_ha_state()

    async def _abort(self, message: str) -> HomeAssistantError:
        """Reset to general mode after a failed setup and return the error to raise."""
        self._last_error = message
        self._attr_is_on = False
        await async_publish(self.hass, self._ems_topic, "general")
        self.async_write_ha_state()
        return HomeAssistantError(message)

    async def _push_plan(
        self, publish_topic: str, ack_topic: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Send a schedule and return its ack. Retries once if the mode is not yet active."""
        ack: dict[str, Any] | None = None
        for _ in range(2):
            ack = await self._send_and_wait(publish_topic, ack_topic, payload)
            if ack is None or ack.get("status") != TOU_NOT_ENABLED:
                return ack
            _LOGGER.info("Netz-Backup: TOU not enabled yet on %s, retrying", self._dev_id)
            await asyncio.sleep(MODE_SETTLE_DELAY)
        return ack

    async def _send_and_wait(
        self, publish_topic: str, ack_topic: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Publish the schedule and wait for the ack from the persistent queue."""
        queue = self._ack_queues[ack_topic]
        # Drop stale acks from earlier attempts so only this one is matched.
        while not queue.empty():
            queue.get_nowait()

        body = json.dumps(payload)
        _LOGGER.info("Netz-Backup: publish %s: %s", publish_topic, body)
        await async_publish(self.hass, publish_topic, body)
        try:
            return await asyncio.wait_for(queue.get(), ACK_TIMEOUT)
        except asyncio.TimeoutError:
            _LOGGER.warning("Netz-Backup: no ack on %s within %ss", ack_topic, ACK_TIMEOUT)
            return None

    async def async_added_to_hass(self) -> None:
        """Subscribe to the ack topics once, so no reply can arrive before we listen."""
        await super().async_added_to_hass()
        for topic in (self._day_ack_topic, self._week_ack_topic):
            unsub = await mqtt.async_subscribe(self.hass, topic, self._make_ack_handler(topic))
            self.async_on_remove(unsub)

    def _make_ack_handler(self, topic: str) -> Any:
        """Create a handler that queues acks for the given topic."""

        @callback
        def _on_ack(msg: Any) -> None:
            _LOGGER.info("Netz-Backup: received on %s: %s", msg.topic, msg.payload)
            try:
                data = json.loads(msg.payload)
            except (TypeError, ValueError):
                return
            if isinstance(data, dict):
                self._ack_queues[topic].put_nowait(data)

        return _on_ack
