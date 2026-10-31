const {test}=require('node:test');
const assert=require('node:assert/strict');
const {render}=require('../web/markdown.js');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');

test('assistant formatting supports nested bold, italic and strikethrough',()=>{
 assert.equal(render('Your profile, **Test 1**, is *ready*. _Also italic_ and ~~old~~.'),'<p>Your profile, <strong>Test 1</strong>, is <em>ready</em>. <em>Also italic</em> and <del>old</del>.</p>');
 assert.equal(render('***Both*** **bold with *italic*** *italic with **bold***'),'<p><em><strong>Both</strong></em> <strong>bold with <em>italic</em></strong> <em>italic with <strong>bold</strong></em></p>');
 assert.equal(render('GameData/my_mod_file and 2 * 3; \\*literal\\*'),'<p>GameData/my_mod_file and 2 * 3; *literal*</p>');
});
test('code preserves literal markup and escapes HTML',()=>{
 assert.equal(render('Use `**literal** <tag>`.'),'<p>Use <code>**literal** &lt;tag&gt;</code>.</p>');
 assert.equal(render('```cfg\n<script>**literal**</script>\n```'),'<pre><code class="language-cfg">&lt;script&gt;**literal**&lt;/script&gt;</code></pre>');
 assert.match(render('    <code>\n    second'),/^<pre><code>&lt;code&gt;\nsecond<\/code><\/pre>$/);
});
test('headings, lists, nested lists, quotes, paragraphs and rules render structurally',()=>{
 const result=render('# Setup\n\nOne paragraph.\n\n1. First\n2. **Second**\n   - Nested\n\n> A *note*\n\n---\n\n- [x] Done\n- [ ] Later');
 assert.match(result,/<h1>Setup<\/h1><p>One paragraph\.<\/p><ol>/);
 assert.match(result,/<li><p><strong>Second<\/strong><\/p><ul><li><p>Nested<\/p><\/li><\/ul><\/li><\/ol>/);
 assert.match(result,/<blockquote><p>A <em>note<\/em><\/p><\/blockquote><hr>/);
 assert.equal((result.match(/type="checkbox"/g)||[]).length,2);
 assert.match(result,/disabled checked aria-label="Completed"/);
 assert.match(render('3. Third\n4. Fourth'),/<ol start="3">/);
});
test('tables keep alignment and formatting inside cells',()=>{
 assert.match(render('| Mod | Status |\n| :--- | ---: |\n| **Scatterer** | Ready |'),/<table><thead><tr><th class="align-left">Mod<\/th><th class="align-right">Status<\/th>/);
 assert.match(render('| A | B |\n| --- | --- |\n| a\\|b | `x|y` |'),/<td class="align-left">a\|b<\/td><td class="align-left"><code>x\|y<\/code>/);
});
test('links use safe destinations and never turn model HTML into active markup',()=>{
 assert.match(render('[**Docs**](https://example.com/a_(b) "Read docs")'),/<a href="https:\/\/example.com\/a_\(b\)" target="_blank" rel="noopener noreferrer" title="Read docs"><strong>Docs<\/strong><\/a>/);
 assert.match(render('[Docs][guide]\n\n[guide]: https://example.com'),/<a href="https:\/\/example.com"/);
 for(const destination of ['javascript:alert(1)','data:text/html,bad','file:///tmp/test','/api/jobs','vbscript:bad','java&#x73;cript:alert(1)']){
  assert.equal(render(`[click](${destination})`),'<p>click</p>');
 }
 assert.equal(render('<img src=x onerror=alert(1)> <script>alert(1)</script>'),'<p>&lt;img src=x onerror=alert(1)&gt; &lt;script&gt;alert(1)&lt;/script&gt;</p>');
 assert.doesNotMatch(render('![Preview](https://example.com/image.png)'),/<img/);
 assert.match(render('https://example.com/docs.'),/<a href="https:\/\/example.com\/docs"[^>]*>https:\/\/example.com\/docs<\/a>\./);
});
test('incomplete markup remains readable and fenced content cannot define links',()=>{
 assert.equal(render('Still **typing'),'<p>Still **typing</p>');
 assert.equal(render('```\n[link]: https://example.com\n```\n\n[link]'),'<pre><code>[link]: https://example.com</code></pre><p>[link]</p>');
});
test('the actual chat renderer formats assistant text and keeps user text literal',()=>{
 const source=readFileSync(require.resolve('../web/workspace.js'),'utf8');
 const context=vm.createContext({ChatMarkdown:{render},esc:value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))});
 vm.runInContext(source.slice(source.indexOf('function chatMessage('),source.indexOf('function chatWelcome(')),context);
 assert.match(vm.runInContext("chatMessage({role:'assistant',text:'**Test 1** and *italic*',html:'<img src=x onerror=bad()>'})",context),/<div class="markdown-body"><p><strong>Test 1<\/strong> and <em>italic<\/em><\/p>/);
 assert.match(vm.runInContext("chatMessage({role:'user',text:'**literal** <script>'})",context),/<div>\*\*literal\*\* &lt;script&gt;<\/div>/);
});
