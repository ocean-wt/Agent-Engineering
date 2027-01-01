# 09｜容器与虚拟化，停机后还在的文件，为什么换个实例就没了？

> 预览工具把报告写成了 pages=20。关闭再启动，原稿还在。第二天平台用同一个镜像创建了一个新容器，打开却是 base。保存到底成功了吗？

建议先读 [第 00 章](process.md) 和 [第 01 章](paths.md)。本章用 Python 3.10+ 的字典模拟镜像、可写层和一个挂载点，练习画出数据归属。无需 Docker。程序不会启动容器，也不能提供操作系统隔离。

## 🟢 基础篇 · 从一间共享打印室开始

打印室里有一本只供查阅的样册。每位编辑拿到一张自己的改稿纸，还可以把成稿放进指定档案柜。休息后回到原座位，改稿纸还在。换到新座位，看到的又是样册。唯有再次找到同一只柜子，才能拿回柜子里的文件。

类比到此为止。容器里的文件看起来可能都在一棵目录树里，读写实际落到哪里取决于挂载和存储配置。进程通常也不会知道哪个文件来自哪张“纸”。

| 名词 | 最小含义 | 换一个容器时怎样判断 |
| --- | --- | --- |
| 进程 | 正在运行的程序及其执行状态 | 新进程不会自动继承前一进程的内存 |
| 镜像 Image | 创建环境所需的只读文件层和运行配置 | 同一份固定镜像提供相同起点 |
| 容器 Container | 按配置创建的运行实例，有独立生命周期 | 同镜像可以有多个实例 |
| 可写层 | 当前实例对基础文件的新增或修改 | 新实例通常看不到旧实例的修改 |
| 挂载 Mount | 在某个位置接入另一处存储 | 取决于是否连接同一来源、访问权限和存储寿命 |
| 内核 Kernel | 管理进程、内存、文件和设备的系统核心 | 常规 Linux 容器共享所在 Linux 主机的内核 |

### 为什么容器和虚拟机可以同时出现

CPU 执行程序，程序通过系统调用请内核打开文件。普通进程可以共享目录。Linux 容器通常借助命名空间隔开进程号、挂载等视图，用控制组记录和限制资源。虚拟机则给来宾提供虚拟硬件，来宾运行自己的内核。Windows 上的 Linux 容器可能运行在一台 Linux 虚拟机里，两个容器共享的是那台虚拟机的 Linux 内核。

```text
物理 CPU、内存、磁盘
  └─ 虚拟化环境
      ├─ Linux 来宾内核 A → 容器甲的进程、容器乙的进程
      └─ Linux 来宾内核 B → 另一组进程
```

画图时把物理设备、内核和进程分成三行。问“是否共享内核”时，先沿每个进程向上找到它实际使用的那一个。

## 🔵 原理篇 · 从读取顺序推断文件归属

本课只讨论两个名字，工具 tool 和草稿 draft。没有挂载时，先查自己的可写层，没有改动再看镜像。修改只进入自己的层。若给 draft 接入外部存储，草稿的读写都转到那里。工具仍按原来的规则访问。

| 动作 | 无挂载 | 复用同一份初始为空的外部存储 |
| --- | --- | --- |
| 首次读 draft | 从镜像读 base | 挂载遮住原位置，读到空 |
| 写入 pages=20 | 存到实例自己的层 | 存到外部存储 |
| 停止并启动原实例 | pages=20 | pages=20 |
| 另建一个实例 | base | pages=20 |

这张表假定类似绑定挂载的遮蔽行为，外部存储开始时没有复制镜像内容。Docker 新建的空卷在某些配置下会从容器目录预填数据，不能一概而论。停止实例、移除实例和删除外部存储也是三个不同动作。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/layers.py
python -B -m unittest discover -s tests -p "test_layers.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
initial base
restart pages=20
new base
initial None
restart pages=20
new pages=20
```

先把六行分成上下两组。两次 restart 一样，说明只做重启实验分辨不出存放位置。两次 new 不同，才暴露数据归属。这里的外部字典仅在本次 Python 进程内存活。

### 跟着行号读完整程序

对照 [实验文件](../labs/layers.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–4 行 · 建立一份共用的起点

```python source
from types import MappingProxyType


IMAGE = MappingProxyType({"draft": "base", "tool": "v1"})
```

- **1 行**　MappingProxyType 提供字典的只读视图。
- **4 行**　把两个字符串作为初始内容。通过 IMAGE 直接写入会报错，读者可以在测试中核对。

#### 第 7–17 行 · 把创建和启动分开

```python source
class Instance:
    def __init__(self, volume=None):
        self.upper = {}
        self.volume = volume
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False
```

- **7–9 行**　每次创建实例都分配一个新的 upper 字典，不与别的实例共用。
- **10–11 行**　volume 保存调用者传入的同一个对象，默认没有挂载。新实例尚未运行。
- **13–17 行**　start 和 stop 只改变运行标志。停止没有清空 upper。

#### 第 19–24 行 · 读取时先看有没有挂载

```python source
    def read(self, key):
        if not self.running:
            raise RuntimeError("stopped")
        if key == "draft" and self.volume is not None:
            return self.volume.get(key)
        return self.upper.get(key, IMAGE.get(key))
```

- **19–21 行**　本练习只允许正在运行的实例通过内部接口读文件。
- **22–23 行**　空字典同样表示挂载存在，所以明确与 None 比较。空存储中的 draft 得到 None。
- **24 行**　没被挂载覆盖的名字优先取 upper 的值，否则采用镜像里的值。这里表达的是结果优先级。

#### 第 26–32 行 · 写入位置决定以后谁能看到

```python source
    def write(self, key, text):
        if not self.running:
            raise RuntimeError("stopped")
        if key == "draft" and self.volume is not None:
            self.volume[key] = text
        else:
            self.upper[key] = text
```

- **26–28 行**　停止时拒绝写入。
- **29–30 行**　仅当目标是 draft 且存在挂载时，共用的字典才被更新。
- **31–32 行**　其他修改留在当前实例。两条写入路径都不修改 IMAGE。

#### 第 35–46 行 · 原实例与新实例做对照

```python source
if __name__ == "__main__":
    for mount in (None, {}):
        first = Instance(mount)
        first.start()
        print("initial", first.read("draft"))
        first.write("draft", "pages=20")
        first.stop()
        first.start()
        print("restart", first.read("draft"))
        second = Instance(mount)
        second.start()
        print("new", second.read("draft"))
```

- **35–39 行**　依次传入 None 和空字典，创建第一个实例并读初始值。
- **40–43 行**　写入后，停止和启动的是同一个对象。读回刚才的草稿。
- **44–46 行**　另建第二个对象，只沿用挂载参数。观察旧的私有修改能否被找到。

### 项目练习 · 同一个挂载，为什么工具版本没变

在仓库根目录保存为 `compare_layers.py`，运行 `python -B compare_layers.py`。先猜第二个人看到的工具版本。

```python
from labs.layers import Instance

cabinet = {}
a, b = Instance(cabinet), Instance(cabinet)
a.start()
b.start()
a.write("draft", "pages=25")
a.write("tool", "v2")
print(a.read("draft"), a.read("tool"))
print(b.read("draft"), b.read("tool"))
assert b.read("draft") == "pages=25"
assert b.read("tool") == "v1"
```

两人都能看到 25 页，但只有 a 看见 v2。把 b 的参数改成新的空字典，第一条断言就会失败。两个字典内容起初都为空，也可以是两处不同存储。用 `a.volume is b.volume` 直接检查是否是同一个对象。

## 🟠 进阶篇 · 对照 Docker 的实例生命周期

打开 [Docker Python SDK 第 876–897 行](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L876-L897)。run 先尝试 create，找不到镜像时会尝试拉取再创建。接着调用 start。后台模式会先返回容器对象，前台路径还要处理日志与等待退出。这里若重新调用 run，走的又是创建路径。只凭镜像名相同无法证明恢复了旧实例。

运行 `python -B -m pdb labs/layers.py`，输入 `b 46`、`c`、`p (first.upper, second.upper, mount)`。第一次可看到草稿留在第一个实例里。再输入 `c` 和同一条打印命令，第二次两个私有层都为空，草稿在 mount。输入 `q` 退出。

排查真实任务时先查实例标识是否变化，再核对固定镜像版本、目标路径、挂载来源与访问模式，最后查看应用写入是否完成。挂载后文件不可见有可能只是原位置被遮住，先只读核对记录，避免擅自清空目录。

## 🔴 架构篇 · 给个人助手设计文件边界

把运行工具与依赖放进可复现的镜像。每次任务分配独立临时区，输入资料尽量只读，正式成果交给有明确保存期限和归属的存储。临时缓存允许随实例回收，已向用户承诺保存的文件要有稳定引用与回执。谁可以访问哪个存储，还要看 [第 50 章](access.md) 的权限表。

假设同一台机器复用 300 MiB 只读层，10 个实例各新增 15 MiB 私有内容。忽略元数据和压缩，约需 300 + 10 × 15 = 450 MiB。若每个实例再保留 50 MiB 产物，总量升至 950 MiB。跨主机时镜像缓存不一定共享，修改大文件也可能带来额外复制。

需要独立来宾内核时，继续评估 [第 51 章](boot.md) 的虚拟机方案。上线新镜像前验证旧产物仍可读。回退镜像并不会自动回退挂载中的数据，格式迁移需要自己的兼容方案。

## 自测、面试与交付

- **L1**　镜像、实例和运行中的进程有什么区别？
- **L2**　两个容器在同一台 Linux 虚拟机中运行，它们共享哪一个内核？
- **L3**　让两个实例分别接入独立空存储，验证写入互不可见。
- **L4**　为何重启测试成功，重建后仍可能丢失工作结果？
- **L5**　工具、原始资料、临时文件和正式成品各应放在哪里？

[本章参考答案](../solutions/layers.md) · [实验源码](../labs/layers.py) · [自动测试](../tests/test_layers.py) · [课程地图](../project/CURRICULUM.md)
