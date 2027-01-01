# 教材静态站点

只想读书时，下载仓库并解压，双击 docs/index.html 即可。按 / 搜索，使用目录进入实验。正文、程序、测试与独立题解均可离线阅读。外部参考和 GitHub 链接仍需网络。浏览器打印可保存单章 PDF。

## 重建

从仓库根目录运行。多数实验使用 Python 标准库。第 03 章还需要 Git，第 06 章使用回环地址，第 07 章选做实验需要 PyYAML 和 jsonschema，第 10、11 章选做对照分别使用 tokenizers 和 PyTorch，第 12、20 章选做实验分别使用 FAISS 与 tiktoken，第 21 章另有 Qdrant Client 对照，第 38、53 章选做实验使用 HTTPX，第 48 章浏览器实测另需 Playwright 和 Edge。建站另需 Python 3.10+ 和 [requirements.txt](requirements.txt) 中的库。以下 PowerShell 命令将临时文件和依赖放在当前仓库的 .local 下。

```powershell
$local = Join-Path (Get-Location) '.local'
$env:TEMP = $env:TMP = Join-Path $local 'tmp'
$env:PIP_CACHE_DIR = Join-Path $local 'cache/pip'
$env:PYTHONPATH = Join-Path $local 'site-packages'
New-Item -ItemType Directory -Force -Path $env:TEMP
python -B -m pip install --no-compile --target $env:PYTHONPATH -r website/requirements.txt
python -B website/build.py
python -B -m http.server 8080 --bind 127.0.0.1 --directory docs
```

打开 http://127.0.0.1:8080/ ，用 Ctrl+C 停止本地服务。依赖安装一次即可。其他系统准备好依赖后，从构建命令开始执行。

代码高亮由 Pygments 在构建时完成。正文里的 `python source` 表示带原始行号的片段，`python project` 表示要拼入 report_demo.py 的项目代码。修改片段后同步更新对应文件并运行核验脚本。页面使用 VS Code Dark+ 风格配色，在断网状态下也可显示。

## 发布

修改正文时编辑 docs 中的 Markdown。模板、样式和交互脚本在 website 下。构建会覆盖 docs 下的派生 HTML、CSS 和 JS，保留 Markdown 和 .nojekyll。GitHub Pages 从 main 的 /docs 发布，派生文件与源文件一起提交。发布前执行[检查清单](../project/QUALITY-GATES.md)。

模拟器按预先设计的状态回放，按钮不操作宿主机。它和 Python 实验独立。构建器仅处理受版本控制的教材，不接受任意网页。
