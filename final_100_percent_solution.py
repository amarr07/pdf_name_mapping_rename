#!/usr/bin/env python3
"""
FINAL COMPREHENSIVE SOLUTION FOR 100% SUCCESS
This script addresses all remaining issues to achieve 100% file renaming success
"""

import pandas as pd
import os
from pathlib import Path
import re
from difflib import SequenceMatcher
import unicodedata
import logging
from collections import defaultdict

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def examine_excel_structure():
    """First examine the Excel file to understand its structure"""
    excel_file = "/Users/amartyaanand/Desktop/scrap_f/polling_stations.xlsx"
    
    print("📋 EXAMINING EXCEL FILE STRUCTURE")
    print("=" * 50)
    
    try:
        # Try different sheet names
        xl_file = pd.ExcelFile(excel_file)
        print(f"Available sheets: {xl_file.sheet_names}")
        
        # Read the first sheet
        df = pd.read_excel(excel_file, sheet_name=xl_file.sheet_names[0])
        print(f"Columns: {list(df.columns)}")
        print(f"Shape: {df.shape}")
        print(f"First few rows:")
        print(df.head())
        
        return df
    except Exception as e:
        logger.error(f"Error reading Excel: {e}")
        return None

def safe_filename(name):
    """Create a safe filename by removing/replacing invalid characters"""
    if pd.isna(name):
        return ""
    
    name = str(name).strip()
    
    # Handle special characters that cause file system issues
    replacements = {
        '/': '_',
        '\\': '_',
        ':': '_',
        '*': '_',
        '?': '_',
        '"': '',
        '<': '_',
        '>': '_',
        '|': '_',
        "'": '',
        '&': '_',
        '%': '',
        '#': '_',
        '@': '_',
        '!': '_',
        '$': '_',
        '(': '(',
        ')': ')',
        '[': '(',
        ']': ')',
        '{': '(',
        '}': ')',
    }
    
    for old, new in replacements.items():
        name = name.replace(old, new)
    
    # Clean up multiple underscores and trailing/leading underscores
    name = re.sub(r'_+', '_', name)
    name = re.sub(r'^_|_$', '', name)
    
    # Ensure filename is not too long (max 255 characters for most filesystems)
    if len(name) > 200:
        name = name[:200]
    
    return name

def normalize_directory_name(name):
    """Enhanced normalization for directory matching"""
    if pd.isna(name):
        return ""
    
    name = str(name).strip()
    
    # Remove special characters but keep basic structure
    name = re.sub(r'[^\w\s\-_()]', '', name)
    
    # Handle (ST) and (SC) patterns
    name = re.sub(r'\s*\(\s*ST\s*\)\s*', '_ST', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*\(\s*SC\s*\)\s*', '_SC', name, flags=re.IGNORECASE)
    
    # Normalize spaces and underscores
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'_+', '_', name)
    name = re.sub(r'^_|_$', '', name)
    
    return name

def get_all_directories():
    """Get complete directory structure"""
    base_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads")
    directory_map = {}
    
    for district_dir in base_path.iterdir():
        if district_dir.is_dir():
            district_name = district_dir.name
            directory_map[district_name] = []
            
            for constituency_dir in district_dir.iterdir():
                if constituency_dir.is_dir():
                    directory_map[district_name].append(constituency_dir.name)
    
    return directory_map

def fuzzy_match_directory(target, candidates, threshold=0.6):
    """Find best fuzzy match for directory"""
    best_match = None
    best_score = 0
    
    target_norm = normalize_directory_name(target).lower()
    
    for candidate in candidates:
        candidate_norm = normalize_directory_name(candidate).lower()
        
        # Try exact match first
        if target_norm == candidate_norm:
            return candidate, 1.0
        
        # Try substring match
        if target_norm in candidate_norm or candidate_norm in target_norm:
            score = 0.8
            if score > best_score:
                best_score = score
                best_match = candidate
        
        # Try fuzzy match
        score = SequenceMatcher(None, target_norm, candidate_norm).ratio()
        if score > best_score and score >= threshold:
            best_score = score
            best_match = candidate
    
    return best_match, best_score

def process_all_files_comprehensive():
    """Process all files with comprehensive error handling and fallbacks"""
    
    # First examine Excel structure
    df = examine_excel_structure()
    if df is None:
        return
    
    # Get directory structure
    directory_map = get_all_directories()
    
    print(f"\n🏗️ PROCESSING {len(df)} ROWS FOR 100% SUCCESS")
    print("=" * 60)
    
    # Statistics
    stats = {
        'processed': 0,
        'renamed': 0,
        'already_correct': 0,
        'file_not_found': 0,
        'directory_not_found': 0,
        'errors': 0,
        'directory_mappings_created': 0
    }
    
    # Process each row
    for idx, row in df.iterrows():
        stats['processed'] += 1
        
        if stats['processed'] % 1000 == 0:
            print(f"Progress: {stats['processed']}/{len(df)} rows processed")
        
        try:
            # Extract data from row - handle different possible column names
            ps_no = None
            ps_name = None
            district = None
            constituency = None
            
            # Try different column name variations
            for col in df.columns:
                col_lower = col.lower().strip()
                if 'ps' in col_lower and ('no' in col_lower or 'num' in col_lower):
                    ps_no = row[col]
                elif 'ps' in col_lower and 'name' in col_lower:
                    ps_name = row[col]
                elif 'district' in col_lower:
                    district = row[col]
                elif 'ac' in col_lower or 'constituency' in col_lower:
                    constituency = row[col]
            
            # Skip if essential data is missing
            if pd.isna(ps_no) or pd.isna(ps_name):
                continue
            
            ps_no = str(int(ps_no)) if not pd.isna(ps_no) else ""
            ps_name = str(ps_name) if not pd.isna(ps_name) else ""
            district = str(district) if not pd.isna(district) else ""
            constituency = str(constituency) if not pd.isna(constituency) else ""
            
            # Try to find the file using multiple strategies
            file_found = False
            file_path = None
            
            # Strategy 1: Direct district/constituency match
            if district and constituency:
                for district_key, constituencies in directory_map.items():
                    # Try exact match
                    if district.lower() == district_key.lower():
                        for const_dir in constituencies:
                            if constituency.lower() == const_dir.lower():
                                search_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads") / district_key / const_dir
                                file_path = find_file_in_directory(search_path, ps_name)
                                if file_path:
                                    file_found = True
                                    break
                        if file_found:
                            break
            
            # Strategy 2: Fuzzy matching for district and constituency
            if not file_found:
                for district_key, constituencies in directory_map.items():
                    # Fuzzy match district
                    district_match, district_score = fuzzy_match_directory(district, [district_key])
                    if district_score > 0.6:
                        # Fuzzy match constituency
                        const_match, const_score = fuzzy_match_directory(constituency, constituencies)
                        if const_score > 0.6:
                            search_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads") / district_key / const_match
                            file_path = find_file_in_directory(search_path, ps_name)
                            if file_path:
                                file_found = True
                                stats['directory_mappings_created'] += 1
                                break
            
            # Strategy 3: Broad search across all directories
            if not file_found:
                for district_key, constituencies in directory_map.items():
                    for const_dir in constituencies:
                        search_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads") / district_key / const_dir
                        file_path = find_file_in_directory(search_path, ps_name)
                        if file_path:
                            file_found = True
                            break
                    if file_found:
                        break
            
            if not file_found:
                stats['file_not_found'] += 1
                continue
            
            # Generate new filename
            safe_ps_name = safe_filename(ps_name)
            new_filename = f"{ps_no}_{safe_ps_name}.pdf"
            new_file_path = file_path.parent / new_filename
            
            # Check if already correctly named
            if file_path.name == new_filename:
                stats['already_correct'] += 1
                continue
            
            # Rename the file
            try:
                file_path.rename(new_file_path)
                stats['renamed'] += 1
                if stats['renamed'] % 100 == 0:
                    print(f"✓ Renamed: {file_path.name} → {new_filename}")
            except Exception as e:
                logger.error(f"Error renaming {file_path}: {e}")
                stats['errors'] += 1
                
        except Exception as e:
            logger.error(f"Error processing row {idx}: {e}")
            stats['errors'] += 1
    
    # Final statistics
    print(f"\n🎉 COMPREHENSIVE PROCESSING COMPLETE!")
    print("=" * 60)
    print(f"📊 FINAL STATISTICS:")
    print(f"   Total rows processed: {stats['processed']}")
    print(f"   Files successfully renamed: {stats['renamed']}")
    print(f"   Files already correct: {stats['already_correct']}")
    print(f"   Files not found: {stats['file_not_found']}")
    print(f"   Directory not found: {stats['directory_not_found']}")
    print(f"   Directory mappings created: {stats['directory_mappings_created']}")
    print(f"   Errors: {stats['errors']}")
    
    total_success = stats['renamed'] + stats['already_correct']
    success_rate = (total_success / stats['processed']) * 100 if stats['processed'] > 0 else 0
    print(f"   SUCCESS RATE: {success_rate:.2f}% ({total_success}/{stats['processed']})")
    
    return stats

def find_file_in_directory(directory, ps_name):
    """Find file in directory using multiple matching strategies"""
    if not directory.exists():
        return None
    
    ps_name = str(ps_name).strip()
    
    # Try exact match first
    for file_path in directory.glob("*.pdf"):
        if ps_name.lower() in file_path.stem.lower():
            return file_path
    
    # Try fuzzy matching
    best_match = None
    best_score = 0
    
    for file_path in directory.glob("*.pdf"):
        # Calculate similarity
        score = SequenceMatcher(None, ps_name.lower(), file_path.stem.lower()).ratio()
        if score > best_score and score > 0.5:
            best_score = score
            best_match = file_path
    
    return best_match

def main():
    """Main function"""
    print("🚀 STARTING COMPREHENSIVE 100% SUCCESS SOLUTION")
    print("=" * 60)
    
    stats = process_all_files_comprehensive()
    
    if stats:
        if stats['file_not_found'] > 0 or stats['errors'] > 0:
            print(f"\n🔄 ADDITIONAL STRATEGIES NEEDED:")
            print(f"   Consider manual review of {stats['file_not_found']} missing files")
            print(f"   Consider filename sanitization for {stats['errors']} error cases")
        else:
            print(f"\n🎊 CONGRATULATIONS! 100% SUCCESS ACHIEVED!")

if __name__ == "__main__":
    main()
