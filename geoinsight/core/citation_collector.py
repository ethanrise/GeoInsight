from typing import List, Dict
import logging
from ..db.database import CitationManager, ResultManager

logger = logging.getLogger(__name__)

class CitationCollector:
    """收集并存储引用源"""
    
    def __init__(self):
        pass
    
    def collect_from_result(self, result: Dict) -> str:
        """
        将单个搜索结果存入数据库
        
        Args:
            result: SearchRunner 返回的结果字典，必须包含 variant_id
        
        Returns:
            result_id
        
        Raises:
            ValueError: 如果 result 中缺少 variant_id
        """
        variant_id = result.get('variant_id')
        if not variant_id:
            raise ValueError("result must contain variant_id")
        
        result_id = ResultManager.add_result(
            variant_id=variant_id,
            model_name=result['model_name'],
            answer=result.get('answer'),
            status=result['status'],
            error_message=result.get('error')
        )
        
        if result['citations']:
            CitationManager.add_citations(result_id, result['citations'])
            logger.debug(f"存储 {len(result['citations'])} 个引用到 result_id={result_id}")
        else:
            logger.debug(f"无引用源 result_id={result_id}")
        
        return result_id
    
    def collect_batch(self, results: List[Dict], variant_ids: List[str]) -> List[str]:
        """
        批量存储结果
        
        Args:
            results: 搜索结果列表
            variant_ids: 对应的 variant_id 列表（按顺序）
        
        Returns:
            result_id 列表
        """
        result_ids = []
        for i, result in enumerate(results):
            result_with_variant = {**result, 'variant_id': variant_ids[i]}
            result_id = self.collect_from_result(result_with_variant)
            result_ids.append(result_id)
        
        logger.info(f"批量存储 {len(result_ids)} 个结果")
        return result_ids
