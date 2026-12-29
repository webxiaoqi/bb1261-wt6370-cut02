"""Open four native scenes and the image sequence edit in factory state. Never save inputs."""
from pathlib import Path
import bpy,sys,json,hashlib,math
a=sys.argv[sys.argv.index('--')+1:]
root=Path(a[0]).resolve();out=Path(a[1]).resolve()
assert not out.exists()
out.parent.mkdir(parents=True,exist_ok=True)
results=[]
for file,tag in [('01_project/WT6370.blend','R'),('01_project/C_Shaft_detail.blend','C'),('01_project/A_Anchor_seating.blend','A'),('01_project/B_Rotor_flow.blend','B'),('05_edit/WT6370_CUT02.blend','E')]:
    path=root/file
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    assert s.render.fps==24 and s.render.fps_base==1 and s.frame_start==(317 if tag=='C' else 1)
    assert s.frame_end==(672 if tag in ('R','E') else 349 if tag=='C' else 120)
    assert s.render.resolution_percentage==100 and s.render.image_settings.color_depth=='16'
    if tag=='C':
        assert s.render.use_border and s.render.use_crop_to_border and s.render.resolution_x==2880 and s.render.resolution_y==1620
        sz=[int(s.render.border_max_x*2880)-int(s.render.border_min_x*2880),int(s.render.border_max_y*1620)-int(s.render.border_min_y*1620)]
        assert sz==[1920,1080],sz
    else:assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and not s.render.use_border
    assert s.render.filepath.startswith('//') and Path(bpy.path.abspath(s.render.filepath)).resolve().is_relative_to(root)
    assert len(bpy.data.libraries)==0 and not [t for t in bpy.data.texts if t.use_module]
    missing=[]
    for img in bpy.data.images:
        if img.source in ('FILE','MOVIE','SEQUENCE','TILED') and not img.packed_file:
            p=Path(bpy.path.abspath(img.filepath)).resolve()
            if not (img.filepath.startswith('//') and p.is_relative_to(root) and p.is_file()):missing.append(img.name)
    assert not missing
    assert not [f for f in bpy.data.fonts if f.filepath not in ('','<builtin>') and not f.packed_file]
    info=dict(source=file,output_width=1920,output_height=1080,frame_start=s.frame_start,cropped_at_render=(tag=='C'),hash=hashlib.sha256(path.read_bytes()).hexdigest(),missing_images=missing,libraries=0,frame_end=s.frame_end,version=bpy.app.version_string,render_path=s.render.filepath.replace(chr(92),'/'),autoexec_required=False)
    info.update(scene=s.name,render_engine=s.render.engine if tag!='E' else 'Blender VSE',fps=s.render.fps/s.render.fps_base,percentage=int(s.render.resolution_percentage),canvas=[s.render.resolution_x,s.render.resolution_y],depth=s.render.image_settings.color_depth,format=s.render.image_settings.file_format,color=s.render.image_settings.color_mode,view_transform=s.view_settings.view_transform,look=s.view_settings.look,exposure=s.view_settings.exposure,gamma=s.view_settings.gamma,embedded_images=sum(1 for i in bpy.data.images if i.packed_file),external_fonts=0,broken_drivers=0,zero_user_geometry={k:sum(1 for x in getattr(bpy.data,k) if not x.users) for k in ['meshes','objects','armatures','materials','cameras']})
    assert info['format']=='PNG' and info['color']=='RGB'
    if tag=='C':info['border_px']=[int(s.render.border_min_x*2880),int(s.render.border_min_y*1620),int(s.render.border_max_x*2880),int(s.render.border_max_y*1620)]
    if tag!='E':
        assert s.render.engine=='CYCLES' and s.cycles.samples=={'R':16,'C':16,'A':12,'B':10}[tag]
        info.update(samples=s.cycles.samples,denoising=bool(s.cycles.use_denoising))
        assert s.camera is not None
        cam=[]
        for fr in [s.frame_start,(s.frame_start+s.frame_end)//2,s.frame_end]:
            s.frame_set(fr);cam.append(tuple(s.camera.matrix_world.translation))
            for obj in s.objects:
                if obj.animation_data:
                    assert not [d for d in obj.animation_data.drivers if not d.driver.is_valid],obj.name
        info.update(camera=s.camera.name,animated_check=len(set(cam))==3,objects=len(s.objects))
        assert len(set(cam))==3,cam
    if tag=='A':
        assert s.rigidbody_world.point_cache.is_baked
        info['bullet_cache_frames']=[s.rigidbody_world.point_cache.frame_start,s.rigidbody_world.point_cache.frame_end]
        assert info['bullet_cache_frames']==[1,120]
    if tag=='B':
        dom=next(m.domain_settings for obj in s.objects for m in obj.modifiers if m.type=='FLUID' and m.fluid_type=='DOMAIN')
        assert dom.cache_directory.startswith('//') and Path(bpy.path.abspath(dom.cache_directory)).resolve()==root/'03_cache/air'
        assert dom.has_cache_baked_data
        cnt=len(list((root/'03_cache/air').rglob('*.vdb')))
        assert cnt==120
        info['VDB_count']=cnt;info['gas_grid_max']=dom.resolution_max
    if tag=='E':
        strips=sorted(s.sequence_editor.strips,key=lambda k:k.left_handle)
        assert len(strips)==7 and s.render.use_sequencer
        assert not any(st.mute or st.use_proxy for st in strips)
        assert [(int(st.left_handle),int(st.right_handle)-1) for st in strips]==[(1,22),(23,78),(79,316),(317,349),(350,552),(553,636),(637,672)]
        info.update(source_color=s.sequencer_colorspace_settings.name,dither=s.render.dither_intensity,sections=[dict(name=t.name,first=int(t.left_handle),last=int(t.right_handle)-1,channel=t.channel) for t in strips])
        links=[]
        for st in strips:
            assert st.directory.startswith('//') and st.type=='IMAGE'
            assert st.transform.scale_x==st.transform.scale_y==1 and not st.transform.offset_x and not st.transform.offset_y
            for el in st.elements:
                p=Path(bpy.path.abspath(st.directory))/el.filename
                assert p.is_file() and p.resolve().is_relative_to(root)
                links.append(p)
        assert len(set(links))==len(links)==672
        info['file_references']=len(links)
    results.append(info)
out.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('NATIVE_OK',[(r['source'], r.get('camera')) for r in results])
