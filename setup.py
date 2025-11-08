from setuptools import setup, find_packages

setup(
    name="dual-claude-orchestrator",
    version="0.1.0",
    description="Dual-Claude Autonomous Development System",
    author="Your Name",
    packages=find_packages(),
    install_requires=[
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "dual-claude=dual_claude.cli:main",
        ],
    },
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
