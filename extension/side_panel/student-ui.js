// Short, source-derived summaries shared by the student views.
(() => {
 const element=(tag,value)=>{const n=document.createElement(tag);if(value!==undefined)n.textContent=value;return n;};
 function fact(parent,label,value){if(!value)return;const p=element('p');p.className='detail-row';p.append(element('strong',label+': '),element('span',value));parent.append(p);}
 function projectStack(repo){
  const groups={Languages:[...(Array.isArray(repo.languages)?repo.languages:Object.keys(repo.languages||{}))]};
  const catalog={
   Frontend:{react:'React',next:'Next.js',vue:'Vue',nuxt:'Nuxt',angular:'Angular',svelte:'Svelte',tailwindcss:'Tailwind CSS',bootstrap:'Bootstrap'},
   Backend:{express:'Express',fastapi:'FastAPI',django:'Django',flask:'Flask',spring:'Spring',nestjs:'NestJS',hono:'Hono'},
   Databases:{pg:'PostgreSQL',psycopg:'PostgreSQL',psycopg2:'PostgreSQL',mysql:'MySQL',mysql2:'MySQL',mongodb:'MongoDB',mongoose:'MongoDB',redis:'Redis','@upstash/redis':'Redis',sqlalchemy:'SQLAlchemy',prisma:'Prisma',sqlite3:'SQLite'},
   'Data & AI':{numpy:'NumPy',pandas:'pandas',torch:'PyTorch',tensorflow:'TensorFlow','scikit-learn':'scikit-learn'},
   Deployment:{wrangler:'Cloudflare',docker:'Docker',terraform:'Terraform','@opennextjs/cloudflare':'Cloudflare'}
  };
  for(const dependency of repo.frameworks||[]){const key=String(dependency).toLowerCase();for(const [group,aliases] of Object.entries(catalog)){if(aliases[key])(groups[group]??=[]).push(aliases[key]);}}
  return Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,[...new Set(v)].slice(0,10)]).filter(([,v])=>v.length));
 }
 function activityChart(records,title,dateField){
  const box=element('section');box.className='activity-chart';box.append(element('h4',title));
  const days=records.map(r=>new Date(r[dateField]||'')).filter(d=>!Number.isNaN(d.getTime())&&d.getTime()<=Date.now());
  const end=days.length?new Date(Math.max(...days.map(d=>d.getTime()))):new Date();end.setUTCHours(0,0,0,0);
  const counts=new Map();for(const d of days){const key=d.toISOString().slice(0,10);counts.set(key,(counts.get(key)||0)+1);}
  const slots=Array.from({length:14},(_,i)=>{const d=new Date(end);d.setUTCDate(end.getUTCDate()-13+i);const key=d.toISOString().slice(0,10);return {key,count:counts.get(key)||0};});
  const max=Math.max(1,...slots.map(s=>s.count));const bars=element('div');bars.className='activity-bars';bars.setAttribute('role','img');bars.setAttribute('aria-label',slots.map(s=>s.key+': '+s.count).join('; '));
  for(const slot of slots){const bar=element('span');bar.className='activity-bar'+(slot.count?'':' empty');bar.style.height=Math.max(3,slot.count/max*84)+'px';bar.title=slot.key+': '+slot.count;bars.append(bar);}box.append(bars);
  const range=element('p',slots[0].key+' — '+slots.at(-1).key);range.className='chart-range';box.append(range);
  if(!days.length)box.append(element('p','Your activity will appear here after you connect and refresh your profiles.'));
  return box;
 }
 globalThis.Drive2HireStudentUI={fact,projectStack,activityChart};
})();
