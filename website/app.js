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
    http_api:{
      '正常收到回执':[[0,'向本机 /draft 提交一次 POST。'],[1,'服务端在记录中增加 T。'],[2,'客户端读到 201，观察者数到 1 份。']],
      '同样断线，两种结果':[[0,'第一次请求在登记前断开。'],[2,'客户端得到 closed，服务端有 0 份。'],[0,'第二次实验重新发起独立请求。'],[1,'先登记 T，再关闭连接。'],[2,'客户端也得到 closed，这次有 1 份。单凭断线无法判断。']],
      '等待超时':[[0,'客户端把读取上限设为 200 毫秒。'],[1,'服务端登记 T，随后等待结束信号。'],[2,'读取超时，观察者仍数到 1 份，先查账。']]
    },
    contracts:{
      '合格数据':[[0,'把 JSON 文本解码成对象。'],[1,'version 为 1，task 为 T，pages 是整数 20。'],[2,'当前任务确实是 T，交出页数 20。']],
      '少了一栏':[[0,'解析得到 version 和 task。'],[1,'缺少 pages，报告 missing pages，停止。']],
      '发错任务':[[0,'收到标记为 S 的 20 页结果。'],[1,'字段和类型都符合 v1。'],[2,'当前任务要求 T，报告 wrong task，不交给下一步。']]
    },
    transactions:{
      '写一半失败':[[0,'开始写事务，T 尚不存在。'],[1,'插入草稿，同一连接看到 (1, 0)。'],[1,'写回执前发生异常，退出事务时回滚。'],[2,'两表回到 (0, 0)，可以重新保存。']],
      '同号重试':[[0,'开始时没有 T。'],[1,'插入 T 的草稿和回执。'],[2,'提交后为 (1, 1)。'],[0,'再次提交相同的 T 和 20 页。'],[2,'已有相同草稿，返回 reused，仍为 (1, 1)。']],
      '同号不同内容':[[0,'查到 T 已存 20 页。'],[1,'这次要写 25 页，检测到 conflict。'],[2,'回滚本轮，原记录仍然是 20 页。']]
    },
    team:{
      '同一人投两次':[[0,'需要 sum 与 index 两位复核者。'],[1,'sum 两次都报 20，字典里只有一个角色。'],[2,'wait，继续等 index，没有交稿指令。']],
      '意见不一致':[[0,'两人都核对 v1。'],[1,'sum 给出 20，index 给出 21。'],[2,'conflict，保留分歧并暂停交稿。']],
      '逆序且重投':[[0,'两位复核者各自计算。'],[1,'index 先报 20，sum 报 20 又重复一次。'],[2,'两名不同角色一致，给 editor 一条 20 页交稿指令。']]
    },
    handoff:{
      '取回指定版本':[[0,'快照和当前任务都指向 T、v1、lab-1。'],[1,'按 (T, v1) 取回 12 和 8，跳过新版的 13。'],[2,'回执归属正确且页数为 20，核验通过。']],
      '丢失环境字段':[[0,'旧导出器只记录了任务和版本。'],[0,'missing box，不能猜测原来的环境。']],
      '回执来自别处':[[0,'快照指定 lab-1。'],[1,'取回 v1 对应的两份资料。'],[2,'回执来自 lab-2，即使也写着 20 页，仍返回 receipt box。']]
    },
    access:{
      '本地预览':[[0,'申请读 input 并写 preview。'],[1,'两项都在允许集合中。'],[2,'原件保留 pages=20，预览为 PAGES=20。']],
      '写错目标':[[0,'已经读取原件，接着申请写 input。'],[1,'只允许写 preview，拒绝覆盖原件。'],[2,'原件不变，本轮没有预览。']],
      '写完又申请联网':[[0,'申请生成预览后连接 web。'],[1,'读输入和写预览都允许，先完成本地写入。'],[1,'联网不在清单内，拒绝并停止。'],[2,'先前写好的预览仍可读回，停止不会撤销已完成的写入。']]
    },
    layers:{
      '重启与新建':[[0,'以同一份镜像创建甲，初次读到 base。'],[1,'甲写入自己的可写层，重启甲仍能读到 pages=20。'],[2,'创建乙时可写层为空，乙从镜像读到 base。']],
      '同一外部存储':[[0,'甲接入空的外部存储，原位置被遮住。'],[1,'甲把 pages=20 写到挂载的 draft。'],[2,'乙也接入这份存储，读到 pages=20。']],
      '名字相同，存储不同':[[0,'两份存储初始都为空，分别给甲、乙使用。'],[1,'甲写入 pages=25，修改只落到第一份存储。'],[2,'乙使用第二份存储，读取同名草稿仍得到 None。']]
    },
    tokens:{
      '按字符切分':[[0,'报告A报告按字符分成 5 项。'],[1,'编号为 [0, 1, 2, 0, 1]。'],[2,'窗口 10 减格式 2 再减正文 5，剩 3，无法预留 4。']],
      '启用相邻合并':[[0,'两处“报”和“告”都相邻且顺序正确。'],[1,'报告、A、报告的编号是 [3, 2, 3]。'],[2,'还剩 10 − 2 − 3 = 5 个位置，预留 4 后余 1。']],
      '恰好够用':[[0,'报告A告报的后两个字顺序相反。'],[1,'只合并第一处，得到 [3, 2, 1, 0]。'],[2,'还剩 4 个位置，恰好满足预留目标。']]
    },
    attention:{
      '第一行不遮罩':[[0,'查询 [0, 0] 与两个键的点积都是 0。'],[1,'都可见，两个指数都是 1，权重各为 0.5。'],[2,'加权结果为 12 × 0.5 + 8 × 0.5 = 10。']],
      '只看前缀':[[0,'第一行的两个原始分数仍为 0。'],[1,'排除未来的第二项，第一行权重变为 [1, 0]。'],[2,'输出为 12。即使把未来的 8 改为 80，结果也不变。']],
      '手算第二行':[[0,'第二行的点积为 [1, 0]，除以 √2 后约为 [0.7071, 0]。'],[1,'两个位置都可见，归一化后权重约为 [0.6698, 0.3302]。'],[2,'按未舍入权重混合 12 与 8，结果约为 10.679。']]
    },
    history:{
      '超时后查到回执':[[0,'记录 intent，已用一次尝试。'],[1,'等待超时进入 unknown，先按原编号核对。'],[1,'查到成功记录，追加 found。'],[2,'进入 done，停止派发，仍只用了一次尝试。']],
      '核实可以再试':[[0,'登记第一次意图后进程退出。'],[1,'权威服务确认旧操作没有生效且不会再生效，追加 absent。'],[2,'恢复 ready，预算还剩一次，可以计划重试。']],
      '总预算耗尽':[[0,'总共允许两次尝试。'],[1,'两轮都登记意图、超时并确认未生效。'],[2,'状态虽然是 ready，尝试次数已达 2，转人工 review。']]
    },
    registry:{
      '切换到新版':[[0,'目录中可见 pages_v1 与 pages_v2。'],[1,'v2 收到 file 字段，报告 schema，查询次数为 0。'],[1,'改用 document 传入 A，查询一次。'],[2,'编号一致且时刻 7 早于截止时刻 8，接受 20 页。']],
      '发现后撤权':[[0,'发现工具时具备 read 权限。'],[1,'调用时授权已撤销，返回 denied，未执行底层查询。']],
      '回执恰好过期':[[0,'选择 pages_v2。'],[1,'使用 document 查询 A，底层已执行。'],[2,'当前时刻和截止时刻都是 8，返回 expired，结果不交给下游。']]
    },
    boot:{
      '串行冷启动':[[0,'模拟排队 30 毫秒，再依次准备磁盘 80 和网络 50 毫秒。'],[1,'时刻 160 开始创建 VMM，到 200 完成，来宾再用 60。'],[2,'探测结束时为 280 毫秒，超过 250 毫秒期限。']],
      '并行准备':[[0,'队列结束后同时准备磁盘和网络，汇合于第 110 毫秒。'],[1,'VMM 用 40 毫秒，来宾用 60 毫秒，到时刻 210。'],[2,'假设探测通过，总计 230 毫秒，在 250 毫秒内可派发。']],
      '按时却不健康':[[0,'仍按并行方案准备，时刻 110 两项齐备。'],[1,'来宾在第 210 毫秒完成启动。'],[2,'探测于第 230 毫秒报告失败，保持 hold，暂不派发。']]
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
