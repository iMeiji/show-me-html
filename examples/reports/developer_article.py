"""Apply the developer article layout to a rendered show-me-html page."""

import re
from html import escape
from pathlib import Path


def developer_article(page, *, title, lead, category, metadata, links):
    """The existing sections form the article body. The title and metadata form its cover."""
    css = (Path(__file__).resolve().parents[2] / 'assets/developer-article.css').read_text()
    tree = re.search(r'<aside class="toc".*?</aside>', page, re.S)
    toolbar = re.search(r'(<div class="chrome-actions">.*?)\s*</div>\s*</header>', page, re.S)
    book = '<svg viewBox="0 0 13 9" aria-hidden="true" shape-rendering="crispEdges"><path fill="currentColor" d="M0 1h5v1h3V1h5v6H9v1H7v1H6V8H4V7H0z"/><path fill="var(--paper)" d="M2 3h3v1H2zm6 0h3v1H8z"/></svg>'
    tile = '<svg viewBox="0 0 16 16" aria-hidden="true" shape-rendering="crispEdges"><path fill="currentColor" fill-rule="evenodd" d="M3 3h10v10H3zm1 1v8h8V4zM5 1h1v2H5zm3 0h1v2H8zm3 0h1v2h-1zM5 13h1v2H5zm3 0h1v2H8zm3 0h1v2h-1zM1 5h2v1H1zm0 3h2v1H1zm0 3h2v1H1zm12-6h2v1h-2zm0 3h2v1h-2zm0 3h2v1h-2zM6 8h1v2H6zm2-2h2v4H8z"/></svg>'
    nav = ''.join(f'<a href="{escape(url, quote=True)}"><small>[{escape(key)}]</small> {escape(label)}</a>' for key, label, url in links)
    meta = ''.join(f'<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>' for label, value in metadata)
    header = f'''<header class="page-chrome" data-md-skip><div class="dev-mast">
<a class="dev-mark" href="#dev-cover" aria-label="回到文章开头">{book}</a>
<nav class="dev-links" aria-label="报告入口">{nav}</nav>
<details class="dev-tools"><summary>阅读工具 <span aria-hidden="true">⌄</span></summary>{toolbar.group(1)}</details>
<details class="dev-drawer"><summary aria-label="导航菜单">☰</summary><nav aria-label="手机报告入口">{nav}</nav></details>
</div></header>'''
    cover = f'''<section class="dev-cover" id="dev-cover"><div class="dev-heading">
<div class="dev-tile" aria-hidden="true">{tile}</div><span class="dev-category">{escape(category)}</span>
<h1>{escape(title)}</h1><p class="dev-deck">{escape(lead)}</p><dl class="dev-meta">{meta}</dl>
</div></section>'''
    tree_footer = '<div class="tree-progress"><progress max="100" value="0" aria-label="文章阅读进度"></progress><span>0%</span></div>'
    tree_footer += f'<p class="tree-context">{escape(metadata[-1][0])} · {escape(metadata[-1][1])}</p>'
    sidebar = tree.group().replace('</ul>', '</ul>' + tree_footer, 1)
    page = page.replace(tree.group(), '', 1)
    page = re.sub(r'<header class="page-chrome".*?</header>', lambda _: header, page, count=1, flags=re.S)
    def body_class(match):
        attributes = match.group(1)
        classes = re.search(r' class="([^"]*)"', attributes)
        if classes:
            names = [name for name in classes.group(1).split() if name not in ('editorial', 'developer-article')]
            attributes = attributes.replace(classes.group(), ' class="' + ' '.join([*names, 'developer-article']) + '"', 1)
        else:
            attributes += ' class="developer-article"'
        return '<body' + attributes + '>'
    page = re.sub(r'<body([^>]*)>', body_class, page, count=1)
    page = re.sub(r'(<main id="doc"[^>]*>)', lambda m: m.group() + cover + '<div class="dev-columns">' + sidebar + '<div class="dev-copy">', page, count=1)
    behavior = """<script>(() => {
      const progress = document.querySelector('.tree-progress progress');
      function update() {
        const area = document.scrollingElement;
        const percent = Math.round(100 * area.scrollTop / Math.max(1, area.scrollHeight - area.clientHeight));
        progress.value = percent;
        progress.nextElementSibling.textContent = percent + '%';
      }
      if (progress) {
        addEventListener('scroll', update, {passive:true});
        addEventListener('resize', update);
        update();
      }
      const menus = [...document.querySelectorAll('.dev-mast details')];
      document.addEventListener('click', event => {
        for (const menu of menus) if (!menu.contains(event.target) || event.target.closest('a')) menu.open = false;
      });
      document.addEventListener('keydown', event => {
        if (event.key === 'Escape') for (const menu of menus) if (menu.open) {
          menu.open = false;
          menu.querySelector('summary').focus();
        }
      });
    })();</script>"""
    page = page.replace('</body>', behavior + '</body>', 1)
    return page.replace('</main>', '</div></div></main>', 1).replace('</head>', '<style>\n' + css + '\n</style>\n</head>', 1)
