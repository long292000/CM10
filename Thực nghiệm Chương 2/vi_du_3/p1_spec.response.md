# Nhật ký LLM — Ví dụ 3, B1 (phiếu đặc tả)
# Mô hình: claude-sonnet (tác tử con, ngữ cảnh mới, không công cụ, tool_uses = 0, 21,7 s), ngày 27/12/2026
# Câu lệnh: xem p1_spec.txt (kèm câu mở đầu "Không dùng bất kỳ công cụ nào ... Chỉ trả lời từ hiểu biết của bạn.")
# Câu trả lời nguyên văn:

# Phiếu đặc tả kỹ thuật: SPECK32/64

**Tài liệu gốc:** R. Beaulieu, D. Shors, J. Smith, S. Treatman-Clark, B. Weeks, L. Wingers, "The SIMON and SPECK Families of Lightweight Block Ciphers", Cryptology ePrint Archive 2013/404.

**Về nguồn trích dẫn:** phiếu được soạn hoàn toàn từ trí nhớ, theo yêu cầu không dùng công cụ. Tôi chưa mở tài liệu gốc và chưa chạy mã kiểm tra vectơ. Số mục, số bảng và phụ lục ghi dưới đây là theo trí nhớ, **cần đối chiếu với bản PDF** trước khi dùng chính thức.

## 1. Tham số

| Tham số | Ký hiệu | Giá trị | Vị trí trong tài liệu gốc |
|---|---|---|---|
| Kích thước từ | n | 16 bit | Mục 4, Bảng 4.1 |
| Kích thước khối | 2n | 32 bit | Mục 4, Bảng 4.1 |
| Số từ khóa | m | 4 | Mục 4, Bảng 4.1 |
| Kích thước khóa | mn | 64 bit | Mục 4, Bảng 4.1 |
| Số vòng | T | 22 | Mục 4, Bảng 4.1 |
| Hằng số xoay phải | α | 7 | Mục 4, Bảng 4.1 |
| Hằng số xoay trái | β | 2 | Mục 4, Bảng 4.1 |

Cặp α = 7, β = 2 chỉ dùng cho SPECK32/64. Các biến thể khác của SPECK dùng α = 8, β = 3.

## 2. Ký hiệu

- `⊕`: XOR từng bit.
- `+`: cộng modulo 2^16.
- `S^j`: xoay vòng trái j bit trên từ 16 bit.
- `S^-j`: xoay vòng phải j bit.

## 3. Hàm vòng

*Vị trí: Mục 4, tiểu mục về hàm vòng (4.1).*

Trạng thái gồm hai từ (x, y), trong đó x là từ cao. Với khóa vòng k:

```
R_k(x, y) = ( (S^-7 x + y) ⊕ k,
              S^2 y ⊕ (S^-7 x + y) ⊕ k )
```

Thực hiện tuần tự:

```
x = ((x >>> 7) + y) mod 2^16
x = x ⊕ k
y = (y <<< 2) ⊕ x
```

**Mã hóa:** áp dụng R_{k_0}, R_{k_1}, ..., R_{k_21} theo thứ tự.

**Giải mã:** dùng khóa vòng theo thứ tự ngược, từ k_21 về k_0, với hàm nghịch đảo:

```
y = (y ⊕ x) >>> 2
x = (((x ⊕ k) - y) mod 2^16) <<< 7
```

## 4. Lược đồ sinh khóa

*Vị trí: Mục 4, tiểu mục về lược đồ sinh khóa (4.2).*

Khóa chủ gồm bốn từ 16 bit: K = (l_2, l_1, l_0, k_0).

Với i = 0, 1, ..., T−2 (tức 0 đến 20):

```
l_{i+3} = (k_i + S^-7 l_i) ⊕ i
k_{i+1} = S^2 k_i ⊕ l_{i+3}
```

Khóa vòng thứ i là k_i, với i = 0, ..., 21. Lược đồ này dùng lại chính hàm vòng, trong đó chỉ số i đóng vai trò khóa vòng.

## 5. Thứ tự từ khi viết vectơ kiểm thử

*Vị trí: Mục 4 (định nghĩa khóa K) và phụ lục vectơ kiểm thử của SPECK.*

- **Khóa:** viết từ trái sang phải là `l_2 l_1 l_0 k_0`. Từ **ngoài cùng bên phải** là k_0, tức khóa vòng đầu tiên.
- **Bản rõ và bản mã:** viết là `x y`, từ bên trái là x.
- Với vectơ ở mục 6: l_2 = `0x1918`, l_1 = `0x1110`, l_0 = `0x0908`, k_0 = `0x0100`.

Khi chuyển sang mảng byte, thứ tự byte là quy ước của từng bản cài đặt. Cần kiểm tra quy ước này trước khi so với thư viện khác.

## 6. Vectơ kiểm thử chính thức

*Vị trí: phụ lục vectơ kiểm thử SPECK của tài liệu gốc, dòng Speck32/64. Tôi nhớ đây là Phụ lục C nhưng không chắc về chữ cái phụ lục.*

| Mục | Giá trị (hexa, theo từ 16 bit) |
|---|---|
| Khóa | `1918 1110 0908 0100` |
| Bản rõ | `6574 694c` |
| Bản mã | `a868 42f2` |

## 7. Mức độ tin cậy

| Nội dung | Mức tin cậy |
|---|---|
| Tham số, hàm vòng, lược đồ sinh khóa, thứ tự từ, vectơ kiểm thử | Cao (nhớ rõ), nhưng chưa đối chiếu hay chạy thử |
| Số mục 4 và Bảng 4.1 | Khá, cần đối chiếu |
| Số tiểu mục 4.1, 4.2 và chữ cái phụ lục | Thấp, bắt buộc đối chiếu |

ePrint 2013/404 có thể có nhiều bản sửa đổi, nên khi đối chiếu hãy ghi lại ngày của bản PDF đã dùng.
