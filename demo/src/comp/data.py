import json
o={}
for k in ('land','desk'):
    d=json.load(open(f'../take2/{k}/index.json')); t0=d['list'][0][1]; o[k]={'f':[[f,round(t-t0,3)] for f,t in d['list']],'m':{a:round(b-t0,3) for a,b in d['marks'].items()}}
c=json.load(open('../take2/phone/cards.json')); o['phone']={'f':[[x['f'],x['t'],x['cards'],x['note']] for x in c]}
open('footage.js','w').write('window.FOOT='+json.dumps(o))
