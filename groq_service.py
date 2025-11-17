import os
import yaml
import asyncio
import httpx
from typing import Dict, List, Any, Optional, Tuple
import streamlit as st
from pathlib import Path
import json
import time
from dataclasses import dataclass

@dataclass
class ConversionResult:
    """Result of a code conversion"""
    original_file: str
    target_language: str
    framework: str
    converted_code: str
    explanation: str
    issues: List[str]
    conversion_time: float
    token_usage: Dict[str, int]
    success: bool
    error_message: Optional[str] = None

class GroqService:
    """Service for interacting with Groq API"""
    
    def __init__(self, config_path: str = "./config/ui_config.yaml"):
        self.config = self._load_config(config_path)
        self.api_key = self._get_api_key()
        self.client = None
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            config_file = Path(config_path)
            if config_file.exists():
                with open(config_file, 'r') as f:
                    return yaml.safe_load(f)
            else:
                st.warning("Config file not found, using defaults")
                return self._get_default_config()
        except Exception as e:
            st.error(f"Error loading config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'groq': {
                'api_url': 'https://api.groq.com/openai/v1/chat/completions',
                'model': 'mixtral-8x7b-32768',
                'max_tokens': 32768,
                'temperature': 0.1,
                'timeout': 120
            },
            'conversion': {
                'chunk_size': 8000,
                'parallel_conversion': True
            }
        }
    
    def _get_api_key(self) -> Optional[str]:
        """Get API key from environment or session state"""
        # Try environment variable first
        api_key = os.getenv('GROQ_API_KEY')
        
        # Then try session state
        if not api_key and hasattr(st, 'session_state'):
            api_key = st.session_state.get('groq_api_key')
        
        return api_key
    
    def set_api_key(self, api_key: str):
        """Set API key in session state"""
        st.session_state.groq_api_key = api_key
        self.api_key = api_key
    
    def is_configured(self) -> bool:
        """Check if service is properly configured"""
        return bool(self.api_key)
    
    async def test_connection(self) -> Tuple[bool, str]:
        """Test connection to Groq API"""
        if not self.api_key:
            return False, "API key not configured"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    self.config['groq']['api_url'],
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "messages": [{"role": "user", "content": "Hello"}],
                        "model": self.config['groq']['model'],
                        "max_tokens": 10
                    }
                )
                
                if response.status_code == 200:
                    return True, "Connection successful"
                else:
                    return False, f"API error: {response.status_code} - {response.text}"
                    
        except Exception as e:
            return False, f"Connection error: {str(e)}"
    
    async def convert_code_chunk(self, prompt: str, model: str = None, 
                                temperature: float = None) -> Dict[str, Any]:
        """Convert a single code chunk using Groq API"""
        if not self.api_key:
            raise ValueError("API key not configured")
        
        # Use config defaults if not specified
        model = model or self.config['groq']['model']
        temperature = temperature if temperature is not None else self.config['groq']['temperature']
        
        try:
            async with httpx.AsyncClient(timeout=self.config['groq']['timeout']) as client:
                response = await client.post(
                    self.config['groq']['api_url'],
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "messages": [
                            {
                                "role": "system", 
                                "content": "You are an expert code conversion assistant. Provide clean, production-ready code with clear explanations."
                            },
                            {
                                "role": "user", 
                                "content": prompt
                            }
                        ],
                        "model": model,
                        "max_tokens": self.config['groq']['max_tokens'],
                        "temperature": temperature,
                        "response_format": {"type": "json_object"}
                    }
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    raise Exception(f"API error: {response.status_code} - {response.text}")
                    
        except Exception as e:
            raise Exception(f"Conversion error: {str(e)}")
    
    def create_structured_prompt(self, semantic_json: str, webapi_ir_json: str, 
                                target_language: str, framework: str, 
                                file_path: str) -> str:
        """Create a structured prompt for better AI conversion"""
        
        prompt = f"""
Please convert the following C# code analysis to {target_language.upper()} using the {framework} framework.

IMPORTANT: Respond with a JSON object containing these exact fields:
- "converted_code": The complete converted code
- "explanation": Brief explanation of major changes
- "issues": Array of potential issues or considerations
- "dependencies": Array of required dependencies/packages
- "setup_instructions": Setup/configuration instructions

FILE: {file_path}
TARGET: {target_language} with {framework}

SEMANTIC ANALYSIS:
{semantic_json}

WEB API IR (if applicable):
{webapi_ir_json}

REQUIREMENTS:
1. Generate production-ready, well-structured code
2. Follow {target_language} and {framework} best practices
3. Include proper error handling and validation
4. Add necessary imports/dependencies
5. Maintain original functionality and API contracts
6. Include inline comments for complex logic
7. Use appropriate design patterns for {target_language}

Please ensure the response is valid JSON format.
        """
        
        return prompt.strip()
    
    async def convert_file_async(self, file_data: Dict[str, Any], 
                               target_language: str, framework: str) -> ConversionResult:
        """Convert a single file asynchronously"""
        start_time = time.time()
        file_path = file_data.get('file_path', 'unknown')
        
        try:
            # Create structured prompt
            prompt = self.create_structured_prompt(
                file_data.get('semantic_json_output', '{}'),
                file_data.get('webapi_ir_json', '{}') if file_data.get('is_webapi') else '{}',
                target_language,
                framework,
                file_path
            )
            
            # Get model based on file complexity
            model = self._select_model_for_complexity(file_data)
            
            # Convert using Groq API
            response = await self.convert_code_chunk(prompt, model)
            
            # Parse response
            if 'choices' in response and len(response['choices']) > 0:
                content = response['choices'][0]['message']['content']
                
                try:
                    # Parse JSON response
                    result_data = json.loads(content)
                    
                    conversion_time = time.time() - start_time
                    token_usage = response.get('usage', {})
                    
                    return ConversionResult(
                        original_file=file_path,
                        target_language=target_language,
                        framework=framework,
                        converted_code=result_data.get('converted_code', ''),
                        explanation=result_data.get('explanation', ''),
                        issues=result_data.get('issues', []),
                        conversion_time=conversion_time,
                        token_usage=token_usage,
                        success=True
                    )
                    
                except json.JSONDecodeError:
                    # Fallback to plain text response
                    return ConversionResult(
                        original_file=file_path,
                        target_language=target_language,
                        framework=framework,
                        converted_code=content,
                        explanation="AI provided plain text response",
                        issues=["Response was not in expected JSON format"],
                        conversion_time=time.time() - start_time,
                        token_usage=response.get('usage', {}),
                        success=True
                    )
            else:
                raise Exception("No response from AI model")
                
        except Exception as e:
            return ConversionResult(
                original_file=file_path,
                target_language=target_language,
                framework=framework,
                converted_code="",
                explanation="",
                issues=[],
                conversion_time=time.time() - start_time,
                token_usage={},
                success=False,
                error_message=str(e)
            )
    
    def _select_model_for_complexity(self, file_data: Dict[str, Any]) -> str:
        """Select appropriate model based on file complexity"""
        # Simple heuristic based on code size and complexity
        code_size = len(file_data.get('code_content', ''))
        is_webapi = file_data.get('is_webapi', False)
        
        models = self.config['groq']['models']
        
        if code_size > 10000 or is_webapi:  # Large or complex files
            return models.get('precise', 'mixtral-8x7b-32768')
        elif code_size > 5000:  # Medium files
            return models.get('balanced', 'mixtral-8x7b-32768')
        else:  # Small files
            return models.get('fast', 'llama2-70b-4096')
    
    async def convert_multiple_files(self, results_data: Dict[str, Any],target_language: str, framework: str,progress_callback=None) -> List[ConversionResult]:
        """Convert multiple files with progress tracking"""
        files_data = results_data.get('results', {})
        total_files = len(files_data)
        if total_files == 0:
            return []
    
        conversion_results = []
    
    # Process files based on configuration
        if self.config['conversion'].get('parallel_conversion', True) and total_files > 1:
            # Parallel processing for better performance
            semaphore = asyncio.Semaphore(3)  # Limit concurrent requests
            
            async def convert_with_semaphore(file_path, file_data, index):
                async with semaphore:
                    result = await self.convert_file_async(file_data, target_language, framework)
                    if progress_callback:
                        progress_callback(index + 1, total_files, file_path)
                    return result
            
            # Create tasks for all files
            tasks = [
                convert_with_semaphore(file_path, file_data, i)
                for i, (file_path, file_data) in enumerate(files_data.items())
            ]
            
        # Execute all tasks
        conversion_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle any exceptions
        for i, result in enumerate(conversion_results):
            if isinstance(result, Exception):
                file_path = list(files_data.keys())[i]
                conversion_results[i] = ConversionResult(
                    original_file=file_path,
                    target_language=target_language,
                    framework=framework,
                    converted_code="",
                    explanation="",
                    issues=[],
                    conversion_time=0,
                    token_usage={},
                    success=False,
                    error_message=str(result)
                )
        else:
        # Sequential processing
            for i, (file_path, file_data) in enumerate(files_data.items()):
                result = await self.convert_file_async(file_data, target_language, framework)
                conversion_results.append(result)
                
                if progress_callback:
                    progress_callback(i + 1, total_files, file_path)
        
        return conversion_results
    
class ConversionManager:
    """Manages the conversion process and results"""
    def __init__(self):
        self.groq_service = GroqService()
        self.conversion_history = []

    def get_available_frameworks(self, language: str) -> List[str]:
        """Get available frameworks for a language"""
        frameworks = self.groq_service.config.get('conversion', {}).get('frameworks', {})
        return frameworks.get(language, [f"{language} (default)"])

    def save_conversion_results(self, results: List[ConversionResult], 
                            output_dir: str = "ai_conversions") -> str:
        """Save conversion results to files"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        for result in results:
            if result.success and result.converted_code:
                # Determine file extension
                ext_map = {
                    'python': '.py',
                    'java': '.java',
                    'node': '.js',
                    'javascript': '.js',
                    'go': '.go',
                    'typescript': '.ts'
                }
                
                ext = ext_map.get(result.target_language.lower(), '.txt')
                
                # Create safe filename
                safe_filename = Path(result.original_file).stem
                safe_filename = "".join(c for c in safe_filename if c.isalnum() or c in ('-', '_'))
                
                # Save converted code
                code_file = output_path / f"{safe_filename}_{result.target_language}_{timestamp}{ext}"
                with open(code_file, 'w', encoding='utf-8') as f:
                    f.write(result.converted_code)
                
                # Save metadata
                metadata_file = output_path / f"{safe_filename}_{result.target_language}_{timestamp}_info.json"
                metadata = {
                    'original_file': result.original_file,
                    'target_language': result.target_language,
                    'framework': result.framework,
                    'explanation': result.explanation,
                    'issues': result.issues,
                    'conversion_time': result.conversion_time,
                    'token_usage': result.token_usage,
                    'timestamp': timestamp
                }
                
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2)
        
        return str(output_path)

    def generate_conversion_report(self, results: List[ConversionResult]) -> Dict[str, Any]:
        """Generate a comprehensive conversion report"""
        successful = [r for r in results if r.success]
        failed = [r for r in results if not r.success]
        
        total_tokens = sum(r.token_usage.get('total_tokens', 0) for r in successful)
        total_time = sum(r.conversion_time for r in results)
        
        return {
            'summary': {
                'total_files': len(results),
                'successful_conversions': len(successful),
                'failed_conversions': len(failed),
                'success_rate': (len(successful) / len(results)) * 100 if results else 0,
                'total_conversion_time': total_time,
                'average_time_per_file': total_time / len(results) if results else 0,
                'total_tokens_used': total_tokens
            },
            'successful_files': [
                {
                    'file': r.original_file,
                    'language': r.target_language,
                    'framework': r.framework,
                    'time': r.conversion_time,
                    'tokens': r.token_usage.get('total_tokens', 0)
                }
                for r in successful
            ],
            'failed_files': [
                {
                    'file': r.original_file,
                    'error': r.error_message
                }
                for r in failed
            ],
            'issues_summary': self._summarize_issues([r.issues for r in successful])
        }

    def _summarize_issues(self, all_issues: List[List[str]]) -> Dict[str, int]:
        """Summarize common issues across conversions"""
        issue_counts = {}
        for issues in all_issues:
            for issue in issues:
                issue_counts[issue] = issue_counts.get(issue, 0) + 1
        
        return dict(sorted(issue_counts.items(), key=lambda x: x[1], reverse=True))

