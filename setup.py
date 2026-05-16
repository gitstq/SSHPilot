#!/usr/bin/env python3
"""
SSHPilot - Lightweight Terminal SSH Connection Intelligent Management Engine
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="sshpilot",
    version="1.0.0",
    author="gitstq",
    author_email="",
    description="🚀 SSHPilot - Lightweight Terminal SSH Connection Intelligent Management Engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/gitstq/SSHPilot",
    license="MIT",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: System :: Systems Administration",
        "Topic :: Terminals",
        "Topic :: Utilities",
    ],
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "sshpilot=sshpilot.cli:main",
        ],
    },
    keywords="ssh terminal tui connection-manager devops sysadmin",
    project_urls={
        "Bug Tracker": "https://github.com/gitstq/SSHPilot/issues",
        "Documentation": "https://github.com/gitstq/SSHPilot#readme",
        "Source Code": "https://github.com/gitstq/SSHPilot",
    },
)
