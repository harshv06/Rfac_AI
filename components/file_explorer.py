import streamlit as st
from pathlib import Path

def show_file_explorer(results_data):
    """Interactive file explorer for results"""
    
    st.markdown("### 📁 File Explorer")
    
    # Create file tree structure
    file_tree = {}
    
    for file_path in results_data.keys():
        parts = Path(file_path).parts
        current = file_tree
        
        for part in parts:
            if part not in current:
                current[part] = {}
            current = current[part]
    
    # Display file tree
    def render_tree(tree, level=0):
        for name, subtree in tree.items():
            if subtree:  # Directory
                with st.expander(f"📁 {name}", expanded=(level == 0)):
                    render_tree(subtree, level + 1)
            else:  # File
                st.write(f"📄 {name}")
    
    render_tree(file_tree)

def show_code_preview(file_content, language="csharp"):
    """Show syntax-highlighted code preview"""
    key=1
    try:
        from streamlit_ace import st_ace
        key=key+1
        st_ace(
            value=file_content,
            language=language,
            theme='github',
            key='code_preview',
            height=400,
            auto_update=False,
            wrap=True,
            font_size=12,
            show_gutter=True,
            show_print_margin=True,
            annotations=None,
            markers=None
        )
    except ImportError:
        st.code(file_content, language=language)