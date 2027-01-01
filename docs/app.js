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
    process:{
      '只保留变量':[[0,'计算 12 + 8，得到 20。'],[1,'输出 20 后子进程退出。'],[2,'父进程已收到 20，目录里没有文件。']],
      '另存文件':[[0,'先写入 draft.txt，再打印 20。'],[1,'子进程退出，文件仍在。'],[2,'读回文字 20，退出实验后清理目录。']],
      '换一次任务':[[0,'第一轮保存后清理专用目录。'],[1,'下一轮使用全新的临时目录。'],[2,'没有保存，读不到上一轮的文件。']]
    },
    paths:{
      '两个同名文件':[[0,'同一脚本先后在 a、b 运行。'],[1,'相对路径分别落在 a/draft.txt 和 b/draft.txt。'],[2,'先读到 12，再读到 8。']],
      '第二份缺失':[[0,'只在 a 创建资料。'],[1,'第二轮从 b 目录开始寻找。'],[2,'结果为 missing，不复用第一份资料。']],
      '绝对路径':[[0,'假设当前目录是 /work/b。'],[1,'给出 /work/a/draft.txt，路径从根开始。'],[2,'读取 a 中的 12。']]
    },
    records:{
      '合格文字':[[0,'验证两个编号及文字 12、8。'],[1,'转换为整数，分别登记到 A、B。'],[2,'编号齐全，合计 20。']],
      '重复编号':[[0,'收到 A 和 A。'],[1,'第二次写入前发现重复，停止。']],
      '非法页数':[[0,'A 合法，B 的值为 eight。'],[1,'页数格式错误，不交付部分结果。']]
    },
    versions:{
      '查看三个版本':[[0,'暂存 report.txt，内容为 base。'],[1,'从同一份提交分别创建 engine 和 platform，提交 read 和 save。'],[2,'用 git show 读取三个分支，依次得到 base、read、save。']],
      '暂存后继续改':[[0,'把 read 放入暂存区，再将工作目录中的文字改成 save。'],[1,'不再执行 add，直接执行普通的 git commit。'],[2,'提交中保存 read，工作目录仍有未暂存的 save。']],
      '两个工作树':[[0,'主目录暂存 read，review 目录只修改为 save。'],[1,'在主目录提交 read，review 的暂存区不受影响。'],[2,'review 仍能看到自己的未暂存修改，分支没有随 main 移动。']]
    },
    backlog:{
      '重复请求':[[0,'依次收到 A、B、A、C，第二个 A 已在集合中。'],[1,'队列保留 A、B、C，先从左端取 A。'],[2,'依次完成 A、B、C，共 3 项。']],
      '首次失败':[[0,'去重后队列为 A、B、C。'],[1,'A 第一次失败，重新排到 B、C 后面。'],[1,'B、C 先后完成，取出 A。'],[2,'A 重试成功，完成顺序为 B、C、A。']],
      '无效编号':[[0,'先收到 A，再收到全是空格的编号。'],[0,'校验抛出 ValueError，尚未进入处理队列的循环。']]
    },
    concurrency:{
      '串行等待':[[0,'先读 A，B、C 还未启动。'],[1,'理想情况下，第 300 毫秒开始 B，第 400 毫秒开始 C。'],[2,'约 600 毫秒完成，顺序为 A、B、C。']],
      '等待重叠':[[0,'同一轮发起 A、B、C，分别等 300、100、200 毫秒。'],[1,'理想情况下，B 先返回，然后是 C、A。'],[2,'约 300 毫秒收齐，gather 仍按 A、B、C 返回。']],
      '中途停止':[[0,'A 启动并进入等待。'],[1,'调用 cancel，A 收到取消异常。'],[2,'A 先执行 finally 清理，调用者等到退出后再记录 joined。']]
    },
    scheduler:{
      '两个工位先来先做':[[0,'A、B、C、D 同时入队，耗时 8、6、1、1。'],[1,'先派 A 和 B。第 6、7 个时间单位分别启动 C、D。'],[2,'平均等待 (0 + 0 + 6 + 7) ÷ 4 = 3.25，最后在时刻 8 完工。']],
      '两个工位短作业优先':[[0,'按耗时排成 C、D、B、A。'],[1,'先派 C 和 D，时刻 1 同时启动 B 和 A。'],[2,'平均等待降至 0.5，A 到时刻 9 才完成。']],
      '只留一个工位':[[0,'总工作量为 8 + 6 + 1 + 1。'],[1,'先来先做时 A 第一个做，短作业优先时 A 最后做。'],[2,'总耗时都是 16，A 完工时刻却从 8 变为 16。']]
    },
    leases:{
      '旧结果迟到':[[0,'时刻 0，A 领取第 1 代租约。'],[1,'A 未续期，时刻 5 由 B 领取第 2 代。'],[2,'时刻 6 拒绝 A 的旧结果。'],[2,'时刻 7 接受 B 的结果，任务标记为 done。']],
      '提前续期':[[0,'A 的租约原定时刻 5 到期。'],[1,'时刻 3 成功续期 5 个单位，有效期延至 8。'],[1,'时刻 5，B 暂时无法接手。'],[2,'时刻 7，A 仍有资格提交。']],
      '用户取消':[[0,'A 领取第 1 代租约。'],[1,'执行期间用户取消，状态变为 cancelled。'],[2,'即使还没到期，A 的提交也被拒绝，结果保持为空。']]
    },
    focus:{
      '目标未变':[[0,'计划在设备 lab 的草稿标题框输入。'],[1,'当前时刻 3，授权到 5，目标版本和焦点都匹配，已有确认。'],[2,'would type 表示模拟检查通过，未发送按键。']],
      '新窗口弹出':[[0,'原定目标是草稿窗口。'],[1,'再次观察时前台窗口已变成 popup。'],[2,'pause: window，暂停并重新核对窗口。']],
      '焦点移到正文':[[0,'计划填写标题，用户已确认。'],[1,'窗口没变，但焦点从 title 移到了 body。'],[2,'pause: focus，先恢复并核对焦点，不能继续沿用旧判断。']]
    },
    planning:{
      '并行读取':[[0,'A 和 B 都不依赖其他节点。'],[1,'第一批领取 A、B。'],[1,'A 完成，total 仍缺 B。'],[2,'B 完成，total 就绪。']],
      '循环依赖':[[0,'A 等 B，B 也等 A。'],[0,'prepare 抛出 CycleError，没有派发。']],
      '缺失依赖':[[0,'声明了 B，却把依赖写成 b。'],[0,'校验发现未注册的 b，停止建图。']]
    },
    events:{
      '乱序到达':[[0,'收到 1 start。'],[1,'收到 3 done，仍缺 2。'],[1,'重复的 1 内容相同。'],[2,'收到 2，展示 start → saved → done。']],
      '同号冲突':[[0,'第 1 条已保存 start。'],[1,'又收到第 1 条，内容不同，拒绝覆盖。']],
      '两个任务':[[0,'甲的第 2 条先到。'],[1,'乙的第 1 条不能补甲的缺口。'],[2,'甲的第 1 条到达，甲可以回放两条。']]
    },
    contexts:{
      '同源不同上下文':[[0,'在 A 的第一页写入 pages=25。'],[1,'A 的另一页可见，B 的同源页读到空值。'],[2,'两个上下文都关闭，数量归零。']],
      '只关闭标签页':[[0,'同一个上下文打开页面并写入草稿。'],[1,'关闭页面，重新打开同源页。'],[1,'仍读到草稿，关页不等于关闭工作区。']],
      '取消任务':[[0,'创建工作区并打开页面。'],[1,'实验抛出取消异常。'],[2,'退出 with 时关闭上下文，页面随之关闭。']]
    },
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
