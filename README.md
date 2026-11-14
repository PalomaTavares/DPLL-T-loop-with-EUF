TP de SMT Solving

Setup

Python 3.12 (tested on 3.12.3, Linux).

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt     # python-sat, cvc5, pytest

To run measure:
python measure.py --budget 30 --out measurements_file.csv

To run demo: python3 demo.py