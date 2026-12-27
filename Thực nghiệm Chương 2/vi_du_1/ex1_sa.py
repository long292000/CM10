# Ví dụ 1, bước B2: sinh S-box 4 bit bằng mô phỏng luyện kim (Thuật toán 1.2)
# Hàm chi phí: (1.9) theo [D1] + số hạng phạt cho vi phạm điều kiện (2.1)
import json, math, random, sys, time, hashlib
from multiprocessing import Pool

N = 16
POP = [bin(v).count("1") & 1 for v in range(N)]
SINGLE = [1, 2, 4, 8]

def walsh_component(S, beta):
    # phổ Walsh của hàm thành phần x -> <beta, S(x)>, tính bằng FWHT
    f = [1 - 2 * POP[beta & S[x]] for x in range(N)]
    h = 1
    while h < N:
        for i in range(0, N, 2 * h):
            for j in range(i, i + h):
                a, b = f[j], f[j + h]
                f[j], f[j + h] = a + b, a - b
        h *= 2
    return f                       # f[omega] = W_S(omega, beta)

def violations(S):
    # số vi phạm (2.1): DDT(a,b) != 0 với a, b một bit; |W(a,b)| > 4 với a, b một bit
    v = 0
    for a in SINGLE:
        outs = {S[x] ^ S[x ^ a] for x in range(N)}
        v += sum(b in outs for b in SINGLE)
    for b in SINGLE:
        W = walsh_component(S, b)
        v += sum(abs(W[a]) > 4 for a in SINGLE)
    return v

def cost(S, X, R, P):
    c = 0.0
    for beta in range(1, N):
        for w in walsh_component(S, beta):
            c += abs(abs(w) - X) ** R          # công thức (1.9)
    return c + P * violations(S)

def anneal(args):
    seed, X, R, P, T0, gamma, M, L = args
    rng = random.Random(seed)
    S = list(range(N)); rng.shuffle(S)
    cS = cost(S, X, R, P); best, cbest = S[:], cS
    T = T0
    for _ in range(L):
        for _ in range(M):
            u, v = rng.sample(range(N), 2)
            S2 = S[:]; S2[u], S2[v] = S2[v], S2[u]
            c2 = cost(S2, X, R, P)
            d = c2 - cS
            if d <= 0 or rng.random() < math.exp(-d / T):
                S, cS = S2, c2
                if cS < cbest:
                    best, cbest = S[:], cS
        T *= gamma
    return {"seed": seed, "sbox": best, "cost": cbest}

if __name__ == "__main__":
    cfg = dict(X=float(sys.argv[1]), R=3.0, P=1000.0, T0=1000.0, gamma=0.95, M=200, L=100)
    seeds = list(range(int(sys.argv[2]), int(sys.argv[2]) + int(sys.argv[3])))
    t = time.time()
    with Pool(min(len(seeds), 22)) as pool:
        res = pool.map(anneal, [(s, cfg["X"], cfg["R"], cfg["P"], cfg["T0"], cfg["gamma"], cfg["M"], cfg["L"]) for s in seeds])
    out = {"config": cfg, "seeds": seeds, "seconds": round(time.time() - t, 1), "runs": res}
    blob = json.dumps(out, sort_keys=True).encode()
    name = sys.argv[4]
    open(name, "wb").write(blob)
    print(name, "sha256", hashlib.sha256(blob).hexdigest(), "seconds", out["seconds"])
