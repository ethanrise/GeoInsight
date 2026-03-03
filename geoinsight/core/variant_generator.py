from typing import List
from ..models.chat_qianwen import ChatBase

class VariantGenerator:
    """生成问句变体 - 必须使用大模型"""
    
    def __init__(self, model: ChatBase):
        """
        Args:
            model: 用于生成变体的大模型（必填）
        """
        if model is None:
            raise ValueError("VariantGenerator 必须提供大模型实例，不支持模板生成")
        self.model = model
    
    def generate(self, original_query: str, count: int = 15) -> List[str]:
        """
        生成多个语义相似但表述不同的问句变体
        
        Args:
            original_query: 原始问题
            count: 生成数量 (10-20)
        
        Returns:
            变体问句列表
        
        Raises:
            ValueError: 如果模型调用失败或无法解析响应
        """
        prompt = f"""
请将以下问题改写成 {count} 个不同的版本，保持语义相同但表述方式不同。
要求：
1. 每个版本用词、句式都要有差异
2. 保持问题的核心意图不变
3. 不要改变问题的范围或添加新信息
4. 直接输出改写后的问题，每行一个，不要编号
5. 不要输出任何解释或额外内容

原始问题：{original_query}
"""
        response = self.model.run(prompt, system_prompt="你是一个专业的文本改写助手，只输出改写后的问题列表。")
        
        # 解析响应，提取变体
        if hasattr(response, 'output'):
            for item in response.output:
                if hasattr(item, 'content') and item.content:
                    for content_item in item.content:
                        if hasattr(content_item, 'text'):
                            text = content_item.text
                            variants = [line.strip() for line in text.split('\n') if line.strip()]
                            # 过滤掉原始问题和空行
                            variants = [v for v in variants if v != original_query and len(v) > 5]
                            if len(variants) >= count:
                                return variants[:count]
                            elif len(variants) > 0:
                                # 数量不够时，返回已有的
                                return variants
        
        # 解析失败，抛出异常
        raise ValueError(f"无法从模型响应中解析变体问句。原始响应：{response}")
