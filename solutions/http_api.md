# 第 06 章参考答案

## L1 · 解释

IP 参与定位网络端点，端口在该地址上区分服务入口，HTTP 路径供应用识别资源或操作。

## L2 · 推导

按同一起点计算，客户端先超时，服务端此前已登记。超时不能撤回登记。

## L3 · 动手

检查 after 的二元组是否等于 closed 和 1，同时保留 before 作为反例。

## L4 · 排错

缺少原业务编号的权威结果与重试防重保证。没有回执时，重新创建可能造成重复效果。

## L5 · 设计

持久化任务编号、进度序号和最终回执。重连按最后确认序号补事件，并独立查业务状态。限制无效重连次数，无法确认时交给用户。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_http_api.py`，执行 `python -B check_http_api.py`。

```python exercise
from labs.http_api import experiment

assert experiment("normal") == (201, 1)
assert experiment("before") == ("closed", 0)
assert experiment("after") == ("closed", 1)
assert experiment("delay") == ("timeout", 1)
print("four paths")
```

应输出 four paths。右侧计数来自本地测试观察者，不能把内存列表当作跨进程的查账服务。

[返回题目](../docs/http_api.md)
