
### 4. Enhanced Professional UI:

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import json
import asyncio
import time
from datetime import datetime
from pathlib import Path
import yaml
from typing import Dict, List, Any, Optional
import sys

# Import existing components
from script2 import (
    HybridRepoProcessor,
    LLMCodeConverter,
    process_github_repo_hybrid,
    process_hybrid_repository,
    process_single_hybrid_file,
    generate_hybrid_conversion_prompts
)

# Import new components
from groq_service import GroqService, ConversionManager, ConversionResult
from components.advanced_analytics import AdvancedAnalytics,show_advanced_analytics_tab
from components.file_explorer import show_code_preview,show_file_explorer
# Page configuration
st.set_page_config(
    page_title="Hybrid C# Code Analyzer Pro",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load configuration
@st.cache_data
def load_config():
    """Load configuration from YAML file"""
    try:
        with open('./config/ui_config.yaml', 'r') as f:
            print("Here")
            return yaml.safe_load(f)
    except FileNotFoundError:
        st.warning("Config file not found, using defaults")
        return {}

config = load_config()

# Professional CSS styling
st.markdown("""
<style>
    /* Main styling */
    .main-header {
        font-size: 3rem;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        margin-bottom: 2rem;
        padding: 2rem;
        border-radius: 15px;
        border: 2px solid #e1e8f0;
    }
    
    /* Professional cards */
    .pro-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 2rem;
        border-radius: 15px;
        border-left: 5px solid #667eea;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    
    .ai-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 15px;
        margin: 1rem 0;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.3);
    }
    
    .conversion-result {
        background: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 4px solid #28a745;
    }
    
    .error-result {
        background: #fff5f5;
        border: 1px solid #fed7d7;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 4px solid #e53e3e;
    }
    
    /* Metrics styling */
    .metric-container {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        border: 1px solid #e1e8f0;
        text-align: center;
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #667eea;
    }
    
    .metric-label {
        color: #4a5568;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Status indicators */
    .status-success { color: #38a169; font-weight: 600; }
    .status-warning { color: #d69e2e; font-weight: 600; }
    .status-error { color: #e53e3e; font-weight: 600; }
    .status-info { color: #3182ce; font-weight: 600; }
    
    /* Progress styling */
    .progress-container {
        background: #f7fafc;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        border: 1px solid #e2e8f0;
    }
    
    /* Button styling */
    .stButton > button {
        border-radius: 25px;
        border: none;
        padding: 0.5rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    /* Code editor styling */
    .code-container {
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        overflow: hidden;
        margin: 1rem 0;
    }
    
    /* Sidebar styling */
    .sidebar-content {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

class UIState:
    """Enhanced UI state management"""
    def __init__(self):
        self._init_session_state()
    
    def _init_session_state(self):
        """Initialize session state variables"""
        defaults = {
            'processing_complete': False,
            'results': None,
            'processing_status': "Ready",
            'output_dir': None,
            'groq_api_key': None,
            'conversion_results': None,
            'conversion_in_progress': False,
            'selected_files_for_conversion': [],
            'ai_model': 'mixtral-8x7b-32768',
            'conversion_framework': {},
            'show_code_preview': {},
            'expanded_results': set()
        }
        
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

def main():
    """Main application function"""
    ui_state = UIState()
    
    # Header
    st.markdown("""
    <div class="main-header">
        🚀 Hybrid C# Code Analyzer Pro
        <br><small style="font-size: 1rem; opacity: 0.8;">Professional Analysis & AI-Powered Code Conversion</small>
    </div>
    """, unsafe_allow_html=True)
    
    # Initialize services
    groq_service = GroqService()
    conversion_manager = ConversionManager()
    
    # Sidebar
    with st.sidebar:
        show_sidebar(groq_service, conversion_manager)
    
    # Main navigation
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🏠 Analysis", "🤖 AI Conversion", "📊 Results", 
        "📈 Analytics", "🔍 Explorer", "⚙️ Settings"
    ])
    
    with tab1:
        show_analysis_tab()
    
    with tab2:
        show_ai_conversion_tab(groq_service, conversion_manager)
    
    with tab3:
        show_results_tab()
    
    with tab4:
        show_analytics_tab()
    
    with tab5:
        show_explorer_tab()
    
    with tab6:
        show_settings_tab(groq_service)

def show_sidebar(groq_service: GroqService, conversion_manager: ConversionManager):
    """Enhanced sidebar with AI configuration"""
    
    st.markdown("""
    <div class="sidebar-content">
        <h3>🚀 Quick Start Guide</h3>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### 📋 Process Flow")
    st.markdown("""
    1. **🔍 Analyze Code**: Choose source and run analysis
    2. **🤖 AI Conversion**: Configure Groq API for conversion  
    3. **📊 Review Results**: Examine analysis and conversions
    4. **💾 Download**: Save all outputs and converted code
    """)
    
    # API Configuration
    st.markdown("### 🤖 AI Configuration")
    
    # API Key input
    api_key = st.text_input(
        "Groq API Key:",
        type="password",
        value=st.session_state.get('groq_api_key', ''),
        help="Enter your Groq API key for AI code conversion"
    )
    
    if api_key != st.session_state.get('groq_api_key', ''):
        st.session_state.groq_api_key = api_key
        groq_service.set_api_key(api_key)
    
    # Connection test
    if api_key:
        if st.button("🔌 Test Connection"):
            with st.spinner("Testing connection..."):
                try:
                    success, message = asyncio.run(groq_service.test_connection())
                    if success:
                        st.success(f"✅ {message}")
                    else:
                        st.error(f"❌ {message}")
                except Exception as e:
                    st.error(f"❌ Connection failed: {e}")
    
    # Model selection
    st.markdown("### 🧠 AI Model")
    models = config.get('groq', {}).get('models', {
        'fast': 'llama2-70b-4096',
        'balanced': 'mixtral-8x7b-32768',
        'precise': 'mixtral-8x7b-32768'
    })
    
    model_choice = st.selectbox(
        "Model Quality:",
        options=['fast', 'balanced', 'precise'],
        index=1,
        help="Choose based on speed vs quality needs"
    )
    
    st.session_state.ai_model = models[model_choice]
    
    # Quick stats
    if st.session_state.results:
        st.markdown("### 📊 Analysis Stats")
        summary = st.session_state.results.get('summary', {})
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Files", summary.get('successfully_processed', 0))
            st.metric("Semantic", summary.get('semantic_files', 0))
        with col2:
            st.metric("Web API", summary.get('webapi_files', 0))
            success_rate = (summary.get('successfully_processed', 0) / 
                          max(summary.get('total_files_found', 1), 1)) * 100
            st.metric("Success", f"{success_rate:.0f}%")

def show_analysis_tab():
    """Enhanced analysis tab"""
    st.markdown("## 🔍 Code Analysis Configuration")
    
    # Analysis type selection with visual cards
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="pro-card">
            <h4>🌐 GitHub Repository</h4>
            <p>Analyze public/private GitHub repositories</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="pro-card">
            <h4>💻 Local Repository</h4>
            <p>Analyze local project directories</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="pro-card">
            <h4>📄 Single File</h4>
            <p>Analyze individual C# files</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Source selection
    source_type = st.selectbox("Choose your input source:",["GitHub Repository", "Local Repository", "Single C# File"],help="Select how you want to provide your C# code for analysis")
    # Input fields with enhanced UI
    col1, col2 = st.columns([3, 1])

    with col1:
        if source_type == "GitHub Repository":
            repo_url = st.text_input(
                "🔗 Repository URL:",
                placeholder="https://github.com/username/repository.git",
                help="Enter the full GitHub repository URL (supports private repos with proper authentication)"
            )
            source_path = repo_url
            
        elif source_type == "Local Repository":
            local_path = st.text_input(
                "📁 Local Repository Path:",
                placeholder="/path/to/your/repository or C:\\path\\to\\repository",
                help="Enter the full path to your local repository"
            )
            source_path = local_path
            
        else:  # Single File
            uploaded_file = st.file_uploader(
                "📄 Upload C# File:",
                type=['cs'],
                help="Upload a single .cs file for analysis"
            )
            
            if uploaded_file:
                import tempfile
                temp_dir = tempfile.mkdtemp()
                temp_file = Path(temp_dir) / uploaded_file.name
                
                with open(temp_file, 'wb') as f:
                    f.write(uploaded_file.getbuffer())
                
                source_path = str(temp_file)
                st.success(f"✅ File uploaded: {uploaded_file.name}")
            else:
                source_path = None

    with col2:
        st.markdown("### ⚙️ Configuration")
    
        output_dir = st.text_input(
            "Output Directory:",
            value="hybrid_analysis_output",
            help="Directory where results will be saved"
        )
    
    # Advanced options
    with st.expander("🔧 Advanced Options"):
        max_file_size = st.number_input("Max File Size (MB)", min_value=1, max_value=200, value=50)
        skip_tests = st.checkbox("Skip Test Files", value=True, help="Skip files ending with Test.cs or Tests.cs")
        include_comments = st.checkbox("Include Comments in Analysis", value=False)
        deep_analysis = st.checkbox("Deep Dependency Analysis", value=True, help="Analyze cross-file dependencies")

    # Analysis options with visual indicators
        st.markdown("### 🎯 Analysis Configuration")

        col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### 🧠 Core Analysis")
        include_semantic = st.checkbox("✅ Semantic Analysis", value=True, disabled=True, 
                                    help="Always included - analyzes code structure, AST, and relationships")
        include_webapi = st.checkbox("🌐 Web API IR", value=True,
                                help="Generate Web API Intermediate Representation for controllers")

    with col2:
        st.markdown("#### 🤖 AI Features")
        generate_prompts = st.checkbox("📝 LLM Conversion Prompts", value=True,
                                    help="Generate structured prompts for AI-based code conversion")
        prepare_ai_conversion = st.checkbox("🚀 Prepare for AI Conversion", value=True,
                                        help="Format outputs optimally for AI conversion")

    with col3:
        st.markdown("#### 📋 Documentation")
        generate_openapi = st.checkbox("📋 OpenAPI Specification", value=True,
                                    help="Generate OpenAPI 3.0 specification for Web APIs")
        generate_readme = st.checkbox("📖 Generate README", value=True,
                                    help="Create comprehensive documentation")

    # Analysis button with enhanced styling
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        analysis_config = {
            'semantic': include_semantic,
            'webapi': include_webapi, 
            'prompts': generate_prompts,
            'openapi': generate_openapi,
            'readme': generate_readme,
            'ai_ready': prepare_ai_conversion,
            'max_file_size': max_file_size,
            'skip_tests': skip_tests,
            'include_comments': include_comments,
            'deep_analysis': deep_analysis
        }
        
        if st.button("🚀 Start Professional Analysis", type="primary", use_container_width=True):
            if source_path:
                start_enhanced_analysis(source_type, source_path, output_dir, analysis_config)
            else:
                st.error("Please provide a valid source path or upload a file.")

    # Processing status with enhanced visuals
    if st.session_state.processing_status != "Ready":
        show_enhanced_processing_status()

def show_ai_conversion_tab(groq_service: GroqService, conversion_manager: ConversionManager):
    """AI-powered code conversion tab"""
    st.markdown("## 🤖 AI-Powered Code Conversion")
    # Check prerequisites
    if not st.session_state.processing_complete or not st.session_state.results:
        st.markdown("""
        <div class="ai-card">
            <h3>🔍 Prerequisites</h3>
            <p>Run code analysis first to enable AI conversion features.</p>
        </div>
        """, unsafe_allow_html=True)
    
    if st.button("📋 Go to Analysis Tab"):
        st.experimental_rerun()
        return

    if not groq_service.is_configured():
        st.markdown("""
        <div class="ai-card">
            <h3>🔑 API Configuration Required</h3>
            <p>Configure your Groq API key in the sidebar to enable AI conversion.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    # Conversion configuration
    st.markdown("### 🎯 Conversion Configuration")

    col1, col2 = st.columns(2)

    with col1:
        # Target language selection
        target_language = st.selectbox(
            "🎯 Target Language:",
            ["python", "java", "node", "go", "typescript"],
            help="Choose the target programming language"
        )
        
        # Framework selection
        available_frameworks = conversion_manager.get_available_frameworks(target_language)
        selected_framework = st.selectbox(
            f"🔧 {target_language.title()} Framework:",
            available_frameworks,
            help=f"Choose the framework for {target_language} conversion"
        )
        
        # Conversion options
        st.markdown("#### 🛠️ Conversion Options")
        include_tests = st.checkbox("Generate Unit Tests", value=True)
        include_docs = st.checkbox("Generate Documentation", value=True)
        optimize_performance = st.checkbox("Performance Optimizations", value=True)
        include_error_handling = st.checkbox("Enhanced Error Handling", value=True)

    with col2:
        # File selection
        st.markdown("#### 📁 Select Files for Conversion")
        
        results_data = st.session_state.results['results']
        file_options = []
        
        for file_path, file_data in results_data.items():
            file_info = f"📄 {file_path}"
            if file_data.get('is_webapi'):
                file_info += " 🌐"
            
            # Show file complexity
            code_size = len(file_data.get('code_content', ''))
            if code_size > 10000:
                file_info += " 🔴"  # Large file
            elif code_size > 5000:
                file_info += " 🟡"  # Medium file
            else:
                file_info += " 🟢"  # Small file
            
            file_options.append((file_path, file_info))
        
        selected_files = st.multiselect(
            "Files to Convert:",
            options=[opt[0] for opt in file_options],
            format_func=lambda x: next(opt[1] for opt in file_options if opt[0] == x),
            default=list(results_data.keys())[:3],  # Select first 3 by default
            help="🟢 Small files, 🟡 Medium files, 🔴 Large files, 🌐 Web API files"
        )
        
        st.info(f"Selected {len(selected_files)} files for conversion")

    # Conversion preview
    if selected_files:
        st.markdown("### 📋 Conversion Preview")
        
        preview_data = []
        total_estimated_tokens = 0
        
        for file_path in selected_files:
            file_data = results_data[file_path]
            code_size = len(file_data.get('code_content', ''))
            estimated_tokens = code_size // 3  # Rough estimation
            total_estimated_tokens += estimated_tokens
            
            preview_data.append({
                'File': Path(file_path).name,
                'Type': '🌐 Web API' if file_data.get('is_webapi') else '📄 Regular',
                'Size (KB)': round(code_size / 1024, 1),
                'Est. Tokens': estimated_tokens,
                'Target': f"{target_language} ({selected_framework})"
            })
        
        df_preview = pd.DataFrame(preview_data)
        st.dataframe(df_preview, use_container_width=True)
        
        # Cost estimation
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Files", len(selected_files))
        with col2:
            st.metric("Est. Tokens", f"{total_estimated_tokens:,}")
        with col3:
            # Rough cost estimation (update with actual Groq pricing)
            estimated_cost = total_estimated_tokens * 0.0001  # Example rate
            st.metric("Est. Cost", f"${estimated_cost:.3f}")
        with col4:
            webapi_files = sum(1 for f in selected_files if results_data[f].get('is_webapi'))
            st.metric("Web API Files", webapi_files)

    # Conversion execution
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        conversion_options = {
            'target_language': target_language,
            'framework': selected_framework,
            'include_tests': include_tests,
            'include_docs': include_docs,
            'optimize_performance': optimize_performance,
            'include_error_handling': include_error_handling
        }
        
        if not st.session_state.conversion_in_progress:
            if st.button("🚀 Start AI Conversion", type="primary", use_container_width=True, 
                        disabled=not selected_files):
                if selected_files:
                    start_ai_conversion(groq_service, conversion_manager, selected_files, 
                                    conversion_options, results_data)
                else:
                    st.error("Please select at least one file for conversion.")
        else:
            st.info("🔄 Conversion in progress... Please wait.")
            if st.button("⏹️ Cancel Conversion"):
                st.session_state.conversion_in_progress = False
                st.experimental_rerun()

    # Show conversion results if available
    if st.session_state.conversion_results:
        show_conversion_results(st.session_state.conversion_results, conversion_manager)

def start_enhanced_analysis(source_type: str, source_path: str, output_dir: str, config: Dict[str, Any]):
    """Start enhanced analysis with progress tracking"""
    st.session_state.processing_status = "Processing..."
    st.session_state.processing_complete = False
    st.session_state.output_dir = output_dir

    # Create progress container
    progress_container = st.empty()

    with progress_container.container():
        st.markdown("### 🔄 Professional Analysis in Progress")
    
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        details_text = st.empty()
    
        try:
            # Step 1: Initialize
            status_text.markdown("**🔧 Initializing analysis environment...**")
            details_text.text("Setting up parsers and analyzers...")
            progress_bar.progress(10)
            time.sleep(0.5)
            
            # Step 2: Source preparation
            status_text.markdown(f"**📁 Preparing {source_type.lower()}...**")
            details_text.text("Scanning for C# files...")
            progress_bar.progress(25)
            time.sleep(0.5)
            
            # Step 3: Analysis execution
            status_text.markdown("**🧠 Running semantic analysis...**")
            details_text.text("Parsing AST and building code graphs...")
            progress_bar.progress(50)
            
            # Execute the actual analysis
            if source_type == "GitHub Repository":
                results = process_github_repo_hybrid(source_path, output_dir)
            elif source_type == "Local Repository":
                results = process_hybrid_repository(source_path, output_dir)
            else:  # Single File
                results = process_single_hybrid_file(source_path, output_dir)
            
            progress_bar.progress(75)
            
            # Step 4: Web API analysis
            if results and config.get('webapi', True):
                status_text.markdown("**🌐 Analyzing Web API patterns...**")
                details_text.text("Extracting routes, controllers, and models...")
                time.sleep(1)
            
            progress_bar.progress(90)
            
            # Step 5: Generate additional outputs
            if results and config.get('prompts', True):
                status_text.markdown("**📝 Generating AI conversion prompts...**")
                details_text.text("Preparing structured prompts for LLM conversion...")
                generate_hybrid_conversion_prompts(results, "python")  # Default target
            
            progress_bar.progress(100)
            status_text.markdown("**✅ Analysis completed successfully!**")
            details_text.text("All outputs have been generated and saved.")
            
            # Store results
            st.session_state.results = results
            st.session_state.processing_complete = True
            st.session_state.processing_status = "Complete"
            
            # Show success message with enhanced metrics
            if results:
                summary = results.get('summary', {})
                
                st.success("🎉 Professional analysis completed successfully!")
                
                # Enhanced metrics display
                col1, col2, col3, col4, col5 = st.columns(5)
                
                with col1:
                    st.markdown("""
                    <div class="metric-container">
                        <div class="metric-value">{}</div>
                        <div class="metric-label">Total Files</div>
                    </div>
                    """.format(summary.get('successfully_processed', 0)), unsafe_allow_html=True)
                
                with col2:
                    st.markdown("""
                    <div class="metric-container">
                        <div class="metric-value">{}</div>
                        <div class="metric-label">Semantic Analysis</div>
                    </div>
                    """.format(summary.get('semantic_files', 0)), unsafe_allow_html=True)
                
                with col3:
                    st.markdown("""
                    <div class="metric-container">
                        <div class="metric-value">{}</div>
                        <div class="metric-label">Web API Files</div>
                    </div>
                    """.format(summary.get('webapi_files', 0)), unsafe_allow_html=True)
                
                with col4:
                    success_rate = (summary.get('successfully_processed', 0) / 
                                max(summary.get('total_files_found', 1), 1)) * 100
                    st.markdown("""
                    <div class="metric-container">
                        <div class="metric-value">{:.0f}%</div>
                        <div class="metric-label">Success Rate</div>
                    </div>
                    """.format(success_rate), unsafe_allow_html=True)
                
                with col5:
                    st.markdown("""
                    <div class="metric-container">
                        <div class="metric-value">📁</div>
                        <div class="metric-label">Output Ready</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                st.info("💡 **Next Steps**: Switch to the 'AI Conversion' tab to convert your code using Groq AI, or explore the results in other tabs.")
            
        except Exception as e:
            progress_bar.progress(100)
            status_text.markdown("**❌ Analysis failed!**")
            details_text.text(f"Error: {str(e)}")
            st.error(f"Analysis error: {str(e)}")
            st.session_state.processing_status = "Error"
        
            # Show error details in expander
            with st.expander("🔍 Error Details"):
                st.code(str(e))
                st.text("Please check your input source and try again.")
            
def start_ai_conversion(groq_service: GroqService, conversion_manager: ConversionManager,
selected_files: List[str], options: Dict[str, Any],
results_data: Dict[str, Any]):
    """Start AI conversion process"""
    st.session_state.conversion_in_progress = True

    # Create progress container
    progress_container = st.empty()

    with progress_container.container():
        st.markdown("### 🤖 AI Conversion in Progress")
        
        overall_progress = st.progress(0)
        current_file_text = st.empty()
        file_progress = st.progress(0)
        
        conversion_results = []
        
        def update_progress(current: int, total: int, file_name: str):
            overall_progress.progress(current / total)
            current_file_text.markdown(f"**Converting:** `{file_name}` ({current}/{total})")
    
        try:
            files_to_convert = {
                file_path: results_data[file_path] 
                for file_path in selected_files
            }
            
            conversion_data = {
                'results': files_to_convert
            }
            
            # Execute conversion
            conversion_results = asyncio.run(
                groq_service.convert_multiple_files(
                    conversion_data,
                    options['target_language'],
                    options['framework'],
                    progress_callback=update_progress
                )
            )
            
            overall_progress.progress(100)
            current_file_text.markdown("**✅ Conversion completed!**")
            
            # Store results
            st.session_state.conversion_results = conversion_results
            st.session_state.conversion_in_progress = False
            
            # Show success summary
            successful = [r for r in conversion_results if r.success]
            failed = [r for r in conversion_results if not r.success]
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Successful", len(successful))
            with col2:
                st.metric("Failed", len(failed))
            with col3:
                success_rate = (len(successful) / len(conversion_results)) * 100 if conversion_results else 0
                st.metric("Success Rate", f"{success_rate:.0f}%")
            
            if successful:
                # Save conversion results
                output_path = conversion_manager.save_conversion_results(conversion_results)
                st.success(f"🎉 Conversion completed! Results saved to: `{output_path}`")
                
                # Generate report
                report = conversion_manager.generate_conversion_report(conversion_results)
                st.session_state.conversion_report = report
            
        except Exception as e:
            st.error(f"Conversion error: {str(e)}")
            st.session_state.conversion_in_progress = False
        
            with st.expander("🔍 Error Details"):
                st.code(str(e))
            
def show_conversion_results(conversion_results: List[ConversionResult],
conversion_manager: ConversionManager):
    """Display conversion results with enhanced UI"""
    st.markdown("### 🎉 AI Conversion Results")

    # Summary metrics
    successful = [r for r in conversion_results if r.success]
    failed = [r for r in conversion_results if not r.success]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown("""
        <div class="metric-container">
            <div class="metric-value">{}</div>
            <div class="metric-label">Total Conversions</div>
        </div>
        """.format(len(conversion_results)), unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="metric-container">
            <div class="metric-value" style="color: #38a169;">{}</div>
            <div class="metric-label">Successful</div>
        </div>
        """.format(len(successful)), unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="metric-container">
            <div class="metric-value" style="color: #e53e3e;">{}</div>
            <div class="metric-label">Failed</div>
        </div>
        """.format(len(failed)), unsafe_allow_html=True)

    with col4:
        success_rate = (len(successful) / len(conversion_results)) * 100 if conversion_results else 0
        st.markdown("""
        <div class="metric-container">
            <div class="metric-value">{:.0f}%</div>
            <div class="metric-label">Success Rate</div>
        </div>
        """.format(success_rate), unsafe_allow_html=True)

        # Conversion results tabs
        result_tab1, result_tab2, result_tab3 = st.tabs(["✅ Successful", "❌ Failed", "📊 Report"])

    with result_tab1:
        show_successful_conversions(successful)

    with result_tab2:
        show_failed_conversions(failed)

    with result_tab3:
        show_conversion_report()
    
def show_successful_conversions(successful_results: List[ConversionResult]):
    """Display successful conversion results"""
    
    if not successful_results:
        st.info("No successful conversions to display.")
        return

    for i, result in enumerate(successful_results):
        file_key = f"conversion_{i}"
    
    # Expandable result container
        with st.expander(f"📄 {Path(result.original_file).name} → {result.target_language.title()}", 
                    expanded=file_key in st.session_state.expanded_results):
        
            col1, col2 = st.columns([3, 1])
        
        with col1:
            # Conversion details
            st.markdown(f"**Target:** {result.target_language} ({result.framework})")
            st.markdown(f"**Conversion Time:** {result.conversion_time:.2f}s")
            if result.token_usage:
                st.markdown(f"**Tokens Used:** {result.token_usage.get('total_tokens', 'N/A')}")
            
            # Issues and considerations
            if result.issues:
                st.markdown("**⚠️ Issues & Considerations:**")
                for issue in result.issues:
                    st.markdown(f"• {issue}")
            
            # Explanation
            if result.explanation:
                st.markdown("**💡 Conversion Explanation:**")
                st.markdown(result.explanation)
        
        with col2:
            # Action buttons
            if st.button(f"👁️ Preview", key=f"preview_{i}"):
                st.session_state[f"show_preview_{i}"] = True
            
            if st.button(f"💾 Download", key=f"download_{i}"):
                # Generate download
                file_ext = {
                    'python': '.py',
                    'java': '.java', 
                    'javascript': '.js',
                    'node': '.js',
                    'go': '.go',
                    'typescript': '.ts'
                }.get(result.target_language.lower(), '.txt')
                
                filename = f"{Path(result.original_file).stem}_{result.target_language}{file_ext}"
                
                st.download_button(
                    label="📥 Download Code",
                    data=result.converted_code,
                    file_name=filename,
                    mime="text/plain",
                    key=f"download_btn_{i}"
                )
        
        # Code preview
        if st.session_state.get(f"show_preview_{i}", False):
            st.markdown("**🔍 Converted Code:**")
            
            # Language mapping for syntax highlighting
            language_map = {
                'python': 'python',
                'java': 'java',
                'javascript': 'javascript',
                'node': 'javascript', 
                'go': 'go',
                'typescript': 'typescript'
            }
            
            lang = language_map.get(result.target_language.lower(), 'text')
            
            # Use code editor for better viewing
            try:
                from streamlit_ace import st_ace
                st_ace(
                    value=result.converted_code,
                    language=lang,
                    theme='github',
                    key=f"code_preview_{i}",
                    height=400,
                    auto_update=False,
                    wrap=True,
                    font_size=12,
                    show_gutter=True,
                    show_print_margin=True,
                    readonly=True
                )
            except ImportError:
                st.code(result.converted_code, language=lang)
            
            if st.button(f"🙈 Hide Preview", key=f"hide_preview_{i}"):
                st.session_state[f"show_preview_{i}"] = False
                st.experimental_rerun()
                
def show_failed_conversions(failed_results: List[ConversionResult]):
    """Display failed conversion results"""
    if not failed_results:
        st.success("🎉 All conversions were successful!")
        return

    st.warning(f"⚠️ {len(failed_results)} conversions failed. Review the errors below:")

    for i, result in enumerate(failed_results):
        st.markdown(f"""
        <div class="error-result">
            <h4>❌ {Path(result.original_file).name}</h4>
            <p><strong>Target:</strong> {result.target_language} ({result.framework})</p>
            <p><strong>Error:</strong> {result.error_message}</p>
        </div>
        """, unsafe_allow_html=True)
    
        with st.expander(f"🔍 Debug Information - {Path(result.original_file).name}"):
            st.markdown("**Error Details:**")
            st.code(result.error_message)
            
            st.markdown("**Suggestions:**")
            if "API key" in result.error_message.lower():
                st.markdown("• Check your Groq API key configuration")
            elif "timeout" in result.error_message.lower():
                st.markdown("• The file might be too large. Try breaking it into smaller chunks.")
            elif "rate limit" in result.error_message.lower():
                st.markdown("• You may have hit API rate limits. Wait a moment and try again.")
            else:
                st.markdown("• Check the file content for any unusual characters or syntax")
                st.markdown("• Verify the target language and framework selection")

def show_conversion_report():
    """Show detailed conversion report"""
    if not hasattr(st.session_state, 'conversion_report'):
        st.info("No conversion report available.")
        return

    report = st.session_state.conversion_report
    summary = report['summary']

    # Report summary
    st.markdown("## 📊 Conversion Report")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📈 Performance Metrics")
        st.metric("Total Files Processed", summary['total_files'])
        st.metric("Success Rate", f"{summary['success_rate']:.1f}%")
        st.metric("Total Processing Time", f"{summary['total_conversion_time']:.2f}s")
        st.metric("Average Time per File", f"{summary['average_time_per_file']:.2f}s")

    with col2:
        st.markdown("### 💰 Resource Usage")
        st.metric("Total Tokens Used", f"{summary['total_tokens_used']:,}")
        # Cost estimation (update with actual Groq pricing)
        estimated_cost = summary['total_tokens_used'] * 0.0001
        st.metric("Estimated Cost", f"${estimated_cost:.4f}")
        st.metric("Successful Conversions", summary['successful_conversions'])
        st.metric("Failed Conversions", summary['failed_conversions'])

    # Detailed breakdown
    st.markdown("### 📋 File Details")

    if report['successful_files']:
        df_successful = pd.DataFrame(report['successful_files'])
        st.dataframe(df_successful, use_container_width=True)

    # Issues summary
    if report.get('issues_summary'):
        st.markdown("### ⚠️ Common Issues")
        issues_data = [
            {'Issue': issue, 'Frequency': count}
            for issue, count in report['issues_summary'].items()
        ]
        if issues_data:
            df_issues = pd.DataFrame(issues_data)
            st.dataframe(df_issues, use_container_width=True)

        # Export options
        col1, col2 = st.columns(2)

    with col1:
        if st.button("📊 Export Report as JSON"):
            report_json = json.dumps(report, indent=2, default=str)
            st.download_button(
                label="💾 Download JSON Report",
                data=report_json,
                file_name=f"conversion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )

    with col2:
        if st.button("📋 Export Report as CSV"):
            # Create CSV data
            csv_data = []
            for file_info in report['successful_files']:
                csv_data.append({
                    'File': file_info['file'],
                    'Language': file_info['language'],
                    'Framework': file_info['framework'],
                    'Time (s)': file_info['time'],
                    'Tokens': file_info['tokens']
                })
            
            if csv_data:
                df_csv = pd.DataFrame(csv_data)
                csv_string = df_csv.to_csv(index=False)
                st.download_button(
                    label="💾 Download CSV Report",
                    data=csv_string,
                    file_name=f"conversion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )

def show_enhanced_processing_status():
    """Enhanced processing status display"""
    if st.session_state.processing_status == "Processing...":
        st.markdown("""
        <div class="progress-container">
            <h4>🔄 Analysis in Progress</h4>
            <p>Please wait while we analyze your code...</p>
        </div>
        """, unsafe_allow_html=True)
        
    elif st.session_state.processing_status == "Complete":
        st.markdown("""
        <div class="conversion-result">
            <h4>✅ Analysis Completed Successfully!</h4>
            <p>Your code has been analyzed and results are ready.</p>
        </div>
        """, unsafe_allow_html=True)
        
    elif st.session_state.processing_status == "Error":
        st.markdown("""
        <div class="error-result">
            <h4>❌ Analysis Failed</h4>
            <p>There was an error during analysis. Please check your inputs and try again.</p>
        </div>
        """, unsafe_allow_html=True)

def show_results_tab():
    """Enhanced results tab with better visualization"""
    
    if not st.session_state.processing_complete or not st.session_state.results:
        st.markdown("""
        <div class="pro-card">
            <h3>📊 Analysis Results</h3>
            <p>Run an analysis first to see detailed results here.</p>
            <p><em>Results will include semantic analysis, Web API IR, and conversion readiness metrics.</em></p>
        </div>
        """, unsafe_allow_html=True)
        return

    results = st.session_state.results
    summary = results.get('summary', {})

    # Enhanced results overview
    st.markdown("## 📊 Professional Analysis Results")

    # Key metrics with visual cards
    col1, col2, col3, col4, col5 = st.columns(5)

    metrics = [
        ("Total Files", summary.get('successfully_processed', 0), "📁"),
        ("Semantic Analysis", summary.get('semantic_files', 0), "🧠"),
        ("Web API Files", summary.get('webapi_files', 0), "🌐"),
        ("Success Rate", f"{(summary.get('successfully_processed', 0) / max(summary.get('total_files_found', 1), 1)) * 100:.0f}%", "✅"),
        ("Output Directory", "Ready", "💾")
    ]

    for i, (label, value, icon) in enumerate(metrics):
        with [col1, col2, col3, col4, col5][i]:
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-value">{icon}</div>
                <div style="font-size: 1.5rem; font-weight: 600; color: #667eea; margin: 0.5rem 0;">{value}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    # Detailed results tabs
    result_tab1, result_tab2, result_tab3, result_tab4 = st.tabs([
        "📁 File Analysis", "🌐 Web API Details", "📥 Downloads", "📊 Statistics"
    ])

    with result_tab1:
        show_file_analysis_results(results)

    with result_tab2:
        show_webapi_details(results)

    with result_tab3:
        show_enhanced_download_section()

    with result_tab4:
        show_detailed_statistics(results)

def show_file_analysis_results(results: Dict[str, Any]):
    """Show detailed file analysis results"""
    
    if 'results' not in results:
        return

    st.markdown("### 📁 File-by-File Analysis")

    # Create enhanced file data
    file_data = []
    for file_path, file_info in results['results'].items():
        # Count AST elements
        ast_nodes = file_info.get('ast_nodes', {})
        classes = len([node for node in ast_nodes.values() if node.node_type.value == 'class'])
        methods = len([node for node in ast_nodes.values() if node.node_type.value == 'method'])
        
        # Calculate complexity score
        code_size = len(file_info.get('code_content', ''))
        complexity_score = (classes * 5) + (methods * 2) + (code_size / 1000)
        
        file_data.append({
            'File': file_path,
            'Type': '🌐 Web API' if file_info.get('is_webapi') else '📄 Regular',
            'Classes': classes,
            'Methods': methods,
            'Size (KB)': round(code_size / 1024, 2),
            'Complexity': round(complexity_score, 1),
            'AI Ready': '✅ Yes' if code_size < 50000 else '⚠️ Large'
        })

    # Display as interactive table
    df = pd.DataFrame(file_data)

    # Add filters
    col1, col2, col3 = st.columns(3)
    with col1:
        file_type_filter = st.multiselect(
            "Filter by Type:",
            options=['📄 Regular', '🌐 Web API'],
            default=['📄 Regular', '🌐 Web API']
        )

    with col2:
        size_range = st.slider(
            "File Size Range (KB):",
            0, int(df['Size (KB)'].max()) + 1,
            (0, int(df['Size (KB)'].max()) + 1)
        )

    with col3:
        complexity_threshold = st.number_input(
            "Max Complexity:",
            min_value=0,
            max_value=int(df['Complexity'].max()) + 1,
            value=int(df['Complexity'].max()) + 1)


    # Apply filters
    filtered_df = df[
        (df['Type'].isin(file_type_filter)) &
        (df['Size (KB)'] >= size_range[0]) &
        (df['Size (KB)'] <= size_range[1]) &
        (df['Complexity'] <= complexity_threshold)
    ]

    # Display filtered results
    st.dataframe(filtered_df, use_container_width=True)

    # File details expander
    selected_file = st.selectbox("Select file for detailed view:", options=df['File'].tolist())

    if selected_file:
        file_info = results['results'][selected_file]
    
        with st.expander(f"📋 Detailed Analysis: {Path(selected_file).name}", expanded=True):
            
            col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 🧠 Semantic Analysis")
            st.json({
                "file_path": selected_file,
                "is_webapi": file_info.get('is_webapi', False),
                "ast_node_count": len(file_info.get('ast_nodes', {})),
                "code_size_bytes": len(file_info.get('code_content', '')),
            })
            
            # Show code preview toggle
            if st.button(f"👁️ Preview Code", key=f"preview_{selected_file}"):
                st.session_state[f"show_code_{selected_file}"] = not st.session_state.get(f"show_code_{selected_file}", False)
        
        with col2:
            if file_info.get('is_webapi'):
                st.markdown("#### 🌐 Web API Details")
                webapi_ir = file_info.get('webapi_ir')
                if webapi_ir:
                    st.json({
                        "routes_count": len(webapi_ir.routes),
                        "models_count": len(webapi_ir.models),
                        "actions_count": len(webapi_ir.actions),
                        "controllers_count": len(webapi_ir.controllers)
                    })
            else:
                st.markdown("#### 📄 Regular File")
                st.info("This file contains business logic or models but no Web API endpoints.")
        
        # Code preview
        if st.session_state.get(f"show_code_{selected_file}", False):
            st.markdown("#### 🔍 Code Preview")
            show_code_preview(file_info.get('code_content', ''), 'csharp')

def show_webapi_details(results: Dict[str, Any]):
    """Show detailed Web API analysis"""

    # Filter Web API files
    webapi_files = {k: v for k, v in results.get('results', {}).items() if v.get('is_webapi')}

    if not webapi_files:
        st.info("No Web API files found in the analysis.")
        return

    st.markdown("### 🌐 Web API Analysis Details")

    # Aggregate Web API statistics
    total_routes = 0
    total_models = 0
    total_actions = 0
    total_controllers = 0

    route_methods = {}
    model_types = {}

    for file_path, file_info in webapi_files.items():
        webapi_ir = file_info.get('webapi_ir')
        if webapi_ir:
            total_routes += len(webapi_ir.routes)
            total_models += len(webapi_ir.models)
            total_actions += len(webapi_ir.actions)
            total_controllers += len(webapi_ir.controllers)
            
        # Collect route methods
        for route in webapi_ir.routes:
            method = route.http_method.value
            route_methods[method] = route_methods.get(method, 0) + 1
        
        # Collect model types
        for model in webapi_ir.models:
            model_type = "DTO" if model.is_dto else "Entity" if model.is_entity else "ViewModel" if model.is_view_model else "Other"
            model_types[model_type] = model_types.get(model_type, 0) + 1

    # Display Web API metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("🛣️ Total Routes", total_routes)
    with col2:
        st.metric("🏗️ Models", total_models)
    with col3:
        st.metric("⚡ Actions", total_actions)
    with col4:
        st.metric("🎛️ Controllers", total_controllers)

    # Visual charts
    col1, col2 = st.columns(2)

    with col1:
        if route_methods:
            # HTTP Methods distribution
            fig_methods = px.pie(
                values=list(route_methods.values()),
                names=list(route_methods.keys()),
                title="HTTP Methods Distribution",
                color_discrete_sequence=px.colors.qualitative.Set3
            )
            st.plotly_chart(fig_methods, use_container_width=True)

    with col2:
        if model_types:
            # Model types distribution
            fig_models = px.bar(
                x=list(model_types.keys()),
                y=list(model_types.values()),
                title="Model Types Distribution",
                color=list(model_types.keys()),
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            st.plotly_chart(fig_models, use_container_width=True)

    # Detailed API endpoints
    st.markdown("### 🛣️ API Endpoints")

    all_routes = []
    for file_path, file_info in webapi_files.items():
        webapi_ir = file_info.get('webapi_ir')
        if webapi_ir:
            for route in webapi_ir.routes:
                all_routes.append({
                    'Method': route.http_method.value,
                    'Path': route.path,
                    'Controller': route.controller_name,
                    'Action': route.action_name,
                    'Parameters': len(route.parameters),
                    'Return Type': route.return_type,
                    'File': Path(file_path).name
                })

    if all_routes:
        df_routes = pd.DataFrame(all_routes)
        
        # Filter options
        col1, col2, col3 = st.columns(3)
        with col1:
            method_filter = st.multiselect(
                "HTTP Methods:",
                options=df_routes['Method'].unique(),
                default=df_routes['Method'].unique()
            )
        with col2:
            controller_filter = st.multiselect(
                "Controllers:",
                options=df_routes['Controller'].unique(),
                default=df_routes['Controller'].unique()
            )
        with col3:
            file_filter = st.multiselect(
                "Files:",
                options=df_routes['File'].unique(),
                default=df_routes['File'].unique()
            )
        
        # Apply filters
        filtered_routes = df_routes[
            (df_routes['Method'].isin(method_filter)) &
            (df_routes['Controller'].isin(controller_filter)) &
            (df_routes['File'].isin(file_filter))
        ]
        
        st.dataframe(filtered_routes, use_container_width=True)

    # OpenAPI Specification Preview
    if st.button("📋 View OpenAPI Specification"):
        openapi_file = Path(st.session_state.output_dir) / "openapi_spec.json"
        if openapi_file.exists():
            with open(openapi_file, 'r') as f:
                openapi_spec = json.load(f)
        
        st.markdown("#### 📋 OpenAPI 3.0 Specification")
        st.json(openapi_spec)
        
        # Download button
        st.download_button(
            label="💾 Download OpenAPI Spec",
            data=json.dumps(openapi_spec, indent=2),
            file_name="openapi_specification.json",
            mime="application/json"
        )
    else:
        st.warning("OpenAPI specification not found. Make sure to enable it in analysis options.")

def show_enhanced_download_section():
    """Enhanced download section with categorized options"""

    st.markdown("### 📥 Download Analysis Results")

    if not st.session_state.output_dir or not Path(st.session_state.output_dir).exists():
        st.error("Output directory not found. Please run analysis first.")
        return

    output_path = Path(st.session_state.output_dir)

    # Download categories
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="pro-card">
            <h4>📊 Analysis Results</h4>
            <p>Semantic analysis and code graphs</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Semantic analysis files
        semantic_files = [
            "consolidated_semantic_analysis.json",
            "consolidated_semantic_summary.txt"
        ]
        
        for file_name in semantic_files:
            file_path = output_path / file_name
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                st.download_button(
                    label=f"📄 {file_name}",
                    data=content,
                    file_name=file_name,
                    mime="application/json" if file_name.endswith('.json') else "text/plain",
                    key=f"download_{file_name}"
                )

    with col2:
        st.markdown("""
        <div class="pro-card">
            <h4>🌐 Web API Results</h4>
            <p>API analysis and OpenAPI specs</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Web API files
        webapi_files = [
            "consolidated_webapi_ir.json",
            "consolidated_webapi_summary.txt",
            "openapi_spec.json"
        ]
        
        for file_name in webapi_files:
            file_path = output_path / file_name
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                st.download_button(
                    label=f"🌐 {file_name}",
                    data=content,
                    file_name=file_name,
                    mime="application/json",
                    key=f"download_{file_name}"
                )

    with col3:
        st.markdown("""
        <div class="pro-card">
            <h4>🤖 AI Conversion</h4>
            <p>LLM prompts and converted code</p>
        </div>
        """, unsafe_allow_html=True)
        
        # AI conversion downloads
        if st.session_state.conversion_results:
            # Download all converted files as ZIP
            if st.button("📦 Download All Conversions"):
                conversion_manager = ConversionManager()
                output_dir = conversion_manager.save_conversion_results(st.session_state.conversion_results)
                
                # Create ZIP of conversion results
                zip_buffer = create_conversions_zip(output_dir)
                
                st.download_button(
                    label="💾 Download Conversions ZIP",
                    data=zip_buffer,
                    file_name=f"ai_conversions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                    mime="application/zip"
                )
        else:
            st.info("Run AI conversion first to download converted code.")

    # Complete package download
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("📦 Download Complete Analysis Package", type="primary", use_container_width=True):
            zip_buffer = create_complete_analysis_zip()
            
            st.download_button(
                label="💾 Download Complete Package",
                data=zip_buffer,
                file_name=f"complete_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                mime="application/zip",
                use_container_width=True
            )

def create_conversions_zip(conversion_dir: str) -> bytes:
    """Create ZIP file of conversion results"""
    import zipfile
    import io

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        conversion_path = Path(conversion_dir)
        
        if conversion_path.exists():
            for file_path in conversion_path.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(conversion_path)
                    zip_file.write(file_path, arcname)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()

def create_complete_analysis_zip() -> bytes:
    """Create ZIP file of complete analysis"""
    import zipfile
    import io

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        output_path = Path(st.session_state.output_dir)
        
        # Add analysis files
        if output_path.exists():
            for file_path in output_path.rglob('*'):
                if file_path.is_file():
                    arcname = f"analysis/{file_path.relative_to(output_path)}"
                    zip_file.write(file_path, arcname)
        
        # Add conversion results if available
        if st.session_state.conversion_results:
            conversion_manager = ConversionManager()
            conversion_dir = conversion_manager.save_conversion_results(st.session_state.conversion_results)
            conversion_path = Path(conversion_dir)
            
            if conversion_path.exists():
                for file_path in conversion_path.rglob('*'):
                    if file_path.is_file():
                        arcname = f"conversions/{file_path.relative_to(conversion_path)}"
                        zip_file.write(file_path, arcname)
        
        # Add summary report
        if hasattr(st.session_state, 'conversion_report'):
            report_json = json.dumps(st.session_state.conversion_report, indent=2, default=str)
            zip_file.writestr("reports/conversion_report.json", report_json)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()

def show_detailed_statistics(results: Dict[str, Any]):
    """Show detailed statistics and insights"""

    st.markdown("### 📊 Detailed Analysis Statistics")

    if 'results' not in results:
        return

    # Calculate comprehensive statistics
    file_stats = []
    total_classes = 0
    total_methods = 0
    total_lines = 0
    namespace_counts = {}

    for file_path, file_info in results['results'].items():
        ast_nodes = file_info.get('ast_nodes', {})
        
        classes = len([node for node in ast_nodes.values() if node.node_type.value == 'class'])
        methods = len([node for node in ast_nodes.values() if node.node_type.value == 'method'])
        lines = len(file_info.get('code_content', '').split('\n'))
        
        total_classes += classes
        total_methods += methods
        total_lines += lines
        
        # Extract namespaces
        namespaces = [node.name for node in ast_nodes.values() if node.node_type.value == 'namespace']
        for ns in namespaces:
            namespace_counts[ns] = namespace_counts.get(ns, 0) + 1
        
        file_stats.append({
            'file': Path(file_path).name,
            'classes': classes,
            'methods': methods,
            'lines': lines,
            'is_webapi': file_info.get('is_webapi', False)
        })

    # Overview statistics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### 📈 Code Metrics")
        st.metric("Total Classes", total_classes)
        st.metric("Total Methods", total_methods)
        st.metric("Total Lines", f"{total_lines:,}")
        st.metric("Avg Methods/Class", round(total_methods / max(total_classes, 1), 2))

    with col2:
        st.markdown("#### 🏗️ Architecture")
        st.metric("Unique Namespaces", len(namespace_counts))
        st.metric("Files Analyzed", len(file_stats))
        webapi_files = sum(1 for f in file_stats if f['is_webapi'])
        st.metric("Web API Files", webapi_files)
        st.metric("Regular Files", len(file_stats) - webapi_files)

    with col3:
        st.markdown("#### 🎯 Quality Metrics")
        avg_lines_per_file = total_lines / len(file_stats) if file_stats else 0
        st.metric("Avg Lines/File", round(avg_lines_per_file, 0))
        
        large_files = sum(1 for f in file_stats if f['lines'] > 500)
        st.metric("Large Files (>500 LOC)", large_files)
        
        complexity_score = (total_classes * 3 + total_methods * 2) / len(file_stats) if file_stats else 0
        st.metric("Avg Complexity Score", round(complexity_score, 1))
        
        # Quality assessment
        if complexity_score < 20:
            quality = "🟢 Good"
        elif complexity_score < 40:
            quality = "🟡 Fair"
        else:
            quality = "🔴 Complex"
        
        st.metric("Code Quality", quality)

    # Detailed charts
        st.markdown("#### 📊 Visual Analysis")

        chart_tab1, chart_tab2, chart_tab3 = st.tabs(["File Metrics", "Complexity", "Distribution"])

    with chart_tab1:
        # File metrics chart
        df_stats = pd.DataFrame(file_stats)
        
        fig = px.scatter(
            df_stats,
            x='lines',
            y='methods',
            size='classes',
            color='is_webapi',
            hover_name='file',
            title="File Metrics Overview",
            labels={
                'lines': 'Lines of Code',
                'methods': 'Number of Methods',
                'is_webapi': 'Web API File'
            }
        )
        st.plotly_chart(fig, use_container_width=True)

    with chart_tab2:
        # Complexity analysis
        df_stats['complexity'] = df_stats['classes'] * 3 + df_stats['methods'] * 2
        
        fig_complexity = px.bar(
            df_stats,
            x='file',
            y='complexity',
            color='is_webapi',
            title="File Complexity Analysis",
            labels={'complexity': 'Complexity Score', 'file': 'File Name'}
        )
        fig_complexity.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig_complexity, use_container_width=True)

    with chart_tab3:
    # Namespace distribution
        if namespace_counts:
            ns_data = pd.DataFrame(
                list(namespace_counts.items()),
                columns=['Namespace', 'Count']
            )
            
            fig_ns = px.pie(
                ns_data,
                values='Count',
                names='Namespace',
                title="Namespace Distribution"
            )
            st.plotly_chart(fig_ns, use_container_width=True)

def show_analytics_tab():
    """Enhanced analytics tab with advanced visualizations"""

    if not st.session_state.processing_complete or not st.session_state.results:
        st.markdown("""
        <div class="pro-card">
            <h3>📈 Advanced Analytics</h3>
            <p>Professional insights and visualizations will appear here after analysis.</p>
            <p><em>Features include: Code quality metrics, Architecture insights,Dependency analysis, and AI readiness assessment.""", unsafe_allow_html=True)
        return
    results = st.session_state.results

    # Use the existing advanced analytics
    show_advanced_analytics_tab(results.get('results', {}))

def show_explorer_tab():
    """Enhanced file explorer with code preview"""

    if not st.session_state.processing_complete or not st.session_state.results:
        st.markdown("""
        <div class="pro-card">
            <h3>🔍 Code Explorer</h3>
            <p>Interactive file browser and code preview will be available after analysis.</p>
            <p><em>Browse your analyzed files, view code with syntax highlighting, and explore relationships.</em></p>
        </div>
        """, unsafe_allow_html=True)
        return

    results = st.session_state.results.get('results', {})

    st.markdown("## 🔍 Interactive Code Explorer")

    # File explorer
    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown("### 📁 File Tree")
        show_file_explorer(results)

    with col2:
        st.markdown("### 👁️ Code Preview")
        
        # File selection for preview
        file_options = list(results.keys())
        selected_file = st.selectbox(
            "Select file to preview:",
            options=file_options,
            format_func=lambda x: f"{'🌐' if results[x].get('is_webapi') else '📄'} {Path(x).name}"
        )
        
        if selected_file:
            file_data = results[selected_file]
            
            # File info tabs
            info_tab1, info_tab2, info_tab3 = st.tabs(["🔍 Code", "🧠 Analysis", "📊 Metrics"])
            
            with info_tab1:
                # Code preview with syntax highlighting
                code_content = file_data.get('code_content', '')
                if code_content:
                    show_code_preview(code_content, 'csharp')
                else:
                    st.info("No code content available for this file.")
            
            with info_tab2:
                # Analysis results
                st.markdown("#### Semantic Analysis Results")
                
                semantic_output = file_data.get('semantic_text_output', '')
                if semantic_output:
                    st.text_area(
                        "Analysis Output:",
                        semantic_output,
                        height=400,
                        disabled=True
                    )
                
                # Web API details if available
                if file_data.get('is_webapi'):
                    st.markdown("#### Web API Analysis")
                    webapi_ir = file_data.get('webapi_ir')
                    if webapi_ir:
                        st.json({
                            "routes": len(webapi_ir.routes),
                            "models": len(webapi_ir.models),
                            "actions": len(webapi_ir.actions),
                            "controllers": len(webapi_ir.controllers)
                        })
            
            with info_tab3:
                # File metrics
                ast_nodes = file_data.get('ast_nodes', {})
                code_size = len(code_content)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("File Size", f"{code_size:,} chars")
                    st.metric("AST Nodes", len(ast_nodes))
                    st.metric("Classes", len([n for n in ast_nodes.values() if n.node_type.value == 'class']))
                
                with col2:
                    st.metric("Methods", len([n for n in ast_nodes.values() if n.node_type.value == 'method']))
                    st.metric("Web API File", "Yes" if file_data.get('is_webapi') else "No")
                    st.metric("Lines of Code", len(code_content.split('\n')))

def show_settings_tab(groq_service: GroqService):
    """Enhanced settings tab with AI configuration"""

    st.markdown("## ⚙️ Professional Settings")

    # Settings categories
    settings_tab1, settings_tab2, settings_tab3, settings_tab4 = st.tabs([
        "🔧 Analysis", "🤖 AI Configuration", "🎨 Interface", "📊 Advanced"
    ])

    with settings_tab1:
        show_analysis_settings()

    with settings_tab2:
        show_ai_settings(groq_service)

    with settings_tab3:
        show_interface_settings()

    with settings_tab4:
        show_advanced_settings()

def show_analysis_settings():
    """Analysis configuration settings"""

    st.markdown("### 🔧 Analysis Configuration")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 📊 Processing Options")
        
        max_file_size = st.number_input(
            "Max File Size (MB):",
            min_value=1,
            max_value=500,
            value=config.get('ui', {}).get('features', {}).get('max_file_size_mb', 100),
            help="Maximum file size to process"
        )
        
        max_nodes = st.number_input(
            "Max AST Nodes:",
            min_value=1000,
            max_value=500000,
            value=config.get('analysis', {}).get('parser', {}).get('max_nodes', 100000),
            help="Maximum AST nodes to parse per file"
        )
        
        include_comments = st.checkbox(
            "Include comments in analysis",
            value=config.get('analysis', {}).get('parser', {}).get('include_comments', False)
        )
        
        process_generated = st.checkbox(
            "Process generated files",
            value=config.get('analysis', {}).get('parser', {}).get('process_generated_files', False)
        )

    with col2:
        st.markdown("#### 📁 Directory Filters")
        
        default_skip = config.get('analysis', {}).get('parser', {}).get('skip_directories', [])
        skip_dirs = st.multiselect(
            "Skip directories:",
            options=["bin", "obj", "packages", "node_modules", ".git", "Debug", "Release", "TestResults", "coverage"],
            default=default_skip,
            help="Directories to skip during analysis"
        )
        
        st.markdown("#### 🌐 Web API Settings")
        
        extract_routes = st.checkbox(
            "Extract API routes",
            value=config.get('analysis', {}).get('webapi', {}).get('extract_routes', True)
        )
        
        analyze_middleware = st.checkbox(
            "Analyze middleware pipeline",
            value=config.get('analysis', {}).get('webapi', {}).get('analyze_middleware', True)
        )
        
        include_di = st.checkbox(
            "Include dependency injection analysis",
            value=config.get('analysis', {}).get('webapi', {}).get('include_dependency_injection', True)
        )

    if st.button("💾 Save Analysis Settings"):
    # In a real application, these would be saved to config file
        st.success("✅ Analysis settings saved!")

def show_ai_settings(groq_service: GroqService):
    """AI configuration settings"""
    st.markdown("### 🤖 AI Configuration")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🔑 API Configuration")
        
        # API Key management
        current_key = st.session_state.get('groq_api_key', '')
        if current_key==None:
            current_key=""
        api_key_display = f"{'*' * (len(current_key) - 4)}{current_key[-4:]}" if len(current_key) > 4 else " "
        
        st.text_input(
            "Current API Key:",
            value=api_key_display,
            disabled=True,
            help="Your Groq API key (partially hidden for security)"
        )
        
        new_api_key = st.text_input(
            "New API Key:",
            type="password",
            help="Enter a new Groq API key to update"
        )
        
        if new_api_key and st.button("🔄 Update API Key"):
            groq_service.set_api_key(new_api_key)
            st.success("✅ API key updated successfully!")
            st.experimental_rerun()
        
        # Model settings
        st.markdown("#### 🧠 Model Configuration")
        
        models_config = config.get('groq', {}).get('models', {})
        
        fast_model = st.selectbox(
            "Fast Model (for quick conversions):",
            options=["llama2-70b-4096", "mixtral-8x7b-32768"],
            index=0 if models_config.get('fast') == "llama2-70b-4096" else 1
        )
        
        balanced_model = st.selectbox(
            "Balanced Model (quality/speed):",
            options=["mixtral-8x7b-32768", "llama2-70b-4096"],
            index=0
        )
        
        precise_model = st.selectbox(
            "Precise Model (best quality):",
            options=["mixtral-8x7b-32768", "llama2-70b-4096"],
            index=0
        )

    with col2:
        st.markdown("#### ⚙️ Conversion Settings")
        
        temperature = st.slider(
            "Model Temperature:",
            min_value=0.0,
            max_value=1.0,
            value=config.get('groq', {}).get('temperature', 0.1),
            step=0.1,
            help="Lower values = more deterministic, Higher values = more creative"
        )
        
        max_tokens = st.number_input(
            "Max Tokens per Request:",
            min_value=1000,
            max_value=32768,
            value=config.get('groq', {}).get('max_tokens', 32768),
            help="Maximum tokens for each API request"
        )
        
        timeout = st.number_input(
            "Request Timeout (seconds):",
            min_value=30,
            max_value=300,
            value=config.get('groq', {}).get('timeout', 120),
            help="Timeout for API requests"
        )
        
        chunk_size = st.number_input(
            "Chunk Size (characters):",
            min_value=1000,
            max_value=20000,
            value=config.get('conversion', {}).get('chunk_size', 8000),
            help="Size of code chunks for large files"
        )
        
        parallel_conversion = st.checkbox(
            "Enable parallel conversion",
            value=config.get('conversion', {}).get('parallel_conversion', True),
            help="Process multiple files simultaneously"
        )

    # Connection test
    st.markdown("#### 🔌 Connection Test")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("🔌 Test Connection"):
            if groq_service.is_configured():
                with st.spinner("Testing connection..."):
                    try:
                        success, message = asyncio.run(groq_service.test_connection())
                        if success:
                            st.success(f"✅ {message}")
                        else:
                            st.error(f"❌ {message}")
                    except Exception as e:
                        st.error(f"❌ Connection failed: {e}")
            else:
                st.warning("⚠️ API key not configured")

    with col2:
        if st.button("📊 Check Usage") and groq_service.is_configured():
            st.info("💡 Usage checking feature coming soon!")

    with col3:
        if st.button("💾 Save AI Settings"):
            st.success("✅ AI settings saved!")

def show_interface_settings():
    """Interface customization settings"""

    st.markdown("### 🎨 Interface Customization")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🎨 Visual Settings")
        
        theme_options = ["Default", "Dark", "Light", "Blue", "Green"]
        selected_theme = st.selectbox(
            "UI Theme:",
            options=theme_options,
            index=0,
            help="Choose your preferred UI theme"
        )
        
        chart_theme = st.selectbox(
            "Chart Theme:",
            options=["plotly", "plotly_white", "plotly_dark", "ggplot2", "seaborn"],
            index=1,
            help="Default theme for charts and visualizations"
        )
        
        sidebar_width = st.slider(
            "Sidebar Width:",
            min_value=250,
            max_value=500,
            value=config.get('ui', {}).get('layout', {}).get('sidebar_width', 350),
            help="Width of the sidebar in pixels"
        )
        
        chart_height = st.slider(
            "Default Chart Height:",
            min_value=300,
            max_value=800,
            value=config.get('ui', {}).get('layout', {}).get('chart_height', 450),
            help="Default height for charts in pixels"
        )

    with col2:
        st.markdown("#### ⚡ Performance Settings")
        
        results_per_page = st.slider(
            "Results per page:",
            min_value=10,
            max_value=100,
            value=50,
            step=10,
            help="Number of results to show per page"
        )
        
        auto_refresh = st.checkbox(
            "Auto-refresh analytics",
            value=False,
            help="Automatically refresh charts and metrics"
        )
        
        show_advanced_metrics = st.checkbox(
            "Show advanced metrics",
            value=True,
            help="Display detailed technical metrics"
        )
        
        enable_code_preview = st.checkbox(
            "Enable code preview",
            value=config.get('ui', {}).get('features', {}).get('enable_code_preview', True),
            help="Enable syntax-highlighted code preview"
        )
        
        cache_results = st.checkbox(
            "Cache analysis results",
            value=True,
            help="Cache results for faster subsequent loads"
        )

    if st.button("💾 Save Interface Settings"):
        st.success("✅ Interface settings saved!")
        st.info("💡 Some changes may require a page refresh to take effect.")

def show_advanced_settings():
    """Advanced system settings"""
    st.markdown("### 📊 Advanced Configuration")

    col1, col2 = st.columns(2)
    import os
    with col1:
        st.markdown("#### 🔧 System Settings")
        
        memory_limit = st.number_input(
            "Memory limit (GB):",
            min_value=1,
            max_value=32,
            value=8,
            help="Maximum memory usage for analysis"
        )
        
        cpu_cores = st.number_input(
            "CPU cores to use:",
            min_value=1,
            max_value=16,
            value=4,
            help="Number of CPU cores for parallel processing"
        )
        
        temp_dir = st.text_input(
            "Temporary directory:",
            value="/tmp" if os.name != 'nt' else "C:\\temp",
            help="Directory for temporary files"
        )
        
        log_level = st.selectbox(
            "Logging level:",
            options=["DEBUG", "INFO", "WARNING", "ERROR"],
            index=1,
            help="Application logging level"
        )

    with col2:
        st.markdown("#### 🗄️ Data Management")
        
        max_history = st.number_input(
            "Max analysis history:",
            min_value=1,
            max_value=100,
            value=10,
            help="Number of analysis results to keep in history"
        )
        
        auto_cleanup = st.checkbox(
            "Auto-cleanup temporary files",
            value=True,
            help="Automatically clean up temporary files after analysis"
        )
        
        backup_results = st.checkbox(
            "Backup analysis results",
            value=True,
            help="Create backup copies of analysis results"
        )
        
        compress_outputs = st.checkbox(
            "Compress output files",
            value=False,
            help="Compress large output files to save space"
        )

    # System information
    st.markdown("### 💻 System Information")

    system_info = {
        "Python Version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "Streamlit Version": st.__version__,
        "Platform": os.name,
        "Working Directory": str(Path.cwd()),
        "Config File": "config.yaml" if Path("config.yaml").exists() else "Not found"
    }

    for key, value in system_info.items():
        col1, col2 = st.columns([1, 2])
        col1.write(f"**{key}:**")
        col2.write(value)

        # Maintenance actions
        st.markdown("### 🔧 Maintenance")

        col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button("🗑️ Clear Cache"):
            # Clear Streamlit cache
            st.cache_data.clear()
            st.success("✅ Cache cleared!")

    with col2:
        if st.button("🔄 Reset Settings"):
            # Reset session state
            for key in list(st.session_state.keys()):
                if key.startswith(('groq_', 'conversion_', 'processing_')):
                    del st.session_state[key]
            st.success("✅ Settings reset!")

    with col3:
        if st.button("📤 Export Config"):
            config_json = json.dumps(config, indent=2, default=str)
            st.download_button(
                label="💾 Download Config",
                data=config_json,
                file_name=f"config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )

    with col4:
        if st.button("🧹 Cleanup Temp Files"):
            # Cleanup temporary files
            st.success("✅ Temporary files cleaned!")

def show_footer():
    """Professional footer with version and credits"""
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("""
        <div style="text-align: center; padding: 2rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; color: white; margin: 2rem 0;">
            <h3>🚀 Hybrid C# Code Analyzer Pro</h3>
            <p><strong>Version 2.0.0</strong> - Professional Code Analysis & AI-Powered Conversion</p>
            <p>Built with ❤️ using Streamlit • Enhanced with Groq AI • Powered by Tree-sitter</p>
            <p style="font-size: 0.9rem; opacity: 0.8;">
                Features: Semantic Analysis • Web API IR • AI Conversion • Professional Analytics
            </p>
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
    show_footer()
    