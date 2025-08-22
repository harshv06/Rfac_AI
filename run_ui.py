#!/usr/bin/env python3
"""
Launch script for Hybrid C# Code Analyzer UI
"""

import subprocess
import sys
from pathlib import Path

def install_requirements():
    """Install required packages"""
    requirements = [
        "streamlit>=1.28.0",
        "streamlit-ace>=0.1.1", 
        "plotly>=5.15.0",
        "pandas>=2.0.0",
        "tree-sitter>=0.20.0",
        "tree-sitter-c-sharp>=0.20.0",
        "networkx>=3.1"
    ]
    
    for req in requirements:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", req])
        except subprocess.CalledProcessError:
            print(f"Failed to install {req}")
            return False
    
    return True

def main():
    """Main launch function"""
    
    print("🚀 Launching Hybrid C# Code Analyzer UI...")
    
    # Check if requirements are installed
    try:
        import streamlit
        import plotly
        import pandas
        print("✅ All requirements satisfied")
    except ImportError:
        print("📦 Installing requirements...")
        if not install_requirements():
            print("❌ Failed to install requirements")
            return
    
    # Launch Streamlit app
    ui_file = Path(__file__).parent / "hybrid_analyzer_ui.py"
    
    cmd = [
        sys.executable, "-m", "streamlit", "run", 
        str(ui_file),
        "--server.port", "8501",
        "--server.headless", "false",
        "--browser.gatherUsageStats", "false",
        "--theme.primaryColor", "#1f77b4",
        "--theme.backgroundColor", "#ffffff",
        "--theme.secondaryBackgroundColor", "#f0f2f6",
        "--theme.textColor", "#262730"
    ]
    
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to launch UI: {e}")
    except KeyboardInterrupt:
        print("\n👋 UI shutdown complete")

if __name__ == "__main__":
    main()
    