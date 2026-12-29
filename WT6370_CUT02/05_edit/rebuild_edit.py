"""Assemble a separate, frame-accurate 24 fps edit. Run with Blender 5.3.1 Video_Editing template."""
from pathlib import Path
import bpy, sys, json, csv, os, struct
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
edit=root/'05_edit'
save=edit/'WT6370_CUT02.blend'
assert not save.exists(),'Refusing to replace a saved edit'
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.name='BB1261   /   Assembly and flow   /   CUT02'
s.frame_start=1;s.frame_end=672
s.render.fps=24;s.render.fps_base=1
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.pixel_aspect_x=1;s.render.pixel_aspect_y=1
s.render.use_sequencer=True;s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16';s.render.image_settings.compression=16
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
s.render.filepath='//../04_render/edit/f_'
s.render.use_overwrite=False
s.render.use_file_extension=True
s.render.use_placeholder=False
s.render.use_stamp=False;s.render.dither_intensity=0.0
s.render.use_stamp_filename=False;s.render.use_stamp_date=False;s.render.use_stamp_render_time=False
s.sequencer_colorspace_settings.name='sRGB'
se=s.sequence_editor or s.sequence_editor_create()
assert not len(se.strips)
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
cuts=[
    ('01','Plate','地脚法兰下落','shot_01',1,22,1,'fit',1,'COLOR_05'),
    ('02','Gravity','导向下落与接触','A',4,114,2,'fit',2,'COLOR_02'),
    ('03','Rise','塔段上升、机舱与传动件组装','shot_01',79,316,1,'fit',1,'COLOR_05'),
    ('04','Shaft','传动轴穿入支承特写','shaft',317,349,1,'detail',3,'COLOR_04'),
    ('05','Rotor','机舱闭合、叶根与三叶片、整流罩','shot_01',350,552,1,'fit',1,'COLOR_05'),
    ('06','Trace','示踪气体越过旋转叶轮','B',1,84,1,'fit',4,'COLOR_06'),
    ('07','Whole','整机运转全景','shot_01',637,672,1,'fit',1,'COLOR_05')]
info={'shaft':('C_Shaft_detail.blend','C  /  Matched shaft detail'),'shot_01':('WT6370.blend','A | Continuous orbit'),'A':('A_Anchor_seating.blend','Assembly  /  guided descent'),'B':('B_Rotor_flow.blend','Flow  /  traverse')}
markers=['01  Base','02  Gravity x2','03  Assembly','04  Shaft','05  Rotor','06  Tracer','07  Whole']
edl=[];timeline=[];head=1
for idx,(key,label,text,src,first,last,step,crop,chan,color) in enumerate(cuts):
    directory=root/'04_render'/src
    ns=list(range(first,last+1,step))
    files=[directory/('f_%04d.png'%i) for i in ns]
    for f in files:
        with f.open('rb') as png:
            assert png.read(26)[16:]==struct.pack('>IIBB',1920,1080,16,2),f
    st=se.strips.new_image(name=key+'  /  '+label,filepath=str(files[0]),channel=chan,frame_start=head,fit_method='ORIGINAL')
    for f in files[1:]:st.elements.append(f.name)
    st.directory='//../04_render/'+src+'/'
    st.right_handle=head+len(files)
    st.colorspace_settings.name='sRGB';st.use_float=True;st.use_proxy=False;st.blend_type='REPLACE'
    st.transform.scale_x=st.transform.scale_y=1.0
    st.transform.offset_x=0.0
    st.transform.offset_y=0
    try:st.transform.filter='BOX'
    except Exception:st.transform.filter='BILINEAR'
    st.color_tag=color
    st.select=False
    assert int(st.left_handle)==head and int(st.right_handle)==head+len(ns)
    s.timeline_markers.new(markers[idx],frame=head)
    proj,cam=info[src]
    edl.append(dict(shot=key,start=head,end=head+len(ns)-1,frames=len(ns),fps=24,action=text,source='01_project/'+proj,camera=cam,seq='04_render/'+src+'/f_####.png',source_first=first,source_last=last,step=step,edit=('Native 1920x1080 render border, 1:1' if crop=='detail' else 'Native 1920x1080, 1:1'),transition='cut',output='04_render/edit/S'+key+'/f_####.png',same_frame='08_preview/shots/S'+key+'_check.png',preview='08_preview/shots/S'+key+'.mp4',contact='08_preview/shots/S'+key+'.png'))
    timeline.extend([dict(master=head+i,shot=key,channel=chan,source=src,frame=f,path=files[i].relative_to(root).as_posix(),output='04_render/edit/S'+key+('/f_%04d.png'%(head+i)),original_rotor_frame=(552+f if src=='B' else f if src=='shot_01' and f>=552 else '')) for i,f in enumerate(ns)])
    head+=len(files)
assert head==673 and len(timeline)==672
for rows,p in [(edl,root/'shotlist.csv'),(timeline,edit/'frame_map.csv')]:
    with p.open('w',encoding='utf-8-sig',newline='') as file:
        wr=csv.DictWriter(file,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
for i,tag in enumerate(['01   Orbit','02   Bullet','03   Shaft','04   Mantaflow'],1):
    try:se.channels[i].name=tag
    except Exception:pass
s.frame_set(1)
s['Assembly']='01_project/WT6370.blend'
s['Ground contact']='01_project/A_Anchor_seating.blend'
s['Rotor boundary']='01_project/B_Rotor_flow.blend'
s['Shaft insert']='01_project/C_Shaft_detail.blend'
s['Reference']='05_edit/frame_map.csv'
s['Shot notes']='28s at 24 fps. 4 source scenes. 7 editorial sections. A sampled every 2 frames. B at native rate.'
bpy.ops.wm.save_as_mainfile(filepath=str(save),compress=True,relative_remap=False)
print('EDIT_READY',save.stat().st_size,[(i.name,i.directory,len(i.elements)) for i in se.strips])
