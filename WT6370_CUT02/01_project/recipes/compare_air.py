"""Compare two audit_air --arrays outputs using NumPy. Inputs are an active run, the matched --control, and a new report directory."""
import numpy as np
from pathlib import Path
import sys,csv,json,hashlib,base64
active,control,out=[Path(x).resolve() for x in sys.argv[1:4]]
out.mkdir(parents=True,exist_ok=True)
def read(d,n):return json.loads((d/n).read_text(encoding='utf-8-sig'))
def lines(d,n):
    with (d/n).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
a,b=(read(p,'B_check.json') for p in (active,control))
for key in ('grid','frames_checked','flow','wind_strength','cache_directory','source_frames'):assert a[key]==b[key]
a_fields,b_fields=[lines(p,'B_fields.csv') for p in (active,control)]
a_ob,b_ob=[lines(p,'B_boundaries.csv') for p in (active,control)]
excluded=['Aerofoil 1','Aerofoil 2','Aerofoil 3','Spinner cowl']
assert sorted(set(k['name'] for k in a_ob)-set(k['name'] for k in b_ob))==excluded
assert all(x in a_ob for x in b_ob)
aa,bb=[lines(p,'fluid.csv') for p in (active,control)]
assert [x for x in aa if x['component'] not in excluded]==bb
q=a['grid'][0]
plots=[]
def compressed(array,scale):
    # Array is integrated over X, Z increases up. A log transfer function gives a stable common scale.
    values=np.clip(np.log1p(4*array)/np.log1p(4*scale),0,1)
    return base64.b64encode((values[::-1,:]*255+.5).astype('u1').tobytes()).decode('ascii')
def pull(p,n,rec):
    with np.load(p/f'rho_{n:04d}.npz',allow_pickle=False) as src:
        arr=src['rho'];centers=src['y']
    assert rec['density_f32_sha256']==hashlib.sha256(arr.tobytes()).hexdigest()
    assert np.isfinite(arr).all()
    return arr,centers
rr=[]
for f,(row,ref) in enumerate(zip(a_fields,b_fields),1):
    assert row['angle_rad']==ref['angle_rad']
    x,y=pull(active,f,row);z,yy=pull(control,f,ref)
    assert np.array_equal(y,yy)
    diff=np.abs(x-z)
    wake=y>-.55
    rotor=(y>-1.6)&(y<=-.55)
    incoming=y<-1.6
    diff_abs=float(diff.sum(dtype=np.float64))
    wake_mae=float(diff[:,wake,:].mean(dtype=np.float64))
    rotor_mae=float(diff[:,rotor,:].mean(dtype=np.float64))
    upstream_mae=float(diff[:,incoming,:].mean(dtype=np.float64))
    dmax=float(diff.max())
    cells=int((diff>1e-4).sum())
    rr.append([f,552+f,float(row['angle_rad']),float(row['density_sum']),float(ref['density_sum']),diff_abs,wake_mae,rotor_mae,upstream_mae,dmax,cells])
    if f in (1,6,12,18,24,36,48,60,72,84,96,108,120):
        plots.append(dict(f=f,cells=cells,wake=wake_mae,rotor=rotor_mae,angle=float(row['angle_rad']),images=[compressed(r.sum(axis=2,dtype=np.float32),10) for r in [x,z,diff]]))
assert len(rr)==120
with (out/'B_comparison.csv').open('w',encoding='utf-8-sig',newline='') as fd:
    w=csv.writer(fd);w.writerow(['frame','R05_frame','angle_rad','active_density_sum','control_density_sum','sum_abs_density_diff','downstream_mean_abs','rotor_region_mean_abs','upstream_mean_abs','peak_abs','voxels_abs_gt_0.0001']);w.writerows(rr)
summary=dict(paired_frames=len(rr),different_frames=sum(r[10]>0 for r in rr),threshold_abs=1e-4,peak_abs_difference=max(r[9] for r in rr),max_differing_cells=max(r[10] for r in rr),peak_cell_frame=max(rr,key=lambda r:r[10])[0],f60_cells=rr[59][10],f120_cells=rr[-1][10],mean_wake_abs_f60_to_120=float(np.mean([r[6] for r in rr[59:]])),omitted=excluded,retained=[x['name'] for x in b_ob],grid=a['grid'],match_inlet_and_time=True,description='Paired tracer field comparison. Absolute density differences are visual diagnostics, not a performance or pressure estimate.')
(out/'B_comparison.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
print(summary,flush=True)
page=Path(__file__).with_name('flow_template.in').read_text(encoding='utf-8-sig')
(out/'气流对照.html').write_text(page.replace('<!--DATA-->',json.dumps(plots,separators=(',',':'))).replace('<!--N-->',str(q)),encoding='utf8')

