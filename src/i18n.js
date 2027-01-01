/* Languages. The pages are written once, in English. L() turns finished HTML into the page's language, sentence by sentence.
   A sentence is looked up with its numbers taken out ({0}, {1} …) and its inline tags numbered (<0>…</0>), so a translation can change
   the word order but can never change a figure. A sentence with no translation stays in English and is marked lang="en".
   A new language is one more file in data/i18n/. Nothing here changes. */
const LANG=(window.__SITE__&&window.__SITE__.lang)||window.__LANG__||'en';
const TR=()=>window.__TR__||null;
const I18={inline:new Set(['a','b','strong','small','span','i','em','br','sup','sub','abbr','cite','time','mark']),skip:new Set(['script','style']),names:null,miss:null};
const i18Dec=s=>s.replace(/&#39;/g,"'").replace(/&quot;/g,'"').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&nbsp;/g,'\u00a0').replace(/&amp;/g,'&');
const i18Enc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
/* Web addresses, file checks and codes such as G.O. numbers are the same in every language. */
const i18Latin=s=>/[A-Za-z]{2}/.test(s.replace(/\b(?:[a-z0-9-]+\.)+(?:org|in|com|gov|net)\b|\b(?=[0-9a-f]*\d)[0-9a-f]{8,}…?/g,''));
/* Take the numbers out, look the rest up, put the same numbers back. */
function i18Lookup(text){const T=TR(),nums=[],key=text.replace(/\u00a0/g,' ').replace(/\s+/g,' ').replace(/\d[\d,.]*\d|\d/g,m=>`{${nums.push(m)-1}}`),put=(s,xs)=>s.replace(/ப\. \{/g,'ப.\u00a0{').replace(/\{(\d+)\}/g,(m,i)=>nums[i]??m).replace(/\[(\d+)\]/g,(m,i)=>xs&&xs[i]!==undefined?xs[i]:m);
 if(Object.hasOwn(T.names,key))return put(T.names[key]);if(Object.hasOwn(T.strings,key))return put(T.strings[key]);
 if(!I18.names){const ns=Object.keys(T.names).filter(n=>n.length>2).sort((a,b)=>b.length-a.length);I18.names=ns.length?new RegExp('(?<![A-Za-z])(?:'+ns.map(n=>n.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')(?![A-Za-z])','g'):/$^/g}
 const xs=[],k2=key.replace(I18.names,m=>`[${xs.push(T.names[m])-1}]`);if(!xs.length)return null;
 if(Object.hasOwn(T.strings,k2))return put(T.strings[k2],xs);if(!i18Latin(k2))return put(k2,xs);return null}
function i18Note(text){if(!I18.miss)return;let k=text.replace(/\u00a0/g,' ').replace(/\s+/g,' ').trim(),n=0,x=0;k=k.replace(/\d[\d,.]*\d|\d/g,()=>`{${n++}}`);const T=TR();if(I18.names)k=k.replace(I18.names,()=>`[${x++}]`);I18.miss[k]=(I18.miss[k]||0)+1}
/* One piece of plain text (not HTML). Returns null when nothing matched. */
function i18Text(text){if(!i18Latin(text))return text;const m=text.match(/^(\s*)([\s\S]*?)(\s*)$/),t=m[2];const hit=i18Lookup(t);if(hit!==null)return m[1]+hit+m[3];
 for(const cut of [/( · )/,/(?<=[.?!”]) (?=[A-Z“₹\d])/]){const ps=t.split(cut);if(ps.length>1){const rs=ps.map(p=>i18Latin(p)?i18Lookup(p):p);if(rs.every(r=>r!==null))return m[1]+rs.join(cut.source.startsWith('(')&&cut.source[1]===' '?'':' ')+m[3]}}
 return null}
const tt=s=>LANG==='en'||!TR()?s:(i18Text(s)??s);
function i18Attr(tag){return tag.replace(/ (aria-label|placeholder|alt|title|label|data-tip)="([^"]*)"/g,(m,k,v)=>{const s=i18Dec(v);if(k==='data-tip'){try{const d=JSON.parse(s);return ` ${k}="${i18Enc(JSON.stringify([tt(d[0]),d[1].map(r=>r.map(tt))]))}"`}catch{return m}}const r=i18Text(s);if(r===null){i18Note(s);return m}return ` ${k}="${i18Enc(r)}"`})}
/* A run is a stretch of text and inline tags inside one block. */
function i18Run(run){const text=run.filter(t=>t[0]!=='<').join('');if(!i18Latin(i18Dec(text)))return run.join('');
 let depth=0,top='',ok=true;const stack=[];for(const t of run){if(t[0]!=='<'){if(!depth)top+=t;continue}if(/^<br/.test(t))continue;if(t[1]==='/'){if(!stack.length){ok=false;break}stack.pop();depth--}else{stack.push(t);depth++}}if(stack.length)ok=false;
 const tags=run.some(t=>t[0]==='<');
 if(ok&&tags&&i18Latin(i18Dec(top))){const open=[],close=[],st=[];let raw='';for(const t of run){if(t[0]!=='<'){raw+=i18Dec(t).replace(/[<>]/g,'');continue}if(/^<br/.test(t)){const i=open.push(t)-1;close.push('');raw+=`<${i}>`;continue}if(t[1]==='/'){const i=st.pop();close[i]=t;raw+=`</${i}>`}else{const i=open.push(t)-1;st.push(i);raw+=`<${i}>`}}
  const lead=raw.match(/^\s*/)[0],tail=raw.match(/\s*$/)[0],core=raw.trim(),marked=core.replace(/<(\/?)(\d+)>/g,(m,s,i)=>`<${s}${String.fromCharCode(97+ +i)}>`);
  const hit=open.length<=26?i18Lookup(marked):null;if(hit!==null)return lead+hit.split(/(<\/?[a-z]>)/).map(p=>{const m=p.match(/^<(\/?)([a-z])>$/);if(!m)return i18Enc(p);const i=m[2].charCodeAt(0)-97;return m[1]?close[i]:open[i]}).join('')+tail;
  i18Note(marked);return run.map(t=>{if(t[0]==='<')return t;const s=i18Dec(t);return i18Latin(s)?`<span lang="en">${t}</span>`:t}).join('')}
 if(!ok||!tags)return run.map(t=>{if(t[0]==='<')return t;const s=i18Dec(t),r=i18Text(s);if(r===null){i18Note(s);return `<span lang="en">${t}</span>`}return i18Enc(r)}).join('');
 let out='',i=0;while(i<run.length){const t=run[i];if(t[0]!=='<'||/^<br/.test(t)){out+=t[0]==='<'?t:i18Run([t]);i++;continue}let d=1,j=i+1;for(;j<run.length;j++){if(run[j][0]==='<'&&!/^<br/.test(run[j])){d+=run[j][1]==='/'?-1:1;if(!d)break}}out+=t+(/ translate="no"| lang="/.test(t)?run.slice(i+1,j).join(''):i18Run(run.slice(i+1,j)))+(run[j]||'');i=j+1}return out}
/* The title of an English document is quoted as printed, so a reader can find it. */
const asPrinted=LANG==='en'?'':' lang="en" translate="no"';
function L(html){if(LANG==='en'||!TR()||!html)return html;html=html.replace(/<option>([^<]*)<\/option>/g,'<option value="$1">$1</option>');const toks=html.split(/(<[^>]+>)/).filter(Boolean);let out='',run=[],hold=null;const flush=()=>{if(run.length){out+=i18Run(run);run=[]}};
 for(const t of toks){if(hold){out+=t;if(t.startsWith('</'+hold.tag))hold=--hold.n?hold:null;else if(new RegExp('^<'+hold.tag+'[ >]').test(t))hold.n++;continue}
  if(t[0]!=='<'){run.push(t);continue}const name=(t.match(/^<\/?([a-zA-Z0-9]+)/)||[])[1],low=(name||'').toLowerCase(),tag=t[1]==='/'?t:i18Attr(t);
  if(I18.inline.has(low)&&!/ translate="no"/.test(t)){run.push(tag);continue}flush();out+=tag;if(t[1]!=='/'&&(I18.skip.has(low)||/ translate="no"/.test(t)||low==='option'&&/ lang="/.test(t)))hold={tag:low,n:1}}
 flush();return out}
/* Text written after the page is drawn (filters, tooltips, answers) is translated as it appears. */
function i18Watch(){if(LANG==='en'||!TR()||!window.MutationObserver||!document.body)return;const flat=el=>[...el.childNodes].every(n=>n.nodeType===3||n.nodeType===1&&I18.inline.has(n.localName)&&flat(n)),fix=el=>{if(!el||el.closest('[translate="no"],script,style,[lang="en"]'))return;if(flat(el)){if(!i18Latin(el.textContent))return;const h=el.innerHTML,r=L(h);if(r!==h)el.innerHTML=r;return}for(const n of [...el.childNodes]){if(n.nodeType===1)fix(n);else if(n.nodeType===3&&i18Latin(n.data)){const r=i18Text(n.data);if(r!==null&&r!==n.data)n.data=r}}};
 const ob=new MutationObserver(ms=>{ob.disconnect();const seen=new Set();for(const m of ms){let t=m.type==='characterData'?m.target.parentElement:m.target;if(t&&t.nodeType===1){while(t.parentElement&&I18.inline.has(t.localName))t=t.parentElement;if(!seen.has(t)){seen.add(t);if(t.isConnected)for(const n of (m.addedNodes.length&&!flat(t)?m.addedNodes:[t]))fix(n.nodeType===1?n:t)}}}watch()});const watch=()=>ob.observe(document.body,{childList:true,subtree:true,characterData:true});watch()}
