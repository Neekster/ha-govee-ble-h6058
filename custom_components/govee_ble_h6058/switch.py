"""Battery saver switch (battery-powered models only)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GoveeConfigEntry
from .const import DOMAIN
from .entity import GoveeLinkEntity
from .protocol import CMD_POWER, battery_saver_frame, query_frame

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GoveeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the battery saver switch when the model has a battery."""
    device = entry.runtime_data
    if device.model.has_battery:
        async_add_entities([GoveeBatterySaverSwitch(device, "battery_saver")])


class GoveeBatterySaverSwitch(GoveeLinkEntity, SwitchEntity):
    """The Govee app's battery saver mode. Not optimistic: shows what the lamp reports."""

    _attr_translation_key = "battery_saver"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool | None:
        status = self._device.status
        return status.battery_saver if status else None

    @property
    def available(self) -> bool:
        return super().available and self.is_on is not None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the battery saver on."""
        await self._send(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the battery saver off."""
        await self._send(False)

    async def _send(self, on: bool) -> None:
        # The status query right behind the command brings the new state at once, not only with
        # the next keep-alive.
        try:
            await self._device.link.send([battery_saver_frame(on), query_frame(CMD_POWER)])
        except ConnectionError as exc:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="send_failed",
                translation_placeholders={"name": self._device.name, "error": str(exc)},
            ) from exc
