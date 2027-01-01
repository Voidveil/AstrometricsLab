import os
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from lcars_theme import LCARS_CSS
from focus_maps import focus_map
from lab_logger import LOG_DIR, log_lab_telemetry, list_lab_logs, read_log_tail
from astrometrics_core import (
    QUARKIE_PHYSICS_AVAILABLE,
    load_astrometrics_datasets,
    galactic_to_galactocentric_xyz,
    compute_relativistic_transit,
    generate_spiral_arms_xyz,
    search_stars_and_planets,
    analyze_singularity_or_compact_star,
)

st.set_page_config(
    page_title="Astrometrics Lab | Stellar & Planetary Observatory",
    page_icon="🔭",
    layout="wide",
    initial_sidebar_state="expanded" if "analysis" in st.query_params else "collapsed",
)
import catalog_sync


@st.cache_resource(show_spinner=False)
def sync_manager():
    return catalog_sync.SyncManager()


manager = sync_manager()
if "updates" in st.query_params:
    st.caption("Created by [Keegan Budavari](https://github.com/Voidveil) · [Support development on Ko-fi](https://ko-fi.com/keegan666)")
    st.title("Astrometrics • Catalog updates")
    st.markdown("[Return to Astrometrics](./)")
    st.caption("Sync the five online feeds. Local reference tables and the standalone HTML are unchanged.")
    sources = catalog_sync.SOURCES

    @st.cache_data(show_spinner=False, max_entries=20)
    def count(table,version):
        return catalog_sync.count_rows(table)

    @st.fragment(run_every=2 if manager.read()[0] else None)
    def controls():
        busy, status, latest = manager.read()
        left,right=st.columns(2)
        with left:
            selected=st.multiselect("Sources for a partial sync",list(sources),default=list(sources),
                                    format_func=sources.get,disabled=busy)
            partial=st.button("Sync selected",disabled=busy or not selected)
        with right:
            full=st.button("Sync all sources",type="primary",disabled=busy,width="stretch")
            auto=st.toggle("Sync on startup",value=manager.automatic,disabled=busy,
                           help="Runs once when the first page of a new server session opens.")
            if auto!=manager.automatic:
                try:
                    manager.set_startup(auto)
                except OSError:
                    st.error("Could not save the startup setting.")
            st.caption("You can search saved records while the update runs. Reload any open console tab afterward.")
        if full or partial:
            manager.start(sources if full else selected)
            st.rerun()
        pending=sum(status[t]["state"] in ("Queued","Checking") for t in latest)
        if busy:
            st.progress(1-pending/max(1,len(latest)), text=f"Checking sources · {len(latest)-pending} of {len(latest)} finished")
        elif latest:
            failed=[sources[t] for t in latest if status[t]["state"]!="Synced"]
            if failed:
                st.warning("Previous records retained for "+", ".join(failed)+". You can retry these sources separately.")
            else:
                st.success("Sync complete. Reload the console to see the updated records.")
        rows=[]
        for key,label in sources.items():
            info=status.get(key,{})
            path=catalog_sync.snapshot(key)
            try:
                stat=path.stat()
                size=f"{count(key,stat.st_mtime_ns):,}"
                modified=datetime.fromtimestamp(stat.st_mtime,timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            except (OSError,ValueError):
                size,modified="Unavailable","—"
            rows.append({"Source":label,"Records":size,"Status":info.get("state","Saved"),
                         "Last attempt":info.get("time","—"),"Local file":modified})
        st.dataframe(rows,hide_index=True,width="stretch")
        if not busy and st.session_state.pop("watching_sync",False):
            st.rerun()
        if busy:
            st.session_state.watching_sync=True

    controls()

    import voice_install
    import local_voice

    @st.cache_resource(show_spinner=False)
    def voice_installer():
        return voice_install.Installer()

    installer=voice_installer()

    @st.fragment(run_every=2 if installer.read()[0]=="running" else None)
    def voice_settings():
        st.divider()
        st.subheader("Fedcomp · Optional computer voice")
        state,percent,message=installer.read()
        if local_voice.location():
            st.success("Fedcomp installed · Voice A")
            st.markdown("Refresh the console and choose **Voice → Federation computer · A** under any target.")
            st.markdown("[Open Astrometrics Lab](./)")
        elif state=="running":
            st.progress(percent,text=message)
            st.session_state.watching_install=True
        else:
            st.caption("Downloads the 114 MB [Fedcomp community model](https://github.com/sparky-vision/fedcomp) from its author and installs Piper and audio filters on this computer. Allow 1 GB of free space. Speech runs locally.")
            if state=="failed":
                st.error(message)
            if st.button("Install Fedcomp" if state!="failed" else "Retry Fedcomp installation", type="primary"):
                installer.start()
                st.rerun()
        if state!="running" and st.session_state.pop("watching_install",False):
            st.rerun()

    voice_settings()
    st.stop()

if "analysis" not in st.query_params:
    import catalog
    import local_voice

    if "voice_reconnect" in st.query_params:
        import json
        service = json.dumps(local_voice.start())
        st.iframe("<script>parent.parent.postMessage({voiceService:"+service+"},parent.location.origin)</script>",height=1)
        st.stop()

    @st.cache_resource(max_entries=1, show_spinner=False)
    def build_console(version):
        return catalog.console(voice_service=local_voice.start())

    files = [catalog.ROOT / "loading.html", catalog.ROOT / "readout.js", catalog.ROOT / "star_map.js", catalog.ROOT / "console.html", catalog.ROOT / "catalog.py", *catalog.DATA.glob("*.gz"), *catalog.DATA.glob("*.csv")]
    version = (local_voice.location(), *(f.stat().st_mtime_ns for f in files))
    st.markdown("""<style>
    header, [data-testid="stSidebar"] {display:none!important}
    .block-container {padding:0!important;max-width:none!important}
    [data-testid="stVerticalBlock"] {gap:0!important}
    iframe {height:100dvh!important;display:block;border:none}
    </style>""", unsafe_allow_html=True)
    loading=st.empty()
    loading.iframe((catalog.ROOT/"loading.html").read_text(encoding="utf8"),height=800,alt="Loading Astrometrics Lab")
    rendered=build_console(version)
    loading.iframe(rendered,height=800,alt="Astrometrics catalog")
    st.stop()

st.sidebar.markdown('<a href="?" target="_self">← Return to Astrometrics</a>',unsafe_allow_html=True)
st.markdown(LCARS_CSS, unsafe_allow_html=True)

stars_df, planets_df, compact_df = load_astrometrics_datasets()
utc_now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

if "astro_logs" not in st.session_state:
    st.session_state.astro_logs = []
    init_msg = f"Astrometrics Lab initialized ({utc_now}). Catalogs: {len(stars_df)} stars, {len(planets_df)} planets/exoplanets, {len(compact_df)} compact objects."
    st.session_state.astro_logs.append(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | BOOT    | {init_msg}")
    log_lab_telemetry("BOOT", init_msg)


def record_lab_event(subsystem, msg, payload=None, level="INFO"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.astro_logs.append(f"{ts} | {subsystem:<7} | {msg}")
    log_lab_telemetry(subsystem, msg, payload=payload, level=level)


# Sidebar: LCARS Control Console
with st.sidebar:
    st.markdown("### 🔭 LCARS ASTROMETRICS")
    st.caption("Created by [Keegan Budavari](https://github.com/Voidveil) · [Support development on Ko-fi](https://ko-fi.com/keegan666)")

    st.subheader("3D Trajectory & Transit")
    star_names = stars_df["Name"].tolist()
    origin_name = st.selectbox("Origin Star", star_names, index=0)
    dest_name = st.selectbox("Target Star", star_names, index=min(10, len(star_names) - 1))
    beta_c = st.slider("Relativistic Speed (v / c)", 0.001, 0.99, 0.10, step=0.01)

    st.divider()
    st.subheader("Stellar Category Filter")
    all_cats = sorted(stars_df["Category"].unique().tolist())
    cat_filter = st.multiselect("Visible Star Categories", all_cats, placeholder="All categories") or all_cats

# Top LCARS Header Banner
st.markdown(f"""
<div class="lcars-header">
    <div class="lcars-header-inner">
        <div>
            <div class="lcars-title">ASTROMETRICS LAB • STELLAR & PLANETARY OBSERVATORY</div>
            <div class="lcars-subtitle">Galactic Cartography • Star & Exoplanet Catalogs • Relativistic Astrophysics</div>
        </div>
        <div class="lcars-pill">LIVE • {utc_now}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Compute active trajectory metrics
orig_row = stars_df[stars_df["Name"] == origin_name].iloc[0]
dest_row = stars_df[stars_df["Name"] == dest_name].iloc[0]
ox, oy, oz = galactic_to_galactocentric_xyz(orig_row["Gal_Lon_deg"], orig_row["Gal_Lat_deg"], orig_row["Distance_ly"])
dx, dy, dz = galactic_to_galactocentric_xyz(dest_row["Gal_Lon_deg"], dest_row["Gal_Lat_deg"], dest_row["Distance_ly"])
route_dist_ly = float(np.sqrt((dx - ox) ** 2 + (dy - oy) ** 2 + (dz - oz) ** 2))
transit = compute_relativistic_transit(route_dist_ly, beta_c=beta_c)

if st.session_state.get("last_route_sig") != (origin_name, dest_name, beta_c):
    st.session_state.last_route_sig = (origin_name, dest_name, beta_c)
    record_lab_event(
        "TRANSIT",
        f"Plotted {origin_name} -> {dest_name} ({transit['distance_ly']:,.2f} ly at {beta_c:.2f}c, Earth ETA {transit['earth_years']:.2f} yr)",
        payload=transit,
    )

k1, k2, k3, k4 = st.columns(4)
k1.metric("Cataloged Stars / Planets", f"{len(stars_df)} / {len(planets_df)}", f"{len(compact_df)} Relativistic Compact Objects")
k2.metric("Origin -> Target Distance", f"{transit['distance_ly']:,.2f} ly", f"{origin_name} -> {dest_name}")
k3.metric("Relativistic Transit (Earth / Ship)", f"{transit['earth_years']:.2f} / {transit['ship_years']:.2f} yr", f"v = {beta_c:.2f}c (γ = {transit['gamma']:.3f})")
k4.metric("Target Spectral / Temp", f"{dest_row['Spectral_Class']}", f"T_eff = {dest_row['Temp_K']:,.0f} K")

tab_stars, tab_planets, tab_gal, tab_sky, tab_compact, tab_log = st.tabs([
    "⭐ Stars & H-R Diagram",
    "🪐 Planets & Exoplanets",
    "🌌 3D Milky Way Cartography",
    "🗺️ All-Sky Galactic Map",
    "⚛️ Compact Objects & TOV",
    "📡 Telemetry & Logs",
])

with tab_stars:
    st.subheader("Reference Stellar Catalog & Hertzsprung–Russell (H-R) Diagram")
    star_search = st.text_input("Search reference stars", placeholder="Sol, Sirius, TRAPPIST…")
    filt_stars, _ = search_stars_and_planets(star_search, stars_df, planets_df)
    vis_stars_hr = filt_stars[filt_stars["Category"].isin(cat_filter)].copy()
    hr_plot_df = vis_stars_hr[(vis_stars_hr["Temp_K"] > 0) & (vis_stars_hr["Luminosity_Lsun"] > 0)].copy()

    if not hr_plot_df.empty:
        fig_hr = px.scatter(
            hr_plot_df,
            x="Temp_K",
            y="Luminosity_Lsun",
            color="Category",
            size=np.clip(np.log10(hr_plot_df["Radius_Rsun"].clip(lower=1e-5) + 1.0) * 14 + 6, 6, 36),
            hover_name="Name",
            hover_data=["Spectral_Class", "Mass_Msun", "Radius_Rsun", "Distance_ly", "Constellation"],
            log_x=True,
            log_y=True,
            title="Hertzsprung–Russell Diagram (Effective Temperature vs. Luminosity)",
        )
        fig_hr.update_xaxes(autorange="reversed", title="Surface Temperature T_eff (K)")
        fig_hr.update_yaxes(title="Luminosity (L / L_sun)")
        fig_hr.update_layout(template="plotly_dark", paper_bgcolor="#0a0e1a", plot_bgcolor="#05070d", height=460)
        st.plotly_chart(fig_hr, width="stretch")

    st.caption("Click any row in the table below (or use the picker) to inspect full stellar parameters.")
    sel_star_tbl = st.dataframe(vis_stars_hr, width="stretch", on_select="rerun", selection_mode="single-row", key="star_tbl_sel")
    s_rows = sel_star_tbl.selection.rows if sel_star_tbl and hasattr(sel_star_tbl, "selection") else []
    if vis_stars_hr.empty:
        st.info("No matching reference records. Clear the search or filters.")
    else:
        star_list = vis_stars_hr["Name"].tolist()
        picked_star = st.selectbox("Inspect Star Dossier:", star_list, index=(s_rows[0] if s_rows and s_rows[0] < len(star_list) else 0))
        s_row = stars_df[stars_df["Name"] == picked_star].iloc[0]

        st.markdown(f"""
        <div class="lcars-card">
            <h4 style="margin:0 0 6px 0; color:#ff9900;">⭐ {s_row['Name']} — {s_row['Category']} ({s_row['Spectral_Class']})</h4>
            <p style="margin:0; color:#cbd5e1;">{s_row['Notes']}</p>
        </div>
        """, unsafe_allow_html=True)
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Mass & Radius", f"{s_row['Mass_Msun']:.3g} M☉", f"R = {s_row['Radius_Rsun']:.4g} R☉")
        sc2.metric("Temperature & Luminosity", f"{s_row['Temp_K']:,.0f} K", f"L = {s_row['Luminosity_Lsun']:.4g} L☉")
        sc3.metric("Distance & Constellation", f"{s_row['Distance_ly']:,.3g} ly", f"Constellation: {s_row['Constellation']}")
        sc4.metric("Galactic Coordinates", f"l = {s_row['Gal_Lon_deg']:.2f}°", f"b = {s_row['Gal_Lat_deg']:.2f}° | Mag: {s_row['Apparent_Mag']}")

with tab_planets:
    st.subheader("Solar System & Confirmed Exoplanet Catalog")
    planet_search = st.text_input("Search reference planets", placeholder="Earth, Mars, TRAPPIST…", key="planet_search")
    _, filt_planets = search_stars_and_planets(planet_search, stars_df, planets_df)
    sys_filter = st.radio("Filter Planetary System:", ["All Planets", "Solar System Only", "Exoplanets Only"], horizontal=True, on_change=lambda: st.session_state.update(planet_search=""))
    vis_p = filt_planets.copy()
    if sys_filter == "Solar System Only":
        vis_p = vis_p[vis_p["System_Type"] == "Solar System"]
    elif sys_filter == "Exoplanets Only":
        vis_p = vis_p[vis_p["System_Type"] == "Exoplanet"]

    if not vis_p.empty:
        fig_pl = px.scatter(
            vis_p,
            x="Eq_Temp_K",
            y="Radius_Rearth",
            size="ESI",
            color="Planet_Type",
            symbol="System_Type",
            hover_name="Name",
            hover_data=["Host_Star", "Distance_ly", "Orbital_Period_d", "Mass_Mearth", "ESI"],
            log_x=True,
            title="Planetary Equilibrium Temperature vs. Radius (Bubble Size = Earth Similarity Index)",
        )
        fig_pl.add_vrect(x0=180, x1=310, fillcolor="#10b981", opacity=0.12, line_width=0, annotation_text="Temperate Habitable Zone")
        fig_pl.update_layout(template="plotly_dark", paper_bgcolor="#0a0e1a", plot_bgcolor="#05070d", height=460)
        st.plotly_chart(fig_pl, width="stretch")

    sel_p_tbl = st.dataframe(vis_p, width="stretch", on_select="rerun", selection_mode="single-row", key="planet_tbl_sel")
    p_rows = sel_p_tbl.selection.rows if sel_p_tbl and hasattr(sel_p_tbl, "selection") else []
    if vis_p.empty:
        st.info("No matching reference records. Clear the search or filters.")
    else:
        p_list = vis_p["Name"].tolist()
        picked_planet = st.selectbox("Inspect Planet Dossier:", p_list, index=(p_rows[0] if p_rows and p_rows[0] < len(p_list) else 0))
        p_row = planets_df[planets_df["Name"] == picked_planet].iloc[0]

        st.markdown(f"""
        <div class="lcars-card">
            <h4 style="margin:0 0 6px 0; color:#9999ff;">🪐 {p_row['Name']} — {p_row['Planet_Type']} (Host: {p_row['Host_Star']})</h4>
            <p style="margin:0; color:#cbd5e1;">{p_row['Notes']}</p>
        </div>
        """, unsafe_allow_html=True)
        pc1, pc2, pc3, pc4 = st.columns(4)
        g_surf = float(p_row["Mass_Mearth"]) / max(float(p_row["Radius_Rearth"]) ** 2, 0.01)
        pc1.metric("Radius & Mass", f"{p_row['Radius_Rearth']:.3g} R⊕", f"Mass: {p_row['Mass_Mearth']:.3g} M⊕")
        pc2.metric("Surface Gravity & ESI", f"{g_surf:.2f} g", f"ESI: {p_row['ESI']:.2f}")
        pc3.metric("Orbit & Period", f"{p_row['Semi_Major_AU']:.3g} AU", f"Period: {p_row['Orbital_Period_d']:,.2f} days")
        pc4.metric("Temp & Distance", f"{p_row['Eq_Temp_K']:.0f} K", f"{p_row['Distance_ly']:,.3g} ly ({p_row['Discovery_Method']})")

with tab_gal:
    st.subheader("3D Milky Way Galactocentric Cartography")
    vis_3d = stars_df[stars_df["Category"].isin(cat_filter)].copy()
    sx, sy, sz = galactic_to_galactocentric_xyz(vis_3d["Gal_Lon_deg"], vis_3d["Gal_Lat_deg"], vis_3d["Distance_ly"])
    vis_3d["X_ly"] = sx
    vis_3d["Y_ly"] = sy
    vis_3d["Z_ly"] = sz

    fig_gal = go.Figure()
    for arm_name, ax, ay, az in generate_spiral_arms_xyz():
        fig_gal.add_trace(go.Scatter3d(
            x=ax, y=ay, z=az, mode="markers", name=arm_name,
            marker=dict(size=1.8, color="#334155", opacity=0.45),
            hoverinfo="skip", showlegend=False,
        ))

    fig_gal.add_trace(go.Scatter3d(
        x=vis_3d["X_ly"], y=vis_3d["Y_ly"], z=vis_3d["Z_ly"],
        mode="markers+text", name="Cataloged Stars",
        text=vis_3d["Name"],
        textposition="top center",
        textfont=dict(size=9, color="#ff9900"),
        marker=dict(size=6, color="#38bdf8", line=dict(color="#ffffff", width=0.6)),
        customdata=np.stack([vis_3d["Category"], vis_3d["Spectral_Class"], vis_3d["Distance_ly"]], axis=-1),
        hovertemplate="<b>%{text}</b><br>%{customdata[0]} (%{customdata[1]})<br>Dist from Sol: %{customdata[2]:,.2f} ly<extra></extra>",
    ))

    fig_gal.add_trace(go.Scatter3d(
        x=[ox, dx], y=[oy, dy], z=[oz, dz],
        mode="lines", name=f"Transit Vector ({beta_c:.2f}c)",
        line=dict(color="#ff3366", width=5, dash="dash"),
    ))

    fig_gal.update_layout(
        title="Galactocentric 3D Map (Sagittarius A* at [0,0,0] • Sol at [-26,670, 0, 0] ly)",
        scene=dict(
            xaxis=dict(title="X (ly)", backgroundcolor="#05070d", gridcolor="#1e293b"),
            yaxis=dict(title="Y (ly)", backgroundcolor="#05070d", gridcolor="#1e293b"),
            zaxis=dict(title="Z (ly)", backgroundcolor="#05070d", gridcolor="#1e293b", range=[-12000, 12000]),
            aspectmode="data",
        ),
        template="plotly_dark", paper_bgcolor="#0a0e1a", height=580,
        margin=dict(l=0, r=0, t=45, b=0),
    )
    st.iframe(focus_map(fig_gal, len(fig_gal.data)-2, is_3d=True), height=680, alt="3D star map")

with tab_sky:
    st.subheader("All-Sky Galactic Coordinate Projection (Mollweide)")
    vis_sky = stars_df[stars_df["Category"].isin(cat_filter)].copy()
    lon_wrap = ((vis_sky["Gal_Lon_deg"] + 180.0) % 360.0) - 180.0
    fig_moll = go.Figure()
    fig_moll.add_trace(go.Scattergeo(
        lon=lon_wrap, lat=vis_sky["Gal_Lat_deg"],
        mode="markers+text",
        text=vis_sky["Name"],
        textposition="top center",
        textfont=dict(size=9, color="#ff9900"),
        marker=dict(
            size=9,
            color=np.log10(vis_sky["Distance_ly"].clip(lower=1e-4) + 1.0),
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title="log₁₀(Dist ly)"),
        ),
        hovertemplate="<b>%{text}</b><br>Gal l=%{lon:.2f}°, b=%{lat:.2f}°<extra></extra>",
    ))
    fig_moll.update_geos(
        projection_type="mollweide", showcoastlines=False, showland=False, showlakes=False, showocean=False, showcountries=False, showrivers=False,
        bgcolor="#05070d",
        lataxis=dict(showgrid=True, gridcolor="#1e293b", dtick=30),
        lonaxis=dict(showgrid=True, gridcolor="#1e293b", dtick=30),
    )
    fig_moll.update_layout(
        title="Galactic Sky Map (Reference stars and compact objects)",
        template="plotly_dark", paper_bgcolor="#0a0e1a", height=520,
        margin=dict(l=10, r=10, t=45, b=10),
    )
    st.iframe(focus_map(fig_moll, 0), height=620, alt="All-sky star map")

with tab_compact:
    st.subheader("Relativistic Compact Objects & TOV Equation of State Scan")
    sel_anom = st.selectbox("Select Compact Object:", compact_df["Object_ID"].tolist())
    a_row = compact_df[compact_df["Object_ID"] == sel_anom].iloc[0]
    res = analyze_singularity_or_compact_star(a_row["Mass_Msun"], a_row["Radius_km"], a_row["Category"])

    ac1, ac2, ac3, ac4 = st.columns(4)
    ac1.metric("Object Mass", f"{a_row['Mass_Msun']:,.2f} M☉", a_row["Category"])
    ac2.metric("Schwarzschild Radius R_s", f"{res['schwarzschild_km']:,.3f} km", f"Photon Sphere: {res['photon_sphere_km']:,.3f} km")
    ac3.metric("Gravitational Redshift z", f"{res['grav_redshift_z']:.4f}", f"Compactness: {res['compactness']:.4f}")
    ac4.metric("Tidal Gradient (1m span)", f"{res['tidal_gradient_g_m']:,.2e} g/m", f"Shear: {a_row['Gravimetric_Shear']}")

    if not res["tov_df"].empty:
        st.info(f"Quarkie Relativistic TOV Engine linked (`QUARKIE_PHYSICS_AVAILABLE={QUARKIE_PHYSICS_AVAILABLE}`): Overlaying CFL Strange Quark Star stability curve.")
        tov_df = res["tov_df"]
        stable_tov = tov_df[tov_df["Stable"]]
        fig_tov = go.Figure()
        fig_tov.add_trace(go.Scatter(x=stable_tov["Radius_km"], y=stable_tov["Mass_Msun"], mode="lines", name="CFL Quark EoS", line=dict(color="#ff9900", width=3.5)))
        fig_tov.add_trace(go.Scatter(x=[a_row["Radius_km"]], y=[a_row["Mass_Msun"]], mode="markers", name=sel_anom, marker=dict(size=14, color="#38bdf8", symbol="star")))
        fig_tov.update_layout(title=f"TOV Mass–Radius Comparison for {sel_anom}", xaxis_title="Radius (km)", yaxis_title="Mass (M☉)", template="plotly_dark", paper_bgcolor="#0a0e1a", plot_bgcolor="#05070d", height=400)
        st.plotly_chart(fig_tov, width="stretch")

    elif not QUARKIE_PHYSICS_AVAILABLE:
        st.caption("The optional Quarkie TOV overlay requires the sibling Quarkie project. Compactness and radius calculations run independently.")
    st.dataframe(compact_df, width="stretch")

with tab_log:
    st.subheader("Astrometrics Telemetry & Persistent Log Archive")
    log_txt = "\n".join(st.session_state.astro_logs)
    cl1, cl2, cl3 = st.columns(3)
    with cl1:
        st.download_button(
            "⬇️ Download Session Log (.log)",
            data=log_txt.encode("utf-8"),
            file_name=f"astrometrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            mime="text/plain",
            width="stretch",
        )
    with cl2:
        if st.button("💾 Save Session Log to logs/", width="stretch"):
            out_p = os.path.join(LOG_DIR, f"astrometrics_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
            with open(out_p, "w", encoding="utf-8") as f:
                f.write(log_txt + "\n")
            st.success(f"Saved log to {out_p}")
    with cl3:
        if st.button("🗑️ Clear Console Buffer", width="stretch"):
            st.session_state.astro_logs = []
            st.rerun()

    st.text_area("Live LCARS Telemetry Stream", value=log_txt, height=280)
    recent_files = list_lab_logs(limit=15)
    if recent_files:
        st.markdown("#### Persisted Log Files (`astrometrics_lab/logs/`)")
        st.dataframe(pd.DataFrame(recent_files)[["File", "Size_KB", "Modified"]], width="stretch")
        sel_file = st.selectbox("Inspect Persisted Log:", [r["File"] for r in recent_files])
        sel_path = next(r["Path"] for r in recent_files if r["File"] == sel_file)
        st.code(read_log_tail(sel_path, max_lines=100), language="text")
