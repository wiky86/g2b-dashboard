'use strict';
// All changes are temporary and local to the current page. No storage or network calls.
const ScoreCustomize = (() => {
  const groups = [
    {id:'scope',label:'사업 수행 유형',max:40,items:[['direct','교육 운영·인재양성',40],['content40','교육콘텐츠·교재 개발 (과업 명확)',40],['content32','교육콘텐츠·교재 (과업 미확인)',32],['general','일반 교육·연수',32],['platform','교육 시스템·플랫폼',27],['research','교육 연구·컨설팅',20],['none','교육사업 근거 없음',0]]},
    {id:'domains',label:'전문 분야 적합성',max:30,items:[['finance','금융',30],['ai','AI·데이터',26],['digital','디지털·IT',22],['new','신기술(반도체·로봇 등)',18],['none','일반·미확인',0]]},
    {id:'audience',label:'교육 대상 적합성',max:20,items:[['adult','성인·청년·대학생',20],['prof','교원·공공·직무 종사자',16],['child','아동·청소년',3],['unknown','교육 대상 미확인',8],['none','교육사업 근거 없음',0]]},
    {id:'task',label:'수행 과업 명확성',max:10,items:[['10','명확한 수행 과업',10],['5','과업 미확인',5],['0','교육사업 근거 없음',0]]}
  ];
  const capItems=[['no_scope','직접 교육사업 근거 없음',25],['platform','교육 시스템·플랫폼 중심',59],['research','연구·컨설팅 중심',59],['child','아동·청소년 중심',59],['school','방과후·늘봄·돌봄 중심',25],['excluded','제외 과업',25],['facility','시설·장비 중심',25]];
  const defaults=()=>({weights:Object.fromEntries(groups.map(g=>[g.id,g.max])),points:Object.fromEntries(groups.map(g=>[g.id,Object.fromEntries(g.items.map(([k,_,v])=>[k,v]))])),caps:Object.fromEntries(capItems.map(([k,_,v])=>[k,v])),useCaps:true});
  const validInt=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max;
  function valid(c){return !!c&&groups.every(g=>validInt(c.weights?.[g.id],100)&&g.items.every(([k])=>validInt(c.points?.[g.id]?.[k],g.max)))&&groups.reduce((s,g)=>s+c.weights[g.id],0)===100&&capItems.every(([k])=>validInt(c.caps?.[k],100))&&typeof c.useCaps==='boolean';}
  function parse(row){try{const d=JSON.parse(row['평가데이터']);if(!d||!groups.every(g=>{const k=d[g.id];return g.id==='domains'?Array.isArray(k)&&k.length>0&&k.every(v=>g.items.some(([x])=>x===v)):g.items.some(([x])=>x===k);})||!Array.isArray(d.caps)||!d.caps.every(k=>capItems.some(([x])=>x===k)))return null;return d;}catch{return null;}}
  function calculate(row,c){const d=parse(row);if(!d)return null;const parts=groups.map(g=>{const keys=g.id==='domains'?d.domains:[d[g.id]];const key=keys.reduce((a,b)=>c.points[g.id][b]>c.points[g.id][a]?b:a);const base=c.points[g.id][key];return {label:g.label,name:g.items.find(([k])=>k===key)[1],value:base*c.weights[g.id]/g.max,max:c.weights[g.id]};});const caps=c.useCaps?d.caps.map(k=>({label:capItems.find(([x])=>x===k)[1],value:c.caps[k]})):[];const score=Math.min(100,Math.round(parts.reduce((s,p)=>s+p.value,0)),...caps.map(x=>x.value));return {score,parts,caps};}
  const category=s=>s>=80?'최우선 검토':s>=60?'적극 검토':s>=40?'선택 검토':'낮은 우선순위';
  const fmt=n=>Number(n.toFixed(1)).toString();
  function reScore(row,c){if(!c)return row;const result=calculate(row,c);if(!result)return row;return {...row,'기본점수':row['점수'],'점수':String(result.score),'분류':category(result.score),'평가근거':result.parts.map(p=>`${p.label} ${fmt(p.value)}/${p.max} (${p.name})`).join(' · ')+(result.caps.length?' · 상한: '+result.caps.map(p=>`${p.value}점 (${p.label})`).join('; '):c.useCaps?'':' · 상한 미적용')};}
  function mount(onChange){const $=id=>document.getElementById(id);const panel=$('custom-panel'),toggle=$('custom-toggle'),form=$('custom-form'),msg=$('custom-message'),badge=$('custom-mode');let active=null,available=false;const input=(id,value,max)=>`<input id="${id}" type="number" min="0" max="${max}" step="1" value="${value}" required inputmode="numeric">`;
    $('custom-weights').innerHTML=groups.map(g=>`<label>${g.label}${input('w-'+g.id,g.max,100)}</label>`).join('');
    $('custom-points').innerHTML=groups.map(g=>`<fieldset><legend>${g.label} · 기본 ${g.max}점 기준</legend>${g.items.map(([k,label,v])=>`<label>${label}${input('p-'+g.id+'-'+k,v,g.max)}</label>`).join('')}</fieldset>`).join('');
    $('custom-caps').innerHTML=capItems.map(([k,label,v])=>`<label>${label}${input('cap-'+k,v,100)}</label>`).join('');
    function value(id){const x=$(id);return x.value.trim()===''?NaN:Number(x.value);}
    function read(){return {weights:Object.fromEntries(groups.map(g=>[g.id,value('w-'+g.id)])),points:Object.fromEntries(groups.map(g=>[g.id,Object.fromEntries(g.items.map(([k])=>[k,value('p-'+g.id+'-'+k)]))])),caps:Object.fromEntries(capItems.map(([k])=>[k,value('cap-'+k)])),useCaps:$('custom-use-caps').checked};}
    function check(){const c=read(),sum=Object.values(c.weights).reduce((a,b)=>a+b,0);$('custom-total').textContent=Number.isFinite(sum)?sum+' / 100점':'입력 확인';$('custom-total').classList.toggle('error',sum!==100);const ok=valid(c);$('custom-apply').disabled=!ok||!available;msg.textContent=!available?'새 평가 데이터가 필요합니다. 수집 및 배포 후 사용할 수 있습니다.':!ok?'배점 합계 100점 및 각 항목의 허용 범위를 확인하세요.':'설정 변경은 적용 버튼을 누른 뒤 현재 화면에만 반영됩니다.';return c;}
    function write(c){for(const g of groups){$('w-'+g.id).value=c.weights[g.id];for(const [k] of g.items)$('p-'+g.id+'-'+k).value=c.points[g.id][k];}for(const [k] of capItems)$('cap-'+k).value=c.caps[k];$('custom-use-caps').checked=c.useCaps;check();}
    function set(c){active=c;badge.textContent=c?'맞춤 평가 적용 중':'기본 평가 v4.0';badge.classList.toggle('custom-active',!!c);onChange(c);}
    toggle.onclick=()=>{panel.hidden=!panel.hidden;toggle.setAttribute('aria-expanded',String(!panel.hidden));};
    form.addEventListener('input',check);form.addEventListener('submit',e=>{e.preventDefault();const c=check();if(available&&valid(c))set(c);});
    $('custom-reset').onclick=()=>{write(defaults());set(null);};
    check();return {setRows(rows){available=rows.length>0&&rows.every(r=>parse(r));if(!available&&active)set(null);if(!active)badge.textContent=available?'기본 평가 v4.0':rows.length?'기존 평가 · 갱신 필요':'기본 평가 v4.0';check();}};
  }
  return {defaults,valid,parse,calculate,reScore,mount};
})();
if(typeof module!=='undefined')module.exports=ScoreCustomize;
