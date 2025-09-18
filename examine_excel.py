#!/usr/bin/env python3
"""
Script to examine the structure of the polling_stations.xlsx file
"""
import pandas as pd
import os

def examine_excel():
    try:
        # Read the Excel file
        df = pd.read_excel('polling_stations.xlsx')
        
        print("Excel file structure:")
        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print("\nFirst 10 rows:")
        print(df.head(10))
        print("\nData types:")
        print(df.dtypes)
        print("\nSample data for each column:")
        for col in df.columns:
            print(f"\n{col}:")
            print(df[col].head(3).tolist())
            
    except Exception as e:
        print(f"Error reading Excel file: {e}")

if __name__ == "__main__":
    examine_excel()
