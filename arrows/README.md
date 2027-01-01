# KindGPT 彩色箭头

四枚固定字形，一次选定编号。字体采用 TrueType、COLR v0 和 CPAL，只有四个可输入字符。字形轮廓、颜色与顺序固定，构建时只选择私用区编号并生成对应的字族名。普通箭头 ↑、↓ 和正文都保留原样。

## 给负责部署的助手

只在部署时执行下列步骤。将选定的成品作为系统提示词，后续会话直接使用它。不要把本页或构建脚本加入会话启动过程。

1. 根据已经掌握的宿主能力选择一次。支持行内彩色公式时用 `math`。支持局部字体和 COLR v0 时可用 `font`。两者均不可用时用 `text`，依靠箭头方向和文字表达。
2. 选择字体版时，在实际显示回复的机器上构建。将宿主自带的图标字体、主题字体和额外保留区间一并传入。若无法取得这些信息，使用独立的箭头样式隔离显示范围，无法隔离时选用公式或纯文本。
3. 在目标界面试排一行，核对颜色、方向、原有图标和正文。验证成功后使用同一个输出目录里的 `KindGPT.md`。已有定制内容时，仅替换对应的标记段。
4. 只在实际为宿主加载字体后通知用户一次。例如「已为当前报告界面加载 KindGPT 箭头字体。以后我会用彩色箭头标记表现变化。」若确实完成了安装，可说明安装位置和使用范围。只生成文件或只打开样张时不能声称已安装。
5. 定稿不含安装指令、检查清单或启动钩子。保留源模板用于迁移。宿主更换字体或编号冲突时重新打包一次。

## 选择输出

从项目根目录运行。脚本使用 Python 3.10 或更高版本。Windows 可把 `python` 换成 `py -3`，macOS 或 Linux 可用 `python3`。每次选择一个新的输出目录。

| 宿主能力 | 命令 |
| --- | --- |
| 支持行内彩色公式，如已验证的 Codex 界面 | `python arrows/build.py --mode math --out build/math` |
| 可以指定彩色字体 | `python arrows/build.py --mode font --out build/font` |
| 纯文本、无样式或能力未知 | `python arrows/build.py --mode text --out build/text` |

公式版和纯文本版只需 Python 标准库，不读字体清单。字体版先在当前 Python 环境安装依赖，Linux 还需提供 Fontconfig 的 `fc-list`。

```sh
python -m pip install -r arrows/requirements.txt
```

### 一次分配四个编号

默认从补充私用区开始，再考虑基本多文种平面私用区。Windows 读取字体目录及字体注册表项，macOS 读取常用字体目录，Linux 读取 Fontconfig 字符集。所有平台支持用 `--font` 追加本地文件或目录，用 `--reserve` 指定宿主保留区间。不会打开网络连接、修改现有字体、注册系统字体或更换系统默认字体。

```sh
python arrows/build.py --mode font --out build/local --font ./host-fonts --reserve U+F4000-F40FF
```

上面用 `./host-fonts` 代表宿主字体目录。支持 TTF、OTF、TTC、OTC、WOFF、WOFF2，并读取集合中的各个字面。运行时下载、内嵌在资源包或仅存在于内存中的字体，需另行提供文件或保留区间。字体清单只能覆盖能够读取的资源。

也可由模型指定四个十六进制编号，顺序固定为绿上、蓝上、红下、黄下。以下编号仅为示例。重复、已占用、非私用区及非字符编号均被拒绝。只能处理 16 位字符的宿主可加 `--bmp` 自动在 U+E000 至 U+F8FF 内选择。

```sh
python arrows/build.py --mode font --out build/custom --codes F4000 F4001 F4002 F4003
```

### 让宿主使用字体

打开输出中的 `preview.html` 查看独立样张。它内嵌本包字体，只证明当前浏览器可以渲染。目标宿主还需接入字体。

- 原生应用使用自身的字体加载接口读取 `KindGPT-Arrows.ttf`。按 `arrows.json` 的字族名和四个编号给对应字符指定字体。避免覆盖默认字体或依赖私用区的自动字体回退。
- Web 和 Electron 将 `arrows.css`、`arrows.mjs` 与 TTF 放在同一目录。引入 CSS 后，在每条报告完成 Markdown 渲染时调用下方函数，只传入这一条回复的节点。它仅包裹四个指定字符，跳过代码块和编辑区域，不注册监听器。已经使用过的普通字符和其他私用区字符继续由原字体显示。
- 只有提示词输入框、无法设置字体的客户端，优先选择 `math` 或 `text`。字体和提示词必须来自同一个构建目录。对外文档或转发给其他设备的内容用普通箭头和文字。

```js
import { decorateArrows } from "./arrows.mjs"
decorateArrows(reportElement)
```

### 保留已有提示词中的自定义内容

直接使用输出中的 `KindGPT.md` 即可。若目标文件基于项目模板且已改过其他段落，在确认显示正常后执行以下命令。它只替换目标文件里从 `<!-- kindgpt:setup -->` 到 `<!-- /kindgpt:setup -->` 的唯一一段，并删除这两个标记。缺少标记、重复执行或指定项目源模板都会停止。目标文件为 UTF-8。

```sh
python arrows/build.py --out build/font --apply my-system-prompt.md
```

若宿主不提供文件写入能力，可将 `rules.md` 的内容替换到对应位置。日常回复无需运行 Python。测试命令为 `python -m unittest discover -s arrows`。
