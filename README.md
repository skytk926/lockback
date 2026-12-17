# Lockback（日语学习阅读）

把每日收集的日语单词、句子和语法整理成短篇阅读材料。

## 工作流程
1. 在网页表单填写当天问过的日语内容。
2. 内容保存到 `inbox/YYYY-MM-DD.json`。
3. GitHub Actions 每天日本时间 03:00 读取前一天记录。
4. 使用 OpenAI API 生成日语短文、假名辅助、中文翻译、重点词汇和语法。
5. 保存到 `articles/YYYY-MM-DD.md` 并更新文章目录。

## 首次设置

### 启用 GitHub Pages
仓库 Settings → Pages → Build and deployment：
- Source: Deploy from a branch
- Branch: main
- Folder: / (root)

网站地址： https://skytk926.github.io/lockback/

### 添加 OpenAI API Key
Settings → Secrets and variables → Actions → New repository secret：
- Name: `OPENAI_API_KEY`
- Value: 你的 OpenAI API Key

API 调用可能产生单独费用，ChatGPT 订阅不包含 API 额度。

### 网页收集权限
GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens：
- Repository access: Only select repositories → lockback
- Repository permissions → Contents: Read and write
- 其他权限保持 No access

将 Token 输入网页表单。Token 只保存在当前标签页 sessionStorage，不会写入仓库。不要在公共设备使用。

## 定时任务
GitHub Actions cron 使用 UTC。`0 18 * * *` 对应日本时间每天凌晨 03:00（UTC+9）。也支持手动运行。

没有前一天的收集记录时，任务会跳过，不生成空文章。GitHub Actions 定时启动可能有延迟，并非秒级准时。
