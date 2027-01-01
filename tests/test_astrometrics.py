import os
import sys
import numpy as np

ASTRO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ASTRO_DIR not in sys.path:
    sys.path.insert(0, ASTRO_DIR)

from astrometrics_core import (
    load_astrometrics_datasets,
    galactic_to_galactocentric_xyz,
    compute_relativistic_transit,
    search_stars_and_planets,
    analyze_singularity_or_compact_star,
)
from lab_logger import get_astrometrics_logger, log_lab_telemetry, list_lab_logs, TELEMETRY_PATH


def test_real_star_and_planet_datasets():
    stars, planets, compact = load_astrometrics_datasets()
    assert len(stars) >= 25
    assert len(planets) >= 20
    assert len(compact) >= 6
    assert "Sol (Sun)" in stars["Name"].values
    assert "Earth" in planets["Name"].values
    assert "TRAPPIST-1 e" in planets["Name"].values


def test_search_and_relativistic_transit():
    stars, planets, _ = load_astrometrics_datasets()
    s_hit, p_hit = search_stars_and_planets("TRAPPIST", stars, planets)
    assert len(s_hit) >= 1
    assert len(p_hit) >= 3
    stars.loc[0, "Constellation"] = np.nan
    sol, planets_hit = search_stars_and_planets("Sol", stars, planets)
    assert "Sol (Sun)" in sol["Name"].values
    assert "Earth" in planets_hit["Name"].values
    _, planets_hit = search_stars_and_planets("Trappist 1-E", stars, planets)
    assert "TRAPPIST-1 e" in planets_hit["Name"].values

    x, y, z = galactic_to_galactocentric_xyz(0.0, 0.0, 0.0)
    assert abs(x + 26670.0) < 1e-6

    transit = compute_relativistic_transit(10.0, beta_c=0.5)
    assert transit["earth_years"] == 20.0
    assert transit["ship_years"] < transit["earth_years"]


def test_compact_object_analysis():
    bh = analyze_singularity_or_compact_star(4150000.0, 12250000.0, "Supermassive Black Hole")
    assert bh["schwarzschild_km"] > 1e7
    qs = analyze_singularity_or_compact_star(1.4, 11.5, "Strange Quark Star Candidate")
    assert qs["compactness"] > 0.1


def test_astrometrics_logging():
    logger, lp = get_astrometrics_logger("test_astro", "pytest")
    logger.info("Astrometrics test log")
    for h in logger.handlers[:]:
        h.flush()
        h.close()
        logger.removeHandler(h)
    assert os.path.isfile(lp)
    log_lab_telemetry("TEST", "Pytest astrometrics event", {"beta_c": 0.1})
    assert os.path.isfile(TELEMETRY_PATH)
    assert len(list_lab_logs()) >= 1
