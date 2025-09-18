#!/usr/bin/env python3

import pandas as pd
import os
from pathlib import Path
import re
from difflib import SequenceMatcher
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def normalize_directory_name(name):
    """Normalize directory names for comparison"""
    if pd.isna(name):
        return ""
    
    name = str(name).strip()
    
    # Handle (ST) and (SC) patterns - convert spaces to underscores
    name = re.sub(r'\s*\(\s*(ST|SC)\s*\)', r'_(\1)', name)
    
    # Replace multiple spaces/underscores with single underscore
    name = re.sub(r'[_\s]+', '_', name)
    
    # Remove trailing underscores
    name = name.strip('_')
    
    return name

def normalize_filename(filename):
    """Enhanced filename normalization"""
    if pd.isna(filename):
        return ""
    
    filename = str(filename).strip()
    
    # Remove .pdf extension
    if filename.lower().endswith('.pdf'):
        filename = filename[:-4]
    
    # Replace common separators with underscores
    filename = re.sub(r'[-\s\.]+', '_', filename)
    
    # Remove special characters except underscores and parentheses
    filename = re.sub(r'[^\w\(\)_]', '', filename)
    
    # Replace multiple underscores with single
    filename = re.sub(r'_+', '_', filename)
    
    # Remove leading/trailing underscores
    filename = filename.strip('_')
    
    return filename.lower()

def similarity_score(str1, str2):
    """Calculate similarity score between two strings"""
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()

def find_best_directory_match(excel_district, excel_constituency, actual_dirs):
    """Find the best matching directory using various strategies"""
    
    # Strategy 1: Direct match
    direct_path = f"{excel_district}/{excel_constituency}"
    if excel_district in actual_dirs and excel_constituency in actual_dirs[excel_district]:
        return direct_path
    
    # Strategy 2: Normalized match
    normalized_constituency = normalize_directory_name(excel_constituency)
    if excel_district in actual_dirs and normalized_constituency in actual_dirs[excel_district]:
        return f"{excel_district}/{normalized_constituency}"
    
    # Strategy 3: Check for (ST)/(SC) pattern fixes
    if excel_district in actual_dirs:
        for actual_const in actual_dirs[excel_district]:
            # Check if it's just a (ST)/(SC) spacing issue
            if normalize_directory_name(excel_constituency) == normalize_directory_name(actual_const):
                return f"{excel_district}/{actual_const}"
    
    # Strategy 4: Fuzzy matching
    if excel_district in actual_dirs:
        best_match = None
        best_score = 0.8  # Minimum threshold
        
        for actual_const in actual_dirs[excel_district]:
            score = similarity_score(excel_constituency, actual_const)
            if score > best_score:
                best_score = score
                best_match = actual_const
        
        if best_match:
            return f"{excel_district}/{best_match}"
    
    return None

def get_actual_directories():
    """Get all actual directories in the downloads folder"""
    downloads_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads")
    actual_dirs = {}
    
    if downloads_path.exists():
        for district_dir in downloads_path.iterdir():
            if district_dir.is_dir():
                district_name = district_dir.name
                actual_dirs[district_name] = []
                
                for constituency_dir in district_dir.iterdir():
                    if constituency_dir.is_dir():
                        actual_dirs[district_name].append(constituency_dir.name)
    
    return actual_dirs

def find_best_file_match(target_filename, available_files):
    """Find the best matching file using enhanced strategies"""
    
    if not available_files:
        return None, 0
    
    target_norm = normalize_filename(target_filename)
    
    # Strategy 1: Exact match (normalized)
    for file in available_files:
        if normalize_filename(file) == target_norm:
            return file, 1.0
    
    # Strategy 2: Target filename contained in PDF name
    best_match = None
    best_score = 0
    
    for file in available_files:
        file_norm = normalize_filename(file)
        
        # Check if target is contained in file
        if target_norm in file_norm:
            score = len(target_norm) / len(file_norm)
            if score > best_score and score > 0.3:
                best_score = score
                best_match = file
        
        # Check if file is contained in target
        elif file_norm in target_norm:
            score = len(file_norm) / len(target_norm)
            if score > best_score and score > 0.3:
                best_score = score
                best_match = file
        
        # Fuzzy matching
        else:
            score = similarity_score(target_norm, file_norm)
            if score > best_score and score > 0.6:
                best_score = score
                best_match = file
    
    return best_match, best_score

def main():
    """Enhanced file renaming with comprehensive directory and file matching"""
    
    print("🚀 Starting ULTIMATE directory mapping fix...")
    print("=" * 80)
    
    # Read Excel file
    df = pd.read_excel('/Users/amartyaanand/Desktop/scrap_f/polling_stations.xlsx')
    total_rows = len(df)
    
    # Get actual directory structure
    actual_dirs = get_actual_directories()
    
    # Statistics
    stats = {
        'files_renamed': 0,
        'files_already_renamed': 0,
        'files_not_found': 0,
        'directories_not_found': 0,
        'directories_fixed': 0,
        'errors': 0
    }
    
    print(f"Processing {total_rows} rows...")
    print("=" * 80)
    
    for index, row in df.iterrows():
        try:
            # Show progress
            if (index + 1) % 2000 == 0:
                print(f"Progress: {index + 1}/{total_rows} rows processed")
            
            # Extract data
            district = str(row['District']).strip() if pd.notna(row['District']) else ""
            constituency = str(row['Constituency']).strip() if pd.notna(row['Constituency']) else ""
            ps_no = str(row['PS No']).strip() if pd.notna(row['PS No']) else ""
            polling_station = str(row['Polling_Station_Name']).strip() if pd.notna(row['Polling_Station_Name']) else ""
            
            if not all([district, constituency, ps_no, polling_station]):
                continue
            
            # Find the best matching directory
            matched_dir = find_best_directory_match(district, constituency, actual_dirs)
            
            if not matched_dir:
                stats['directories_not_found'] += 1
                continue
            
            # If we found a directory match but it's different from Excel, count as fixed
            excel_path = f"{district}/{constituency}"
            if matched_dir != excel_path:
                stats['directories_fixed'] += 1
            
            # Construct full directory path
            full_dir_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads") / matched_dir
            
            if not full_dir_path.exists():
                stats['directories_not_found'] += 1
                continue
            
            # Get available files in directory
            available_files = [f.name for f in full_dir_path.iterdir() if f.is_file() and f.name.lower().endswith('.pdf')]
            
            if not available_files:
                stats['files_not_found'] += 1
                continue
            
            # Check if file is already renamed
            expected_filename = f"{ps_no}_{polling_station}.pdf"
            if expected_filename in available_files:
                stats['files_already_renamed'] += 1
                continue
            
            # Find best matching file
            best_file, match_score = find_best_file_match(polling_station, available_files)
            
            if not best_file:
                stats['files_not_found'] += 1
                continue
            
            # Perform rename
            old_path = full_dir_path / best_file
            new_path = full_dir_path / expected_filename
            
            try:
                os.rename(old_path, new_path)
                stats['files_renamed'] += 1
                
                # Log successful renames with match type
                if match_score == 1.0:
                    match_type = "exact"
                elif match_score > 0.7:
                    match_type = "high_confidence"
                elif match_score > 0.5:
                    match_type = "partial"
                else:
                    match_type = "fuzzy"
                
                logger.info(f"✓ Renamed ({match_type}): {best_file} → {expected_filename} [score_{match_score:.2f}]")
                
            except Exception as e:
                stats['errors'] += 1
                logger.error(f"✗ Error renaming {old_path}: {e}")
                
        except Exception as e:
            stats['errors'] += 1
            logger.error(f"✗ Error processing row {index}: {e}")
    
    # Final statistics
    print("\n" + "=" * 80)
    print("ULTIMATE DIRECTORY MAPPING FIX RESULTS:")
    print("=" * 80)
    print(f"Total rows processed: {total_rows}")
    print(f"Files successfully renamed: {stats['files_renamed']}")
    print(f"Files already renamed: {stats['files_already_renamed']}")
    print(f"Files not found: {stats['files_not_found']}")
    print(f"Directories not found: {stats['directories_not_found']}")
    print(f"Directory mappings fixed: {stats['directories_fixed']}")
    print(f"Errors encountered: {stats['errors']}")
    print("=" * 80)
    
    # Calculate success rate
    total_processed = stats['files_renamed'] + stats['files_already_renamed']
    success_rate = (total_processed / total_rows) * 100 if total_rows > 0 else 0
    
    improvement = stats['files_renamed'] + stats['directories_fixed']
    print(f"🎉 Total improvement: {improvement} additional files/directories processed!")
    print(f"📊 Success rate: {success_rate:.1f}% ({total_processed}/{total_rows})")
    
    remaining_issues = stats['directories_not_found'] + stats['files_not_found']
    print(f"🔍 Remaining issues: {remaining_issues}")
    
    if stats['directories_not_found'] > 0:
        print(f"   - Directories not found: {stats['directories_not_found']}")
    if stats['files_not_found'] > 0:
        print(f"   - Files not found: {stats['files_not_found']}")
    
    print("\n✅ Ultimate directory mapping fix completed!")

if __name__ == "__main__":
    main()
