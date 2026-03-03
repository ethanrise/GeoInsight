import os
from dotenv import load_dotenv
from .chat_base import ChatBase

class ChatQianwen(ChatBase):
    def __init__(self):
        super().__init__(
            api_key_key='QIANWEN_API_KEY',
            base_url_key='QIANWEN_BASE_URL',
            model_id_key='QIANWEN_MODEL_ID'
        )
