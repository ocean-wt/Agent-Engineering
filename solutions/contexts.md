# 第 48 章参考答案

## L1 · 解释

同一个上下文里，同源页面可读取同一份 localStorage。窗口数量不决定存储边界。

## L2 · 推导

显式创建的 A 和 B 仍各有一个上下文，共两个。A 还留着第二页。

## L3 · 动手

在原有两个对照之外另建工作区，读取相同源和相同键。先确认 A 能成功读回写入值。见下方程序。

## L4 · 排错

缺少成功对照。查页面标题、地址、写入执行结果和键名，再确认页面归属。清理提前发生也会导致测试读不到值。

## L5 · 设计

标记回收中，阻止新任务分配。查服务侧状态和租期，清理未确认时退出复用池。记录最终处置结果，恢复业务前核对授权。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_contexts.py`，执行 `python -B check_contexts.py`。先按正文准备浏览器依赖。

```python exercise
from playwright.sync_api import sync_playwright
from labs.contexts import workspace, open_page

with sync_playwright() as api:
    browser = api.chromium.launch(channel="msedge")
    try:
        with workspace(browser) as a, workspace(browser) as b, workspace(browser) as c:
            open_page(a).evaluate("localStorage.setItem('draft', 'A')")
            values = [open_page(ctx).evaluate("localStorage.getItem('draft')")
                      for ctx in (a, b, c)]
            assert values == ["A", None, None]
        assert not browser.contexts
        print(values)
    finally:
        browser.close()
```

预期是 ['A', None, None]。把最后一个 c 改为 a，最后一项会变成 A，断言应当失败。改回 c 后复测。

[返回题目](../docs/contexts.md)
