# Windows EXE 云构建项目（KGM/KGMA）

此项目通过 GitHub Actions 在 Windows 云端构建独立 EXE。无需在自己的电脑安装 Python 或 PyInstaller。

## 操作步骤

1. 登录 GitHub 并创建一个新的 **Public** 仓库，例如 `kgm-batch-decryptor`。
2. 将本 ZIP 解压。
3. 把解压后的全部文件和 `.github` 文件夹上传到仓库根目录（不要只上传 ZIP）。
4. 打开仓库的 **Actions** 页面。
5. 如果 GitHub 提示需要启用 Actions，点击启用。
6. 选择左侧 **Build Windows EXE** 工作流，点击 **Run workflow**。
   - 如果上传文件后自动触发了工作流，也可以直接等它完成。
7. 打开成功的运行记录，在页面底部 **Artifacts** 区域下载 `KGM批量解密工具-Windows-x64`。
8. 解压下载的 artifact，即可得到 `KGM批量解密工具.exe`。

## 兼容性说明

- 生成的是 Windows x64 单文件 GUI EXE。
- 目标机器无需安装 Python。
- 需要联网的只有云端构建过程；下载好的程序离线运行。
- 本程序的解密核心是标准酷狗 KGM/KGMA V2 算法。其他软件或游戏即使使用 `.kgma` 扩展名，也不代表格式兼容。
- 源文件不会被修改；输出默认不覆盖已存在文件。

## 文件
- `批量解密工具.pyw`：中文图形界面
- `decrypt_kgm.py`：解密核心
- `.github/workflows/build-windows.yml`：Windows 云构建工作流
