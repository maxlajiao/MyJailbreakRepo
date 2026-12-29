#!/usr/bin/env python3
"""从 debs/*.deb 生成 apt/Cydia 源索引与展示页数据。只依赖 Python 标准库。"""
import bz2
import gzip
import hashlib
import io
import json
import lzma
import os
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DEBS = ROOT / "debs"
GENERATED = ("Filename:", "Size:", "MD5sum:", "SHA256:")


def load_conf():
    conf = {}
    for line in (ROOT / "repo.conf").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            conf[k.strip()] = v.strip()
    return conf


def ar_members(path):
    data = path.read_bytes()
    if not data.startswith(b"!<arch>\n"):
        raise ValueError(f"不是 ar 归档: {path.name}")
    pos = 8
    while pos + 60 <= len(data):
        hdr = data[pos:pos + 60]
        name = hdr[:16].decode("ascii", "replace").strip().rstrip("/")
        size = int(hdr[48:58].decode("ascii", "replace").strip())
        pos += 60
        yield name, data[pos:pos + size]
        pos += size + (size % 2)


def read_control(path):
    for name, blob in ar_members(path):
        if not name.startswith("control.tar"):
            continue
        if name.endswith(".gz"):
            raw = gzip.decompress(blob)
        elif name.endswith(".xz"):
            raw = lzma.decompress(blob)
        elif name.endswith(".bz2"):
            raw = bz2.decompress(blob)
        elif name.endswith(".zst"):
            raw = subprocess.check_output(["zstd", "-dc"], input=blob)
        else:
            raw = blob
        with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
            for member in tf.getmembers():
                if member.isfile() and os.path.basename(member.name) == "control":
                    return tf.extractfile(member).read().decode("utf-8", "replace")
    raise ValueError(f"找不到 control: {path.name}")


def field(control, key):
    for line in control.splitlines():
        if line.lower().startswith(key.lower() + ":"):
            return line.split(":", 1)[1].strip()
    return ""


def git_dates():
    if not (ROOT / ".git").exists():
        return {}
    out = subprocess.run(
        ["git", "-c", "core.quotepath=false", "log", "--format=@%cI", "--name-only", "--", "debs/"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if out.returncode != 0:
        return {}
    dates, cur = {}, ""
    for line in out.stdout.splitlines():
        if line.startswith("@"):
            cur = line[1:]
        elif line.startswith("debs/") and line not in dates:
            dates[line] = cur
    return dates


def build_packages():
    entries, meta = [], []
    staged = git_dates()
    for path in sorted(DEBS.glob("*.deb")):
        blob = path.read_bytes()
        control = read_control(path).strip()
        fname = f"debs/{path.name}"
        lines = [l for l in control.splitlines() if not l.startswith(GENERATED)]
        lines += [
            f"Filename: {fname}",
            f"Size: {len(blob)}",
            f"MD5sum: {hashlib.md5(blob).hexdigest()}",
            f"SHA256: {hashlib.sha256(blob).hexdigest()}",
        ]
        entries.append("\n".join(lines))
        date = staged.get(fname) or datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        desc = field(control, "Description").splitlines()
        meta.append({
            "package": field(control, "Package"),
            "name": field(control, "Name") or field(control, "Package"),
            "version": field(control, "Version"),
            "architecture": field(control, "Architecture"),
            "description": desc[0] if desc else "",
            "filename": fname,
            "size": len(blob),
            "date": date,
            "depiction": field(control, "Depiction"),
        })
    return ("\n\n".join(entries) + "\n").encode("utf-8") if entries else b"", meta, staged


def write_release(conf, packages, gz):
    archs = sorted({line.split(":", 1)[1].strip() for line in packages.decode("utf-8", "replace").splitlines()
                    if line.startswith("Architecture:")})
    arch_line = " ".join(archs) if archs else "iphoneos-arm64e iphoneos-arm"
    lines = [
        f"Origin: {conf['REPO_ORIGIN']}",
        f"Label: {conf['REPO_LABEL']}",
        "Suite: stable",
        "Version: 1.0",
        "Codename: ios",
        f"Architectures: {arch_line}",
        "Components: main",
        f"Date: {datetime.now(timezone.utc).strftime('%a, %d %b %Y %H:%M:%S UTC')}",
        f"Description: {conf['REPO_DESC']}（{arch_line}）",
        f"Support: {conf['SOURCE_URL']}",
    ]
    for alg, fn in (("MD5Sum", hashlib.md5), ("SHA256", hashlib.sha256)):
        lines.append(f"{alg}:")
        for name, blob in (("Packages", packages), ("Packages.gz", gz)):
            lines.append(f" {fn(blob).hexdigest()} {len(blob)} {name}")
    (ROOT / "Release").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_readme(conf, meta, archs):
    src = conf["SOURCE_URL"]
    sileo = f"sileo://source/{src}"
    irisin = f"irisin://repository/add?url={quote(src, safe='')}"
    arch_badge = " · ".join(archs) if archs else "arm64e / arm64"
    body = f"""![源图标]({src}CydiaIcon.png)

# {conf['REPO_TITLE']}

![typing](https://readme-typing-svg.demolab.com/?font=Fira%20Code&weight=600&size=24&pause=1000&color=4FC3F7&center=true&vCenter=true&width=620&height=50&random=false&lines={quote(conf['REPO_TITLE'])}%3BMy%20Jailbreak%20Repo%3B{quote(arch_badge)})

![](https://img.shields.io/badge/Packages-{len(meta)}-4FC3F7?style=for-the-badge) ![](https://img.shields.io/badge/Arch-{quote(arch_badge, safe='.-')}-30363D?style=for-the-badge) ![](https://img.shields.io/badge/Suite-stable-34C759?style=for-the-badge)

{conf['SOURCE_NOTE']}

---

## 一键添加源

[![添加到 Sileo](https://img.shields.io/badge/%E6%B7%BB%E5%8A%A0%E5%88%B0%20Sileo-2E9F8E?style=for-the-badge)]({sileo}) [![添加到 Irisin](https://img.shields.io/badge/%E6%B7%BB%E5%8A%A0%E5%88%B0%20Irisin-34C759?style=for-the-badge)]({irisin})

手动添加请复制源地址：

```
{src}
```

在 Sileo / Irisin 的「软件源」中点「编辑」→「添加」，粘贴上面的地址即可。iPhone 上直接点按钮会自动跳转添加。

---

## 上架自己的插件

1. 把 `scripts/export-from-phone.sh` 传到手机，NewTerm 里运行 `bash export-from-phone.sh <包名>` 导出 `.deb`
2. 把导出的 `.deb` 放进本仓库 `debs/` 目录并推送
3. GitHub Actions 会自动重建 `Packages`、`Packages.gz`、`Release`，刷新源即可看到

导出的架构由插件本身决定，索引会自动识别，不限制 arm64e 或 arm64。

---

## 免责声明

所有插件版权归原作者所有，本源仅作个人备份与自用分享。安装前请自行确认来源与兼容性，越狱有风险。

[![](https://img.shields.io/badge/%E6%BA%90%E4%B8%BB%E9%A1%B5-{conf['GITHUB_USER']}.github.io-4FC3F7?style=for-the-badge&logo=githubpages&logoColor=white)]({src})
"""
    (ROOT / "README.md").write_text(body, encoding="utf-8")


def main():
    conf = load_conf()
    user, repo = conf["GITHUB_USER"], conf["REPO_NAME"]
    conf["SOURCE_URL"] = f"https://{user}.github.io/" + (f"{repo}/" if repo else "")
    os.makedirs(DEBS, exist_ok=True)
    packages, meta, staged = build_packages()
    gz = gzip.compress(packages, mtime=0)
    (ROOT / "Packages").write_bytes(packages)
    (ROOT / "Packages.gz").write_bytes(gz)
    dates = staged.copy()
    for item in meta:
        dates.setdefault(item["filename"], item["date"])
    (ROOT / "dates.json").write_text(json.dumps(dates, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    archs = sorted({m["architecture"] for m in meta if m["architecture"]})
    write_release(conf, packages, gz)
    data = {"config": conf, "packages": meta, "dates": dates}
    (ROOT / "data.js").write_text("window.REPO_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
    write_readme(conf, meta, archs)
    print(f"索引完成: {len(meta)} 个包, 架构: {', '.join(archs) or '未上架（默认双架构）'}, 源地址: {conf['SOURCE_URL']}")


if __name__ == "__main__":
    main()
