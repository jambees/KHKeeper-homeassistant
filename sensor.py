from homeassistant.components.sensor import SensorEntity, SensorStateClass
import logging
_LOGGER = logging.getLogger(__name__)

DOMAIN = "khkeeper"


class KHBaseSensor(SensorEntity):

    def __init__(self, coordinator, key):
        self.coordinator = coordinator
        self._attr_unique_id = f"khkeeper_{key}"

    @property
    def device_info(self):
        return {
            "identifiers": {("khkeeper", self.coordinator.device_id)},
            "name": f"KH Keeper {self.coordinator.device_id}",
            "manufacturer": "Reef Factory",
            "model": "KH Keeper Plus",
        }

    @property
    def unique_id(self):
        return f"khkeeper_{self.__class__.__name__}"

    @property
    def available(self):
        return True


class KHSensor(KHBaseSensor):
    def __init__(self, coordinator):
        super().__init__(coordinator, "kh")

    _attr_native_unit_of_measurement = "dKH"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:water-opacity"

    @property
    def name(self):
        return "KH Value"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("kh")

class PHSensor(KHBaseSensor):
    def __init__(self, coordinator):
        super().__init__(coordinator, "ph")

    _attr_native_unit_of_measurement = "pH"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:ph"

    @property
    def name(self):
        return "pH Value"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("ph")


class ReagentSensor(KHBaseSensor):
    def __init__(self, coordinator):
        super().__init__(coordinator, "reagent_remaining")

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "mL"
    _attr_icon = "mdi:beaker-outline"

    @property
    def name(self):
        return "Reagent Remaining"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("reagent")


class ProgressSensor(KHBaseSensor):
    def __init__(self, coordinator):
        super().__init__(coordinator, "progress")

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "%"
    _attr_icon = "mdi:progress-clock"

    @property
    def name(self):
        return "Test Progress"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("progress")


class StateSensor(KHBaseSensor):
    def __init__(self, coordinator):
        super().__init__(coordinator, "state")

    _attr_icon = "mdi:state-machine"

    @property
    def name(self):
        return "Test State"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("status")

from .button import StartTestButton

async def async_setup_entry(hass, entry, async_add_entities):

    try:
        _LOGGER.error("SETUP START")

        coordinator = hass.data["khkeeper"][entry.entry_id]

        async_add_entities([
            KHSensor(coordinator),
            PHSensor(coordinator),
            ReagentSensor(coordinator),
            ProgressSensor(coordinator),
            StateSensor(coordinator),
        ])

        _LOGGER.error("ENTITIES ADDED")

    except Exception as e:
        _LOGGER.exception("SETUP FAILED: %s", e)
