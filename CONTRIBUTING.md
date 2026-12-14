# Contributing to Memory Core adapters · 参与适配器社区

[Source index](adapters/README.md) · [七端源码](adapters/README.zh-CN.md) · [Developer guide](developer/README.md) · [开发指南](developer/README.zh-CN.md)

### Report a client update that broke something

1. Search existing issues. Include the client version, OS, adapter revision and the last version that worked if known.
2. Reproduce with invented names, an empty test role and a short example. Say what you expected and what happened.
3. Share the minimum redacted error. Remove private paths, account identifiers, screenshots of conversations, access tokens, license keys, cookies and profile files. For sensitive reports use [private support](mailto:memcore.support@gmail.com).

### Propose a change

- Fix a host by changing the smallest relevant part of `adapters/<host>/`. Preserve unrelated registrations and user choices. New clients go under `adapters/community/<client>/` with an identifiable maintainer and a short guide.
- Include a failing example or regression test. From the root run `python -IB developer/tests/check.py`. Node.js 20+ exercises the DSH case. Use synthetic input. Never give CI personal credentials.
- For a new integration document which data leaves the device, storage locations, permissions, setup, rollback and host versions. Label mock checks, tests on a real host and untested features separately. A mock-only submission is welcome.
- Contributions to the Apache-licensed directories are made under Apache-2.0 unless explicitly agreed otherwise. Submit only work you can share. Preserve attribution, identify modifications and document any external source, version and license. Keep product binaries, copied vendor applications and private prompts out of the patch.

Community maintainers look after their integrations. A merged patch does not automatically enter the installer. Inclusion in a customer release has a separate compatibility check.

### 中文

**报错**　先搜索已有 Issue，写明操作系统、宿主版本、适配器版本、最后可用版本和最小复现。使用虚构人物和空测试角色。只附脱敏错误摘要。私密问题请发[支持邮箱](mailto:memcore.support@gmail.com)。

**提交兼容性修复**　在 `adapters/<host>/` 改动受影响的文件，保留其他工具的注册和用户设置。补一个可复现原问题的用例，在根目录运行 `python -IB developer/tests/check.py`。请区分模拟结果、真实客户端结果和未验证项。

**贡献新客户端**　放到 `adapters/community/<client>/`。说明维护者、兼容版本、权限、数据去向、安装和移除方式。可以只提交模拟测试结果。社区维护者负责自己的接入，合入仓库和纳入官方安装包分开处理。

**授权与隐私**　按对应目录的 Apache-2.0 条款贡献自己有权分享的内容。引用外部项目时写明来源、版本、许可和改动，保留应有署名。请勿提交个人聊天、密钥、许可码、用户目录、运行日志、浏览器配置、商业核心文件或厂商应用副本。
