#!/usr/bin/env python3
"""
Script to rename PDF files in the downloads folder based on Excel data.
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
    
    for pdf_file in pdf_files:
        normalized_pdf = normalize_filename(pdf_file)
        
        # Check for exact match
        if normalized_pdf == normalized_target:
            return pdf_file
        
        # Check if one is contained in the other (for partial matches)
        if normalized_target in normalized_pdf or normalized_pdf in normalized_target:
            return pdf_file
    
    return None

def rename_pdf_files():
    """
    Main function to rename PDF files based on Excel data.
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
        
        # Process each row
        for index, row in df.iterrows():
            district = str(row['District']).strip()
            constituency = str(row['Constituency']).strip()
            ps_no = str(row['PS No']).strip()
            polling_station_name = str(row['Polling_Station_Name']).strip()
            
            # Construct directory path
            directory_path = os.path.join('downloads', district, constituency)
            
            try:
                # Find matching PDF
                matching_pdf = find_matching_pdf(directory_path, polling_station_name)
                
                if matching_pdf is None:
                    print(f"⚠️  WARNING: No matching PDF found for row {index + 1}")
                    print(f"    Path: {directory_path}")
                    print(f"    Expected: {polling_station_name}")
                    not_found_count += 1
                    continue
                
                # Check if already renamed (starts with PS No)
                if matching_pdf.startswith(f"{ps_no}_"):
                    print(f"✓ Already renamed: {matching_pdf}")
                    already_renamed_count += 1
                    continue
                
                # Create new filename
                new_filename = f"{ps_no}_{matching_pdf}"
                old_path = os.path.join(directory_path, matching_pdf)
                new_path = os.path.join(directory_path, new_filename)
                
                # Check if new filename already exists
                if os.path.exists(new_path):
                    print(f"⚠️  WARNING: Target filename already exists: {new_filename}")
                    error_count += 1
                    continue
                
                # Rename the file
                os.rename(old_path, new_path)
                print(f"✓ Renamed: {matching_pdf} → {new_filename}")
                renamed_count += 1
                
                # Progress update every 100 files
                if (index + 1) % 100 == 0:
                    print(f"Progress: {index + 1}/{total_files} rows processed")
                
            except Exception as e:
                print(f"❌ ERROR processing row {index + 1}: {e}")
                print(f"    District: {district}, Constituency: {constituency}")
                print(f"    PS No: {ps_no}, Station: {polling_station_name}")
                error_count += 1
                continue
        
        # Print final statistics
        print("\n" + "="*60)
        print("FINAL STATISTICS:")
        print(f"Total rows processed: {total_files}")
        print(f"Files successfully renamed: {renamed_count}")
        print(f"Files already renamed: {already_renamed_count}")
        print(f"Files not found: {not_found_count}")
        print(f"Errors encountered: {error_count}")
        print("="*60)
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Starting PDF file renaming process...")
    print("This script will rename PDF files by prefixing PS No to existing filenames.")
    print("-" * 60)
    
    success = rename_pdf_files()
    
    if success:
        print("\n✅ Process completed successfully!")
    else:
        print("\n❌ Process completed with errors!")
