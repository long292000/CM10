"""Cài đặt tham chiếu SPECK32/64 (khối 32 bit, khóa 64 bit, 22 vòng).

Quy ước thứ tự từ, giống tài liệu đặc tả:
    khóa = (l2, l1, l0, k0)
    khối = (x, y)

Đây là mã tham chiếu để học và đối chiếu, không nhằm chống tấn công kênh kề
và không kèm chế độ vận hành hay xác thực.
"""

WORD_SIZE = 16
MASK = (1 << WORD_SIZE) - 1
ALPHA = 7
BETA = 2
KEY_WORDS = 4
ROUNDS = 22


def _ror(value, shift):
    """Quay phải một từ 16 bit."""
    return ((value >> shift) | (value << (WORD_SIZE - shift))) & MASK


def _rol(value, shift):
    """Quay trái một từ 16 bit."""
    return ((value << shift) | (value >> (WORD_SIZE - shift))) & MASK


def _round(x, y, k):
    """Một vòng mã hóa."""
    x = ((_ror(x, ALPHA) + y) & MASK) ^ k
    y = _rol(y, BETA) ^ x
    return x, y


def _inverse_round(x, y, k):
    """Một vòng giải mã (nghịch đảo của _round)."""
    y = _ror(y ^ x, BETA)
    x = _rol(((x ^ k) - y) & MASK, ALPHA)
    return x, y


def _check_words(words, count, name):
    """Kiểm tra đầu vào gồm đúng `count` số nguyên 16 bit."""
    if len(words) != count:
        raise ValueError(f"{name} phải gồm {count} từ")
    for word in words:
        if not isinstance(word, int) or not 0 <= word <= MASK:
            raise ValueError(f"mỗi từ của {name} phải là số nguyên 16 bit")


def expand_key(key):
    """Sinh 22 khóa vòng từ khóa (l2, l1, l0, k0)."""
    _check_words(key, KEY_WORDS, "khóa")

    round_keys = [key[-1]]
    l_words = list(reversed(key[:-1]))  # [l0, l1, l2]

    # Lịch khóa dùng lại hàm vòng, với chỉ số vòng i đóng vai trò khóa.
    for i in range(ROUNDS - 1):
        new_l, new_k = _round(l_words[i], round_keys[i], i)
        l_words.append(new_l)
        round_keys.append(new_k)

    return round_keys


def encrypt(plaintext, round_keys):
    """Mã hóa một khối (x, y)."""
    _check_words(plaintext, 2, "bản rõ")
    _check_words(round_keys, ROUNDS, "dãy khóa vòng")

    x, y = plaintext
    for k in round_keys:
        x, y = _round(x, y, k)
    return x, y


def decrypt(ciphertext, round_keys):
    """Giải mã một khối (x, y)."""
    _check_words(ciphertext, 2, "bản mã")
    _check_words(round_keys, ROUNDS, "dãy khóa vòng")

    x, y = ciphertext
    for k in reversed(round_keys):
        x, y = _inverse_round(x, y, k)
    return x, y


def _self_test():
    # Vectơ kiểm thử Speck32/64 trong tài liệu đặc tả
    # "The SIMON and SPECK Families of Lightweight Block Ciphers".
    key = (0x1918, 0x1110, 0x0908, 0x0100)
    plaintext = (0x6574, 0x694C)
    ciphertext = (0xA868, 0x42F2)

    round_keys = expand_key(key)
    assert len(round_keys) == ROUNDS
    assert encrypt(plaintext, round_keys) == ciphertext, "sai kết quả mã hóa"
    assert decrypt(ciphertext, round_keys) == plaintext, "sai kết quả giải mã"

    # Kiểm tra khứ hồi trên một số giá trị biên.
    for word in (0x0000, 0x0001, 0x8000, 0xFFFF):
        rks = expand_key((word,) * KEY_WORDS)
        block = (word, word ^ MASK)
        assert decrypt(encrypt(block, rks), rks) == block, "sai khứ hồi"

    print("Tất cả kiểm thử đều đạt.")


if __name__ == "__main__":
    _self_test()
