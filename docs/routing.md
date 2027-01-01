# 37｜模型路由与降级，首选模型停机，能把私有报告发往云端吗？

> 一份内部报告只允许在本机处理。本地首选模型停机，备用模型需要 4 分钱，云端只要 1 分钱。你手里还有 3 分钱。应该选谁？

先读 [36 模型适配器](adapters.md)。适配器解决请求格式问题。这次要在发送内容之前决定请求可以去哪里。 基础实验使用 Python 3.10+ 标准库和虚构数据。

## 🟢 基础篇 · 先看地址能不能寄，再看运费

寄内部文件时，收件范围写在审批单上。快递员可以选更快的路线，却无权新增收件人。模型路由（Routing）也要先检查允许的数据处理位置，再比较费用和时间。现实中还要核对日志、备份和二次转发位置，光看“本地”标签不够。

| 名称 | 含义 | 示例 |
| --- | --- | --- |
| 部署 | 一处可独立调用的模型实例 | 本机 primary |
| 降级或回退（Fallback） | 首选不可用时改走仍满足要求的路径 | 本机 backup |
| 硬约束 | 任意一项不满足就排除 | 地域、授权、预算、截止时间 |
| 排序偏好 | 在合格者之间决定先后 | 优先省钱，同价优先快 |

这里假设三处都具备任务需要的能力，健康状态在请求前已知。现实里若备用模型缺少工具调用能力，不能靠改个模型名字解决。要把能力也列为硬约束。

## 🔵 原理篇 · 把“可以”和“更好”分成两次判断

一次请求只允许本机，假设剩余 100 毫秒，首选已离线。下表所有价格和时延都是教学假设，费用按每次完整调用的人民币分计算，时延按毫秒计算。

| 模型 | 位置 | 费用 | 时延 | 预算 4 分 | 预算 3 分 |
| --- | --- | --- | --- | --- | --- |
| primary | 本机 | 2 | 70 | 离线 | 离线 |
| backup | 本机 | 4 | 90 | 可选 | 超支 |
| cloud | 远端 | 1 | 40 | 不允许 | 不允许 |

```text
受信规则 + 剩余预算 → 逐一排除越界和不可用部署 → 候选为空 → 停止并交代理由
                                             └→ 仍有候选 → 按费用、时延选取
```

预算等于报价时允许通过。若预算降为 3 分，最后一个合法候选也消失。给隐私违规加一个很大的扣分仍可能在无人可选时选中云端，直接从可选集合剔除才能表达禁止。

还有一种常见误算。原来有 100 毫秒，首选已经耗去 30 毫秒才报错，这时应拿 70 毫秒重新筛选。即使余额充足，预计要 90 毫秒的备用也得放弃。

## 🟡 实践篇 · 在发出请求前让路由器给出理由

在含 README.md 的仓库根目录打开终端，逐行运行下面两条命令。如果看到 `>>>`，先输入 `exit()` 离开 Python 交互环境。

```bash
python -B labs/routing.py
python -B -m unittest discover -s tests -p "test_routing.py" -v
```

第一条命令的输出如下。第二条应运行 6 项测试，以 `OK` 结束。

```text
('backup', {'primary': 'offline', 'cloud': 'policy'})
(None, {'primary': 'offline', 'backup': 'cost', 'cloud': 'policy'})
```

左侧是选中的名称或空值。右边只记被淘汰的模型及其第一条拒绝原因。没有任何请求发出，这让我们可以安全地反复调整边界。

### 跟着行号读完整程序

以下片段来自同一个[实验文件](../labs/routing.py)。按原始行号对照阅读，运行时保留缩进并使用完整文件。

#### 第 1–14 行 · 把报价表变成只读记录

```python source
from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    name: str
    zone: str
    cents: int
    ms: int


MODELS = (Model("primary", "local", 2, 70),
          Model("backup", "local", 4, 90),
          Model("cloud", "remote", 1, 40))
```

- **1–5 行**　数据类 Model 将同一部署的字段绑在一起，frozen=True 避免在选择过程中随手改价。
- **6–9 行**　name 用于查健康状态，zone 决定能否派发，后两个整数分别是分和毫秒。
- **12–14 行**　外层圆括号构造元组，本次实验始终使用这三条报价。

#### 第 17–24 行 · 先缩小可选范围

```python source
def route(allowed, down, cents, ms):
    reasons = {}
    ready = []
    for model in MODELS:
        if model.zone not in allowed:
            reason = "policy"
        elif model.name in down:
            reason = "offline"
```

- **17–19 行**　allowed 和 down 是集合。reasons 记拒绝原因，ready 只存可选项。
- **20–22 行**　对每个部署先检查位置，未知位置默认没有获得许可。
- **23–24 行**　elif 表示仅当前一条件不满足时才继续。离线部署跳过后续费用比较。

#### 第 25–35 行 · 给合格项排序并处理空集

```python source
        elif model.cents > cents:
            reason = "cost"
        elif model.ms > ms:
            reason = "late"
        else:
            ready.append((model.cents, model.ms, model.name))
            continue
        reasons[model.name] = reason
    if not ready:
        return None, reasons
    return min(ready)[2], reasons
```

- **25–28 行**　使用大于号，所以刚好够钱或刚好赶上都可通过。
- **29–31 行**　将费用放在元组第一位。continue 跳过当前循环末尾的拒绝记录。
- **32–34 行**　记录原因。没有合格项时明确返回 None，交给上层停止任务。
- **35 行**　min 逐字段比较元组。费用相同再比时延，最后用名称打破平局，下标 2 取名称。

#### 第 38–40 行 · 模拟首选已经停机

```python source
if __name__ == "__main__":
    for budget in (4, 3):
        print(route({"local"}, {"primary"}, budget, 100))
```

- **38–40 行**　用集合只开放 local，把 primary 标为离线，固定 100 毫秒，只调低费用上限。

### 项目练习 · 检查剩余时间差一毫秒的边界

在仓库根目录保存为 `try_routing.py`，在终端运行 `python -B try_routing.py`。先在纸上写出预测，再看断言是否通过。

```python
from labs.routing import route

for remaining in (90, 89):
    name, reasons = route({"local"}, {"primary"}, 4, remaining)
    print(remaining, name, reasons)
    assert name == ("backup" if remaining == 90 else None)
    assert reasons["cloud"] == "policy"
```

90 毫秒时能选 backup，89 毫秒时它被标为 late。把模拟数据换成允许公开处理的任务，在集合中加入 remote，先预测更便宜的模型，再修改断言。不要用放宽授权的方式修复真实私有请求。

## 🟠 进阶篇 · 从配置文档确认回退会检查什么

看 [LiteLLM Router 的三个回退检查参数](https://github.com/BerriAI/litellm/blob/478ea068cb8f76638dd454ae6c33044add500e98/litellm/router.py#L171-L175)。这里说明了异步跨模型组回退的访问、预算和限流检查。特别注意第 174 行，预算检查为空时，回退不会通过这个钩子重新检查预算。再看同文件第 411 行，配置交给核心实现。这里只核对接口约定，没有运行完整网关。

在终端运行 `python -B -m pdb labs/routing.py`。看到 `(Pdb)` 后，依次输入 `b 33`、`c`、`p (cents, ready)`，分别设置断点、继续执行和查看现场。第一次停下应看到 `(4, [(4, 90, 'backup')])`。 再输入 `c`、`p reasons`，看第二次是哪个字段变成 cost。若遇到线上误派发，核对实际生效的策略版本、目标端点和发出请求前的最后一次检查。 输入 `q` 退出调试。

## 🔴 架构篇 · 给每次尝试单独算账

策略服务定义哪些部署可以看这类数据。工具平台负责适配器和候选选择，基础设施记录每次尝试的耗时与费用。运行时维护剩余预算和任务状态。若已流出半段正文，应先中止旧流，明确新尝试从头生成，避免把两个回复拼成同一段。

假设某部署输入每千 token 收 2 分，输出每千 token 收 6 分。预计输入 1000、限制输出 500，预留费用为 2 × 1 + 6 × 0.5 = 5 分。若上次尝试已确认消耗 2 分，总预算 6 分只剩 4 分，本次不发。实际还要核对缓存计费、舍入方式和失败请求账单。

先在历史任务上只计算选择结果，观察违规次数、无可用路径比例和同一任务累计成本。发现违规时立刻停掉有问题的路由规则，恢复已验证的许可名单。可告知用户等待本机恢复或缩小任务，不自动扩大数据范围。

## 自测、面试与交付

- **L1**　同一个模型的两个部署为什么可能不能互换？
- **L2**　首选已用 30 毫秒，原限时 100 毫秒，备用还来得及吗？
- **L3**　怎样证明低价不能覆盖隐私规则？
- **L4**　为什么费用超了，日志却只显示 offline？
- **L5**　什么时候可以自动换模型？

[本章参考答案](../solutions/routing.md) · [实验源码](../labs/routing.py) · [自动测试](../tests/test_routing.py) · [课程地图](../project/CURRICULUM.md)
