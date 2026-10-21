#!/usr/bin/env python
"""Команды управления веб-приложением FoodStorage."""

import os
import sys


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "foodstorage.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
