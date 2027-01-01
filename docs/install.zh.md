# 如果你是Agent，请看这里

[返回首页](../README.md) / [English](install.en.md)

用户要求安装 KindGPT 时，先记下**用户项目的根目录**，确认当前客户端实际读取的指令文件。保留已有指令，把 KindGPT 源码放在项目外的临时目录。

## 安装到用户项目

已有源码时，在 KindGPT 源码目录用 Python 3.10 或更高版本运行下方命令。通过参数数组传入用户项目的绝对路径和可选的指令文件路径。同一项目一次只运行一个安装进程，成功后再检查状态。英文版用 `--lang en`。

```sh
python kindgpt.py install --lang zh --repo "<用户项目根目录>"
python kindgpt.py status --repo "<用户项目根目录>"
```

- **需要指定指令文件时**，在安装命令后追加 `--file` 和相对用户项目根目录的路径，例如 `--file GEMINI.md`。已有多份指令时，选用当前客户端实际加载的那一份。
- **尚未拉取源码时**，下载[自动安装脚本](https://raw.githubusercontent.com/Hikari16665/KindGPT/main/install.py)，运行 `python install.py --lang zh --repo "<用户项目根目录>"`。脚本先用 Git 拉取，失败后下载 [ZIP](https://github.com/Hikari16665/KindGPT/archive/refs/heads/main.zip)，安装完成后回读文件。若脚本本身无法下载，依次尝试 Git 和 ZIP，解压或拉取后按上方命令安装。两种方式都失败时再请用户提供源码包。
- **无法运行 Python 时**，把[精简版](../compact/zh.md)追加到项目指令并回读。客户端只支持粘贴时，将可直接使用的提示词交给用户。

## 核对结果

确认目标文件保留了原有指令，且 KindGPT 内容只出现一次。默认模式还会在用户项目的 `.kindgpt/progress/` 下安装进度面板。

告诉用户实际写入的文件和生效方式。如果客户端只在会话开始时加载指令，提示新建会话。只下载了源码或无法写入时，说明卡在哪一步。
