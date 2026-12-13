const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('extension/content-scripts/job-page-extractor.js','utf8');let clicked=0;
const button={tagName:'BUTTON',disabled:false,innerText:'Show more',getAttribute:()=> 'false',click(){clicked++;}};
const root={querySelectorAll:selector=>selector==='button.jobs-description__footer-button'?[button]:[]};
const ctx=vm.createContext({});vm.runInContext(source.slice(source.indexOf('  function expandCollapsibleSections('),source.indexOf('  function extractDescription(')),ctx);ctx.expandCollapsibleSections(root);assert.equal(clicked,1,'Only dedicated description expansion is activated');
assert(!source.includes('pageText.slice(marker)'),'Whole-page fallback stays disabled');console.log('Scoped Show more activation and selected-description boundary checks passed');
