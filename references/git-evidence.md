# Git 证据

代码评审、故障分析和带代码位置的表格使用同一份目标提交。保留一份 HTML 草稿，生成时读取 Git 对象。读者打开成品只需要浏览器。

## 在草稿里放置证据

在底板的 `main#doc` 里写结论，把独占一块的摘录或差异标记放在段落之间，也可以放在 `details[data-long-details]` 里。下面的例子取自本仓库修复表格溢出的提交。

```html
<p>表格容器改用宽度上限，见 <code>assets/skeleton.html:558-563</code>。</p>
<!-- smh:excerpt assets/skeleton.html:558-563 -->
<details data-long-details>
  <summary>查看提交中的完整文件差异</summary>
  <!-- smh:diff assets/skeleton.html -->
</details>
```

- `smh:excerpt` 按仓库根目录相对路径和闭区间读取目标提交，单行可写 `path:7`。成品带真实行号和完整提交号。代码复制与 Markdown 导出保留原有缩进，行号只用于显示。
- `smh:diff` 对指定文件读取 `--base` 到 `--rev` 的 Git unified diff。页上保留文件头、hunk 头、增删标志和计数。新增或删除文件只需给存在过的一侧路径。重命名可列出旧路径和新路径，分别展示删除和新增。二进制变更保留 Git 摘要。基线与目标相同时标明无差异。
- 正文、表格、列表、折叠明细中，整个 `<code>` 内容形如 `src/app.py:12` 或 `src/app.py:12-18` 即核对；片段、脚本、模板和图形内部不扫描。无扩展名的根文件可显式写 `<code data-smh-ref>build:7</code>`。外部仓库暂不能核对时写 `<code data-smh-skip="另一个仓库，版本未知">other/app.py:12</code>`，理由会进入成品。页面末尾统计已核对和跳过的正文引用。

## 生成和核对

以下命令从本 skill 的目录运行。`--repo` 指向报告分析的仓库，与草稿所在目录独立。下面假设上面的示例已经放入 `/tmp/review-draft.html`。

```bash
python3 scripts/evidence.py /tmp/review-draft.html --repo . --base '155dfd5^' --rev 155dfd5 -o /tmp/table-review-$(date +%F).html
```

验收草稿时，将 `-o <文件>` 换成 `--check`。两种模式都检查所有证据标记与引用。出现无效引用会列出草稿行号，退出 1。全部有效或有显式跳过时退出 0。输出路径须是现有目录中的新文件。脚本使用 Python 3.9+ 标准库及 Git。生成差异时 Git 需支持 `--attr-source`，以便按目标提交中的 `.gitattributes` 判读文件。成品继续用 `scripts/shoot.py <成品> --matrix` 自检。

`--rev` 默认取运行时的 `HEAD`，存在差异标记时还要提供 `--base`。历史报告复用原提交号重新生成。Git 快照不含未提交的改动。源码和补丁按 UTF-8 读取，路径须指向仓库中的普通文件。脚本拒绝已知凭据路径及含常见私钥或令牌特征的摘录和补丁；交付前仍按报告的脱敏约定复核。位置校验只证实文件和行区间存在，结论是否成立需要对照摘录原文判断。
