"""Read the delivered B project and evaluate the actual cached fluid fields.
Blender -b --factory-startup --disable-autoexec -P audit_air.py -- ROOT OUTPUT [--arrays] [--sample]
The optional --arrays switch writes compressed fields for paired comparison. Use an external work folder.
"""
import bpy, os, hashlib, re, numpy as np, sys, math, csv, json, time
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
root,out=[Path(x).resolve() for x in args[:2]]
out.mkdir(exist_ok=True,parents=True)
def report(p,o):
    (out/p).write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def rows(p,head,rs):
    with (out/p).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(head);w.writerows(rs)
bpy.ops.wm.open_mainfile(filepath=str(root/'01_project'/'B_Rotor_flow.blend'),use_scripts=False,load_ui=False)
s=bpy.context.scene
o=bpy.data.objects
domain=o['AIR   /   gas domain']
ds=domain.modifiers[-1].domain_settings
folder=Path(bpy.path.abspath(ds.cache_directory)).resolve()
assert ds.cache_directory.startswith('//') and folder==(root/'03_cache'/'air').resolve()
assert ds.has_cache_baked_data and ds.domain_type=='GAS'
expected={}
with (root/'02_assets'/'source_motion.csv').open('r',encoding='utf-8-sig') as fd:
    for d in csv.DictReader(fd):expected[int(d['frame'])]=float(d['angle_rad'])
fr=[1,7,18,29,39,54,64,s.frame_end] if '--sample' in args else list(range(1,s.frame_end+1))
T=time.perf_counter()
idx=0
obs=[];flow=[]
for item in s.objects:
    for md in item.modifiers:
        if md.type=='FLUID' and md.fluid_type=='EFFECTOR':
            ef=md.effector_settings;obs.append([item.name,ef.effector_type,ef.surface_distance,ef.subframes,ef.velocity_factor,ef.use_effector])
        if md.type=='FLUID' and md.fluid_type=='FLOW':flow.append(md.flow_settings)
obs.sort()
assert len(flow)==1
ff=flow[0]
flowparams={'velocity_xyz':list(ff.velocity_coord),'density':ff.density,'temperature':ff.temperature,'behavior':ff.flow_behavior,'type':ff.flow_type,'surface_distance':ff.surface_distance,'initial_velocity':ff.use_initial_velocity}
details=[]
def put(group,name,value,units=''):
    details.append([group,name,value,units])
def props(group,obj,fields):
    for name in fields.split():
        if not hasattr(obj,name):continue
        val=getattr(obj,name)
        if hasattr(val,'__len__') and not isinstance(val,str):val=' '.join(format(x,'.9g') if isinstance(x,(float,int)) else str(x) for x in val)
        put(group,name,val)
put('scene','Blender',bpy.app.version_string)
put('scene','fps',s.render.fps)
put('scene','units','1 BU = 1 m in the animation study. R05 physical scale is not used for predictions.')
put('scene','simulation','prescribed moving solids, one-way Mantaflow gas')
put('domain','dimensions',list(domain.dimensions),'BU')
put('domain','center',list(domain.location),'BU')
put('domain','cell_width',domain.dimensions.x/ds.resolution_max,'BU')
put('domain','cache_path',ds.cache_directory.replace(chr(92),'/'))
put('domain','liquid_viscosity','N/A - passive gas tracer, no liquid mesh')
put('domain','liquid_mesh','N/A - OpenVDB voxel gas')
props('domain',ds,'domain_type resolution_max cache_type cache_frame_start cache_frame_end cache_data_format cache_resumable openvdb_cache_compress_type use_noise use_adaptive_domain use_adaptive_timesteps time_scale timesteps_min timesteps_max cfl_condition alpha beta vorticity use_dissolve_smoke dissolve_speed use_collision_border_left use_collision_border_right use_collision_border_bottom use_collision_border_top use_collision_border_front use_collision_border_back use_guide')
props('field_weights',ds.effector_weights,'all gravity wind')
put('inlet','channels',7)
put('inlet','center',list(o['Inlet  /  seven parallel tracers'].location),'BU')
props('inlet',ff,'flow_type flow_behavior flow_source surface_distance use_initial_velocity velocity_factor velocity_coord velocity_normal velocity_random density temperature subframes use_absolute volume_density')
wind=o['Wind   /   +Y']
props('wind',wind.field,'type strength flow noise seed use_min_distance use_max_distance')
put('wind','direction','+Y')
put('wind','strength_units','Blender field strength, not a measured wind velocity')
put('rotor','driver','RIG | Drive / DRIVE local Y')
put('rotor','sample_map','simulation frame f corresponds to R05 frame 552 + f')
put('rotor','limits','Geometric obstacle coupling. No aerodynamic torque feedback, pressure certification or production power curve.')
for nm,ty,dist,sf,vf,enabled in obs:
    put(nm,'effector_type',ty)
    put(nm,'surface_distance',dist)
    put(nm,'subframes',sf)
    put(nm,'velocity_factor',vf)
    put(nm,'enabled',enabled)
rows('fluid.csv',['component','field','value','unit_or_note'],details)
measure=[]
for f in fr:
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    ed=domain.evaluated_get(dg).modifiers[-1].domain_settings
    nx,ny,nz=res=tuple(ed.domain_resolution)
    assert nx==ny==nz==ds.resolution_max
    density=np.asarray(ed.density_grid,dtype=np.float32).reshape((nz,ny,nx))
    assert np.isfinite(density).all()
    mask=density>1.e-5
    maxrho=float(density.max())
    total=float(density.sum(dtype=np.float64))
    centers=(np.arange(ny)+.5)/ny*domain.dimensions.y+domain.location.y-.5*domain.dimensions.y
    # Blender's density array has x contiguous, then y, then z.
    layers=density.sum(axis=(0,2),dtype=np.float64)
    up=centers<-1.6;down=centers>-.55;near=(centers>=-1.6)&(centers<=-.55)
    if '--arrays' in args:
        np.savez_compressed(out/f'rho_{f:04d}.npz',rho=density,y=centers)
    ref=expected[f]
    angle=o['Rotor carrier'].rotation_euler.y
    shaft=o['Main drive'].rotation_euler.y
    valid=all(d.driver.is_valid for x in [o['Main drive'],o['Rotor carrier']] for d in x.animation_data.drivers)
    assert valid and abs(angle-shaft)<1e-5
    vdb=folder/'data'/f'fluid_data_{f:04d}.vdb'
    cfg=folder/'config'/f'config_{f:04d}.uni'
    assert vdb.is_file() and cfg.is_file()
    measure.append([f,552+f,angle,abs(angle-ref),valid,maxrho,int(mask.sum()),total,float(layers[up].sum()),float(layers[near].sum()),float(layers[down].sum()),hashlib.sha256(density.tobytes()).hexdigest(),vdb.stat().st_size])
    if f%15==0 or '--sample' in args:print('FIELD',f,[round(float(x),5) for x in measure[-1][3:11]],round(time.perf_counter()-T,1),flush=True)
rows('B_fields.csv',['frame','R05_frame','angle_rad','source_difference_rad','driver_valid','max_density','cells_above_1e-5','density_sum','sum_Y_below_-1.60','sum_near_rotor','sum_Y_above_-0.55','density_f32_sha256','vdb_bytes'],measure)
rows('B_boundaries.csv',['name','effector','surface_distance','subframes','velocity_factor','active'],obs)
result=dict(source_frames=[min(fr)+552,max(fr)+552],frames_checked=len(fr),grid=list(res),cache_directory=ds.cache_directory,baked=bool(ds.has_cache_baked_data),first_nonzero=next((r[0] for r in measure if r[6]>0),None),nonzero_frames=sum(r[6]>0 for r in measure),first_downstream_above_one=next((r[0] for r in measure if r[10]>1),None),num_distinct_densities=len(set(r[11] for r in measure)),peak_density=max(r[5] for r in measure),max_active_cells=max(r[6] for r in measure),max_angle_error_rad=max(r[3] for r in measure),boundaries=len(obs),flow=flowparams,wind_strength=o['Wind   /   +Y'].field.strength,title='Prescribed rotor motion, passive tracer. Density sums are diagnostics, not a measurement of air mass or energy.')
report('B_check.json',result)
print('AIR',json.dumps(result),flush=True)
assert result['max_angle_error_rad']<.00001 and result['num_distinct_densities']==len(fr) and result['first_downstream_above_one'] is not None

