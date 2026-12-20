"""Stress cases outside the photo benchmark. A periodic grid has no unique pose."""
from bench import build, np, tempfile
with tempfile.TemporaryDirectory() as tmp:
    lib,take=build(tmp,'local')
    x,y=np.meshgrid(np.arange(320),np.arange(240))
    assert take(np.full((240,320),130,np.uint8),1) is None
    samples=[]
    for step in (8,16,24,32,48):
        for kind in (0,1,2):
            mask=[(x//step+y//step)%2,x%step<4,(x%step<4)|(y%step<4)][kind]
            samples.append(np.uint8(np.where(mask,230,30)))
    wrong=accepted=0
    for i,ref in enumerate(samples):
        for j,q in enumerate(samples):
            if i==j:continue
            lib.forget()
            if take(ref,1):
                r=take(q,2)
                if r:
                    accepted+=1
                    wrong+=r[4]
    print('Distinct synthetic grids, matches / eligible pairs',wrong,accepted)
    print('Repetitive patterns, shifts of five pixels')
    for i,ref in enumerate(samples):
        lib.forget()
        a=take(ref,1)
        b=take(np.roll(ref,5,axis=1),2)
        if a and b and b[4]:
            print(i,'predicted displacement',b[1]-a[1],b[2]-a[2])
