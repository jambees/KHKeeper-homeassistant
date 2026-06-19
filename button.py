from homeassistant.components.button import ButtonEntity 


class StartTestButton(ButtonEntity):

    def __init__(self, coordinator):
        self.coordinator = coordinator

        self._attr_name = "Start KH Test"

        self._attr_unique_id = (
            f"khkeeper_{coordinator.device_id}_start_test"
        )
        _attr_icon = "mdi:test-tube"

    @property
    def available(self):
        return True

    @property
    def device_info(self):
        return {
            "identifiers": {
                ("khkeeper", self.coordinator.device_id)
            },
            "name": f"KH Keeper {self.coordinator.device_id}",
            "manufacturer": "Reef Factory",
            "model": "KH Keeper Plus",
        }

    async def async_press(self):
        self.coordinator.start_test()


async def async_setup_entry(hass, entry, async_add_entities):

    coordinator = hass.data["khkeeper"][entry.entry_id]

    async_add_entities([
        StartTestButton(coordinator)
    ])
