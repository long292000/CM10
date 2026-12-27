# Ví dụ 1, B3: gom các ứng viên đạt ngưỡng thành lớp tương đương affine
import json, sys, time
sys.argv=[sys.argv[0],'code']
import importlib.util
spec=importlib.util.spec_from_file_location('b3','exp/ex1_b3.py'); b3=importlib.util.module_from_spec(spec); spec.loader.exec_module(b3)
r=[e for e in json.load(open('exp/b3_eval.json')) if e['pass']]
S=[[int(c,16) for c in e['sbox']] for e in r]
t=time.time()
cls=[]   # danh sách (đại diện, [chỉ số])
for i,s in enumerate(S):
    for c in cls:
        if b3.affine_equiv(S[c[0]], s): c.append(i); break
    else: cls.append([i])
eqP=[b3.affine_equiv(b3.PRESENT, S[c[0]]) for c in cls]
print('classes',len(cls),[len(c) for c in cls],'equiv PRESENT',eqP,'sec',round(time.time()-t,1))
# kiểm tra chéo bộ kiểm tra tương đương: PRESENT^-1 tương đương affine với PRESENT? (không nhất thiết); PRESENT với chính nó phải đúng
import numpy as np
print('self-check PRESENT~PRESENT', b3.affine_equiv(b3.PRESENT,b3.PRESENT))
A=b3.AFF[12345]; B=b3.AFF[54321]
T=[int(A[b3.PRESENT[int(B[x])]]) for x in range(16)]
print('self-check PRESENT~A∘PRESENT∘B', b3.affine_equiv(b3.PRESENT,T))
out=[{'seed':r[i]['seed'],'sbox':r[i]['sbox'],'class':k} for k,c in enumerate(cls) for i in c]
json.dump({'classes':out,'equiv_present':eqP},open('exp/b3_classes.json','w'))
for o in out: print(o)
