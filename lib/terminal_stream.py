"""Recognize the shell startup handshake without leaking control markers to xterm."""
from __future__ import annotations

import re


def dimensions(cols, rows):
    return max(20, min(int(cols), 1000)), max(5, min(int(rows), 300))


class ShellStartup:
    def __init__(self, nonce):
        if not re.fullmatch('[a-f0-9]{32}', nonce):
            raise ValueError('Invalid shell handshake nonce')
        self.marker = f'\x1b]777;cka-ready;{nonce}\x07'
        self.pending = ''
        self.ready = False

    def feed(self, text):
        if self.ready:
            return text, False
        self.pending += text
        index = self.pending.find(self.marker)
        if index >= 0:
            output = self.pending[:index] + self.pending[index + len(self.marker):]
            self.pending = ''
            self.ready = True
            return output, True
        # Retain a possible partial marker while streaming all other text immediately.
        keep = 0
        for length in range(min(len(self.pending), len(self.marker) - 1), 0, -1):
            if self.pending.endswith(self.marker[:length]):
                keep = length
                break
        output = self.pending[:-keep] if keep else self.pending
        self.pending = self.pending[-keep:] if keep else ''
        return output, False

    def flush(self):
        output, self.pending = self.pending, ''
        return output
