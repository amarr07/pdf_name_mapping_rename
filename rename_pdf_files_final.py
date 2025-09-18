#!/usr/bin/env python3
"""
Final enhanced script to handle all directory naming patterns including (ST) and (SC) conversions
"""
import pandas as pd
import os
import re
from pathlib import Path

def normalize_directory_name(name):
    """
    Enhanced normalize directory names by handling (ST), (SC) patterns and other variations
    """
    # Handle (ST) and (SC) patterns
    name = name.replace(' (ST)', '_ST')
    name = name.replace(' (SC)', '_SC')
    name = name.replace('(ST)', '_ST')
    name = name.replace('(SC)', '_SC')
    
    # Handle spaces
    name = name.replace(' ', '_')
    name = name.replace('-', '_')
    
    return name

def normalize_filename(filename):
    """
    Enhanced normalize filename for comparison
    """
    # Remove extension if present
    if filename.endswith('.pdf'):
        filename = filename[:-4]
    
    # Convert to lowercase
    normalized = filename.lower()
    
    # Replace various separators and special chars
    normalized = re.sub(r'[_\s\-\.()]+', '_', normalized)
    
    # Remove other special characters but keep numbers and letters
    normalized = re.sub(r'[^a-z0-9_]', '_', normalized)
    
    # Multiple underscores to single
    normalized = re.sub(r'_+', '_', normalized)
    
    # Remove leading/trailing underscores
    normalized = normalized.strip('_')
    
    return normalized

def find_matching_pdf_enhanced(directory_path, polling_station_name):
    """
    Enhanced PDF matching with multiple strategies
    """
    if not os.path.exists(directory_path):
        return None, "Directory not found"
    
    normalized_target = normalize_filename(polling_station_name)
    pdf_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.pdf')]
    
    # Strategy 1: Exact match
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        if normalized_pdf == normalized_target:
            return pdf_file, "exact_match"
    
    # Strategy 2: Target contained in PDF
    best_matches = []
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        if normalized_target in normalized_pdf:
            score = len(normalized_target) / len(normalized_pdf)
            best_matches.append((pdf_file, score, "target_in_pdf"))
    
    if best_matches:
        best_matches.sort(key=lambda x: x[1], reverse=True)
        return best_matches[0][0], f"target_in_pdf_score_{best_matches[0][1]:.2f}"
    
    # Strategy 3: PDF contained in target
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        if normalized_pdf in normalized_target and len(normalized_pdf) > 5:
            score = len(normalized_pdf) / len(normalized_target)
            best_matches.append((pdf_file, score, "pdf_in_target"))
    
    if best_matches:
        best_matches.sort(key=lambda x: x[1], reverse=True)
        return best_matches[0][0], f"pdf_in_target_score_{best_matches[0][1]:.2f}"
    
    # Strategy 4: Word-based fuzzy matching
    target_words = set(normalized_target.split('_'))
    target_words = {word for word in target_words if len(word) > 2}
    
    if not target_words:
        return None, "no_meaningful_words"
    
    word_matches = []
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        pdf_words = set(normalized_pdf.split('_'))
        pdf_words = {word for word in pdf_words if len(word) > 2}
        
        if pdf_words:
            intersection = target_words.intersection(pdf_words)
            if len(intersection) >= 2:
                jaccard_score = len(intersection) / len(target_words.union(pdf_words))
                word_matches.append((pdf_file, jaccard_score, len(intersection)))
    
    if word_matches:
        word_matches.sort(key=lambda x: (x[2], x[1]), reverse=True)
        return word_matches[0][0], f"word_match_{word_matches[0][2]}_words_score_{word_matches[0][1]:.2f}"
    
    return None, "no_match_found"

def find_directory_path_enhanced(district, constituency):
    """
    Enhanced directory path finding with multiple naming convention strategies
    """
    base_path = os.path.join('downloads', district)
    
    if not os.path.exists(base_path):
        return None
    
    # Strategy 1: Try exact match first
    exact_path = os.path.join(base_path, constituency)
    if os.path.exists(exact_path):
        return exact_path
    
    # Strategy 2: Try with (ST)/(SC) converted to _ST/_SC
    normalized_constituency = normalize_directory_name(constituency)
    normalized_path = os.path.join(base_path, normalized_constituency)
    if os.path.exists(normalized_path):
        return normalized_path
    
    # Strategy 3: Try to find similar directory names
    try:
        available_dirs = [d for d in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, d))]
        
        # Exact normalized match
        for dir_name in available_dirs:
            if normalize_directory_name(dir_name).lower() == normalized_constituency.lower():
                return os.path.join(base_path, dir_name)
        
        # Partial matching
        for dir_name in available_dirs:
            normalized_dir = normalize_directory_name(dir_name).lower()
            if normalized_constituency.lower() in normalized_dir or \
               normalized_dir in normalized_constituency.lower():
                return os.path.join(base_path, dir_name)
        
        # Try without (ST)/(SC) suffixes
        constituency_clean = constituency.replace(' (ST)', '').replace(' (SC)', '').replace('(ST)', '').replace('(SC)', '').strip()
        for dir_name in available_dirs:
            if constituency_clean.lower() in dir_name.lower() or \
               dir_name.lower() in constituency_clean.lower():
                return os.path.join(base_path, dir_name)
                
    except Exception as e:
        print(f"Error processing directory {base_path}: {e}")
    
    return None

def rename_pdf_files_final():
    """
    Final enhanced main function to rename PDF files with comprehensive directory matching
    """
    try:
        # Read the Excel file
        print("Reading updated Excel file...")
        df = pd.read_excel('polling_stations.xlsx')
        print(f"Found {len(df)} rows in Excel file")
        
        # Statistics
        total_files = len(df)
        renamed_count = 0
        not_found_count = 0
        already_renamed_count = 0
        error_count = 0
        directory_not_found = 0
        new_matches_found = 0
        directories_fixed = 0
        
        # Track directory mapping for debugging
        directory_mappings = {}
        failed_directories = set()
        
        # Process each row
        for index, row in df.iterrows():
            district = str(row['District']).strip()
            constituency = str(row['Constituency']).strip()
            ps_no = str(row['PS No']).strip()
            polling_station_name = str(row['Polling_Station_Name']).strip()
            
            try:
                # Find correct directory path with enhanced matching
                directory_path = find_directory_path_enhanced(district, constituency)
                
                if directory_path is None:
                    failed_key = f"{district}/{constituency}"
                    if failed_key not in failed_directories:
                        failed_directories.add(failed_key)
                        if index < 100:  # Show first 100 failed directories for debugging
                            print(f"⚠️  Directory not found: {failed_key}")
                    directory_not_found += 1
                    continue
                
                # Track successful directory mappings
                mapping_key = f"{district}/{constituency}"
                actual_path = directory_path.replace('downloads/', '')
                if mapping_key not in directory_mappings:
                    directory_mappings[mapping_key] = actual_path
                    if mapping_key != actual_path:
                        directories_fixed += 1
                        if directories_fixed <= 20:  # Show first 20 directory fixes
                            print(f"✓ Directory mapped: {mapping_key} → {actual_path}")
                
                # Find matching PDF with enhanced algorithm
                matching_pdf, match_reason = find_matching_pdf_enhanced(directory_path, polling_station_name)
                
                if matching_pdf is None:
                    not_found_count += 1
                    continue
                
                # Check if already renamed
                if matching_pdf.startswith(f"{ps_no}_"):
                    already_renamed_count += 1
                    continue
                
                # Create new filename
                new_filename = f"{ps_no}_{matching_pdf}"
                old_path = os.path.join(directory_path, matching_pdf)
                new_path = os.path.join(directory_path, new_filename)
                
                # Check if target filename already exists
                if os.path.exists(new_path):
                    error_count += 1
                    continue
                
                # Rename the file
                os.rename(old_path, new_path)
                
                # Show different types of matches
                if "exact_match" in match_reason:
                    print(f"✓ Renamed (exact): {matching_pdf} → {new_filename}")
                elif "target_in_pdf" in match_reason or "pdf_in_target" in match_reason:
                    print(f"✓ Renamed (partial): {matching_pdf} → {new_filename} [{match_reason}]")
                else:
                    print(f"✓ Renamed (fuzzy): {matching_pdf} → {new_filename} [{match_reason}]")
                    new_matches_found += 1
                
                renamed_count += 1
                
                # Progress update
                if (index + 1) % 1000 == 0:
                    print(f"Progress: {index + 1}/{total_files} rows processed")
                
            except Exception as e:
                print(f"❌ ERROR processing row {index + 1}: {e}")
                error_count += 1
                continue
        
        # Print final statistics
        print("\n" + "="*80)
        print("FINAL ENHANCED RENAMING STATISTICS:")
        print(f"Total rows processed: {total_files}")
        print(f"Files successfully renamed: {renamed_count}")
        print(f"  - New fuzzy matches found: {new_matches_found}")
        print(f"Files already renamed: {already_renamed_count}")
        print(f"Files not found: {not_found_count}")
        print(f"Directories not found: {directory_not_found}")
        print(f"Directory mappings fixed: {directories_fixed}")
        print(f"Errors encountered: {error_count}")
        print("="*80)
        
        # Show sample directory mappings
        if directory_mappings:
            print(f"\nSample directory mappings ({len(directory_mappings)} total):")
            for i, (excel_path, actual_path) in enumerate(list(directory_mappings.items())[:10]):
                if excel_path != actual_path:
                    print(f"  {excel_path} → {actual_path}")
        
        improvement = renamed_count + directories_fixed
        print(f"\n🎉 Total improvement: {improvement} additional files/directories processed!")
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Starting FINAL enhanced PDF file renaming process...")
    print("This script handles (ST), (SC) directory naming and other conventions.")
    print("-" * 80)
    
    success = rename_pdf_files_final()
    
    if success:
        print("\n✅ Final enhanced process completed!")
    else:
        print("\n❌ Process completed with errors!")
