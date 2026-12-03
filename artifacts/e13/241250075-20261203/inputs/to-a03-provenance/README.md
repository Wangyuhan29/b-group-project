# B03 → A03 E13 互测输入
三个项目均来自教师发放的课程适配副本。每个目录附 Git bundle、完整 base 与 target SHA、请求 JSON、候选 Dockerfile 和上游说明。SHA256SUMS 用于校验附件。
将各 bundle 克隆到请求中 repo 对应的位置，并把 candidate 指向同目录的候选 Dockerfile。A03 按自身服务入口选择全量加增量模式，保留请求里的提交和预期值。
三个项目均使用 main.c 与 helper.c、显式 Make 规则、make 构建，验证输出为 1，Docker 构建时限 600 秒。建议在课程 Linux amd64 环境串行执行，构建需要访问候选镜像和系统包镜像，项目运行不依赖网络。
C1 相对 C0 引入 extra.h（jsmn 与 tiny-AES-c 在 helper.c，inih 在 main.c），Make 规则保留对该头文件的遗漏，供增量检测验证。各项目的上游版本见各自 UPSTREAM.md。
