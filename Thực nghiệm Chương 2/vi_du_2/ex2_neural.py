# Ví dụ 2, bước B4: huấn luyện bộ phân biệt nơ-ron cho SPECK32/64 r vòng theo cách làm của [1], quy mô thu nhỏ (CPU)
import sys, json, time, math
import numpy as np
import torch, torch.nn as nn

MASK = 0xFFFF
def ror(x, r): return ((x >> r) | (x << (16 - r))) & MASK
def rol(x, r): return ((x << r) | (x >> (16 - r))) & MASK
def rnd(x, y, k):                           # hàm vòng (2.3), vectơ hóa
    x = ((ror(x, 7) + y) & MASK) ^ k
    y = rol(y, 2) ^ x
    return x, y
def expand(key, nr):                        # key: mảng (4, n) = (l2, l1, l0, k0)
    ks = [key[3]]; l = [key[2], key[1], key[0]]
    for i in range(nr - 1):
        l_new, k_new = rnd(l[i], ks[i], np.uint32(i))
        l.append(l_new); ks.append(k_new)
    return ks
def enc(p0, p1, ks):
    x, y = p0, p1
    for k in ks: x, y = rnd(x, y, k)
    return x, y

def check_vector():                          # kiểm tra cài đặt vectơ hóa với vectơ của [11]
    key = np.array([[0x1918], [0x1110], [0x0908], [0x0100]], dtype=np.uint32)
    c = enc(np.array([0x6574], np.uint32), np.array([0x694C], np.uint32), expand(key, 22))
    assert (int(c[0][0]), int(c[1][0])) == (0xA868, 0x42F2)

def make_data(n, nr, rng, diff=(0x0040, 0x0000)):
    y = rng.integers(0, 2, n).astype(np.uint8)
    key = rng.integers(0, 1 << 16, (4, n)).astype(np.uint32)
    p0l = rng.integers(0, 1 << 16, n).astype(np.uint32); p0r = rng.integers(0, 1 << 16, n).astype(np.uint32)
    p1l = p0l ^ diff[0]; p1r = p0r ^ diff[1]
    rnd_mask = y == 0                          # nhãn 0: cặp bản rõ ngẫu nhiên
    p1l[rnd_mask] = rng.integers(0, 1 << 16, rnd_mask.sum()); p1r[rnd_mask] = rng.integers(0, 1 << 16, rnd_mask.sum())
    ks = expand(key, nr)
    c0l, c0r = enc(p0l, p0r, ks); c1l, c1r = enc(p1l, p1r, ks)
    words = np.stack([c0l, c0r, c1l, c1r])     # 4 từ 16 bit -> 64 bit
    bits = ((words[:, :, None] >> np.arange(15, -1, -1)) & 1).astype(np.float32)   # (4, n, 16)
    return torch.from_numpy(bits.transpose(1, 0, 2).copy()), torch.from_numpy(y.astype(np.float32))

class Net(nn.Module):                        # mạng dư theo mô tả của [1]: đầu vào 4 kênh x 16 bit
    def __init__(self, depth=1, f=32, d=64):
        super().__init__()
        self.inp = nn.Sequential(nn.Conv1d(4, f, 1), nn.BatchNorm1d(f), nn.ReLU())
        self.blocks = nn.ModuleList([nn.Sequential(nn.Conv1d(f, f, 3, padding=1), nn.BatchNorm1d(f), nn.ReLU(),
                                                   nn.Conv1d(f, f, 3, padding=1), nn.BatchNorm1d(f), nn.ReLU())
                                     for _ in range(depth)])
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(16 * f, d), nn.BatchNorm1d(d), nn.ReLU(),
                                  nn.Linear(d, d), nn.BatchNorm1d(d), nn.ReLU(), nn.Linear(d, 1))
    def forward(self, x):
        x = self.inp(x)
        for b in self.blocks: x = x + b(x)
        return self.head(x).squeeze(1)

def run(nr, seed, n_train, n_test, epochs, depth, batch=5000):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    Xtr, ytr = make_data(n_train, nr, rng); Xte, yte = make_data(n_test, nr, rng)
    net = Net(depth); opt = torch.optim.Adam(net.parameters(), lr=2e-3, weight_decay=1e-5)
    lossf = nn.BCEWithLogitsLoss(); t = time.time()
    for ep in range(epochs):
        lr = 1e-4 + (9 - ep % 10) / 9 * (2e-3 - 1e-4)      # lịch học chu kỳ 10 epoch như [1]
        for g in opt.param_groups: g["lr"] = lr
        net.train(); perm = torch.randperm(n_train)
        for i in range(0, n_train, batch):
            idx = perm[i:i + batch]; opt.zero_grad()
            lossf(net(Xtr[idx]), ytr[idx]).backward(); opt.step()
    net.eval(); correct = 0
    with torch.no_grad():
        for i in range(0, n_test, 50000):
            correct += ((net(Xte[i:i + 50000]) > 0).float() == yte[i:i + 50000]).sum().item()
    acc = correct / n_test
    half = 1.96 * math.sqrt(acc * (1 - acc) / n_test)       # (1.14), z_{1-α/2} = 1,96
    z = (acc - 0.5) / math.sqrt(0.25 / n_test)              # (1.13)
    return {"r": nr, "seed": seed, "acc": acc, "ci": [acc - half, acc + half], "z": z, "n_train": n_train,
            "n_test": n_test, "epochs": epochs, "depth": depth, "seconds": round(time.time() - t, 1)}

if __name__ == "__main__":
    check_vector()
    torch.set_num_threads(int(sys.argv[6]) if len(sys.argv) > 6 else 8)
    nr, seed, ntr, ep, depth = map(int, sys.argv[1:6])
    print(json.dumps(run(nr, seed, ntr, 10 ** 6, ep, depth)), flush=True)
