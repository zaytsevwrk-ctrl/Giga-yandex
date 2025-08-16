#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os

# Добавляем путь к модулям
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Устанавливаем переменные окружения
os.environ['FLASK_ENV'] = 'production'

from app import app

if __name__ == '__main__':
    app.run()
