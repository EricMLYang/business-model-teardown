"""commit 前的檢查。這個 repo 是公開的，任何一項不過就擋下來。

啟用（每台電腦做一次）：git config core.hooksPath .githooks

不能公開的字串放在 .internal/denylist.txt，一行一個；.internal/ 只留在本機。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import PurePosixPath

import check_overlap

DENYLIST = check_overlap.ROOT / ".internal" / "denylist.txt"
LOCAL_ONLY = (".internal/", "drafts/", "companies/_local/")
CONTENT = ("method/", "companies/", "patterns/", "industries/", "judgments/")
MATERIAL = {".pdf", ".ppt", ".pptx", ".key", ".doc", ".docx", ".epub", ".zip", ".7z", ".rar",
            ".mp3", ".mp4", ".m4a", ".mov", ".wav"}
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".heic"}
# 分成兩段寫，這個檔才不會擋到自己
LOCAL_PATH = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]|/[cC]/Us" r"ers/|/Us" r"ers/[^/\s]+/|/ho" r"me/[^/\s]+/")
PRIVATE_IP = re.compile(r"(?<![\d.])(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}(?![\d.])")


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], capture_output=True).stdout


def front_status(text: str) -> str | None:
    head = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    found = head and re.search(r"^status:[ \t]*([A-Za-z]+)", head.group(1), re.M)
    return found.group(1) if found else None


def filled_by_agent(path: str) -> bool:
    """公司的資料檔（companies/tsmc/tsmc.md）是 Agent 填的草稿，作者沒讀過也能 commit，頁面會標明。
    同一個資料夾裡作者寫的 README.md 不算，照樣要讀過。"""
    parts = PurePosixPath(path).parts
    return path == "companies/README.md" or (len(parts) == 3 and parts[0] == "companies" and parts[2] == parts[1] + ".md")


def check_identity(deny: list[str]) -> list[str]:
    if not git("config", "--get", "user.email").strip():
        return ["沒有設定署名信箱，git 會自動帶上電腦的帳號。先跑：git config user.email <公開用的信箱>"]
    ident = (git("var", "GIT_AUTHOR_IDENT") + git("var", "GIT_COMMITTER_IDENT")).decode("utf-8", "replace").lower()
    return ["署名含有 denylist 的字串，換成公開用的名字和信箱"] if any(d in ident for d in deny) else []


def check_file(path: str, data: bytes, deny: list[str], prints: set[str]) -> list[str]:
    suffix = PurePosixPath(path).suffix.lower()
    if path.startswith(LOCAL_ONLY):
        return [f"{path}：只留在本機的資料夾"]
    if any(d in path.lower() for d in deny):
        return [f"{path}：檔名有 denylist 的字串"]
    if suffix in MATERIAL:
        return [f"{path}：講義、投影片、影音和壓縮檔不進來"]
    if suffix in IMAGES and not path.startswith("assets/"):
        return [f"{path}：圖片只放 assets/，而且要是自己畫的"]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return [] if suffix in IMAGES else [f"{path}：不是文字檔"]

    problems = []
    for n, line in enumerate(text.splitlines(), 1):
        if LOCAL_PATH.search(line):
            problems.append(f"{path}:{n} 有本機路徑")
        if PRIVATE_IP.search(line):
            problems.append(f"{path}:{n} 有內網 IP")
        if any(d in line.lower() for d in deny):
            problems.append(f"{path}:{n} 有 denylist 的字串")
    if path.startswith(CONTENT) and path.endswith(".md") and "_template" not in path and not filled_by_agent(path) and front_status(text) != "read":
        problems.append(f"{path}：作者還沒讀過（status 不是 read）")
    for n, length, piece in check_overlap.find(text, prints):
        problems.append(f"{path}:{n} 跟課程講義連續 {length} 字相同：{piece[:40]}")
    return problems


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    missing = [p.name for p in (DENYLIST, check_overlap.FINGERPRINTS) if not p.exists()]
    if missing:
        print(f"擋下 commit：.internal/ 少了 {'、'.join(missing)}，從原本的電腦複製過來再試。")
        return 1
    deny = [s.strip().lower() for s in DENYLIST.read_text(encoding="utf-8").splitlines()
            if s.strip() and not s.startswith("#")]
    prints = check_overlap.load()

    staged = git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR").decode("utf-8").split("\0")[:-1]
    problems = check_identity(deny)
    for path in staged:
        problems += check_file(path, git("show", f":{path}"), deny, prints)

    if problems:
        print(f"擋下 commit，有 {len(problems)} 個問題：")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print(f"commit 檢查通過（{len(staged)} 個檔）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
