from __future__ import annotations
from typing import Dict, Any, Tuple

from .base import RouterBase

class FunctionGemmaRouterAdapter(RouterBase):
    def __init__(self, model_path: str, compile_model: bool = False):
        from core.router import FunctionGemmaRouter  # upstream
        self._router = FunctionGemmaRouter(model_path=model_path, compile_model=compile_model)

    def route(self, user_text: str) -> Tuple[str, Dict[str, Any]]:
        return self._router.route(user_text)
