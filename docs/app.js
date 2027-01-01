const $ = id => document.getElementById(id);
const theme = document.querySelector('.theme');
try { document.documentElement.dataset.theme = localStorage.getItem('ae-theme') || 'light'; } catch {}
theme.onclick = () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('ae-theme',next); } catch {}
};
const q = $('q'), results = $('results');
function search() {
  const term = q.value.trim().toLowerCase();
  results.replaceChildren();
  results.hidden = !term;
  if (!term) return;
  const seen = new Set();
  for (const [url,title,body] of window.bookIndex) {
    const p = body.toLowerCase().indexOf(term);
    if (p < 0 || seen.has(url)) continue;
    seen.add(url);
    const item = document.createElement('a');
    item.href = url;
    item.textContent = title.split('：')[0]+' · '+body.slice(Math.max(0,p-10),p+30);
    results.append(item);
    if (seen.size === 8) break;
  }
  if (!seen.size) results.textContent = '没有匹配内容，请换个关键词。';
}
q.oninput = q.onfocus = search;
results.onclick = () => { results.hidden = true; };
document.addEventListener('click',e=>{if(!e.target.closest('search')) results.hidden=true;});
document.addEventListener('keydown',e=>{
  if (e.key==='Escape') { results.hidden=true; q.blur(); }
  if (e.key==='/' && e.target!==q && !e.ctrlKey && !e.metaKey) {
    e.preventDefault(); q.focus();
  }
});
function openCode() {
  const target = $(location.hash.slice(1));
  if (target?.tagName === 'DETAILS') { target.open=true; target.scrollIntoView(); }
}
window.addEventListener('hashchange',openCode);
openCode();
for (const pre of document.querySelectorAll('pre')) {
  pre.tabIndex=0; pre.setAttribute('role','region'); pre.setAttribute('aria-label','代码或流程图');
  const btn=document.createElement('button');
  btn.type='button'; btn.className='copy'; btn.textContent='复制';
  btn.onclick=async()=>{
    const code=pre.querySelector('code');
    try { await navigator.clipboard.writeText(code.textContent); btn.textContent='已复制'; }
    catch { const r=document.createRange(); r.selectNodeContents(code); const s=getSelection(); s.removeAllRanges(); s.addRange(r); btn.textContent='已选中，请复制'; }
    setTimeout(()=>btn.textContent='复制',2000);
  };
  pre.before(btn);
}
const lab=$('lab');
if(lab){
  const readA=[1,'读取 A，已有 A=12，共 1 份证据。'];
  const readB=[1,'读取 B，已有 A=12、B=8，等待提交。'];
  const ready=[0,'登记输入 · ready，已提交草稿 0 份。'];
  const alloc=[0,'新建唯一工作目录，写入 pages=20。'];
  const clean=[2,'离开临时目录作用域，检查工作目录已清空。'];
  const cases={
    loop:{
      '正常 · 3 步':[readA,readB,[2,'done · 证据齐全，合计 20 页。']],
      '预算仅 2 步':[readA,readB,[2,'limit · 没有提交额度，停止。']],
      '重复读取':[readA,[1,'再次读取 A，仍只有 1 份证据。'],[1,'第三次读取 A，预算耗尽 · limit。']],
      '脏数据':[readA,[1,'bad_data · B 返回文本，未写入记录。']],
      '未授权动作':[[0,'denied · 请求发布不在白名单，未执行。']]
    },
    recovery:{
      '提交前退出':[ready,[1,'插入未提交的草稿，其他连接仍看不到。'],[1,'退出 21 · 重启后 ready，草稿 0 份。'],[2,'重新创建并提交 · created，草稿 1 份。']],
      '提交后退出':[ready,[1,'原子提交 · done，草稿 1 份。'],[2,'退出 22 · 用户没有收到回执。'],[2,'查询原任务 · reused，仍为 1 份。']],
      '同时提交':[ready,[1,'甲获得写事务，乙等待。'],[1,'甲提交，乙读到 done。'],[2,'一份草稿，甲 created，乙 reused。']]
    },
    sandbox:{
      '成功':[alloc,[1,'子进程完成 · PAGES=20。'],clean],
      '异常退出':[alloc,[1,'退出码 7 · 拒绝把旧输出当作新结果。'],clean],
      '等待超时':[alloc,[1,'预计执行 5 秒，等待上限 2 秒。'],[1,'timeout · 结束直接子进程。'],clean]
    }
  }[lab.dataset.lab];
  for(const name of Object.keys(cases)) $('mode').add(new Option(name,name));
  let cursor=0;
  function draw(){
    const steps=cases[$('mode').value];
    const step=steps[cursor-1];
    lab.querySelectorAll('[data-node]').forEach((el,i)=>el.classList.toggle('active',i===(step?.[0]??0)));
    $('event').textContent=cursor+' / '+steps.length+'　'+(step?.[1] || '先预测结果，再点下一步。');
    $('history').replaceChildren(...steps.slice(0,Math.max(0,cursor-1)).map(x=>{
      const li=document.createElement('li'); li.textContent=x[1]; return li;
    }));
    $('next').disabled=cursor===steps.length;
    $('next').textContent=cursor===steps.length?'已结束':'下一步 →';
  }
  $('mode').onchange=$('reset').onclick=()=>{cursor=0;draw();};
  $('next').onclick=()=>{cursor++;draw();};
  draw();
}
