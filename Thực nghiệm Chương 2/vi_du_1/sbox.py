# Bộ kiểm chứng độc lập chỉ tiêu S-box n bit: DDT, LAT, độ đều vi sai, độ tuyến tính
def parity(v):                     # tích vô hướng trên GF(2) = tính chẵn lẻ của v
    return bin(v).count("1") & 1

def ddt(S, n):                     # công thức (1.1)
    N = 1 << n
    T = [[0] * N for _ in range(N)]
    for a in range(N):
        for x in range(N):
            T[a][S[x] ^ S[x ^ a]] += 1
    return T

def lat(S, n):                     # công thức (1.3), dạng đếm trừ 2^(n-1)
    N = 1 << n
    return [[sum(parity(al & x) == parity(be & S[x]) for x in range(N)) - N // 2
             for be in range(N)] for al in range(N)]

def metrics(S, n):
    assert sorted(S) == list(range(1 << n)), "S-box không song ánh"
    D, L = ddt(S, n), lat(S, n)
    du = max(D[a][b] for a in range(1, 1 << n) for b in range(1 << n))
    lin = 2 * max(abs(L[a][b]) for a in range(1 << n) for b in range(1, 1 << n))
    nl = (1 << (n - 1)) - lin // 2           # công thức (1.5)
    fixed = sum(S[x] == x for x in range(1 << n))
    return {"DU": du, "Lin": lin, "NL": nl, "điểm bất động": fixed}

if __name__ == "__main__":
    PRESENT = [0xC, 5, 6, 0xB, 9, 0, 0xA, 0xD, 3, 0xE, 0xF, 8, 4, 7, 1, 2]  # theo [9]
    print(metrics(PRESENT, 4))
