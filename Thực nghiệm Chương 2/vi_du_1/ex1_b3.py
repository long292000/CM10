# Ví dụ 1, bước B3: đo lại chỉ tiêu bằng hai cài đặt độc lập và xét lớp tương đương affine
import json, sys, hashlib, itertools
import numpy as np
sys.path.insert(0, sys.argv[1])          # thư mục chứa sbox.py (cài đặt 1, như mục 2.2.2)
import sbox as impl1

N, SINGLE = 16, [1, 2, 4, 8]
PRESENT = [0xC, 5, 6, 0xB, 9, 0, 0xA, 0xD, 3, 0xE, 0xF, 8, 4, 7, 1, 2]

# ---- cài đặt 2: numpy, DDT bằng np.add.at, LAT bằng ma trận Hadamard ----
H = np.array([[(-1) ** bin(a & x).count("1") for x in range(N)] for a in range(N)])
def impl2(S):
    S = np.array(S)
    x = np.arange(N)
    D = np.zeros((N, N), int)
    for a in range(N):
        np.add.at(D[a], S ^ S[x ^ a], 1)
    # W[a, b] = sum_x (-1)^{a.x + b.S(x)} = (H @ M) với M[x, b] = (-1)^{b.S(x)}
    W = H @ H[:, S].T
    du = D[1:].max()
    lin = np.abs(W[:, 1:]).max()
    return D, W, int(du), int(lin)

def degree(S):
    # bậc đại số lớn nhất của các bit đầu ra, qua biến đổi Möbius (ANF)
    deg = 0
    for bit in range(4):
        f = [(S[x] >> bit) & 1 for x in range(N)]
        for i in range(4):
            for x in range(N):
                if x >> i & 1:
                    f[x] ^= f[x ^ (1 << i)]
        deg = max([deg] + [bin(m).count("1") for m in range(N) if f[m]])
    return deg

def cond21(D, W):
    ok_d = all(D[a][b] == 0 for a in SINGLE for b in SINGLE)
    ok_w = all(abs(W[a][b]) <= 4 for a in SINGLE for b in SINGLE)
    return ok_d and ok_w

# ---- tương đương affine: S2 = A∘S1∘B với A, B affine ----
def all_affine():
    mats = []
    for cols in itertools.product(range(1, N), repeat=4):
        # ma trận khả nghịch: 4 cột độc lập tuyến tính
        span = {0}
        ok = True
        for c in cols:
            if c in span: ok = False; break
            span |= {s ^ c for s in span}
        if ok:
            mats.append(cols)
    perms = []
    for cols in mats:
        lin = [0] * N
        for x in range(N):
            v = 0
            for i in range(4):
                if x >> i & 1: v ^= cols[i]
            lin[x] = v
        for t in range(N):
            perms.append([lin[x] ^ t for x in range(N)])
    return np.array(perms, dtype=np.int64)
AFF = all_affine()                         # |AGL(4,2)| = 20160·16 = 322560
def is_affine_rows(F):
    G = F ^ F[:, :1]
    pred = np.zeros_like(G)
    for x in range(N):
        v = np.zeros(len(G), dtype=np.int64)
        for i in range(4):
            if x >> i & 1: v ^= G[:, 1 << i]
        pred[:, x] = v
    return (pred == G).all(axis=1)
def affine_equiv(S1, S2):
    S1inv = np.argsort(S1)
    F = np.array(S2)[AFF[:, S1inv]]        # F = S2∘C∘S1^{-1}, C chạy trên mọi phép affine
    return bool(is_affine_rows(F).any())

def evaluate(S):
    m1 = impl1.metrics(S, 4)
    D1, L1 = impl1.ddt(S, 4), impl1.lat(S, 4)
    D2, W2, du2, lin2 = impl2(S)
    same = (np.array(D1) == D2).all() and (2 * np.array(L1) == W2).all()
    return {"sbox": "".join("%X" % v for v in S), "du": (m1["DU"], du2), "lin": (m1["Lin"], lin2),
            "cond21": cond21(D2, W2), "deg": degree(S), "fixed": m1["điểm bất động"],
            "tables_match": bool(same)}

if __name__ == "__main__":
    print("|AGL(4,2)| =", len(AFF))
    res = []
    for f in sys.argv[2:]:
        blob = open(f, "rb").read(); d = json.loads(blob)
        for r in d["runs"]:
            e = evaluate(r["sbox"]); e["seed"] = r["seed"]; e["file"] = f
            e["pass"] = (e["du"] == (4, 4) and e["lin"] == (8, 8) and e["cond21"] and e["deg"] == 3 and e["fixed"] == 0)
            res.append(e)
    print(json.dumps(evaluate(PRESENT)))
    for f in sys.argv[2:]:
        rs = [e for e in res if e["file"] == f]
        print(f, "pass", sum(e["pass"] for e in rs), "/", len(rs), "tables_match", all(e["tables_match"] for e in rs))
    json.dump(res, open("exp/b3_eval.json", "w"))
