import json
import math
import os
import tempfile
from pathlib import Path

from motor3d import BLOCK_TYPES, MAX_FLUID_LEVEL


SAVE_VERSION = 2
LEGACY_BLOCK_TYPES = ("grass", "dirt", "stone")
MAX_TERRAIN_DIMENSION = 2048
MAX_BLOCKS = 100_000
MAX_BLOCK_HEIGHT = 4096


class SaveFormatError(ValueError):
    """Raised when a local save file is invalid or unsupported."""


def _read_integer(value, field, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise SaveFormatError(f"{field} debe ser un entero")
    if minimum is not None and value < minimum:
        raise SaveFormatError(f"{field} está fuera de rango")
    if maximum is not None and value > maximum:
        raise SaveFormatError(f"{field} está fuera de rango")
    return value


def _read_number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SaveFormatError(f"{field} debe ser un número")
    result = float(value)
    if not math.isfinite(result):
        raise SaveFormatError(f"{field} debe ser finito")
    return result


def _build_save_data(terrain, player, inventory, camera, quality_index):
    return {
        "version": SAVE_VERSION,
        "terrain": {
            "width": terrain.width,
            "depth": terrain.depth,
            "offset_y": terrain.offset_y,
            "blocks": [
                [x, y, z, block_type]
                for (x, y, z), block_type in sorted(terrain.blocks.items())
            ],
            "fluid_levels": [
                [x, y, z, level]
                for (x, y, z), level in sorted(terrain.fluid_levels.items())
            ],
        },
        "player": {
            "position": [
                player.position.x,
                player.position.y,
                player.position.z,
            ],
            "velocity_y": player.velocity_y,
            "grounded": player.grounded,
            "yaw": player.yaw,
            "camera_yaw": camera.yaw,
            "camera_pitch": camera.pitch,
        },
        "inventory": {
            "counts": dict(inventory.counts),
            "selected_type": inventory.selected_type,
        },
        "quality_index": quality_index,
    }


def save_game(path, terrain, player, inventory, camera, quality_index):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _build_save_data(
        terrain,
        player,
        inventory,
        camera,
        quality_index,
    )
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(data, temporary_file, ensure_ascii=True, separators=(",", ":"))
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    except OSError:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def load_game(path):
    path = Path(path)
    if not path.exists():
        return None

    try:
        with path.open("r", encoding="utf-8") as save_file:
            data = json.load(save_file)
    except json.JSONDecodeError as error:
        raise SaveFormatError("el archivo no contiene JSON válido") from error

    if not isinstance(data, dict):
        raise SaveFormatError("la raíz del guardado debe ser un objeto")
    version = _read_integer(data.get("version"), "version")
    if version not in (1, SAVE_VERSION):
        raise SaveFormatError("versión del guardado no compatible")

    terrain_data = data.get("terrain")
    if not isinstance(terrain_data, dict):
        raise SaveFormatError("faltan los datos del terreno")
    width = _read_integer(
        terrain_data.get("width"),
        "terrain.width",
        minimum=1,
        maximum=MAX_TERRAIN_DIMENSION,
    )
    depth = _read_integer(
        terrain_data.get("depth"),
        "terrain.depth",
        minimum=1,
        maximum=MAX_TERRAIN_DIMENSION,
    )
    offset_y = _read_number(terrain_data.get("offset_y"), "terrain.offset_y")
    saved_blocks = terrain_data.get("blocks")
    if not isinstance(saved_blocks, list) or len(saved_blocks) > MAX_BLOCKS:
        raise SaveFormatError("la lista de bloques no es válida")

    blocks = {}
    for index, entry in enumerate(saved_blocks):
        if not isinstance(entry, list) or len(entry) != 4:
            raise SaveFormatError(f"terrain.blocks[{index}] no es válido")
        x = _read_integer(entry[0], f"terrain.blocks[{index}].x", 0, width - 1)
        y = _read_integer(entry[1], f"terrain.blocks[{index}].y", 0, MAX_BLOCK_HEIGHT)
        z = _read_integer(entry[2], f"terrain.blocks[{index}].z", 0, depth - 1)
        block_type = entry[3]
        supported_types = (
            BLOCK_TYPES if version == SAVE_VERSION else LEGACY_BLOCK_TYPES
        )
        if not isinstance(block_type, str) or block_type not in supported_types:
            raise SaveFormatError(f"tipo de bloque desconocido: {block_type}")
        block = (x, y, z)
        if block in blocks:
            raise SaveFormatError(f"bloque duplicado: {block}")
        blocks[block] = block_type

    fluid_levels = {}
    saved_fluid_levels = terrain_data.get("fluid_levels", [])
    if version == SAVE_VERSION and not isinstance(saved_fluid_levels, list):
        raise SaveFormatError("terrain.fluid_levels no es válido")
    if not isinstance(saved_fluid_levels, list) or len(saved_fluid_levels) > MAX_BLOCKS:
        raise SaveFormatError("terrain.fluid_levels no es válido")
    for index, entry in enumerate(saved_fluid_levels):
        if not isinstance(entry, list) or len(entry) != 4:
            raise SaveFormatError(f"terrain.fluid_levels[{index}] no es válido")
        x = _read_integer(
            entry[0],
            f"terrain.fluid_levels[{index}].x",
            0,
            width - 1,
        )
        y = _read_integer(
            entry[1],
            f"terrain.fluid_levels[{index}].y",
            0,
            MAX_BLOCK_HEIGHT,
        )
        z = _read_integer(
            entry[2],
            f"terrain.fluid_levels[{index}].z",
            0,
            depth - 1,
        )
        level = _read_integer(
            entry[3],
            f"terrain.fluid_levels[{index}].level",
            1,
            MAX_FLUID_LEVEL,
        )
        block = (x, y, z)
        if blocks.get(block) != "water":
            raise SaveFormatError("el nivel de fluido requiere un bloque de agua")
        if block in fluid_levels:
            raise SaveFormatError(f"nivel de fluido duplicado: {block}")
        fluid_levels[block] = level
    for block, block_type in blocks.items():
        if block_type == "water" and block not in fluid_levels:
            fluid_levels[block] = MAX_FLUID_LEVEL

    player_data = data.get("player")
    if not isinstance(player_data, dict):
        raise SaveFormatError("faltan los datos del personaje")
    position = player_data.get("position")
    if not isinstance(position, list) or len(position) != 3:
        raise SaveFormatError("la posición del personaje no es válida")
    position = [
        _read_number(value, f"player.position[{index}]")
        for index, value in enumerate(position)
    ]
    if not -width * 0.5 <= position[0] <= width * 0.5:
        raise SaveFormatError("la posición x del personaje está fuera del mundo")
    if not -depth * 0.5 <= position[2] <= depth * 0.5:
        raise SaveFormatError("la posición z del personaje está fuera del mundo")
    velocity_y = _read_number(player_data.get("velocity_y"), "player.velocity_y")
    yaw = _read_number(player_data.get("yaw"), "player.yaw")
    camera_yaw = _read_number(player_data.get("camera_yaw"), "player.camera_yaw")
    camera_pitch = _read_number(player_data.get("camera_pitch"), "player.camera_pitch")
    grounded = player_data.get("grounded")
    if not isinstance(grounded, bool):
        raise SaveFormatError("player.grounded debe ser booleano")

    inventory_data = data.get("inventory")
    if not isinstance(inventory_data, dict):
        raise SaveFormatError("faltan los datos del inventario")
    counts_data = inventory_data.get("counts")
    if not isinstance(counts_data, dict):
        raise SaveFormatError("las cantidades del inventario no son válidas")
    if version == SAVE_VERSION and set(counts_data) != set(BLOCK_TYPES):
        raise SaveFormatError("las cantidades del inventario no coinciden con la versión")
    if version == 1 and not set(counts_data).issubset(LEGACY_BLOCK_TYPES):
        raise SaveFormatError("el inventario antiguo contiene materiales desconocidos")
    counts = {}
    for block_type in BLOCK_TYPES:
        if block_type not in counts_data and version == 1:
            counts[block_type] = 0
            continue
        counts[block_type] = _read_integer(
            counts_data.get(block_type),
            f"inventory.counts.{block_type}",
            minimum=0,
            maximum=2_147_483_647,
        )
    selected_type = inventory_data.get("selected_type")
    valid_selection_types = (
        BLOCK_TYPES if version == SAVE_VERSION else LEGACY_BLOCK_TYPES
    )
    if (
        not isinstance(selected_type, str)
        or selected_type not in valid_selection_types
    ):
        raise SaveFormatError("el material seleccionado no es válido")

    quality_index = _read_integer(data.get("quality_index"), "quality_index", 0, 3)
    return {
        "terrain": {
            "width": width,
            "depth": depth,
            "offset_y": offset_y,
            "blocks": blocks,
            "fluid_levels": fluid_levels,
        },
        "player": {
            "position": position,
            "velocity_y": velocity_y,
            "grounded": grounded,
            "yaw": yaw,
            "camera_yaw": camera_yaw,
            "camera_pitch": max(-1.45, min(1.45, camera_pitch)),
        },
        "inventory": {
            "counts": counts,
            "selected_type": selected_type,
        },
        "quality_index": quality_index,
    }
