#!/usr/bin/env python3
"""
本地文件OCR解析管道（支持PDF和图片）
基于FinePDFs管道架构，适配本地文件处理
支持格式：PDF (.pdf), JPG (.jpg, .jpeg), PNG (.png), BMP (.bmp), GIF (.gif), TIFF (.tiff, .tif)

新增功能：
1. 支持外部OCR模型服务API调用
2. 支持vLLM、OpenAI、HuggingFace等多种后端
3. 配置化模型接口，可自由切换
"""

import argparse
import os
import sys
import logging
from pathlib import Path
from typing import Optional, List, Generator
import json

# 导入必要的库
from datatrove.data import Document, Media, MediaType
from datatrove.executor.local import LocalPipelineExecutor
from datatrove.pipeline.base import PipelineStep
from datatrove.pipeline.filters import LambdaFilter
from datatrove.pipeline.readers.jsonl import JsonlReader as DatatroveJsonlReader
from datatrove.pipeline.writers.jsonl import JsonlWriter as DatatroveJsonlWriter
from datatrove.pipeline.tokens.counter import TokensCounter

# 导入FinePDFs相关模块
from blocks.predictor.ocr_predictor import PDFScannedPredictor
from postprocessing.boilerplate import TagBoilerplateFormatter
from postprocessing.language import LanguageTagger
from postprocessing.normalize import Normalize

# 导入新的模型接口模块
try:
    from pipeline_utils.ocr_extractor import OCRExtractor, HybridOCRExtractor, JSONLOCRExtractor, HybridJSONLOCRExtractor
    from pipeline_utils.model_interface import ModelConfig, ModelType, OCRModelFactory
    from pipeline_utils.config_loader import ConfigManager, get_config_manager
    from pipeline_utils.jsonl_reader import JSONLReader, create_jsonl_reader
    from pipeline_utils.jsonl_writer import JSONLWriter, create_jsonl_writer
    from pipeline_utils.jsonl_image_processor import JSONLImageProcessor, JSONLImageConfig
    NEW_MODEL_INTERFACE_AVAILABLE = True
    JSONL_SUPPORT_AVAILABLE = True
except ImportError as e:
    print(f"警告: 新的模型接口模块导入失败: {e}")
    print("将使用旧的InferenceRunner模式")
    NEW_MODEL_INTERFACE_AVAILABLE = False
    JSONL_SUPPORT_AVAILABLE = False

# 无论新接口是否可用，都需要导入旧的模块以保持向后兼容
try:
    from datatrove.pipeline.inference.run_inference import (
        InferenceConfig,
        InferenceRunner,
        InferenceSuccess,
    )
    from pipeline_utils.extract_utils import async_query_builder_extract, postprocess_extract
    from pipeline_utils.postprocess_utils import (
        AddMetadata,
        DropFailedDocuments,
        CoallesceFailedPages,
        async_query_builder_postprocess,
        postprocess_postprocess,
    )
    OLD_MODULES_AVAILABLE = True
except ImportError as e:
    print(f"警告: 旧模块导入失败: {e}")
    OLD_MODULES_AVAILABLE = False

# =====================================================================================
# 配置常量
# =====================================================================================

import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 模型路径
PDF_SCANNED_MODEL_PATH = os.path.join(BASE_DIR, "models", "xgb_ocr_classifier", "xgb_classifier.ubj")
OCR_MODEL_NAME = "reducto/RolmOCR"
BLANK_PAGE_MODEL = "Qwen/Qwen2.5-VL-7B-Instruct"

# 目录配置
INPUT_PDF_DIR = os.path.join(BASE_DIR, "input_pdfs")
OUTPUT_OCR_DIR = os.path.join(BASE_DIR, "output", "ocr_extracted")
OUTPUT_POSTPROCESSED_DIR = os.path.join(BASE_DIR, "output", "postprocessed")
FAILED_PAGES_DIR = os.path.join(BASE_DIR, "output", "failed_pages")
EMPTY_PAGES_DIR = os.path.join(BASE_DIR, "output", "empty_pages")

# 处理配置
MAX_CONCURRENT_TASKS = 10  # 本地处理并发数
TIMEOUT_SECONDS = 600  # 10分钟超时
TOKENIZER_NAME = "hynky/Llama-3.2-1B-no-bos"

# =====================================================================================
# 步骤1: 本地文件读取和预处理（支持PDF和图片）
# =====================================================================================

class LocalFileReader(PipelineStep):
    """本地文件读取器（支持PDF和图片）"""

    def __init__(self, input_dir: str, glob_pattern: str = None):
        self.input_dir = Path(input_dir)
        self.glob_pattern = glob_pattern

    def run(self, data: Generator[Document, None, None], rank: int = 0, world_size: int = 1) -> Generator[Document, None, None]:
        """读取本地文件（PDF和图片）并转换为Document对象"""
        import fitz  # PyMuPDF

        # 获取支持的文件列表
        if self.glob_pattern:
            files = list(self.input_dir.glob(self.glob_pattern))
        else:
            # 如果没有指定glob模式，使用扩展名列表
            supported_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif']
            files = []
            for ext in supported_extensions:
                files.extend(list(self.input_dir.glob(f"**/*{ext}")))

        total_files = len(files)

        for idx, file_path in enumerate(files):
            if idx % world_size != rank:
                continue

            try:
                # 读取文件
                with open(file_path, 'rb') as f:
                    file_bytes = f.read()

                # 根据文件扩展名确定MIME类型
                file_ext = file_path.suffix.lower()
                if file_ext in ['.pdf']:
                    content_mime_type = "application/pdf"
                    file_type = "pdf"
                elif file_ext in ['.jpg', '.jpeg']:
                    content_mime_type = "image/jpeg"
                    file_type = "image"
                elif file_ext in ['.png']:
                    content_mime_type = "image/png"
                    file_type = "image"
                elif file_ext in ['.bmp']:
                    content_mime_type = "image/bmp"
                    file_type = "image"
                elif file_ext in ['.gif']:
                    content_mime_type = "image/gif"
                    file_type = "image"
                elif file_ext in ['.tiff', '.tif']:
                    content_mime_type = "image/tiff"
                    file_type = "image"
                else:
                    content_mime_type = "application/octet-stream"
                    file_type = "unknown"

                # 创建Document对象
                doc = Document(
                    id=f"local_{file_type}_{file_path.stem}",
                    text="",  # 初始为空文本，OCR会填充
                    metadata={
                        "source": "local_file",
                        "file_path": str(file_path),
                        "file_name": file_path.name,
                        "file_size": len(file_bytes),
                        "file_type": file_type,
                        "content_mime_type": content_mime_type,
                    }
                )

                # 添加媒体信息（使用Media类，匹配FinePDFs的media结构）
                doc.media = [Media(
                    id=f"media_{file_path.stem}",
                    type=MediaType.DOCUMENT,
                    media_bytes=file_bytes,
                    url=f"file://{file_path.absolute()}",  # 添加url参数
                    metadata={
                        "content_mime_type": content_mime_type,
                        "file_path": str(file_path),
                        "file_name": file_path.name,
                        "file_size": len(file_bytes),
                        "file_type": file_type,
                    }
                )]

                print(f"[{idx+1}/{total_files}] 处理文件: {file_path.name} ({file_type})")
                yield doc

            except Exception as e:
                print(f"读取文件失败 {file_path}: {e}")
                continue

# =====================================================================================
# 步骤2: OCR文档提取
# =====================================================================================

def run_ocr_extraction(
    gpus: int = 0,
    use_external_api: bool = False,
    config_path: Optional[str] = None,
    api_endpoint: Optional[str] = None,
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    model_type: str = "vllm",
    prompt_name: str = "prompt_ocr",
    prompt_file: Optional[str] = None
):
    """
    运行OCR提取

    参数:
    - gpus: 使用的GPU数量，0表示使用CPU（仅内部模式）
    - use_external_api: 是否使用外部API模式
    - config_path: 配置文件路径
    - api_endpoint: API端点（如果使用外部API）
    - api_key: API密钥（如果使用外部API）
    - model_name: 模型名称
    - model_type: 模型类型（vllm, openai, huggingface）
    - prompt_name: 使用的prompt名称（从prompt文件加载）
    - prompt_file: prompt文件路径（默认为input_pdfs/prompt）
    """
    print("=" * 60)
    print("步骤2: OCR文档提取")
    print("=" * 60)

    if use_external_api and NEW_MODEL_INTERFACE_AVAILABLE:
        print("使用外部OCR模型API模式")

        # 加载配置
        config_manager = ConfigManager(config_path)
        config = config_manager.load()

        # 如果提供了命令行参数，覆盖配置文件
        if api_endpoint:
            config["api_endpoint"] = api_endpoint
        if api_key:
            config["api_key"] = api_key
        if model_name:
            config["model_name"] = model_name
        if model_type:
            config["model_type"] = model_type

        # 创建模型配置
        model_config = config_manager.get_model_config()

        print(f"模型类型: {model_config.model_type.value}")
        print(f"API端点: {model_config.api_endpoint}")
        print(f"模型名称: {model_config.model_name or '默认'}")
        print(f"超时设置: {model_config.timeout}秒")

        # 使用新的OCR提取器
        from pipeline_utils.ocr_extractor import OCRExtractor

        extractor = OCRExtractor(
            model_config=model_config,
            max_concurrent_tasks=MAX_CONCURRENT_TASKS,
            prompt_name=prompt_name,
            prompt_file_path=prompt_file,
        )

        pipeline = [
            LocalFileReader(input_dir=INPUT_PDF_DIR),
            extractor,
            DatatroveJsonlWriter(
                output_folder=OUTPUT_OCR_DIR,
                output_filename="${rank}.jsonl.gz",
            ),
        ]

    else:
        print("使用内部InferenceRunner模式（向后兼容）")
        print(f"GPU数量: {gpus}")
        print(f"模型: {OCR_MODEL_NAME}")

        # 检查旧模块是否可用
        if not OLD_MODULES_AVAILABLE:
            print("错误: 传统模式所需的模块不可用")
            print("请确保datatrove和pipeline_utils模块已正确安装")
            print("或者使用新的外部API模式: --use-external-api")
            return

        # 使用旧的InferenceRunner
        runner = InferenceRunner(
            config=InferenceConfig(
                model_name_or_path=OCR_MODEL_NAME,
                temperature=0.0,
                max_concurrent_tasks=MAX_CONCURRENT_TASKS,
                server_type="vllm" if gpus > 0 else "transformers",
                metric_interval=10,
                dp=gpus,
            ),
            query_builder=async_query_builder_extract,
            postprocess_fn=postprocess_extract,
            output_writer=DatatroveJsonlWriter(
                output_folder=OUTPUT_OCR_DIR,
                output_filename="${rank}.jsonl.gz",
            ),
        )

        pipeline = [
            LocalFileReader(input_dir=INPUT_PDF_DIR),
            runner,
        ]

    LocalPipelineExecutor(pipeline).run()

    print(f"OCR提取完成，结果保存在: {OUTPUT_OCR_DIR}")

# =====================================================================================
# 步骤3: 后处理
# =====================================================================================

def run_postprocessing():
    """
    运行后处理流程
    """
    print("=" * 60)
    print("步骤3: 后处理")
    print("=" * 60)

    # 语言标签器
    language_tagger = LanguageTagger(
        language_threshold=0.01,
        label_only=True,
        backend="glotlid"
    )

    # 导入后处理工具
    # 这些工具在两种模式下都需要
    try:
        from pipeline_utils.postprocess_utils import (
            AddMetadata,
            DropFailedDocuments,
            CoallesceFailedPages,
        )
    except ImportError as e:
        print(f"错误: 后处理工具导入失败: {e}")
        print("请确保pipeline_utils模块已正确安装")
        return

    pipeline = [
        DatatroveJsonlReader(
            data_folder=OUTPUT_OCR_DIR,
            glob_pattern="*.jsonl.gz",
        ),
        AddMetadata(is_docling=False, is_truncated=False),
        DropFailedDocuments(EMPTY_PAGES_DIR),
        CoallesceFailedPages(FAILED_PAGES_DIR),
        TagBoilerplateFormatter(is_ocr=True, drop=True),
        Normalize(is_from_docling=False),
        language_tagger,
        TokensCounter(
            batch_size=100,
            tokenizer_name_or_path=TOKENIZER_NAME,
        ),
        # 空白页检测（可选，比较耗时）
        # 注意：如果需要空白页检测，需要相应的模型服务
        DatatroveJsonlWriter(
            output_folder=OUTPUT_POSTPROCESSED_DIR,
            output_filename="${rank}.jsonl.gz",
        ),
    ]

    LocalPipelineExecutor(pipeline).run()

    print(f"后处理完成，结果保存在: {OUTPUT_POSTPROCESSED_DIR}")

# =====================================================================================
# 步骤4: 结果导出
# =====================================================================================

def export_results(output_format: str = "jsonl"):
    """
    导出处理结果
    output_format: 输出格式，支持jsonl或txt
    """
    print("=" * 60)
    print("步骤4: 结果导出")
    print("=" * 60)

    if output_format == "jsonl":
        # 直接使用已有的JSONL文件
        print(f"结果已保存为JSONL格式在: {OUTPUT_POSTPROCESSED_DIR}")

        # 统计信息
        import gzip
        import json
        from pathlib import Path

        total_docs = 0
        total_tokens = 0
        languages = {}

        for jsonl_file in Path(OUTPUT_POSTPROCESSED_DIR).glob("*.jsonl.gz"):
            with gzip.open(jsonl_file, 'rt', encoding='utf-8') as f:
                for line in f:
                    try:
                        doc_data = json.loads(line.strip())
                        total_docs += 1
                        total_tokens += doc_data.get('metadata', {}).get('tokens', 0)

                        lang = doc_data.get('metadata', {}).get('language', 'unknown')
                        languages[lang] = languages.get(lang, 0) + 1
                    except:
                        continue

        print(f"\n统计信息:")
        print(f"  总文档数: {total_docs}")
        print(f"  总令牌数: {total_tokens}")
        print(f"  语言分布:")
        for lang, count in sorted(languages.items(), key=lambda x: x[1], reverse=True):
            print(f"    {lang}: {count} 文档")

    elif output_format == "txt":
        # 导出为纯文本
        txt_output_dir = os.path.join(BASE_DIR, "output", "text_files")
        os.makedirs(txt_output_dir, exist_ok=True)

        import gzip
        import json
        from pathlib import Path

        for jsonl_file in Path(OUTPUT_POSTPROCESSED_DIR).glob("*.jsonl.gz"):
            with gzip.open(jsonl_file, 'rt', encoding='utf-8') as f:
                for line in f:
                    try:
                        doc_data = json.loads(line.strip())
                        doc_id = doc_data.get('id', 'unknown')
                        text = doc_data.get('text', '')

                        # 保存为文本文件
                        txt_file = Path(txt_output_dir) / f"{doc_id}.txt"
                        with open(txt_file, 'w', encoding='utf-8') as txt_f:
                            txt_f.write(text)
                    except:
                        continue

        print(f"文本文件已导出到: {txt_output_dir}")

# =====================================================================================
# 主函数
# =====================================================================================

def main():
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    parser = argparse.ArgumentParser(description="本地文件OCR解析管道（支持PDF、图片和JSONL文件）")

    # 输入模式选择
    parser.add_argument("--input-mode", type=str, default="files",
                       choices=["files", "jsonl"],
                       help="输入模式：files（PDF/图片文件）或 jsonl（JSONL文件）")
    parser.add_argument("--input-dir", type=str, default=INPUT_PDF_DIR,
                       help="文件输入目录（支持PDF和图片）")
    parser.add_argument("--jsonl-input-dir", type=str, default="./input_jsonl",
                       help="JSONL文件输入目录（仅当input-mode=jsonl时使用）")

    # OCR模式选择
    parser.add_argument("--use-external-api", action="store_true",
                       help="使用外部OCR模型API（默认使用内部InferenceRunner）")
    parser.add_argument("--gpus", type=int, default=0,
                       help="使用的GPU数量，0表示使用CPU（仅内部模式有效）")

    # 外部API配置
    parser.add_argument("--config-path", type=str,
                       help="配置文件路径（YAML或JSON）")
    parser.add_argument("--api-endpoint", type=str,
                       help="OCR模型API端点（如：http://localhost:8000/v1/chat/completions）")
    parser.add_argument("--api-key", type=str,
                       help="API密钥（如果需要认证）")
    parser.add_argument("--model-name", type=str,
                       help="模型名称（如：reducto/RolmOCR, gpt-4-vision-preview）")
    parser.add_argument("--model-type", type=str, default="vllm",
                       choices=["vllm", "openai", "huggingface"],
                       help="模型类型：vllm, openai, huggingface")

    # Prompt配置
    parser.add_argument("--prompt-name", type=str, default="prompt_ocr",
                       help="使用的prompt名称（从input_pdfs/prompt文件加载）")
    parser.add_argument("--prompt-file", type=str,
                       help="prompt文件路径（默认为input_pdfs/prompt）")

    # 处理选项
    parser.add_argument("--output-format", type=str, default="jsonl",
                       choices=["jsonl", "txt"],
                       help="输出格式")
    parser.add_argument("--skip-ocr", action="store_true",
                       help="跳过OCR步骤（如果已有提取结果）")
    parser.add_argument("--skip-postprocess", action="store_true",
                       help="跳过后处理步骤")

    # JSONL特定选项
    parser.add_argument("--jsonl-output-dir", type=str, default="./output_jsonl",
                       help="JSONL输出目录（仅当input-mode=jsonl时使用）")
    parser.add_argument("--save-images", action="store_true", default=True,
                       help="保存提取的图像为PNG文件（仅JSONL模式）")
    parser.add_argument("--no-save-images", action="store_false", dest="save_images",
                       help="不保存提取的图像（仅JSONL模式）")
    parser.add_argument("--image-output-dir", type=str, default="./output_jsonl/images",
                       help="图像保存目录（仅JSONL模式）")
    parser.add_argument("--jsonl-batch-size", type=int, default=10,
                       help="JSONL处理批量大小")
    parser.add_argument("--ocr-raw-field", type=str, default="image_ocr_raw",
                       help="OCR原始结果字段名")
    parser.add_argument("--ocr-md-field", type=str, default="image_ocr_to_md",
                       help="OCR Markdown结果字段名")
    parser.add_argument("--generate-markdown", action="store_true", default=True,
                       help="生成Markdown格式的OCR结果")
    parser.add_argument("--no-generate-markdown", action="store_false", dest="generate_markdown",
                       help="不生成Markdown格式的OCR结果")

    args = parser.parse_args()

    # 更新输入目录（如果是相对路径，转换为绝对路径）
    # global INPUT_PDF_DIR
    # if os.path.isabs(args.input_dir):
    #     INPUT_PDF_DIR = args.input_dir
    # else:
    #     INPUT_PDF_DIR = os.path.join(BASE_DIR, args.input_dir)

    # 创建输出目录
    os.makedirs(INPUT_PDF_DIR, exist_ok=True)
    os.makedirs(OUTPUT_OCR_DIR, exist_ok=True)
    os.makedirs(OUTPUT_POSTPROCESSED_DIR, exist_ok=True)
    os.makedirs(FAILED_PAGES_DIR, exist_ok=True)
    os.makedirs(EMPTY_PAGES_DIR, exist_ok=True)

    # 根据输入模式选择处理流程
    if args.input_mode == "jsonl":
        if not JSONL_SUPPORT_AVAILABLE:
            print("错误: JSONL 支持不可用，请检查 pipeline_utils 模块导入")
            sys.exit(1)

        print("JSONL文件OCR解析管道")
        print("=" * 60)
        print(f"JSONL输入目录: {args.jsonl_input_dir}")
        print(f"JSONL输出目录: {args.jsonl_output_dir}")
        print(f"图像保存: {'是' if args.save_images else '否'}")
        if args.save_images:
            print(f"图像输出目录: {args.image_output_dir}")

        if args.use_external_api:
            print(f"OCR模式: 外部API ({args.model_type})")
            if args.api_endpoint:
                print(f"API端点: {args.api_endpoint}")
            if args.model_name:
                print(f"模型名称: {args.model_name}")
        else:
            print(f"OCR模式: 内部InferenceRunner")
            print(f"使用GPU: {args.gpus}")

        print(f"批量大小: {args.jsonl_batch_size}")
        print(f"生成Markdown: {'是' if args.generate_markdown else '否'}")
        print("=" * 60)

        # 检查JSONL输入目录
        jsonl_input_dir = Path(args.jsonl_input_dir)
        if not jsonl_input_dir.exists():
            print(f"错误: JSONL输入目录不存在: {args.jsonl_input_dir}")
            return

        jsonl_files = list(jsonl_input_dir.glob("*.jsonl")) + list(jsonl_input_dir.glob("*.jsonl.gz"))
        if not jsonl_files:
            print(f"错误: 在 {args.jsonl_input_dir} 中没有找到JSONL文件")
            print("支持的文件格式: .jsonl, .jsonl.gz")
            return

        print(f"找到 {len(jsonl_files)} 个JSONL文件")

        # 运行JSONL管道
        try:
            run_jsonl_pipeline(args)
            print("\n" + "=" * 60)
            print("JSONL处理完成!")
            print("=" * 60)
        except Exception as e:
            print(f"\nJSONL处理过程中出现错误: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    else:  # files 模式
        print("本地文件OCR解析管道（支持PDF和图片）")
        print("=" * 60)
        print(f"输入目录: {INPUT_PDF_DIR}")

        if args.use_external_api:
            print(f"OCR模式: 外部API ({args.model_type})")
            if args.api_endpoint:
                print(f"API端点: {args.api_endpoint}")
            if args.model_name:
                print(f"模型名称: {args.model_name}")
        else:
            print(f"OCR模式: 内部InferenceRunner")
            print(f"使用GPU: {args.gpus}")

        print(f"输出格式: {args.output_format}")
        print("=" * 60)

        # 检查输入目录是否有支持的文件（PDF和图片）
        supported_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif']
        files = []
        for ext in supported_extensions:
            files.extend(list(Path(INPUT_PDF_DIR).glob(f"**/*{ext}")))

        if not files:
            print(f"错误: 在 {INPUT_PDF_DIR} 中没有找到支持的文件")
            print("支持的文件格式: PDF (.pdf), JPG (.jpg, .jpeg), PNG (.png), BMP (.bmp), GIF (.gif), TIFF (.tiff, .tif)")
            print("请将文件放入该目录或使用 --input-dir 指定其他目录")
            return

        print(f"找到 {len(files)} 个支持的文件")

        # 运行管道
        try:
            if not args.skip_ocr:
                run_ocr_extraction(
                    gpus=args.gpus,
                    use_external_api=args.use_external_api,
                    config_path=args.config_path,
                    api_endpoint=args.api_endpoint,
                    api_key=args.api_key,
                    model_name=args.model_name,
                    model_type=args.model_type,
                    prompt_name=args.prompt_name,
                    prompt_file=args.prompt_file
                )

            if not args.skip_postprocess:
                run_postprocessing()

            export_results(output_format=args.output_format)

            print("\n" + "=" * 60)
            print("处理完成!")
            print("=" * 60)

        except Exception as e:
            print(f"\n处理过程中出现错误: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)


def run_jsonl_pipeline(args):
    """运行JSONL OCR管道"""
    from datatrove.executor.local import LocalPipelineExecutor

    # 创建输出目录
    os.makedirs(args.jsonl_output_dir, exist_ok=True)
    if args.save_images:
        # 如果用户没有指定图像输出目录，使用合理的默认值
        if args.image_output_dir == "./output_jsonl/images":
            # 使用输出目录下的 images 子目录
            args.image_output_dir = os.path.join(args.jsonl_output_dir, "images")
        os.makedirs(args.image_output_dir, exist_ok=True)

    # 创建模型配置
    model_config = None
    if args.use_external_api and NEW_MODEL_INTERFACE_AVAILABLE:
        from pipeline_utils.model_interface import ModelConfig, ModelType

        # 直接使用命令行参数创建模型配置
        # 简化逻辑：如果提供了必要的参数，就直接使用它们
        model_config = ModelConfig(
            model_type=ModelType(args.model_type) if args.model_type else ModelType.VLLM,
            model_name=args.model_name,
            api_endpoint=args.api_endpoint,
            api_key=args.api_key,
            temperature=0.0,  # 默认值
            max_tokens=None,  # 默认值
            extra_params={},  # 默认值
            timeout=600,  # 默认值
            max_retries=3,  # 默认值
            retry_delay=1.0  # 默认值
        )

        print(f"使用模型配置:")
        print(f"  模型类型: {model_config.model_type}")
        print(f"  模型名称: {model_config.model_name}")
        print(f"  API端点: {model_config.api_endpoint}")
        print(f"  API密钥: {'已设置' if model_config.api_key else '未设置'}")

    # 构建管道
    pipeline = []

    # 1. JSONL读取器
    jsonl_reader_config = {
        "input_dir": args.jsonl_input_dir,
        "skip_invalid": True,
        "validate_base64": True,
        "max_file_size_mb": 1000  # 增加到 1000MB 以支持大文件
    }
    pipeline.append(create_jsonl_reader(**jsonl_reader_config))

    # 2. OCR提取器
    if not args.skip_ocr:
        if args.use_external_api:
            # 使用外部API的JSONL OCR提取器（启用立即写入）
            ocr_extractor = JSONLOCRExtractor(
                model_config=model_config,
                max_concurrent_tasks=args.jsonl_batch_size,
                prompt_name=args.prompt_name,
                prompt_file_path=args.prompt_file,
                ocr_raw_field=args.ocr_raw_field,
                ocr_md_field=args.ocr_md_field,
                generate_markdown=args.generate_markdown,
                immediate_write=True,  # 启用立即写入
                immediate_write_dir=args.jsonl_output_dir  # 使用JSONL输出目录
            )
        else:
            # 使用内部InferenceRunner（警告：可能需要适配）
            print("警告: 内部模式可能不完全支持JSONL格式")
            from datatrove.pipeline.inference.run_inference import InferenceRunner, InferenceConfig
            from pipeline_utils.extract_utils import async_query_builder_extract, postprocess_extract

            ocr_extractor = InferenceRunner(
                config=InferenceConfig(
                    model_name_or_path=args.model_name or "reducto/RolmOCR",
                    temperature=0.0,
                    max_concurrent_tasks=args.jsonl_batch_size,
                    server_type="vllm" if args.gpus > 0 else "transformers",
                    metric_interval=10,
                    dp=args.gpus,
                ),
                query_builder=async_query_builder_extract,
                postprocess_fn=postprocess_extract,
                output_writer=None,
            )

        pipeline.append(ocr_extractor)

    # 3. 后处理（可选）
    if not args.skip_postprocess:
        # 添加语言识别
        from postprocessing.language import LanguageTagger
        pipeline.append(LanguageTagger())

        # 添加令牌计数
        from datatrove.pipeline.tokens.counter import TokensCounter
        pipeline.append(TokensCounter(tokenizer_name_or_path=TOKENIZER_NAME))

    # 4. JSONL写入器
    jsonl_writer_config = {
        "output_dir": args.jsonl_output_dir,
        "output_filename": "default_output.jsonl",  # 会被动态覆盖
        "ocr_raw_field": args.ocr_raw_field,
        "ocr_md_field": args.ocr_md_field,
        "include_base64_images": False,  # 不包含base64图像以减少文件大小
        "include_media_metadata": False,  # 不包含媒体元数据
        "compress": False,  # 不压缩
        "overwrite": True
    }
    pipeline.append(create_jsonl_writer(**jsonl_writer_config))

    # 5. 图像保存处理器（如果启用）
    if args.save_images:
        from pipeline_utils.jsonl_image_processor import JSONLImageProcessor, JSONLImageConfig

        image_config = JSONLImageConfig(
            input_dir=args.jsonl_input_dir,
            output_dir=args.jsonl_output_dir,
            image_output_dir=args.image_output_dir,
            save_images=args.save_images,
            batch_size=args.jsonl_batch_size
        )

        # 注意：JSONLImageProcessor不是标准的PipelineStep，需要特殊处理
        # 这里我们将其作为独立的处理器运行
        print("开始保存图像文件...")
        processor = JSONLImageProcessor(image_config)

        # 创建模拟OCR回调（实际OCR已在管道中完成）
        def dummy_ocr_callback(documents):
            # 返回空结果，因为OCR已在管道中处理
            return [([], []) for _ in documents]

        # 处理目录中的所有JSONL文件
        output_files = processor.process_directory(
            input_dir=args.jsonl_input_dir,
            ocr_callback=dummy_ocr_callback
        )
        print(f"图像保存完成，处理了 {len(output_files)} 个文件")

    # 运行管道
    print("开始运行JSONL OCR管道...")
    executor = LocalPipelineExecutor(pipeline)
    executor.run()
    print("JSONL OCR管道运行完成！")


if __name__ == "__main__":
    main()