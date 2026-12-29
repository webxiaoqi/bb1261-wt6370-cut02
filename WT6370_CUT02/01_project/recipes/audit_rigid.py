"""Read-only audit of A. Inputs are the project root and an independent result directory. No write into the .blend."""
import bpy, json, math, csv, sys, time
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root,out=[Path(x).resolve() for x in args[:2]]
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'01_project'/'A_Anchor_seating.blend'),load_ui=False,use_scripts=False)
s=bpy.context.scene;O=bpy.data.objects
q=s.rigidbody_world
assert q.point_cache.is_baked
k=[o for o in s.objects if 'stud_index' in o]
k.sort(key=lambda a:(a['stud_index'],a['role']=='nut'))
assert len(k)==32
z=Vector((0,0,1))
def dump(name,cols,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def main():
    active=[]
    exp=[]
    pos={o.name:[] for o in k}
    timeline=[]
    for f in range(1,s.frame_end+1):
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        for o in k:
            p=o.evaluated_get(dg)
            m=p.matrix_world.copy(); axis=(m.to_3x3()@z).normalized()
            xyz=m.translation
            rod=O['Anchor stud %02d'%o['stud_index']].evaluated_get(dg).matrix_world.translation
            drift=math.hypot(xyz.x-rod.x,xyz.y-rod.y)
            tilt=math.atan2(math.hypot(axis.x,axis.y),axis.z)
            dz=xyz.z-o['nominal_z_m']
            radius=.43 if o['role']=='washer' else .36
            height=.06 if o['role']=='washer' else .24
            dev=radius*abs(math.sin(tilt))+height*(1-math.cos(tilt))
            offset=drift+height*math.sin(tilt)
            # worst full thread crest .175 m; washer has a 48-sided .18 bore
            clearance=.18*math.cos(math.pi/48)-.175-offset
            if o['role']=='washer':gap=dz;cgap=dz-dev
            else:
                w=pos['Keeper %02d'%o['stud_index']][-1]
                gap=dz-w[4];cgap=gap-dev-w[7]
            entry=(f,*tuple(xyz),dz,drift,tilt,dev,clearance,gap,cgap,int(p.rigid_body.kinematic))
            pos[o.name].append(entry)
            timeline.append([o.name,*entry])
            if entry[-1]!=(f<int(o['release_frame'])):active.append([o.name,f])
    dump('A_motion.csv',['part','frame','x_m','y_m','z_m','offset_z_m','xy_offset_m','tilt_rad','edge_z_bound_m','radial_reserve_m','axial_gap_m','lower_gap_bound_m','animated'],timeline)
    summary=[]
    for o in k:
        data=pos[o.name];rel=int(o['release_frame'])
        ref=data[-1]
        seat=next((i for i in range(rel,len(data)+1) if all(abs(p[9])<.002 for p in data[i-1:])),None)
        moved=next((p[0] for p in data if data[0][3]-p[3]>.0001),None)
        endrange=max(p[3] for p in data[-5:])-min(p[3] for p in data[-5:])
        summary.append([o.name,rel,moved,seat,min(p[8] for p in data),min(p[9] for p in data),min(p[10] for p in data),max(p[5] for p in data),max(p[6] for p in data),ref[9],math.hypot(ref[4],ref[5]),endrange,ref[10],ref[6]])
    dump('A_contacts.csv',['name','release','first_movement','within_2mm_from_frame','min_bore_margin_m','min_axial_gap_m','min_lower_bound_m','max_xy_m','max_tilt_rad','end_gap_m','end_distance_m','end_5f_range_m','end_lower_bound_m','end_tilt_rad'],summary)
    info={'baked':q.point_cache.is_baked,'embedded':not q.point_cache.use_disk_cache,'release_flag_errors':len(active),'parts':len(k),'all_using_slider':len([o for o in s.objects if o.rigid_body_constraint and o.rigid_body_constraint.type=='SLIDER']),'substeps':q.substeps_per_frame,'solver_iterations':q.solver_iterations,'frames':s.frame_end,'all_settled':all(r[3] for r in summary),'settled_frame_max':max([r[3] for r in summary if r[3]]+[0]),'min_radial_reserve_m':min(r[4] for r in summary),'min_axial_gap_m':min(r[5] for r in summary),'lower_gap_bound_m':min(r[6] for r in summary),'max_xy_drift_m':max(r[7] for r in summary),'max_tilt_rad':max(r[8] for r in summary),'final_gap_abs_max_m':max(abs(r[9]) for r in summary),'max_distance_final_m':max(r[10] for r in summary),'max_final_5f_z_range_m':max(r[11] for r in summary),'max_final_tilt_rad':max(r[13] for r in summary),'max_first_move_lag_frames':max(abs(r[1]-r[2]) for r in summary if r[2]),'all_moved':all(r[2] for r in summary)}
    info['seat_gap_limit_m']=.00005
    info['seat_gap_hold_from']=max([int(r[1]) for r in timeline if abs(r[10])>.00005]+[0])+1
    info['stable_frames']=max(0,s.frame_end+1-info['seat_gap_hold_from'])
    info['max_gap_last14_m']=max(abs(r[10]) for r in timeline if r[1]>s.frame_end-14)
    info['key_channels']=sorted({c.data_path for o in k for l in o.animation_data.action.layers for strip in l.strips for bag in strip.channelbags for c in bag.fcurves})
    info['world_gravity']=list(s.gravity)
    info['split_impulse']=q.use_split_impulse
    info['cache_frames']=[q.point_cache.frame_start,q.point_cache.frame_end]
    info['world_rate']=q.time_scale
    params=[]
    guides=[]
    for ob in sorted(s.objects,key=lambda x:x.name):
        b=ob.rigid_body; c=ob.rigid_body_constraint
        if b:
            params.append([ob.name,ob.parent.name if ob.parent else '',b.type,'contact_pad' if ob.parent and ob.parent.rigid_body and ob.parent.rigid_body.collision_shape=='COMPOUND' else 'body',b.collision_shape,b.mass if ob in k else '',b.mesh_source,b.friction,b.restitution,b.use_margin,b.collision_margin,b.linear_damping,b.angular_damping,b.use_deactivation,ob.get('release_frame',''),q.substeps_per_frame,q.solver_iterations,s.render.fps])
        if c:
            axis=ob.matrix_world.to_3x3()@Vector((1,0,0))
            guides.append([ob.name,c.object1.name,c.object2.name,c.type,c.use_limit_lin_x,c.disable_collisions,c.use_override_solver_iterations,c.solver_iterations,*axis])
    dump('rigid_body.csv',['object','parent','body_type','role','shape','effective_mass_kg','mesh_source','friction','restitution','use_margin','margin_m','linear_damping','angular_damping','use_deactivation','release_frame','substeps','iterations','fps'],params)
    dump('A_sliders.csv',['constraint','stud','part','type','limit_on_local_X','disable_collisions','override_iterations','iterations','axis_x','axis_y','axis_z'],guides)
    info['guide_axis_z_min']=min(z[-1] for z in guides)
    info['passive_count']=sum(o.rigid_body and o.rigid_body.type=='PASSIVE' or False for o in s.objects)
    info['contact_pads']=sum(r[3]=='contact_pad' for r in params)
    (out/'A_check.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    print('RIGID',json.dumps(info))
    assert info['baked'] and info['embedded'] and info['release_flag_errors']==0
    assert info['key_channels']==['rigid_body.kinematic'] and info['guide_axis_z_min']>.99999
    assert len(k)==len(guides)==32 and info['contact_pads']==192 and info['passive_count']==17
    assert info['min_radial_reserve_m']>0 and info['lower_gap_bound_m']>-.0001 and info['max_distance_final_m']<.0001
    assert info['stable_frames']>=12 and info['max_first_move_lag_frames']<=1
if __name__=='__main__':main()

