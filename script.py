import tree_sitter_c_sharp as tsc_sharp
from tree_sitter import Language, Parser, Node
import networkx as nx
import json
import os
import glob
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import tempfile
import shutil

class NodeType(Enum):
    CLASS = "class"
    METHOD = "method"
    FIELD = "field"
    PROPERTY = "property"
    VARIABLE = "variable"
    STATEMENT = "statement"
    EXPRESSION = "expression"
    PARAMETER = "parameter"
    NAMESPACE = "namespace"
    USING = "using"
    IF_STATEMENT = "if_statement"
    LOOP = "loop"
    CALL = "method_call"

@dataclass
class ASTNode:
    id: str
    node_type: NodeType
    name: str
    text: str
    start_point: tuple
    end_point: tuple
    parent_id: Optional[str] = None
    children_ids: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.children_ids is None:
            self.children_ids = []
        if self.metadata is None:
            self.metadata = {}

class CSharpParser:
    def __init__(self):
        # Updated initialization for current tree-sitter API
        self.language = Language(tsc_sharp.language())
        self.parser = Parser(self.language)
        self.node_counter = 0
        self.ast_nodes = {}
        
    def parse_code(self, code: str) -> Dict[str, ASTNode]:
        """Parse C# code and return AST nodes dictionary"""
        tree = self.parser.parse(bytes(code, "utf8"))
        self.node_counter = 0
        self.ast_nodes = {}
        
        root_node = self._create_ast_node(tree.root_node, code)
        self._traverse_tree(tree.root_node, code, root_node.id)
        
        return self.ast_nodes
    
    def _create_ast_node(self, node: Node, source_code: str, parent_id: str = None) -> ASTNode:
        """Create an AST node from tree-sitter node"""
        node_id = f"node_{self.node_counter}"
        self.node_counter += 1
        
        node_type = self._map_node_type(node.type)
        node_text = source_code[node.start_byte:node.end_byte]
        node_name = self._extract_node_name(node, source_code)
        
        ast_node = ASTNode(
            id=node_id,
            node_type=node_type,
            name=node_name,
            text=node_text.strip(),
            start_point=(node.start_point.row, node.start_point.column),
            end_point=(node.end_point.row, node.end_point.column),
            parent_id=parent_id,
            metadata=self._extract_metadata(node, source_code)
        )
        
        self.ast_nodes[node_id] = ast_node
        return ast_node
    
    def _traverse_tree(self, node: Node, source_code: str, parent_id: str):
        """Recursively traverse the tree and create AST nodes"""
        current_ast_node = self.ast_nodes[parent_id]
        
        for child in node.children:
            child_ast_node = self._create_ast_node(child, source_code, parent_id)
            current_ast_node.children_ids.append(child_ast_node.id)
            self._traverse_tree(child, source_code, child_ast_node.id)
    
    def _map_node_type(self, tree_sitter_type: str) -> NodeType:
        """Map tree-sitter node types to our NodeType enum"""
        mapping = {
            'class_declaration': NodeType.CLASS,
            'method_declaration': NodeType.METHOD,
            'constructor_declaration': NodeType.METHOD,
            'field_declaration': NodeType.FIELD,
            'property_declaration': NodeType.PROPERTY,
            'variable_declaration': NodeType.VARIABLE,
            'local_variable_declaration': NodeType.VARIABLE,
            'parameter': NodeType.PARAMETER,
            'namespace_declaration': NodeType.NAMESPACE,
            'using_directive': NodeType.USING,
            'if_statement': NodeType.IF_STATEMENT,
            'for_statement': NodeType.LOOP,
            'while_statement': NodeType.LOOP,
            'foreach_statement': NodeType.LOOP,
            'invocation_expression': NodeType.CALL,
            'assignment_expression': NodeType.STATEMENT,
            'return_statement': NodeType.STATEMENT,
            'expression_statement': NodeType.STATEMENT,
        }
        return mapping.get(tree_sitter_type, NodeType.EXPRESSION)
    
    def _extract_node_name(self, node: Node, source_code: str) -> str:
        """Extract meaningful name from node"""
        if node.type in ['class_declaration', 'method_declaration', 'constructor_declaration']:
            for child in node.children:
                if child.type == 'identifier':
                    return source_code[child.start_byte:child.end_byte]
        elif node.type == 'variable_declaration':
            # Find variable name
            for child in node.children:
                if child.type == 'variable_declarator':
                    for subchild in child.children:
                        if subchild.type == 'identifier':
                            return source_code[subchild.start_byte:subchild.end_byte]
        elif node.type == 'identifier':
            return source_code[node.start_byte:node.end_byte]
        
        return node.type
    
    def _extract_metadata(self, node: Node, source_code: str) -> Dict[str, Any]:
        """Extract additional metadata from node"""
        metadata = {
            'tree_sitter_type': node.type,
            'has_children': len(node.children) > 0,
            'child_count': len(node.children)
        }
        
        # Add specific metadata based on node type
        if node.type == 'method_declaration':
            metadata.update(self._extract_method_metadata(node, source_code))
        elif node.type == 'class_declaration':
            metadata.update(self._extract_class_metadata(node, source_code))
        
        return metadata
    
    def _extract_method_metadata(self, node: Node, source_code: str) -> Dict[str, Any]:
        """Extract method-specific metadata"""
        metadata = {}
        modifiers = []
        return_type = None
        parameters = []
        
        for child in node.children:
            if child.type == 'modifier':
                modifiers.append(source_code[child.start_byte:child.end_byte])
            elif child.type in ['predefined_type', 'identifier'] and return_type is None:
                # Check if this identifier comes before parameter list
                return_type = source_code[child.start_byte:child.end_byte]
            elif child.type == 'parameter_list':
                parameters = self._extract_parameters(child, source_code)
        
        metadata.update({
            'modifiers': modifiers,
            'return_type': return_type,
            'parameters': parameters
        })
        
        return metadata
    
    def _extract_class_metadata(self, node: Node, source_code: str) -> Dict[str, Any]:
        """Extract class-specific metadata"""
        metadata = {}
        modifiers = []
        base_classes = []
        
        for child in node.children:
            if child.type == 'modifier':
                modifiers.append(source_code[child.start_byte:child.end_byte])
            elif child.type == 'base_list':
                # Extract base classes/interfaces
                for subchild in child.children:
                    if subchild.type == 'identifier':
                        base_classes.append(source_code[subchild.start_byte:subchild.end_byte])
        
        metadata.update({
            'modifiers': modifiers,
            'base_classes': base_classes
        })
        
        return metadata
    
    def _extract_parameters(self, parameter_list_node: Node, source_code: str) -> List[Dict[str, str]]:
        """Extract parameter information"""
        parameters = []
        for child in parameter_list_node.children:
            if child.type == 'parameter':
                param_type = None
                param_name = None
                for subchild in child.children:
                    if subchild.type in ['predefined_type', 'identifier'] and param_type is None:
                        param_type = source_code[subchild.start_byte:subchild.end_byte]
                    elif subchild.type == 'identifier' and param_type is not None:
                        param_name = source_code[subchild.start_byte:subchild.end_byte]
                
                if param_name:
                    parameters.append({
                        'type': param_type or 'unknown',
                        'name': param_name
                    })
        
        return parameters

class CodeGraphBuilder:
    def __init__(self):
        self.graph = nx.DiGraph()
    
    def build_graph(self, ast_nodes: Dict[str, ASTNode]) -> nx.DiGraph:
        """Build a NetworkX graph from AST nodes"""
        self.graph.clear()
        
        # Add nodes to graph
        for node_id, ast_node in ast_nodes.items():
            self.graph.add_node(
                node_id,
                **asdict(ast_node)
            )
        
        # Add edges based on parent-child relationships
        for node_id, ast_node in ast_nodes.items():
            for child_id in ast_node.children_ids:
                self.graph.add_edge(node_id, child_id, relationship="parent_child")
        
        # Add additional semantic edges
        self._add_semantic_edges(ast_nodes)
        
        return self.graph
    
    def _add_semantic_edges(self, ast_nodes: Dict[str, ASTNode]):
        """Add semantic relationships between nodes"""
        # Find method calls and create call edges
        method_nodes = {nid: node for nid, node in ast_nodes.items() 
                       if node.node_type == NodeType.METHOD}
        call_nodes = {nid: node for nid, node in ast_nodes.items() 
                     if node.node_type == NodeType.CALL}
        
        for call_id, call_node in call_nodes.items():
            for method_id, method_node in method_nodes.items():
                if method_node.name in call_node.text:
                    self.graph.add_edge(call_id, method_id, relationship="calls")
    
    def export_for_llm(self, output_format: str = "json") -> str:
        """Export graph in LLM-friendly format"""
        if output_format == "json":
            return self._export_json()
        elif output_format == "text":
            return self._export_text()
        else:
            raise ValueError("Unsupported format")
    
    def _export_json(self) -> str:
        """Export as JSON structure"""
        graph_data = {
            "nodes": [],
            "edges": []
        }
        
        for node_id, data in self.graph.nodes(data=True):
            node_data = dict(data)
            # Convert enum to string for JSON serialization
            if 'node_type' in node_data and hasattr(node_data['node_type'], 'value'):
                node_data['node_type'] = node_data['node_type'].value
            graph_data["nodes"].append(node_data)
        
        for source, target, data in self.graph.edges(data=True):
            graph_data["edges"].append({
                "source": source,
                "target": target,
                **data
            })
        
        return json.dumps(graph_data, indent=2, default=str)
    
    def _export_text(self) -> str:
        """Export as human-readable text"""
        output = ["=== Code Structure Analysis ===\n"]
        
        # Group nodes by type
        nodes_by_type = {}
        for node_id, data in self.graph.nodes(data=True):
            node_type = data.get('node_type', 'unknown')
            if hasattr(node_type, 'value'):
                node_type = node_type.value
            
            if node_type not in nodes_by_type:
                nodes_by_type[node_type] = []
            nodes_by_type[node_type].append((node_id, data))
        
        # Output by type
        for node_type, nodes in nodes_by_type.items():
            output.append(f"\n{node_type.upper()}S:")
            for node_id, data in nodes:
                name = data.get('name', 'unnamed')
                output.append(f"  - {name} ({node_id})")
                if data.get('metadata'):
                    for key, value in data['metadata'].items():
                        if key not in ['tree_sitter_type', 'has_children', 'child_count']:
                            output.append(f"    {key}: {value}")
        
        # Add relationships
        output.append("\nRELATIONSHIPS:")
        for source, target, data in self.graph.edges(data=True):
            relationship = data.get('relationship', 'connected_to')
            source_name = self.graph.nodes[source].get('name', source)
            target_name = self.graph.nodes[target].get('name', target)
            output.append(f"  {source_name} {relationship} {target_name}")
        
        return "\n".join(output)

class GitHubRepoProcessor:
    def __init__(self, output_dir: str = "parsed_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.parser = CSharpParser()
        self.graph_builder = CodeGraphBuilder()
        
    def clone_repo(self, repo_url: str, local_path: str = None) -> str:
        """Clone GitHub repository to local directory"""
        if local_path is None:
            local_path = tempfile.mkdtemp(prefix="csharp_repo_")
        
        try:
            print(f"Cloning repository {repo_url} to {local_path}")
            subprocess.run(['git', 'clone', repo_url, local_path], 
                         check=True, capture_output=True, text=True)
            return local_path
        except subprocess.CalledProcessError as e:
            print(f"Error cloning repository: {e}")
            raise
    
    def find_cs_files(self, repo_path: str) -> List[Path]:
        """Find all .cs files in the repository"""
        repo_path = Path(repo_path)
        cs_files = []
        
        # Search for .cs files recursively
        for cs_file in repo_path.rglob("*.cs"):
            # Skip certain directories
            skip_dirs = {'bin', 'obj', '.git', 'packages', 'node_modules'}
            if not any(skip_dir in cs_file.parts for skip_dir in skip_dirs):
                cs_files.append(cs_file)
        
        print(f"Found {len(cs_files)} C# files")
        return cs_files
    
    def process_file(self, cs_file_path: Path, repo_root: Path) -> Dict[str, Any]:
        """Process a single C# file"""
        try:
            # Read file content
            with open(cs_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                code_content = f.read()
            
            if not code_content.strip():
                print(f"Skipping empty file: {cs_file_path}")
                return None
            
            # Parse the code
            ast_nodes = self.parser.parse_code(code_content)
            
            # Build graph
            graph = self.graph_builder.build_graph(ast_nodes)
            
            # Get relative path for naming
            relative_path = cs_file_path.relative_to(repo_root)
            
            # Export to different formats
            json_output = self.graph_builder.export_for_llm("json")
            text_output = self.graph_builder.export_for_llm("text")
            
            return {
                'file_path': str(relative_path),
                'absolute_path': str(cs_file_path),
                'json_output': json_output,
                'text_output': text_output,
                'graph': graph,
                'ast_nodes': ast_nodes,
                'code_content': code_content
            }
            
        except Exception as e:
            print(f"Error processing file {cs_file_path}: {e}")
            return None
    
    def save_file_output(self, file_data: Dict[str, Any]):
        """Save output for a single file"""
        if not file_data:
            return
            
        # Create directory structure
        file_path = Path(file_data['file_path'])
        output_subdir = self.output_dir / file_path.parent
        output_subdir.mkdir(parents=True, exist_ok=True)
        
        # Base filename without extension
        base_name = file_path.stem
        
        # Save JSON output
        json_file = output_subdir / f"{base_name}_graph.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            f.write(file_data['json_output'])
        
        # Save text analysis
        text_file = output_subdir / f"{base_name}_analysis.txt"
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(f"Original File: {file_data['file_path']}\n")
            f.write("=" * 50 + "\n\n")
            f.write(file_data['text_output'])
        
        # Save original code for reference
        code_file = output_subdir / f"{base_name}_original.cs"
        with open(code_file, 'w', encoding='utf-8') as f:
            f.write(file_data['code_content'])
        
        print(f"Saved outputs for: {file_data['file_path']}")
    
    def process_repository(self, repo_path: str, save_files: bool = True) -> Dict[str, Any]:
        """Process entire repository"""
        repo_path = Path(repo_path)
        
        # Find all C# files
        cs_files = self.find_cs_files(repo_path)
        
        if not cs_files:
            print("No C# files found in the repository")
            return {}
        
        results = {}
        processed_count = 0
        
        print(f"Processing {len(cs_files)} C# files...")
        
        for cs_file in cs_files:
            print(f"Processing: {cs_file.relative_to(repo_path)}")
            
            file_data = self.process_file(cs_file, repo_path)
            
            if file_data:
                results[str(cs_file.relative_to(repo_path))] = file_data
                
                if save_files:
                    self.save_file_output(file_data)
                
                processed_count += 1
        
        # Create summary
        summary = {
            'total_files_found': len(cs_files),
            'successfully_processed': processed_count,
            'failed_files': len(cs_files) - processed_count,
            'output_directory': str(self.output_dir)
        }
        
        # Save summary
        if save_files:
            summary_file = self.output_dir / "processing_summary.json"
            with open(summary_file, 'w') as f:
                json.dump(summary, f, indent=2)
        
        print(f"\nProcessing complete!")
        print(f"Successfully processed: {processed_count}/{len(cs_files)} files")
        print(f"Output saved to: {self.output_dir}")
        
        return {
            'results': results,
            'summary': summary
        }

class LLMCodeConverter:
    def __init__(self, model_client=None):
        self.model_client = model_client
    
    def create_conversion_prompt(self, graph_json: str, target_language: str, original_file_path: str = "") -> str:
        """Create prompt for LLM to convert code"""
        prompt = f"""
You are a code conversion expert. I have parsed C# code from file '{original_file_path}' into a graph structure representation. 
Please convert this code structure to {target_language}.

Here's the parsed code graph in JSON format:
{graph_json}

Please provide:
1. The converted {target_language} code
2. Explanation of major changes made
3. Any potential issues or considerations

Maintain the same structure and logic while adapting to {target_language} conventions.
        """
        return prompt
    
    def process_repository_for_conversion(self, results: Dict[str, Any], target_language: str, output_dir: str = "llm_conversion_prompts"):
        """Create LLM conversion prompts for all files in repository"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        for file_path, file_data in results['results'].items():
            prompt = self.create_conversion_prompt(
                file_data['json_output'], 
                target_language, 
                file_path
            )
            
            # Save prompt to file
            prompt_file = output_path / f"{Path(file_path).stem}_to_{target_language.lower()}_prompt.txt"
            
            # Create subdirectory if needed
            prompt_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(prompt_file, 'w', encoding='utf-8') as f:
                f.write(prompt)
            
            print(f"Created conversion prompt: {prompt_file}")
        
        print(f"All conversion prompts saved to: {output_path}")

# Usage functions for different scenarios
def process_github_repo_url(repo_url: str, output_dir: str = "parsed_output"):
    """Process a GitHub repository from URL"""
    processor = GitHubRepoProcessor(output_dir)
    
    # Clone repository
    temp_dir = processor.clone_repo(repo_url)
    
    try:
        # Process repository
        results = processor.process_repository(temp_dir)
        return results
    finally:
        # Cleanup temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)

def process_local_repo(local_path: str, output_dir: str = "parsed_output"):
    """Process a local repository"""
    processor = GitHubRepoProcessor(output_dir)
    results = processor.process_repository(local_path)
    return results

def process_single_cs_file(file_path: str, output_dir: str = "parsed_output"):
    """Process a single C# file"""
    processor = GitHubRepoProcessor(output_dir)
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"File not found: {file_path}")
        return None
    
    if not file_path.suffix.lower() == '.cs':
        print(f"Not a C# file: {file_path}")
        return None
    
    # Process single file
    file_data = processor.process_file(file_path, file_path.parent)
    
    if file_data:
        processor.save_file_output(file_data)
        print(f"Processed single file: {file_path}")
        return {'results': {str(file_path): file_data}}
    
    return None

# Main execution functions
def main_github_repo():
    """Main function to process GitHub repository"""
    # Configuration
    REPO_URL = "https://github.com/your-username/your-repo.git"  # Replace with your repo
    OUTPUT_DIR = "csharp_parsed_output"
    TARGET_LANGUAGE = "Python"  # Change as needed
    
    print("=== GitHub Repository C# Code Processor ===\n")
    
    try:
        # Process the repository
        results = process_github_repo_url(REPO_URL, OUTPUT_DIR)
        
        if results and results['results']:
            # Create LLM conversion prompts
            converter = LLMCodeConverter()
            converter.process_repository_for_conversion(results, TARGET_LANGUAGE)
            
            # Print summary
            summary = results['summary']
            print(f"\n=== Processing Summary ===")
            print(f"Total files found: {summary['total_files_found']}")
            print(f"Successfully processed: {summary['successfully_processed']}")
            print(f"Failed files: {summary['failed_files']}")
            print(f"Output directory: {summary['output_directory']}")
            
            # Show some sample file results
            print(f"\n=== Sample Processed Files ===")
            for i, (file_path, file_data) in enumerate(list(results['results'].items())[:3]):
                print(f"\nFile {i+1}: {file_path}")
                print(f"Graph nodes: {len(file_data['ast_nodes'])}")
                print(f"Graph edges: {file_data['graph'].number_of_edges()}")
        
    except Exception as e:
        print(f"Error processing repository: {e}")
        import traceback
        traceback.print_exc()

def main_local_repo():
    """Main function to process local repository"""
    # Configuration
    LOCAL_REPO_PATH = "/path/to/your/local/repo"  # Replace with your local repo path
    OUTPUT_DIR = "csharp_parsed_output"
    TARGET_LANGUAGE = "Python"
    
    print("=== Local Repository C# Code Processor ===\n")
    
    try:
        results = process_local_repo(LOCAL_REPO_PATH, OUTPUT_DIR)
        
        if results and results['results']:
            # Create LLM conversion prompts
            converter = LLMCodeConverter()
            converter.process_repository_for_conversion(results, TARGET_LANGUAGE)
            
            print(f"Successfully processed {results['summary']['successfully_processed']} files")
    
    except Exception as e:
        print(f"Error processing local repository: {e}")
        import traceback
        traceback.print_exc()

def main_batch_process():
    """Process multiple repositories or files"""
    configurations = [
        {
            'type': 'github',
            'source': 'https://github.com/user1/repo1.git',
            'output_dir': 'output/repo1'
        },
        {
            'type': 'local',
            'source': '/path/to/local/repo2',
            'output_dir': 'output/repo2'
        },
        {
            'type': 'file',
            'source': '/path/to/single/file.cs',
            'output_dir': 'output/single_files'
        }
    ]
    
    for config in configurations:
        print(f"\n=== Processing {config['type']}: {config['source']} ===")
        
        try:
            if config['type'] == 'github':
                results = process_github_repo_url(config['source'], config['output_dir'])
            elif config['type'] == 'local':
                results = process_local_repo(config['source'], config['output_dir'])
            elif config['type'] == 'file':
                results = process_single_cs_file(config['source'], config['output_dir'])
            
            if results:
                print(f"✅ Successfully processed {config['source']}")
                
                # Generate LLM prompts
                converter = LLMCodeConverter()
                converter.process_repository_for_conversion(results, "Python")
            else:
                print(f"❌ Failed to process {config['source']}")
                
        except Exception as e:
            print(f"❌ Error processing {config['source']}: {e}")

# Interactive mode
def interactive_mode():
    """Interactive mode for selecting what to process"""
    print("=== C# Code Parser - Interactive Mode ===\n")
    
    while True:
        print("Choose an option:")
        print("1. Process GitHub repository")
        print("2. Process local repository")
        print("3. Process single C# file")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            repo_url = input("Enter GitHub repository URL: ").strip()
            output_dir = input("Enter output directory (default: parsed_output): ").strip()
            if not output_dir:
                output_dir = "parsed_output"
            
            target_lang = input("Enter target language for conversion (default: Python): ").strip()
            if not target_lang:
                target_lang = "Python"
            
            try:
                results = process_github_repo_url(repo_url, output_dir)
                if results:
                    converter = LLMCodeConverter()
                    converter.process_repository_for_conversion(results, target_lang)
                    print("✅ Processing completed successfully!")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif choice == '2':
            local_path = input("Enter local repository path: ").strip()
            output_dir = input("Enter output directory (default: parsed_output): ").strip()
            if not output_dir:
                output_dir = "parsed_output"
            
            target_lang = input("Enter target language for conversion (default: Python): ").strip()
            if not target_lang:
                target_lang = "Python"
            
            try:
                results = process_local_repo(local_path, output_dir)
                if results:
                    converter = LLMCodeConverter()
                    converter.process_repository_for_conversion(results, target_lang)
                    print("✅ Processing completed successfully!")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif choice == '3':
            file_path = input("Enter C# file path: ").strip()
            output_dir = input("Enter output directory (default: parsed_output): ").strip()
            if not output_dir:
                output_dir = "parsed_output"
            
            try:
                results = process_single_cs_file(file_path, output_dir)
                if results:
                    converter = LLMCodeConverter()
                    converter.process_repository_for_conversion(results, "Python")
                    print("✅ Processing completed successfully!")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif choice == '4':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.")

# Configuration class for advanced usage
class ProcessorConfig:
    def __init__(self):
        self.output_dir = "parsed_output"
        self.target_language = "Python"
        self.skip_directories = {'bin', 'obj', '.git', 'packages', 'node_modules'}
        self.include_patterns = ['*.cs']
        self.exclude_patterns = ['*.Designer.cs', '*.g.cs']  # Generated files
        self.create_llm_prompts = True
        self.save_original_code = True
        self.save_json_output = True
        self.save_text_analysis = True

def main_with_config():
    """Main function with configuration"""
    config = ProcessorConfig()
    
    # Customize configuration
    config.output_dir = "my_csharp_analysis"
    config.target_language = "Java"
    config.exclude_patterns.extend(['*Test.cs', '*Tests.cs'])  # Skip test files
    
    # Process with custom configuration
    processor = GitHubRepoProcessor(config.output_dir)
    
    # You can extend the processor to use the config
    # This would require modifying the GitHubRepoProcessor class
    
    print("Processing with custom configuration...")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'github' and len(sys.argv) > 2:
            repo_url = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else "parsed_output"
            results = process_github_repo_url(repo_url, output_dir)
            
        elif command == 'local' and len(sys.argv) > 2:
            local_path = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else "parsed_output"
            results = process_local_repo(local_path, output_dir)
            
        elif command == 'file' and len(sys.argv) > 2:
            file_path = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else "parsed_output"
            results = process_single_cs_file(file_path, output_dir)
            
        elif command == 'interactive':
            interactive_mode()
            
        else:
            print("Usage:")
            print("  python script.py github <repo_url> [output_dir]")
            print("  python script.py local <local_path> [output_dir]")
            print("  python script.py file <file_path> [output_dir]")
            print("  python script.py interactive")
    else:
        # Default: run interactive mode
        interactive_mode()