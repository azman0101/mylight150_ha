"""Regression tests for MyBattery startup (Racailloux/mylight150_ha#16)."""

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

from custom_components.mylight150.coordinator import (
    ENERGY_TOTAL_MB_KEYS,
    Mylight150Coordinator,
)
from custom_components.mylight150.utils.persistence import PersistentTotals


class TestMyBatteryStartup(IsolatedAsyncioTestCase):
    """Use the real PersistentTotals accessor without touching HA storage."""

    async def asyncSetUp(self) -> None:
        totals = PersistentTotals.__new__(PersistentTotals)
        totals._store = AsyncMock()
        self.coordinator = SimpleNamespace(
            _totals=totals,
            data=None,
            _async_close_pending_mb_energy_persistent=AsyncMock(),
            _async_get_mb_energy_year=AsyncMock(),
        )

    async def test_first_start_without_history(self) -> None:
        """An integer reading must add to zero when there is no stored file."""
        coordinator = self.coordinator
        coordinator._totals._store.async_load.return_value = None
        await coordinator._totals.async_load()
        charge, discharge, grid = ENERGY_TOTAL_MB_KEYS
        coordinator._async_get_mb_energy_year.return_value = {charge: 7, grid: None}

        result = await Mylight150Coordinator._async_update_mb_energy_data(coordinator)

        self.assertEqual(result, {charge: 7, discharge: 0, grid: 0})

    async def test_restart_with_saved_totals(self) -> None:
        """Keep fractional history, handle null counters and prevent decreases."""
        coordinator = self.coordinator
        charge, discharge, grid = ENERGY_TOTAL_MB_KEYS
        coordinator._totals._store.async_load.return_value = {
            charge: 12.5,
            discharge: None,
            grid: 10,
        }
        await coordinator._totals.async_load()
        coordinator.data = {grid: 16}
        coordinator._async_get_mb_energy_year.return_value = {
            charge: 3,
            discharge: 4,
            grid: 2,
        }

        result = await Mylight150Coordinator._async_update_mb_energy_data(coordinator)

        self.assertEqual(result, {charge: 15.5, discharge: 4, grid: 16})
