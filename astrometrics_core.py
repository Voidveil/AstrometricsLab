import os
import re
import sys
import numpy as np
import pandas as pd

# Allow optional import of Quarkie's relativistic TOV physics_core (sibling or parent directory)
PARENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for candidate_dir in [os.path.join(PARENT_DIR, "Quarkie")]:
    if os.path.isdir(candidate_dir) and candidate_dir not in sys.path:
        sys.path.append(candidate_dir)

try:
    from physics_core import solve_star_family, G, c, M_sun
    QUARKIE_PHYSICS_AVAILABLE = True
except ImportError:
    QUARKIE_PHYSICS_AVAILABLE = False
    G = 6.67430e-8
    c = 2.99792458e10
    M_sun = 1.98847e33

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")


def load_astrometrics_datasets():
    """Loads real-world star, planet/exoplanet, and compact-object datasets."""
    stars = pd.read_csv(os.path.join(DATASETS_DIR, "stars_catalog.csv"))
    planets = pd.read_csv(os.path.join(DATASETS_DIR, "planets_catalog.csv"))
    compact = pd.read_csv(os.path.join(DATASETS_DIR, "compact_objects_catalog.csv"))
    return stars, planets, compact


def galactic_to_galactocentric_xyz(gal_lon_deg, gal_lat_deg, distance_ly, r_sol_ly=26670.0):
    """Converts Galactic (l, b, d) from Sol into Galactocentric Cartesian (X, Y, Z) in light-years."""
    l_rad = np.radians(gal_lon_deg)
    b_rad = np.radians(gal_lat_deg)
    x = -r_sol_ly + distance_ly * np.cos(b_rad) * np.cos(l_rad)
    y = distance_ly * np.cos(b_rad) * np.sin(l_rad)
    z = distance_ly * np.sin(b_rad)
    return x, y, z


def compute_relativistic_transit(distance_ly, beta_c=0.10):
    """Computes light-travel time, coordinate transit time, and relativistic proper time at speed beta = v/c."""
    beta = float(np.clip(beta_c, 1e-6, 0.999999))
    gamma = 1.0 / np.sqrt(1.0 - beta ** 2)
    light_years = float(distance_ly)
    earth_years = light_years / beta
    ship_years = earth_years / gamma
    # Voyager 1 reference speed (~17 km/s = 5.67e-5 c)
    voyager1_years = light_years / 5.67e-5
    return {
        "distance_ly": round(light_years, 4),
        "beta_c": beta,
        "gamma": round(float(gamma), 3),
        "earth_years": round(float(earth_years), 3),
        "ship_years": round(float(ship_years), 3),
        "voyager1_years": round(float(voyager1_years), 1),
    }


def generate_spiral_arms_xyz(n_pts=300):
    """Generates 4 logarithmic Milky Way spiral arms in Galactocentric coordinates (ly)."""
    arms = []
    theta = np.linspace(0.25, 3.6 * np.pi, n_pts)
    for arm_idx, offset in enumerate([0.0, np.pi / 2.0, np.pi, 1.5 * np.pi]):
        r = 5500.0 * np.exp(0.22 * theta)
        mask = r <= 52000.0
        th = theta[mask] + offset
        r_m = r[mask]
        x = r_m * np.cos(th)
        y = r_m * np.sin(th)
        z = np.random.default_rng(42 + arm_idx).normal(0.0, 420.0, size=len(x))
        arms.append((f"Arm-{arm_idx+1}", x, y, z))
    return arms


def search_stars_and_planets(query, stars_df, planets_df):
    """Filters both star and planet catalogs by a case-insensitive search string."""
    def normalize(text):
        return re.sub(r"[^a-z0-9]", "", str(text).casefold())

    q = normalize(query or "")
    if not q:
        return stars_df, planets_df

    def matches(row):
        return any(q in normalize(value) for value in row if pd.notna(value))

    s_mask = stars_df.apply(matches, axis=1)
    p_mask = planets_df.apply(matches, axis=1)
    return stars_df[s_mask], planets_df[p_mask]


def analyze_singularity_or_compact_star(mass_msun, radius_km, obj_category="Black Hole"):
    """Computes relativistic Schwarzschild / compactness metrics and optional Quarkie TOV curve."""
    m_g = mass_msun * M_sun
    r_s_km = (2.0 * G * m_g / (c ** 2)) / 1e5
    r_photon_km = 1.5 * r_s_km
    r_eval_cm = max(radius_km, r_s_km) * 1e5
    tidal_accel_1m = (2.0 * G * m_g * 100.0) / (r_eval_cm ** 3)
    compactness = (G * m_g) / (r_eval_cm * (c ** 2))
    z_grav = (1.0 / np.sqrt(max(1.0 - 2.0 * compactness, 1e-4))) - 1.0

    tov_df = pd.DataFrame()
    if QUARKIE_PHYSICS_AVAILABLE and ("Quark" in obj_category or "Neutron" in obj_category or "Pulsar" in obj_category or "Magnetar" in obj_category):
        tov_df = solve_star_family(B_MeV=56.0, Delta_MeV=115.0, ms_MeV=95.0, num_points=45)

    return {
        "schwarzschild_km": round(float(r_s_km), 3),
        "photon_sphere_km": round(float(r_photon_km), 3),
        "compactness": round(float(compactness), 4),
        "grav_redshift_z": round(float(z_grav), 4),
        "tidal_gradient_g_m": round(float(tidal_accel_1m / 980.665), 2),
        "tov_df": tov_df,
    }
