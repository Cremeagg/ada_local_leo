from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
import time

class RouterBase(ABC):
    @abstractmethod
    def route(self, user_text: str) -> Tuple[str, Dict[str, Any]]:
        raise NotImplementedError

    def route_with_timing(self, user_text: str):
        start = time.time()
        res = self.route(user_text)
        return res, time.time() - start
