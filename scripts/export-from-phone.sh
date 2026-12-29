#!/bin/bash
# 在越狱 iPhone 的 NewTerm 中运行：bash export-from-phone.sh <包名>
# 把当前已安装的插件重新打包成 .deb，导出到当前目录。
set -e
PKG="$1"
[ -n "$PKG" ] || { echo "用法: bash export-from-phone.sh <包名>"; echo "查看包名: dpkg -l | grep -i 关键词"; exit 1; }
[ "$(id -u)" = "0" ] || { echo "请以 root 运行: su root -c 'bash export-from-phone.sh $PKG'"; exit 1; }

BASE=""
[ -d /var/jb ] && BASE="/var/jb"
export PATH="$BASE/usr/bin:$BASE/usr/sbin:$PATH"
STATUS="$BASE/var/lib/dpkg/status"
INFO="$BASE/var/lib/dpkg/info/$PKG"

# 从 dpkg status 提取该包的 control 段
awk -v p="$PKG" '
  /^$/ { if (found) exit; next }
  /^Package:/ { found = ($2 == p); if (found) print; next }
  found && /^Status:/ { next }
  found && /^Conffiles:/ { skip = 1; next }
  found && skip && /^ / { next }
  found { skip = 0; print }
' "$STATUS" > /tmp/ctl_$$.txt
[ -s /tmp/ctl_$$.txt ] || { echo "找不到已安装包: $PKG"; exit 1; }

VER=$(awk -F': ' '/^Version:/{print $2; exit}' /tmp/ctl_$$.txt)
ARCH=$(awk -F': ' '/^Architecture:/{print $2; exit}' /tmp/ctl_$$.txt)
[ -f "$INFO.list" ] || { echo "找不到文件列表: $INFO.list"; exit 1; }

TMP="/tmp/repack_$$"
mkdir -p "$TMP/DEBIAN"
cp /tmp/ctl_$$.txt "$TMP/DEBIAN/control"
rm -f /tmp/ctl_$$.txt
for f in conffiles preinst postinst prerm postrm triggers; do
  [ -f "$INFO.$f" ] && cp "$INFO.$f" "$TMP/DEBIAN/$f"
done
for f in "$TMP/DEBIAN"/{preinst,postinst,prerm,postrm}; do
  [ -f "$f" ] && chmod 755 "$f"
done

while IFS= read -r path; do
  [ -n "$path" ] || continue
  [ -e "$path" ] || [ -L "$path" ] || continue
  dest="$TMP$path"
  mkdir -p "$(dirname "$dest")"
  cp -ap "$path" "$dest" 2>/dev/null || cp -p "$path" "$dest"
done < "$INFO.list"

OUT="${PKG}_${VER}_${ARCH}.deb"
dpkg-deb -b "$TMP" "$OUT"
rm -rf "$TMP"
echo "已导出: $OUT"
echo "把这个文件传到电脑，放进仓库 debs/ 目录后推送即可上架。"
