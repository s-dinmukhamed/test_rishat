#!/bin/bash
pip3 install --break-system-packages -r requirements.txt
python3 manage.py collectstatic --noinput --clear
