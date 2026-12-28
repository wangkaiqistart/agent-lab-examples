# 登录会话的规则、实现和权限

在这个目录用 Python 3.12 运行以下命令。只使用标准库，数据都是为练习构造的。

```sh
python review.py
python -m unittest discover -s corpus/tests -v
python -m unittest -v test_review
```

第一条命令检查样本中批准的规则、程序当前的时长，以及受影响的页面。两组测试分别检查登录时间边界和知识页的依赖、权限。若只跑了 review.py，不能据此说登录测试已通过。

八步实践从 `corpus/` 开始。让编程助手读取上层 `steps.txt`，把产物写到新目录 `llm-wiki-demo/`，原始样本只读。`update/` 是后续变更，第一步不要合并进去。需要重新演练时另选输出目录。无需下载外部资料。

程序只演示如何检查来源和传播失效。身份使用本地集合，令牌只是内存记录，没有登录服务、真实签名、外部检索或模型调用。
