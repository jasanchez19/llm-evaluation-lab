"""Transparent evaluation tools for synthetic LLM support responses."""

from .evaluator import evaluate_benchmark
from .loader import load_benchmark

__all__ = ["evaluate_benchmark", "load_benchmark"]
__version__ = "0.1.0"
