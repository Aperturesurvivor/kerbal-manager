const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');

// Exercise the real renderer without starting the page's event listeners or server.
test('an unavailable selected installation offers recovery instead of loading profile pages', async () => {
  const main = {innerHTML: ''};
  const context = vm.createContext({
    window: {KerbalIcon: () => ''},
    localStorage: {getItem: () => 'dark'},
    document: {querySelector: () => main},
  });
  const source = readFileSync(new URL('../web/app.js', `file://${__filename}`), 'utf8');
  vm.runInContext(source.split("document.addEventListener('click'")[0], context);
  vm.runInContext(`B = {active:'missing', profiles:[{id:'missing',name:'Old installation',path:'/old/KSP',available:false}]};
    discover = installed = diagnose = () => { throw Error('Unavailable profile was loaded'); };`, context);
  for (const page of ['discover', 'installed', 'diagnose']) {
    await vm.runInContext(`page = '${page}'; renderPage()`, context);
    assert.match(main.innerHTML, /Installation unavailable/);
    assert.match(main.innerHTML, /data-page="profiles"/);
    assert.match(main.innerHTML, /data-action="add-installation"/);
  }
});
