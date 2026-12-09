"""A refused write of an image setting is tried at the section's own sub-resource."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from aiohikvision.isapi.wire.faults import DeviceRejected
from aiohikvision.services import settings
import pytest

from custom_components.hikvision_bridge.runtime import image_fallback


def _refused() -> DeviceRejected:
    return DeviceRejected("HTTP 400", 400, "invalidContent")


async def test_refused_write_is_retried_at_the_section_path() -> None:
    first = AsyncMock(side_effect=_refused())
    patched = AsyncMock()
    with (
        patch.object(image_fallback.image, "write", first),
        patch.object(image_fallback, "patch_and_verify", patched),
    ):
        await image_fallback.write(
            object(), "2", "supplement_light", "supplementLightMode", "colorVuWhiteLight"
        )
    assert patched.await_args.args[1] == "/ISAPI/Image/channels/2/SupplementLight"
    assert patched.await_args.args[2] == {"supplementLightMode": "colorVuWhiteLight"}


async def test_accepted_write_is_not_repeated() -> None:
    patched = AsyncMock()
    with (
        patch.object(image_fallback.image, "write", AsyncMock()),
        patch.object(image_fallback, "patch_and_verify", patched),
    ):
        await image_fallback.write(object(), "2", "brightness", "brightnessLevel", "46")
    patched.assert_not_awaited()


async def test_other_refusals_are_raised() -> None:
    with (
        patch.object(
            image_fallback.image, "write", AsyncMock(side_effect=DeviceRejected("HTTP 403", 403))
        ),
        patch.object(image_fallback, "patch_and_verify", AsyncMock()) as patched,
        pytest.raises(DeviceRejected),
    ):
        await image_fallback.write(object(), "2", "brightness", "brightnessLevel", "46")
    patched.assert_not_awaited()


def test_install_replaces_the_image_write_once() -> None:
    image_fallback.install()
    image_fallback.install()
    assert settings.SOURCES["image"].write is image_fallback.write
    assert settings.source_of("image").write is image_fallback.write
