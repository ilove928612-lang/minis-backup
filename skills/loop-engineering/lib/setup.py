import os
from setuptools import setup, find_packages

here = os.path.abspath(os.path.dirname(__file__))
long_description = ""
readme_path = os.path.join(here, "README.md")
if os.path.exists(readme_path):
    with open(readme_path, encoding="utf-8") as f:
        long_description = f.read()

setup(
    name="loop-engineering",
    version="2.0.0",
    description="Structured development loop: intent/action/evidence/routing",
    long_description=long_description,
    long_description_content_type="text/markdown",
    license="MIT",
    packages=['loop_engineering_v2'],
    python_requires=">=3.10",
)
