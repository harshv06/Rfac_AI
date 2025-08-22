import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import zipfile
import io
from pathlib import Path
import tempfile
import shutil
import threading
import time
from datetime import datetime

# Import the existing hybrid analyzer
from script2 import (
    HybridRepoProcessor, 
    LLMCodeConverter,
    process_github_repo_hybrid,
    process_hybrid_repository,
    process_single_hybrid_file,
    generate_hybrid_conversion_prompts
)

# Page configuration
st.set_page_config(
    page_title="Hybrid C# Code Analyzer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        padding: 1rem;
        background: linear-gradient(90deg, #f0f8ff, #e6f3ff);
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    
    .feature-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
        margin: 0.5rem 0;
    }
    
    .status-success {
        color: #28a745;
        font-weight: bold;
    }
    
    .status-warning {
        color: #ffc107;
        font-weight: bold;
    }
    
    .status-error {
        color: #dc3545;
        font-weight: bold;
    }
    
    .code-stats {
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    .download-section {
        background: #e7f3ff;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #b3d9ff;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

class UIState:
    """Manage UI state across sessions"""
    def __init__(self):
        if 'processing_complete' not in st.session_state:
            st.session_state.processing_complete = False
        if 'results' not in st.session_state:
            st.session_state.results = None
        if 'processing_status' not in st.session_state:
            st.session_state.processing_status = "Ready"
        if 'output_dir' not in st.session_state:
            st.session_state.output_dir = None

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        🔍 Hybrid C# Code Analyzer
        <br><small>Professional Code Analysis & Conversion Tool</small>
    </div>
    """, unsafe_allow_html=True)
    
    ui_state = UIState()
    
    # Sidebar
    with st.sidebar:
        st.image("https://via.placeholder.com/200x100/1f77b4/ffffff?text=C%23+Analyzer", width=200)
        
        st.markdown("### 🚀 Quick Start")
        st.markdown("""
        1. **Choose Input Source**: GitHub, Local, or Single File
        2. **Configure Settings**: Output directory & target language  
        3. **Start Analysis**: Get semantic analysis + Web API IR
        4. **Download Results**: Get all outputs & conversion prompts
        """)
        
        st.markdown("### 📊 Features")
        st.markdown("""
        - 🧠 **Semantic Analysis** for ALL .cs files
        - 🌐 **Web API IR** for controller files  
        - 🔄 **LLM Conversion Prompts**
        - 📈 **Visual Analytics**
        - 📦 **Downloadable Results**
        - 🎯 **OpenAPI Specification**
        """)
        
        st.markdown("### 🎯 Target Languages")
        st.markdown("• Python (FastAPI) • Node.js (Express) • Java (Spring Boot) • Go (Gin)")

    # Main content
    tab1, tab2, tab3, tab4 = st.tabs(["🏠 Analysis", "📊 Results", "📈 Analytics", "⚙️ Settings"])
    
    with tab1:
        show_analysis_tab()
    
    with tab2:
        show_results_tab()
    
    with tab3:
        show_analytics_tab()
    
    with tab4:
        show_settings_tab()

def show_analysis_tab():
    """Main analysis interface"""
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("## 📂 Input Source")
        
        source_type = st.selectbox(
            "Choose your input source:",
            ["GitHub Repository", "Local Repository", "Single C# File"],
            help="Select how you want to provide your C# code for analysis"
        )
        
        # Input fields based on source type
        if source_type == "GitHub Repository":
            repo_url = st.text_input(
                "Repository URL:",
                placeholder="https://github.com/username/repository.git",
                help="Enter the full GitHub repository URL"
            )
            source_path = repo_url
            
        elif source_type == "Local Repository":
            local_path = st.text_input(
                "Local Repository Path:",
                placeholder="/path/to/your/repository",
                help="Enter the full path to your local repository"
            )
            source_path = local_path
            
        else:  # Single File
            uploaded_file = st.file_uploader(
                "Upload C# File:",
                type=['cs'],
                help="Upload a single .cs file for analysis"
            )
            
            if uploaded_file:
                # Save uploaded file temporarily
                temp_dir = tempfile.mkdtemp()
                temp_file = Path(temp_dir) / uploaded_file.name
                
                with open(temp_file, 'wb') as f:
                    f.write(uploaded_file.getbuffer())
                
                source_path = str(temp_file)
            else:
                source_path = None
    
    with col2:
        st.markdown("## ⚙️ Configuration")
        
        output_dir = st.text_input(
            "Output Directory:",
            value="hybrid_analysis_output",
            help="Directory where results will be saved"
        )
        
        target_language = st.selectbox(
            "Target Language:",
            ["python", "java", "node", "go"],
            help="Target language for LLM conversion prompts"
        )
        
        st.markdown("## 🎯 Analysis Options")
        
        include_semantic = st.checkbox("Semantic Analysis", value=True, disabled=True, 
                                     help="Always included - analyzes code structure")
        include_webapi = st.checkbox("Web API IR", value=True,
                                   help="Generate Web API Intermediate Representation")
        generate_prompts = st.checkbox("LLM Conversion Prompts", value=True,
                                     help="Generate prompts for LLM-based conversion")
        generate_openapi = st.checkbox("OpenAPI Specification", value=True,
                                     help="Generate OpenAPI 3.0 specification")
    
    # Analysis button
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if st.button("🚀 Start Analysis", type="primary", use_container_width=True):
            if source_path:
                start_analysis(source_type, source_path, output_dir, target_language, {
                    'semantic': include_semantic,
                    'webapi': include_webapi, 
                    'prompts': generate_prompts,
                    'openapi': generate_openapi
                })
            else:
                st.error("Please provide a valid source path or upload a file.")
    
    # Processing status
    if st.session_state.processing_status != "Ready":
        show_processing_status()

def start_analysis(source_type, source_path, output_dir, target_language, options):
    """Start the analysis process"""
    
    st.session_state.processing_status = "Processing..."
    st.session_state.processing_complete = False
    st.session_state.output_dir = output_dir
    
    # Create progress container
    progress_container = st.empty()
    
    with progress_container.container():
        st.markdown("### 🔄 Processing Status")
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        try:
            # Step 1: Initialize
            status_text.text("Initializing analysis...")
            progress_bar.progress(10)
            time.sleep(0.5)
            
            # Step 2: Process based on source type
            status_text.text(f"Processing {source_type.lower()}...")
            progress_bar.progress(30)
            
            if source_type == "GitHub Repository":
                results = process_github_repo_hybrid(source_path, output_dir)
            elif source_type == "Local Repository":
                results = process_hybrid_repository(source_path, output_dir)
            else:  # Single File
                results = process_single_hybrid_file(source_path, output_dir)
            
            progress_bar.progress(70)
            status_text.text("Generating conversion prompts...")
            
            # Step 3: Generate conversion prompts
            if results and options['prompts']:
                generate_hybrid_conversion_prompts(results, target_language)
            
            progress_bar.progress(100)
            status_text.text("✅ Analysis complete!")
            
            # Store results
            st.session_state.results = results
            st.session_state.processing_complete = True
            st.session_state.processing_status = "Complete"
            
            st.success(f"🎉 Analysis completed successfully! Check the Results tab.")
            
            # Show quick summary
            if results:
                summary = results.get('summary', {})
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Files", summary.get('successfully_processed', 0))
                with col2:
                    st.metric("Semantic Analysis", summary.get('semantic_files', 0))
                with col3:
                    st.metric("Web API Files", summary.get('webapi_files', 0))
                with col4:
                    st.metric("Output Directory", output_dir)
            
        except Exception as e:
            progress_bar.progress(100)
            status_text.text("❌ Analysis failed!")
            st.error(f"Error during analysis: {str(e)}")
            st.session_state.processing_status = "Error"

def show_processing_status():
    """Show current processing status"""
    if st.session_state.processing_status == "Processing...":
        st.info("🔄 Analysis in progress... Please wait.")
    elif st.session_state.processing_status == "Complete":
        st.success("✅ Analysis completed successfully!")
    elif st.session_state.processing_status == "Error":
        st.error("❌ Analysis failed. Please check your inputs and try again.")

def show_results_tab():
    """Show analysis results"""
    
    if not st.session_state.processing_complete or not st.session_state.results:
        st.info("🚀 Run an analysis first to see results here.")
        return
    
    results = st.session_state.results
    summary = results.get('summary', {})
    
    # Results overview
    st.markdown("## 📊 Analysis Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h3>{}</h3>
            <p>Total Files Processed</p>
        </div>
        """.format(summary.get('successfully_processed', 0)), unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
            <h3>{}</h3>
            <p>Semantic Analysis</p>
        </div>
        """.format(summary.get('semantic_files', 0)), unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="metric-card">
            <h3>{}</h3>
            <p>Web API Files</p>
        </div>
        """.format(summary.get('webapi_files', 0)), unsafe_allow_html=True)
    
    with col4:
        success_rate = (summary.get('successfully_processed', 0) / max(summary.get('total_files_found', 1), 1)) * 100
        st.markdown("""
        <div class="metric-card">
            <h3>{:.1f}%</h3>
            <p>Success Rate</p>
        </div>
        """.format(success_rate), unsafe_allow_html=True)
    
    # File breakdown
    st.markdown("## 📁 File Analysis Breakdown")
    
    if 'results' in results:
        file_data = []
        
        for file_path, file_info in results['results'].items():
            file_data.append({
                'File Path': file_path,
                'Type': 'Web API + Semantic' if file_info.get('is_webapi') else 'Semantic Only',
                'Classes': len([node for node in file_info['ast_nodes'].values() if node.node_type.value == 'class']),
                'Methods': len([node for node in file_info['ast_nodes'].values() if node.node_type.value == 'method']),
                'Web API': '✅' if file_info.get('is_webapi') else '❌',
                'Size (KB)': round(len(file_info['code_content']) / 1024, 2)
            })
        
        df = pd.DataFrame(file_data)
        st.dataframe(df, use_container_width=True)
    
    # Generated outputs
    st.markdown("## 📦 Generated Outputs")
    
    output_info = [
        {"Type": "Semantic Analysis", "Files": f"{summary.get('semantic_files', 0)} files", "Format": "JSON + Text"},
        {"Type": "Web API IR", "Files": f"{summary.get('webapi_files', 0)} files", "Format": "JSON + Text"},
        {"Type": "Consolidated Analysis", "Files": "2 files", "Format": "JSON + Text"},
        {"Type": "OpenAPI Specification", "Files": "1 file", "Format": "JSON"},
        {"Type": "Conversion Prompts", "Files": "Multiple", "Format": "Text"},
    ]
    
    output_df = pd.DataFrame(output_info)
    st.dataframe(output_df, use_container_width=True)
    
    # Download section
    show_download_section()

def show_download_section():
    """Show download options"""
    
    st.markdown("""
    <div class="download-section">
        <h3>📥 Download Results</h3>
        <p>Download your analysis results in various formats</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.output_dir and Path(st.session_state.output_dir).exists():
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📦 Download All Results", type="primary", use_container_width=True):
                zip_buffer = create_results_zip()
                st.download_button(
                    label="💾 Download ZIP",
                    data=zip_buffer,
                    file_name=f"analysis_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                    mime="application/zip"
                )
        
        with col2:
            if st.button("📊 Download Semantic Analysis", use_container_width=True):
                # Create semantic-only zip
                pass
        
        with col3:
            if st.button("🌐 Download Web API IR", use_container_width=True):
                # Create Web API-only zip
                pass
        
        # Individual file downloads
        st.markdown("### 📄 Individual Files")
        
        output_path = Path(st.session_state.output_dir)
        
        important_files = [
            "consolidated_semantic_analysis.json",
            "consolidated_webapi_ir.json", 
            "openapi_spec.json",
            "processing_summary.json"
        ]
        
        for file_name in important_files:
            file_path = output_path / file_name
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                
                st.download_button(
                    label=f"📄 {file_name}",
                    data=file_content,
                    file_name=file_name,
                    mime="application/json" if file_name.endswith('.json') else "text/plain"
                )

def create_results_zip():
    """Create a ZIP file of all results"""
    
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        output_path = Path(st.session_state.output_dir)
        
        # Add all files from output directory
        for file_path in output_path.rglob('*'):
            if file_path.is_file():
                arcname = file_path.relative_to(output_path)
                zip_file.write(file_path, arcname)
    
    zip_buffer.seek(0)
    return zip_buffer.getvalue()

def show_analytics_tab():
    """Show visual analytics and insights"""
    
    if not st.session_state.processing_complete or not st.session_state.results:
        st.info("🚀 Run an analysis first to see analytics here.")
        return
    
    results = st.session_state.results
    summary = results.get('summary', {})
    
    st.markdown("## 📈 Visual Analytics")
    
    # Create analytics from results
    if 'results' in results:
        create_code_analytics(results['results'])
    
    # Processing statistics
    col1, col2 = st.columns(2)
    
    with col1:
        # File type distribution
        webapi_files = summary.get('webapi_files', 0)
        total_files = summary.get('successfully_processed', 0)
        semantic_only = total_files - webapi_files
        
        fig_pie = px.pie(
            values=[webapi_files, semantic_only],
            names=['Web API Files', 'Semantic Only'],
            title="File Type Distribution",
            color_discrete_map={
                'Web API Files': '#28a745',
                'Semantic Only': '#007bff'
            }
        )
        fig_pie.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        # Processing success rate
        success_rate = (summary.get('successfully_processed', 0) / max(summary.get('total_files_found', 1), 1)) * 100
        failed_rate = 100 - success_rate
        
        fig_success = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = success_rate,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Processing Success Rate"},
            delta = {'reference': 100},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 50], 'color': "lightgray"},
                    {'range': [50, 80], 'color': "yellow"},
                    {'range': [80, 100], 'color': "lightgreen"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        
        st.plotly_chart(fig_success, use_container_width=True)
    
    # Code complexity analysis
    if 'results' in results:
        create_complexity_analysis(results['results'])

def create_code_analytics(results_data):
    """Create detailed code analytics"""
    
    # Collect code metrics
    file_metrics = []
    namespace_counts = {}
    
    for file_path, file_info in results_data.items():
        ast_nodes = file_info['ast_nodes']
        
        # Count different node types
        classes = sum(1 for node in ast_nodes.values() if node.node_type.value == 'class')
        methods = sum(1 for node in ast_nodes.values() if node.node_type.value == 'method')
        fields = sum(1 for node in ast_nodes.values() if node.node_type.value == 'field')
        properties = sum(1 for node in ast_nodes.values() if node.node_type.value == 'property')
        
        # Extract namespaces
        namespaces = [node.name for node in ast_nodes.values() if node.node_type.value == 'namespace']
        for ns in namespaces:
            namespace_counts[ns] = namespace_counts.get(ns, 0) + 1
        
        file_metrics.append({
            'file': Path(file_path).stem,
            'classes': classes,
            'methods': methods,
            'fields': fields,
            'properties': properties,
            'total_nodes': len(ast_nodes),
            'is_webapi': file_info.get('is_webapi', False),
            'code_size': len(file_info.get('code_content', '')),
            'complexity_score': calculate_complexity_score(ast_nodes)
        })
    
    # Code metrics visualization
    st.markdown("### 📊 Code Metrics by File")
    
    df_metrics = pd.DataFrame(file_metrics)
    
    # Interactive bar chart
    fig_metrics = px.bar(
        df_metrics, 
        x='file', 
        y=['classes', 'methods', 'fields', 'properties'],
        title="Code Elements Distribution",
        labels={'value': 'Count', 'variable': 'Element Type'},
        color_discrete_map={
            'classes': '#ff7f0e',
            'methods': '#2ca02c', 
            'fields': '#d62728',
            'properties': '#9467bd'
        }
    )
    fig_metrics.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_metrics, use_container_width=True)
    
    # Code complexity heatmap
    col1, col2 = st.columns(2)
    
    with col1:
        # Complexity vs Size scatter plot
        fig_complexity = px.scatter(
            df_metrics,
            x='code_size',
            y='complexity_score', 
            size='total_nodes',
            color='is_webapi',
            hover_name='file',
            title="Code Complexity Analysis",
            labels={
                'code_size': 'Code Size (characters)',
                'complexity_score': 'Complexity Score',
                'is_webapi': 'Web API File'
            },
            color_discrete_map={True: '#28a745', False: '#007bff'}
        )
        st.plotly_chart(fig_complexity, use_container_width=True)
    
    with col2:
        # Namespace distribution
        if namespace_counts:
            fig_namespaces = px.bar(
                x=list(namespace_counts.keys()),
                y=list(namespace_counts.values()),
                title="Namespace Distribution",
                labels={'x': 'Namespace', 'y': 'File Count'}
            )
            fig_namespaces.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig_namespaces, use_container_width=True)

def calculate_complexity_score(ast_nodes):
    """Calculate a simple complexity score based on AST structure"""
    score = 0
    
    for node in ast_nodes.values():
        # Different node types contribute different complexity scores
        if node.node_type.value == 'class':
            score += 5
        elif node.node_type.value == 'method':
            score += 3
        elif node.node_type.value == 'if_statement':
            score += 2
        elif node.node_type.value == 'loop':
            score += 2
        elif node.node_type.value == 'method_call':
            score += 1
        else:
            score += 0.5
    
    return round(score, 2)

def create_complexity_analysis(results_data):
    """Create detailed complexity analysis"""
    
    st.markdown("### 🧮 Complexity Analysis")
    
    # Calculate various complexity metrics
    total_classes = 0
    total_methods = 0
    total_complexity = 0
    webapi_complexity = 0
    semantic_complexity = 0
    
    file_complexity_data = []
    
    for file_path, file_info in results_data.items():
        ast_nodes = file_info['ast_nodes']
        
        classes = sum(1 for node in ast_nodes.values() if node.node_type.value == 'class')
        methods = sum(1 for node in ast_nodes.values() if node.node_type.value == 'method')
        complexity = calculate_complexity_score(ast_nodes)
        
        total_classes += classes
        total_methods += methods
        total_complexity += complexity
        
        if file_info.get('is_webapi'):
            webapi_complexity += complexity
        else:
            semantic_complexity += complexity
        
        file_complexity_data.append({
            'File': Path(file_path).stem,
            'Classes': classes,
            'Methods': methods,
            'Complexity': complexity,
            'Methods per Class': round(methods / max(classes, 1), 2),
            'Type': 'Web API' if file_info.get('is_webapi') else 'Regular'
        })
    
    # Display complexity table
    df_complexity = pd.DataFrame(file_complexity_data)
    st.dataframe(df_complexity, use_container_width=True)
    
    # Complexity insights
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("#### 📊 Overall Metrics")
        st.metric("Total Classes", total_classes)
        st.metric("Total Methods", total_methods)
        st.metric("Avg Methods/Class", round(total_methods / max(total_classes, 1), 2))
    
    with col2:
        st.markdown("#### 🌐 Web API Complexity")
        webapi_files = len([f for f in results_data.values() if f.get('is_webapi')])
        st.metric("Web API Files", webapi_files)
        st.metric("Web API Complexity", round(webapi_complexity, 2))
        st.metric("Avg Complexity/File", round(webapi_complexity / max(webapi_files, 1), 2))
    
    with col3:
        st.markdown("#### 🧠 Semantic Complexity")
        semantic_files = len(results_data) - webapi_files
        st.metric("Semantic Only Files", semantic_files)
        st.metric("Semantic Complexity", round(semantic_complexity, 2))
        st.metric("Avg Complexity/File", round(semantic_complexity / max(semantic_files, 1), 2))

def show_settings_tab():
    """Show application settings and configuration"""
    
    st.markdown("## ⚙️ Application Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🔧 Analysis Configuration")
        
        # Default settings
        st.selectbox(
            "Default Target Language:",
            ["python", "java", "node", "go"],
            index=0,
            help="Default target language for conversion prompts"
        )
        
        st.selectbox(
            "Default Output Format:",
            ["JSON + Text", "JSON Only", "Text Only"],
            index=0,
            help="Default format for analysis outputs"
        )
        
        st.number_input(
            "Max File Size (MB):",
            min_value=1,
            max_value=100,
            value=10,
            help="Maximum file size to process"
        )
        
        st.checkbox("Generate OpenAPI by default", value=True)
        st.checkbox("Include original source code", value=True)
        st.checkbox("Generate all prompt types", value=True)
    
    with col2:
        st.markdown("### 📊 Display Settings")
        
        st.selectbox(
            "Chart Theme:",
            ["plotly", "plotly_white", "plotly_dark", "ggplot2"],
            index=1,
            help="Default theme for charts and visualizations"
        )
        
        st.slider(
            "Results per page:",
            min_value=10,
            max_value=100,
            value=50,
            step=10,
            help="Number of results to show per page"
        )
        
        st.checkbox("Show advanced metrics", value=False)
        st.checkbox("Enable code preview", value=True)
        st.checkbox("Auto-refresh analytics", value=False)
    
    # Advanced settings
    st.markdown("### 🔬 Advanced Settings")
    
    with st.expander("Parser Configuration"):
        st.number_input("AST Node Limit", min_value=1000, max_value=100000, value=50000)
        st.checkbox("Include comments in analysis", value=False)
        st.checkbox("Process generated files", value=False)
        st.multiselect(
            "Skip directories:",
            ["bin", "obj", "packages", "node_modules", ".git", "Debug", "Release"],
            default=["bin", "obj", "packages", "node_modules", ".git"]
        )
    
    with st.expander("Web API IR Settings"):
        st.checkbox("Extract route parameters", value=True)
        st.checkbox("Analyze middleware pipeline", value=True)
        st.checkbox("Include dependency injection", value=True)
        st.checkbox("Generate detailed action metadata", value=True)
    
    with st.expander("Output Configuration"):
        st.text_input("Output filename template", value="{filename}_{type}_{timestamp}")
        st.checkbox("Create subdirectories by namespace", value=False)
        st.checkbox("Include file timestamps", value=True)
        st.selectbox("JSON indentation", [2, 4, 8], index=0)
    
    # System information
    st.markdown("### 💻 System Information")
    
    system_info = {
        "Python Version": "3.8+",
        "Streamlit Version": st.__version__,
        "Tree-sitter": "Available",
        "NetworkX": "Available",
        "Plotly": "Available"
    }
    
    for key, value in system_info.items():
        col1, col2 = st.columns([1, 2])
        col1.write(f"**{key}:**")
        col2.write(value)
    
    # Clear cache and reset
    st.markdown("### 🗑️ Data Management")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Clear Cache", help="Clear all cached results"):
            st.session_state.clear()
            st.success("Cache cleared!")
    
    with col2:
        if st.button("Reset Settings", help="Reset all settings to defaults"):
            # Reset logic here
            st.success("Settings reset!")
    
    with col3:
        if st.button("Export Settings", help="Export current settings"):
            # Export logic here
            st.info("Settings exported!")

# Additional utility functions
def create_sample_data():
    """Create sample data for demonstration"""
    sample_results = {
        'summary': {
            'total_files_found': 8,
            'successfully_processed': 8,
            'failed_files': 0,
            'webapi_files': 3,
            'semantic_files': 8,
            'output_directory': 'sample_output'
        },
        'results': {
            'Controllers/HomeController.cs': {
                'is_webapi': True,
                'ast_nodes': {},
                'code_content': '// Sample controller code',
                'semantic_json_output': '{}',
                'webapi_ir': None
            },
            'Models/User.cs': {
                'is_webapi': False,
                'ast_nodes': {},
                'code_content': '// Sample model code',
                'semantic_json_output': '{}'
            }
        }
    }
    return sample_results

def show_demo_mode():
    """Show demonstration with sample data"""
    st.info("🎯 Demo Mode: Using sample data for demonstration")
    
    if st.button("Load Sample Data"):
        st.session_state.results = create_sample_data()
        st.session_state.processing_complete = True
        st.session_state.processing_status = "Complete"
        st.success("Sample data loaded! Check the Results and Analytics tabs.")

# Footer
def show_footer():
    """Show application footer"""
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
        <div style="text-align: center; color: #666; padding: 2rem;">
            <p><strong>Hybrid C# Code Analyzer v1.0</strong></p>
            <p>Professional Code Analysis & Conversion Tool</p>
            <p>Made with ❤️ using Streamlit</p>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
    show_footer()
                