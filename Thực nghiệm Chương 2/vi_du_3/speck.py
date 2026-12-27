# Cài đặt tham chiếu SPECK32/64 theo đặc tả [11]: khối 32 bit, khóa 64 bit, 22 vòng
MASK = 0xFFFF                      # từ 16 bit
ALPHA, BETA, ROUNDS = 7, 2, 22     # hằng số xoay và số vòng cho khối 32 bit

def ror(x, r):                     # xoay phải r bit trên từ 16 bit
    return ((x >> r) | (x << (16 - r))) & MASK

def rol(x, r):                     # xoay trái r bit trên từ 16 bit
    return ((x << r) | (x >> (16 - r))) & MASK

def round_fn(x, y, k):             # một vòng: cộng mô-đun, xoay, XOR khóa vòng
    x = ((ror(x, ALPHA) + y) & MASK) ^ k
    y = rol(y, BETA) ^ x
    return x, y

def expand_key(key_words):         # key_words = (l2, l1, l0, k0), từ cao đến thấp
    l = list(reversed(key_words[:3]))   # l0, l1, l2
    k = [key_words[3]]
    for i in range(ROUNDS - 1):    # lược đồ khóa dùng lại chính hàm vòng
        new_l, new_k = round_fn(l[i], k[i], i)
        l.append(new_l)
        k.append(new_k)
    return k

def encrypt(x, y, round_keys):
    for k in round_keys:
        x, y = round_fn(x, y, k)
    return x, y

if __name__ == "__main__":         # kiểm thử với vectơ trong [11]
    rk = expand_key((0x1918, 0x1110, 0x0908, 0x0100))
    c = encrypt(0x6574, 0x694C, rk)
    assert c == (0xA868, 0x42F2), [hex(v) for v in c]
    print("SPECK32/64: khớp vectơ kiểm thử")
