"""Tách nét theo khung vật thể (regions) — trường hợp gom theo khoảng cách bị dính thành 1."""
import cv2
import numpy as np

from pipeline import strokes


def two_shapes():
    """Hình vuông trái (tô đỏ) + hình tròn phải, nối bằng 1 đường mực → dính thành 1 cụm."""
    img = np.full((400, 800, 3), 255, np.uint8)
    cv2.rectangle(img, (60, 120), (300, 340), (0, 0, 220), -1)
    cv2.rectangle(img, (60, 120), (300, 340), (0, 0, 0), 8)
    cv2.circle(img, (600, 230), 120, (0, 0, 0), 8)
    cv2.line(img, (300, 230), (480, 230), (0, 0, 0), 8)
    return img


def owner_of(meta, e):
    xs = [x for s in meta["elements"][e]["strokes"] for x, _ in s]
    return np.median(xs)


def test_khong_co_khung_thi_dinh_thanh_1():
    _, _, _, meta = strokes.extract(two_shapes())
    assert sum(1 for el in meta["elements"] if el["strokes"]) == 1


def test_chia_theo_khung_dung_thu_tu():
    # khung tròn trước, vuông sau (thứ tự được nhắc), thêm 1 khung không có gì
    regions = [[0.55, 0.1, 0.95, 0.9], [0.05, 0.25, 0.4, 0.9], [0.0, 0.0, 0.02, 0.02]]
    color, _, labels, meta = strokes.extract(two_shapes(), regions=regions)
    assert len(meta["elements"]) == 3
    assert owner_of(meta, 0) > 540 > owner_of(meta, 1)  # canvas 1080 ngang: tròn bên phải, vuông bên trái
    assert meta["elements"][1]["has_color"] and not meta["elements"][0]["has_color"]
    assert meta["elements"][2]["strokes"] == []  # vẫn giữ chỗ để cue thứ 3 khớp đúng vật thể
    red = (color[:, :, 2] > 150) & (color[:, :, 0] < 80)
    assert (labels[red] == 2).mean() > 0.99  # màu tô theo đúng vật thể


def test_net_lien_tay_ve_cung_nguoi_va_giu_net_roi_cua_vat_nho():
    img = np.full((300, 300, 3), 255, np.uint8)
    cv2.rectangle(img, (40, 65), (150, 245), (0, 0, 0), 6)
    cv2.line(img, (150, 160), (205, 160), (0, 0, 0), 6)
    regions = [[0.1, 0.15, 0.72, 0.85], [0.50, 0.39, 0.77, 0.62]]
    _, _, _, meta = strokes.extract(img, regions=regions)
    assert meta["merged_elements"] == {2: 1}
    assert max(x for s in meta["elements"][0]["strokes"] for x, _ in s) > 950
    assert not meta["elements"][1]["strokes"]

    cv2.circle(img, (206, 130), 8, (0, 0, 0), 4)
    _, _, _, meta = strokes.extract(img, regions=regions)
    assert "merged_elements" not in meta
    assert meta["elements"][1]["strokes"]
    assert max(x for s in meta["elements"][0]["strokes"] for x, _ in s) > 900


def test_gop_khung_chong_lon_khi_cat_mang_mau_va_thieu_phan_rieng():
    img = np.full((400, 400, 3), 255, np.uint8)
    cv2.rectangle(img, (130, 40), (270, 355), (240, 120, 10), -1)
    cv2.rectangle(img, (130, 40), (270, 355), (0, 0, 0), 6)
    cv2.line(img, (45, 180), (130, 180), (0, 0, 0), 6)
    # Khung ngang cắt qua phần lớn mảng xanh và chỉ có nét mực ở phần riêng.
    regions = [[0.30, 0.07, 0.70, 0.92], [0.10, 0.14, 0.60, 0.80]]
    _, _, labels, meta = strokes.extract(img, regions=regions)
    assert meta["merged_elements"] == {2: 1}
    assert not meta["elements"][1]["strokes"]
    assert set(np.unique(labels)) == {0, 1}


def test_vien_khung_chong_theo_mau_ke_va_khong_nhay_qua_khe_trang():
    ink = np.zeros((35, 30), bool)
    ink[10:15, 3:26] = True
    ink[17, 10] = True
    fill = np.zeros(ink.shape, np.uint16)
    fill[:10, 3:17] = 2
    fill[15:25, 14:26] = 1
    rects = [(0, 0, 22, 25), (5, 0, 29, 25)]
    owner, multiple = strokes.overlap_ink_owner(rects, ink, fill, brush=5)

    assert owner[14, 6] == 2
    assert multiple[12, 15] and owner[12, 15] == 1
    assert owner[10, 22] == 1
    assert owner[12, 23] == owner[17, 10] == 0
