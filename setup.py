"""
setup.py
Package definition for the Smart Screen Time & Chrome Tab Usage Tracker.
Install in editable mode for development: pip install -e .
Build distributable: python setup.py bdist_wheel
"""

from setuptools import setup, find_packages
import os

HERE = os.path.abspath(os.path.dirname(__file__))

# Read README for long description
with open(os.path.join(HERE, "README.md"), encoding="utf-8") as f:
    long_description = f.read()

# Read requirements
with open(os.path.join(HERE, "requirements.txt"), encoding="utf-8") as f:
    requirements = [
        line.strip()
        for line in f
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="screen-time-tracker",
    version="1.0.0",
    author="Your Name",
    author_email="you@example.com",
    description=(
        "Smart Screen Time & Chrome Tab Usage Tracker for Windows — "
        "dark mode dashboard, idle detection, notifications"
    ),
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/screen-time-tracker",
    license="MIT",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Win32 (MS Windows)",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows :: Windows 10",
        "Operating System :: Microsoft :: Windows :: Windows 11",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Desktop Environment",
        "Topic :: System :: Monitoring",
    ],
    python_requires=">=3.9",
    packages=find_packages(exclude=["tests", "tests.*"]),
    include_package_data=True,
    package_data={
        "": ["config/*.json", "assets/icons/*"],
    },
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "screen-tracker=main:main",
        ],
        "gui_scripts": [
            "screen-tracker-gui=main:main",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/yourusername/screen-time-tracker/issues",
        "Source":      "https://github.com/yourusername/screen-time-tracker",
    },
)
