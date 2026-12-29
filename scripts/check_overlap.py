"""比對文字有沒有照抄不能公開的參考資料（例如課程講義）。

參考資料只在本機存成指紋（雜湊），原文不進這個 repo。

  建指紋：python scripts/check_overlap.py build 講義1.txt 講義2.txt
  比對  ：python scripts/check_overlap.py check method/*.md

只抓得到字句照抄。換字改寫、照搬順序和分類，要靠人看。
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINGERPRINTS = ROOT / ".internal" / "course_fingerprints.txt"
RUN = 12  # 連續幾個字相同就算照抄
ENGLISH_WORDS = 8  # 整段都是英文時改數單字，不然人名、書名、機構名都會中

# PDF 轉文字常把部首字（一、大、高⋯⋯）弄丟或換成另一組編碼，所以兩邊都先拿掉再比。
RADICALS = {unicodedata.normalize("NFKC", chr(c)) for c in range(0x2F00, 0x2FD6)}


def normalize(text: str) -> tuple[str, list[int]]:
    """只留中文字和英數。回傳（整理過的文字, 每個字在原文的位置）。"""
    chars, positions = [], []
    for i, raw in enumerate(text):
        for ch in unicodedata.normalize("NFKC", raw).lower():
            if ch.isalnum() and ch not in RADICALS:
                chars.append(ch)
                positions.append(i)
    return "".join(chars), positions


def fingerprint(piece: str) -> str:
    return hashlib.blake2b(piece.encode("utf-8"), digest_size=8).hexdigest()


def build(files: list[Path], out: Path = FINGERPRINTS) -> int:
    """加進現有的指紋，所以有新教材時只要給新的檔。"""
    prints = load(out) if out.exists() else set()
    for f in files:
        text, _ = normalize(f.read_text(encoding="utf-8", errors="replace"))
        prints.update(fingerprint(text[i:i + RUN]) for i in range(len(text) - RUN + 1))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# run={RUN}\n" + "\n".join(sorted(prints)) + "\n", encoding="utf-8")
    return len(prints)


def load(path: Path = FINGERPRINTS) -> set[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != f"# run={RUN}":
        raise ValueError(f"{path.name} 是用別的長度建的，請重建指紋")
    return set(lines[1:])


def is_copy(piece: str) -> bool:
    return any(ord(c) > 0x2E7F for c in piece) or len(re.findall(r"[A-Za-z0-9]+", piece)) >= ENGLISH_WORDS


def find(text: str, prints: set[str]) -> list[tuple[int, int, str]]:
    """回傳每一段照抄：（行號, 連續幾個字, 原文）。"""
    clean, positions = normalize(text)
    found, start = [], None
    last = len(clean) - RUN
    for i in range(last + 2):
        hit = i <= last and fingerprint(clean[i:i + RUN]) in prints
        if hit and start is None:
            start = i
        elif not hit and start is not None:
            end = i - 1 + RUN  # 最後一個命中的片段到這裡為止
            a, b = positions[start], positions[end - 1]
            if is_copy(text[a:b + 1]):
                found.append((text.count("\n", 0, a) + 1, end - start, text[a:b + 1].replace("\n", " ")))
            start = None
    return found


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="比對有沒有照抄不能公開的參考資料")
    ap.add_argument("command", choices=["build", "check"])
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    files = [Path(p) for pattern in args.files for p in (glob.glob(pattern) or [pattern])]

    if args.command == "build":
        print(f"{len(files)} 份參考資料，{build(files)} 個指紋，存在 {FINGERPRINTS.relative_to(ROOT)}")
        return 0

    prints, bad = load(), 0
    for f in files:
        for line, length, piece in find(f.read_text(encoding="utf-8"), prints):
            bad += 1
            print(f"{f}:{line} 連續 {length} 字相同：{piece}")
    print(f"比對 {len(files)} 個檔，{bad} 段照抄")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
