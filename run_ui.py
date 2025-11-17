#!/usr/bin/env python3
"""
Launch script for Hybrid C# Code Analyzer UI Pro
"""

import subprocess
import sys
from pathlib import Path

def install_requirements():
    """Install required packages including Groq"""
    requirements = [
        "streamlit>=1.28.0",
        "streamlit-ace>=0.1.1", 
        "plotly>=5.15.0",
        "pandas>=2.0.0",
        "tree-sitter>=0.20.0",
        "tree-sitter-c-sharp>=0.20.0",
        "networkx>=3.1",
        "groq>=0.4.1",  # Groq API client
        "httpx>=0.25.0",  # For async HTTP requests
        "pyyaml>=6.0.1",  # For config file parsing
        "pygments>=2.16.0",  # For syntax highlighting
        "streamlit-option-menu>=0.3.6",  # For better navigation
        "streamlit-elements>=0.1.0",  # For advanced UI components
        "streamlit-aggrid>=0.3.4",  # For data tables
    ]
    
    print("📦 Installing required packages...")
    for i, req in enumerate(requirements, 1):
        try:
            print(f"  [{i}/{len(requirements)}] Installing {req}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", req])
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {req}: {e}")
            return False
    
    print("✅ All packages installed successfully!")
    return True

def check_dependencies():
    """Check if all dependencies are available"""
    required_modules = [
        'streamlit', 'plotly', 'pandas', 'groq', 'yaml', 'pygments'
    ]
    
    missing = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    
    return missing

def main():
    """Main launch function"""
    
    print("🚀 Launching Hybrid C# Code Analyzer Pro...")
    print("   Professional Code Analysis & AI-Powered Conversion Tool")
    print("   Version 2.0.0\n")
    
    # Check dependencies
    missing_deps = check_dependencies()
    if missing_deps:
        print(f"📦 Missing dependencies: {', '.join(missing_deps)}")
        print("Installing requirements...")
        if not install_requirements():
            print("❌ Failed to install requirements")
            return
        print()
    else:
        print("✅ All dependencies satisfied\n")
    
    # Check for config file
    config_file = './config/ui_config.yaml'
    print(Path(__file__).parent / "config/ui_config.yaml")
    # if not config_file.exists():
    #     print("⚠️  Config file not found, using defaults")
    
    # Launch Streamlit app
    ui_file = Path(__file__).parent / "hybrid_analyzer_ui.py"
    
    cmd = [
        sys.executable, "-m", "streamlit", "run", 
        str(ui_file),
        "--server.port", "8503",
        "--server.headless", "false",
        "--browser.gatherUsageStats", "false",
        "--theme.primaryColor", "#1f77b4",
        "--theme.backgroundColor", "#ffffff",
        "--theme.secondaryBackgroundColor", "#f0f2f6",
        "--theme.textColor", "#262730",
        "--server.maxUploadSize", "200"  # 200MB max upload
    ]
    
    try:
        print("🌐 Starting UI server...")
        print("📍 URL: http://localhost:8502")
        print("🔑 Features: Analysis • AI Conversion • Professional UI")
        print("\n" + "="*60)
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to launch UI: {e}")
    except KeyboardInterrupt:
        print("\n👋 UI shutdown complete")

if __name__ == "__main__":
    main()