import importlib.util,shutil,sys,platform
print(platform.platform(),sys.version)
for k in ['g++','convert','blender']:print(k,shutil.which(k)or '未找到')
for k in ['numpy','PIL']:print(k,'可用' if importlib.util.find_spec(k)else '未找到')
