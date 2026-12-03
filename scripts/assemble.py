import os as _os
ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import json, shutil
t = open(ROOT+'/template/template.html', encoding='utf-8').read()
data = open(ROOT+'/data/data.json', encoding='utf-8').read()
D = json.loads(data)
n = sum(1 for d in D['divs'] if d['t'] not in ('hq','brig'))
nh = sum(1 for d in D['divs'] if d['t']=='hq')
t = t.replace('const DATA=__DATA__;', 'const DATA=window.DATA;').replace('const LAND="__LAND__";', '').replace('__NE__', str(len(D['events']))).replace('__NH__', str(nh)).replace('__NB__', str(sum(1 for d in D['divs'] if d['t']=='brig'))).replace('__NA__', '0').replace('__NR__', '0').replace('__N__', str(n))
t = t.replace('<script>__THREE__</script>',
              '<script src="three.min.js"></script><script src="land.js"></script><script src="borders.js"></script><script src="land10.js" defer></script><script src="front.js"></script><script src="data.js"></script>')
t = t.replace('<meta charset="utf-8">', '<meta charset="utf-8"><link rel="icon" href="data:,">', 1)
assert '__' not in t.replace('__proto__', '')
open(ROOT+'/docs/index.html', 'w', encoding='utf-8').write(t)
open(ROOT+'/docs/land.js', 'w').write('window.LAND="' + open(ROOT+'/template/land.txt').read() + '";')
open(ROOT+'/docs/borders.js','w').write('window.BORDERS="'+open(ROOT+'/template/borders.txt').read()+'";')
open(ROOT+'/docs/land10.js','w').write('window.LAND10="'+open(ROOT+'/template/land10.txt').read()+'";')
open(ROOT+'/docs/data.js', 'w', encoding='utf-8').write('window.DATA=' + data + ';')
open(ROOT+'/docs/front.js', 'w', encoding='utf-8').write('window.FRONT=' + open(ROOT+'/front/front.json', encoding='utf-8').read() + ';')
_t=ROOT+'/template/node_modules/three/build/three.min.js'
if _os.path.exists(_t): shutil.copy(_t, ROOT+'/docs/three.min.js')
open(ROOT+'/docs/.nojekyll','w').write('')
print(len(t), n, nh)
