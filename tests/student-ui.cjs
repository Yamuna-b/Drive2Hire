const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Node {constructor(tag){this.tag=tag;this.children=[];this.style={};}append(...items){this.children.push(...items);}setAttribute(k,v){this[k]=v;}}
const ctx=vm.createContext({Date,Set,Map,console,document:{createElement:tag=>new Node(tag)}});
vm.runInContext(fs.readFileSync('extension/side_panel/student-ui.js','utf8'),ctx);
const ui=ctx.Drive2HireStudentUI;
const stack=ui.projectStack({languages:['TypeScript'],frameworks:['react','next','@types/react','clsx','pg','@upstash/redis','wrangler','@fortawesome/fontawesome-svg-core']});
assert.equal(stack.Frontend.join(', '),'React, Next.js');assert.equal(stack.Databases.join(', '),'PostgreSQL, Redis');assert.equal(stack.Deployment[0],'Cloudflare');assert(!JSON.stringify(stack).includes('fontawesome'));
const chart=ui.activityChart([{created_at:'2026-01-01T10:00:00Z'},{created_at:'2026-01-01T12:00:00Z'}],'Activity','created_at');
assert.equal(chart.children[1].children.length,14);assert(chart.children[1]['aria-label'].includes('2026-01-01: 2'));
const parent=new Node('div');ui.fact(parent,'Databases','SQL, Redis');assert.equal(parent.children[0].children[0].tag,'strong');assert.equal(parent.children[0].children[1].tag,'span');
console.log('8 student summary and activity chart checks passed');
