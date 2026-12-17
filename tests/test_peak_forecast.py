# test_peak_forecast.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A unit not measured yet is forecast from the closest measurements there are."""

from __future__ import annotations

import pytest

from sushicore import peak_forecast
from sushicore.peak_forecast import ForecastWatch, forecast_peak
from sushicore.unit_peaks import UnitPeaks

pytestmark = pytest.mark.small

K_DEVICE_DEFAULT = peak_forecast.K_DEFAULT_PEAK_MB["device_compile"]
K_LINK_DEFAULT = peak_forecast.K_DEFAULT_PEAK_MB["device_link"]
K_FLOOR = int(peak_forecast.K_FLOOR_SHARE * K_LINK_DEFAULT)
K_ENOUGH = peak_forecast.K_ENOUGH_UNITS
K_NEAR = peak_forecast.K_NEAR_UNITS
K_NEW = "d:/src/fluid/new.cpp -O3"


def _measured(kind: str, *entries: tuple[str, int]) -> UnitPeaks:
    """Returns a table in which each (key, peak) of *kind* was measured."""
    peaks = UnitPeaks()
    for key, peak in entries:
        peaks.record(kind, key, peak, exact=True)
    return peaks


def _folder(folder: str, units: int, peak: int) -> list[tuple[str, int]]:
    """Returns *units* units of *folder*, each measured at *peak*."""
    return [(f"{folder}/u{index}.cpp -O3", peak) for index in range(units)]


def _links(units: int, largest: int) -> UnitPeaks:
    """Returns a table of *units* light device links and one at *largest*."""
    return _measured("device_link", *_folder("bin", units, 100), ("bin/heavy.dll", largest))


def test_a_measured_unit_is_reserved_at_its_own_peak():
    peaks = _measured("device_compile", *_folder("d:/src/fluid", 12, 9000), (K_NEW, 700))
    assert forecast_peak(peaks, "device_compile", K_NEW) == 700


def test_a_unit_measured_at_another_level_is_reserved_just_above_that_peak():
    peaks = _measured("host_compile", *_folder("d:/src/fluid", 12, 900), ("d:/src/fluid/new.cpp -O0", 200))
    assert forecast_peak(peaks, "host_compile", K_NEW) == int(peak_forecast.K_LEVEL_HEADROOM * 200)


def test_a_new_unit_is_reserved_by_the_units_of_its_folder_whatever_a_far_one_took():
    peaks = _measured("device_compile", *_folder("d:/src/fluid", K_NEAR, 400),
                      *_folder("d:/tests/matter", K_NEAR, 4500))
    assert forecast_peak(peaks, "device_compile", K_NEW) == int(peak_forecast.K_NEAR_HEADROOM * 400)


def test_a_new_unit_in_a_folder_measured_too_little_is_reserved_by_the_folder_above():
    peaks = _measured("device_compile", *_folder("d:/src/fluid", K_NEAR - 1, 400),
                      *_folder("d:/src/points", K_NEAR, 800))
    assert forecast_peak(peaks, "device_compile", K_NEW) == int(peak_forecast.K_NEAR_HEADROOM * 800)


def test_one_heavy_unit_among_many_near_ones_does_not_set_the_forecast():
    peaks = _measured("device_compile", *_folder("d:/src/fluid", 19, 400), ("d:/src/fluid/heavy.cpp -O3", 4500))
    assert forecast_peak(peaks, "device_compile", K_NEW) == int(peak_forecast.K_NEAR_HEADROOM * 400)


def test_a_first_unit_of_a_kind_is_reserved_at_the_default():
    assert forecast_peak(UnitPeaks(), "device_compile", K_NEW) == K_DEVICE_DEFAULT


def test_a_new_link_is_not_reserved_by_the_links_beside_it():
    """Checks two light links of one folder leave the default in place for a third."""
    peaks = _measured("device_link", *_folder("bin", K_NEAR, 40))
    assert forecast_peak(peaks, "device_link", "bin/engine.dll") == K_LINK_DEFAULT


@pytest.mark.parametrize(("units", "largest", "expected"), [
    pytest.param(1, K_LINK_DEFAULT + 1, K_LINK_DEFAULT + 1, id="few, one over the default"),
    pytest.param(K_ENOUGH, 100, K_FLOOR, id="enough, all light"),
    pytest.param(K_ENOUGH, 1000, int(peak_forecast.K_HEADROOM * 1000), id="enough, headroom"),
    pytest.param(K_ENOUGH, K_LINK_DEFAULT - 1, K_LINK_DEFAULT, id="enough, headroom over the default"),
    pytest.param(K_ENOUGH, K_LINK_DEFAULT + 500, K_LINK_DEFAULT + 500, id="enough, one over the default"),
])
def test_a_new_link_is_reserved_by_what_its_kind_has_shown(units, largest, expected):
    assert forecast_peak(_links(units, largest), "device_link", "bin/engine.dll") == expected


def test_a_waiting_unit_is_forecast_again_when_units_near_it_are_measured():
    tables = {1: UnitPeaks(), 2: _measured("device_compile", *_folder("d:/src/fluid", K_NEAR, 400))}
    versions = [1]
    watch = ForecastWatch("device_compile", K_NEW, lambda: tables[versions[-1]], lambda: versions[-1])
    before = watch.peak_mb()
    versions.append(2)
    assert (before, watch.peak_mb()) == (K_DEVICE_DEFAULT, int(peak_forecast.K_NEAR_HEADROOM * 400))


def test_a_waiting_unit_reads_the_peaks_once_while_they_stay_the_same():
    reads = []
    watch = ForecastWatch("device_compile", K_NEW, lambda: reads.append(1) or UnitPeaks(), lambda: 1)
    watch.peak_mb()
    watch.peak_mb()
    assert len(reads) == 1


def test_a_measured_unit_reads_the_peaks_once_whatever_is_measured_meanwhile():
    reads, clock = [], iter(range(10))
    peaks = _measured("device_compile", (K_NEW, 700))
    watch = ForecastWatch("device_compile", K_NEW, lambda: reads.append(1) or peaks, lambda: next(clock))
    watch.peak_mb()
    watch.peak_mb()
    assert len(reads) == 1
