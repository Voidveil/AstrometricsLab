"""Client-side Plotly focus controls for the two local analysis maps."""
import json
from html import escape
from plotly.io import to_html


def focus_map(fig, trace_index, is_3d=False):
    stars = fig.data[trace_index]
    options = "".join(f'<option value="{i}">{escape(str(name))}</option>'
                      for i,name in enumerate(stars.text))
    # Keep a small numeric copy independent of Plotly 6 binary array encoding.
    axes = ("x","y","z") if is_3d else ("lon","lat")
    coords = {a:list(map(float,getattr(stars,a))) for a in axes}
    stars.mode = "markers"
    stars.marker.size = 9 if is_3d else 11
    script = """
const graph=document.getElementById('{plot_id}')
const index=TRACE_INDEX
const stars={...graph.data[index], ...COORDS}, pick=document.querySelector('select')
const status=document.querySelector('output'), spatial=stars.type==='scatter3d'
const original=stars.marker.color
const initial=JSON.parse(JSON.stringify(graph.layout))
function focusStar(i){
  const active=i>=0
  pick.value=String(i)
  const name=active?stars.text[i]:''
  status.textContent=active ? 'Focused on '+name : 'Click a star or choose a target'
  const colors=stars.text.map((_,j)=>j===i?'#ffb45c':'#80d4ff')
  const sizes=stars.text.map((_,j)=>j===i?16:spatial?7:11)
  const labels=stars.text.map((_,j)=>j===i?name:'')
  const update={
    'marker.color':[active?colors:original],'marker.size':[sizes],
    'mode':active?'markers+text':'markers','texttemplate':[labels]
  }
  const layout={}
  if(spatial){
    const axes=['x','y','z']
    const distances=active?stars.x.map((_,j)=>Math.hypot(...axes.map(a=>stars[a][i]-stars[a][j]))).sort((a,b)=>a-b):[]
    const radius=active?Math.max(1,distances[Math.min(4,distances.length-1)]*1.2):0
    for(const a of axes){
      const start=initial.scene[a+'axis'].range
      layout['scene.'+a+'axis.autorange']=!active&&!start
      layout['scene.'+a+'axis.range']=active?[stars[a][i]-radius,stars[a][i]+radius]:start||null
    }
    layout['scene.camera']={eye:{x:1.25,y:1.25,z:1.25},center:{x:0,y:0,z:0},up:{x:0,y:0,z:1}}
  }else{
    layout['geo.center']={lon:active?stars.lon[i]:0,lat:active?stars.lat[i]:0}
    layout['geo.projection.scale']=active?3:1
    update['marker.showscale']=!active
  }
  Plotly.update(graph,update,layout,[index])
}
// Allow Plotly to finish dispatching the WebGL click before changing the scene.
graph.on('plotly_click',event=>{
  const point=event.points.find(p=>p.curveNumber===index)
  if(point)setTimeout(()=>focusStar(point.pointNumber),0)
})
pick.onchange=()=>focusStar(Number(pick.value))
document.querySelector('button').onclick=()=>focusStar(-1)
""".replace("TRACE_INDEX",str(trace_index)).replace("COORDS", json.dumps(coords,allow_nan=False))
    plot = to_html(fig, full_html=False, include_plotlyjs=True, post_script=script,
                   config=dict(responsive=True, displaylogo=False, scrollZoom=True,
                               modeBarButtonsToRemove=["resetCameraDefault3d","resetCameraLastSave3d","resetGeo"]))
    return f'''<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#0a0e1a;color:#b3e6ff;font:14px system-ui}}
header{{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:8px}}
select,button{{background:#b4c5ff;border:none;border-radius:20px;font:600 14px system-ui;padding:8px 13px;color:#080e19;cursor:pointer}}
button{{background:#ffba65}}
</style><header><select aria-label="Focus target"><option value="-1">All targets</option>{options}</select>
<button>Reset view</button><output>Click a star or choose a target</output></header>{plot}'''
