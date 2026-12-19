<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/sage-horizontal-dark.svg">
    <img src="assets/brand/sage-horizontal.svg" width="212" alt="Sage">
  </picture>
</h1>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

Sage 为 Claude Code 和 Codex 提供七个技能。你可以跟着一次请求读源码，制作一本能动手做实验的 3D 立体书，或把产品演示剪成发布短片。

| [离线课程](#在本地生成示例课程) | [3D 立体书](skills/interactive-book/references/visual-baseline.md) | [10 秒发布片](skills/product-launch-video/assets/seam.mp4) |
| :---: | :---: | :---: |
| [<img src="docs/previews/teacher.png" width="280" alt="两节缓存课，展示查询商品 42 时缓存命中和未命中的两条路径">](docs/previews/teacher.png) | [<img src="skills/interactive-book/assets/visual-reference/starter-open.jpg" width="280" alt="打开的立体书上有一个单摆，拖动滑块可以改变摆长">](skills/interactive-book/assets/visual-reference/starter-open.jpg) | [<img src="docs/previews/seam.gif" width="280" alt="Seam 剪掉 1.6 秒静音，随后回放剪辑后的波形">](skills/product-launch-video/assets/seam.mp4) |

## 快速上手

选用你熟悉的工具，先试一节讲缓存命中和未命中的小课。

### Claude Code

在终端执行以下命令，[添加插件市场](https://code.claude.com/docs/en/plugins/install#add-a-marketplace)并安装 Sage 插件。插件包含全部七个技能。

```sh
claude plugin marketplace add taobaorun/sage
claude plugin install sage-skills@sage-skills
```

新开一个 Claude Code 会话，试试 `teacher` 技能。

> `/sage-skills:teacher` 从空缓存开始，带我连续查询两次商品 42。第二次查询前先停一下，问我这次能省掉哪一步。

### Codex

在 Codex 中用内置的[技能安装器](https://learn.chatgpt.com/docs/build-skills)安装单个技能。把链接末尾的 `teacher` 换成下表中的其他名称，就可以安装对应技能。

```text
$skill-installer 请安装 https://github.com/taobaorun/sage/tree/main/skills/teacher
```

装好后，用 `$teacher` 调用它。

> `$teacher` 从空缓存开始，带我连续查询两次商品 42。第二次查询前先停一下，问我这次能省掉哪一步。

## 选择技能

| 技能 | 可以这样提问 |
| --- | --- |
| [`teacher`](skills/teacher/SKILL.md) | 带我读这个 PR，找出改变程序行为的那行代码，让我先预测测试结果。 |
| [`interactive-book`](skills/interactive-book/SKILL.md) | 做一本讲单摆的 3D 立体书。让我调节摆长，比较摆锤往返一次需要多久。 |
| [`html-artifact`](skills/html-artifact/SKILL.md) | 把这份故障记录做成单文件 HTML 复盘报告，包含时间线和可以展开的日志片段。 |
| [`product-launch-video`](skills/product-launch-video/SKILL.md) | 演示我们的编辑器如何剪掉静音。用同一段录音对比剪辑前后的效果，导出 1080p 和 4K 两版。 |
| [`illustration`](skills/illustration/SKILL.md) | 为这篇讲重试机制的中文文章规划三幅插图，写清楚主角 AD 在每个画面里做什么。 |
| [`founder`](skills/founder/SKILL.md) | 五个团队试用了原型，只有一个回来继续用。开发新功能前，我们该问另外四个团队什么？ |
| [`marktext`](skills/marktext/SKILL.md) | 在我的 Mac 上用 MarkText 打开这个项目的 `README.md`。 |

还可以浏览 [HTML 示例](skills/html-artifact/assets/examples/INDEX.md)、[插画提示词](skills/illustration/examples/prompts.md)、[创业者手册](skills/founder/README.zh-CN.md)和[视频导出规格](skills/product-launch-video/references/resolution.md)。

## 在本地生成示例课程

不用启动 AI 助手，也能体验这节缓存课。准备好 Git、Node.js 20+ 和 npm，在一个新目录里执行以下命令。

```sh
git clone https://github.com/taobaorun/sage.git
cd sage
npm ci --ignore-scripts --prefix skills/teacher
node skills/teacher/scripts/build-reader.mjs \
  skills/teacher/assets/example-course.json \
  --out learning-notes/cache/index.html
```

用浏览器打开 `learning-notes/cache/index.html`，跟着两次请求对照源码和讲解，再做随堂练习。生成的文件可以离线阅读。

## 其他任务需要的工具

- 立体书模板使用 Node.js 和 npm。
- 导出视频和检查局部运动需要 Python、FFmpeg 和 ffprobe。[渲染示例短片](skills/product-launch-video/references/production.md)还需要 NumPy 和 Pillow。
- 插画技能可以直接用文字规划分镜。生成插图时需要支持参考图的图像工具。
- MarkText 技能需要 macOS，并且已安装 MarkText。

## 许可

项目采用 [MIT 许可证](LICENSE)。插画工作流的署名及 AD 角色参考图的使用说明见[插画声明](skills/illustration/NOTICE.md)。
