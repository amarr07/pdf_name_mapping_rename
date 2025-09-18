#!/usr/bin/env python3
"""
Enhanced script to rename PDF files with improved directory and filename matching
"""
import pandas as pd
import os
import re
from pathlib import Path

def normalize_directory_name(name):
    """
    Normalize directory names by replacing spaces with underscores
    """
    return name.replace(' ', '_').replace('-', '_')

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
            if len(intersection) >= 2:  # At least 2 matching words
                jaccard_score = len(intersection) / len(target_words.union(pdf_words))
                word_matches.append((pdf_file, jaccard_score, len(intersection)))
    
    if word_matches:
        # Sort by number of matching words first, then by Jaccard score
        word_matches.sort(key=lambda x: (x[2], x[1]), reverse=True)
        return word_matches[0][0], f"word_match_{word_matches[0][2]}_words_score_{word_matches[0][1]:.2f}"
    
    # Strategy 5: Partial keyword matching for common terms
    important_keywords = ['school', 'club', 'college', 'high', 'primary', 'middle', 'staff', 'labour', 'hindi', 'english']
    
    target_keywords = [word for word in normalized_target.split('_') if word in important_keywords]
    if target_keywords:
        keyword_matches = []
        for pdf_file in pdf_files:
            normalized_pdf = normalize_filename(pdf_file)
            pdf_keywords = [word for word in normalized_pdf.split('_') if word in important_keywords]
            
            if pdf_keywords:
                common_keywords = set(target_keywords).intersection(set(pdf_keywords))
                if common_keywords:
                    score = len(common_keywords) / max(len(target_keywords), len(pdf_keywords))
                    keyword_matches.append((pdf_file, score, len(common_keywords)))
        
        if keyword_matches:
            keyword_matches.sort(key=lambda x: (x[2], x[1]), reverse=True)
            return keyword_matches[0][0], f"keyword_match_{keyword_matches[0][2]}_keywords_score_{keyword_matches[0][1]:.2f}"
    
    return None, "no_match_found"

def find_directory_path(district, constituency):
    """
    Find the correct directory path, handling different naming conventions
    """
    base_path = os.path.join('downloads', district)
    
    if not os.path.exists(base_path):
        return None
    
    # Try exact match first
    exact_path = os.path.join(base_path, constituency)
    if os.path.exists(exact_path):
        return exact_path
    
    # Try with underscores
    underscore_path = os.path.join(base_path, normalize_directory_name(constituency))
    if os.path.exists(underscore_path):
        return underscore_path
    
    # Try to find similar directory names
    try:
        available_dirs = [d for d in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, d))]
        normalized_constituency = normalize_directory_name(constituency).lower()
        
        for dir_name in available_dirs:
            if normalize_directory_name(dir_name).lower() == normalized_constituency:
                return os.path.join(base_path, dir_name)
        
        # Try partial matching
        for dir_name in available_dirs:
            if normalized_constituency in normalize_directory_name(dir_name).lower() or \
               normalize_directory_name(dir_name).lower() in normalized_constituency:
                return os.path.join(base_path, dir_name)
    except:
        pass
    
    return None

def rename_pdf_files_enhanced():
    """
    Enhanced main function to rename PDF files
    """
    try:
        # Read the Excel file
        print("Reading Excel file...")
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
        
        # Process each row
        for index, row in df.iterrows():
            district = str(row['District']).strip()
            constituency = str(row['Constituency']).strip()
            ps_no = str(row['PS No']).strip()
            polling_station_name = str(row['Polling_Station_Name']).strip()
            
            try:
                # Find correct directory path
                directory_path = find_directory_path(district, constituency)
                
                if directory_path is None:
                    print(f"⚠️  Directory not found for: {district}/{constituency}")
                    directory_not_found += 1
                    continue
                
                # Find matching PDF with enhanced algorithm
                matching_pdf, match_reason = find_matching_pdf_enhanced(directory_path, polling_station_name)
                
                if matching_pdf is None:
                    print(f"⚠️  No matching PDF found for row {index + 1}")
                    print(f"    Path: {directory_path}")
                    print(f"    Expected: {polling_station_name}")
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
                    print(f"⚠️  Target filename already exists: {new_filename}")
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
                if (index + 1) % 500 == 0:
                    print(f"Progress: {index + 1}/{total_files} rows processed")
                
            except Exception as e:
                print(f"❌ ERROR processing row {index + 1}: {e}")
                error_count += 1
                continue
        
        # Print final statistics
        print("\n" + "="*70)
        print("ENHANCED RENAMING STATISTICS:")
        print(f"Total rows processed: {total_files}")
        print(f"Files successfully renamed: {renamed_count}")
        print(f"  - New fuzzy matches found: {new_matches_found}")
        print(f"Files already renamed: {already_renamed_count}")
        print(f"Files not found: {not_found_count}")
        print(f"Directories not found: {directory_not_found}")
        print(f"Errors encountered: {error_count}")
        print("="*70)
        
        improvement = new_matches_found
        print(f"\n🎉 Improvement: Found {improvement} additional matches using enhanced algorithms!")
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Starting enhanced PDF file renaming process...")
    print("This script uses improved directory and filename matching algorithms.")
    print("-" * 70)
    
    success = rename_pdf_files_enhanced()
    
    if success:
        print("\n✅ Enhanced process completed!")
    else:
        print("\n❌ Process completed with errors!")
