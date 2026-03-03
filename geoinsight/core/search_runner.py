from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from ..models.chat_base import ChatBase

logger = logging.getLogger(__name__)

class SearchRunner:
    """并行调用多个大模型进行搜索"""
    
    def __init__(self, models: Dict[str, ChatBase], max_workers: int = 2):
        """
        Args:
            models: 模型字典 {model_name: ChatBase 实例}
            max_workers: 最大并发数
        """
        self.models = models
        self.max_workers = max_workers
        logger.info(f"初始化 SearchRunner: {len(models)} 个模型，max_workers={max_workers}")
    
    def run_single(self, query: str, model_name: str, system_prompt: str = None) -> Dict:
        """
        单个查询 × 单个模型
        
        Args:
            query: 搜索问句
            model_name: 模型名称
            system_prompt: 系统提示词
        
        Returns:
            {model_name, query, answer, citations, status, error}
        """
        logger.debug(f"单次搜索：{model_name} - {query[:50]}...")
        
        model = self.models.get(model_name)
        if not model:
            logger.error(f"模型不存在：{model_name}")
            return {
                'model_name': model_name,
                'query': query,
                'answer': None,
                'citations': [],
                'status': 'error',
                'error': f'Model {model_name} not found'
            }
        
        try:
            response = model.run(query, system_prompt=system_prompt)
            answer, citations = model.parse_response(response)
            
            logger.debug(f"搜索成功：{model_name} - {len(citations)} 个引用")
            
            return {
                'model_name': model_name,
                'query': query,
                'answer': answer,
                'citations': citations or [],
                'status': 'success',
                'error': None
            }
        except Exception as e:
            logger.error(f"搜索失败：{model_name} - {str(e)}")
            return {
                'model_name': model_name,
                'query': query,
                'answer': None,
                'citations': [],
                'status': 'error',
                'error': str(e)
            }
    
    def run_all_models(self, query: str, system_prompt: str = None) -> List[Dict]:
        """
        单个查询 × 所有模型（并行）
        
        Args:
            query: 搜索问句
            system_prompt: 系统提示词
        
        Returns:
            每个模型的结果列表
        """
        logger.debug(f"并行搜索：{len(self.models)} 个模型 - {query[:50]}...")
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self.run_single, query, name, system_prompt): name
                for name in self.models.keys()
            }
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        success_count = sum(1 for r in results if r['status'] == 'success')
        logger.debug(f"并行搜索完成：{success_count}/{len(results)} 成功")
        
        return results
    
    def run_full_batch(self, queries: List[str], system_prompt: str = None) -> List[Dict]:
        """
        多个查询 × 所有模型
        
        Args:
            queries: 搜索问句列表
            system_prompt: 系统提示词
        
        Returns:
            所有结果列表，每个结果包含 query 和 model_name
        """
        logger.info(f"批量搜索：{len(queries)} 个问句 × {len(self.models)} 个模型")
        all_results = []
        
        for i, query in enumerate(queries):
            logger.debug(f"进度：{i+1}/{len(queries)}")
            results = self.run_all_models(query, system_prompt)
            all_results.extend(results)
        
        logger.info(f"批量搜索完成：共 {len(all_results)} 个结果")
        return all_results
