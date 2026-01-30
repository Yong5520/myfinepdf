# 本地文件OCR解析管道使用说明

## 概述

`local_pdf_ocr_pipeline.py` 是一个功能强大的本地文件OCR解析管道，基于FinePDFs架构开发，支持多种输入格式和灵活的配置选项。

## 主要特性

- ✅ **多格式支持**：PDF、JPG、PNG、BMP、GIF、TIFF、JSONL
- ✅ **灵活的OCR模式**：内部InferenceRunner模式 + 外部API模式
- ✅ **多种后端支持**：vLLM、OpenAI、HuggingFace
- ✅ **Prompt系统**：可配置的OCR提示词
- ✅ **JSONL处理**：支持JSONL文件的OCR处理和图像提取
- ✅ **完整流程**：OCR提取 → 后处理 → 结果导出
- ✅ **批量处理**：支持批量处理多个文件
- ✅ **可配置性**：丰富的命令行参数

## 系统要求

### Python环境
- Python 3.8+
- 依赖包见 `requirements.txt`

### 推荐硬件
- **CPU模式**：至少8GB RAM
- **GPU模式**：NVIDIA GPU（推荐8GB+显存）
- **外部API模式**：网络连接到OCR服务

## 安装

### 1. 克隆项目
```bash
git clone <repository_url>
cd finepdf
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 下载模型（如需使用内部模式）
```bash
# 下载OCR分类模型
python download_models.py

# 或手动下载到 models/ 目录
```

## 目录结构

```
finepdf/
├── local_pdf_ocr_pipeline.py    # 主脚本
├── input_pdfs/                   # PDF/图片输入目录
├── input_jsonl/                  # JSONL输入目录
├── output/                       # 输出目录
│   ├── ocr_extracted/           # OCR提取结果
│   ├── postprocessed/           # 后处理结果
│   ├── failed_pages/            # 失败页面
│   └── empty_pages/             # 空白页面
├── models/                       # 模型文件目录
├── config/                       # 配置文件目录
└── pipeline_utils/              # 管道工具模块
```

## 使用模式

### 模式1：PDF/图片文件处理模式

这是默认模式，处理本地PDF和图片文件。

#### 基础用法

```bash
# 使用默认配置处理PDF和图片
python local_pdf_ocr_pipeline.py

# 指定输入目录
python local_pdf_ocr_pipeline.py --input-dir /path/to/your/files
```

#### 使用外部API模式

```bash
# 使用vLLM后端
python local_pdf_ocr_pipeline.py \
  --use-external-api \
  --model-type vllm \
  --api-endpoint http://localhost:8000/v1 \
  --model-name reducto/RolmOCR

# 使用OpenAI后端
python local_pdf_ocr_pipeline.py \
  --use-external-api \
  --model-type openai \
  --api-endpoint https://api.openai.com/v1 \
  --api-key your-api-key \
  --model-name gpt-4-vision-preview
```

#### 使用自定义Prompt

```bash
python local_pdf_ocr_pipeline.py \
  --use-external-api \
  --api-endpoint http://localhost:8000/v1 \
  --prompt-name prompt_ocr_detailed \
  --prompt-file /path/to/prompts.txt
```

#### 跳过某些步骤

```bash
# 只运行OCR，跳过后处理
python local_pdf_ocr_pipeline.py --skip-postprocess

# 跳过OCR（已有OCR结果），只运行后处理
python local_pdf_ocr_pipeline.py --skip-ocr

# 导出为纯文本格式
python local_pdf_ocr_pipeline.py --output-format txt
```

### 模式2：JSONL文件处理模式

处理包含图像数据的JSONL文件，常用于批量图像OCR任务。

#### 基础用法

```bash
# 处理JSONL文件
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-input-dir ./input_jsonl \
  --jsonl-output-dir ./output_jsonl
```

#### 使用外部API处理JSONL

```bash
# 使用本地vLLM服务
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-input-dir ./input_jsonl \
  --jsonl-output-dir ./output_jsonl \
  --use-external-api \
  --api-endpoint http://localhost:8000/v1 \
  --model-name reducto/RolmOCR \
  --jsonl-batch-size 10
```

#### 保存提取的图像

```bash
# 保存图像到指定目录
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-input-dir ./input_jsonl \
  --jsonl-output-dir ./output_jsonl \
  --save-images \
  --image-output-dir ./output_jsonl/images
```

#### 不保存图像（仅OCR）

```bash
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-input-dir ./input_jsonl \
  --jsonl-output-dir ./output_jsonl \
  --no-save-images
```

## 命令行参数详解

### 输入模式参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--input-mode` | str | `files` | 输入模式：`files`（PDF/图片）或 `jsonl` |
| `--input-dir` | str | `./input_pdfs` | 文件输入目录（PDF/图片模式） |
| `--jsonl-input-dir` | str | `./input_jsonl` | JSONL文件输入目录 |

### OCR模式参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--use-external-api` | flag | False | 使用外部OCR模型API |
| `--gpus` | int | 0 | 使用的GPU数量（内部模式） |

### 外部API配置参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--config-path` | str | None | 配置文件路径（YAML/JSON） |
| `--api-endpoint` | str | None | OCR模型API端点 |
| `--api-key` | str | None | API密钥（如需认证） |
| `--model-name` | str | None | 模型名称 |
| `--model-type` | str | `vllm` | 模型类型：`vllm`、`openai`、`huggingface` |

### Prompt配置参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--prompt-name` | str | `prompt_ocr` | 使用的prompt名称 |
| `--prompt-file` | str | `input_pdfs/prompt` | prompt文件路径 |

### 处理选项参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--output-format` | str | `jsonl` | 输出格式：`jsonl` 或 `txt` |
| `--skip-ocr` | flag | False | 跳过OCR步骤 |
| `--skip-postprocess` | flag | False | 跳过后处理步骤 |

### JSONL特定参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--jsonl-output-dir` | str | `./output_jsonl` | JSONL输出目录 |
| `--save-images` | flag | True | 保存提取的图像 |
| `--no-save-images` | flag | - | 不保存提取的图像 |
| `--image-output-dir` | str | `./output_jsonl/images` | 图像保存目录 |
| `--jsonl-batch-size` | int | 10 | JSONL处理批量大小 |
| `--ocr-raw-field` | str | `image_ocr_raw` | OCR原始结果字段名 |
| `--ocr-md-field` | str | `image_ocr_to_md` | OCR Markdown结果字段名 |
| `--generate-markdown` | flag | True | 生成Markdown格式OCR结果 |
| `--no-generate-markdown` | flag | - | 不生成Markdown格式 |

## 配置文件

### 使用配置文件（可选）

创建一个YAML或JSON配置文件：

```yaml
# config/ocr_config.yaml
model_type: vllm
api_endpoint: http://localhost:8000/v1
model_name: reducto/RolmOCR
api_key: null
timeout: 600
max_retries: 3
temperature: 0.0
```

使用配置文件：

```bash
python local_pdf_ocr_pipeline.py \
  --use-external-api \
  --config-path config/ocr_config.yaml
```

**注意**：命令行参数会覆盖配置文件中的设置。

## Prompt系统

### 创建自定义Prompt

在 `input_pdfs/prompt` 文件中定义多个prompt：

```
[prompt_ocr]
请识别图像中的所有文本内容，包括布局和格式信息。

[prompt_ocr_detailed]
请详细识别图像中的文本，包括标题、段落、表格、图片等所有元素，并保持原有格式。

[prompt_layout_all_en]
Please extract all text content from this image with detailed layout analysis. Include titles, paragraphs, tables, figures, and their spatial relationships.
```

### 使用Prompt

```bash
# 使用默认prompt (prompt_ocr)
python local_pdf_ocr_pipeline.py --use-external-api

# 使用指定prompt
python local_pdf_ocr_pipeline.py \
  --use-external-api \
  --prompt-name prompt_ocr_detailed
```

## 输出格式

### JSONL格式（默认）

输出为压缩的JSONL文件，每行一个JSON对象：

```json
{
  "id": "local_pdf_document1",
  "text": "识别的文本内容...",
  "media": [...],
  "metadata": {
    "source": "local_file",
    "file_path": "/path/to/file.pdf",
    "language": "zh",
    "tokens": 1234
  }
}
```

### 纯文本格式

```bash
python local_pdf_ocr_pipeline.py --output-format txt
```

每个文档保存为单独的 `.txt` 文件。

## JSONL输入格式要求

处理JSONL文件时，输入文件应包含以下格式：

```json
{
  "id": "document_id",
  "text": "可选的初始文本",
  "media": [
    {
      "id": "media_id",
      "type": "image",
      "media_bytes": "base64_encoded_image_data",
      "metadata": {
        "width": 1920,
        "height": 1080,
        "format": "png"
      }
    }
  ]
}
```

## 性能优化建议

### 1. 批量大小调整

- **CPU模式**：`--jsonl-batch-size 1-5`
- **GPU模式**：`--jsonl-batch-size 10-50`
- **外部API**：根据服务器性能调整

### 2. 并发控制

```bash
# 脚本内部使用 MAX_CONCURRENT_TASKS = 10
# 可在代码中调整此参数以优化性能
```

### 3. 内存管理

- 对于大文件，建议使用 `--skip-postprocess` 后单独运行后处理
- 使用 `--no-save-images` 减少磁盘I/O

### 4. GPU加速

```bash
# 使用4个GPU
python local_pdf_ocr_pipeline.py --gpus 4

# 使用外部API（推荐用于生产环境）
python local_pdf_ocr_pipeline.py --use-external-api
```

## 常见问题

### Q1: 如何处理大量文件？

A: 使用JSONL模式，将文件元数据预先生成为JSONL，然后批量处理：

```bash
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-batch-size 20 \
  --use-external-api
```

### Q2: OCR结果不准确怎么办？

A: 尝试以下方法：
1. 使用更强大的模型：`--model-name gpt-4-vision-preview`
2. 自定义prompt：`--prompt-name prompt_ocr_detailed`
3. 调整温度参数（在配置文件中）

### Q3: 处理速度太慢？

A: 优化建议：
1. 使用GPU模式或外部API
2. 增加批量大小：`--jsonl-batch-size 20`
3. 跳过图像保存：`--no-save-images`
4. 使用SSD存储I/O密集型操作

### Q4: 内存不足？

A: 解决方案：
1. 减少批量大小：`--jsonl-batch-size 1`
2. 使用外部API模式
3. 分批处理文件

### Q5: 如何查看详细日志？

A: 修改日志级别（在代码中）：

```python
logging.basicConfig(level=logging.DEBUG)
```

## 高级用法

### 1. 分布式处理

使用多个worker处理不同文件：

```bash
# Worker 1
python local_pdf_ocr_pipeline.py --input-mode jsonl --jsonl-input-dir ./batch1

# Worker 2
python local_pdf_ocr_pipeline.py --input-mode jsonl --jsonl-input-dir ./batch2
```

### 2. 结果合并

后处理完成后，合并多个输出目录：

```bash
cat output/postprocessed/*.jsonl.gz > combined_results.jsonl.gz
```

### 3. 自定义后处理

修改 `run_postprocessing()` 函数添加自定义处理步骤。

### 4. 集成到工作流

```bash
#!/bin/bash
# 完整工作流示例

# 1. 准备输入
python prepare_input.py

# 2. 运行OCR
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-input-dir ./input_jsonl \
  --jsonl-output-dir ./output \
  --use-external-api \
  --api-endpoint http://localhost:8000/v1

# 3. 后处理
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --skip-ocr \
  --jsonl-input-dir ./output

# 4. 导出结果
python export_results.py ./output
```

## 技术架构

### 流程图

```
输入文件
    ↓
[LocalFileReader / JSONLReader]
    ↓
[OCRExtractor / InferenceRunner]
    ↓
[后处理流程]
    ├─ LanguageTagger（语言识别）
    ├─ TokensCounter（令牌计数）
    ├─ Normalize（文本规范化）
    └─ BoilerplateFormatter（样板文本处理）
    ↓
[JsonlWriter]
    ↓
输出文件
```

### 核心模块

- **LocalFileReader**: 读取本地PDF和图片文件
- **JSONLReader**: 读取JSONL格式的输入文件
- **OCRExtractor**: 支持外部API的OCR提取器
- **InferenceRunner**: 内部模型推理引擎
- **JSONLWriter**: 输出JSONL格式结果
- **JSONLImageProcessor**: 图像提取和保存处理器

## 故障排查

### 错误：模块导入失败

```
警告: 新的模型接口模块导入失败
```

**解决方案**：检查依赖安装
```bash
pip install -r requirements.txt
```

### 错误：找不到输入文件

```
错误: 在 ./input_pdfs 中没有找到支持的文件
```

**解决方案**：
1. 检查文件扩展名是否正确
2. 使用 `--input-dir` 指定正确的目录
3. 确保文件权限正确

### 错误：API连接失败

```
连接API失败: Connection refused
```

**解决方案**：
1. 检查API服务是否运行：`curl http://localhost:8000/v1`
2. 检查防火墙设置
3. 确认端点URL正确

### 错误：GPU内存不足

```
CUDA out of memory
```

**解决方案**：
1. 减少批量大小：`--jsonl-batch-size 1`
2. 使用CPU模式：`--gpus 0`
3. 使用外部API模式

## 贡献指南

欢迎提交Issue和Pull Request！

## 许可证

见 [LICENSE](LICENSE) 文件

## 联系方式

- 项目主页：[GitHub Repository]
- 问题反馈：[Issues]

---

## 本次运行使用的命令和参数

```bash
python local_pdf_ocr_pipeline.py \
  --input-mode jsonl \
  --jsonl-input-dir /mnt/caoyong/parquet/input_jsonl \
  --jsonl-output-dir /mnt/caoyong/parquet/output \
  --use-external-api \
  --api-endpoint http://localhost:8000/v1 \
  --prompt-name prompt_layout_all_en \
  --no-save-images \
  --jsonl-batch-size 1 \
  --model-name /mnt/caoyong/dots.ocr/weights/DotsOCR
```

### 参数说明

| 参数 | 值 | 说明 |
|------|-----|------|
| `--input-mode` | `jsonl` | 使用JSONL输入模式 |
| `--jsonl-input-dir` | `/mnt/caoyong/parquet/input_jsonl` | JSONL输入文件目录 |
| `--jsonl-output-dir` | `/mnt/caoyong/parquet/output` | OCR结果输出目录 |
| `--use-external-api` | - | 启用外部API模式 |
| `--api-endpoint` | `http://localhost:8000/v1` | vLLM API服务端点 |
| `--prompt-name` | `prompt_layout_all_en` | 使用英文布局分析prompt |
| `--no-save-images` | - | 不保存提取的图像文件 |
| `--jsonl-batch-size` | `1` | 批量大小为1（逐个处理） |
| `--model-name` | `/mnt/caoyong/dots.ocr/weights/DotsOCR` | 使用本地DotsOCR模型 |

### 运行特点

1. **JSONL模式**：处理包含图像数据的JSONL文件
2. **外部API**：连接本地vLLM服务器进行OCR推理
3. **本地模型**：使用DotsOCR模型进行文本识别
4. **布局分析**：使用专门的prompt提取详细布局信息
5. **流式处理**：批量大小为1，确保稳定性
6. **结果导向**：不保存中间图像，只输出OCR结果

此配置适用于：
- ✅ 批量处理JSONL格式的图像数据
- ✅ 使用本地高性能OCR模型
- ✅ 需要详细布局分析的场景
- ✅ 节省存储空间（不保存图像）
- ✅ 稳定性优先的处理流程
