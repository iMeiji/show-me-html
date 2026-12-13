"""Inline the two review diagrams. To redraw them, pass mermaid@11.16.0/dist/mermaid.min.js."""

import argparse
import hashlib
import json
import runpy
import shutil
import tempfile
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path


HERE = Path(__file__).resolve().parent
DIAGRAMS = HERE / 'diagrams'
MERMAID_SHA256 = '74d7c46dabca328c2294733910a8aa1ed0c37451776e8d5295da38a2b758fb9b'


def render_diagram(key):
    source = (DIAGRAMS / f'{key}.mmd').read_text(encoding='utf-8')
    image = (DIAGRAMS / f'{key}.svg').read_text(encoding='utf-8').strip()
    svg = ET.fromstring(image)
    if svg.get('data-source-sha256') != hashlib.sha256(source.encode()).hexdigest():
        raise ValueError(f'{key}.svg is stale. Rebuild it with review_diagrams.py and Mermaid 11.16.0.')
    title = escape(svg.findtext('{http://www.w3.org/2000/svg}title'))
    # A 16px SVG label stays at least 14px on a phone. Wider trees scroll locally.
    min_width = float(svg.attrib['viewBox'].split()[2]) * 14 / 16
    return f'''<figure class="review-relation">
  <figcaption class="fig-title">{title}</figcaption>
  <div class="fig-scroll" tabindex="0" role="region" aria-label="{title}（窄屏可横向滚动）" style="--min:{min_width:.1f}px">
    {image}
  </div>
  <details class="diagram-source"><summary>查看 Mermaid 图源</summary>
    <pre><code class="language-mermaid">{escape(source.rstrip())}</code></pre>
  </details>
</figure>'''


# Keep Mermaid's geometry and text, drop editor metadata and unused markers.
# All colours resolve against the host page, including when it switches theme.
RENDER = """async ({id, source, digest}) => {
  const {svg} = await mermaid.render(id, source);
  const image = new DOMParser().parseFromString(svg, 'image/svg+xml').documentElement;
  image.setAttribute('role', 'img');
  image.setAttribute('data-source-sha256', digest);
  image.style.display = 'block';
  image.style.margin = '0.75rem auto';
  image.style.height = 'auto';
  image.querySelector('style').textContent = `
    #${id} text { font: 16px system-ui,sans-serif; text-anchor:middle; fill:var(--ink,#1c1c1a) }
    #${id} .node > rect { fill:var(--color-card,white); stroke:var(--ink-45,#828480); stroke-width:1.2 }
    #${id} .flowchart-link { fill:none; stroke:var(--hero,#f5572f); stroke-width:1.75 }
    #${id} .edge-pattern-dotted { stroke-dasharray:4 4 }
    #${id} marker { fill:var(--hero,#f5572f); stroke:var(--hero,#f5572f) }
    #${id} .edgeLabel rect { fill:var(--paper,#f0efeb) }
    #${id} .edgeLabel text { fill:var(--hero-text,#954126) }
  `.trim();
  const markers = new Set([...image.querySelectorAll('[marker-end]')].map(p => p.getAttribute('marker-end')));
  image.querySelectorAll('marker').forEach(m => { if (!markers.has('url(#' + m.id + ')')) m.remove(); });
  image.querySelectorAll('g.edgeLabel').forEach(g => { if (!g.textContent.trim()) g.remove(); });
  image.querySelectorAll('.text-outer-tspan').forEach(line => { line.textContent = line.textContent; });
  image.querySelectorAll('[data-points]').forEach(edge => edge.removeAttribute('data-points'));
  return new XMLSerializer().serializeToString(image);
}"""


def redraw(bundle):
    if hashlib.sha256(bundle.read_bytes()).hexdigest() != MERMAID_SHA256:
        raise ValueError('Use dist/mermaid.min.js from mermaid@11.16.0.')
    shoot = runpy.run_path(str(HERE.parents[1] / 'scripts/shoot.py'))
    browser, profile, cdp = shoot['launch'](shoot['find_chrome']())
    try:
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / 'render.html'
            page.write_text(f'<!doctype html><meta charset="utf-8"><script src="{bundle.resolve().as_uri()}"></script>')
            cdp.call('Network.enable')
            cdp.call('Network.setBlockedURLs', urls=['http://*', 'https://*'])
            cdp.call('Page.enable')
            cdp.call('Page.navigate', url=page.as_uri())
            cdp.wait_event('Page.loadEventFired')
            cdp.eval("""mermaid.initialize({
              startOnLoad:false, deterministicIds:true, deterministicIDSeed:'show-me-html', theme:'base',
              fontFamily:'system-ui, sans-serif', htmlLabels:false,
              flowchart:{htmlLabels:false, padding:12, nodeSpacing:20, rankSpacing:36, wrappingWidth:320, curve:'linear'}
            })""")
            for source_file in sorted(DIAGRAMS.glob('*.mmd')):
                source = source_file.read_text(encoding='utf-8')
                args = dict(id='review-' + source_file.stem, source=source, digest=hashlib.sha256(source.encode()).hexdigest())
                image = cdp.eval(f'({RENDER})({json.dumps(args)})')
                source_file.with_suffix('.svg').write_text(image + '\n', encoding='utf-8')
    finally:
        cdp.ws.sock.close()
        browser.terminate()
        browser.wait()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path, help='local dist/mermaid.min.js from mermaid@11.16.0')
    redraw(parser.parse_args().bundle)
