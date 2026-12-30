"""Camera-space replacement on actual surfaces in a disposable Blender process."""
import bpy as b, json, sys, math, time
from pathlib import Path
cfg_path,destination=sys.argv[sys.argv.index('--')+1:]
c=json.loads(Path(cfg_path).read_text(encoding='utf8')); out=Path(destination)
s=b.context.scene
s.frame_set(c['frame'])
s.camera=s.objects[c['camera']]
b.context.view_layer.update()
cam=s.camera; data=cam.data
o=c['occlusion'];t=o['targets'];glass=set(o['transparent_materials'])
if data.type not in ('PERSP','ORTHO') or data.dof.use_dof or s.render.use_motion_blur:
 raise ValueError('需无景深、无运动模糊的透视或正交相机')
view=dict(name=cam.name,frame=s.frame_current,matrix=[list(row) for row in cam.matrix_world],lens=data.lens,sensor=data.sensor_width,near=data.clip_start,far=data.clip_end,shift=[data.shift_x,data.shift_y],type=data.type,fit=data.sensor_fit,aspect=[s.render.pixel_aspect_x,s.render.pixel_aspect_y],size=[c['width'],c['height']])
if data.type=='ORTHO':view['ortho_scale']=data.ortho_scale
if 'assets' in c:
 reg=o['registration']
 def eq(x,y):
  if isinstance(x,list):return isinstance(y,list) and len(x)==len(y) and all(eq(a,z) for a,z in zip(x,y))
  if isinstance(x,float):return math.isclose(x,y,rel_tol=1e-6,abs_tol=1e-5)
  return x==y
 for k,v in view.items():
  if not eq(v,reg.get(k)):raise ValueError('相机登记与模型不一致 '+k+' 应为 '+str(v))
for name in c['editable']:
 if name not in s.objects:raise ValueError('授权对象不存在 '+name)
for name,mats in t.items():
 obj=s.objects[name]
 if obj.type!='MESH' or obj.hide_render or not obj.visible_camera:raise ValueError('目标必须为启用相机可见的网格 '+name)
 avail={slot.material.name for slot in obj.material_slots if slot.material}
 if not set(mats)<=avail:raise ValueError('目标材质与对象不符 '+name)
if glass-{m.name for m in b.data.materials}:raise ValueError('透明穿透材质名称不匹配')
r=s.render;r.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=1
s.cycles.use_denoising=False;s.cycles.max_bounces=0;s.cycles.transparent_max_bounces=12
r.use_compositing=False;r.use_sequencer=False;r.use_border=False;r.film_transparent=False;r.filter_size=.04
r.resolution_percentage=100;r.resolution_x=c['width'];r.resolution_y=c['height']
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
v=s.view_settings;v.view_transform='Standard';v.look='None';v.exposure=0;v.gamma=1
if hasattr(v,'use_white_balance'):v.use_white_balance=False
v.use_curve_mapping=False;r.dither_intensity=0
s.world=b.data.worlds.new('E16 black');s.world.color=(0,0,0)
def make(kind):
 m=b.data.materials.new('E16 '+kind);m.use_nodes=True
 nt=m.node_tree;nt.nodes.clear();nd=nt.nodes.new;link=nt.links.new
 n=nd('ShaderNodeBsdfTransparent' if kind=='pass' else 'ShaderNodeEmission')
 n.inputs[0].default_value=(1,1,1,1) if kind=='pass' else (0,0,0,1)
 if kind=='panel':
  sep=nd('ShaderNodeSeparateXYZ');link(nd('ShaderNodeTexCoord').outputs['Generated'],sep.inputs[0])
  mul=nd('ShaderNodeMath');mul.operation='MULTIPLY';link(sep.outputs[2],mul.inputs[0]);mul.inputs[1].default_value=.26
  add=nd('ShaderNodeMath');add.operation='ADD';link(mul.outputs[0],add.inputs[0]);add.inputs[1].default_value=.21
  rgb=nd('ShaderNodeCombineXYZ');link(add.outputs[0],rgb.inputs[0]);rgb.inputs[2].default_value=1
  link(rgb.outputs[0],n.inputs[0])
 link(n.outputs[0],nd('ShaderNodeOutputMaterial').inputs[0]);return m
panel,clear,solid=map(make,['panel','pass','solid'])
for obj in list(s.objects):
 if obj.type=='LIGHT':obj.hide_render=True
 if obj.type not in ('MESH','CURVE','SURFACE','FONT','META'):continue
 for slot in obj.material_slots:
  name=slot.material.name if slot.material else ''
  mat=panel if name in t.get(obj.name,[]) else clear if name in glass else solid
  slot.link='OBJECT';slot.material=mat
for layer in s.view_layers:layer.material_override=None
r.filepath=str(out/'visibility.png')
b.context.view_layer.update()
b.ops.render.render(write_still=True)
(out/'projection.json').write_text(json.dumps(view,ensure_ascii=False,indent=2),encoding='utf8')
