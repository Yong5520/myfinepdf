#!/usr/bin/env python3
"""
Parquet to JSONL Converter for NeurIPS dataset

Specialized version for NeurIPS dataset with image and summary data.
Handles binary image data and numpy arrays properly.

Usage:
    python parquet_to_jsonl_with_images.py input.parquet output.jsonl
    python parquet_to_jsonl_with_images.py --batch "*.parquet" --output-dir jsonl_output

Requirements:
    pip install pandas pyarrow numpy
"""

import argparse
import pandas as pd
import json
import sys
import os
import numpy as np
from pathlib import Path
import base64


def process_neurips_record(record):
    """
    Process a single record from NeurIPS dataset.

    Args:
        record: Dictionary from pandas row

    Returns:
        Processed dictionary ready for JSON serialization
    """
    processed = {}

    for key, value in record.items():
        # Helper function to check if value is NaN/None
        def is_nan_or_none(val):
            if isinstance(val, (list, np.ndarray)):
                return False  # Arrays/lists are not NaN
            try:
                return pd.isna(val)
            except:
                return False

        if key == 'id':
            # ID is already a string
            processed[key] = str(value) if not is_nan_or_none(value) else None

        elif key == 'image':
            # image contains numpy array of bytes (PNG images)
            if isinstance(value, np.ndarray):
                # Convert numpy array to list and process each item
                value_list = value.tolist()
                processed[key] = []
                for item in value_list:
                    if isinstance(item, bytes):
                        processed[key].append(base64.b64encode(item).decode('utf-8'))
                    elif isinstance(item, str):
                        # Already a string
                        processed[key].append(item)
                    else:
                        # Convert to string representation
                        processed[key].append(str(item))
            elif isinstance(value, list):
                # Already a list
                processed[key] = []
                for item in value:
                    if isinstance(item, bytes):
                        processed[key].append(base64.b64encode(item).decode('utf-8'))
                    elif isinstance(item, str):
                        processed[key].append(item)
                    else:
                        processed[key].append(str(item))
            elif isinstance(value, bytes):
                # Single bytes object
                processed[key] = [base64.b64encode(value).decode('utf-8')]
            elif is_nan_or_none(value):
                processed[key] = None
            else:
                processed[key] = [str(value)]

        elif key in ['page_number', 'summaries']:
            # These are numpy arrays
            if isinstance(value, np.ndarray):
                # Convert numpy array to list
                value_list = value.tolist()
                processed[key] = []
                for item in value_list:
                    if isinstance(item, (np.integer, np.floating)):
                        processed[key].append(item.item())
                    elif isinstance(item, np.bool_):
                        processed[key].append(bool(item))
                    elif isinstance(item, str):
                        processed[key].append(item)
                    else:
                        processed[key].append(str(item))
            elif isinstance(value, list):
                processed[key] = []
                for item in value:
                    if isinstance(item, (np.integer, np.floating)):
                        processed[key].append(item.item())
                    elif isinstance(item, np.bool_):
                        processed[key].append(bool(item))
                    elif isinstance(item, str):
                        processed[key].append(item)
                    else:
                        processed[key].append(str(item))
            elif is_nan_or_none(value):
                processed[key] = None
            else:
                processed[key] = [str(value)]

        else:
            # Handle other columns
            if isinstance(value, (np.integer, np.floating)):
                processed[key] = value.item()
            elif isinstance(value, np.bool_):
                processed[key] = bool(value)
            elif is_nan_or_none(value):
                processed[key] = None
            elif isinstance(value, bytes):
                processed[key] = base64.b64encode(value).decode('utf-8')
            elif isinstance(value, np.ndarray):
                # Convert numpy array to list
                processed[key] = value.tolist()
            else:
                processed[key] = str(value)

    return processed


def convert_neurips_parquet_to_jsonl(input_file, output_file, compression=None):
    """
    Convert NeurIPS Parquet file to JSONL format.

    Args:
        input_file (str): Path to input Parquet file
        output_file (str): Path to output JSONL file
        compression (str, optional): Compression for output file
    """
    try:
        # Check if input file exists
        if not os.path.exists(input_file):
            print(f"Error: Input file '{input_file}' does not exist.")
            return False

        # Read Parquet file
        print(f"Reading Parquet file: {input_file}")
        df = pd.read_parquet(input_file)

        print(f"Data shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")

        # Show sample of data types and values
        print(f"\nSample data inspection:")
        for i in range(min(3, len(df))):
            print(f"\nRecord {i+1}:")
            row = df.iloc[i]
            for col in df.columns:
                value = row[col]
                if col == 'image' and isinstance(value, list) and len(value) > 0:
                    first_item = value[0]
                    if isinstance(first_item, bytes):
                        print(f"  {col}: List[{len(value)}] of bytes (first: {len(first_item)} bytes, starts with: {first_item[:20]!r}...)")
                    else:
                        print(f"  {col}: List[{len(value)}] of {type(first_item).__name__}")
                elif isinstance(value, list):
                    print(f"  {col}: List[{len(value)}] items")
                elif isinstance(value, bytes):
                    print(f"  {col}: bytes ({len(value)} bytes)")
                else:
                    print(f"  {col}: {type(value).__name__} = {repr(str(value)[:50])}")

        # Create output directory if needed
        output_dir = os.path.dirname(output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # Open output file
        if compression == 'gzip':
            import gzip
            f = gzip.open(output_file, 'wt', encoding='utf-8')
        elif compression == 'bz2':
            import bz2
            f = bz2.open(output_file, 'wt', encoding='utf-8')
        else:
            f = open(output_file, 'w', encoding='utf-8')

        record_count = 0
        with f:
            for idx, row in df.iterrows():
                # Convert row to dictionary
                record = row.to_dict()

                # Process the record for NeurIPS dataset
                processed_record = process_neurips_record(record)

                # Write as JSON line
                json_line = json.dumps(processed_record, ensure_ascii=False)
                f.write(json_line + '\n')

                record_count += 1

                # Show progress for first few rows
                if idx < 2:
                    # Create a truncated version for display
                    display_record = {}
                    for k, v in processed_record.items():
                        if k == 'image' and isinstance(v, list) and len(v) > 0:
                            # Show just the length for images
                            display_record[k] = f"List[{len(v)} images, first: {len(v[0]) if isinstance(v[0], str) else 'N/A'} chars]"
                        elif isinstance(v, list):
                            display_record[k] = f"List[{len(v)} items]"
                        elif isinstance(v, str) and len(v) > 50:
                            display_record[k] = v[:50] + "..."
                        else:
                            display_record[k] = v
                    print(f"Sample record {idx+1}: {json.dumps(display_record, ensure_ascii=False)}")

        print(f"\nSuccessfully converted {record_count} records")
        print(f"Output saved to: {output_file}")

        # Show file size
        if os.path.exists(output_file):
            size_bytes = os.path.getsize(output_file)
            size_mb = size_bytes / (1024 * 1024)
            print(f"Output file size: {size_mb:.2f} MB")

        return True

    except Exception as e:
        print(f"Error during conversion: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def batch_convert_neurips(input_pattern, output_dir, compression=None):
    """
    Convert multiple NeurIPS Parquet files.

    Args:
        input_pattern (str): Glob pattern for input files
        output_dir (str): Directory for output files
        compression (str, optional): Compression for output files
    """
    try:
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)

        # Find all matching files
        input_files = list(Path('.').glob(input_pattern))

        if not input_files:
            print(f"No files found matching pattern: {input_pattern}")
            return False

        print(f"Found {len(input_files)} files to convert:")
        for file in input_files:
            print(f"  - {file}")

        # Convert each file
        success_count = 0
        for input_file in input_files:
            output_file = Path(output_dir) / f"{input_file.stem}.jsonl"
            if compression:
                output_file = Path(output_dir) / f"{input_file.stem}.jsonl.{compression}"

            print(f"\n{'='*60}")
            print(f"Converting: {input_file} -> {output_file}")
            print(f"{'='*60}")
            if convert_neurips_parquet_to_jsonl(str(input_file), str(output_file), compression):
                success_count += 1

        print(f"\n{'='*60}")
        print(f"Batch conversion complete: {success_count}/{len(input_files)} files converted successfully")
        print(f"{'='*60}")
        return success_count == len(input_files)

    except Exception as e:
        print(f"Error during batch conversion: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Convert NeurIPS Parquet files to JSONL format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert single file
  python parquet_to_jsonl_with_images.py train-00000-of-00016.parquet output.jsonl

  # Convert with gzip compression
  python parquet_to_jsonl_with_images.py train-00000-of-00016.parquet output.jsonl.gz --compression gzip

  # Convert all training files
  python parquet_to_jsonl_with_images.py --batch "train-*.parquet" --output-dir train_jsonl

  # Convert all files
  python parquet_to_jsonl_with_images.py --batch "*.parquet" --output-dir all_jsonl

  # Show help
  python parquet_to_jsonl_with_images.py --help
        """
    )

    # Single file mode arguments
    parser.add_argument('input_file', nargs='?', help='Input Parquet file path')
    parser.add_argument('output_file', nargs='?', help='Output JSONL file path')

    # Batch mode arguments
    parser.add_argument('--batch', '-b', help='Glob pattern for batch conversion (e.g., "*.parquet")')
    parser.add_argument('--output-dir', '-o', default='jsonl_output', help='Output directory for batch conversion')

    # Conversion options
    parser.add_argument('--compression', '-c', choices=['gzip', 'bz2', 'xz', 'zstd'],
                       help='Compression for output file')

    # Info options
    parser.add_argument('--version', action='version', version='NeurIPS Parquet to JSONL Converter 1.0')

    args = parser.parse_args()

    # Check if we're in batch mode
    if args.batch:
        return batch_convert_neurips(args.batch, args.output_dir, args.compression)

    # Check if we have required arguments for single file mode
    if not args.input_file or not args.output_file:
        parser.print_help()
        print("\nError: Both input_file and output_file are required for single file conversion.")
        return False

    # Single file conversion
    return convert_neurips_parquet_to_jsonl(args.input_file, args.output_file, args.compression)


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)