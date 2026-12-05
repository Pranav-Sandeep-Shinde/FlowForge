#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""

import os
import sys


LOCAL_SETTINGS = "config.settings.local"
TEST_SETTINGS = "config.settings.test"
VALUED_GLOBAL_OPTIONS = {"--settings", "--pythonpath", "--verbosity"}


def _management_command(args):
    """Return the command name, accounting for valued global options."""
    index = 0
    while index < len(args):
        argument = args[index]
        if argument in VALUED_GLOBAL_OPTIONS:
            index += 2
        elif argument.startswith("-"):
            index += 1
        else:
            return argument
    return None


def _settings_option(args):
    for index, argument in enumerate(args):
        if argument == "--settings" and index + 1 < len(args):
            return args[index + 1]
        if argument.startswith("--settings="):
            return argument.partition("=")[2]
    return None


def main():
    """Run administrative tasks."""
    if _management_command(sys.argv[1:]) == "test":
        requested_settings = _settings_option(sys.argv[1:])
        if requested_settings and requested_settings != TEST_SETTINGS:
            raise SystemExit(
                "Tests must use config.settings.test to keep the configured "
                "development/production database isolated."
            )
        # Tests always use the isolated test settings, even if the shell has a
        # development or production DJANGO_SETTINGS_MODULE set.
        os.environ["DJANGO_SETTINGS_MODULE"] = TEST_SETTINGS
    else:
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", LOCAL_SETTINGS)
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
