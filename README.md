![源图标](https://fanpengxian.github.io/MyJailbreakRepo/CydiaIcon.png)

# 我的越狱插件源

![typing](https://readme-typing-svg.demolab.com/?font=Fira%20Code&weight=600&size=24&pause=1000&color=4FC3F7&center=true&vCenter=true&width=620&height=50&random=false&lines=%E6%88%91%E7%9A%84%E8%B6%8A%E7%8B%B1%E6%8F%92%E4%BB%B6%E6%BA%90%3BMy%20Jailbreak%20Repo%3Barm64e%20/%20arm64)

![](https://img.shields.io/badge/Packages-0-4FC3F7?style=for-the-badge) ![](https://img.shields.io/badge/Arch-arm64e%20%2F%20arm64-30363D?style=for-the-badge) ![](https://img.shields.io/badge/Suite-stable-34C759?style=for-the-badge)

自用插件备份，换机后加源直接恢复

---

## 一键添加源

[![添加到 Sileo](https://img.shields.io/badge/%E6%B7%BB%E5%8A%A0%E5%88%B0%20Sileo-2E9F8E?style=for-the-badge)](sileo://source/https://fanpengxian.github.io/MyJailbreakRepo/) [![添加到 Irisin](https://img.shields.io/badge/%E6%B7%BB%E5%8A%A0%E5%88%B0%20Irisin-34C759?style=for-the-badge)](irisin://repository/add?url=https%3A%2F%2Ffanpengxian.github.io%2FMyJailbreakRepo%2F)

手动添加请复制源地址：

```
https://fanpengxian.github.io/MyJailbreakRepo/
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

[![](https://img.shields.io/badge/%E6%BA%90%E4%B8%BB%E9%A1%B5-fanpengxian.github.io-4FC3F7?style=for-the-badge&logo=githubpages&logoColor=white)](https://fanpengxian.github.io/MyJailbreakRepo/)
