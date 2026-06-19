from .coordinator import KHKeeperCoordinator

DOMAIN = "khkeeper"


async def async_setup(hass, config):
    return True

async def async_setup_entry(hass, entry):

    host = entry.data["host"]
    device_id = entry.data["device_id"]

    coordinator = KHKeeperCoordinator(hass, host, device_id)

    await coordinator.async_start()

    hass.data.setdefault("khkeeper", {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(
        entry,
        ["sensor", "button"]
    )

    return True

async def async_unload_entry(hass, entry):

    unload_ok = await hass.config_entries.async_unload_platforms(
        entry,
        ["sensor", "button"]
    )

    if unload_ok:
        coordinator = hass.data["khkeeper"].pop(entry.entry_id)

        coordinator.disconnect()

    return unload_ok
