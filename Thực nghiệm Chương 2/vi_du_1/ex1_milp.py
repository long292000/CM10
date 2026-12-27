# Ví dụ 1, bước B4: MILP tìm số S-box hoạt động tối thiểu A_min(r) của PRESENT khi thay S-box
# Mô hình mức bit: biến nhị phân cho từng bit hiệu (hoặc mặt nạ), ràng buộc S-box hoạt động theo [16],
# cộng thêm ràng buộc loại bỏ các chuyển dịch (a, b) có DDT(a, b) = 0 (hoặc LAT(a, b) = 0).
import sys, json, time
import highspy
import numpy as np

def present_perm(i):                      # lớp hoán vị bit của PRESENT [9]
    return i * 16 % 63 if i != 63 else 63

def support(S, kind):
    N = 16
    if kind == "diff":
        T = np.zeros((N, N), int)
        for a in range(N):
            for x in range(N):
                T[a][S[x] ^ S[x ^ a]] += 1
    else:
        T = np.array([[sum((-1) ** (bin(a & x).count("1") + bin(b & S[x]).count("1")) for x in range(N))
                       for b in range(N)] for a in range(N)])
    return [(a, b) for a in range(1, N) for b in range(1, N) if T[a][b] == 0]

def amin(S, rounds, kind, tlimit):
    h = highspy.Highs(); h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(tlimit)); h.setOptionValue("threads", 8)
    inf = highspy.kHighsInf
    nv = 0
    def var(cost=0.0):
        nonlocal nv
        h.addVar(0, 1); h.changeColIntegrality(nv, highspy.HighsVarType.kInteger)
        if cost: h.changeColCost(nv, cost)
        nv += 1; return nv - 1
    def row(idx, coef, lo, hi):
        h.addRow(lo, hi, len(idx), np.array(idx, dtype=np.int32), np.array(coef, dtype=float))
    bad = support(S, kind)
    x = [var() for _ in range(64)]
    act0 = []
    for r in range(rounds):
        y = [var() for _ in range(64)]
        for j in range(16):
            xi = x[4 * j:4 * j + 4]; yi = y[4 * j:4 * j + 4]
            A = var(1.0)
            if r == 0: act0.append(A)
            for v in xi + yi: row([A, v], [1, -1], 0, inf)          # A >= từng bit
            row(xi + [A], [1] * 4 + [-1], 0, inf)                      # bit vào khác 0 nếu A = 1
            row(yi + [A], [1] * 4 + [-1], 0, inf)                      # song ánh: ra khác 0 khi vào khác 0
            for a, b in bad:                                           # loại chuyển dịch không thể
                idx, coef, rhs = [], [], 1
                for k in range(4):
                    for v, bit in ((xi[k], a >> k & 1), (yi[k], b >> k & 1)):
                        idx.append(v)
                        if bit: coef.append(-1); rhs -= 1
                        else: coef.append(1)
                row(idx, coef, rhs, inf)
        nx = [None] * 64
        for i in range(64): nx[present_perm(i)] = y[i]
        x = nx
    row(act0, [1] * 16, 1, inf)                                        # vết khác không
    t = time.time(); h.run()
    st = h.modelStatusToString(h.getModelStatus())
    info = h.getInfo()
    return {"value": round(info.objective_function_value), "bound": round(info.mip_dual_bound, 2),
            "status": st, "seconds": round(time.time() - t, 1)}

if __name__ == "__main__":
    S = [int(c, 16) for c in sys.argv[1]]
    kind = sys.argv[2]; rmax = int(sys.argv[3]); tl = float(sys.argv[4])
    for r in range(1, rmax + 1):
        print(json.dumps({"sbox": sys.argv[1], "kind": kind, "r": r, **amin(S, r, kind, tl)}), flush=True)
