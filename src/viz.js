/* Visual layer for the multi-page site: interactive charts, counters and reveals.
   Progressive enhancement only: every figure here is already on the page as text or a table, every library is
   loaded lazily from /assets/vendor/, and nothing runs in the single-file offline build. Respects reduced motion. */
const VIZ={reduced:()=>window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches,dark:()=>document.documentElement.dataset.theme==='dark',mods:{}};
function vizLoad(name){return VIZ.mods[name]||(VIZ.mods[name]=import(BASE+'assets/vendor/'+name+'.js'))}
function vizCleanup(){for(const f of VIZ.cleanup||[])try{f()}catch{}VIZ.cleanup=[]}
function enhance(route){vizCleanup();if(!SITE)return;try{vizReveal();if(route==='departments')vizDeptCharts()}catch(e){console.warn('viz',e)}}

// Panels fade up as they enter the viewport.
function vizReveal(){if(VIZ.reduced()||!('IntersectionObserver' in window))return;const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{rootMargin:'0px 0px -8% 0px'});main.querySelectorAll('.panel,.tile,.card').forEach((el,i)=>{if(el.getBoundingClientRect().top<innerHeight)return;el.classList.add('reveal');el.style.setProperty('--d',(i%4)*60+'ms');io.observe(el)})}



// One-hue sequential colour (light to dark) and readable text on it.
function vizMix(a,b,k){const p=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),x=p(a),y=p(b);return '#'+x.map((v,i)=>Math.round(v+(y[i]-v)*k).toString(16).padStart(2,'0')).join('')}
function vizInk(hex){const [r,g,b]=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(c=>c<=.03928?c/12.92:Math.pow((c+.055)/1.055,2.4));return .2126*r+.7152*g+.0722*b>.36?'#1d1d1f':'#ffffff'}
// ---- Departments: treemap of posts (tap to open) and a diverging bar chart of the change in a year. ----
async function vizDeptCharts(){const panel=[...main.querySelectorAll('section.panel')].find(s=>/Posts by department/.test(s.querySelector('h2')?.textContent||''));if(!panel||panel.dataset.charts)return;panel.dataset.charts='1';
const roots=(db.departments.nodes||[]).filter(n=>n.kind==='department'&&n.postsRollup).sort((a,b)=>b.postsRollup.value-a.postsRollup.value);if(!roots.length)return;
const box=document.createElement('div');box.className='vizcharts';box.innerHTML=`<h3>Where the posts are</h3><p class="meta">Each block is a department, sized by its posts as on ${esc(roots[0].postsRollup.period)}. Tap a block to open it. The same figures are listed below.</p><div class="vchart" id="vTreemap" style="height:420px" role="img" aria-label="Treemap of posts by department; the figures are listed below"></div>${roots.some(r=>r.postsRollupPrevious)?`<h3>Change in a year</h3><p class="meta">Posts as on ${esc(roots[0].postsRollup.period)} minus posts as on ${esc((roots.find(r=>r.postsRollupPrevious)||{}).postsRollupPrevious.period)}, by department (computed). Includes bodies listed for the first time.</p><div class="vchart" id="vChange" style="height:${Math.max(320,roots.length*20)}px" role="img" aria-label="Bar chart of the change in posts by department; the figures are on each department page"></div>`:''}`;
panel.querySelector('.tiles').after(box);
const io=new IntersectionObserver(async es=>{if(!es.some(e=>e.isIntersecting))return;io.disconnect();let E;try{E=(await vizLoad('charts-lite')).default}catch(e){box.remove();return}
const dark=VIZ.dark(),cv=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim(),ink=cv('--ink'),muted=cv('--muted'),line=cv('--line'),bg=cv('--bg'),f=v=>Number(v).toLocaleString('en-IN'),anim=!VIZ.reduced(),font=getComputedStyle(document.body).fontFamily,posts=tt('posts'),short=n=>tt(n.replace(/ Department.*$/,'').replace(/\s*\(.*\)$/,''));
const tm=E.init(box.querySelector('#vTreemap'),null,{renderer:'canvas'});
tm.setOption({textStyle:{fontFamily:font},animation:anim,animationDurationUpdate:anim?700:0,aria:{enabled:true},tooltip:{formatter:p=>`<b>${esc(tt(p.name))}</b><br>${f(p.value)} ${esc(posts)}`},series:[{type:'treemap',roam:false,nodeClick:false,breadcrumb:{show:false},width:'100%',height:'100%',top:0,left:0,
 levels:[{itemStyle:{borderColor:bg,borderWidth:2,gapWidth:2}}],
 label:{show:true,formatter:p=>`${short(p.name)}\n${f(p.value)}`,fontFamily:font,fontSize:12,overflow:'truncate'},
 data:roots.map(r=>{const k=Math.sqrt(r.postsRollup.value/roots[0].postsRollup.value),c=vizMix(dark?'#22383a':'#dfe6d6',dark?'#6cc4b8':'#134a44',k);return {name:r.name,value:r.postsRollup.value,id:r.id,itemStyle:{color:c},label:{color:vizInk(c)}}})}]});
tm.on('click',p=>p.data&&p.data.id&&go('departments/'+p.data.id));
const cEl=box.querySelector('#vChange');let ch=null;if(cEl){const rows=roots.filter(r=>r.postsRollupPrevious).map(r=>({id:r.id,name:short(r.name),d:r.postsRollup.value-r.postsRollupPrevious.value})).filter(r=>r.d!==0).sort((a,b)=>a.d-b.d);
 ch=E.init(cEl,null,{renderer:'canvas'});ch.setOption({textStyle:{fontFamily:font},animation:anim,aria:{enabled:true},grid:{left:8,right:56,top:8,bottom:8,containLabel:true},tooltip:{trigger:'item',formatter:p=>`<b>${esc(p.name)}</b><br>${p.value>0?'+':'−'}${f(Math.abs(p.value))} ${esc(tt('posts in a year'))}`},
  xAxis:{type:'value',axisLabel:{color:muted,formatter:v=>(v>0?'+':v<0?'−':'')+f(Math.abs(v))},splitLine:{lineStyle:{color:line}}},yAxis:{type:'category',data:rows.map(r=>r.name),axisLabel:{color:ink,fontSize:12,width:190,overflow:'truncate'},axisTick:{show:false},axisLine:{show:false}},
  series:[{type:'bar',barWidth:10,data:rows.map(r=>({value:r.d,id:r.id,itemStyle:{color:r.d<0?cv('--s2'):cv('--s1'),borderRadius:0}})),label:{show:true,position:'right',color:muted,fontSize:10,formatter:p=>(p.value>0?'+':'−')+f(Math.abs(p.value))}}]});
 ch.on('click',p=>p.data&&p.data.id&&go('departments/'+p.data.id))}
const ro=window.ResizeObserver?new ResizeObserver(()=>{tm.resize();ch&&ch.resize()}):null;ro&&ro.observe(box);(VIZ.cleanup=VIZ.cleanup||[]).push(()=>{ro&&ro.disconnect();tm.dispose();ch&&ch.dispose()})},{rootMargin:'200px'});io.observe(box)}
