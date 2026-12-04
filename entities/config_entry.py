# https://github.com/custom-components/pyscript
from homeassistant.config_entries import ConfigEntry, ConfigEntryDisabler

from imports_base import *


class Config_Entry:
    # noinspection PyMissingConstructor
    def __init__(self, config_entry_id: str):
        self.config_entry_id: str = config_entry_id

    def hass_config_entry(self) -> ConfigEntry:
        config_entry_id = self.config_entry_id
        return hass.config_entries.async_get_known_entry(config_entry_id)

    def title(self) -> str:
        return self.hass_config_entry().title

    def disabled(self):
        ce = self.hass_config_entry()
        return ce.disabled_by

    def disable(self):
        config_entry_id = self.config_entry_id
        hass.config_entries.async_set_disabled_by(
            entry_id=config_entry_id, disabled_by=ConfigEntryDisabler.USER
        )

    def enable(self):
        config_entry_id = self.config_entry_id
        hass.config_entries.async_set_disabled_by(
            entry_id=config_entry_id, disabled_by=None
        )

    def reload(self):
        config_entry_id = self.config_entry_id
        hass.config_entries.async_reload(entry_id=config_entry_id)
