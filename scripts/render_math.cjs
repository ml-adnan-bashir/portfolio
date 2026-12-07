// Render the saved LaTeX source using the repository's bundled KaTeX.
// MathML output uses native math layout and needs no external CSS/font CDN.
const fs = require('node:fs');
const path = require('node:path');
const site = path.resolve(process.argv[2]);
const katex = require(path.join(site, 'builder', 'katex.min.js'));
const file = path.join(site, 'index.html');
const decode = s => s.replace(/&(?:amp|lt|gt|quot|apos|#39);/g, x =>
  ({'&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"','&apos;':"'",'&#39;':"'"})[x]);
let html = fs.readFileSync(file, 'utf8');
let count = 0;
html = html.replace(/<span class="katex"><math\b[\s\S]*?<\/math><\/span>/g, original => {
  const match = original.match(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/);
  if (!match) return original;
  let tex = decode(match[1]);
  // Older editable exports contained an escaped ampersand instead of a row break.
  if (tex.startsWith('\\begin{aligned}LCS_{j,k}')) {
    tex = tex.replace(/\\&\s*\\quad\+\\beta/, '\\\\ &\\quad+\\beta');
    // Normalize the known original three-term DRUM expression, keeping all terms.
    if (!tex.includes('\\\\ &\\quad+\\gamma')) {
      tex = tex.replace(/\s+&\\quad\+\\gamma/, '\\\\ &\\quad+\\gamma');
    }
  }
  const rendered = katex.renderToString(tex, {displayMode: true, output: 'mathml', throwOnError: true, strict: 'error', trust: false});
  count += 1;
  return '<span data-latex-rendered="katex">' + rendered + '</span>';
});
if (count < 6) throw new Error('Expected at least six research equations, rendered ' + count);
if (/<h2>SORT<\/h2>/.test(html) || !/<h2>SART<\/h2>/.test(html)) throw new Error('Incorrect research framework title');
fs.writeFileSync(file, html);
console.log('Rendered ' + count + ' LaTeX equations with KaTeX.');
