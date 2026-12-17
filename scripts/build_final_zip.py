"""构建最终提交目录和 ZIP。视频按用户要求不录制，只放入录制步骤与稿子。"""
from __future__ import annotations

import os
import shutil
import zipfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE = os.path.dirname(BASE)
SUBMIT_NAME = "24软件工程一班-24111802044-邵俊杨-最终个人软件"
BUILD = os.path.join(WORKSPACE, ".tmp", "final_build")
ROOT = os.path.join(BUILD, SUBMIT_NAME)

IGNORE = {
    ".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv",
    "node_modules", "logs", "exports", "report", "dist", "build", ".idea", ".vscode",
}
IGNORE_EXT = {".pyc", ".pyo", ".log"}


def ignore(dir_path, names):
    result = []
    for n in names:
        if n in IGNORE or n == ".env" or n.startswith(".env.") and n != ".env.example":
            result.append(n)
        elif os.path.splitext(n)[1].lower() in IGNORE_EXT:
            result.append(n)
    return result


def main():
    if os.path.exists(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(ROOT)
    shutil.copytree(BASE, os.path.join(ROOT, "source"), ignore=ignore)

    files = [
        "24软件工程一班-24111802044-邵俊杨-最终个人软件设计与实现.pdf",
        "24软件工程一班-24111802044-邵俊杨-答辩PPT.pptx",
        "24软件工程一班-24111802044-邵俊杨-演示视频录制步骤与稿子.pdf",
        "24软件工程一班-24111802044-邵俊杨-演示视频录制步骤与稿子.md",
    ]
    for name in files:
        shutil.copy2(os.path.join(BASE, "report", name), os.path.join(ROOT, name))

    zip_path = os.path.join(WORKSPACE, SUBMIT_NAME + ".zip")
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as zf:
        for dirpath, dirnames, filenames in os.walk(ROOT):
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, BUILD)
                zf.write(full, rel)
    print("zip", zip_path, "bytes", os.path.getsize(zip_path))


if __name__ == "__main__":
    main()
