from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="cortex-agent",
    version="0.1.0",
    author="aravindr-res01",
    description="Persistent memory layer for AI coding agents",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/aravindr-res01/cortex",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "click>=8.0",
        "openai>=1.0",
        "tiktoken>=0.5",
    ],
    entry_points={
        "console_scripts": [
            "cortex=cortex.cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Utilities",
    ],
)
