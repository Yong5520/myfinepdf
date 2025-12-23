#!/usr/bin/env python3
"""
本地文件OCR解析管道（支持PDF和图片）
基于FinePDFs管道架构，适配本地文件处理
支持格式：PDF (.pdf), JPG (.jpg, .jpeg), PNG (.png), BMP (.bmp), GIF (.gif), TIFF (.tiff, .tif)
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Optional, List, Generator
import json

# 导入必要的库
from datatrove.data import Document, Media, MediaType
from datatrove.executor.local import LocalPipelineExecutor
from datatrove.pipeline.base import PipelineStep
from datatrove.pipeline.filters import LambdaFilter
from datatrove.pipeline.readers.jsonl import JsonlReader
from datatrove.pipeline.writers.jsonl import JsonlWriter
from datatrove.pipeline.inference.run_inference import (
    InferenceConfig,
    InferenceRunner,
    InferenceSuccess,
)
from datatrove.pipeline.tokens.counter import TokensCounter

# 导入FinePDFs相关模块
from blocks.predictor.ocr_predictor import PDFScannedPredictor
from postprocessing.boilerplate import TagBoilerplateFormatter
from postprocessing.language import LanguageTagger
from postprocessing.normalize import Normalize
from pipeline_utils.extract_utils import async_query_builder_extract, postprocess_extract
from pipeline_utils.postprocess_utils import (
    AddMetadata,
    DropFailedDocuments,
    CoallesceFailedPages,
    async_query_builder_postprocess,
    postprocess_postprocess,
)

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

def run_ocr_extraction(gpus: int = 0):
    """
    运行OCR提取
    gpus: 使用的GPU数量，0表示使用CPU
    """
    print("=" * 60)
    print("步骤2: OCR文档提取")
    print("=" * 60)

    # 配置InferenceRunner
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
        output_writer=JsonlWriter(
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

    pipeline = [
        JsonlReader(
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
        # InferenceRunner(
        #     config=InferenceConfig(
        #         model_name_or_path=BLANK_PAGE_MODEL,
        #         temperature=0.0,
        #         max_concurrent_tasks=5,
        #         server_type="vllm",
        #         metric_interval=10,
        #     ),
        #     query_builder=async_query_builder_postprocess,
        #     postprocess_fn=postprocess_postprocess,
        #     output_writer=JsonlWriter(
        #         output_folder=OUTPUT_POSTPROCESSED_DIR,
        #         output_filename="${rank}.jsonl.gz",
        #     ),
        # ),
        JsonlWriter(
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
    parser = argparse.ArgumentParser(description="本地文件OCR解析管道（支持PDF和图片）")
    parser.add_argument("--input-dir", type=str, default=INPUT_PDF_DIR,
                       help="文件输入目录（支持PDF和图片）")
    parser.add_argument("--gpus", type=int, default=0,
                       help="使用的GPU数量，0表示使用CPU")
    parser.add_argument("--output-format", type=str, default="jsonl",
                       choices=["jsonl", "txt"],
                       help="输出格式")
    parser.add_argument("--skip-ocr", action="store_true",
                       help="跳过OCR步骤（如果已有提取结果）")
    parser.add_argument("--skip-postprocess", action="store_true",
                       help="跳过后处理步骤")

    args = parser.parse_args()

    # 更新输入目录（如果是相对路径，转换为绝对路径）
    global INPUT_PDF_DIR
    if os.path.isabs(args.input_dir):
        INPUT_PDF_DIR = args.input_dir
    else:
        INPUT_PDF_DIR = os.path.join(BASE_DIR, args.input_dir)

    # 创建输出目录
    os.makedirs(INPUT_PDF_DIR, exist_ok=True)
    os.makedirs(OUTPUT_OCR_DIR, exist_ok=True)
    os.makedirs(OUTPUT_POSTPROCESSED_DIR, exist_ok=True)
    os.makedirs(FAILED_PAGES_DIR, exist_ok=True)
    os.makedirs(EMPTY_PAGES_DIR, exist_ok=True)

    print("本地文件OCR解析管道（支持PDF和图片）")
    print("=" * 60)
    print(f"输入目录: {INPUT_PDF_DIR}")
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
            run_ocr_extraction(gpus=args.gpus)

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

if __name__ == "__main__":
    main()