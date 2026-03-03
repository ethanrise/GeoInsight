import os
from dotenv import load_dotenv
from .chat_base import ChatBase

class ChatDoubao(ChatBase):
    def __init__(self):
        super().__init__(
            api_key_key='DOUBAO_API_KEY',
            base_url_key='DOUBAO_BASE_URL',
            model_id_key='DOUBAO_MODEL_ID',
        )
