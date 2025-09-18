#!/usr/bin/env python3
"""
Analyze remaining issues to achieve 100% success rate
"""

import pandas as pd
import os
from pathlib import Path
import re
from difflib import SequenceMatcher
import unicodedata

def normalize_name(name):
    """Enhanced normalization for both directory and file names"""
    if pd.isna(name):
        return ""
    
    # Convert to string and basic cleanup
    name = str(name).strip()
    
    # Remove Unicode characters and normalize
    name = unicodedata.normalize('NFKD', name)
    name = ''.join(c for c in name if ord(c) < 128)
    
    # Replace problematic characters
    replacements = {
        "'": "",
        '"': "",
        "`": "",
        "।": "",
        "–": "-",
        "—": "-",
        """: "",
        """: "",
        "'": "",
        "'": "",
        "…": "",
        "ं": "",
        "ः": "",
    }
    
    for old, new in replacements.items():
        name = name.replace(old, new)
    
    # Handle special patterns
    name = re.sub(r'\s*\(\s*ST\s*\)\s*', '_ST', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*\(\s*SC\s*\)\s*', '_SC', name, flags=re.IGNORECASE)
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'[,\.]+', '_', name)
    name = re.sub(r'_+', '_', name)
    name = re.sub(r'^_|_$', '', name)
    
    return name

def safe_filename(name):
    """Create a safe filename by removing invalid characters"""
    if pd.isna(name):
        return ""
    
    name = str(name).strip()
    
    # Remove characters that are invalid in filenames
    invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
    for char in invalid_chars:
        name = name.replace(char, '_')
    
    # Replace multiple underscores with single
    name = re.sub(r'_+', '_', name)
    name = re.sub(r'^_|_$', '', name)
    
    return name

def find_directory_mappings():
    """Find all possible directory mappings"""
    base_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads")
    
    # Get all actual directories
    actual_dirs = {}
    for district_dir in base_path.iterdir():
        if district_dir.is_dir():
            district_name = district_dir.name
            actual_dirs[district_name] = []
            for constituency_dir in district_dir.iterdir():
                if constituency_dir.is_dir():
                    actual_dirs[district_name].append(constituency_dir.name)
    
    return actual_dirs

def create_enhanced_mappings(excel_file):
    """Create comprehensive constituency mappings"""
    df = pd.read_excel(excel_file)
    
    # Get unique constituencies from Excel
    excel_constituencies = set()
    for col in ['District Name', 'PC Name', 'AC Name']:
        if col in df.columns:
            excel_constituencies.update(df[col].dropna().unique())
    
    # Get actual directory structure
    actual_dirs = find_directory_mappings()
    
    # Create comprehensive mappings
    mappings = {}
    
    for excel_const in excel_constituencies:
        normalized_excel = normalize_name(excel_const)
        
        # Find best matches in actual directories
        best_matches = []
        
        for district, constituencies in actual_dirs.items():
            for actual_const in constituencies:
                normalized_actual = normalize_name(actual_const)
                
                # Calculate similarity
                similarity = SequenceMatcher(None, normalized_excel.lower(), 
                                           normalized_actual.lower()).ratio()
                
                if similarity > 0.6:  # Lower threshold for more matches
                    best_matches.append({
                        'district': district,
                        'constituency': actual_const,
                        'similarity': similarity,
                        'normalized_excel': normalized_excel,
                        'normalized_actual': normalized_actual
                    })
        
        # Sort by similarity
        best_matches.sort(key=lambda x: x['similarity'], reverse=True)
        
        if best_matches:
            mappings[excel_const] = best_matches[:3]  # Top 3 matches
    
    return mappings, actual_dirs

def analyze_unmapped_files(excel_file):
    """Analyze files that couldn't be mapped"""
    df = pd.read_excel(excel_file)
    mappings, actual_dirs = create_enhanced_mappings(excel_file)
    
    unmapped_count = 0
    unmapped_details = []
    
    for idx, row in df.iterrows():
        district = row.get('District Name', '')
        constituency = row.get('AC Name', '')
        ps_name = row.get('PS Name', '')
        ps_no = row.get('PS No', '')
        
        if pd.isna(district) or pd.isna(constituency) or pd.isna(ps_name):
            continue
        
        # Check if we can map this
        found_mapping = False
        
        if constituency in mappings:
            for mapping in mappings[constituency]:
                district_path = Path("/Users/amartyaanand/Desktop/scrap_f/downloads") / mapping['district'] / mapping['constituency']
                if district_path.exists():
                    found_mapping = True
                    break
        
        if not found_mapping:
            unmapped_count += 1
            unmapped_details.append({
                'row': idx + 2,  # Excel row number
                'district': district,
                'constituency': constituency,
                'ps_name': ps_name,
                'ps_no': ps_no
            })
    
    return unmapped_count, unmapped_details, mappings

def main():
    excel_file = "/Users/amartyaanand/Desktop/scrap_f/polling_stations.xlsx"
    
    print("🔍 ANALYZING REMAINING ISSUES FOR 100% SUCCESS")
    print("=" * 60)
    
    # Analyze unmapped files
    unmapped_count, unmapped_details, mappings = analyze_unmapped_files(excel_file)
    
    print(f"📊 ANALYSIS RESULTS:")
    print(f"   Total unmapped files: {unmapped_count}")
    print(f"   Total constituency mappings found: {len(mappings)}")
    
    # Show sample unmapped cases
    print(f"\n🚫 SAMPLE UNMAPPED CASES:")
    for i, detail in enumerate(unmapped_details[:10]):
        print(f"   {i+1}. Row {detail['row']}: {detail['district']} -> {detail['constituency']}")
        print(f"      PS: {detail['ps_name']} (#{detail['ps_no']})")
    
    if unmapped_count > 10:
        print(f"   ... and {unmapped_count - 10} more cases")
    
    # Show mapping suggestions
    print(f"\n💡 MAPPING SUGGESTIONS:")
    count = 0
    for excel_const, matches in mappings.items():
        if count >= 10:
            break
        if matches:
            print(f"   '{excel_const}' -> '{matches[0]['constituency']}' (similarity: {matches[0]['similarity']:.2f})")
            count += 1
    
    # Create comprehensive mapping file
    mapping_data = []
    for excel_const, matches in mappings.items():
        for match in matches:
            mapping_data.append({
                'Excel_Constituency': excel_const,
                'Actual_District': match['district'],
                'Actual_Constituency': match['constituency'],
                'Similarity': match['similarity'],
                'Normalized_Excel': match['normalized_excel'],
                'Normalized_Actual': match['normalized_actual']
            })
    
    mapping_df = pd.DataFrame(mapping_data)
    mapping_df.to_csv('constituency_mappings.csv', index=False)
    print(f"\n💾 Saved detailed mappings to 'constituency_mappings.csv'")
    
    # Create unmapped details file
    unmapped_df = pd.DataFrame(unmapped_details)
    if not unmapped_df.empty:
        unmapped_df.to_csv('unmapped_files.csv', index=False)
        print(f"💾 Saved unmapped file details to 'unmapped_files.csv'")
    
    print(f"\n✅ Analysis complete!")

if __name__ == "__main__":
    main()
