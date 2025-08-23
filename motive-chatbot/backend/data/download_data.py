#!/usr/bin/env python3
"""
Data Download Script for Fleet Management Chatbot
Downloads and sets up all necessary data files for the chatbot system.
"""

import os
import json
import shutil
from pathlib import Path

def setup_data_files():
    """
    Setup data files for the fleet management chatbot.
    Copies data from the main data directory to the local structure.
    """
    print("🔧 Setting up Fleet Management Chatbot Data...")
    
    # Get the current script directory
    script_dir = Path(__file__).parent
    backend_dir = script_dir.parent
    project_root = backend_dir.parent.parent
    
    # Define source and target paths
    source_data_dir = project_root / "data" / "processed"
    target_processed_dir = script_dir.parent / "data" / "processed"
    target_raw_dir = script_dir.parent / "data" / "raw"
    
    print(f"📂 Source data directory: {source_data_dir}")
    print(f"📂 Target processed directory: {target_processed_dir}")
    print(f"📂 Target raw directory: {target_raw_dir}")
    
    # Ensure target directories exist
    target_processed_dir.mkdir(parents=True, exist_ok=True)
    target_raw_dir.mkdir(parents=True, exist_ok=True)
    
    # Copy knowledge graph
    kg_source = source_data_dir / "fleet_knowledge_graph.json"
    kg_target = target_processed_dir / "fleet_knowledge_graph.json"
    
    if kg_source.exists():
        shutil.copy2(kg_source, kg_target)
        
        # Verify the file and get stats
        with open(kg_target, 'r') as f:
            data = json.load(f)
            nodes = len(data.get('nodes', []))
            edges = len(data.get('links', []))
        
        print(f"✅ Knowledge Graph copied: {nodes} nodes, {edges} edges")
        print(f"   Size: {kg_target.stat().st_size / (1024*1024):.1f} MB")
    else:
        print(f"❌ Knowledge Graph not found at: {kg_source}")
    
    # Copy web content
    web_source = source_data_dir / "web_content_processed.json"
    web_target = target_processed_dir / "web_content_processed.json"
    
    if web_source.exists():
        shutil.copy2(web_source, web_target)
        
        # Verify the file and get stats
        with open(web_target, 'r') as f:
            data = json.load(f)
            docs = len(data) if isinstance(data, list) else len(data.get('documents', []))
        
        print(f"✅ Web Content copied: {docs} documents")
        print(f"   Size: {web_target.stat().st_size / (1024*1024):.1f} MB")
    else:
        print(f"❌ Web Content not found at: {web_source}")
    
    # Create a simple raw data placeholder
    raw_info = {
        "info": "Raw data directory for fleet management system",
        "sources": [
            "fleet_knowledge_graph.json - Fleet entities and relationships",
            "web_content_processed.json - Processed web content for RAG"
        ],
        "setup_date": "2025-01-01",
        "total_entities": nodes if 'nodes' in locals() else 0,
        "total_documents": docs if 'docs' in locals() else 0
    }
    
    with open(target_raw_dir / "data_info.json", 'w') as f:
        json.dump(raw_info, f, indent=2)
    
    print("✅ Raw data info created")
    print("🎉 Data setup completed successfully!")
    
    return True

def verify_data_integrity():
    """Verify that all required data files are present and valid."""
    print("\n🔍 Verifying data integrity...")
    
    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data" / "processed"
    
    required_files = [
        "fleet_knowledge_graph.json",
        "web_content_processed.json"
    ]
    
    all_good = True
    
    for file_name in required_files:
        file_path = data_dir / file_name
        if file_path.exists():
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                print(f"✅ {file_name}: Valid JSON")
            except json.JSONDecodeError:
                print(f"❌ {file_name}: Invalid JSON")
                all_good = False
        else:
            print(f"❌ {file_name}: Missing")
            all_good = False
    
    if all_good:
        print("🎉 All data files are present and valid!")
    else:
        print("⚠️  Some data files are missing or invalid!")
    
    return all_good

if __name__ == "__main__":
    print("=" * 60)
    print("Fleet Management Chatbot - Data Setup")
    print("=" * 60)
    
    try:
        setup_success = setup_data_files()
        if setup_success:
            verify_data_integrity()
        print("\n✅ Data download and setup completed!")
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        exit(1)
