# 重新加购算重试还是改量，旧确认还能用吗？

用同一件商品演练重复请求、同键异参、旧确认失效和一次性交接。工具调用记录与购物车业务版本各自保留。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/cart-confirm/)

相关笔记　[电商 Agent 的加购与结算确认](https://agent.wwkq.top/kb/topics/cart-confirm/)

## 复现

会看字典和分支即可。先标出购物车版本、商品数量与本次操作的编号。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python cart.py
python -m unittest discover -v
```

## 从代码里找证据

### 业务键与请求一起核查

[`cart.py · change`](cart.py)　重复的同一意图返回原始快照。键相同、动作或数量改变则报告冲突。绝对改量和追加数量分开处理。

### 让用户确认具体版本

[`cart.py · prepare`](cart.py)　固定数量、金额和版本，由程序建立待确认状态。数量改回原值时旧版本仍然无效。

### 在交接前再读一次

[`cart.py · confirm`](cart.py)　检查是否收到明确确认、编号是否有效、购物车版本是否变化。只把核验通过的快照放进交接列表。

### 核对回执和当前值

[`test_cart.py · test_repeat_after_change`](test_cart.py)　回放第一笔业务的旧快照不能把当前数量改回去。另查当前状态，避免把历史响应当成最新事实。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_cart.py`](test_cart.py)。

```text
('updated', Snapshot(version=1, quantity=1, cents=12000))
('replayed', Snapshot(version=1, quantity=1, cents=12000))
key_conflict
confirmation_stale
handoff_ready invalid_confirmation 1
```

## 关键测试

**重放旧加购回执会让购物车从两件退回一件吗？**

先加一件，再把总量设成两件。重放返回一件的原始回执，当前总量仍为两件。用原键换动作或数量都应报告 key_conflict。

[查看断言 · `Shopping.test_repeat_after_change`](test_cart.py#L28)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_cart.Shopping.test_repeat_after_change
```

## 换一个条件

重复提交相同业务键，再改数量但沿用旧键。用更新前签发的确认尝试结算，观察交接记录有没有增加。

## 验证边界

这里固定一种商品，单价 12000 分。单文件练习另有帐篷筛选和库存上限。两份示例交接后都会关闭购物车，新写入被拒绝，原请求可以回读旧快照。未执行扣库存、下单和支付。
