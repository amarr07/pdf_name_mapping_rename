#!/usr/bin/env python3

import pandas as pd
import os
from pathlib import Path
import re
from collections import defaultdict

def normalize_name(name):
    """Normalize constituency/directory names for comparison"""
    if pd.isna(name):
        return ""
    
    # Convert to string and basic cleanup
    name = str(name).strip()
    
    # Replace spaces and underscores consistently
    name = re.sub(r'[_\s]+', '_', name)
    
    # Remove special characters but keep (ST) and (SC)
    name = re.sub(r'[^\w\s\(\)]', '', name)
    
    # Normalize case
    name = name.lower()
    
    return name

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

def analyze_missing_directories():
    """Analyze which directories are missing and suggest mappings"""
    
    # Read the Excel file
    df = pd.read_excel('/Users/amartyaanand/Desktop/scrap_f/polling_stations.xlsx')
    
    # Get actual directories
    actual_dirs = get_actual_directories()
    
    # Track missing directories
    missing_mappings = defaultdict(list)
    excel_constituencies = set()
    
    print("Analyzing remaining directory mapping issues...")
    print("=" * 80)
    
    for _, row in df.iterrows():
        district = str(row['District']).strip() if pd.notna(row['District']) else ""
        constituency = str(row['Constituency']).strip() if pd.notna(row['Constituency']) else ""
        
        if not district or not constituency:
            continue
            
        excel_constituencies.add(f"{district}/{constituency}")
        
        # Check if district exists
        if district not in actual_dirs:
            missing_mappings['missing_districts'].append(district)
            continue
        
        # Check if constituency exists in the district
        actual_constituencies = actual_dirs[district]
        
        # Try exact match first
        if constituency in actual_constituencies:
            continue
        
        # Try normalized match
        normalized_target = normalize_name(constituency)
        found_match = False
        
        for actual_const in actual_constituencies:
            if normalize_name(actual_const) == normalized_target:
                found_match = True
                break
        
        if not found_match:
            missing_mappings[district].append({
                'excel_name': constituency,
                'actual_options': actual_constituencies
            })
    
    # Print analysis
    print(f"Total unique Excel constituencies: {len(excel_constituencies)}")
    print(f"Missing districts: {len(missing_mappings.get('missing_districts', []))}")
    
    if missing_mappings.get('missing_districts'):
        print("\nMISSING DISTRICTS:")
        for district in sorted(set(missing_mappings['missing_districts'])):
            print(f"  - {district}")
    
    print("\nMISSING CONSTITUENCY MAPPINGS BY DISTRICT:")
    print("=" * 80)
    
    total_missing = 0
    district_mapping_suggestions = {}
    
    for district, missing_list in missing_mappings.items():
        if district == 'missing_districts':
            continue
            
        if not missing_list:
            continue
            
        print(f"\n{district} ({len(missing_list)} missing):")
        print("-" * 50)
        
        district_mapping_suggestions[district] = {}
        
        for missing_info in missing_list:
            excel_name = missing_info['excel_name']
            actual_options = missing_info['actual_options']
            
            print(f"  Excel: '{excel_name}'")
            
            # Try to find best matches
            normalized_excel = normalize_name(excel_name)
            best_matches = []
            
            for actual in actual_options:
                normalized_actual = normalize_name(actual)
                
                # Check various matching strategies
                if normalized_excel in normalized_actual or normalized_actual in normalized_excel:
                    best_matches.append(actual)
                elif any(word in normalized_actual for word in normalized_excel.split('_') if len(word) > 2):
                    best_matches.append(actual)
            
            if best_matches:
                print(f"    → Suggested matches: {best_matches}")
                district_mapping_suggestions[district][excel_name] = best_matches[0]
            else:
                print(f"    → No clear match found in: {actual_options[:5]}{'...' if len(actual_options) > 5 else ''}")
                # Try to suggest based on partial matches
                partial_matches = [actual for actual in actual_options 
                                 if any(word.lower() in actual.lower() for word in excel_name.split() if len(word) > 2)]
                if partial_matches:
                    print(f"    → Partial matches: {partial_matches[:3]}")
                    district_mapping_suggestions[district][excel_name] = partial_matches[0]
            
            total_missing += 1
    
    print(f"\n" + "=" * 80)
    print(f"SUMMARY: {total_missing} constituency mappings need to be resolved")
    
    return district_mapping_suggestions

def generate_mapping_code(mapping_suggestions):
    """Generate Python code for the mapping dictionary"""
    
    print("\n" + "=" * 80)
    print("GENERATED MAPPING CODE:")
    print("=" * 80)
    
    print("# Add this to the enhanced_directory_mappings in your script:")
    print("enhanced_directory_mappings = {")
    
    for district, mappings in mapping_suggestions.items():
        if mappings:
            print(f"    # {district}")
            for excel_name, suggested_actual in mappings.items():
                print(f"    '{district}/{excel_name}': '{district}/{suggested_actual}',")
    
    print("}")
    
    return mapping_suggestions

if __name__ == "__main__":
    mapping_suggestions = analyze_missing_directories()
    generate_mapping_code(mapping_suggestions)
