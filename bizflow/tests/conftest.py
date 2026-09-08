"""Test bootstrap helpers for optional runtime dependencies."""
from __future__ import annotations

import sys
import types


if "pwdlib" not in sys.modules:
    pwdlib = types.ModuleType("pwdlib")

    class PasswordHash:
        @classmethod
        def recommended(cls) -> "PasswordHash":
            return cls()

        def verify(self, plain_password: str, hashed_password: str) -> bool:
            return plain_password == hashed_password

        def hash(self, password: str) -> str:
            return password

    pwdlib.PasswordHash = PasswordHash
    sys.modules["pwdlib"] = pwdlib
