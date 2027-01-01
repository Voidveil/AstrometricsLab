"""Build a single offline search index from the lab and archive snapshots."""
import base64
import csv
import gzip
import json
import small_bodies
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "datasets"


def rows(name):
    local = name.endswith("_catalog")
    with (open if local else gzip.open)(DATA / (name + (".csv" if local else ".csv.gz")),
                                        "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter=";" if name == "NGC" else ",")


def number(value, unit=""):
    return f"{float(value):,.7g} {unit}".strip() if value else ""


def records():
    result = []
    stars = {}
    planets = set()

    def add(name, group, kind, fields, aliases="", host="", source="Lab reference", note=""):
        item = dict(name=name, group=group, kind=kind, host=host, aliases=aliases,
                    source=source, note=note, fields={k:v for k,v in fields.items() if v and v != "N/A"})
        result.append(item)
        return item

    compact = {r["Object_ID"]:r for r in rows("compact_objects_catalog")}
    for r in rows("stars_catalog"):
        name = r["Name"]
        if name in compact:
            continue
        stars[name] = add(name, "Stars", r["Category"], {
            "Spectral class":r["Spectral_Class"], "Temperature":number(r["Temp_K"], "K"),
            "Mass":number(r["Mass_Msun"], "M☉"), "Radius":number(r["Radius_Rsun"], "R☉"),
            "Distance":"1 AU" if name=="Sol (Sun)" else number(r["Distance_ly"], "ly"),
            "Constellation":r["Constellation"], "Luminosity":number(r["Luminosity_Lsun"], "L☉")},
            "Sol|Sun|Solar System|Home System Star" if name=="Sol (Sun)" else "", note=r["Notes"])
    for name,r in compact.items():
        add(name,"Compact",r["Category"],{
            "Mass":number(r["Mass_Msun"],"M☉"), "Reference radius":number(r["Radius_km"],"km"),
            "Spin":number(r["Spin_Hz"],"Hz"), "Distance":number(r["Distance_ly"],"ly")},
            "Sgr A*" if name=="Sagittarius A*" else "",note=r["Notes"])

    for r in rows("planets_catalog"):
        if r["System_Type"] != "Solar System":
            continue
        add(r["Name"],"Planets",r["Planet_Type"],{
            "Orbital period":number(r["Orbital_Period_d"],"d"),"Orbit":number(r["Semi_Major_AU"],"AU"),
            "Radius":number(r["Radius_Rearth"],"R⊕"),"Mass":number(r["Mass_Mearth"],"M⊕"),
            "Equilibrium temp":number(r["Eq_Temp_K"],"K"),"Discovery":r["Discovery_Method"]},
            "Solar System|Sun" + ("|Terra" if r["Name"]=="Earth" else ""),r["Host_Star"],note=r["Notes"])

    for r in rows("pscomppars"):
        name,host = r["pl_name"],r["hostname"]
        expanded = {"eps Eri":"Epsilon Eridani","Proxima Cen":"Proxima Centauri","55 Cnc":"55 Cancri","51 Peg":"51 Pegasi"}.get(host,host)
        if expanded != host:
            name = expanded + name[len(host):]
            host = expanded
        planets.add(name)
        ids = "|".join(filter(None,[r["tic_id"],r["gaia_dr3_id"]]))
        sky = {"Distance":number(float(r["sy_dist"])*3.26156,"ly") if r["sy_dist"] else "",
               "RA":number(r["ra"],"°"),"Dec":number(r["dec"],"°")}
        if host not in stars:
            stars[host] = add(host,"Stars","Planet host",{
                "Spectral class":r["st_spectype"],"Temperature":number(r["st_teff"],"K"),
                "Mass":number(r["st_mass"],"M☉"),"Radius":number(r["st_rad"],"R☉"),**sky},
                ids,source="NASA · PSCompPars")
        aliases = [stars[host]["aliases"], ids]
        if host != r["hostname"]:
            aliases.append(r["hostname"])
        stars[host]["aliases"]="|".join(dict.fromkeys(filter(None,"|".join(aliases).split("|"))))
        add(name,"Planets","Confirmed exoplanet",{
            "Orbital period":number(r["pl_orbper"],"d"),"Orbit":number(r["pl_orbsmax"],"AU"),
            "Radius":number(r["pl_rade"],"R⊕"),"Mass estimate":number(r["pl_bmasse"],"M⊕"),
            "Mass basis":r["pl_bmassprov"],"Equilibrium temp":number(r["pl_eqt"],"K"),
            "Detection":r["discoverymethod"],"Discovery year":r["disc_year"],
            "Facility":r["disc_facility"],**sky},ids+"|"+r["pl_name"] if name!=r["pl_name"] else ids,host,"NASA · PSCompPars")

    for r in rows("planets_catalog"):
        if r["System_Type"] != "Solar System" and r["Name"] not in planets:
            add(r["Name"],"Planets",r["Planet_Type"],{"Detection":r["Discovery_Method"]},
                host=r["Host_Star"],note=r["Notes"])

    statuses = dict(APC="Ambiguous candidate",PC="Planet candidate",CP="Confirmed planet",
                    KP="Known planet",FA="False alarm",FP="False positive")
    for table in ("toi","cumulative"):
        for r in rows(table):
            tess = table=="toi"
            name = "TOI-"+r["toi"] if tess else r["kepoi_name"]
            status = statuses.get(r.get("tfopwg_disp"),r.get("tfopwg_disp") or "Unclassified") if tess else r["koi_disposition"].title()
            alias = "TIC "+r["tid"] if tess else "KIC "+r["kepid"]+"|"+r["kepler_name"]+"|KOI-"+name[1:].lstrip("0")
            add(name,"Detections",status,{
                "Survey":"TESS" if tess else "Kepler","Identifier":alias.split("|")[0],
                "Planet name":r.get("kepler_name"),"Period":number(r.get("pl_orbper",r.get("koi_period")),"d"),
                "Radius":number(r.get("pl_rade",r.get("koi_prad")),"R⊕"),
                "Equilibrium temp":number(r.get("pl_eqt",r.get("koi_teq")),"K"),
                "RA":number(r["ra"],"°"),"Dec":number(r["dec"],"°")},alias,
                source="NASA · TESS TOI" if tess else "NASA · Kepler KOI")

    types = dict(G="Galaxy",OCl="Open cluster",GCl="Globular cluster",PN="Planetary nebula",
                 Neb="Nebula",HII="H II region",GPair="Galaxy pair",GGroup="Galaxy group",
                 GTrpl="Galaxy triplet",Dup="Duplicate record",SNR="Supernova remnant",
                 RfN="Reflection nebula",EmN="Emission nebula",NonEx="Nonexistent object",
                 **{"*":"Star","**":"Double star","*Ass":"Stellar association","Cl+N":"Cluster and nebula"})
    for r in rows("NGC"):
        name = re.sub(r"^(NGC|IC)0*(?=\d)",r"\1 ",r["Name"])
        m = str(int(r["M"])) if r["M"] else ""
        alias = [r["Name"],*r["Identifiers"].split(","),*r["Common names"].split(",")]
        if m:
            alias.extend(["M"+m,"Messier "+m])
        add(name,"Deep sky",types.get(r["Type"],r["Type"]),{
            "Messier":"M"+m if m else "", "Constellation":r["Const"],"RA":r["RA"],"Dec":r["Dec"],
            "Visual magnitude":r["V-Mag"],"Morphology":r["Hubble"],"Redshift":r["Redshift"]},
            "|".join(filter(None,alias)),source="OpenNGC",note=r["Common names"])
    with gzip.open(small_bodies.TARGET, "rt") as stream:
        objects = json.load(stream)
    for row in objects["data"]:
        r = dict(zip(objects["fields"], row))
        full = r["full_name"].strip()
        aliases = [r["pdes"],r["name"],*re.findall(r"\(([^)]+)\)",full)]
        if r["name"]:
            aliases.append(r["pdes"]+" "+r["name"])
        if "Oumuamua" in full:
            aliases.append("1I")
        if "Halley" == r["name"]:
            aliases.append("Halley's Comet")
        kind = "Comet" if r["kind"].startswith("c") else "Asteroid"
        if r["class"] == "TNO":
            kind = "Trans-Neptunian object"
        elif r["neo"]=="Y":
            kind = "Near-Earth " + kind.lower()
        add(full,"Objects",kind,{
            "Designation":r["pdes"],"Orbit class":r["class"],
            "Diameter":number(r["diameter"],"km"),"Rotation":number(r["rot_per"],"h"),
            "Orbital period":number(r["per"],"d"),"Semi-major axis":number(r["a"],"AU"),
            "Eccentricity":r["e"],"Inclination":number(r["i"],"°"),
            "Perihelion":number(r["q"],"AU"),"Epoch (JD)":r["epoch"]},
            "|".join(dict.fromkeys(filter(None,aliases))),source="NASA / JPL · SBDB")
    return result


def console(portable=False, voice_service=None):
    payload = json.dumps(records(),ensure_ascii=False,separators=(",",":")).encode()
    html = (ROOT/"console.html").read_text(encoding="utf-8-sig").replace(
        "__CATALOG__",base64.b64encode(gzip.compress(payload,compresslevel=3)).decode())
    sky = {r["Name"]:[float(r["Gal_Lon_deg"]),float(r["Gal_Lat_deg"])] for r in rows("stars_catalog")}
    script = (ROOT/"star_map.js").read_text(encoding="utf8")
    html = html.replace("__STAR_MAP__",script.replace("__REFERENCE_SKY__",json.dumps(sky).replace("<", r"\u003c")))
    html = html.replace("__READOUT__",(ROOT/"readout.js").read_text(encoding="utf8"))
    html = html.replace("__VOICE_SERVICE__",json.dumps(None if portable else voice_service))
    html = html.replace("__BOOT_SCREEN__",(ROOT/"loading.html").read_text(encoding="utf8"))
    if portable:
        html = html.replace("?analysis=1","https://github.com/Voidveil/AstrometricsLab").replace("Analysis ↗","Full app ↗")
        html = html.replace("?updates=1","https://github.com/Voidveil/AstrometricsLab/releases/latest")
    return html


if __name__ == "__main__":
    (ROOT/"AstrometricsLab.html").write_text(console(portable=True), encoding="utf-8", newline="\n")
