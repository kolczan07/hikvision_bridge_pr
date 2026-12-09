"""Image settings of a camera that a recorder passes through.

A recorder refuses (HTTP 400, ``invalidContent``) the write of an image setting of its IP
channels at the lower case sub-resource the library writes (``.../supplementLight``, ``.../color``),
while its own web page writes the same setting at the sub-resource named as its section
(``.../SupplementLight``, ``.../Color``) and gets it accepted. A write that was refused is tried
once more there; a recorder that takes the first write is never asked twice.
"""

from __future__ import annotations

from dataclasses import replace
import logging

from aiohikvision.isapi.wire.faults import DeviceRejected
from aiohikvision.isapi.wire.link import IsapiLink
from aiohikvision.parsers.ids import seg
from aiohikvision.services import settings
from aiohikvision.services.settings import image
from aiohikvision.services.write import patch_and_verify

_LOGGER = logging.getLogger(__name__)
_REFUSED = 400


async def write(link: IsapiLink, channel_id: str, key: str, field: str, value: str) -> None:
    """Write an image setting, at the section's own sub-resource if the usual one is refused."""
    try:
        await image.write(link, channel_id, key, field, value)
    except DeviceRejected as err:
        setting = image.BY_KEY[key]
        if err.status != _REFUSED or setting.section == setting.resource:
            raise
        path = f"{image.IMAGE_PATH.format(ch=seg(channel_id))}/{setting.section}"
        _LOGGER.debug("Retrying the image setting %s at %s", key, path)
        await patch_and_verify(link, path, {field: value})


def install() -> None:
    """Let the library's image settings write through :func:`write`; safe to call again."""
    source = settings.SOURCES["image"]
    if source.write is write:
        return
    patched = replace(source, write=write)
    settings.SOURCES["image"] = patched
    settings._ALL_SOURCES["image"] = patched
