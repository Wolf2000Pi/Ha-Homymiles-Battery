"""Constants for the Hoymiles Micro Energy Storage MQTT integration."""

DOMAIN = "hoymiles_mqtt"

CONF_MASTER_ID = "master_id"
CONF_SLAVE_ID = "slave_id"
CONF_MULTI_PHASE = "multi_phase"

MODEL_MASTER = "HiBattery"
MODEL_SLAVE = "MS-A2"

# Real-time state channels published by the device (protocol chapters 22-24).
# "system" is only published by master/standalone units.
STATE_CHANNELS = {
    "quick": "quick/state",
    "device": "device/state",
    "system": "system/state",
}


def state_topic(dev_id: str, channel: str) -> str:
    """Return the MQTT state topic for a device channel."""
    return f"homeassistant/sensor/{dev_id}/{STATE_CHANNELS[channel]}"


def signal_name(entry_id: str, dev_id: str, channel: str) -> str:
    """Return the dispatcher signal name for a device channel update."""
    return f"{DOMAIN}_{entry_id}_{dev_id}_{channel}"
