"""
AEO & SEO Content Intelligence Platform
Setup configuration
"""
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="aeo-seo-platform",
    version="1.0.0",
    author="Ritik Pandey",
    author_email="ritikpandey68@gmail.com",
    description="AEO & SEO Content Intelligence Platform with AI-driven scoring",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/RitikPandey68/aeo-seo-platform",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "aeo-seo=cli.main:cli",
        ],
    },
)
