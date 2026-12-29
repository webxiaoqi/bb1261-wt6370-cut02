"""Non-destructive CUT02 creation from WT6370, A_Anchor_seating and B_Rotor_flow in one existing source folder.
Blender 5.3.1, input folder should contain 01_project and 03_cache/air. Output already has the same cache plus WT6370.blend.
The shot of the shaft renders a matched border on a 2880 x 1620 virtual film, sampled directly at output density.
"""
from pathlib import Path
import bpy,os,sys,json,math,hashlib
old,out=[Path(i).resolve() for i in sys.argv[sys.argv.index('--')+1:][:2]]
assert old!=out
bpy.context.preferences.filepaths.save_version=0
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    return bpy.context.scene
def chk(s,k,root):
    assert s.render.fps==24 and s.render.fps_base==1 and s.render.image_settings.color_depth=='16'
    if k=='A':assert s.rigidbody_world.point_cache.is_baked
    if k=='B':
        dom=next(m.domain_settings for ob in s.objects for m in ob.modifiers if m.type=='FLUID' and m.fluid_type=='DOMAIN')
        assert dom.has_cache_baked_data and dom.resolution_max==112
        assert dom.cache_directory.startswith('//') and Path(bpy.path.abspath(dom.cache_directory)).resolve()==root/'03_cache/air'
        assert len(list((root/'03_cache/air').rglob('*.vdb')))==120
    assert not bpy.data.libraries
for label,mode,src,dst in [('Ground contact','A','A_Anchor_seating.blend','A_Anchor_seating.blend'),('Rotor and flow','B','B_Rotor_flow.blend','B_Rotor_flow.blend'),('Drive shaft detail','shaft','WT6370.blend','C_Shaft_detail.blend')]:
    inp=old/'01_project'/src;target=out/'01_project'/dst
    assert not target.exists(),target
    h=digest(inp);s=open_scene(inp);chk(s,mode,old)
    s.name=mode+'   /   '+label+'   /   CUT02'
    s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
    s.render.pixel_aspect_x=1;s.render.pixel_aspect_y=1
    s.render.use_stamp_filename=False;s.render.use_stamp_date=False;s.render.use_stamp_render_time=False
    s.render.use_overwrite=False;s.render.use_placeholder=False
    s.render.threads_mode='FIXED';s.render.threads=8
    s.render.filepath='//../04_render/'+mode+'/f_'
    s['CUT02']='Native sampling for 1920 x 1080 output. 24 fps. RGB16 PNG.'
    if mode=='shaft':
        s.render.resolution_x=2880;s.render.resolution_y=1620
        s.render.use_border=True;s.render.use_crop_to_border=True
        s.render.border_min_x=0;s.render.border_max_x=1920.0001/2880
        s.render.border_min_y=270.0001/1620;s.render.border_max_y=1350.0001/1620
        s.frame_start=317;s.frame_end=349;s.frame_set(333)
        s.camera.name='C  /  Matched shaft detail'
        s['Framing']='Render border (0,270) to (1920,1350) on a 2880x1620 film. Outputs native 1920x1080 from geometry.'
    if mode=='A':s.frame_set(58)
    if mode=='B':s.frame_set(60)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)
    assert h==digest(inp)
    s=open_scene(target);chk(s,mode,out)
    assert Path(bpy.path.abspath(s.render.filepath)).resolve().is_relative_to(out)
    print('SAVED',mode,digest(target),s.frame_start,s.frame_end,s.render.resolution_x,s.render.resolution_y,s.cycles.samples,flush=True)

