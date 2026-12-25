"""Pedido do sistema por menos movimento, para quem anima na tela."""

import asyncio

import flet as ft

MOTION_TIMEOUT = 0.5


async def wants_less_motion() -> bool:
    """O sistema pede menos movimento? Sem resposta, vale o movimento normal."""
    try:
        features = await asyncio.wait_for(
            ft.SemanticsService().get_accessibility_features(), MOTION_TIMEOUT
        )
    except Exception:  # plataforma sem o serviço
        return False
    return bool(features.disable_animations or features.reduce_motion)
