# 从 Fork 到第一次查电量

准备好 GitHub 账号和学校的电量查询链接即可。微信提醒可以稍后再开。

> [!IMPORTANT]
> 公开仓库的电量、更新时间和历史记录人人可见。不要把宿舍查询链接或微信 Token 发到评论区、截图、代码或普通变量里。想保密可用文末的私有部署方式。

## 1. 复制项目

打开 [项目首页](https://github.com/ToastYC/ecust-electricity-statistics)，点击右上角 **Fork → Create a new fork**。Owner 选自己的账号，保留默认分支 `main`，点击 **Create fork**。

确认左上角变成 **你的用户名 / ecust-electricity-statistics**。下面所有操作都在你自己的仓库完成。

## 2. 获取查询链接

在微信里打开 **华理信息办 → 微门户 → 电费充值**，选择校区、楼栋和寝室。看到剩余电量后，点右上角 **··· → 复制链接**。

链接应以 `https://yktyd.ecust.edu.cn/` 开头。复制完整链接，保留问号后面的内容。

## 3. 填写配置

打开仓库顶部 **Settings**，在左侧展开 **Secrets and variables**，点击其下的 **Actions**。这里有两个标签页。

![GitHub 设置示意图，查询链接填在 Secrets，公开开关填在 Variables](setup.svg)

| 标签页 | 点击按钮 | Name 填写 | Value 或 Secret 填写 |
| --- | --- | --- | --- |
| Secrets | New repository secret | `URL` | 刚刚复制的完整链接 |
| Variables | New repository variable | `PUBLIC_DASHBOARD` | `true` |

每填完一项，点击 **Add secret** 或 **Add variable** 保存。名称照抄，值不用加引号。保存后只看到 Secret 名称是正常的。公开开关表示你同意展示读数，私有仓库跳过第二项。

## 4. 运行一次

1. 点击仓库**顶部**的 **Actions**。如果出现启用提示，点击 **I understand my workflows, go ahead and enable them**。
2. 左侧选择 **AutoRecord**。若有 **Enable workflow**，先点击启用。
3. 点击右侧 **Run workflow**，选择 `main`，**不勾选**「仅测试微信通知」，再点绿色 **Run workflow**。
4. 等到出现绿色 ✓，回到 **Code** 刷新首页，核对电量和更新时间。第一次只有一个点，连续两天才会出现用电柱。

此后每天自动采集，实际运行时间可能延迟。同一天多次查询仅保留最后一次读数。

## 微信提醒

在 [PushPlus](https://www.pushplus.plus/) 绑定微信，复制个人 Token。回到第 3 步的 **Secrets**，新增 `PUSH_PLUS_TOKEN`，值填自己的 Token。Fork 不会复制别人的密钥。

重复第 4 步，这次**勾选**「仅测试微信通知」。收到测试消息即配置完成，测试不会查询电量。留空则不推送。

- 余额低于 50 度，每次成功查询都会提醒。
- 余额比上次增加至少 5 度，提醒疑似充值。
- 连续查询失败两次，提醒检查链接。提醒内容会发送至 PushPlus。

## 常见问题

| 现象 | 优先检查 |
| --- | --- |
| 找不到 Settings | 确认仓库左上角是自己的用户名。窄屏时展开顶部菜单。 |
| 任务灰色、显示 Skipped | 确认选择了 main，公开开关在 Variables 中，值是 true。 |
| Query failed | 重新打开能看到剩余度数的页面，复制新链接并更新 URL。 |
| git push 失败 | 检查分支保护规则，以及 Settings → Actions → General 下的写入权限。 |
| 没有收到微信 | 检查 PushPlus 微信绑定和 Token，单独运行一次通知测试。 |
| 有折线点却没有柱子 | 缺少前一天读数或余额回升时显示「—」。零用电显示 0.0。 |

**私有部署**　新建空的 Private 仓库，使用 main 分支，复制本项目的 `power.py`、`.github/workflows/main.yml`、`DEPLOY.md`、`setup.svg` 和 README.md 的看板前导说明（保留 dashboard 注释）。保留署名和适用的许可文件。无需复制历史数据，从第 2 步开始。

[返回看板](README.md)
