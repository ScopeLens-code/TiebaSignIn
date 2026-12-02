<div align="center"> 
<h1 align="center">贴吧签到助手</h1>
<img src="https://img.shields.io/github/issues/LuoSue/TiebaSignIn-1?color=green">
<img src="https://img.shields.io/github/stars/LuoSue/TiebaSignIn-1?color=yellow">
<img src="https://img.shields.io/github/forks/LuoSue/TiebaSignIn-1?color=orange">
<img src="https://img.shields.io/github/license/LuoSue/TiebaSignIn-1?color=ff69b4">
<img src="https://img.shields.io/github/languages/code-size/LuoSue/TiebaSignIn-1?color=blueviolet">
</div>

# 简介

用的是手机端的接口，签到经验更多，用户只需要填写`BDUSS`即可，使用Github Actions自动签到。

# 功能

+ 贴吧自动签到
+ 签到结果通过企业微信群机器人推送到企业微信群

# 使用方法

## 1.fork本项目
### 必须检查的仓库设置

1. 确保 `Settings -> Actions -> General` 中 Actions 处于启用状态。`tieba.yml` 已声明 `permissions: contents: write`，回写签到状态时用自带的 `GITHUB_TOKEN` 推送，通常无需额外授予仓库 `Read and write permissions`（若状态提交仍报权限错误，再把它设为 `Read and write permissions`）。

2. 确保仓库没有被 Archived（Settings -> General -> Danger Zone: Archive repository）。

## 2.获取BDUSS

在网页中登录上贴吧，然后按下`F12`打开调试模式，在`cookie`中找到`BDUSS`，并复制其`Value`值。

![](./assets/获取BDUSS.gif)

## 3.将BDUSS添加到仓库的Secrets中

Name | Value
-|-
BDUSS | xxxxxxxxxxx

将上一步骤获取到的`BDUSS`粘贴到`Secrets`中

![](./assets/添加BDUSS.gif)

## 4.将WECHAT_WEBHOOK_KEY添加到仓库的Secrets中

Name | Value
-|-
WECHAT_WEBHOOK_KEY | 企业微信群机器人 Webhook 地址里 key= 后面那一段

在你 fork 的仓库 Settings → Secrets and variables → Actions → New repository secret 加一条

## 5.开启actions

默认`actions`是处于禁止的状态，需要手动开启。

![](./assets/开启actions.gif)

## 6.第一次运行actions

+ 自己提交一次`push`。

将`run.txt`中的`flag`由`0`改为`1`

```patch
- flag: 0
+ flag: 1
```

![](./assets/运行结果.gif)

## 7.准点触发（可选，但强烈建议）

GitHub 自带的 `schedule` 只是"尽量按时"：高峰期经常迟到几小时到十几小时（社区实测普遍 4~14 小时），甚至整天不跑，改 cron 的表达式没有任何用。签到本身不挑时间，但如果希望**每天固定 06:30** 出结果，需要一个外部定时器来触发本工作流。

### 7.1 创建 GitHub Token

`Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens` 新建一个：

- Repository access：Only select repositories，只勾选本仓库
- Permissions：只把 `Actions` 设为 **Read and write**，其余全部留空
- Expiration：90 天（到期需要换新的）

这个 token 只放在定时器的请求头里，不要写进仓库、也不要存成仓库 Secret。

### 7.2 在 cron-job.org 建任务

| 项 | 值 |
|---|---|
| URL | `https://api.github.com/repos/<你的用户名>/TiebaSignIn/actions/workflows/tieba.yml/dispatches` |
| 执行时间 | 时区选 `Asia/Shanghai`，每天 `06:30` |
| 请求方法 | `POST` |
| Headers | `Authorization: Bearer <你的 token>`、`Accept: application/vnd.github+json`、`X-GitHub-Api-Version: 2022-11-28`、`Content-Type: application/json` |
| Request body | `{"ref":"master"}` |

返回 `204` 表示已受理（只代表任务已排队，签到结果仍看 Actions 日志）。记得在 cron-job.org 里开启**执行失败通知**，这是 token 过期后唯一的提醒，否则你会以为它还准点。

### 7.3 为什么不会重复签到/重复推送

`state/last_run.json` 记录当天是否已签到成功。外部触发和 GitHub 兜底 cron 谁先跑谁算数，后到的那次会在日志里输出"跳过本次签到"然后直接结束（不签到、不推送）。同一天最多尝试 2 次，避免失败时反复推送。

需要强制重跑：Actions 页面手动 `Run workflow`，勾选 `force`；本地调试用 `python run.py --force`（或 `--no-state` 完全不做去重）。

> `state/last_run.json` 每次更新都会产生一次提交，属正常现象——它同时也是仓库保持活跃（定时任务不会因 60 天无提交被停用）的方式，所以不再需要额外的保活动作。

## 成功了

默认每天 06:30（北京时间）自动签到：准点由 cron-job.org 触发，GitHub 自己的 cron 作为兜底（即使迟到也不会重复签到）。如果配置了 WECHAT_WEBHOOK_KEY，签到结果会推送到对应的企业微信群。

## 2026-9-11

+ 增加了推送签到结果到企业微信群机器人功能

## 2026-5-30

+ 代码重构

+ 修改 API 以及签到策略

## 2020-11-01

+ 代码重构

+ 修改签到策略

大大提高一次运行，贴吧签到的成功率，基本很少的贴吧会签到失败。

+ 去除多用户的支持

+ 增加支持server酱推送，可以推送至微信

## 2020-10-19

~~增加支持多账户签到，每个账号的`BDUSS`使用`&&`分割，具体格式如下。~~
