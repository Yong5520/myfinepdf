# 本地PDF OCR解析管道

基于FinePDFs管道架构的本地PDF OCR解析工具，支持批量处理本地PDF文件。

## 特性

- **保持FinePDFs流程**：遵循原有的文档解析流程结构
- **本地文件支持**：直接读取本地PDF文件，无需网络获取
- **OCR识别**：集成Reducto/RolmOCR模型进行文本提取
- **后处理**：包括语言识别、令牌计数、文本规范化等
- **多种输出格式**：支持JSONL和纯文本格式
- **GPU支持**：可选GPU加速（需要vllm）

## 快速开始

### 1. 环境设置

```bash
# 运行设置脚本
python setup_local_ocr.py
```

设置脚本会自动：
- 检查并安装必要的依赖
- 创建目录结构
- 生成配置文件和示例

### 2. 准备PDF文件

将需要处理的PDF文件放入 `./input_pdfs` 目录。

### 3. 运行OCR解析

```bash
# 基本用法（使用CPU）
python local_pdf_ocr_pipeline.py

# 使用GPU加速
python local_pdf_ocr_pipeline.py --gpus 1

# 指定输入目录
python local_pdf_ocr_pipeline.py --input-dir "/path/to/pdfs"

# 输出纯文本格式
python local_pdf_ocr_pipeline.py --output-format txt
```

## 目录结构

```
.
├── input_pdfs/          # 输入PDF文件目录
├── output/              # 输出目录
│   ├── ocr_extracted/   # OCR提取结果
│   ├── postprocessed/   # 后处理结果
│   ├── failed_pages/    # 失败页面
│   ├── empty_pages/     # 空白页面
│   └── text_files/      # 文本格式输出
├── local_pdf_ocr_pipeline.py  # 主脚本
├── setup_local_ocr.py         # 环境设置脚本
└── README_LOCAL_OCR.md        # 本文档
```

## 处理流程

脚本遵循以下处理流程：

1. **文件读取**：读取本地PDF文件，转换为Document对象
2. **OCR提取**：使用Reducto/RolmOCR模型提取文本
3. **后处理**：
   - 添加元数据
   - 移除失败文档
   - 合并失败页面
   - 移除模板文本
   - 文本规范化
   - 语言识别
   - 令牌计数
4. **结果导出**：导出为JSONL或纯文本格式

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--input-dir` | PDF文件输入目录 | `./input_pdfs` |
| `--gpus` | 使用的GPU数量（0=CPU） | `0` |
| `--output-format` | 输出格式（jsonl/txt） | `jsonl` |
| `--skip-ocr` | 跳过OCR步骤 | `False` |
| `--skip-postprocess` | 跳过后处理步骤 | `False` |

## 输出格式

### JSONL格式
每个文档保存为一行JSON，包含：
- `id`: 文档ID
- `text`: 提取的文本内容
- `metadata`: 元数据（语言、令牌数、文件信息等）

### 纯文本格式
每个文档保存为单独的 `.txt` 文件。

## 依赖要求

- Python 3.8+
- datatrove
- PyMuPDF (fitz)
- transformers
- torch
- accelerate
- vllm (可选，用于GPU加速)

## 注意事项

1. **模型下载**：首次运行时会自动下载OCR模型（约几GB）
2. **内存要求**：OCR模型需要较大内存，建议至少16GB RAM
3. **GPU加速**：如需GPU加速，需要安装vllm并指定`--gpus`参数
4. **处理时间**：处理时间取决于PDF页数和硬件性能

## 故障排除

### 常见问题

1. **内存不足**
   - 减少并发任务数：修改脚本中的 `MAX_CONCURRENT_TASKS`
   - 使用GPU加速：添加 `--gpus 1` 参数

2. **模型下载失败**
   - 检查网络连接
   - 手动下载模型到本地目录

3. **PDF读取失败**
   - 确保PDF文件未损坏
   - 尝试使用其他PDF阅读器验证文件

### 获取帮助

```bash
# 查看帮助信息
python local_pdf_ocr_pipeline.py --help
```

## 基于FinePDFs的改进

本脚本基于FinePDFs管道，主要改进包括：

1. **本地文件支持**：移除网络获取逻辑，支持本地文件
2. **简化配置**：移除分布式处理相关配置
3. **易于使用**：提供设置脚本和详细文档
4. **灵活输出**：支持多种输出格式

## 许可证

基于FinePDFs项目，遵循相同的许可证。