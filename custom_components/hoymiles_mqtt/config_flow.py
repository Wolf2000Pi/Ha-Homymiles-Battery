"""Config flow for the Hoymiles Micro Energy Storage MQTT integration."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import CONF_MASTER_ID, CONF_MULTI_PHASE, CONF_SLAVE_ID, DOMAIN

ID_PATTERN = re.compile(r"^[A-Za-z0-9_\-]+$")

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_MASTER_ID): str,
        vol.Optional(CONF_SLAVE_ID, default=""): str,
        vol.Optional(CONF_MULTI_PHASE, default=False): bool,
    }
)


class HoymilesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the master (and optional slave) device IDs."""
        if not self.hass.config_entries.async_entries("mqtt"):
            return self.async_abort(reason="mqtt_missing")

        errors: dict[str, str] = {}

        if user_input is not None:
            master = user_input[CONF_MASTER_ID].strip()
            slave = user_input.get(CONF_SLAVE_ID, "").strip()
            multi_phase = bool(user_input.get(CONF_MULTI_PHASE, False))

            if not ID_PATTERN.match(master) or (slave and not ID_PATTERN.match(slave)):
                errors["base"] = "invalid_id"
            elif slave and slave == master:
                errors["base"] = "same_device"
            else:
                await self.async_set_unique_id(master)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Hoymiles {master}",
                    data={
                        CONF_MASTER_ID: master,
                        CONF_SLAVE_ID: slave or None,
                        CONF_MULTI_PHASE: multi_phase,
                    },
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
