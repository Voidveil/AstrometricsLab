"""Refresh the offline catalogs. Run with python refresh.py."""
import small_bodies
import math
import csv, io, gzip, urllib.request
from pathlib import Path
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent / 'datasets'
queries = {
    'pscomppars': 'pl_name,hostname,discoverymethod,disc_year,disc_facility,pl_orbper,pl_orbsmax,pl_rade,pl_bmasse,pl_bmassprov,pl_eqt,sy_dist,st_spectype,st_teff,st_rad,st_mass,ra,dec,tic_id,gaia_dr3_id',
    'toi': 'toi,tid,tfopwg_disp,pl_orbper,pl_rade,pl_eqt,ra,dec',
    'cumulative': 'kepoi_name,kepler_name,kepid,koi_disposition,koi_period,koi_prad,koi_teq,ra,dec',
}
def refresh(table):
    if table=="JPL":
        try:
            print("JPL",small_bodies.download())
            return True
        except Exception as exc:
            print("JPL",exc)
            return False
    url = 'https://raw.githubusercontent.com/mattiaverga/OpenNGC/master/database_files/NGC.csv'
    if table in queries:
        url = 'https://exoplanetarchive.ipac.caltech.edu/TAP/sync?' + urlencode(dict(query=f'select {queries[table]} from {table}', format='csv'))
    try:
        with urllib.request.urlopen(url, timeout=100) as f:
            data = f.read()
        rows = list(csv.reader(io.StringIO(data.decode('utf-8-sig')),delimiter=';' if table=='NGC' else ','))
        expected = queries[table].split(',') if table in queries else ['Name','Type','RA','Dec','Const','M','Identifiers','Common names','V-Mag','Hubble','Redshift']
        if len(rows)<4000 or not set(expected).issubset(rows[0]) or any(len(row)!=len(rows[0]) for row in rows):
            raise ValueError("Invalid catalog format")
        numeric = set(expected) & set('pl_orbper pl_orbsmax pl_rade pl_bmasse pl_eqt sy_dist st_teff st_rad st_mass ra dec koi_period koi_prad koi_teq M'.split())
        for key in numeric:
            i = rows[0].index(key)
            convert = int if key == "M" else float
            if any(row[i] and not math.isfinite(convert(row[i])) for row in rows[1:]):
                raise ValueError("Invalid numeric data")
        target = ROOT / (table+'.csv.gz')
        if target.exists():
            with gzip.open(target, "rt", encoding="utf-8-sig") as old:
                if len(rows) < sum(1 for _ in csv.reader(old,delimiter=';' if table=='NGC' else ',')) * .90:
                    raise ValueError("Suspicious drop in record count")
        tmp = target.with_suffix('.tmp')
        tmp.write_bytes(gzip.compress(data))
        tmp.replace(target)
        print(table,len(rows)-1,rows[0],flush=True)
        return True
    except Exception as exc:
        print(table,exc,exc.read()[:500] if hasattr(exc,'read') else '',flush=True)
        return False
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        raise SystemExit(0 if all(list(pool.map(refresh,[*queries,'NGC','JPL']))) else 1)
