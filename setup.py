from setuptools import setup, find_packages


def get_requirements():
    with open("requirements.txt") as f:
        return [
            line.strip()
            for line in f.readlines()
            if line.strip() and not line.startswith(("#", "--"))
        ]


setup(
    name="vac_hh",
    version="1.0.0_dev",
    packages=find_packages(),
    install_requires=get_requirements(),
    package_data={
        "": [
            "*.txt",
            "*.md",
            "*.json",
            "*.yaml",
            "*.yml",
            "*.geojson",
            "*.csv",
            "*.safetensors",
            "*.html",
        ],
    },
    author="Personal_info_deleted",
    description="Personal_info_deleted",
    url="Personal_info_deleted",
    
    entry_points={
        "console_scripts": [
            "vac_hh=vac_hh.main:entry_point",
        ],
    },
)
