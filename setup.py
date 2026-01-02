"""Setup file for SwiftLoad."""

from setuptools import setup, find_packages

setup(
    name="swiftload",
    version="1.0.0",
    description="High-Performance Multithreaded File Downloader",
    author="Yash Patil",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
        "pytest>=7.4.0",
        "pytest-cov>=4.1.0",
    ],
    entry_points={
        'console_scripts': [
            'swiftload=swiftload.client.cli:main',
        ],
    },
    python_requires='>=3.11',
)

