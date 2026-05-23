# -*- coding: utf-8 -*-
from distutils.core import setup
import os
import sys
MIN_PYTHON = (3, 5)
if sys.version_info < MIN_PYTHON:
    sys.exit("Python %s.%s or later is required.\n" % MIN_PYTHON)

with open('README.md') as f:
    README = f.read()

with open('COPYING') as f:
    LICENSE = f.read()

setup(
    name='inventory',
    version='0.1',
    python_requires='>3.5.2',
    description='Command line .csv/.rec inventory and catalog management tool.',
    long_description=README,
    author='Harkaitz Agirre Ezama',
    author_email='harkaitzv@gmail.com',
    url='https://github.com/harkaitz/py-inventory',
    license=LICENSE,
    packages=['inventory'],
    classifiers=[''],
    entry_points = {
        'console_scripts': [
            'inventory = inventory:inventory_main',
            'catalog = inventory:catalog_main'
        ],
    })
