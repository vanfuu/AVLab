"""Run inside Blender 4.3 in background. Never save the .blend."""
import bpy as b,sys,time,json
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
cfg=json.loads(Path(args[0]).read_text(encoding='utf-8'));out=Path(args[1]).resolve()
s=b.context.scene
s.frame_set(cfg.get('frame',s.frame_current))
def dump(name,x):(out/name).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
mats=[m for m in b.data.materials if m.users]
lights=[a for a in s.objects if a.type=='LIGHT']
dump('inventory.json',dict(mesh_materials={o.name:[slot.material.name for slot in o.material_slots if slot.material]for o in s.objects if o.type=='MESH'},cameras=[a.name for a in s.objects if a.type=='CAMERA'],materials=[m.name for m in mats],lights=[[a.name,a.data.name]for a in lights],objects=[a.name for a in s.objects if a.type=='MESH'],groups=[g.name for g in b.data.node_groups],missing=[a.name for a in b.data.images if a.source=='FILE' and not a.packed_file and not Path(b.path.abspath(a.filepath)).exists()]))
if 'inspect' in args:
 b.context.view_layer.update()
 views={}
 for cam in (ob for ob in s.objects if ob.type=='CAMERA'):
  data=cam.data
  views[cam.name]=dict(name=cam.name,frame=s.frame_current,matrix=[list(row) for row in cam.matrix_world],lens=data.lens,sensor=data.sensor_width,near=data.clip_start,far=data.clip_end,shift=[data.shift_x,data.shift_y],type=data.type,fit=data.sensor_fit,aspect=[s.render.pixel_aspect_x,s.render.pixel_aspect_y])
  if data.type=='ORTHO':views[cam.name]['ortho_scale']=data.ortho_scale
 dump('cameras.json',views)
 print('Scene inventory completed')
else:
 s.camera=s.objects[cfg['camera']]
 if s.camera.type!='CAMERA':raise ValueError('camera is not a camera')
 for ob in cfg.get('editable',{}):
  if ob not in s.objects:raise ValueError('unknown editable object '+ob)
 s.render.engine={'B':'CYCLES','T4':'BLENDER_EEVEE_NEXT'}[cfg['route']]
 r=s.render;r.resolution_percentage=100;r.resolution_x=cfg['width'];r.resolution_y=cfg['height'];r.use_border=False
 r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
 r.film_transparent=False;r.use_compositing=True;r.use_sequencer=False
 s.cycles.device='CPU';s.cycles.seed=1201;s.cycles.samples=cfg.get('samples',4);s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False;s.eevee.taa_render_samples=cfg.get('samples',4)
 b.context.view_layer.update()
 log=dict(engine=r.engine,camera=s.camera.name,lens=s.camera.data.lens,frame=s.frame_current,matrix=[list(t)for t in s.camera.matrix_world],exposure=s.view_settings.exposure,view=s.view_settings.view_transform,seconds={},lights=[],controls=[],material_map={})
 def render(name):
  r.filepath=str(out/(name+'.png'));start=time.perf_counter()
  b.ops.render.render(write_still=True);log['seconds'][name]=time.perf_counter()-start;dump('blender.json',log)
 sw=cfg.get('switch',{});names=sw.get('names',[]);pref=sw.get('light_prefixes',[])
 if any(not p for p in pref):raise ValueError('empty light prefix')
 if set(names)-{a.name for a in lights}:raise ValueError('unknown switch light')
 for p in pref:
  if not any(a.data.name.startswith(p)for a in lights):raise ValueError('unmatched light prefix '+p)
 targets=[a for a in lights if a.name in names or any(a.data.name.startswith(p)for p in pref)]
 controls=[(g,k,b.data.node_groups[g].nodes[k].outputs[0])for g,k in sw.get('controls',[])]
 need='Delta2'in cfg['methods'] or 'Delta5'in cfg['methods']
 if need and not(targets or controls):raise ValueError('Select design lights before requesting a model-off frame')
 if len(mats)>255 and need:raise ValueError('This version requires <=255 materials for Delta2')
 for i,m in enumerate(mats,1):
  if need:m.pass_index=i;log['material_map'][i]=m.name
 render('on')
 if need:
  undo=[]
  for a in targets:
   log['lights'].append([a.name,a.data.energy]);undo.append((a.data,'energy',a.data.energy));a.data.energy=0
  for g,k,v in controls:
   log['controls'].append([g,k,v.default_value]);undo.append((v,'default_value',v.default_value));v.default_value=0
  render('off')
  for obj,key,val in reversed(undo):setattr(obj,key,val)
  b.context.view_layer.update()
 # Neutral diffuse proxy, preserving configured glass and emissive materials.
 keep=cfg.get('guide_keep',[]);log['kept']=[]
 for m in mats:
  if any(x and x.casefold() in m.name.casefold() for x in keep):
   log['kept'].append(m.name);continue
  m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
  node=nt.nodes.new('ShaderNodeBsdfDiffuse');node.inputs['Color'].default_value=(.44,.44,.44,1)
  nt.links.new(node.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
 render('guide')
 if need:
  # Keep existing material identities. Use IndexMA rather than colour quantization.
  s.render.engine='CYCLES';s.cycles.samples=1;s.cycles.max_bounces=0
  layer=b.context.view_layer;layer.use_pass_material_index=True
  s.use_nodes=True;nt=s.node_tree;nt.nodes.clear()
  a=nt.nodes.new('CompositorNodeRLayers');a.layer=layer.name
  m=nt.nodes.new('CompositorNodeMath');m.operation='DIVIDE';m.inputs[1].default_value=255.0
  nt.links.new(a.outputs['IndexMA'],m.inputs[0]);nt.links.new(m.outputs[0],nt.nodes.new('CompositorNodeComposite').inputs['Image'])
  vs=s.view_settings;vs.view_transform='Raw';vs.look='None';vs.exposure=0;vs.gamma=1;r.dither_intensity=0
  vs.use_curve_mapping=False
  if hasattr(vs,"use_white_balance"):vs.use_white_balance=False
  print("RAW",vs.view_transform,vs.exposure,vs.gamma,vs.look)
  render('material')
