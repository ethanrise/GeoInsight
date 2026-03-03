import os
import logging
from dotenv import load_dotenv
from openai import OpenAI

logger = logging.getLogger(__name__)

class ChatBase:
    """
    聊天模型基类 - 支持 OpenAI 兼容 API
    
    子类需要设置对应的环境变量键名，例如：
    - ChatQianwen: QIANWEN_API_KEY, QIANWEN_BASE_URL, QIANWEN_MODEL_ID
    - ChatDoubao: DOUBAO_API_KEY, DOUBAO_BASE_URL, DOUBAO_MODEL_ID
    """
    
    def __init__(self, api_key_key: str, base_url_key: str, model_id_key: str):
        """
        Args:
            api_key_key: API Key 的环境变量名
            base_url_key: Base URL 的环境变量名
            model_id_key: Model ID 的环境变量名
        """
        load_dotenv()
        self.api_key = os.getenv(api_key_key)
        self.base_url = os.getenv(base_url_key)
        self.model_id = os.getenv(model_id_key)

        if not self.api_key:
            raise ValueError(f"请在 .env 文件中设置 {api_key_key}")
        if not self.base_url:
            raise ValueError(f"请在 .env 文件中设置 {base_url_key}")
        if not self.model_id:
            raise ValueError(f"请在 .env 文件中设置 {model_id_key}")

        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)
        logger.debug(f"初始化模型：{self.__class__.__name__}, model={self.model_id}")

    def run(self, question: str, system_prompt: str = None, tools: list = None, temperature: float = 0.2):
        """
        执行搜索查询
        
        Args:
            question: 用户问题
            system_prompt: 系统提示词
            tools: 工具列表，默认启用网页搜索
            temperature: 温度参数 (0-1)
        
        Returns:
            API 响应对象
        """
        logger.debug(f"执行搜索：model={self.model_id}, question={question[:50]}...")
        
        response = self.client.responses.create(
            model=self.model_id,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            tools=tools if tools else [{"type": "web_search"}],
            temperature=temperature,
        )
        
        logger.debug(f"搜索完成：model={self.model_id}")
        return response

    def parse_response(self, response):
        """
        通用解析 API 返回，提取回答内容和引用源
        
        Args:
            response: API 响应对象
        
        Returns:
            tuple: (answer: str, references: List[str])
        """
        answer = None
        references = []
        
        if hasattr(response, "output"):
            for item in response.output:
                # 回答内容
                if hasattr(item, "content") and item.content:
                    for content_item in item.content:
                        if hasattr(content_item, "text") and content_item.text:
                            answer = content_item.text
                        if hasattr(content_item, "annotations") and content_item.annotations:
                            for ann in content_item.annotations:
                                if getattr(ann, "type", None) == "url_citation":
                                    references.append(getattr(ann, "url", None))
                # 千问引用源（web_search_call 类型，sources 字段）
                if getattr(item, "type", None) == "web_search_call" and hasattr(item, "action") and hasattr(item.action, "sources"):
                    sources = item.action.sources
                    if sources:
                        for src in sources:
                            if getattr(src, "type", None) == "url":
                                references.append(getattr(src, "url", None))
        
        logger.debug(f"解析响应：answer_len={len(answer) if answer else 0}, citations={len(references)}")
        return answer, references
