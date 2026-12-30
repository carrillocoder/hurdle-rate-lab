"""Lanzador aislado: python -I correr.py <modulo> [argumentos]"""
import os, runpy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[1]] + sys.argv[2:]
runpy.run_module("berraco." + sys.argv[0], run_name="__main__")
