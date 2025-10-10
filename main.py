#!/usr/bin/env python3
"""
Main script for Draw.io to D3DAG conversion tool

This script allows you to select and convert Draw.io XML files to D3DAG visualizations.
"""

import os
import sys
from drawio_to_d3dag import DrawioToD3DAGConverter, create_d3dag_visualization


def list_xml_files():
    """List all XML files in the current directory"""
    xml_files = [f for f in os.listdir('.') if f.endswith('.xml')]
    return xml_files


def select_xml_file():
    """Allow user to select an XML file to convert"""
    xml_files = list_xml_files()
    
    if not xml_files:
        print("[ERROR] No XML files found in the current directory.")
        return None
    
    print("Available XML files:")
    for i, file in enumerate(xml_files, 1):
        print(f"  {i}. {file}")
    
    while True:
        try:
            choice = input(f"\nSelect a file (1-{len(xml_files)}) or 'q' to quit: ").strip()
            
            if choice.lower() == 'q':
                return None
            
            choice_num = int(choice)
            if 1 <= choice_num <= len(xml_files):
                selected_file = xml_files[choice_num - 1]
                print(f"[OK] Selected: {selected_file}")
                return selected_file
            else:
                print(f"[ERROR] Please enter a number between 1 and {len(xml_files)}")
                
        except ValueError:
            print("[ERROR] Please enter a valid number or 'q' to quit")


def convert_xml_to_d3dag(xml_file):
    """Convert selected XML file to D3DAG visualization"""
    print(f"\nConverting {xml_file} to D3DAG...")
    
    try:
        # Create converter instance
        converter = DrawioToD3DAGConverter(xml_file)
        
        # Print summary
        converter.print_summary()
        
        # Save JSON data
        json_file = converter.save_json()
        
        # Create visualization
        html_file = create_d3dag_visualization(json_file)
        
        if html_file:
            print(f"\nConversion complete!")
            print(f"JSON data: {json_file}")
            print(f"Visualization: {html_file}")
            print(f"\nOpen {html_file} in your browser to view the D3DAG visualization!")
            
            # Ask if user wants to open the visualization
            open_file = input("\nOpen visualization in browser? (y/n): ").strip().lower()
            if open_file in ['y', 'yes']:
                import webbrowser
                webbrowser.open(f"file://{os.path.abspath(html_file)}")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Error during conversion: {e}")
        return False


def main():
    """Main function"""
    print("Draw.io to D3DAG Converter")
    print("=" * 40)
    
    while True:
        # Select XML file
        xml_file = select_xml_file()
        
        if xml_file is None:
            print("Goodbye!")
            break
        
        # Convert the file
        success = convert_xml_to_d3dag(xml_file)
        
        if success:
            # Ask if user wants to convert another file
            another = input("\nConvert another file? (y/n): ").strip().lower()
            if another not in ['y', 'yes']:
                print("Goodbye!")
                break
        else:
            print("[ERROR] Conversion failed. Please try again.")


if __name__ == "__main__":
    main()