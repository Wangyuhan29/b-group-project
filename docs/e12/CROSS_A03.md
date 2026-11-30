# E12 A03/B03 跨机联调

2026-11-30 17:40:36—17:40:48（北京时间），A03 云服务器经 SSH 隧道访问 B03 回环 API。固定样例耗时 6.35 秒，Minicalc C0→C1 耗时 4.30 秒。两次均成功。同键同输入返回原任务，修改目标提交返回 HTTP 409。下载字节、响应头及清单的补丁 SHA-256 三方一致。

| Job | Trace | 输入提交 | 补丁 SHA-256 |
|---|---|---|---|
| `job-076962dea82f41178cb56a85e8ad0e4f` | `trace-0f5d540c64f94d4ea5b00a06175c8915` | `023a72d13f7bb439ff7248759090de98c6abdebd` → `b9695bca9ea9a43d59c6b5a3b8552cbc31290272` | `88074f66c291dcad1344c48f6a2b9ddd42d235d9d0415c85fb33310c5b7cb2af` |
| `job-928bc481c85f41cabb2daa391f6a4f15` | `trace-af4270c440cf44c6ace867389179c2e5` | `e3a1eda0965e545d96467d275bccaf78c890fcac` → `f863c2deff1bd95e56f1578b872ae6aa26e3bfc8` | `2255dd7b1932ad08eca79164beef3db8789a9b253c42690ef4f817d51facd1fc` |

[B03 服务端证据](../../artifacts/e12/cross-a03-20261130/)保存请求、状态、阶段结果、补丁、HTTP 日志片段及校验清单。其中结果清单也索引仍保存在服务器的其他产物。A03 客户端原始证据位于 `/root/jointwork/20261130-094036.OniYp0/`。

## A03 复核确认

A03 组长已确认两次任务的 job、trace、最终状态、耗时及补丁 SHA-256 与上表一致。两次补丁的下载字节、响应头和产物清单三方一致。同键重放返回原任务，同键修改目标提交返回 HTTP 409。

A03 服务器证据位于 `/root/jointwork/20261130-094036.OniYp0/`，归档包为 `E12-B03joint-20261130.tar.gz`。A03 回传的归档包 SHA-256 前缀为 `896d6ddb`。A03 的确认随主分支提交 `707699ee81376154c374e3c3778c6c54cf517c9f` 归档。[A03 跨组联调记录](https://github.com/tang-yixin/devops_lab_a03/blob/707699ee81376154c374e3c3778c6c54cf517c9f/docs/e10-e12/跨组联调记录.md)
