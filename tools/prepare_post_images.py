#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""n2vana 사진 없는 글에 넣을 사용자 실사 사진을 웹용(최대 폭 1200px)으로 저장한다.

원본: /workspace/attachments/2026-12-20/
대상: n2vana-site/static/images/posts/<slug>-NN-<설명>.jpg
- EXIF 방향을 바로잡고, 메타데이터를 제거하며, JPEG 품질 84로 최적화한다.
- 얼굴이 식별되는 사진(IMG_7025 등)은 넣지 않는다.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT.parent / "attachments" / "2026-12-20"
OUT = ROOT / "static" / "images" / "posts"

MAX_W = 1200
MAX_H = 1500

# (원본 파일명, 저장 파일명)
PHOTOS: list[tuple[str, str]] = [
    # --- 드랙와셔 젖음 자가정비 (2026-10-05) ---
    ("IMG_6948-872d79b76dde496b9c12d67892b4d4f2.jpg", "2026-10-05-drag-washer-01-overview.jpg"),
    ("IMG_6935-c2d3b622a29548b9b9497f1cd56fa42b.jpg", "2026-10-05-drag-washer-02-wet-felt.jpg"),
    ("IMG_6931-42b96853777a46d7afc65c599cfaad41.jpg", "2026-10-05-drag-washer-03-felt-in-spool.jpg"),
    ("IMG_6947-5778e2713d7849b59515888b3fad67b8.jpg", "2026-10-05-drag-washer-04-parts-order.jpg"),
    ("IMG_6946-12ca8c1467ed4d8fadb6adeadb69bd94.jpg", "2026-10-05-drag-washer-05-two-reels.jpg"),
    ("IMG_6945-98b36a6ce466438094c398255e75ede9.jpg", "2026-10-05-drag-washer-06-spool-inside.jpg"),
    ("IMG_6939-09be91d0aa024ef68800b41d1ca48850.jpg", "2026-10-05-drag-washer-07-towel-residue.jpg"),
    # --- 인천 산란 갑오징어 10가지 비밀 (2026-08-05) ---
    ("IMG_6899-e7039302c7244d0aab84553ff60350e1.jpg", "2026-08-05-cuttlefish-10-secrets-01-catch.jpg"),
    ("IMG_7043-c316bd6452f442309cbd5218e02f1966.jpg", "2026-08-05-cuttlefish-10-secrets-02-hit-egi.jpg"),
    ("IMG_7042-1608a68723be429386a1eb8d62b9d703.jpg", "2026-08-05-cuttlefish-10-secrets-03-hit.jpg"),
    ("IMG_7037-5109e9f746bd4de49bc27f7103db598b.jpg", "2026-08-05-cuttlefish-10-secrets-04-pink-egi.jpg"),
    ("IMG_7018-1ee9ec975dc3464a91bfb1255689af1d.jpg", "2026-08-05-cuttlefish-10-secrets-05-egi-colors.jpg"),
    # --- 인천 산란 갑오징어 드랙 세팅 (2026-08-05) ---
    ("IMG_7042-1608a68723be429386a1eb8d62b9d703.jpg", "2026-08-05-drag-setting-01-hit.jpg"),
    ("IMG_7043-c316bd6452f442309cbd5218e02f1966.jpg", "2026-08-05-drag-setting-02-hookset.jpg"),
    ("IMG_7044-dbd95e46b64e4db28595c80552a441b7.jpg", "2026-08-05-drag-setting-03-pink-egi.jpg"),
    # --- 갑오징어 연질대 (2026-08-05) ---
    ("IMG_7035-6e1c574c7aff4253802be1898fef1819.jpg", "2026-08-05-soft-rod-01-cast.jpg"),
    ("IMG_7034-d58840b21f874b99b3358046a393e604.jpg", "2026-08-05-soft-rod-02-rod-reel.jpg"),
    ("IMG_7036-df0c6f79b4de48d4ac8d9c0f1ab53c8d.jpg", "2026-08-05-soft-rod-03-reel.jpg"),
    ("IMG_7040-43faced8c8be420a957743f955a74311.jpg", "2026-08-05-soft-rod-04-rod-blank.jpg"),
    ("IMG_7037-5109e9f746bd4de49bc27f7103db598b.jpg", "2026-08-05-soft-rod-05-pink-egi.jpg"),
    # --- 알리산 문어대 리뷰 (2026-08-10) ---
    ("IMG_7092-e885f611dab7459887b46bf451d7d94e.jpg", "2026-08-10-ali-octopus-rod-01-rod.jpg"),
    ("IMG_7091-0c597ecf47924dff9866e4a26b68abb5.jpg", "2026-08-10-ali-octopus-rod-02-grip.jpg"),
    ("IMG_8019-2e2daefbe1134cbba9957611c5f05f1e.jpg", "2026-08-10-ali-octopus-rod-03-two-rods.jpg"),
    ("EF6504FA-30E1-43AA-99BB-E2C6A8B1E57A-db788f8105d3450ab7d5916bf45de6a6.jpg", "2026-08-10-ali-octopus-rod-04-on-boat.jpg"),
    # --- 주꾸미 준비물 (2026-08-28) ---
    ("IMG_6826-19afcc62c249489c8051b0215a5fd626.jpg", "2026-08-28-jukkumi-prep-01-egi-case.jpg"),
    ("IMG_7018-1ee9ec975dc3464a91bfb1255689af1d.jpg", "2026-08-28-jukkumi-prep-02-egi-set.jpg"),
    ("IMG_7021-a2275753f5dc4f9aabc9170ce2f15258.jpg", "2026-08-28-jukkumi-prep-03-egi-lineup.jpg"),
    ("IMG_6672-90996d57f2ed4ad3b4738b00dcb27579.jpg", "2026-08-28-jukkumi-prep-04-braid-reel.jpg"),
    ("IMG_6563-ed737e0d1b96483694d4eea339697f35.jpg", "2026-08-28-jukkumi-prep-05-shop-tools.jpg"),
    # --- 세피아 CI4+ S806ML 실사 (비교 글·리뷰 글) ---
    ("IMG_1225-646d2697d01e4c2b9cbfb13bfa32806c.jpg", "2026-07-28-sephia-ci4-vs-xr-01-rod.jpg"),
    ("IMG_1225-646d2697d01e4c2b9cbfb13bfa32806c.jpg", "2026-10-06-sephia-ci4-review-01-rod.jpg"),
    # --- 스풀 염분 제거 (2026-08-05) ---
    ("IMG_6932-280cd04ae8a045c58a316bf3d86fcd27.jpg", "2026-08-05-spool-salt-01-spool-inside.jpg"),
    ("IMG_6673-5a932f45fc184cc080743bc7058d050c.jpg", "2026-08-05-spool-salt-02-reel-detail.jpg"),
    # --- 12합사 vs 4합사 (2026-07-18) ---
    ("IMG_6672-90996d57f2ed4ad3b4738b00dcb27579.jpg", "2026-07-18-12braid-01-braid-reel.jpg"),
    # --- 강릉 피문어 글들 (2026-08-10 / 20 / 22 / 23) ---
    ("IMG_0431-a9178c5b038d4cf99a92de7d80842a08.jpg", "2026-08-gangneung-boat-sunset-rod.jpg"),
    ("IMG_0430-bce234adda8443e19a1d4624a8edec9b.jpg", "2026-08-gangneung-boat-rod-braid.jpg"),
    ("IMG_0420-58f4e509ad384556954ac2ef1007a2cf.jpg", "2026-08-gangneung-harbor-boats.jpg"),
    ("IMG_0983-5dfd09b3e50841019e05e525e18cb540.jpg", "2026-08-pi-octopus-sukhoe.jpg"),
    ("IMG_0200-134e02792fd94bc99ae201d5ee3e6184.jpg", "2026-08-gangneung-octopus-rail.jpg"),
    ("IMG_0201-5765aef987d84af79cd2c9d0cbc25555.jpg", "2026-08-gangneung-octopus-icebox.jpg"),
    ("IMG_0205-8c858d74e0c1492fb8fe9f531162a5ea.jpg", "2026-08-gangneung-octopus-board.jpg"),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for src_name, dst_name in PHOTOS:
        src = SRC / src_name
        if not src.is_file():
            raise SystemExit(f"원본 사진 없음: {src}")
        img = Image.open(src)
        img = ImageOps.exif_transpose(img).convert("RGB")
        w, h = img.size
        if w > MAX_W:
            h = round(h * MAX_W / w)
            w = MAX_W
        if h > MAX_H:
            w = round(w * MAX_H / h)
            h = MAX_H
        if (w, h) != img.size:
            img = img.resize((w, h), Image.LANCZOS)
        dst = OUT / dst_name
        # 메타데이터(EXIF·GPS 등) 없이 저장
        img.save(dst, "JPEG", quality=84, optimize=True, progressive=True)
        total += dst.stat().st_size
        print(f"{dst_name:56s} {w}x{h}  {dst.stat().st_size // 1024}KB")
    print(f"총 {len(PHOTOS)}장, {total / 1024 / 1024:.1f}MB")


if __name__ == "__main__":
    main()
