import itertools, json
P = {'Dry':'#E3E6E9','Possible':'#A9C7DA','Light':'#729FBE','Moderate':'#3D739F','Heavy':'#153D65'}
OLD = {'Dry':'#E3E6E9','Possible':'#DCE8F2','Light':'#A7C5DF','Moderate':'#5F9BCF','Heavy':'#245D96'}
EXTRA = {'Card background':'#FFFFFF','Unknown hatch (avg)':None,'Focus ring #1F2B33':'#1F2B33'}
def rgb(h): h=h.lstrip('#'); return [int(h[i:i+2],16)/255 for i in (0,2,4)]
def lin(c): return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def delin(c): return 12.92*c if c<=0.0031308 else 1.055*c**(1/2.4)-0.055
def L(c): r,g,b=[lin(x) for x in c]; return 0.2126*r+0.7152*g+0.0722*b
def cr(a,b): la,lb=sorted([L(a),L(b)],reverse=True); return (la+0.05)/(lb+0.05)
# Machado et al. 2009, severity 1.0 (linear RGB)
M={'protanopia':[[0.152286,1.052583,-0.204868],[0.114503,0.786281,0.099216],[-0.003882,-0.048116,1.051998]],
   'deuteranopia':[[0.367322,0.860646,-0.227968],[0.280085,0.672501,0.047413],[-0.011820,0.042940,0.968881]],
   'tritanopia':[[1.255528,-0.076749,-0.178779],[-0.078411,0.930809,0.147602],[0.004733,0.691367,0.303900]]}
def sim(c,m):
    l=[lin(x) for x in c]; o=[sum(m[i][j]*l[j] for j in range(3)) for i in range(3)]
    return [delin(min(1,max(0,x))) for x in o]
def gray(c): y=L(c); v=delin(y); return [v,v,v]
def hexof(c): return '#'+''.join(f'{round(x*255):02X}' for x in c)
# CIEDE2000-lite: use CIE76 deltaE in Lab for distinguishability
def lab(c):
    r,g,b=[lin(x) for x in c]
    X=(0.4124*r+0.3576*g+0.1805*b)/0.95047; Y=0.2126*r+0.7152*g+0.0722*b; Z=(0.0193*r+0.1192*g+0.9505*b)/1.08883
    f=lambda t: t**(1/3) if t>0.008856 else 7.787*t+16/116
    return [116*f(Y)-16, 500*(f(X)-f(Y)), 200*(f(Y)-f(Z))]
def dE(a,b): A,B=lab(a),lab(b); return sum((x-y)**2 for x,y in zip(A,B))**0.5
names=list(P); out={}
views={'normal':lambda c:c,'grayscale':gray,**{k:(lambda m: lambda c: sim(c,m))(v) for k,v in M.items()}}
for vn,f in views.items():
    cols={n:f(rgb(P[n])) for n in names}
    rows=[]
    for a,b in itertools.combinations(names,2):
        rows.append((a,b,round(cr(cols[a],cols[b]),2),round(dE(cols[a],cols[b]),1)))
    out[vn]={'colors':{n:hexof(cols[n]) for n in names},'pairs':rows}
# vs white, and focus ring vs each
white=rgb('#FFFFFF'); ring=rgb('#1F2B33')
out['vs_white']={n:round(cr(rgb(P[n]),white),2) for n in names}
out['ring_vs']={n:round(cr(rgb(P[n]),ring),2) for n in names}
out['white_vs']={n:round(cr(rgb(P[n]),white),2) for n in names}
out['old_adjacent']={f'{a}-{b}':round(cr(rgb(OLD[a]),rgb(OLD[b])),2) for a,b in zip(names,names[1:])}
# unknown hatch: base #f4f5f6 with rgba(38,52,61,.28) 1.2px of 5px stripes (along the diagonal) -> area-average
base=rgb('#F4F5F6'); ink=[38/255,52/255,61/255]; a=0.28*1.2/5
avg=[delin(lin(b)*(1-a)+lin(i)*a) for b,i in zip(base,ink)]
stripe=[b*(1-0.28)+i*0.28 for b,i in zip(base,ink)]
out['unknown']={'avg':hexof(avg),'vs':{n:round(cr(rgb(P[n]),avg),2) for n in names},'stripe_vs_base':round(cr(stripe,base),2)}
json.dump(out,open('/tmp/pal/eval.json','w'),indent=1)
for vn in views:
    print(f'== {vn}', out[vn]['colors'])
    for a,b,c,d in out[vn]['pairs']: print(f'   {a:9s}-{b:9s} contrast {c:5.2f}  dE {d:5.1f}')
for k in ['vs_white','ring_vs','old_adjacent','unknown']: print(k, out[k])
