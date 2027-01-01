"""Download named asteroids, comets and near-Earth objects from JPL."""
import gzip
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from pathlib import Path

TARGET = Path(__file__).resolve().parent / "datasets" / "jpl.json.gz"
FIELDS = "full_name,pdes,name,kind,class,neo,diameter,rot_per,per,a,e,i,q,epoch"

def download():
    params = {"fields":FIELDS,"sb-cdata":'{"OR":["name|DF","kind|EQ|cn","kind|EQ|cu","neo|EQ|Y","class|EQ|HYA","class|EQ|HYP"]}'}
    with urlopen("https://ssd-api.jpl.nasa.gov/sbdb_query.api?"+urlencode(params), timeout=150) as response:
        raw = response.read()
    result = json.loads(raw)
    if (result['fields'] != FIELDS.split(',') or len(result['data']) < 25000
            or len(result['data']) != int(result['count'])
            or any(len(row)!=len(result['fields']) for row in result['data'])):
        raise ValueError("Incomplete JPL response")
    for row in result['data']:
        if not row[0] or not row[1] or not row[3]:
            raise ValueError("Missing small-body designation")
        for value in row[6:]:
            if value:
                float(value)
    if TARGET.exists():
        with gzip.open(TARGET, 'rt') as old:
            if len(result['data']) < int(json.load(old)['count']) * .9:
                raise ValueError('Suspicious drop in record count')
    tmp = TARGET.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(raw))
    tmp.replace(TARGET)
    return len(result['data'])

if __name__=="__main__":
    print(download())
