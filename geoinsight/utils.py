"""
工具函数 - 日志配置等
"""

import os
import logging
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def setup_logging(level: str = None):
    """
    配置日志系统
    
    Args:
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
               默认从 .env 读取 LOG_LEVEL，否则为 INFO
    """
    # 从环境变量获取日志级别
    if level is None:
        level = os.getenv('LOG_LEVEL', 'INFO')
    
    # 转换为 logging 常量
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    
    # 配置根日志
    logging.basicConfig(
        level=numeric_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 降低第三方库的日志级别
    logging.getLogger('openai').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)
    
    logger = logging.getLogger(__name__)
    logger.debug(f"日志系统已初始化，级别：{level}")
    
    return logger
