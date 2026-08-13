import logging
from typing import Any

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from custom_components.ecoflow_cloud.entities import EcoFlowAbstractEntity

from . import ECOFLOW_DOMAIN
from .api import EcoflowApiClient
from .entities import BaseButtonEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    client: EcoflowApiClient = hass.data[ECOFLOW_DOMAIN][entry.entry_id]
    for sn, device in client.devices.items():
        async_add_entities(device.buttons(client))
        async_add_entities([ReconnectButtonEntity(client, device)])


class EnabledButtonEntity(BaseButtonEntity):
    def press(self, **kwargs: Any) -> None:
        if self._command:
            self.send_set_message(0, self.command_dict(0))


class DisabledButtonEntity(BaseButtonEntity):
    async def async_press(self, **kwargs: Any) -> None:
        if self._command:
            self.send_set_message(0, self.command_dict(0))


class RefreshStateButtonEntity(ButtonEntity, EcoFlowAbstractEntity):
    def __init__(self, client: EcoflowApiClient, device):
        super().__init__(client, device, "Refresh State", "refresh_state")
        self._attr_entity_registry_enabled_default = True
        self._attr_entity_registry_visible_default = True
        self._attr_icon = "mdi:refresh"

    async def async_press(self) -> None:
        sn = self._device.device_info.sn
        _LOGGER.info("Requesting EcoFlow state refresh for %s", sn)
        try:
            await self._client.quota_all(sn)
            await self._device.coordinator.async_request_refresh()
        except Exception as err:
            _LOGGER.warning("EcoFlow state refresh failed for %s: %s", sn, err)


class ReconnectButtonEntity(ButtonEntity, EcoFlowAbstractEntity):
    def __init__(self, client: EcoflowApiClient, device):
        super().__init__(client, device, "Reconnect", "reconnect")
        self._attr_device_class = ButtonDeviceClass.RESTART

    async def async_press(self) -> None:
        await self.hass.async_add_executor_job(self._client.stop)
        await self._client.login()
        await self.hass.async_add_executor_job(self._client.start)
