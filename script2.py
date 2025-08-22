import tree_sitter_c_sharp as tsc_sharp
from tree_sitter import Language, Parser, Node
import networkx as nx
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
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
    CONTROLLER = "controller"
    MODEL = "model"
    ROUTE = "route"
    ACTION = "action"

class HttpMethod(Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"

@dataclass
class RouteMetadata:
    """Structured metadata for API routes"""
    path: str
    http_method: HttpMethod
    action_name: str
    controller_name: str
    parameters: List[Dict[str, Any]]
    return_type: str
    attributes: List[str]
    middleware: List[str]
    authorization: List[str]
    produces: List[str]
    consumes: List[str]
    summary: str
    description: str

@dataclass
class ModelMetadata:
    """Structured metadata for data models"""
    name: str
    namespace: str
    type: str
    properties: List[Dict[str, Any]]
    base_types: List[str]
    attributes: List[str]
    validation_rules: Dict[str, Any]
    is_dto: bool
    is_entity: bool
    is_view_model: bool
    relationships: List[Dict[str, Any]]

@dataclass
class ActionMetadata:
    """Structured metadata for controller actions"""
    name: str
    controller_name: str
    return_type: str
    parameters: List[Dict[str, Any]]
    http_method: HttpMethod
    route_template: str
    attributes: List[str]
    middleware: List[str]
    authorization_policies: List[str]
    validation_attributes: List[str]
    business_logic_calls: List[str]
    database_operations: List[str]
    error_handling: List[str]

@dataclass
class WebApiIR:
    """Complete Intermediate Representation for Web APIs"""
    routes: List[RouteMetadata]
    models: List[ModelMetadata]
    actions: List[ActionMetadata]
    controllers: List[Dict[str, Any]]
    services: List[Dict[str, Any]]
    configuration: Dict[str, Any]
    dependencies: Dict[str, List[str]]
    middleware_pipeline: List[str]
    authentication_schemes: List[str]
    api_versioning: Dict[str, Any]
    swagger_config: Dict[str, Any]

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
    """Original C# parser for semantic analysis"""
    
    def __init__(self):
        self.language = Language(tsc_sharp.language())
        self.parser = Parser(self.language)
        self.node_counter = 0
        self.ast_nodes = {}
        
    def parse_code(self, code: str) -> Dict[str, ASTNode]:
        """Parse C# code and return AST nodes dictionary - ORIGINAL FUNCTIONALITY"""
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
            for child in node.children:
                if child.type == 'variable_declarator':
                    for subchild in child.children:
                        if subchild.type == 'identifier':
                            return source_code[subchild.start_byte:subchild.end_byte]
        elif node.type == 'identifier':
            return source_code[node.start_byte:node.end_byte]
        elif node.type == 'namespace_declaration':
            for child in node.children:
                if child.type == 'qualified_name':
                    return source_code[child.start_byte:child.end_byte]
                elif child.type == 'identifier':
                    return source_code[child.start_byte:child.end_byte]
        
        return node.type
    
    def _extract_metadata(self, node: Node, source_code: str) -> Dict[str, Any]:
        """Extract additional metadata from node"""
        metadata = {
            'tree_sitter_type': node.type,
            'has_children': len(node.children) > 0,
            'child_count': len(node.children)
        }
        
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
    """Original graph builder for semantic analysis"""
    
    def __init__(self):
        self.graph = nx.DiGraph()
    
    def build_graph(self, ast_nodes: Dict[str, ASTNode]) -> nx.DiGraph:
        """Build a NetworkX graph from AST nodes - ORIGINAL FUNCTIONALITY"""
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
        """Export graph in LLM-friendly format - ORIGINAL FUNCTIONALITY"""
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

class WebApiIRExtractor:
    """Extracts Web API specific metadata for IR generation"""
    
    def __init__(self):
        self.routes = []
        self.models = []
        self.actions = []
        self.controllers = []
        self.services = []
        
        # Patterns for route extraction
        self.route_attributes = {
            'HttpGet': HttpMethod.GET,
            'HttpPost': HttpMethod.POST,
            'HttpPut': HttpMethod.PUT,
            'HttpDelete': HttpMethod.DELETE,
            'HttpPatch': HttpMethod.PATCH,
            'Route': None  # Generic route
        }
        
        # Model type indicators
        self.model_indicators = {
            'dto', 'model', 'entity', 'viewmodel', 'request', 'response', 'command', 'query'
        }
        
        # Controller indicators
        self.controller_indicators = {'controller', 'apicontroller'}
    
    def _is_controller_class(self, class_node: ASTNode) -> bool:
        """Check if class is a controller"""
        name_lower = class_node.name.lower()
        return (any(indicator in name_lower for indicator in self.controller_indicators) or
                'Controller' in class_node.metadata.get('base_classes', []) or
                class_node.name.endswith('Controller'))
    
    def _is_model_class(self, class_node: ASTNode) -> bool:
        """Check if class is a model/DTO"""
        name_lower = class_node.name.lower()
        return any(indicator in name_lower for indicator in self.model_indicators)
    
    def _is_action_method(self, method_node: ASTNode, source_code: str) -> bool:
        """Check if method is a controller action"""
        modifiers = method_node.metadata.get('modifiers', [])
        is_public = 'public' in modifiers
        is_not_special = not any(mod in modifiers for mod in ['static', 'abstract'])
        
        method_name = method_node.name
        is_not_constructor = method_name != method_node.parent_id
        is_not_object_method = method_name not in ['ToString', 'GetHashCode', 'Equals', 'Finalize']
        
        return is_public and is_not_special and is_not_constructor and is_not_object_method
    
    def extract_routes_from_controller(self, controller_node: ASTNode, source_code: str, ast_nodes: Dict[str, ASTNode]) -> List[RouteMetadata]:
        """Extract route metadata from controller"""
        routes = []
        controller_name = controller_node.name
        
        controller_route_prefix = self._extract_controller_route_prefix(controller_node, source_code)
        
        for child_id in controller_node.children_ids:
            child_node = ast_nodes.get(child_id)
            if child_node and child_node.node_type == NodeType.METHOD:
                if self._is_action_method(child_node, source_code):
                    route = self._extract_route_from_action(
                        child_node, controller_name, controller_route_prefix, source_code
                    )
                    if route:
                        routes.append(route)
        
        return routes
    
    def extract_model_metadata(self, class_node: ASTNode, source_code: str, ast_nodes: Dict[str, ASTNode]) -> Optional[ModelMetadata]:
        """Extract model metadata from class node"""
        if not self._is_model_class(class_node):
            return None
        
        properties = self._extract_model_properties(class_node, source_code, ast_nodes)
        validation_rules = self._extract_validation_attributes(class_node, source_code)
        relationships = self._extract_entity_relationships(class_node, source_code)
        
        return ModelMetadata(
            name=class_node.name,
            namespace=self._extract_namespace(class_node, ast_nodes),
            type=self._determine_model_type(class_node, source_code),
            properties=properties,
            base_types=class_node.metadata.get('base_classes', []),
            attributes=self._extract_class_attributes(class_node, source_code),
            validation_rules=validation_rules,
            is_dto=self._is_dto_class(class_node),
            is_entity=self._is_entity_class(class_node, source_code),
            is_view_model=self._is_view_model_class(class_node),
            relationships=relationships
        )
    
    # [Include all the helper methods from the previous WebApiIRExtractor implementation]
    def _extract_controller_route_prefix(self, controller_node: ASTNode, source_code: str) -> str:
        controller_text = controller_node.text
        route_match = re.search(r'$$Route$"([^"]+)"$$$', controller_text)
        if route_match:
            return route_match.group(1)
        
        name = controller_node.name
        if name.endswith('Controller'):
            name = name[:-10]
        
        return f"api/{name.lower()}"
    
    def _extract_route_from_action(self, action_node: ASTNode, controller_name: str, 
                                  controller_prefix: str, source_code: str) -> Optional[RouteMetadata]:
        http_method = self._extract_http_method(action_node, source_code)
        route_path = self._build_complete_route_path(action_node, controller_prefix, source_code)
        
        return RouteMetadata(
            path=route_path,
            http_method=http_method,
            action_name=action_node.name,
            controller_name=controller_name,
            parameters=self._extract_route_parameters(action_node, source_code),
            return_type=action_node.metadata.get('return_type', 'IActionResult'),
            attributes=self._extract_method_attributes(action_node, source_code),
            middleware=[],
            authorization=[],
            produces=['application/json'],
            consumes=['application/json'],
            summary=f"Executes {action_node.name} action",
            description=f"Action method in {controller_name}"
        )
    
    def _extract_http_method(self, method_node: ASTNode, source_code: str) -> HttpMethod:
        method_text = method_node.text
        for attr, http_method in self.route_attributes.items():
            if f'[{attr}' in method_text and http_method:
                return http_method
        
        method_name = method_node.name.lower()
        if method_name.startswith(('get', 'find', 'search', 'list', 'index')):
            return HttpMethod.GET
        elif method_name.startswith(('create', 'add', 'insert', 'post')):
            return HttpMethod.POST
        elif method_name.startswith(('update', 'edit', 'modify', 'put')):
            return HttpMethod.PUT
        elif method_name.startswith(('delete', 'remove')):
            return HttpMethod.DELETE
        
        return HttpMethod.GET
    
    def _build_complete_route_path(self, action_node: ASTNode, controller_prefix: str, source_code: str) -> str:
        action_route = self._extract_route_template(action_node, source_code)
        if action_route.startswith('/'):
            return action_route
        return f"{controller_prefix}/{action_route}"
    
    def _extract_route_template(self, method_node: ASTNode, source_code: str) -> str:
        method_text = method_node.text
        route_match = re.search(r'$$Route$"([^"]+)"$$$', method_text)
        if route_match:
            return route_match.group(1)
        
        http_route_match = re.search(r'$$Http\w+$"([^"]+)"$$$', method_text)
        if http_route_match:
            return http_route_match.group(1)
        
        return method_node.name.lower()
    
    def _extract_route_parameters(self, action_node: ASTNode, source_code: str) -> List[Dict[str, Any]]:
        parameters = []
        method_params = action_node.metadata.get('parameters', [])
        
        for param in method_params:
            param_info = {
                'name': param['name'],
                'type': param['type'],
                'source': 'query',
                'required': True,
                'description': ''
            }
            
            param_name_lower = param['name'].lower()
            if param_name_lower in ['id', 'key']:
                param_info['source'] = 'route'
            elif param['type'] in ['string', 'int', 'bool', 'DateTime', 'Guid']:
                param_info['source'] = 'query'
            else:
                param_info['source'] = 'body'
            
            parameters.append(param_info)
        
        return parameters
    
    def _extract_method_attributes(self, method_node: ASTNode, source_code: str) -> List[str]:
        attributes = []
        method_text = method_node.text
        
        api_attributes = [
            'HttpGet', 'HttpPost', 'HttpPut', 'HttpDelete', 'HttpPatch',
            'Route', 'Authorize', 'AllowAnonymous'
        ]
        
        for attr in api_attributes:
            if f'[{attr}' in method_text:
                attributes.append(attr)
        
        return attributes
    
    def _extract_validation_attributes(self, node: ASTNode, source_code: str) -> Dict[str, Any]:
        validation_attrs = {}
        node_text = node.text
        
        validations = {
            'Required': {'required': True},
            'StringLength': {'maxLength': None, 'minLength': None},
            'Range': {'min': None, 'max': None}
        }
        
        for validation, config in validations.items():
            if f'[{validation}' in node_text:
                validation_attrs[validation] = config
        
        return validation_attrs
    
    def _extract_model_properties(self, class_node: ASTNode, source_code: str, ast_nodes: Dict[str, ASTNode]) -> List[Dict[str, Any]]:
        properties = []
        for child_id in class_node.children_ids:
            child_node = ast_nodes.get(child_id)
            if child_node and child_node.node_type == NodeType.PROPERTY:
                properties.append({
                    'name': child_node.name,
                    'type': 'string',
                    'required': False,
                    'description': ''
                })
        return properties
    
    def _extract_namespace(self, node: ASTNode, ast_nodes: Dict[str, ASTNode]) -> str:
        current = node
        while current:
            if current.node_type == NodeType.NAMESPACE:
                return current.name
            parent_id = current.parent_id
            current = ast_nodes.get(parent_id) if parent_id else None
        return ""
    
    def _determine_model_type(self, class_node: ASTNode, source_code: str) -> str:
        class_text = class_node.text
        if 'record' in class_text:
            return 'record'
        elif 'struct' in class_text:
            return 'struct'
        elif 'enum' in class_text:
            return 'enum'
        elif 'interface' in class_text:
            return 'interface'
        else:
            return 'class'
    
    def _extract_class_attributes(self, class_node: ASTNode, source_code: str) -> List[str]:
        attributes = []
        class_text = class_node.text
        
        class_attributes = ['ApiController', 'Controller', 'Route', 'Authorize']
        for attr in class_attributes:
            if f'[{attr}' in class_text:
                attributes.append(attr)
        
        return attributes
    
    def _is_dto_class(self, class_node: ASTNode) -> bool:
        name_lower = class_node.name.lower()
        return 'dto' in name_lower or 'request' in name_lower or 'response' in name_lower
    
    def _is_entity_class(self, class_node: ASTNode, source_code: str) -> bool:
        name_lower = class_node.name.lower()
        return 'entity' in name_lower or '[Table' in class_node.text
    
    def _is_view_model_class(self, class_node: ASTNode) -> bool:
        name_lower = class_node.name.lower()
        return 'viewmodel' in name_lower or 'vm' in name_lower
    
    def _extract_entity_relationships(self, class_node: ASTNode, source_code: str) -> List[Dict[str, Any]]:
        relationships = []
        class_text = class_node.text
        
        if '[ForeignKey' in class_text:
            relationships.append({'type': 'foreign_key', 'details': 'Has foreign key relationship'})
        
        if 'virtual' in class_text and 'List<' in class_text:
            relationships.append({'type': 'one_to_many', 'details': 'One to many relationship'})
        
        return relationships

class HybridRepoProcessor:
    """Hybrid processor that handles both semantic analysis AND Web API IR"""
    
    def __init__(self, output_dir: str = "hybrid_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Original components
        self.parser = CSharpParser()
        self.graph_builder = CodeGraphBuilder()
        
        # Web API components  
        self.ir_extractor = WebApiIRExtractor()
        
    def process_repository(self, repo_path: str, save_files: bool = True) -> Dict[str, Any]:
        """Process entire repository with BOTH semantic analysis AND Web API IR"""
        repo_path = Path(repo_path)
        
        # Find ALL C# files (not just Web API)
        cs_files = self._find_all_cs_files(repo_path)
        
        if not cs_files:
            print("No C# files found in the repository")
            return {}
        
        results = {}
        processed_count = 0
        webapi_count = 0
        
        print(f"Processing {len(cs_files)} C# files for BOTH semantic analysis AND Web API IR...")
        
        for cs_file in cs_files:
            print(f"Processing: {cs_file.relative_to(repo_path)}")
            
            file_data = self._process_single_file(cs_file, repo_path)
            
            if file_data:
                results[str(cs_file.relative_to(repo_path))] = file_data
                
                if save_files:
                    self._save_file_outputs(file_data)
                
                processed_count += 1
                
                if file_data.get('webapi_ir'):
                    webapi_count += 1
        
        # Create consolidated outputs
        if save_files and results:
            self._create_consolidated_outputs(results)
        
        # Create summary
        summary = {
            'total_files_found': len(cs_files),
            'successfully_processed': processed_count,
            'failed_files': len(cs_files) - processed_count,
            'webapi_files': webapi_count,
            'semantic_files': processed_count,  # All files get semantic analysis
            'output_directory': str(self.output_dir)
        }
        
        # Save summary
        if save_files:
            summary_file = self.output_dir / "processing_summary.json"
            with open(summary_file, 'w') as f:
                json.dump(summary, f, indent=2)
        
        print(f"\nProcessing complete!")
        print(f"Successfully processed: {processed_count}/{len(cs_files)} files")
        print(f"Semantic analysis: {processed_count} files")
        print(f"Web API IR: {webapi_count} files")
        print(f"Output saved to: {self.output_dir}")
        
        return {
            'results': results,
            'summary': summary
        }
    
    def _find_all_cs_files(self, repo_path: Path) -> List[Path]:
        """Find ALL .cs files in the repository - not just Web API"""
        cs_files = []
        skip_dirs = {'bin', 'obj', '.git', 'packages', 'node_modules'}
        
        for cs_file in repo_path.rglob("*.cs"):
            if not any(skip_dir in cs_file.parts for skip_dir in skip_dirs):
                cs_files.append(cs_file)
        
        print(f"Found {len(cs_files)} C# files")
        return cs_files
    
    def _process_single_file(self, cs_file_path: Path, repo_root: Path) -> Dict[str, Any]:
        """Process a single C# file with BOTH semantic analysis AND Web API IR"""
        try:
            # Read file content
            with open(cs_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                code_content = f.read()
            
            if not code_content.strip():
                print(f"Skipping empty file: {cs_file_path}")
                return None
            
            # ALWAYS do semantic analysis for ALL files
            ast_nodes = self.parser.parse_code(code_content)
            graph = self.graph_builder.build_graph(ast_nodes)
            
            # Get relative path for naming
            relative_path = cs_file_path.relative_to(repo_root)
            
            # Export semantic analysis
            json_output = self.graph_builder.export_for_llm("json")
            text_output = self.graph_builder.export_for_llm("text")
            
            file_data = {
                'file_path': str(relative_path),
                'absolute_path': str(cs_file_path),
                'semantic_json_output': json_output,  # SEMANTIC ANALYSIS
                'semantic_text_output': text_output,  # SEMANTIC ANALYSIS
                'graph': graph,
                'ast_nodes': ast_nodes,
                'code_content': code_content,
                'is_webapi': False,
                'webapi_ir': None
            }
            
            # ADDITIONALLY check if it's a Web API file and add Web API IR
            if self._is_web_api_file(code_content):
                print(f"  → Also generating Web API IR for: {relative_path}")
                
                webapi_ir = self._build_web_api_ir_from_ast(ast_nodes, code_content)
                
                file_data.update({
                    'is_webapi': True,
                    'webapi_ir': webapi_ir,
                    'webapi_ir_json': json.dumps(asdict(webapi_ir), indent=2, default=str)
                })
            
            return file_data
            
        except Exception as e:
            print(f"Error processing file {cs_file_path}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _is_web_api_file(self, code_content: str) -> bool:
        """Check if file contains Web API code"""
        web_api_indicators = [
            'Controller', 'ApiController', '[HttpGet]', '[HttpPost]',
            '[Route]', 'IActionResult', 'ActionResult', 'ControllerBase',
            'app.UseSwagger', 'app.UseRouting', 'app.UseEndpoints',
            'builder.Services', 'WebApplication.Create'
        ]
        
        return any(indicator in code_content for indicator in web_api_indicators)
    
    def _build_web_api_ir_from_ast(self, ast_nodes: Dict[str, ASTNode], source_code: str) -> WebApiIR:
        """Build Web API IR from existing AST nodes"""
        routes = []
        models = []
        actions = []
        controllers = []
        services = []
        
        # Process all classes for Web API components
        for node_id, node in ast_nodes.items():
            if node.node_type == NodeType.CLASS:
                
                # Check if it's a controller
                if self.ir_extractor._is_controller_class(node):
                    controller_routes = self.ir_extractor.extract_routes_from_controller(node, source_code, ast_nodes)
                    routes.extend(controller_routes)
                    
                    controller_actions = self._extract_controller_actions(node, source_code, ast_nodes)
                    actions.extend(controller_actions)
                    
                    controllers.append({
                        'name': node.name,
                        'namespace': self.ir_extractor._extract_namespace(node, ast_nodes),
                        'base_controller': self._get_base_controller(node),
                        'attributes': self.ir_extractor._extract_class_attributes(node, source_code),
                        'route_prefix': self.ir_extractor._extract_controller_route_prefix(node, source_code),
                        'actions': [action.name for action in controller_actions]
                    })
                
                # Check if it's a model
                elif self.ir_extractor._is_model_class(node):
                    model_metadata = self.ir_extractor.extract_model_metadata(node, source_code, ast_nodes)
                    if model_metadata:
                        models.append(model_metadata)
                
                # Check if it's a service
                elif self._is_service_class(node):
                    services.append({
                        'name': node.name,
                        'interface': self._get_implemented_interface(node),
                        'methods': self._extract_service_methods(node, ast_nodes),
                        'dependencies': self._extract_constructor_dependencies(node, ast_nodes)
                    })
        
        # Extract configuration and middleware
        configuration = self._extract_configuration(source_code)
        middleware_pipeline = self._extract_middleware_pipeline(source_code)
        dependencies = self._build_dependency_graph(ast_nodes)
        
        return WebApiIR(
            routes=routes,
            models=models,
            actions=actions,
            controllers=controllers,
            services=services,
            configuration=configuration,
            dependencies=dependencies,
            middleware_pipeline=middleware_pipeline,
            authentication_schemes=self._extract_auth_schemes(source_code),
            api_versioning=self._extract_api_versioning(source_code),
            swagger_config=self._extract_swagger_config(source_code)
        )
    
    def _extract_controller_actions(self, controller_node: ASTNode, source_code: str, ast_nodes: Dict[str, ASTNode]) -> List[ActionMetadata]:
        """Extract all actions from a controller"""
        actions = []
        
        for child_id in controller_node.children_ids:
            child_node = ast_nodes.get(child_id)
            if child_node and child_node.node_type == NodeType.METHOD:
                if self.ir_extractor._is_action_method(child_node, source_code):
                    action = ActionMetadata(
                        name=child_node.name,
                        controller_name=controller_node.name,
                        return_type=child_node.metadata.get('return_type', 'void'),
                        parameters=child_node.metadata.get('parameters', []),
                        http_method=self.ir_extractor._extract_http_method(child_node, source_code),
                        route_template=self.ir_extractor._extract_route_template(child_node, source_code),
                        attributes=self.ir_extractor._extract_method_attributes(child_node, source_code),
                        middleware=[],
                        authorization_policies=[],
                        validation_attributes=[],
                        business_logic_calls=[],
                        database_operations=[],
                        error_handling=[]
                    )
                    actions.append(action)
        
        return actions
    
    def _get_base_controller(self, controller_node: ASTNode) -> str:
        """Get base controller class"""
        base_classes = controller_node.metadata.get('base_classes', [])
        controller_bases = ['Controller', 'ControllerBase', 'ApiController']
        
        for base in base_classes:
            if any(controller_base in base for controller_base in controller_bases):
                return base
        
        return "Controller"
    
    def _is_service_class(self, node: ASTNode) -> bool:
        """Check if class is a service"""
        name_lower = node.name.lower()
        service_indicators = ['service', 'repository', 'manager', 'handler', 'provider']
        return any(indicator in name_lower for indicator in service_indicators)
    
    def _get_implemented_interface(self, node: ASTNode) -> str:
        """Get implemented interface"""
        base_classes = node.metadata.get('base_classes', [])
        for base in base_classes:
            if base.startswith('I') and len(base) > 1 and base[1].isupper():
                return base
        return ""
    
    def _extract_service_methods(self, node: ASTNode, ast_nodes: Dict[str, ASTNode]) -> List[str]:
        """Extract service methods"""
        methods = []
        for child_id in node.children_ids:
            child_node = ast_nodes.get(child_id)
            if child_node and child_node.node_type == NodeType.METHOD:
                methods.append(child_node.name)
        return methods
    
    def _extract_constructor_dependencies(self, node: ASTNode, ast_nodes: Dict[str, ASTNode]) -> List[str]:
        """Extract constructor dependencies"""
        dependencies = []
        for child_id in node.children_ids:
            child_node = ast_nodes.get(child_id)
            if child_node and child_node.node_type == NodeType.METHOD and child_node.name == node.name:
                parameters = child_node.metadata.get('parameters', [])
                for param in parameters:
                    dependencies.append(param['type'])
        return dependencies
    
    def _extract_configuration(self, source_code: str) -> Dict[str, Any]:
        """Extract configuration settings"""
        config = {}
        
        if 'app.UseSwagger' in source_code:
            config['swagger_enabled'] = True
        if 'app.UseAuthentication' in source_code:
            config['authentication_enabled'] = True
        if 'app.UseAuthorization' in source_code:
            config['authorization_enabled'] = True
        if 'app.UseCors' in source_code:
            config['cors_enabled'] = True
        
        return config
    
    def _extract_middleware_pipeline(self, source_code: str) -> List[str]:
        """Extract middleware pipeline order"""
        middleware = []
        middleware_patterns = [
            'UseHttpsRedirection', 'UseAuthentication', 'UseAuthorization',
            'UseCors', 'UseSwagger', 'UseSwaggerUI', 'UseRouting', 'UseEndpoints'
        ]
        
        for pattern in middleware_patterns:
            if f'app.{pattern}' in source_code:
                middleware.append(pattern)
        
        return middleware
    
    def _build_dependency_graph(self, ast_nodes: Dict[str, ASTNode]) -> Dict[str, List[str]]:
        """Build dependency relationships between classes"""
        dependencies = {}
        
        for node_id, node in ast_nodes.items():
            if node.node_type == NodeType.CLASS:
                deps = []
                
                # Extract constructor dependencies
                for child_id in node.children_ids:
                    child_node = ast_nodes.get(child_id)
                    if (child_node and 
                        child_node.node_type == NodeType.METHOD and 
                        child_node.name == node.name):  # Constructor
                        
                        parameters = child_node.metadata.get('parameters', [])
                        for param in parameters:
                            if param['type'] not in ['string', 'int', 'bool']:
                                deps.append(param['type'])
                
                dependencies[node.name] = deps
        
        return dependencies
    
    def _extract_auth_schemes(self, source_code: str) -> List[str]:
        """Extract authentication schemes"""
        schemes = []
        
        if 'JwtBearer' in source_code:
            schemes.append('JwtBearer')
        if 'Cookie' in source_code and 'Authentication' in source_code:
            schemes.append('Cookie')
        
        return schemes
    
    def _extract_api_versioning(self, source_code: str) -> Dict[str, Any]:
        """Extract API versioning configuration"""
        versioning = {}
        
        if 'ApiVersion' in source_code:
            versioning['enabled'] = True
            versioning['type'] = 'attribute'
        
        return versioning
    
    def _extract_swagger_config(self, source_code: str) -> Dict[str, Any]:
        """Extract Swagger configuration"""
        swagger = {}
        
        if 'AddSwaggerGen' in source_code:
            swagger['enabled'] = True
            swagger['generator'] = 'Swashbuckle'
        
        return swagger
    
    def _save_file_outputs(self, file_data: Dict[str, Any]):
        """Save ALL outputs for a single file - BOTH semantic AND Web API IR"""
        if not file_data:
            return
            
        # Create directory structure
        file_path = Path(file_data['file_path'])
        output_subdir = self.output_dir / file_path.parent
        output_subdir.mkdir(parents=True, exist_ok=True)
        
        # Base filename without extension
        base_name = file_path.stem
        
        # === SEMANTIC ANALYSIS OUTPUTS (ALWAYS GENERATED) ===
        
        # Save semantic JSON output
        semantic_json_file = output_subdir / f"{base_name}_graph.json"
        with open(semantic_json_file, 'w', encoding='utf-8') as f:
            f.write(file_data['semantic_json_output'])
        
        # Save semantic text analysis
        semantic_text_file = output_subdir / f"{base_name}_analysis.txt"
        with open(semantic_text_file, 'w', encoding='utf-8') as f:
            f.write(f"Original File: {file_data['file_path']}\n")
            f.write("=" * 50 + "\n\n")
            f.write(file_data['semantic_text_output'])
        
        # Save original code for reference
        code_file = output_subdir / f"{base_name}_original.cs"
        with open(code_file, 'w', encoding='utf-8') as f:
            f.write(file_data['code_content'])
        
        # === WEB API IR OUTPUTS (ONLY IF WEB API FILE) ===
        
        if file_data.get('is_webapi') and file_data.get('webapi_ir'):
            # Save Web API IR as JSON
            webapi_ir_file = output_subdir / f"{base_name}_webapi_ir.json"
            with open(webapi_ir_file, 'w', encoding='utf-8') as f:
                f.write(file_data['webapi_ir_json'])
            
            # Save Web API IR summary
            webapi_summary_file = output_subdir / f"{base_name}_webapi_summary.txt"
            with open(webapi_summary_file, 'w', encoding='utf-8') as f:
                f.write(self._generate_webapi_summary(file_data['webapi_ir']))
        
        print(f"Saved outputs for: {file_data['file_path']} (Semantic: ✓, Web API: {'✓' if file_data.get('is_webapi') else '✗'})")
    
    def _generate_webapi_summary(self, webapi_ir: WebApiIR) -> str:
        """Generate human-readable Web API IR summary"""
        summary = ["=== Web API Intermediate Representation Summary ===\n"]
        
        # Routes
        if webapi_ir.routes:
            summary.append(f"ROUTES ({len(webapi_ir.routes)}):")
            for route in webapi_ir.routes:
                summary.append(f"  {route.http_method.value} {route.path}")
                summary.append(f"    → {route.controller_name}.{route.action_name}")
                summary.append(f"    Returns: {route.return_type}")
                if route.parameters:
                    summary.append(f"    Parameters: {len(route.parameters)}")
                summary.append("")
        
        # Controllers
        if webapi_ir.controllers:
            summary.append(f"CONTROLLERS ({len(webapi_ir.controllers)}):")
            for controller in webapi_ir.controllers:
                summary.append(f"  {controller['name']}")
                summary.append(f"    Actions: {len(controller.get('actions', []))}")
                summary.append(f"    Route Prefix: {controller.get('route_prefix', 'N/A')}")
                summary.append("")
        
        # Models
        if webapi_ir.models:
            summary.append(f"MODELS ({len(webapi_ir.models)}):")
            for model in webapi_ir.models:
                summary.append(f"  {model.name} ({model.type})")
                summary.append(f"    Properties: {len(model.properties)}")
                summary.append("")
        
        # Configuration
        if webapi_ir.configuration:
            summary.append("CONFIGURATION:")
            for key, value in webapi_ir.configuration.items():
                summary.append(f"  {key}: {value}")
            summary.append("")
        
        return "\n".join(summary)
    
    def _create_consolidated_outputs(self, results: Dict[str, Any]):
        """Create consolidated outputs for the entire repository"""
        
        # === CONSOLIDATED SEMANTIC ANALYSIS ===
        
        all_semantic_data = {
            "repository_summary": {
                "total_files": len(results),
                "total_classes": 0,
                "total_methods": 0,
                "total_namespaces": set(),
                "file_breakdown": {}
            },
            "consolidated_graph": {
                "nodes": [],
                "edges": []
            }
        }
        
        # === CONSOLIDATED WEB API IR ===
        
        webapi_files = {k: v for k, v in results.items() if v.get('is_webapi')}
        
        if webapi_files:
            consolidated_routes = []
            consolidated_models = []
            consolidated_actions = []
            consolidated_controllers = []
            consolidated_services = []
            consolidated_dependencies = {}
            all_middleware = []
            all_auth_schemes = []
            all_config = {}
            
            for file_path, file_data in webapi_files.items():
                webapi_ir = file_data['webapi_ir']
                
                consolidated_routes.extend(webapi_ir.routes)
                consolidated_models.extend(webapi_ir.models)
                consolidated_actions.extend(webapi_ir.actions)
                consolidated_controllers.extend(webapi_ir.controllers)
                consolidated_services.extend(webapi_ir.services)
                consolidated_dependencies.update(webapi_ir.dependencies)
                all_config.update(webapi_ir.configuration)
                all_middleware.extend(webapi_ir.middleware_pipeline)
                all_auth_schemes.extend(webapi_ir.authentication_schemes)
            
            consolidated_webapi_ir = WebApiIR(
                routes=consolidated_routes,
                models=consolidated_models,
                actions=consolidated_actions,
                controllers=consolidated_controllers,
                services=consolidated_services,
                configuration=all_config,
                dependencies=consolidated_dependencies,
                middleware_pipeline=list(dict.fromkeys(all_middleware)),
                authentication_schemes=list(dict.fromkeys(all_auth_schemes)),
                api_versioning={},
                swagger_config={}
            )
            
            # Save consolidated Web API IR
            consolidated_webapi_file = self.output_dir / "consolidated_webapi_ir.json"
            with open(consolidated_webapi_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(consolidated_webapi_ir), f, indent=2, default=str)
            
            # Save consolidated Web API summary
            webapi_summary_file = self.output_dir / "consolidated_webapi_summary.txt"
            with open(webapi_summary_file, 'w', encoding='utf-8') as f:
                f.write(self._generate_webapi_summary(consolidated_webapi_ir))
            
            # Generate OpenAPI specification
            openapi_file = self.output_dir / "openapi_spec.json"
            openapi_spec = self._generate_openapi_spec(consolidated_webapi_ir)
            with open(openapi_file, 'w', encoding='utf-8') as f:
                json.dump(openapi_spec, f, indent=2)
        
        # Collect semantic data from all files
        for file_path, file_data in results.items():
            graph_data = json.loads(file_data['semantic_json_output'])
            
            # Count elements
            classes = sum(1 for node in graph_data['nodes'] if node.get('node_type') == 'class')
            methods = sum(1 for node in graph_data['nodes'] if node.get('node_type') == 'method')
            namespaces = {node.get('name') for node in graph_data['nodes'] if node.get('node_type') == 'namespace'}
            
            all_semantic_data["repository_summary"]["total_classes"] += classes
            all_semantic_data["repository_summary"]["total_methods"] += methods
            all_semantic_data["repository_summary"]["total_namespaces"].update(namespaces)
            all_semantic_data["repository_summary"]["file_breakdown"][file_path] = {
                "classes": classes,
                "methods": methods,
                "is_webapi": file_data.get('is_webapi', False)
            }
            
            # Add to consolidated graph
            all_semantic_data["consolidated_graph"]["nodes"].extend(graph_data['nodes'])
            all_semantic_data["consolidated_graph"]["edges"].extend(graph_data['edges'])
        
        # Convert namespace set to list for JSON serialization
        all_semantic_data["repository_summary"]["total_namespaces"] = list(all_semantic_data["repository_summary"]["total_namespaces"])
        
        # Save consolidated semantic analysis
        consolidated_semantic_file = self.output_dir / "consolidated_semantic_analysis.json"
        with open(consolidated_semantic_file, 'w', encoding='utf-8') as f:
            json.dump(all_semantic_data, f, indent=2, default=str)
        
        # Save consolidated semantic summary
        semantic_summary_file = self.output_dir / "consolidated_semantic_summary.txt"
        with open(semantic_summary_file, 'w', encoding='utf-8') as f:
            f.write(self._generate_semantic_summary(all_semantic_data))
        
        print(f"Consolidated outputs saved to: {self.output_dir}")
    
    def _generate_semantic_summary(self, semantic_data: Dict[str, Any]) -> str:
        """Generate human-readable semantic analysis summary"""
        summary = ["=== Consolidated Semantic Analysis Summary ===\n"]
        
        repo_summary = semantic_data["repository_summary"]
        
        summary.append(f"REPOSITORY OVERVIEW:")
        summary.append(f"  Total Files: {repo_summary['total_files']}")
        summary.append(f"  Total Classes: {repo_summary['total_classes']}")
        summary.append(f"  Total Methods: {repo_summary['total_methods']}")
        summary.append(f"  Namespaces: {len(repo_summary['total_namespaces'])}")
        summary.append("")
        
        summary.append("NAMESPACES:")
        for namespace in repo_summary['total_namespaces']:
            summary.append(f"  - {namespace}")
        summary.append("")
        
        summary.append("FILE BREAKDOWN:")
        for file_path, breakdown in repo_summary['file_breakdown'].items():
            webapi_marker = " [Web API]" if breakdown['is_webapi'] else ""
            summary.append(f"  {file_path}{webapi_marker}")
            summary.append(f"    Classes: {breakdown['classes']}, Methods: {breakdown['methods']}")
        
        return "\n".join(summary)
    
    def _generate_openapi_spec(self, ir: WebApiIR) -> Dict[str, Any]:
        """Generate OpenAPI 3.0 specification from IR"""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Generated API from C# Repository",
                "version": "1.0.0",
                "description": "API specification generated from C# code analysis"
            },
            "paths": {},
            "components": {
                "schemas": {},
                "securitySchemes": {}
            }
        }
        
        # Generate paths from routes
        for route in ir.routes:
            path_key = route.path if route.path.startswith('/') else '/' + route.path
            method_key = route.http_method.value.lower()
            
            if path_key not in spec["paths"]:
                spec["paths"][path_key] = {}
            
            spec["paths"][path_key][method_key] = {
                "summary": route.summary,
                "description": route.description,
                "operationId": f"{route.controller_name}_{route.action_name}",
                "responses": {
                    "200": {
                        "description": "Success",
                        "content": {
                            "application/json": {
                                "schema": {"type": "object"}
                            }
                        }
                    }
                }
            }
            
            # Add parameters
            if route.parameters:
                spec["paths"][path_key][method_key]["parameters"] = []
                for param in route.parameters:
                    if param.get('source') in ['route', 'query']:
                        spec["paths"][path_key][method_key]["parameters"].append({
                            "name": param['name'],
                            "in": "path" if param.get('source') == 'route' else "query",
                            "required": param.get('required', False),
                            "schema": {"type": self._map_csharp_to_openapi_type(param['type'])}
                        })
        
        # Generate schemas from models
        for model in ir.models:
            spec["components"]["schemas"][model.name] = {
                "type": "object",
                "properties": {},
                "required": []
            }
            
            for prop in model.properties:
                spec["components"]["schemas"][model.name]["properties"][prop['name']] = {
                    "type": self._map_csharp_to_openapi_type(prop['type'])
                }
                
                if prop.get('required', False):
                    spec["components"]["schemas"][model.name]["required"].append(prop['name'])
        
        return spec
    
    def _map_csharp_to_openapi_type(self, csharp_type: str) -> str:
        """Map C# types to OpenAPI types"""
        type_mapping = {
            'string': 'string',
            'int': 'integer',
            'long': 'integer',
            'float': 'number',
            'double': 'number',
            'bool': 'boolean',
            'DateTime': 'string',
            'Guid': 'string',
            'decimal': 'number'
        }
        
        return type_mapping.get(csharp_type, 'object')

class LLMCodeConverter:
    """Enhanced LLM converter that handles both semantic and Web API conversion"""
    
    def __init__(self, model_client=None):
        self.model_client = model_client
    
    def create_semantic_conversion_prompt(self, semantic_json: str, target_language: str, original_file_path: str = "") -> str:
        """Create prompt for semantic code conversion - ORIGINAL FUNCTIONALITY"""
        prompt = f"""
You are a code conversion expert. I have parsed C# code from file '{original_file_path}' into a semantic graph structure representation. 
Please convert this code structure to {target_language}.

Here's the parsed semantic graph in JSON format:
{semantic_json}

Please provide:
1. The converted {target_language} code
2. Explanation of major changes made
3. Any potential issues or considerations

Maintain the same structure and logic while adapting to {target_language} conventions.
        """
        return prompt
    
    def create_webapi_conversion_prompt(self, webapi_ir_json: str, target_language: str, original_file_path: str = "") -> str:
        """Create prompt for Web API IR conversion"""
        target_frameworks = {
            'python': 'FastAPI with Pydantic',
            'node': 'Express.js with TypeScript',
            'java': 'Spring Boot',
            'go': 'Gin or Fiber framework'
        }
        
        framework = target_frameworks.get(target_language, 'appropriate framework')
        
        prompt = f"""
You are an expert in Web API conversion. Convert this C# Web API from file '{original_file_path}' to {target_language.upper()}.

WEB API INTERMEDIATE REPRESENTATION:
{webapi_ir_json}

CONVERSION REQUIREMENTS:
1. Maintain the same API endpoints and HTTP methods
2. Preserve request/response models with proper validation
3. Implement equivalent middleware pipeline
4. Convert authentication/authorization mechanisms
5. Generate appropriate framework code ({framework})
6. Include dependency injection setup
7. Provide proper error handling
8. Generate API documentation

TARGET LANGUAGE: {target_language.upper()}
RECOMMENDED FRAMEWORK: {framework}

DELIVERABLES:
1. Complete {target_language} API implementation
2. Model/DTO classes with validation
3. Configuration files
4. Dependency injection setup
5. API documentation (OpenAPI/Swagger)
6. Migration notes and differences

Please provide a production-ready implementation following {target_language} best practices.
        """
        return prompt
    
    def create_hybrid_conversion_prompt(self, semantic_json: str, webapi_ir_json: str, target_language: str, original_file_path: str = "") -> str:
        """Create comprehensive prompt using BOTH semantic analysis AND Web API IR"""
        prompt = f"""
You are an expert code conversion specialist. I have analyzed C# code from '{original_file_path}' using BOTH semantic analysis and Web API specific analysis.

=== SEMANTIC CODE STRUCTURE ===
{semantic_json}

=== WEB API INTERMEDIATE REPRESENTATION ===
{webapi_ir_json}

CONVERSION TARGET: {target_language.upper()}

CONVERSION STRATEGY:
1. Use SEMANTIC ANALYSIS for overall code structure, classes, methods, and relationships
2. Use WEB API IR for specific API endpoints, routing, models, and middleware
3. Combine both analyses for a comprehensive conversion

REQUIREMENTS:
1. Convert all classes and methods based on semantic structure
2. Implement API endpoints based on Web API IR
3. Preserve business logic from semantic analysis
4. Maintain API contracts from Web API IR
5. Follow {target_language} best practices
6. Include proper error handling and validation
7. Generate comprehensive documentation

Please provide:
1. Complete {target_language} implementation
2. API endpoint implementations
3. Model/DTO classes
4. Business logic classes
5. Configuration and setup
6. Documentation
7. Migration notes

This dual-analysis approach ensures both structural accuracy and API functionality.
        """
        return prompt
    
    def process_repository_conversion(self, results: Dict[str, Any], target_language: str, output_dir: str = "conversion_prompts"):
        """Generate conversion prompts for all files based on their analysis type"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        semantic_count = 0
        webapi_count = 0
        hybrid_count = 0
        
        for file_path, file_data in results['results'].items():
            file_base_name = Path(file_path).stem
            
            # Always create semantic conversion prompt
            semantic_prompt = self.create_semantic_conversion_prompt(
                file_data['semantic_json_output'],
                target_language,
                file_path
            )
            
            semantic_prompt_file = output_path / f"{file_base_name}_semantic_to_{target_language}_prompt.txt"
            semantic_prompt_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(semantic_prompt_file, 'w', encoding='utf-8') as f:
                f.write(semantic_prompt)
            
            semantic_count += 1
            print(f"Generated semantic conversion prompt: {semantic_prompt_file}")
            
            # If it's also a Web API file, create additional prompts
            if file_data.get('is_webapi') and file_data.get('webapi_ir'):
                # Web API specific prompt
                webapi_prompt = self.create_webapi_conversion_prompt(
                    file_data['webapi_ir_json'],
                    target_language,
                    file_path
                )
                
                webapi_prompt_file = output_path / f"{file_base_name}_webapi_to_{target_language}_prompt.txt"
                
                with open(webapi_prompt_file, 'w', encoding='utf-8') as f:
                    f.write(webapi_prompt)
                
                webapi_count += 1
                print(f"Generated Web API conversion prompt: {webapi_prompt_file}")
                
                # Hybrid prompt (combining both analyses)
                hybrid_prompt = self.create_hybrid_conversion_prompt(
                    file_data['semantic_json_output'],
                    file_data['webapi_ir_json'],
                    target_language,
                    file_path
                )
                
                hybrid_prompt_file = output_path / f"{file_base_name}_hybrid_to_{target_language}_prompt.txt"
                
                with open(hybrid_prompt_file, 'w', encoding='utf-8') as f:
                    f.write(hybrid_prompt)
                
                hybrid_count += 1
                print(f"Generated hybrid conversion prompt: {hybrid_prompt_file}")
        
        print(f"\nConversion prompt summary:")
        print(f"  Semantic prompts: {semantic_count}")
        print(f"  Web API prompts: {webapi_count}")
        print(f"  Hybrid prompts: {hybrid_count}")
        print(f"  Total prompts: {semantic_count + webapi_count + hybrid_count}")
        print(f"All conversion prompts saved to: {output_path}")

# Usage functions
def process_hybrid_repository(repo_path: str, output_dir: str = "hybrid_output"):
    """Process repository for BOTH semantic analysis AND Web API IR"""
    processor = HybridRepoProcessor(output_dir)
    return processor.process_repository(repo_path)

def generate_hybrid_conversion_prompts(results: Dict[str, Any], target_language: str):
    """Generate LLM conversion prompts for both semantic and Web API analysis"""
    converter = LLMCodeConverter()
    converter.process_repository_conversion(results, target_language)

def process_github_repo_hybrid(repo_url: str, output_dir: str = "hybrid_output"):
    """Process a GitHub repository for hybrid analysis"""
    temp_dir = None
    try:
        temp_dir = tempfile.mkdtemp(prefix="hybrid_repo_")
        print(f"Cloning repository {repo_url} to {temp_dir}")
        subprocess.run(['git', 'clone', repo_url, temp_dir], 
                     check=True, capture_output=True, text=True)
        
        return process_hybrid_repository(temp_dir, output_dir)
        
    except subprocess.CalledProcessError as e:
        print(f"Error cloning repository: {e}")
        return {}
    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)

def process_single_hybrid_file(file_path: str, output_dir: str = "hybrid_output"):
    """Process a single C# file for hybrid analysis"""
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"File not found: {file_path}")
        return None
    
    if not file_path.suffix.lower() == '.cs':
        print(f"Not a C# file: {file_path}")
        return None
    
    try:
        processor = HybridRepoProcessor(output_dir)
        file_data = processor._process_single_file(file_path, file_path.parent)
        
        if file_data:
            processor._save_file_outputs(file_data)
            print(f"Processed file: {file_path}")
            return {'results': {file_path.name: file_data}}
        
        return None
    
    except Exception as e:
        print(f"Error processing file {file_path}: {e}")
        return None

# Interactive mode
def interactive_hybrid_mode():
    """Interactive mode for hybrid processing"""
    print("=== Hybrid C# Analyzer (Semantic + Web API IR) ===\n")
    
    while True:
        print("Choose an option:")
        print("1. Process GitHub repository")
        print("2. Process local repository") 
        print("3. Process single C# file")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            repo_url = input("Enter GitHub repository URL: ").strip()
            output_dir = input("Enter output directory (default: hybrid_output): ").strip()
            if not output_dir:
                output_dir = "hybrid_output"
            
            target_lang = input("Enter target language for conversion (python/node/java/go): ").strip().lower()
            if target_lang not in ['python', 'node', 'java', 'go']:
                target_lang = 'python'
            
            try:
                results = process_github_repo_hybrid(repo_url, output_dir)
                if results:
                    generate_hybrid_conversion_prompts(results, target_lang)
                    print("✅ Processing completed successfully!")
                    print(f"📁 Output: {output_dir}")
                    print(f"🔄 Conversion prompts: conversion_prompts/")
                    
                    summary = results['summary']
                    print(f"\n📊 Summary:")
                    print(f"   Total files: {summary['successfully_processed']}")
                    print(f"   Semantic analysis: {summary['semantic_files']}")
                    print(f"   Web API files: {summary['webapi_files']}")
                else:
                    print("❌ No files processed")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif choice == '2':
            local_path = input("Enter local repository path: ").strip()
            output_dir = input("Enter output directory (default: hybrid_output): ").strip()
            if not output_dir:
                output_dir = "hybrid_output"
            
            target_lang = input("Enter target language for conversion (python/node/java/go): ").strip().lower()
            if target_lang not in ['python', 'node', 'java', 'go']:
                target_lang = 'python'
            
            try:
                results = process_hybrid_repository(local_path, output_dir)
                if results:
                    generate_hybrid_conversion_prompts(results, target_lang)
                    print("✅ Processing completed successfully!")
                    print(f"📁 Output: {output_dir}")
                    print(f"🔄 Conversion prompts: conversion_prompts/")
                    
                    summary = results['summary']
                    print(f"\n📊 Summary:")
                    print(f"   Total files: {summary['successfully_processed']}")
                    print(f"   Semantic analysis: {summary['semantic_files']}")
                    print(f"   Web API files: {summary['webapi_files']}")
                else:
                    print("❌ No files processed")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif choice == '3':
            file_path = input("Enter C# file path: ").strip()
            output_dir = input("Enter output directory (default: hybrid_output): ").strip()
            if not output_dir:
                output_dir = "hybrid_output"
            
            target_lang = input("Enter target language for conversion (python/node/java/go): ").strip().lower()
            if target_lang not in ['python', 'node', 'java', 'go']:
                target_lang = 'python'
            
            try:
                results = process_single_hybrid_file(file_path, output_dir)
                if results:
                    generate_hybrid_conversion_prompts(results, target_lang)
                    print("✅ Processing completed successfully!")
                    print(f"📁 Output: {output_dir}")
                else:
                    print("❌ Failed to process file")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif choice == '4':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.")

# Main execution function
def main():
    """Main function for hybrid processing"""
    print("=== Hybrid C# Code Analyzer ===")
    print("Provides BOTH semantic analysis AND Web API IR for ALL C# files\n")
    
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'github' and len(sys.argv) > 2:
            repo_url = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else "hybrid_output"
            target_lang = sys.argv[4] if len(sys.argv) > 4 else "python"
            
            results = process_github_repo_hybrid(repo_url, output_dir)
            if results:
                generate_hybrid_conversion_prompts(results, target_lang)
                print(f"✅ Successfully processed GitHub repo: {repo_url}")
            
        elif command == 'local' and len(sys.argv) > 2:
            local_path = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else "hybrid_output"
            target_lang = sys.argv[4] if len(sys.argv) > 4 else "python"
            
            results = process_hybrid_repository(local_path, output_dir)
            if results:
                generate_hybrid_conversion_prompts(results, target_lang)
                print(f"✅ Successfully processed local repo: {local_path}")
            
        elif command == 'file' and len(sys.argv) > 2:
            file_path = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else "hybrid_output"
            target_lang = sys.argv[4] if len(sys.argv) > 4 else "python"
            
            results = process_single_hybrid_file(file_path, output_dir)
            if results:
                generate_hybrid_conversion_prompts(results, target_lang)
                print(f"✅ Successfully processed file: {file_path}")
            
        elif command == 'interactive':
            interactive_hybrid_mode()
            
        else:
            print("Usage:")
            print("  python hybrid_analyzer.py github <repo_url> [output_dir] [target_language]")
            print("  python hybrid_analyzer.py local <local_path> [output_dir] [target_language]")
            print("  python hybrid_analyzer.py file <file_path> [output_dir] [target_language]")
            print("  python hybrid_analyzer.py interactive")
            print("\nTarget languages: python, node, java, go")
            print("\nThis analyzer processes ALL .cs files with semantic analysis")
            print("and additionally provides Web API IR for relevant files.")
    else:
        interactive_hybrid_mode()

if __name__ == "__main__":
    main()
    