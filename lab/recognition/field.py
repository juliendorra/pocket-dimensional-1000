"""Use independent Commons locations. Agreement labels never enter C."""
from bench import LAB,Path,ImageOps,Image,np,json,build,tempfile,phash
from collections import defaultdict

def load(r):
    with Image.open(LAB/'photos'/(str(r['id'])+'.jpg')) as p:
        return np.array(ImageOps.fit(ImageOps.exif_transpose(p).convert('L'),(320,240)))
def evaluate(tmp,variant,places):
    lib,take=build(tmp,variant)
    results=[]
    for site,photos in places.items():
        if len(photos)!=2 or not photos[0].get('overlap'):continue
        a,b=map(load,photos)
        for ref,query in [(a,b),(b,a)]:
            lib.forget()
            r=take(ref,1)
            q=take(query,2)
            result='no-edge' if not r or not q else 'hit' if q[4] else 'miss'
            results.append(result)
            print(site,result,int(np.count_nonzero(phash(ref)!=phash(query))))
    print(variant,'real returns',results.count('hit'),'of',len(results),'including',results.count('no-edge'),'without edge',flush=True)
    lib.forget()
    errors=eligible=0
    for i,photo in enumerate(places.values(),1):
        r=take(load(photo[0]),i)
        if r:
            errors+=r[4]
            eligible+=1
    print(variant,'first visits',eligible,'false matches',errors,flush=True)
if __name__=='__main__':
    places=defaultdict(list)
    for row in json.loads((LAB/'places.json').read_text()):places[row['subject']].append(row)
    print('Locations',len(places))
    with tempfile.TemporaryDirectory() as tmp:
        for v in ['old','local']:evaluate(tmp,v,places)
