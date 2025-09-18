#!/usr/bin/env python3
"""
Test script to verify the rename logic on a small subset of data.
"""
import pandas as pd
import os
import re
from pathlib import Path

def normalize_filename(filename):
    """
    Normalize filename for comparison by:
    - Converting to lowercase
    - Removing extra spaces
    - Standardizing underscores and dots
    """
    # Remove extension if present
    if filename.endswith('.pdf'):
        filename = filename[:-4]
    
    # Convert to lowercase and normalize spaces/underscores
    normalized = filename.lower()
    normalized = re.sub(r'[_\s]+', '_', normalized)  # Multiple spaces/underscores to single underscore
    normalized = re.sub(r'[^a-z0-9_]', '_', normalized)  # Replace special chars with underscores
    normalized = re.sub(r'_+', '_', normalized)  # Multiple underscores to single
    normalized = normalized.strip('_')  # Remove leading/trailing underscores
    
    return normalized

def find_matching_pdf(directory_path, polling_station_name):
    """
    Find a PDF file that matches the polling station name.
    Returns the actual filename if found, None otherwise.
    """
    if not os.path.exists(directory_path):
        return None
    
    normalized_target = normalize_filename(polling_station_name)
    
    # Get all PDF files in the directory
    pdf_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.pdf')]
    
    print(f"  Looking for: '{normalized_target}'")
    print(f"  Available PDFs ({len(pdf_files)}):")
    
    best_match = None
    best_score = 0
    
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        print(f"    - '{normalized_pdf}' -> '{pdf_file}'")
        
        # Check for exact match
        if normalized_pdf == normalized_target:
            print(f"      ✓ EXACT MATCH!")
            return pdf_file
        
        # Check for partial matches and score them
        if normalized_target in normalized_pdf:
            score = len(normalized_target) / len(normalized_pdf)
            print(f"      ✓ Target contained in PDF (score: {score:.2f})")
            if score > best_score:
                best_match = pdf_file
                best_score = score
        elif normalized_pdf in normalized_target:
            score = len(normalized_pdf) / len(normalized_target)
            print(f"      ✓ PDF contained in target (score: {score:.2f})")
            if score > best_score:
                best_match = pdf_file
                best_score = score
    
    if best_match:
        print(f"  Best match: '{best_match}' (score: {best_score:.2f})")
    
    return best_match

def test_rename_logic():
    """
    Test the rename logic on first 5 rows.
    """
    try:
        # Read the Excel file
        print("Reading Excel file...")
        df = pd.read_excel('polling_stations.xlsx')
        
        # Test first 5 rows
        test_rows = df.head(5)
        
        print(f"\nTesting rename logic on first {len(test_rows)} rows:")
        print("=" * 80)
        
        for index, row in test_rows.iterrows():
            district = str(row['District']).strip()
            constituency = str(row['Constituency']).strip()
            ps_no = str(row['PS No']).strip()
            polling_station_name = str(row['Polling_Station_Name']).strip()
            
            print(f"\nRow {index + 1}:")
            print(f"  District: {district}")
            print(f"  Constituency: {constituency}")
            print(f"  PS No: {ps_no}")
            print(f"  Polling Station: {polling_station_name}")
            
            # Construct directory path
            directory_path = os.path.join('downloads', district, constituency)
            print(f"  Directory: {directory_path}")
            
            if not os.path.exists(directory_path):
                print(f"  ❌ Directory does not exist!")
                continue
            
            # Find matching PDF
            matching_pdf = find_matching_pdf(directory_path, polling_station_name)
            
            if matching_pdf:
                new_filename = f"{ps_no}_{matching_pdf}"
                print(f"  ✓ Would rename: '{matching_pdf}' → '{new_filename}'")
            else:
                print(f"  ❌ No matching PDF found")
            
            print("-" * 80)
        
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_rename_logic()
