# SoftCup 简历上传修复记录

## 问题
用户上传中文文件名的 .docx 文件（如"我的简历.docx"）时，报错"不支持的文件类型"。

## 原因
`file_handler.py` 中 `save_file()` 先调用 `secure_filename()` 处理文件名，再检查扩展名。`secure_filename()` 只保留 ASCII 字符，会移除中文字符，导致：
- "我的简历.docx" 可能变成 "docx"（无点号）
- `allowed_file()` 检查 `'.' in filename` 失败
- 抛出"不支持的文件类型"错误

## 修复
修改 `app/utils/file_handler.py` 的 `save_file()` 方法：
1. 先用原始文件名 `file.filename` 检查扩展名
2. 再用 `secure_filename()` 生成安全文件名用于保存
3. 若安全文件名为空或无扩展名，用 UUID + 原扩展名兜底

## 相关文件
- `app/utils/file_handler.py` — 已修改
- `app/routes/resume.py` — 调用方，无需修改
- `app/routes/paper.py` — 同样受益于 file_handler 修复

## 其他已修复问题
- CSRF token 缺失：所有 POST 表单已添加 `{{ csrf_token() }}`
- 数据库连接：安装 cryptography，配置 .env 自动加载
