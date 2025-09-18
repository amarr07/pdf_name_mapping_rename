#!/usr/bin/env python3
"""
Script to analyze the files that were not found and improve the matching algorithm
"""
import pandas as pd
import os
import re
from pathlib import Path

def normalize_filename(filename):
    """
    Enhanced normalize filename for comparison
    """
    # Remove extension if present
    if filename.endswith('.pdf'):
        filename = filename[:-4]
    
    # Convert to lowercase
    normalized = filename.lower()
    
    # Replace various separators with underscores
    normalized = re.sub(r'[_\s\-\.]+', '_', normalized)
    
    # Remove special characters but keep numbers and letters
    normalized = re.sub(r'[^a-z0-9_]', '_', normalized)
    
    # Multiple underscores to single
    normalized = re.sub(r'_+', '_', normalized)
    
    # Remove leading/trailing underscores
    normalized = normalized.strip('_')
    
    return normalized

def find_matching_pdf_enhanced(directory_path, polling_station_name, debug=False):
    """
    Enhanced PDF matching with multiple strategies
    """
    if not os.path.exists(directory_path):
        return None, "Directory not found"
    
    normalized_target = normalize_filename(polling_station_name)
    pdf_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.pdf')]
    
    if debug:
        print(f"Looking for: '{normalized_target}' in {len(pdf_files)} files")
    
    # Strategy 1: Exact match
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        if normalized_pdf == normalized_target:
            return pdf_file, "exact_match"
    
    # Strategy 2: Target contained in PDF (high confidence)
    best_matches = []
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        if normalized_target in normalized_pdf:
            score = len(normalized_target) / len(normalized_pdf)
            best_matches.append((pdf_file, score, "target_in_pdf"))
    
    if best_matches:
        # Sort by score (higher is better for this strategy)
        best_matches.sort(key=lambda x: x[1], reverse=True)
        return best_matches[0][0], f"target_in_pdf_score_{best_matches[0][1]:.2f}"
    
    # Strategy 3: PDF contained in target (lower confidence)
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        if normalized_pdf in normalized_target and len(normalized_pdf) > 5:  # Avoid very short matches
            score = len(normalized_pdf) / len(normalized_target)
            best_matches.append((pdf_file, score, "pdf_in_target"))
    
    if best_matches:
        # Sort by score (higher is better)
        best_matches.sort(key=lambda x: x[1], reverse=True)
        return best_matches[0][0], f"pdf_in_target_score_{best_matches[0][1]:.2f}"
    
    # Strategy 4: Fuzzy matching based on word overlap
    target_words = set(normalized_target.split('_'))
    target_words = {word for word in target_words if len(word) > 2}  # Filter short words
    
    word_matches = []
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        pdf_words = set(normalized_pdf.split('_'))
        pdf_words = {word for word in pdf_words if len(word) > 2}
        
        if target_words and pdf_words:
            intersection = target_words.intersection(pdf_words)
            union = target_words.union(pdf_words)
            jaccard_score = len(intersection) / len(union) if union else 0
            
            if jaccard_score > 0.3:  # At least 30% word overlap
                word_matches.append((pdf_file, jaccard_score, "word_overlap"))
    
    if word_matches:
        word_matches.sort(key=lambda x: x[1], reverse=True)
        return word_matches[0][0], f"word_overlap_score_{word_matches[0][1]:.2f}"
    
    return None, "no_match_found"

def analyze_missing_files():
    """
    Analyze patterns in missing files to improve matching
    """
    try:
        # Read the Excel file
        df = pd.read_excel('polling_stations.xlsx')
        
        missing_patterns = []
        sample_missing = []
        total_missing = 0
        
        print("Analyzing missing files patterns...")
        
        for index, row in df.iterrows():
            district = str(row['District']).strip()
            constituency = str(row['Constituency']).strip()
            ps_no = str(row['PS No']).strip()
            polling_station_name = str(row['Polling_Station_Name']).strip()
            
            directory_path = os.path.join('downloads', district, constituency)
            
            if os.path.exists(directory_path):
                # Check if file already renamed
                pdf_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.pdf')]
                already_renamed = any(f.startswith(f"{ps_no}_") for f in pdf_files)
                
                if not already_renamed:
                    match, reason = find_matching_pdf_enhanced(directory_path, polling_station_name)
                    if match is None:
                        total_missing += 1
                        missing_info = {
                            'district': district,
                            'constituency': constituency,
                            'ps_no': ps_no,
                            'polling_station': polling_station_name,
                            'directory': directory_path,
                            'available_files': len(pdf_files)
                        }
                        missing_patterns.append(missing_info)
                        
                        # Collect samples for analysis
                        if len(sample_missing) < 20:
                            missing_info['sample_files'] = pdf_files[:5]  # First 5 files as sample
                            sample_missing.append(missing_info)
        
        print(f"\nTotal missing files: {total_missing}")
        print(f"Sample analysis of first 20 missing cases:")
        
        for i, missing in enumerate(sample_missing[:10]):  # Show first 10
            print(f"\n--- Missing Case {i+1} ---")
            print(f"District: {missing['district']}")
            print(f"Constituency: {missing['constituency']}")
            print(f"Expected: {missing['polling_station']}")
            print(f"Available files: {missing['available_files']}")
            print(f"Sample files in directory:")
            for file in missing['sample_files']:
                print(f"  - {file}")
        
        return missing_patterns
        
    except Exception as e:
        print(f"Error: {e}")
        return []

def test_enhanced_matching():
    """
    Test the enhanced matching on some known problematic cases
    """
    print("\nTesting enhanced matching algorithm...")
    
    # Test cases from the output we saw
    test_cases = [
        {
            'directory': 'downloads/Tinsukia/Doom Dooma',
            'expected': 'Bagjan_Digholtorong_middle_English_School(Right_Wing)'
        },
        {
            'directory': 'downloads/Tinsukia/Doom Dooma', 
            'expected': 'Digholtorong_T.E.L.P._School'
        }
    ]
    
    for i, test_case in enumerate(test_cases):
        directory = test_case['directory']
        expected = test_case['expected']
        
        print(f"\nTest Case {i+1}:")
        print(f"Directory: {directory}")
        print(f"Expected: {expected}")
        
        if os.path.exists(directory):
            match, reason = find_matching_pdf_enhanced(directory, expected, debug=True)
            if match:
                print(f"✓ Found match: {match} (reason: {reason})")
            else:
                print(f"✗ No match found (reason: {reason})")
                # Show available files for manual inspection
                pdf_files = [f for f in os.listdir(directory) if f.lower().endswith('.pdf')]
                print(f"Available files ({len(pdf_files)}):")
                for file in pdf_files[:10]:  # Show first 10
                    print(f"  - {file}")
        else:
            print(f"✗ Directory not found")

if __name__ == "__main__":
    # First test the enhanced matching
    test_enhanced_matching()
    
    # Then analyze missing patterns
    missing_patterns = analyze_missing_files()
    
    print(f"\nAnalysis complete. Found {len(missing_patterns)} missing files.")
