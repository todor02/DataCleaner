#!/usr/bin/env python3

from __future__ import annotations
import os
import argparse
import pandas as pd
import yaml

def load_default_config():
    # Load default config from the same directory as this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return load_config(os.path.join(script_dir, 'config.yaml'))


def load_config(file_path):
    with open(file_path, 'r') as file:
        config = yaml.safe_load(file)
    return config

def load_and_convert_file(file_path, output_path=None):
    """
    Load file and convert to XLSX, combining with existing data if output file exists
    """
    _, ext = os.path.splitext(file_path)
    
    # Load the input file
    if ext == '.csv':
        df_new = pd.read_csv(file_path)
    elif ext == '.xlsx':
        df_new = pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")
    
    # Determine output path if not provided
    if output_path is None:
        output_path = os.path.splitext(file_path)[0] + '_processed.xlsx'

    
    return df_new, output_path

def process_data(data_frame, config, output_path):
    df_input = data_frame.copy()
    df_input = _normalise_columns(df_input, config)
    df_input = _filter_columns(df_input, config)
    df_input = _add_classification(df_input, config)
    df_input = _standardize_dates(df_input)
    df_input = _clean_dataframe(df_input)

    if os.path.exists(output_path):
        print(f"Existing file found: {output_path}. Combining data...")
        df_existing = pd.read_excel(output_path)
        df_existing = _normalise_columns(df_existing, config)
        df_existing = _filter_columns(df_existing, config)  # Added missing filter
        df_existing = _add_classification(df_existing, config)
        df_existing = _standardize_dates(df_existing)
        df_existing = _clean_dataframe(df_existing)
        
        # Use only columns that exist in the DataFrame
        debug_cols = [col for col in ['record_id', 'date', 'description', 'address', 'contractor', 'valuation', 'fees'] 
                     if col in df_input.columns]

        # Use concat instead of merge
        final_df = pd.concat([df_existing, df_input], ignore_index=True)
        # Use only columns that exist in the DataFrame
        debug_cols = [col for col in ['record_id', 'date', 'description', 'address', 'contractor', 'valuation', 'fees'] 
                     if col in df_input.columns]
        
        final_df = final_df.dropna(how='all')
        subset_cols = [col for col in ['record_id', 'date', 'description', 'address',
                                         'contractor', 'valuation', 'fees']
                       if col in final_df.columns]

        # Drop duplicates based on all columns except classification
        final_df = final_df.drop_duplicates(
            subset=subset_cols,
            keep='first', 
            ignore_index=True
        )

        final_df.to_excel(output_path, index=False)
    else:
        print(f"Creating new file: {output_path}")
        final_df = df_input
        final_df.to_excel(output_path, index=False)
    
    return final_df

def program_process(input_file, config, output_path=None):
    """
    Complete workflow: load, convert, combine, process, deduplicate and save
    """
    df_combined, final_output_path = load_and_convert_file(input_file, output_path)
    df_processed = process_data(df_combined, config, final_output_path)
    return df_processed 

# Helper Functions:


def _clean_dataframe(df):
    """Remove rows that are mostly empty"""
    # Remove rows where all values are NaN
    df = df.dropna(how='all')
    
    # Remove rows where essential columns are empty
    essential_cols = ['record_id', 'date', 'description']
    for col in essential_cols:
        if col in df.columns:
            df = df[df[col].notna()]
    
    return df

def _standardize_dates(df):
    """Convert all date columns to consistent format"""
    df = df.copy()
    if 'date' in df.columns:
        # Convert to datetime, then format consistently
        df['date'] = pd.to_datetime(df['date'], errors='coerce').dt.strftime('%Y-%m-%d')
    return df

def _normalise_columns(df, config):
    """Lower-case, strip, rename columns according to config."""
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    # build a lower-case mapping once
    header_map = {k.lower(): v for k, v in config["header_mappings"].items()}

    # only keep keys that exist in the current DataFrame
    rename_map = {col: header_map[col] for col in df.columns if col in header_map}

    return df.rename(columns=rename_map)

def _filter_columns(df, config):
    """Keep only columns listed in config['keep_columns'] that exist."""
    keep = [c for c in config["keep_columns"] if c in df.columns]
    return df[keep].reset_index(drop=True)

def _classify_description(classification_config, description):
    """
    Classify description based on keywords in classification config
    """
    for category, keywords in classification_config.items():
        if any(keyword in description.lower() for keyword in keywords):
            return category
    return "unknown"

def _add_classification(df, config):
    """Add 'classification' based on description."""
    df = df.copy()
    if "description" in df.columns:
        df["classification"] = df["description"].apply(
            lambda x: _classify_description(config["classification"], str(x))
        )
    else:
        df["classification"] = "unknown"
    return df

def main():
    parser = argparse.ArgumentParser(
        description="Local Document cleaner, classifier and combiner for CSV and/or XLSX files",
        epilog="""Examples:
            datacleaner document_path_and_name.csv_or_xlsx                                              
            # Cleans and classifies document and saves it as an .xlsx file

            datacleaner -i document_path_and_name.csv document_path_and_name.xlsx -o custom_name.xlsx   
            # Cleans, classifies and combines documents and saves them as an custom_name.xlsx file

            datacleaner document_path_and_name.csv_or_xlsx -o custom_name.xlsx                          
            # Cleans and classifies document and saves it as an custom_name.xlsx file

            datacleaner document_path_and_name.csv_or_xlsx -c custom_config.yaml                        
            # Cleans and classifies document based on custom config file and saves it as an .xlsx file
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('input', nargs='?', help='Input file to process (.csv, .xlsx)')
    parser.add_argument('-i', '--inputs', nargs='*', help='Input files to process (.csv, .xlsx)')
    parser.add_argument('-o', '--output', help='Output file path (optional, defaults to PATH/INPUT_FILE_NAME_processed.xlsx)')
    parser.add_argument('-c', '--config', help='Use custom config file(PATH/CONFIG_NAME.yaml of the configuration file)', default=None)
    parser.add_argument('--list-default-config', action='store_true', help='List default configuration')

    args = parser.parse_args()

    # Load configuration - use default unless -c/--config is provided
    if args.config:
        print(f"Loading custom configuration from: {args.config}")
        config = load_config(args.config)
    else:
        print("Using default configuration")
        config = load_default_config()

    if args.list_default_config:
        print("Full configuration:")
        print("Header mappings:")
        for original, mapped in config['header_mappings'].items():
            print(f"  {original} -> {mapped}")

        print("\nKeep columns:")
        for column in config['keep_columns']:
            print(f"  - {column}")

        print("\nClassification:")
        for category, keywords in config['classification'].items():
            print(f"  Category: {category}")
            for keyword in keywords:
                print(f"    - {keyword}")
        return 0

    # Multiple input files with a single output
    if args.inputs:
        output_path = args.output or "combined_output.xlsx"
        print(f"Processing {len(args.inputs)} input files...")
        for i, input_file in enumerate(args.inputs, 1):
            print(f"\nProcessing file {i}/{len(args.inputs)}: {input_file}")
            program_process(input_file, config, output_path)
        print(f"\nAll files processed successfully. Final output: '{output_path}'")
        return 0

    # Single input file with optional output
    if args.input:
        output_path = args.output or os.path.splitext(args.input)[0] + '_processed.xlsx'
        print(f"Processing single file: {args.input}")
        program_process(args.input, config, output_path)
        print(f"File processed successfully. Output: '{output_path}'")
        return 0


    
    # No input provided
    parser.print_help()
    return 1

if __name__ == "__main__":
    exit(main())
