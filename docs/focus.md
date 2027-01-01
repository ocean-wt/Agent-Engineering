# 49｜虚拟桌面与移动环境，输入之前怎样确认光标还在原处

> 助手刚准备把标题填进草稿，通知弹窗却抢走了键盘焦点。屏幕上原表单还看得见，此刻能继续输入吗？

建议先读 [第 48 章](contexts.md)和[第 33 章](leases.md)。本章用 Python 3.10+ 模拟界面变化。不会控制鼠标、连接手机、读取屏幕或发送文字。你要交付的是一个可以解释为什么暂停的判断函数。

## 🟢 基础篇 · 先找到会真正收到按键的位置

打开一本纸质表格，用手指指着“标题”。你还没落笔，同事把另一张表盖在上面。笔的位置没有变，写下的字却会落到另一张纸上。GUI 是图形用户界面。它由窗口、按钮、输入框等可以变化的对象组成，控制系统要区分看到什么和下一次操作会落到哪里。

| 层次 | 虚拟桌面上看什么 | 手机端的相近问题 |
| --- | --- | --- |
| 设备 | 当前桌面实例与任务分配关系 | 分到的模拟器或设备是否已被重新分配 |
| 应用 | 当前前台程序 | 当前前台 App 是否切换 |
| 自动化上下文 | 驱动正在操作哪类界面 | 原生控件或应用内嵌网页 WebView |
| 窗口与界面版本 | 当前文档、弹窗、页面重绘 | 当前页面、系统对话框、方向变化 |
| 焦点 | 哪个控件会收到键盘输入 | 光标在哪个输入框，是否已失焦 |

虚拟桌面把窗口和输入设备放在远端环境中，人在本地看到的可能只是一帧画面。手机里的 WebView 则像嵌入应用的一小块浏览器。同一台设备上，即使应用名称不变，驱动面对的控件体系也可能发生改变。Appium 的 context 与上一章 Playwright 的浏览器上下文承担不同职责，不能凭名字相似就把它们当作相同的隔离手段。

### 先看图，暂时不要看判断结果

```text
第 1 秒   桌面 lab · 第 1 次分配 · notes · 草稿 v2 · 标题框
第 2 秒   用户同意填写这个标题
第 3 秒   同一桌面 · notes · 确认弹窗 · 默认按钮
第 5 秒   原使用资格到期
```

把时钟停在第 3 秒。设备没变，程序没变，授权也曾经给过。但用户确认的是草稿里的标题框，新出现的窗口没有包含在原确认中。此时最有用的反馈是告诉用户“窗口已切换，尚未输入”。

## 🔵 原理篇 · 为什么相同坐标和相同标题都不够

先在纸上画两个同样大的窗口，把“标题”和“正文”两个输入框的位置对调。用固定坐标定位，在第一张纸上正确，在第二张纸上就错了。改用窗口标题又如何？两份尚未命名的文档可能都叫“新建文档”。只比较标题，仍然缺少目标身份。

本课把计划时的目标记为 expected，执行前重新观察到的对象记为 live。相同的设备编号可能被再次出租，所以还要比较分配代次。窗口恢复原名称时文档可能已更新，所以再比较界面版本。即使两个焦点都为空，也只能说明我们不知道接收者。

```text
仍在租期内？ → 同一设备和代次？ → 同一应用与上下文？
    → 同一窗口和版本？ → 已知且相同的焦点？ → 确认仍有效？
任一步不成立 → 暂停，说明首先失败的条件
全部通过     → 仅返回“可以尝试”的模拟结论
```

这些条件是交集。只要有一项不满足，其他五项正确也不应执行。代码采用首次失败就返回的写法，日志中的一个原因只表示第一个被发现的问题。修复后要从头复核其余条件。

### 从一次延迟算出观察有多旧

假设远端截图生成用了 80 毫秒，传输 120 毫秒，识别与规划 400 毫秒，动作请求回程 100 毫秒。若按顺序执行，从开始截图到动作抵达约有 700 毫秒。中间任何一次切换都能让旧位置失效。若在动作侧再做一次本地目标核对，就能缩短依赖旧画面的时间。最后一次检查与动作之间仍有间隙，不能把缩短延迟当作消除竞争。

## 🟡 实践篇 · 只换一个字段，观察程序在哪一步停下

在仓库根目录执行以下两行。没有图形桌面也能运行。

```bash
python -B labs/focus.py
python -B -m unittest discover -s tests -p test_focus.py -v
```

```text
would type
pause: window
pause: focus
```

第一轮观察与计划完全一致，返回 would type。没有发生真实输入。第二轮仅改变窗口标识，停在窗口检查。第三轮恢复原窗口，只把焦点改成正文框，停在焦点检查。三轮都传了 approved=True，由此可见一次同意不能替代现场核对。

再在终端尝试到期边界。即使目标没变，时间已经等于截止时刻，预期依然是 pause: expired。

```bash
python -B -c "from labs.focus import View,decide; v=View('lab',1,'notes','native','draft',2,'title'); print(decide(v,v,5,5,True))"
```

如果第一次接触类，先把 View 想成有固定七列的表。构造时按列填值。`replace` 可以复制一行并只修改指定列，适合做对照实验。

### 跟着行号读完整程序

对照 [实验文件](../labs/focus.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–12 行 · 先保存当时看到的目标

```python source
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class View:
    device: str
    generation: int
    app: str
    context: str
    window: str
    revision: int
    focus: str
```

- **1 行**　导入 dataclass 和 replace，分别用于声明数据结构和构造只差一项的新记录。
- **4–5 行**　frozen=True 限制普通赋值修改记录，避免做对照时把计划也一起改了。它不提供系统级权限保护。
- **6–7 行**　device 记录实验设备编号，generation 记录它第几次分配给任务。编号相同仍要看代次。
- **8–9 行**　app 表示前台应用，context 是驱动当前面对的界面类型。本例使用简单标签，具体值由真实驱动提供。
- **10–12 行**　window 指向具体窗口，revision 用来识别同一窗口里的内容变化，focus 标明将接收输入的控件。

#### 第 15–23 行 · 先检查使用权，再检查目标

```python source
def decide(expected, live, now, until, approved=False):
    if now >= until:
        return "pause: expired"
    if (live.device, live.generation) != (expected.device, expected.generation):
        return "pause: device"
    if (live.app, live.context) != (expected.app, expected.context):
        return "pause: app"
    if (live.window, live.revision) != (expected.window, expected.revision):
        return "pause: window"
```

- **15 行**　expected 与 live 分开传入。时间与到期点来自控制方，未指定批准时默认暂停。
- **16–17 行**　到点失效。过期时先处理环境归属，无需继续判断页面内容。
- **18–19 行**　同时比较设备和代次。对重新分配的设备，即使窗口碰巧相同也拒绝继续。
- **20–21 行**　核对应用与自动化上下文，防止从原生页面意外切到内嵌网页。
- **22–23 行**　核对窗口与版本。窗口没换但内容变了，同样需要重新观察。

#### 第 24–28 行 · 处理未知焦点和未授权动作

```python source
    if not expected.focus or live.focus != expected.focus:
        return "pause: focus"
    if approved is not True:
        return "pause: approval"
    return "would type"
```

- **24–25 行**　计划里必须指定接收控件。当前观察和计划不一致也暂停。两个空字符串不能成为“相同目标”的证据。
- **26–27 行**　教学开关只接受布尔值 True。字符串 "true" 是文字，不能凭非空就当作批准。
- **28 行**　最后一行只返回文字，函数不具备真实输入能力。

#### 第 31–34 行 · 构造三个可比较的现场

```python source
if __name__ == "__main__":
    plan = View("lab", 1, "notes", "native", "draft", 2, "title")
    for view in (plan, replace(plan, window="popup"), replace(plan, focus="body")):
        print(decide(plan, view, now=3, until=5, approved=True))
```

- **31–32 行**　计划中的设备是 lab，应用是 notes，目标是草稿第二版的标题框。
- **33 行**　依次使用原计划、弹窗副本、正文焦点副本。每个副本都从原计划得到，第二个变化不会污染第三轮。
- **34 行**　固定时间、到期点与批准开关，让三种结果只能来自界面差异。

### 项目练习 · 给中断后的页面写一份解释

创建 `my_focus.py`，运行 `python -B my_focus.py`。你将模拟一次任务暂停、设备重分配和重新确认。先遮住最后两行预测。

```python
from dataclasses import replace
from labs.focus import View, decide

old = View("mobile", 4, "notes", "native", "draft", 1, "title")
current = replace(old, generation=5)
print(decide(old, current, 3, 8, True))
reviewed = current
print(decide(reviewed, current, 4, 8))
print(decide(reviewed, current, 4, 8, True))
```

输出依次为 pause: device、pause: approval、would type。`reviewed = current` 代表练习中已重新核对目标，真正系统还要拿到新租约，向用户展示目标与拟输入内容，并验证新的批准。不能在失焦后自动替换计划、自动勾选确认。

只把最后一次的 current 改成 `replace(current, context="webview")`，保留 reviewed 不动。若程序返回 pause: app，说明批准后发生的界面类型变化也能被发现。

## 🟠 进阶篇 · 从 Appium 客户端分清查询和切换

打开 [Appium Python Client 固定提交的 context.py 第 23–45 行](https://github.com/appium/python-client/blob/cb98fffbdaf1cd987df2dc7077323cffe59d7b56/appium/webdriver/extensions/context.py#L23-L45)。contexts 请求当前会话可用的上下文列表，current_context 请求当前所选的一个上下文。列表里有某个上下文，并不意味着驱动正在使用它。

再读 [第 48–62 行](https://github.com/appium/python-client/blob/cb98fffbdaf1cd987df2dc7077323cffe59d7b56/appium/webdriver/extensions/context.py#L48-L62)。context 属性转到 current_context，下面的注册代码为列举和查询使用 GET，为切换注册 POST。注册命令本身没有执行切换。即使当前上下文已经一致，这段源码仍没有告诉你实际键盘焦点在哪个输入框。焦点与窗口需要额外证据。这里是静态跟读，没有运行 Appium 服务。

运行 `python -B -m pdb labs/focus.py`，输入 `b 22`、`c`、`c`、`p (expected.window,live.window)`，应看到 draft 和 popup。继续输入 `n` 看分支跳到哪一行。若看到两边都为 popup，优先检查计划对象是不是在观察后被覆盖了。

## 🔴 架构篇 · 把失败变成用户能接管的状态

在受控环境中，调度方维护任务、资源归属和授权。界面适配器负责提供最新窗口、当前控件及可访问性信息。真正的批准还应关联动作、内容版本、目标范围与失效时间。实验里的一个布尔值无法表达这些条件。

远端窗口若出现提示框，停止发出新动作，记录最近一次已确认的业务步骤，向用户显示“目标已切换，尚未填写”。若上一动作已经提交但没有回执，显示“正在核对结果”，先查询业务状态。直接重复点击可能造成第二笔提交。

选择虚拟桌面、模拟器或真实设备时，分别比较启动速度、设备特性、用户接管方式与清理能力。模拟器适合稳定回放，真实设备还要验证软键盘、输入法、旋转和系统弹窗。试运行若发生任何错误目标放行，先关闭自动输入通道，保留只读观察和人工接管。不要在日志中保存原始输入或完整屏幕。

## 自测、面试与交付

- **L1**　窗口可见与控件有焦点有什么区别？
- **L2**　同一个窗口从 v2 变成 v3，同时焦点丢失，先返回什么？
- **L3**　构造一个设备不变但代次变化的对照。
- **L4**　面试追问，只能读到当前 Appium 上下文，能否证明输入安全？
- **L5**　控制连接断开后，怎样区分尚未执行与结果未知？

[本章参考答案](../solutions/focus.md) · [实验源码](../labs/focus.py) · [自动测试](../tests/test_focus.py) · [课程地图](../project/CURRICULUM.md)
