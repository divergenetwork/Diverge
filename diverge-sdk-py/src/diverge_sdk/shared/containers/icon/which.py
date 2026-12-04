"""Which of an image's three icons."""

from __future__ import annotations

import enum

from . import valid

__all__ = ["Which", "ALL"]


class Which(enum.Enum):
    """One of the three icons an image may ship, each a file of its
    `/.diverge` by a fixed name."""

    SVG = "svg"
    """The SVG icon: `/.diverge/icon.svg`."""
    PNG512 = "png512"
    """The 512 by 512 PNG icon: `/.diverge/icon-512.png`."""
    PNG64 = "png64"
    """The 64 by 64 PNG icon: `/.diverge/icon-64.png`."""

    def file(self) -> str:
        """The icon's file name in the image's `/.diverge`: exactly
        `icon.svg`, `icon-512.png` or `icon-64.png`."""
        return _FILES[self]

    @staticmethod
    def of(file: str) -> Which | None:
        """The icon whose file name `file` is, if it is one."""
        return next((which for which in ALL if which.file() == file), None)

    def validate(self, data: bytes) -> None:
        """Whether `data` are this icon: a valid SVG image, or a valid
        PNG image of the size the icon is; where they are not, the
        `valid.Invalid` is raised. See `valid`."""
        if self is Which.SVG:
            valid.svg(data)
        elif self is Which.PNG512:
            valid.png(data, 512)
        else:
            valid.png(data, 64)


_FILES = {Which.SVG: "icon.svg", Which.PNG512: "icon-512.png", Which.PNG64: "icon-64.png"}

ALL: tuple[Which, ...] = (Which.SVG, Which.PNG512, Which.PNG64)
"""All three, in the order of their channels."""
