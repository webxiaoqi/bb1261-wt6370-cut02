"""Read-only mechanical rig inspection. Perturb only an unsaved in-memory scene, without writing any .blend."""
import bpy,sys,math,json,csv,hashlib
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:];r=Path(args[0]).resolve();out=Path(args[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
D=math.degrees
def curves(o):
    ad=o.animation_data
    if ad and ad.action:
        for l in ad.action.layers:
            for st in l.strips:
                for b in st.channelbags:yield from b.fcurves
def ancestry(o):
    an=[]
    while o is not None:
        an.append(o.name);o=o.parent
    return list(reversed(an))
def run(rel,mid):
    f=r/'01_project'/rel
    first=hashlib.sha256(f.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.frame_set(mid)
    O=s.objects
    arm=[o for o in O if o.type=='ARMATURE']
    assert len(arm)==1 and arm[0].name=='RIG | Drive'
    rig=arm[0];p=rig.pose.bones['DRIVE']
    assert len(rig.data.bones)==1 and p.parent is None
    fc=list(curves(rig))
    assert len(fc)==1 and fc[0].array_index==1
    path=fc[0].data_path
    points=[{'frame':int(k.co.x),'degrees':round(D(k.co.y),6),'interpolation':k.interpolation,'handle_L_frame_deg':[k.handle_left.x,D(k.handle_left.y)],'handle_R_frame_deg':[k.handle_right.x,D(k.handle_right.y)]} for k in fc[0].keyframe_points]
    drivers=[]
    for obj in list(O):
        if not obj.animation_data:continue
        for c in obj.animation_data.drivers:
            dr=c.driver
            for v in dr.variables:
                for tar in v.targets:
                    if tar.id==rig:
                        assert tar.data_path==path+'[1]' and dr.is_valid and c.array_index==1
                        drivers.append(dict(driven=obj.name,field=c.data_path,array_index=c.array_index,method=dr.type,variable=v.type,source=tar.id.name,channel=tar.data_path))
    tracked=[O[n] for n in ['Main drive','Drive shaft','Rotor carrier','Hub core','Pitch axis 1','Pitch axis 2','Pitch axis 3','Aerofoil 1','Aerofoil 2','Aerofoil 3','Spinner'] if O.get(n)]
    print(rel,[(i['frame'],i['degrees'],i['interpolation']) for i in points],[(d['driven'],d['method']) for d in drivers],flush=True)
    print('CHAINS',[ancestry(o) for o in tracked],flush=True)
    samples=[]
    low=552 if mid==600 else 1
    for no in range(low,s.frame_end+1):
        s.frame_set(no)
        val=p.rotation_euler.y
        turn=O['Rotor carrier'].rotation_euler.y
        sh=O['Main drive'].rotation_euler.y if 'Main drive' in O else None
        diff=max(abs(val-turn),abs(val-sh) if sh is not None else 0)
        assert diff<=1.e-6
        samples.append([rel,no,no if mid==600 else no+552,val,turn,sh,diff])
    s.frame_set(mid)
    item={'project':rel,'sha256':first,'armature':rig.name,'bone_count':len(rig.data.bones),'name':p.name,'parent':None,'rotation_mode':p.rotation_mode,'location_locks':list(p.lock_location),'rotation_locks_xyz':list(p.lock_rotation),'scale_locks':list(p.lock_scale),'action':rig.animation_data.action.name,'curve':path,'array_index':1,'points':points,'drivers':drivers,'original_test_frame':mid,'original_angle_deg':D(p.rotation_euler.y),'max_sync_error_rad':max(x[-1] for x in samples),'checked_frames':len(samples),'rig_space_head':list(p.bone.head_local),'rig_space_tail':list(p.bone.tail_local)}
    assert abs(item['original_angle_deg']-86.25)<.0001
    before={o.name:o.matrix_world.copy() for o in tracked}
    # This free offset is tested in memory only. No simulation or cache rebake, and no save.
    fc[0].mute=True
    v=p.rotation_euler.y
    p.rotation_euler.y=v+math.radians(10)
    rig.update_tag(refresh={'OBJECT'})
    bpy.context.view_layer.update()
    check=[]
    for o in tracked:
        m0=before[o.name];m1=o.matrix_world.copy()
        shift=(m1.translation-m0.translation).length
        angle=abs(D(m0.to_quaternion().rotation_difference(m1.to_quaternion()).angle))%360
        if angle>180:angle=360-angle
        check.append(dict(node=o.name,parents_and_node=ancestry(o),world_rotation_change_deg=angle,world_origin_travel_BU=shift))
    print('PROBE',D(p.rotation_euler.y),[(x['node'],round(x['world_rotation_change_deg'],5)) for x in check],flush=True)
    assert all(abs(x['world_rotation_change_deg']-10)<.002 for x in check)
    assert all(any(x['node']==f'Aerofoil {i}' for x in check) for i in range(1,4))
    item['probe']={'unsaved_pose_delta_degrees':10,'after_deg':D(p.rotation_euler.y),'results':check,'scope':'Muted the keyed DRIVE rotation temporarily in memory. Compared object world orientation. No fluid rebake, no save to source.'}
    assert hashlib.sha256(f.read_bytes()).hexdigest()==first
    return item,samples
a,ar=run('WT6370.blend',600)
b,br=run('B_Rotor_flow.blend',48)
assert len(ar)==121 and len(br)==120
assert all(x[3:5]==y[3:5] for x,y in zip(ar[1:],br))
result={'rig_tests':[a,b],'notes':'A_Anchor_seating uses rigid bodies and sliders, without an armature. The control bone is for the drive only. The other assembly parts are keyed as objects. Neither skin deformation nor a fluid-driven shaft is claimed.'}
(out/'drive_probe.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
with (out/'drive_motion.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['scene','source_frame','assembly_frame','bone_rad','carrier_rad','main_drive_rad','max_error_rad']);w.writerows(ar+br)
print('DRIVE_OK',len(ar),len(br))
