"""CLI and export errors."""


class ExportError(RuntimeError):
    """Legacy seed/export failure; CLI still prints FAIL: for these."""


class CliError(Exception):
    def __init__(self, code, message):
        super().__init__(f'{code}: {message}')
        self.code = code
        self.message = message
