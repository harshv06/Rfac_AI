import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import networkx as nx
from collections import defaultdict
import datetime
from pathlib import Path
class AdvancedAnalytics:
    """Advanced analytics for code analysis results"""
    
    def __init__(self, results_data):
        self.results = results_data
        self.metrics = self._calculate_metrics()
    
    def _calculate_metrics(self):
        """Calculate comprehensive metrics from results"""
        metrics = {
            'files': {},
            'overall': {},
            'dependencies': {},
            'complexity': {}
        }
        
        total_classes = 0
        total_methods = 0
        total_lines = 0
        dependency_graph = nx.DiGraph()
        
        for file_path, file_data in self.results.items():
            ast_nodes = file_data.get('ast_nodes', {})
            
            # File-level metrics
            classes = sum(1 for node in ast_nodes.values() if node.node_type.value == 'class')
            methods = sum(1 for node in ast_nodes.values() if node.node_type.value == 'method')
            lines = len(file_data.get('code_content', '').split('\n'))
            
            metrics['files'][file_path] = {
                'classes': classes,
                'methods': methods,
                'lines': lines,
                'is_webapi': file_data.get('is_webapi', False),
                'complexity': self._calculate_cyclomatic_complexity(ast_nodes),
                'maintainability': self._calculate_maintainability_index(ast_nodes, lines)
            }
            
            total_classes += classes
            total_methods += methods
            total_lines += lines
            
            # Build dependency graph
            self._extract_dependencies(ast_nodes, dependency_graph, file_path)
        
        metrics['overall'] = {
            'total_files': len(self.results),
            'total_classes': total_classes,
            'total_methods': total_methods,
            'total_lines': total_lines,
            'avg_methods_per_class': total_methods / max(total_classes, 1),
            'avg_lines_per_file': total_lines / len(self.results)
        }
        
        metrics['dependencies'] = self._analyze_dependencies(dependency_graph)
        
        return metrics
    
    def _calculate_cyclomatic_complexity(self, ast_nodes):
        """Calculate cyclomatic complexity"""
        complexity = 1  # Base complexity
        
        for node in ast_nodes.values():
            if node.node_type.value in ['if_statement', 'loop']:
                complexity += 1
            elif node.node_type.value == 'method':
                # Each method adds to complexity
                complexity += 1
        
        return complexity
    
    def _calculate_maintainability_index(self, ast_nodes, lines):
        """Calculate maintainability index (simplified)"""
        halstead_volume = len(ast_nodes)  # Simplified
        cyclomatic_complexity = self._calculate_cyclomatic_complexity(ast_nodes)
        
        # Simplified maintainability index calculation
        mi = max(0, (171 - 5.2 * (halstead_volume ** 0.23) - 
                     0.23 * cyclomatic_complexity - 
                     16.2 * (lines ** 0.5)) * 100 / 171)
        
        return round(mi, 2)
    
    def _extract_dependencies(self, ast_nodes, graph, file_path):
        """Extract dependencies and add to graph"""
        for node in ast_nodes.values():
            if node.node_type.value == 'method_call':
                # Add dependency edge
                graph.add_edge(file_path, node.name)
    
    def _analyze_dependencies(self, dependency_graph):
        """Analyze dependency patterns"""
        return {
            'total_dependencies': dependency_graph.number_of_edges(),
            'circular_dependencies': len(list(nx.simple_cycles(dependency_graph))),
            'most_depended': self._get_most_depended_files(dependency_graph),
            'dependency_depth': self._calculate_dependency_depth(dependency_graph)
        }
    
    def _get_most_depended_files(self, graph):
        """Get files with most dependencies"""
        in_degrees = dict(graph.in_degree())
        return sorted(in_degrees.items(), key=lambda x: x[1], reverse=True)[:5]
    
    def _calculate_dependency_depth(self, graph):
        """Calculate average dependency depth"""
        try:
            return nx.average_shortest_path_length(graph)
        except:
            return 0
    
    def show_quality_metrics(self):
        """Show code quality metrics dashboard"""
        
        st.markdown("### 🏆 Code Quality Dashboard")
        
        # Quality score calculation
        overall_quality = self._calculate_overall_quality()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Overall Quality Score",
                f"{overall_quality['score']}/100",
                delta=f"{overall_quality['grade']}"
            )
        
        with col2:
            st.metric(
                "Maintainability",
                f"{overall_quality['maintainability']:.1f}",
                delta="Good" if overall_quality['maintainability'] > 70 else "Needs Work"
            )
        
        with col3:
            st.metric(
                "Code Coverage", 
                f"{overall_quality['coverage']:.1f}%",
                delta="Target: 80%"
            )
        
        with col4:
            st.metric(
                "Technical Debt",
                overall_quality['debt_level'],
                delta=f"{overall_quality['debt_hours']} hours"
            )
        
        # Quality trends chart
        self._show_quality_trends()
    
    def _calculate_overall_quality(self):
        """Calculate overall code quality metrics"""
        
        total_maintainability = sum(
            file_metrics['maintainability'] 
            for file_metrics in self.metrics['files'].values()
        )
        avg_maintainability = total_maintainability / len(self.metrics['files'])
        
        # Simplified quality score calculation
        quality_score = min(100, max(0, avg_maintainability))
        
        if quality_score >= 80:
            grade = "A"
        elif quality_score >= 70:
            grade = "B"
        elif quality_score >= 60:
            grade = "C"
        else:
            grade = "D"
        
        return {
            'score': round(quality_score),
            'grade': grade,
            'maintainability': avg_maintainability,
            'coverage': 75.5,  # Mock coverage
            'debt_level': "Low" if quality_score > 70 else "Medium",
            'debt_hours': round(max(0, (100 - quality_score) * 0.5))
        }
    
    def _show_quality_trends(self):
        """Show quality trends over files"""
        
        # Prepare data for visualization
        file_quality_data = []
        
        for file_path, metrics in self.metrics['files'].items():
            file_quality_data.append({
                'File': Path(file_path).stem,
                'Maintainability': metrics['maintainability'],
                'Complexity': metrics['complexity'],
                'Lines': metrics['lines'],
                'Type': 'Web API' if metrics['is_webapi'] else 'Regular'
            })
        
        df = pd.DataFrame(file_quality_data)
        
        # Quality scatter plot
        fig = px.scatter(
            df,
            x='Complexity',
            y='Maintainability',
            size='Lines',
            color='Type',
            hover_name='File',
            title="Code Quality Analysis",
            labels={
                'Complexity': 'Cyclomatic Complexity',
                'Maintainability': 'Maintainability Index'
            }
        )
        
        # Add quality zones
        fig.add_shape(
            type="rect",
            x0=0, y0=70, x1=20, y1=100,
            fillcolor="green", opacity=0.2,
            line=dict(color="green", width=2)
        )
        fig.add_annotation(
            x=10, y=85, text="High Quality Zone",
            showarrow=False, font=dict(color="green", size=12)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def show_architecture_insights(self):
        """Show architectural insights and patterns"""
        
        st.markdown("### 🏗️ Architecture Insights")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Namespace distribution
            namespace_data = self._analyze_namespaces()
            
            fig_namespaces = px.treemap(
                values=list(namespace_data.values()),
                names=list(namespace_data.keys()),
                title="Namespace Distribution"
            )
            st.plotly_chart(fig_namespaces, use_container_width=True)
        
        with col2:
            # Component coupling analysis
            coupling_data = self._analyze_coupling()
            
            fig_coupling = px.bar(
                x=list(coupling_data.keys()),
                y=list(coupling_data.values()),
                title="Component Coupling Analysis",
                labels={'x': 'Component', 'y': 'Coupling Level'}
            )
            fig_coupling.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig_coupling, use_container_width=True)
    
    def _analyze_namespaces(self):
        """Analyze namespace distribution"""
        namespaces = defaultdict(int)
        
        for file_path, file_data in self.results.items():
            ast_nodes = file_data.get('ast_nodes', {})
            
            for node in ast_nodes.values():
                if node.node_type.value == 'namespace':
                    namespaces[node.name] += 1
        
        return dict(namespaces)
    
    def _analyze_coupling(self):
        """Analyze component coupling"""
        coupling = defaultdict(int)
        
        for file_path, file_data in self.results.items():
            ast_nodes = file_data.get('ast_nodes', {})
            
            # Count method calls as coupling indicators
            method_calls = sum(1 for node in ast_nodes.values() 
                             if node.node_type.value == 'method_call')
            
            component = Path(file_path).stem
            coupling[component] = method_calls
        
        return dict(coupling)

def show_advanced_analytics_tab(results_data):
    """Show advanced analytics tab"""
    
    if not results_data:
        st.info("No results data available for analytics.")
        return
    
    analytics = AdvancedAnalytics(results_data)
    
    # Quality metrics section
    analytics.show_quality_metrics()
    
    st.markdown("---")
    
    # Architecture insights section
    analytics.show_architecture_insights()
    
    st.markdown("---")
    
    # Export analytics button
    if st.button("📊 Export Analytics Report"):
        analytics_report = analytics.generate_report()
        st.download_button(
            label="📥 Download Report",
            data=analytics_report,
            file_name=f"analytics_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )